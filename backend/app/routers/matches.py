from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_db
from app.models import User
from app.routers.jobs import serialize
from app.services import engine

router = APIRouter(tags=["matches"])


@router.get("/matches")
def list_matches(
    limit: int = Query(default=20, ge=1, le=60),
    min_score: float = Query(default=0.0, ge=0, le=100),
    country: str | None = Query(default=None, max_length=80),
    remote: bool | None = Query(default=None),
    visa: bool | None = Query(default=None),
    real_only: bool = Query(default=False, description="only postings that exist in the market"),
    sample_only: bool = Query(default=False, description="only the synthetic demo postings"),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if engine.latest_resume(db, user) is None:
        return {"items": [], "count": 0, "needs_resume": True,
                "message": "Upload a resume to see your ranked job matches."}
    if engine.stale(db, user):
        engine.recompute_matches(db, user)
    rows = engine.ranked_rows(db, user)
    if country:
        rows = [r for r in rows if (r["job"].country or "").lower() == country.lower()]
    if remote is not None:
        rows = [r for r in rows if bool(r["job"].is_remote) is remote]
    if visa is not None:
        rows = [r for r in rows if bool(r["job"].visa_sponsorship) is visa]
    if real_only:
        rows = [r for r in rows if getattr(r["job"], "source", "seed") != "seed"]
    if sample_only:
        rows = [r for r in rows if getattr(r["job"], "source", "seed") == "seed"]
    rows = [r for r in rows if r["match"]["match_score"] >= min_score][:limit]
    items = []
    for row in rows:
        job = serialize(row["job"])
        job.update({
            "match_score": row["match"]["match_score"],
            "matched_skills": row["match"]["matched_skills"],
            "missing_skills": row["match"]["missing_skills"],
            "breakdown": {
                "semantic": row["match"]["semantic_score"], "skill": row["match"]["skill_score"],
                "experience": row["match"]["exp_fit"], "education": row["match"]["edu_fit"],
                "location": row["match"]["location_fit"],
            },
            "rank_score": row["rank_score"],
            "rank_parts": row["rank_parts"],
        })
        items.append(job)
    return {"items": items, "count": len(items), "needs_resume": False}


@router.get("/matches/summary")
def summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if engine.stale(db, user):
        engine.recompute_matches(db, user)
    rows = engine.ranked_rows(db, user)
    if not rows:
        return {"count": 0, "average": 0.0, "above_70": 0, "above_50": 0, "best": None}
    scores = [r["match"]["match_score"] for r in rows]
    best = max(rows, key=lambda r: r["match"]["match_score"])
    live = [r for r in rows if getattr(r["job"], "source", "seed") != "seed"]
    return {
        "count": len(scores),
        "live_count": len(live),
        "sample_count": len(scores) - len(live),
        "average": round(sum(scores) / len(scores), 1),
        "above_70": sum(1 for s in scores if s >= 70),
        "above_50": sum(1 for s in scores if s >= 50),
        "best": {"job_id": best["job"].id, "title": best["job"].title, "score": best["match"]["match_score"]},
    }


@router.post("/matches/recompute")
def recompute(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if engine.latest_resume(db, user) is None:
        raise HTTPException(status_code=409, detail="Upload a resume first.")
    count = engine.recompute_matches(db, user)
    return {"recomputed": count}
