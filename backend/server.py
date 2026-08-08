"""FastAPI app: Motor client, CORS, all /api routes (grouped by section)."""
import os
import re
import uuid
import base64
import io
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from dotenv import load_dotenv

import domain
import h1b_data
import job_search_service
import llm_service
import docgen
import csv_import
import reddit_service

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="Job Application Assistant API")
api_router = APIRouter(prefix="/api")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


# ---------- Profile ----------

async def get_profile_doc():
    doc = await db.profile.find_one({"id": "default"}, {"_id": 0})
    if not doc:
        doc = {**domain.DEFAULT_PROFILE, "updated_at": now_iso()}
        await db.profile.insert_one(dict(doc))
        doc = await db.profile.find_one({"id": "default"}, {"_id": 0})
    return doc


class Skill(BaseModel):
    category: str
    items: List[str] = []


class Bullet(BaseModel):
    id: Optional[str] = None
    text: str


class WorkExperience(BaseModel):
    id: Optional[str] = None
    company: str
    title: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    current: bool = False
    bullets: List[Bullet] = []


class Education(BaseModel):
    id: Optional[str] = None
    school: str
    degree: Optional[str] = None
    field: Optional[str] = None
    gpa: Optional[str] = None
    start_date: Optional[str] = None
    grad_date: Optional[str] = None
    courses: List[str] = []


class SalaryExpectation(BaseModel):
    min: Optional[int] = None
    max: Optional[int] = None
    currency: str = "USD"


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    location_base: Optional[str] = None
    professional_summary: Optional[str] = None
    target_roles: Optional[List[str]] = None
    locations: Optional[List[str]] = None
    skills: Optional[List[Skill]] = None
    work_experience: Optional[List[WorkExperience]] = None
    education: Optional[List[Education]] = None
    salary_expectation: Optional[SalaryExpectation] = None
    work_preference: Optional[str] = None
    open_to_relocate: Optional[bool] = None
    total_years_experience: Optional[float] = None
    company_exclude_list: Optional[List[str]] = None


def _assign_ids(payload: dict) -> dict:
    """Fill in missing UUIDs for nested list items (bullets/experience/education entries)."""
    for exp in payload.get("work_experience") or []:
        if not exp.get("id"):
            exp["id"] = str(uuid.uuid4())
        for b in exp.get("bullets") or []:
            if not b.get("id"):
                b["id"] = str(uuid.uuid4())
    for edu in payload.get("education") or []:
        if not edu.get("id"):
            edu["id"] = str(uuid.uuid4())
    return payload


@api_router.get("/profile")
async def get_profile():
    return await get_profile_doc()


@api_router.put("/profile")
async def update_profile(payload: ProfileUpdate):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updates = _assign_ids(updates)
    if updates:
        updates["updated_at"] = now_iso()
        await db.profile.update_one({"id": "default"}, {"$set": updates}, upsert=True)
    return await get_profile_doc()


@api_router.post("/profile/resume-template")
async def upload_resume_template(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".docx"):
        raise HTTPException(400, "Only .docx files are supported")
    content = await file.read()
    resume_template = {
        "uploaded": True,
        "filename": file.filename,
        "content_b64": base64.b64encode(content).decode("utf-8"),
        "uploaded_at": now_iso(),
    }
    await db.profile.update_one(
        {"id": "default"},
        {"$set": {"resume_template": resume_template, "updated_at": now_iso()}},
        upsert=True,
    )
    return {"uploaded": True, "filename": file.filename}


# ---------- Discover ----------

class DiscoverRequest(BaseModel):
    roles: Optional[List[str]] = None
    locations: Optional[List[str]] = None


def _score_h1b_signal(description_text, company):
    negative = domain.scan_negative_sponsorship_phrases(description_text)
    lookup = h1b_data.lookup_employer(company)
    return {
        "negative_phrases_found": negative,
        "employer_seen_in_uscis_data": lookup["seen"],
        "employer_petition_count": lookup["petition_count"],
    }


