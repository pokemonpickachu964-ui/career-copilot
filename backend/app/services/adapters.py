"""Job-board adapters. No key needed for Remotive and Arbeitnow; failures never break the app."""
import html
import logging
import re
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Job
from app.services import skilldict
from app.services.links import clean_url

log = logging.getLogger("careercopilot.adapters")
TIMEOUT = 8.0
TAG_RE = re.compile(r"<[^>]+>")


def clean_html(raw: str) -> str:
    text = TAG_RE.sub(" ", raw or "")
    return re.sub(r"\s{2,}", " ", html.unescape(text)).strip()[:6000]


def _dt(value: str | None):
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def remotive_row(item: dict) -> dict:
    """Map one Remotive payload item to a Job row (kept separate so it is testable offline)."""
    jd = clean_html(item.get("description", ""))
    return {
        "source": "remotive", "source_id": str(item.get("id")),
        "title": item.get("title", "")[:290], "company": (item.get("company_name") or "")[:290],
        "location": (item.get("candidate_required_location") or "Remote")[:190],
        "country": "Remote", "is_remote": True, "visa_sponsorship": False,
        "currency": "", "jd_text": jd,
        "skills": skilldict.extract(jd), "min_exp_years": 0.0, "education": "",
        "url": clean_url(item.get("url")), "posted_at": _dt(item.get("publication_date")), "active": True,
    }


def fetch_remotive(limit: int = 30) -> list[dict]:
    response = httpx.get("https://remotive.com/api/remote-jobs", params={"limit": limit}, timeout=TIMEOUT)
    response.raise_for_status()
    return [remotive_row(item) for item in response.json().get("jobs", [])[:limit]]


def fetch_arbeitnow(limit: int = 30) -> list[dict]:
    response = httpx.get("https://www.arbeitnow.com/api/job-board-api", timeout=TIMEOUT)
    response.raise_for_status()
    jobs = []
    for item in response.json().get("data", [])[:limit]:
        jd = clean_html(item.get("description", ""))
        location = (item.get("location") or "")[:190]
        jobs.append({
            "source": "arbeitnow", "source_id": str(item.get("slug"))[:190],
            "title": item.get("title", "")[:290], "company": (item.get("company_name") or "")[:290],
            "location": location or "Germany", "country": "Germany",
            "is_remote": bool(item.get("remote")), "visa_sponsorship": False,
            "currency": "EUR", "jd_text": jd,
            "skills": skilldict.extract(jd) or (item.get("tags") or [])[:8],
            "min_exp_years": 0.0, "education": "", "url": clean_url(item.get("url")),
            "posted_at": datetime.fromtimestamp(item.get("created_at", 0) or 0, tz=timezone.utc),
            "active": True,
        })
    return jobs


def fetch_adzuna(query: str = "software engineer", country: str = "in", limit: int = 20) -> list[dict]:
    if not (settings.ADZUNA_APP_ID and settings.ADZUNA_API_KEY):
        return []
    response = httpx.get(f"https://api.adzuna.com/v1/api/jobs/{country}/search/1", timeout=TIMEOUT,
                         params={"app_id": settings.ADZUNA_APP_ID, "app_key": settings.ADZUNA_API_KEY,
                                 "what": query, "results_per_page": limit, "content-type": "application/json"})
    response.raise_for_status()
    jobs = []
    for item in response.json().get("results", [])[:limit]:
        jd = clean_html(item.get("description", ""))
        jobs.append({
            "source": "adzuna", "source_id": str(item.get("id")),
            "title": (item.get("title") or "")[:290], "company": ((item.get("company") or {}).get("display_name") or "")[:290],
            "location": ((item.get("location") or {}).get("display_name") or "")[:190],
            "country": country.upper(), "is_remote": "remote" in jd.lower(), "visa_sponsorship": False,
            "salary_min": item.get("salary_min"), "salary_max": item.get("salary_max"), "currency": "",
            "jd_text": jd, "skills": skilldict.extract(jd), "min_exp_years": 0.0, "education": "",
            "url": clean_url(item.get("redirect_url")), "posted_at": _dt(item.get("created")), "active": True,
        })
    return jobs


def fetch_jsearch(query: str = "software engineer in India") -> list[dict]:
    if not settings.JSEARCH_API_KEY:
        return []
    response = httpx.get("https://jsearch.p.rapidapi.com/search", timeout=TIMEOUT,
                         headers={"X-RapidAPI-Key": settings.JSEARCH_API_KEY,
                                  "X-RapidAPI-Host": "jsearch.p.rapidapi.com"},
                         params={"query": query, "num_pages": 1})
    response.raise_for_status()
    jobs = []
    for item in response.json().get("data", [])[:20]:
        jd = clean_html(item.get("job_description", ""))
        jobs.append({
            "source": "jsearch", "source_id": str(item.get("job_id")),
            "title": (item.get("job_title") or "")[:290], "company": (item.get("employer_name") or "")[:290],
            "location": f"{item.get('job_city') or ''}, {item.get('job_country') or ''}".strip(", ")[:190],
            "country": item.get("job_country") or "", "is_remote": bool(item.get("job_is_remote")),
            "visa_sponsorship": False, "currency": item.get("job_salary_currency") or "",
            "jd_text": jd, "skills": skilldict.extract(jd), "min_exp_years": 0.0, "education": "",
            "url": clean_url(item.get("job_apply_link")),
            "posted_at": datetime.fromtimestamp(item.get("job_posted_at_timestamp") or 0, tz=timezone.utc),
            "active": True,
        })
    return jobs


SOURCES = {"remotive": fetch_remotive, "arbeitnow": fetch_arbeitnow,
           "adzuna": fetch_adzuna, "jsearch": fetch_jsearch}


def sync(db: Session, sources: list[str] | None = None) -> dict:
    """Fetch on demand only; each source is isolated so one failure cannot stop the rest."""
    report: dict[str, dict] = {}
    for name in sources or list(SOURCES):
        fetcher = SOURCES.get(name)
        if fetcher is None:
            report[name] = {"status": "unknown source", "added": 0, "updated": 0}
            continue
        try:
            fetched = fetcher()
        except Exception as exc:  # noqa: BLE001 - network failures are expected
            log.warning("adapter_failed", extra={"extra_fields": {"source": name, "error": type(exc).__name__}})
            report[name] = {"status": f"unreachable ({type(exc).__name__})", "added": 0, "updated": 0}
            continue
        added = updated = 0
        for data in fetched:
            row = db.query(Job).filter(Job.source == data["source"], Job.source_id == data["source_id"]).first()
            if row is None:
                db.add(Job(owner_id=None, **data))
                added += 1
            else:
                for field, value in data.items():
                    setattr(row, field, value)
                updated += 1
        db.commit()
        report[name] = {"status": "ok", "added": added, "updated": updated}
    return report
