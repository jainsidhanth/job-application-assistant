"""Pure, deterministic domain logic and seed data. No DB, no LLM, no HTTP calls here."""
import hashlib
import re
import uuid

LOCATIONS = ["nyc", "boston", "remote"]

NEGATIVE_SPONSORSHIP_PHRASES = [
    "not able to sponsor",
    "unable to sponsor",
    "no sponsorship",
    "not provide sponsorship",
    "does not provide sponsorship",
    "without sponsorship",
    "must be authorized to work",
    "not eligible for visa sponsorship",
    "unable to provide visa sponsorship",
    "cannot sponsor",
    "will not sponsor",
    "no visa sponsorship",
    "u.s. citizens only",
    "us citizens only",
    "must be a us citizen",
]


def expand_role_location_combos(roles, locations):
    """Cross product of target roles x selected locations, e.g. for a /api/discover sweep."""
    roles = roles or []
    locations = locations or []
    return [(role, loc) for role in roles for loc in locations]


def _normalize_for_key(text):
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def dedup_key(title, company, location):
    raw = f"{_normalize_for_key(title)}|{_normalize_for_key(company)}|{_normalize_for_key(location)}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def is_excluded_company(company, exclude_list):
    company_norm = _normalize_for_key(company)
    return any(company_norm == _normalize_for_key(x) for x in (exclude_list or []) if x)


def companies_match(a, b):
    return bool(a) and bool(b) and _normalize_for_key(a) == _normalize_for_key(b)


def scan_negative_sponsorship_phrases(jd_text):
    text = (jd_text or "").lower()
    return [phrase for phrase in NEGATIVE_SPONSORSHIP_PHRASES if phrase in text]


def word_count(text):
    return len((text or "").split())


def merge_resume_bullets(profile, llm_bullets):
    """Merge Claude's rewritten bullets (flat, keyed by id) back into the profile's
    per-experience structure, so the stored resume keeps original_text alongside
    rewritten_text for the editable preview."""
    rewritten = {b["id"]: b["text"] for b in llm_bullets}
    experience = []
    for exp in profile.get("work_experience", []):
        bullets = [
            {
                "id": b["id"],
                "original_text": b["text"],
                "rewritten_text": rewritten.get(b["id"], b["text"]),
            }
            for b in exp.get("bullets", [])
        ]
        experience.append({
            "company": exp.get("company"),
            "title": exp.get("title"),
            "bullets": bullets,
        })
    return experience


def _bullets(*texts):
    return [{"id": str(uuid.uuid4()), "text": t} for t in texts]


