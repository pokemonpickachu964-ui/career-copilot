from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_db
from app.models import Match, Roadmap, User
from app.schemas import RoadmapIn, SimulateIn
from app.services import engine, gap, llm, matching, skilldict

router = APIRouter(prefix="/gap", tags=["gap"])


def _context(db: Session, user: User):
    resume = engine.latest_resume(db, user)
    if resume is None:
        raise HTTPException(status_code=409, detail="Upload a resume first so we can find your gaps.")
    return resume, resume.parsed_json or {}


@router.post("/roadmap")
def roadmap(payload: RoadmapIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    resume, parsed = _context(db, user)
    role = (payload.target_role or "").strip() or (user.target_roles or ["Software Engineer"])[0]
    jobs = engine.active_jobs(db)
    top = gap.role_jobs(jobs, role)
    prevalence = gap.skill_prevalence(top)
    have = {s.lower() for s in skilldict.normalize_list(parsed.get("skills") or [])}
    wanted = [skill for skill, share in prevalence
              if share >= 0.15 and skill.lower() not in have][:8]
    wording = llm.wording_for_gaps(role, wanted)
    plan = gap.build_roadmap(parsed, role, jobs, llm_wording=wording)
    row = Roadmap(user_id=user.id, target_role=plan["target_role"],
                  missing_skills=[item["skill"] for item in plan["top_missing_skills"]],
                  plan_json=plan, llm_provider=plan["llm_provider"])
    db.add(row)
    db.commit()
    db.refresh(row)
    plan["roadmap_id"] = row.id
    plan["resume_id"] = resume.id
    return plan


@router.get("/roadmaps")
def list_roadmaps(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(Roadmap).where(Roadmap.user_id == user.id)
                      .order_by(Roadmap.created_at.desc()).limit(20)).all()
    return [{"id": r.id, "target_role": r.target_role, "missing_skills": r.missing_skills,
             "llm_provider": r.llm_provider,
             "created_at": r.created_at.isoformat() if r.created_at else None,
             "plan": r.plan_json} for r in rows]


@router.post("/simulate")
def simulate(payload: SimulateIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    resume, parsed = _context(db, user)
    rows = engine.ranked_rows(db, user)
    top = rows[:20]
    if not top:
        engine.recompute_matches(db, user)
        top = engine.ranked_rows(db, user)[:20]
    flat = []
    for row in top:
        match = row["match"]
        flat.append({
            "job_id": match["job_id"],
            "job_skills": engine.job_skills(row["job"]),
            "semantic": match["semantic_score"], "exp": match["exp_fit"],
            "edu": match["edu_fit"], "loc": match["location_fit"],
        })
    added = [skilldict.canonical(s) for s in payload.skills if s and s.strip()][:10]
    result = gap.simulate(flat, added, parsed)
    result["known_skills"] = [a for a in added if a in skilldict.dictionary()]
    result["unknown_skills"] = [a for a in added if a not in skilldict.dictionary()]
    return result


@router.get("/suggestions")
def suggestions(role: str | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    resume, parsed = _context(db, user)
    target = (role or (user.target_roles or ["Software Engineer"])[0]).strip()
    jobs = gap.role_jobs(engine.active_jobs(db), target)
    have = {s.lower() for s in skilldict.normalize_list(parsed.get("skills") or [])}
    out = []
    for skill, share in gap.skill_prevalence(jobs):
        if share < 0.15:
            continue
        out.append({"skill": skill, "prevalence": round(share, 3), "have": skill.lower() in have})
        if len(out) >= 24:
            break
    return {"target_role": target, "skills": out, "have": sorted(have)}


@router.get("/weights")
def weights():
    return {"match_weights": matching.WEIGHTS, "rank_weights": matching.RANK_WEIGHTS,
            "related_credit": matching.RELATED_CREDIT}