@api_router.post("/discover")
async def discover(payload: DiscoverRequest):
    profile = await get_profile_doc()
    roles = payload.roles if payload.roles is not None else profile.get("target_roles", [])
    locations = payload.locations if payload.locations is not None else profile.get("locations", [])
    exclude_list = profile.get("company_exclude_list", [])

    combos = domain.expand_role_location_combos(roles, locations)
    if not combos:
        raise HTTPException(400, "No target roles / locations to search. Set them in Profile first.")

    existing_keys = {doc["dedupe_key"] async for doc in db.jobs.find({}, {"dedupe_key": 1})}
    created = []
    errors = []

    for role, location in combos:
        try:
            jsearch_results, adzuna_results = await asyncio.gather(
                job_search_service.search_jsearch(role, location),
                job_search_service.search_adzuna(role, location),
            )
        except Exception as e:
            errors.append(f"{role} / {location}: {e}")
            continue

        for raw in [*jsearch_results, *adzuna_results]:
            key = domain.dedup_key(raw["title"], raw["company"], raw["location"])
            if key in existing_keys:
                continue
            existing_keys.add(key)
            doc = {
                "id": str(uuid.uuid4()),
                **raw,
                "dedupe_key": key,
                "h1b_signal": _score_h1b_signal(raw["description_text"], raw["company"]),
                "excluded_by_company_list": domain.is_excluded_company(raw["company"], exclude_list),
                "discovered_at": now_iso(),
            }
            await db.jobs.insert_one(dict(doc))
            created.append(doc)

    return {"created_count": len(created), "combos_searched": len(combos), "errors": errors}


@api_router.get("/jobs")
async def list_jobs(location: Optional[str] = None, keyword: Optional[str] = None,
                     h1b_signal: Optional[bool] = None, excluded: Optional[bool] = None):
    query = {}
    if location:
        query["location_query"] = location
    if excluded is not None:
        query["excluded_by_company_list"] = excluded
    if h1b_signal is not None:
        query["h1b_signal.employer_seen_in_uscis_data"] = h1b_signal
    if keyword:
        query["$or"] = [
            {"title": {"$regex": keyword, "$options": "i"}},
            {"company": {"$regex": keyword, "$options": "i"}},
        ]
    docs = await db.jobs.find(query, {"_id": 0}).sort("discovered_at", -1).to_list(500)
    return docs


@api_router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    doc = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Job not found")
    return doc


# ---------- Applications ----------

class ApplicationCreate(BaseModel):
    job_id: Optional[str] = None
    source_portal: Optional[str] = "manual"
    company: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None
    jd_text: Optional[str] = None
    jd_url: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    applied: Optional[bool] = None


class ResumeBulletEdit(BaseModel):
    id: str
    original_text: str
    rewritten_text: str


class ResumeExperienceEdit(BaseModel):
    company: str
    title: str
    bullets: List[ResumeBulletEdit]


class ResumeEdit(BaseModel):
    summary: str
    experience: List[ResumeExperienceEdit]


class CoverLetterEdit(BaseModel):
    body: str


async def _get_application_or_404(app_id):
    doc = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Application not found")
    return doc


async def _maybe_mark_ready(app_id):
    doc = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if doc and doc.get("resume") and doc.get("cover_letter") and doc.get("status") in ("discovered", "generating"):
        await db.applications.update_one({"id": app_id}, {"$set": {"status": "ready", "updated_at": now_iso()}})


def _resume_to_render_bullets(resume_doc):
    bullets = []
    for exp in resume_doc.get("experience", []):
        for b in exp.get("bullets", []):
            bullets.append({"id": b["id"], "text": b.get("rewritten_text") or b.get("original_text", "")})
    return bullets


@api_router.post("/applications")
async def create_application(payload: ApplicationCreate):
    job = None
    if payload.job_id:
        job = await db.jobs.find_one({"id": payload.job_id}, {"_id": 0})
        if not job:
            raise HTTPException(404, "Job not found")
    doc = {
        "id": str(uuid.uuid4()),
        "job_id": payload.job_id,
        "source_portal": (job or {}).get("source") or payload.source_portal or "manual",
        "status": "discovered",
        "company": (job or {}).get("company") or payload.company or "",
        "title": (job or {}).get("title") or payload.title or "",
        "location": (job or {}).get("location") or payload.location or "",
        "jd_text": (job or {}).get("description_text") or payload.jd_text or "",
        "jd_url": (job or {}).get("url") or payload.jd_url,
        "resume": None,
        "cover_letter": None,
        "hiring_contact": None,
        "outreach": None,
        "referral": None,
        "tracking": {"applied": False, "applied_at": None, "linkedin_sent": False, "referral_asked": False},
        "interview": {"rounds": [], "prep_plan_md": None, "prep_generated_at": None},
        "notes": "",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    await db.applications.insert_one(dict(doc))
    return doc


@api_router.get("/applications")
async def list_applications(status: Optional[str] = None):
    query = {"status": status} if status else {}
    return await db.applications.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)