# Seeded from Sidhanth's actual resume (SidhanthJain_Resume_DataScience.pdf) so the Profile
# tab has real starting data instead of empty forms. All of it stays editable in the UI.
DEFAULT_PROFILE = {
    "id": "default",
    "name": "Sidhanth Jain",
    "email": "mailme.jainsidhanth@gmail.com",
    "phone": "(774) 519 8543",
    "linkedin_url": "linkedin.com/in/sidhanth-jain",
    "location_base": "",
    "professional_summary": (
        "Data Scientist with strong data engineering expertise, specializing in "
        "production-grade data pipelines, machine learning, and scalable analytical "
        "platforms. Experienced in building interpretable models and delivering reliable "
        "data products used for high-impact, real-world decision-making."
    ),
    "target_roles": [],
    "locations": [],
    "skills": [
        {
            "category": "Programming Language & Modelling",
            "items": ["Python", "R", "SQL", "C#", "Statistical Modelling",
                       "Predictive Modelling", "Spatio-temporal Analysis"],
        },
        {
            "category": "Database & Warehousing",
            "items": ["Snowflake", "Databricks", "Dimension Modelling ETL", "SSIS",
                       "Azure Synapse", "Teradata", "Redshift", "NodeRed"],
        },
        {
            "category": "Automation & Cloud Technologies",
            "items": ["Power BI", "Tableau", "BIML", "Quicksight", "AWS", "GCP", "Azure",
                       "Git", "CI/CD"],
        },
        {
            "category": "Leadership Skills",
            "items": ["Team management", "Stakeholder Engagement", "Strategic Decision-Making"],
        },
    ],
    "work_experience": [
        {
            "id": str(uuid.uuid4()),
            "company": "Micron Technology",
            "title": "Data Scientist – SDE II",
            "start_date": "2024-07",
            "end_date": None,
            "current": True,
            "bullets": _bullets(
                "Designed and deployed AI-driven scheduling and optimization systems to "
                "manage large-scale lot movements and resolve action conflicts, reducing "
                "cycle-time delays and eliminating 3,000+ instances of manual intervention.",
                "Co-developed the AIM (Artificial Intelligent Manufacturing) platform, "
                "integrating machine learning and deep learning models (LLMs, CNNs, DNNs, "
                "DCNs) to autonomously resolve complex operational blockages and analyse "
                "50,000+ entities in production.",
                "Built and operated production-grade REST APIs and real-time data pipelines "
                "connecting web applications, SQL/MongoDB, and ML models at scale (200+ API "
                "calls/min), with validation, monitoring, and alerting.",
                "Currently contributing to a GenAI initiative using Azure AI Studio, focusing "
                "on data modelling for LLM inputs, structured prompt pipelines, and "
                "evaluation/monitoring frameworks as part of a POC transitioning toward pilot "
                "deployment.",
            ),
        },
        {
            "id": str(uuid.uuid4()),
            "company": "Micron Technology",
            "title": "Data Science Intern",
            "start_date": "2023-05",
            "end_date": "2023-12",
            "current": False,
            "bullets": _bullets(
                "Performed statistical analysis and feature discovery on large-scale "
                "manufacturing datasets to identify 13 critical yield determinants, enabling "
                "Line Operations teams to improve process decisions and deliver ~$200K in "
                "annual cost savings.",
                "Developed an integrated statistical solution for lot quantity management, "
                "applying data-driven controls to reduce error variance by 80%, halve "
                "material waste, and improve supply chain precision by 20%, resulting in "
                "$350K+ annual savings.",
                "Built and evaluated machine learning forecasting models (XGBoost, Random "
                "Forest) to predict product line yield, improving prediction accuracy by 16% "
                "and reducing estimation errors by 50%, directly supporting throughput "
                "planning and capacity decisions.",
            ),
        },
        {
            "id": str(uuid.uuid4()),
            "company": "Hexanika",
            "title": "Data Science Intern",
            "start_date": "2022-03",
            "end_date": "2022-06",
            "current": False,
            "bullets": _bullets(
                "Architected and deployed a scalable OCR and data pipeline for a large "
                "enterprise client (Citi Bank), enabling extraction and analysis of insights "
                "from trillions of unstructured data points and reducing manual processing "
                "effort by 70%.",
                "Developed NLP-based entity resolution workflows, including fuzzy "
                "name-matching algorithms, to improve record linkage accuracy by 40% and "
                "reduce end-to-end data processing time from 5 hours to under 2 minutes.",
                "Led the development of an NLP-driven data alignment solution to support "
                "migration from Teradata to AWS Redshift, collaborating with business and "
                "product teams to ensure scalability and achieving a 32% improvement in "
                "cross-platform data consistency.",
            ),
        },
        {
            "id": str(uuid.uuid4()),
            "company": "TORM Shipping India Ltd.",
            "title": "Assistant Business Intelligence Developer",
            "start_date": "2019-08",
            "end_date": "2022-02",
            "current": False,
            "bullets": _bullets(
                "Designed and deployed a real-time reconciliation and alerting dashboard to "
                "detect approval workflow anomalies, significantly accelerating issue "
                "resolution and saving 200+ hours of operational effort per month.",
                "Leveraged statistical analytics and visualization to develop "
                "high-performance OLAP cubes, providing the Performance team with dynamic "
                "Tableau dashboard, which played a pivotal role in reducing sulphur emissions "
                "by 1% yearly.",
                "Engineered and optimized automated ETL pipelines to process and manage "
                "200M+ records, improving data availability and reducing data access latency "
                "by 40%.",
            ),
        },
    ],
    "education": [
        {
            "id": str(uuid.uuid4()),
            "school": "Worcester Polytechnic Institute, Massachusetts",
            "degree": "Master of Science",
            "field": "Data Science",
            "gpa": "4.0/4.0",
            "start_date": "2022-08",
            "grad_date": "2024-05",
            "courses": ["Information Retrieval", "Machine Learning",
                        "Statistical Methods for Data Science", "Business Applications in ML",
                        "Business Intelligence"],
        },
        {
            "id": str(uuid.uuid4()),
            "school": "Thadomal Shahani Engineering College, University of Mumbai",
            "degree": "Bachelor of Engineering",
            "field": "Information Technology",
            "gpa": "3.3/4.0",
            "start_date": "2015-08",
            "grad_date": "2019-05",
            "courses": ["Data Structures & Algorithm", "Advance Database Management Systems",
                        "Software Project Management", "Cloud Computing"],
        },
    ],
    "salary_expectation": {"min": None, "max": None, "currency": "USD"},
    "work_preference": None,
    "open_to_relocate": None,
    "total_years_experience": None,
    "company_exclude_list": ["Micron Technology"],
    "resume_template": {
        "uploaded": False,
        "filename": None,
        "content_b64": None,
        "uploaded_at": None,
    },
}
