from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_db
from app.models import Application, Feedback, Match, Resume, User
from app.services import engine

router = APIRouter(tags=["analytics"])


@router.get("/analytics/me")
def my_analytics(db: Session = Depends(get_db), user: User = Depends(current_user)):
    applications = db.scalars(select(Application).where(Application.user_id == user.id)).all()
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id)).all()
    matches = db.scalars(select(Match).where(Match.user_id == user.id)).all()
    feedback = db.scalars(select(Feedback).where(Feedback.user_id == user.id)).all()

    funnel = Counter(a.status for a in applications)
    funnel_rows = [{"status": status, "count": funnel.get(status, 0)}
                   for status in ["saved", "applied", "interview", "offer", "rejected"]]

    scores = sorted((m.match_score for m in matches), reverse=True)
    buckets = Counter()
    for score in scores:
        low = int(score // 10) * 10
        buckets[f"{low}-{min(low + 9, 100)}"] += 1
    distribution = [{"range": label, "count": buckets[label]}
                    for label in sorted(buckets, key=lambda x: int(x.split("-")[0]))]

    week_start = datetime.now(timezone.utc) - timedelta(days=7)
    recent_feedback = [f for f in feedback if f.created_at and
                       f.created_at.replace(tzinfo=timezone.utc) >= week_start]
    actions = Counter(f.action for f in feedback)

    missing = Counter()
    for match in matches:
        for skill in match.missing_skills or []:
            missing[skill] += 1

    return {
        "applications": {"total": len(applications), "funnel": funnel_rows},
        "resumes": {"count": len(resumes),
                    "latest_score": resumes[0].ats_score if resumes else 0.0,
                    "scores": [{"id": r.id, "filename": r.filename, "score": r.ats_score,
                                "uploaded_at": r.uploaded_at.isoformat() if r.uploaded_at else None}
                               for r in resumes]},
        "matches": {"count": len(matches),
                    "average": round(sum(scores) / len(scores), 1) if scores else 0.0,
                    "best": scores[0] if scores else 0.0,
                    "above_70": sum(1 for s in scores if s >= 70),
                    "distribution": distribution},
        "activity": {"feedback_total": len(feedback), "last_7_days": len(recent_feedback),
                     "by_action": [{"action": k, "count": v} for k, v in actions.items()]},
        "top_missing_skills": [{"skill": k, "jobs": v} for k, v in missing.most_common(8)],
    }


@router.get("/metrics")
def public_metrics(db: Session = Depends(get_db)):
    """Public, aggregate-only numbers. No user data, no resume content."""
    from app.models import Job

    users = db.scalars(select(User)).all()
    jobs = db.scalars(select(Job)).all()
    resumes = db.scalars(select(Resume)).all()
    applications = db.scalars(select(Application)).all()
    return {
        "users": len(users),
        "resumes": len(resumes),
        "jobs": len(jobs),
        "sample_jobs": sum(1 for j in jobs if j.source == "seed"),
        "applications": len(applications),
        "sources": sorted({j.source for j in jobs}),
        "average_ats_score": round(sum(r.ats_score or 0 for r in resumes) / len(resumes), 1) if resumes else 0.0,
    }
