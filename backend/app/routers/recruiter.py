import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import require_role
from app.db import get_db
from app.models import Job, Resume, User
from app.routers.jobs import serialize
from app.schemas import JobCreate
from app.services import engine, matching, skilldict

router = APIRouter(prefix="/recruiter", tags=["recruiter"])
log = logging.getLogger("careercopilot.recruiter")
recruiter_only = require_role("recruiter", "admin")


@router.get("/jobs")
def my_jobs(db: Session = Depends(get_db), user: User = Depends(recruiter_only)):
    rows = db.scalars(select(Job).where(Job.owner_id == user.id).order_by(Job.id.desc())).all()
    return {"items": [serialize(job) for job in rows], "count": len(rows)}


@router.post("/jobs", status_code=201)
def create_job(payload: JobCreate, db: Session = Depends(get_db), user: User = Depends(recruiter_only)):
    skills = skilldict.normalize_list(payload.skills or skilldict.extract(payload.jd_text or ""))
    job = Job(
        source="recruiter", source_id=f"rec-{user.id}-{int(__import__('time').time())}",
        title=payload.title.strip()[:290], company=(payload.company or user.name)[:290],
        location=payload.location[:190], country=payload.country[:90],
        is_remote=payload.is_remote, visa_sponsorship=payload.visa_sponsorship,
        salary_min=payload.salary_min, salary_max=payload.salary_max, currency=payload.currency[:9],
        jd_text=payload.jd_text[:8000], skills=skills, min_exp_years=payload.min_exp_years,
        education=payload.education[:110], url=payload.url[:900], owner_id=user.id,
        active=True, posted_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    count = engine.recompute_matches_for_all(db)
    log.info("recruiter_job_created", extra={"extra_fields": {"job_id": job.id, "rematched": count}})
    return {"job": serialize(job), "rematched": count}


@router.get("/jobs/{job_id}/candidates")
def candidates(job_id: int, db: Session = Depends(get_db), user: User = Depends(recruiter_only)):
    from app.models import Match

    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.owner_id not in (None, user.id) and user.role != "admin":
        raise HTTPException(status_code=403, detail="This job belongs to another recruiter")
    matches = db.scalars(select(Match).where(Match.job_id == job.id)).all()
    owner_ids = {m.user_id for m in matches}
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(owner_ids or [-1]))).all()}
    out = []
    for match in sorted(matches, key=lambda m: m.match_score, reverse=True):
        candidate = users.get(match.user_id)
        if candidate is None or candidate.role != "jobseeker":
            continue
        resume = engine.latest_resume(db, candidate)
        parsed = (resume.parsed_json or {}) if resume else {}
        out.append({
            "candidate_id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "years_experience": matching.user_years(parsed, candidate.exp_years or 0),
            "match_score": match.match_score,
            "matched_skills": match.matched_skills or [],
            "missing_skills": match.missing_skills or [],
            "ats_score": resume.ats_score if resume else None,
            "resume_id": resume.id if resume else None,
            "location": (parsed.get("contact") or {}).get("location", ""),
        })
    return {"job": serialize(job), "items": out, "count": len(out)}