@api_router.get("/applications/{app_id}")
async def get_application(app_id: str):
    return await _get_application_or_404(app_id)


@api_router.patch("/applications/{app_id}")
async def update_application(app_id: str, payload: ApplicationUpdate):
    await _get_application_or_404(app_id)
    updates = {}
    if payload.status is not None:
        updates["status"] = payload.status
    if payload.notes is not None:
        updates["notes"] = payload.notes
    if payload.applied is not None:
        updates["tracking.applied"] = payload.applied
        updates["tracking.applied_at"] = now_iso() if payload.applied else None
    if updates:
        updates["updated_at"] = now_iso()
        await db.applications.update_one({"id": app_id}, {"$set": updates})
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/generate/resume")
async def generate_resume(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    profile = await get_profile_doc()
    job = {"title": app_doc["title"], "company": app_doc["company"], "description_text": app_doc["jd_text"]}
    try:
        llm_result = await llm_service.generate_resume(profile, job)
    except llm_service.LLMRefusalError as e:
        raise HTTPException(422, f"Resume generation was declined: {e.category or 'unknown reason'}")
    resume = {
        "summary": llm_result["summary"],
        "experience": domain.merge_resume_bullets(profile, llm_result["bullets"]),
        "generated_at": now_iso(),
        "edited_at": None,
    }
    status = "generating" if app_doc["status"] == "discovered" else app_doc["status"]
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"resume": resume, "status": status, "updated_at": now_iso()}}
    )
    await _maybe_mark_ready(app_id)
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/generate/cover-letter")
async def generate_cover_letter(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    profile = await get_profile_doc()
    job = {"title": app_doc["title"], "company": app_doc["company"], "description_text": app_doc["jd_text"]}
    try:
        body = await llm_service.generate_cover_letter(profile, job)
    except llm_service.LLMRefusalError as e:
        raise HTTPException(422, f"Cover letter generation was declined: {e.category or 'unknown reason'}")
    cover_letter = {
        "body": body,
        "word_count": domain.word_count(body),
        "generated_at": now_iso(),
        "edited_at": None,
    }
    status = "generating" if app_doc["status"] == "discovered" else app_doc["status"]
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"cover_letter": cover_letter, "status": status, "updated_at": now_iso()}}
    )
    await _maybe_mark_ready(app_id)
    return await _get_application_or_404(app_id)


@api_router.put("/applications/{app_id}/resume")
async def save_resume_edit(app_id: str, payload: ResumeEdit):
    app_doc = await _get_application_or_404(app_id)
    resume = payload.model_dump()
    resume["generated_at"] = (app_doc.get("resume") or {}).get("generated_at")
    resume["edited_at"] = now_iso()
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"resume": resume, "updated_at": now_iso()}}
    )
    return await _get_application_or_404(app_id)


@api_router.put("/applications/{app_id}/cover-letter")
async def save_cover_letter_edit(app_id: str, payload: CoverLetterEdit):
    app_doc = await _get_application_or_404(app_id)
    cover_letter = {
        "body": payload.body,
        "word_count": domain.word_count(payload.body),
        "generated_at": (app_doc.get("cover_letter") or {}).get("generated_at"),
        "edited_at": now_iso(),
    }
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"cover_letter": cover_letter, "updated_at": now_iso()}}
    )
    return await _get_application_or_404(app_id)


@api_router.get("/applications/{app_id}/download/resume")
async def download_resume(app_id: str):
    doc = await _get_application_or_404(app_id)
    resume = doc.get("resume")
    if not resume:
        raise HTTPException(400, "No resume generated yet for this application")
    profile = await get_profile_doc()
    md = docgen.resume_json_to_markdown(
        profile, {"summary": resume.get("summary"), "bullets": _resume_to_render_bullets(resume)}
    )
    content = docgen.markdown_to_docx(md)
    filename = f"resume_{doc.get('company', '')}_{doc.get('title', '')}.docx".replace(" ", "_")
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@api_router.get("/applications/{app_id}/download/cover-letter")
async def download_cover_letter(app_id: str):
    doc = await _get_application_or_404(app_id)
    cover_letter = doc.get("cover_letter")
    if not cover_letter:
        raise HTTPException(400, "No cover letter generated yet for this application")
    content = docgen.markdown_to_docx(cover_letter.get("body", ""), title="Cover Letter")
    filename = f"cover_letter_{doc.get('company', '')}_{doc.get('title', '')}.docx".replace(" ", "_")
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------- Outreach ----------

