"""All Claude (Anthropic) calls: resume rewrite, cover letter, outreach drafts,
referral drafts, LinkedIn profile lookup (web search), interview prep.

Model split: CLAUDE_MODEL_RESUME (Opus 5 by default) for the resume rewrite only -
the highest-stakes output. CLAUDE_MODEL (Sonnet 5 by default) for everything else.
Neither model accepts temperature/top_p/top_k (both reject non-default sampling
params), so none are set here - style is steered entirely through prompting.
"""
import json
import os
import re

from anthropic import AsyncAnthropic

MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5")
MODEL_RESUME = os.environ.get("CLAUDE_MODEL_RESUME", "claude-opus-5")
client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search"}


class LLMRefusalError(Exception):
    """Raised when Claude's safety classifiers decline a request (stop_reason == 'refusal')."""

    def __init__(self, category):
        self.category = category
        super().__init__(f"Claude declined the request (category: {category})")


def _sanitize(text):
    if not text:
        return text
    return text.replace("—", "-").replace("–", "-")


def _text_of(resp):
    if resp.stop_reason == "refusal":
        category = getattr(resp.stop_details, "category", None) if resp.stop_details else None
        raise LLMRefusalError(category)
    parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
    return _sanitize("".join(parts))


async def _complete(system, prompt, *, model=None, max_tokens=2048, effort=None, tools=None):
    kwargs = {}
    if effort:
        kwargs["output_config"] = {"effort": effort}
    if tools:
        kwargs["tools"] = tools
    resp = await client.messages.create(
        model=model or MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        **kwargs,
    )
    return _text_of(resp)


async def _complete_json(system, prompt, *, model, schema, max_tokens=4096, effort=None):
    output_config = {"format": {"type": "json_schema", "schema": schema}}
    if effort:
        output_config["effort"] = effort
    resp = await client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_config=output_config,
    )
    text = _text_of(resp)
    return json.loads(text)


def _flatten_experience(profile):
    lines = []
    for exp in profile.get("work_experience", []):
        lines.append(f"\n{exp.get('title')} at {exp.get('company')}:")
        for b in exp.get("bullets", []):
            lines.append(f"  - {b.get('text')}")
    return "\n".join(lines)


def _job_description(job):
    return job.get("description_text") or job.get("jd_text") or ""


RESUME_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "bullets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "text": {"type": "string"},
                },
                "required": ["id", "text"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "bullets"],
    "additionalProperties": False,
}


async def generate_resume(profile, job):
    """Rewrite the professional summary and every experience bullet, keyed by bullet id."""
    system = (
        f"Act as a senior recruiter who screens 200 resumes daily. You are rewriting a candidate's "
        f"resume to target the {job.get('title')} role at {job.get('company')}. Replace every "
        f"responsibility with a measurable, quantified achievement. Cut anything generic. Make the "
        f"candidate's value impossible to ignore. Use ONLY facts already present in the candidate's "
        f"existing bullets and summary below - never invent metrics, tools, or experience that isn't "
        f"there. Never use em-dashes or en-dashes; always use a plain hyphen. Return ONLY valid JSON "
        f"matching the provided schema."
    )
    bullet_lines = []
    for exp in profile.get("work_experience", []):
        bullet_lines.append(f"\n{exp.get('title')} at {exp.get('company')}:")
        for b in exp.get("bullets", []):
            bullet_lines.append(f"  [{b.get('id')}] {b.get('text')}")
    prompt = f"""--- CANDIDATE PROFESSIONAL SUMMARY ---
{profile.get('professional_summary', '')}

--- CANDIDATE EXPERIENCE BULLETS (rewrite each one, keep the same id) ---
{''.join(bullet_lines)}

--- TARGET JOB DESCRIPTION ---
{_job_description(job)}

Rewrite the professional summary (2-3 sentences) and every bullet listed above, each as a measurable
achievement targeted at this specific role and company. Return exactly one entry per bullet id listed
above - do not add, remove, or merge bullets."""
    return await _complete_json(
        system, prompt, model=MODEL_RESUME, schema=RESUME_SCHEMA, max_tokens=4096
    )


def _word_count(text):
    return len((text or "").split())


async def generate_cover_letter(profile, job):
    """Hook-opening cover letter, hard-capped under 200 words (enforced + shorten-retry)."""
    system = (
        f"Write a cover letter for a {job.get('title')} role at {job.get('company')}. Open with a "
        f"hook - never 'I am applying for'. Connect the candidate's specific experience to the role's "
        f"exact stated needs. Close with confidence. Hard limit: under 200 words. Use ONLY facts from "
        f"the candidate's background below - never invent experience. Never use em-dashes or en-dashes; "
        f"always use a plain hyphen. Return the letter body only - no subject line, no placeholder "
        f"brackets like [Company Name]."
    )
    prompt = f"""--- CANDIDATE BACKGROUND ---
{profile.get('professional_summary', '')}
{_flatten_experience(profile)}

--- TARGET JOB DESCRIPTION ---
{_job_description(job)}"""
    body = await _complete(system, prompt, model=MODEL, max_tokens=1024, effort="medium")
    for _ in range(2):
        if _word_count(body) <= 200:
            break
        body = await _complete(
            system + " The previous draft was too long - shorten it while keeping the hook and the close.",
            prompt + f"\n\n--- PREVIOUS DRAFT (too long, {_word_count(body)} words) ---\n{body}",
            model=MODEL, max_tokens=1024, effort="medium",
        )
    return body


