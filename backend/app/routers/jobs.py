import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth import current_user, require_role
from app.db import get_db
from app.models import Job, Match, User
from app.schemas import JobOut
from app.services import engine, links, matching

router = APIRouter(prefix="/jobs", tags=["jobs"])
LIVE_SOURCES = {"simplify-newgrad", "remotive", "arbeitnow", "adzuna", "jsearch"}
log = logging.getLogger("careercopilot.jobs")


def serialize(job: Job, match: Match | None = None) -> dict:
    data = JobOut(
        id=job.id, source=job.source, source_id=job.source_id, title=job.title, company=job.company,
        location=job.location, country=job.country, is_remote=bool(job.is_remote),
        visa_sponsorship=bool(job.visa_sponsorship), salary_min=job.salary_min, salary_max=job.salary_max,
        currency=job.currency or "", jd_text=job.jd_text or "", skills=job.skills or [],
        min_exp_years=job.min_exp_years or 0.0, education=job.education or "",
        url=links.clean_url(job.url),
        posted_at=job.posted_at.isoformat() if isinstance(job.posted_at, datetime) else None,
        active=bool(job.active),
    ).model_dump()
    data["host"] = links.host_of(data["url"])
    data["is_sample"] = job.source == "seed"
    data["is_live"] = job.source in LIVE_SOURCES
    data["detail_level"] = matching.detail_level(job)
    if match is not None:
        data["match_score"] = match.match_score
        data["matched_skills"] = match.matched_skills or []
        data["missing_skills"] = match.missing_skills or []
    return data


@router.get("")
def list_jobs(
    country: str | None = Query(default=None, max_length=80),
    remote: bool | None = Query(default=None),
    visa: bool | None = Query(default=None),
    real_only: bool = Query(default=False, description="hide the synthetic sample postings"),
    role: str | None = Query(default=None, max_length=120),
    experience: float | None = Query(default=None, ge=0, le=50),
    salary: float | None = Query(default=None, ge=0),
    source: str | None = Query(default=None, max_length=40),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    stmt = select(Job).where(Job.active.is_(True))
    if country:
        stmt = stmt.where(func.lower(Job.country) == country.lower().strip())
    if remote is not None:
        stmt = stmt.where(Job.is_remote.is_(remote))
    if visa is not None:
        stmt = stmt.where(Job.visa_sponsorship.is_(visa))
    if role:
        words = [w for w in role.replace(",", " ").split() if len(w) > 2][:5]
        clauses = [or_(Job.title.ilike(f"%{w}%"), Job.jd_text.ilike(f"%{w}%")) for w in words]
        stmt = stmt.where(or_(Job.title.ilike(f"%{role}%"), *clauses))
    if experience is not None:
        stmt = stmt.where(Job.min_exp_years <= experience)
    if salary is not None:
        stmt = stmt.where(or_(Job.salary_max >= salary, Job.salary_max.is_(None)))
    if source:
        stmt = stmt.where(Job.source == source)
    if real_only:
        stmt = stmt.where(Job.source != "seed")
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Job.posted_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    matches = {m.job_id: m for m in db.scalars(select(Match).where(Match.user_id == user.id)).all()}
    return {
        "items": [serialize(job, matches.get(job.id)) for job in rows],
        "total": total, "page": page, "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/facets")
def facets(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(Job).where(Job.active.is_(True))).all()
    countries = sorted({j.country for j in rows if j.country})
    sources = sorted({j.source for j in rows if j.source})
    return {"countries": countries, "sources": sources, "total": len(rows),
            "remote": sum(1 for j in rows if j.is_remote), "visa": sum(1 for j in rows if j.visa_sponsorship)}


@router.get("/{job_id}/apply")
def apply_redirect(job_id: int, db: Session = Depends(get_db)):
    """Send the browser straight to the employer's own listing.

    A plain anchor to this path works where `window.open` is blocked (sandboxed preview frames, popup
    blockers, mobile browsers), because it is a normal same-origin navigation that answers with a 302.
    """
    job = db.get(Job, job_id)
    if job is None or not job.active:
        raise HTTPException(status_code=404, detail="This posting is no longer available")
    target = links.clean_url(job.url)
    if not target:
        raise HTTPException(status_code=409, detail="This is a sample posting, so it has no external listing")
    log.info("apply_redirect", extra={"extra_fields": {
        "job_id": job.id, "host": links.host_of(target), "source": job.source}})
    return RedirectResponse(target, status_code=302)


@router.post("/sync")
def sync_jobs(db: Session = Depends(get_db), admin: User = Depends(require_role("admin"))):
    from app.services.adapters import sync

    report = sync(db)
    engine.recompute_matches_for_all(db)
    log.info("job_sync", extra={"extra_fields": {"sources": list(report)}})
    return {"report": report}


@router.get("/{job_id}")
def job_detail(job_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    job = db.get(Job, job_id)
    if job is None or not job.active:
        raise HTTPException(status_code=404, detail="Job not found")
    match = db.scalars(select(Match).where(Match.user_id == user.id, Match.job_id == job.id)).first()
    data = serialize(job, match)
    if match is not None:
        data["explain"] = engine.explain(match, job)
    return data


@router.get("/{job_id}/explain")
def explain_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    job = db.get(Job, job_id)
    if job is None or not job.active:
        raise HTTPException(status_code=404, detail="Job not found")
    match = db.scalars(select(Match).where(Match.user_id == user.id, Match.job_id == job.id)).first()
    if match is None:
        if engine.latest_resume(db, user) is None:
            raise HTTPException(status_code=409, detail="Upload a resume first so we can score this job for you.")
        engine.recompute_matches(db, user)
        match = db.scalars(select(Match).where(Match.user_id == user.id, Match.job_id == job.id)).first()
    return engine.explain(match, job)


@router.get("/market/info")
def market_info(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """What the real-postings feed currently holds."""
    from app.services import market

    live = db.scalar(select(func.count()).select_from(Job)
                     .where(Job.active.is_(True), Job.source != "seed")) or 0
    return {**market.info(), "active_in_db": live}


@router.post("/market/refresh")
def market_refresh(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Re-pull the live feed, upsert it and re-rank this user's matches."""
    from app.seed_db import seed_market
    from app.services import market

    result = market.refresh()
    if not result.get("ok"):
        return {"ok": False, "reason": result.get("reason", "feed unavailable"), **market.info()}
    added = seed_market(db)
    engine.recompute_matches(db, user)
    active = db.scalar(select(func.count()).select_from(Job)
                       .where(Job.active.is_(True), Job.source != "seed")) or 0
    log.info("market_refresh", extra={"extra_fields": {"added": added, "active": active}})
    return {"ok": True, "added": added, "count": result.get("count"),
            "active_in_db": active, **market.info()}