class ContactSet(BaseModel):
    name: str
    title: Optional[str] = None


@api_router.post("/applications/{app_id}/contact")
async def set_hiring_contact(app_id: str, payload: ContactSet):
    await _get_application_or_404(app_id)
    hiring_contact = {"name": payload.name, "title": payload.title, "linkedin_url_guess": None, "found_at": None}
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"hiring_contact": hiring_contact, "updated_at": now_iso()}}
    )
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/find-contact")
async def find_contact(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    contact = app_doc.get("hiring_contact")
    if not contact or not contact.get("name"):
        raise HTTPException(400, "Set a hiring contact name first")
    try:
        result_text = await llm_service.find_linkedin_profile(contact["name"], app_doc["company"])
    except llm_service.LLMRefusalError as e:
        raise HTTPException(422, f"Profile lookup was declined: {e.category or 'unknown reason'}")
    contact = {**contact, "linkedin_url_guess": result_text, "found_at": now_iso()}
    await db.applications.update_one({"id": app_id}, {"$set": {"hiring_contact": contact, "updated_at": now_iso()}})
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/generate/outreach")
async def generate_outreach(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    profile = await get_profile_doc()
    job = {"title": app_doc["title"], "company": app_doc["company"], "description_text": app_doc["jd_text"]}
    contact_name = (app_doc.get("hiring_contact") or {}).get("name")
    try:
        message = await llm_service.generate_linkedin_outreach(profile, job, contact_name)
    except llm_service.LLMRefusalError as e:
        raise HTTPException(422, f"Outreach generation was declined: {e.category or 'unknown reason'}")
    outreach = {"linkedin_message_draft": message, "generated_at": now_iso(), "sent": False, "sent_at": None}
    await db.applications.update_one({"id": app_id}, {"$set": {"outreach": outreach, "updated_at": now_iso()}})
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/outreach/mark-sent")
async def mark_outreach_sent(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    if not app_doc.get("outreach"):
        raise HTTPException(400, "No outreach drafted yet")
    await db.applications.update_one(
        {"id": app_id},
        {"$set": {
            "outreach.sent": True,
            "outreach.sent_at": now_iso(),
            "tracking.linkedin_sent": True,
            "updated_at": now_iso(),
        }},
    )
    return await _get_application_or_404(app_id)


# ---------- Connections & Referral ----------

@api_router.post("/connections/import")
async def import_connections(file: UploadFile = File(...)):
    content = await file.read()
    rows = csv_import.parse_connections_csv(content)
    imported = 0
    for row in rows:
        if row["linkedin_url"]:
            existing = await db.connections.find_one({"linkedin_url": row["linkedin_url"]})
            if existing:
                await db.connections.update_one({"linkedin_url": row["linkedin_url"]}, {"$set": row})
            else:
                await db.connections.insert_one(dict(row))
                imported += 1
        else:
            await db.connections.insert_one(dict(row))
            imported += 1
    companies_seen = len({r["company"] for r in rows if r["company"]})
    return {"imported": imported, "total_rows": len(rows), "companies_seen": companies_seen}


@api_router.get("/connections")
async def list_connections(company: Optional[str] = None):
    query = {}
    if company:
        query["company"] = {"$regex": re.escape(company), "$options": "i"}
    return await db.connections.find(query, {"_id": 0}).sort("full_name", 1).to_list(1000)


@api_router.post("/applications/{app_id}/referral/match")
async def match_referral_connections(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    connections = await db.connections.find({}, {"_id": 0}).to_list(2000)
    return [c for c in connections if domain.companies_match(c.get("company"), app_doc.get("company"))]


class ReferralGenerateRequest(BaseModel):
    connection_id: str


@api_router.post("/applications/{app_id}/referral/generate")
async def generate_referral(app_id: str, payload: ReferralGenerateRequest):
    app_doc = await _get_application_or_404(app_id)
    connection = await db.connections.find_one({"id": payload.connection_id}, {"_id": 0})
    if not connection:
        raise HTTPException(404, "Connection not found")
    profile = await get_profile_doc()
    job = {"title": app_doc["title"], "company": app_doc["company"], "description_text": app_doc["jd_text"]}
    try:
        message = await llm_service.generate_referral_message(profile, job, connection)
    except llm_service.LLMRefusalError as e:
        raise HTTPException(422, f"Referral message generation was declined: {e.category or 'unknown reason'}")
    referral = {
        "connection_id": connection["id"],
        "message_draft": message,
        "generated_at": now_iso(),
        "asked": False,
        "asked_at": None,
    }
    await db.applications.update_one({"id": app_id}, {"$set": {"referral": referral, "updated_at": now_iso()}})
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/referral/mark-asked")
async def mark_referral_asked(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    if not app_doc.get("referral"):
        raise HTTPException(400, "No referral drafted yet")
    await db.applications.update_one(
        {"id": app_id},
        {"$set": {
            "referral.asked": True,
            "referral.asked_at": now_iso(),
            "tracking.referral_asked": True,
            "updated_at": now_iso(),
        }},
    )
    return await _get_application_or_404(app_id)


# ---------- Interview ----------

class InterviewRoundCreate(BaseModel):
    date: Optional[str] = None
    round_type: Optional[str] = None
    notes: Optional[str] = None


class InterviewRoundUpdate(BaseModel):
    date: Optional[str] = None
    round_type: Optional[str] = None
    notes: Optional[str] = None


@api_router.post("/applications/{app_id}/interview/round")
async def add_interview_round(app_id: str, payload: InterviewRoundCreate):
    app_doc = await _get_application_or_404(app_id)
    round_doc = {
        "id": str(uuid.uuid4()),
        "date": payload.date,
        "round_type": payload.round_type,
        "notes": payload.notes or "",
    }
    rounds = (app_doc.get("interview") or {}).get("rounds", []) + [round_doc]
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"interview.rounds": rounds, "updated_at": now_iso()}}
    )
    return await _get_application_or_404(app_id)


@api_router.patch("/applications/{app_id}/interview/round/{round_id}")
async def update_interview_round(app_id: str, round_id: str, payload: InterviewRoundUpdate):
    app_doc = await _get_application_or_404(app_id)
    rounds = (app_doc.get("interview") or {}).get("rounds", [])
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    new_rounds = []
    found = False
    for r in rounds:
        if r["id"] == round_id:
            found = True
            r = {**r, **updates}
        new_rounds.append(r)
    if not found:
        raise HTTPException(404, "Interview round not found")
    await db.applications.update_one(
        {"id": app_id}, {"$set": {"interview.rounds": new_rounds, "updated_at": now_iso()}}
    )
    return await _get_application_or_404(app_id)


@api_router.post("/applications/{app_id}/interview/generate-prep")
async def generate_interview_prep_route(app_id: str):
    app_doc = await _get_application_or_404(app_id)
    profile = await get_profile_doc()
    job = {"title": app_doc["title"], "company": app_doc["company"], "description_text": app_doc["jd_text"]}
    try:
        reddit_snippets = await reddit_service.search_interview_experiences(app_doc["company"], app_doc["title"])
    except Exception:
        reddit_snippets = []
    try:
        prep_md = await llm_service.generate_interview_prep(profile, job, reddit_snippets)
    except llm_service.LLMRefusalError as e:
        raise HTTPException(422, f"Prep plan generation was declined: {e.category or 'unknown reason'}")
    await db.applications.update_one(
        {"id": app_id},
        {"$set": {
            "interview.prep_plan_md": prep_md,
            "interview.prep_generated_at": now_iso(),
            "updated_at": now_iso(),
        }},
    )
    return await _get_application_or_404(app_id)


# ---------- Tracking / dashboard ----------

@api_router.get("/stats")
async def stats():
    return {
        "jobs_discovered": await db.jobs.count_documents({}),
        "applications": await db.applications.count_documents({}),
        "applied": await db.applications.count_documents({"tracking.applied": True}),
        "interviewing": await db.applications.count_documents({"status": "interviewing"}),
    }


# ---------- Root ----------

@api_router.get("/")
async def root():
    return {"message": "Job Application Assistant API"}


app.include_router(api_router)

cors_origins = os.environ.get("CORS_ORIGINS", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
