"""JSearch (RapidAPI) + Adzuna job search calls, normalized to a common shape.

Neither function computes h1b_signal or excluded_by_company_list — that's the caller's
job (server.py's /api/discover route), since it needs domain.py + h1b_data.py together.
"""
import os
import httpx

LOCATION_QUERY_MAP = {"nyc": "New York, NY", "boston": "Boston, MA", "remote": "Remote"}


def _normalize(source, external_id, title, company, location, remote_type,
               description_text, url, salary_text, posted_date, role_query, location_query):
    return {
        "source": source,
        "external_id": external_id,
        "title": title or "",
        "company": company or "",
        "location": location or "",
        "remote_type": remote_type,
        "description_text": description_text or "",
        "url": url,
        "salary_text": salary_text,
        "posted_date": posted_date,
        "role_query": role_query,
        "location_query": location_query,
    }


async def search_jsearch(role, location, role_query=None, location_query=None):
    api_key = os.environ.get("JSEARCH_API_KEY")
    if not api_key:
        return []
    host = os.environ.get("JSEARCH_API_HOST", "jsearch.p.rapidapi.com")
    params = {"num_pages": "1"}
    if location == "remote":
        params["query"] = role
        params["remote_jobs_only"] = "true"
    else:
        params["query"] = f"{role} in {LOCATION_QUERY_MAP.get(location, location)}"

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            f"https://{host}/search",
            params=params,
            headers={"X-RapidAPI-Key": api_key, "X-RapidAPI-Host": host},
        )
        resp.raise_for_status()
        data = resp.json()

    results = []
    for j in data.get("data") or []:
        loc_parts = [p for p in [j.get("job_city"), j.get("job_state")] if p]
        loc = ", ".join(loc_parts) if loc_parts else (j.get("job_country") or "")
        if j.get("job_is_remote"):
            loc = f"Remote{' · ' + loc if loc else ''}"
        salary_text = None
        if j.get("job_min_salary") or j.get("job_max_salary"):
            currency = j.get("job_salary_currency") or ""
            salary_text = f"{currency} {j.get('job_min_salary') or ''}-{j.get('job_max_salary') or ''}".strip()
        results.append(_normalize(
            source="jsearch",
            external_id=j.get("job_id"),
            title=j.get("job_title"),
            company=j.get("employer_name"),
            location=loc,
            remote_type="remote" if j.get("job_is_remote") else None,
            description_text=j.get("job_description"),
            url=j.get("job_apply_link"),
            salary_text=salary_text,
            posted_date=j.get("job_posted_at_datetime_utc"),
            role_query=role_query or role,
            location_query=location_query or location,
        ))
    return results


async def search_adzuna(role, location, role_query=None, location_query=None):
    app_id = os.environ.get("ADZUNA_APP_ID")
    app_key = os.environ.get("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        return []
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": 20,
        "content-type": "application/json",
    }
    if location == "remote":
        params["what"] = f"{role} remote"
    else:
        params["what"] = role
        params["where"] = LOCATION_QUERY_MAP.get(location, location)

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            "https://api.adzuna.com/v1/api/jobs/us/search/1",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

    results = []
    for j in data.get("results") or []:
        salary_text = None
        if j.get("salary_min") or j.get("salary_max"):
            salary_text = f"${j.get('salary_min') or ''}-${j.get('salary_max') or ''}"
        results.append(_normalize(
            source="adzuna",
            external_id=str(j.get("id")),
            title=j.get("title"),
            company=(j.get("company") or {}).get("display_name"),
            location=(j.get("location") or {}).get("display_name"),
            remote_type="remote" if location == "remote" else None,
            description_text=j.get("description"),
            url=j.get("redirect_url"),
            salary_text=salary_text,
            posted_date=j.get("created"),
            role_query=role_query or role,
            location_query=location_query or location,
        ))
    return results