async def generate_linkedin_outreach(profile, job, contact_name=None):
    """Draft-only LinkedIn message to a named hiring contact. Never sent automatically."""
    who = contact_name or "the hiring manager or recruiter for this role"
    system = (
        "Draft a LinkedIn outreach message from a job candidate to a hiring contact. Open with a hook, "
        "not a generic greeting. Connect the candidate's specific experience to the role. Close with "
        "confidence and, where natural, propose a short call. Keep it under 120 words - this is a "
        "LinkedIn message, not an email. Never use em-dashes or en-dashes; always use a plain hyphen. "
        "This is a DRAFT the candidate will review and send manually - do not include a signature block "
        "or contact info."
    )
    prompt = f"""--- CANDIDATE BACKGROUND ---
{profile.get('professional_summary', '')}
{_flatten_experience(profile)}

--- TARGET ROLE ---
{job.get('title')} at {job.get('company')}

--- RECIPIENT ---
{who}

--- JOB DESCRIPTION EXCERPT ---
{_job_description(job)[:2000]}"""
    return await _complete(system, prompt, model=MODEL, max_tokens=512, effort="medium")


async def generate_referral_message(profile, job, connection):
    """Draft-only referral-ask message to a matched personal connection."""
    system = (
        "Draft a LinkedIn message from a job candidate to a personal connection, asking for a referral "
        "at the connection's company. Open with a direct, warm hook. Be specific about the role and why "
        "the candidate is a fit. Close with confidence and a clear, low-effort ask. Keep it under 120 "
        "words. Never use em-dashes or en-dashes; always use a plain hyphen. This is a DRAFT the "
        "candidate will review and send manually."
    )
    prompt = f"""--- CANDIDATE BACKGROUND ---
{profile.get('professional_summary', '')}

--- CONNECTION ---
Name: {connection.get('full_name')}
Their role: {connection.get('position')}
Company: {connection.get('company')}

--- TARGET ROLE ---
{job.get('title')} at {job.get('company')}

--- JOB DESCRIPTION EXCERPT ---
{_job_description(job)[:1500]}"""
    return await _complete(system, prompt, model=MODEL, max_tokens=512, effort="medium")


async def find_linkedin_profile(person_name, company):
    """Web-search (never scrape) for a likely public LinkedIn profile URL for a named contact."""
    system = (
        "You help a job seeker locate a person's likely public LinkedIn profile URL via web search. "
        "Never fabricate a URL - only report one you actually found via search, and say so plainly if "
        "you can't find one with reasonable confidence. Never use em-dashes or en-dashes; use a hyphen."
    )
    prompt = (
        f"Find the likely public LinkedIn profile URL for {person_name}, who appears to work at "
        f"{company} (named as a hiring contact on a job posting). Report the URL if found, or say "
        f"plainly that you could not find one."
    )
    return await _complete(
        system, prompt, model=MODEL, max_tokens=1024,
        tools=[{**WEB_SEARCH_TOOL, "max_uses": 3}],
    )


async def generate_interview_prep(profile, job, reddit_snippets=None):
    """Structured Markdown prep plan combining Reddit snippets (fetched separately) + live web search."""
    system = (
        "You are helping a candidate prepare for an interview. Combine the job description, the "
        "candidate's background, and the real interview experiences provided below into a structured "
        "prep plan in Markdown. Search the web for additional real interview questions or reported "
        "experiences for this specific company and role if useful. Never fabricate a specific reported "
        "question - only include ones found via search or provided below; clearly separate general prep "
        "advice from sourced material. Never use em-dashes or en-dashes; always use a plain hyphen."
    )
    reddit_block = "\n\n".join(
        f"[{s.get('subreddit')}] {s.get('title')}\n{s.get('body_excerpt')}"
        for s in (reddit_snippets or [])
    ) or "None found."
    prompt = f"""--- CANDIDATE BACKGROUND ---
{profile.get('professional_summary', '')}

--- TARGET ROLE ---
{job.get('title')} at {job.get('company')}

--- JOB DESCRIPTION ---
{_job_description(job)}

--- REDDIT SNIPPETS FOUND ---
{reddit_block}

Produce a prep plan in Markdown with these sections:
## Likely Topics
## Company-Specific Angles
## Real Reported Questions (Reddit + web)
## Questions to Ask Them"""
    return await _complete(
        system, prompt, model=MODEL, max_tokens=4096, effort="medium",
        tools=[{**WEB_SEARCH_TOOL, "max_uses": 4}],
    )
