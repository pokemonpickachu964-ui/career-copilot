"""Glue: resume -> matches (stored), ranking (computed per request)."""
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Job, Match, Resume, User
from app.services import matching, skilldict
from app.services.embed import build_embedder, embedder_for


def latest_resume(db: Session, user: User) -> Resume | None:
    return db.scalars(
        select(Resume).where(Resume.user_id == user.id).order_by(Resume.uploaded_at.desc(), Resume.id.desc())
    ).first()


def resume_document(parsed: dict) -> str:
    raw = parsed.get("raw_text")
    if raw:
        return raw
    parts = [str(parsed.get("summary") or "")]
    for job in parsed.get("experience") or []:
        parts.append(f"{job.get('title', '')} {job.get('company', '')} " + " ".join(job.get("bullets") or []))
    for item in parsed.get("education") or []:
        parts.append(str(item.get("line") or ""))
    parts.append(" ".join(parsed.get("skills") or []))
    for project in parsed.get("projects") or []:
        parts.append(str(project.get("name") or "") + " " + " ".join(project.get("detail") or []))
    return "\n".join(p for p in parts if p)


def job_document(job: Job) -> str:
    return f"{job.title}\n{job.company} {job.location}\n{job.jd_text or ''}\nSkills: {', '.join(job.skills or [])}"


def active_jobs(db: Session) -> list[Job]:
    return list(db.scalars(select(Job).where(Job.active.is_(True)).order_by(Job.id)).all())


def recompute_matches(db: Session, user: User) -> int:
    resume = latest_resume(db, user)
    if resume is None:
        return 0
    parsed = resume.parsed_json or {}
    text = resume_document(parsed)
    jobs = active_jobs(db)
    if not jobs:
        return 0
    embedder = build_embedder()
    if hasattr(embedder, "vectorizer"):
        embedder = embedder_for([job_document(job) for job in jobs])
    else:
        embedder.fit([job_document(job) for job in jobs])

    existing = {m.job_id: m for m in db.scalars(select(Match).where(Match.user_id == user.id)).all()}
    count = 0
    for job in jobs:
        semantic = embedder.score(text[:4000], job_document(job))
        result = matching.compute_match(resume_text=text, parsed=parsed, profile=user, job=job, semantic=semantic)
        row = existing.get(job.id)
        if row is None:
            row = Match(user_id=user.id, job_id=job.id)
            db.add(row)
        for field, value in result.items():
            setattr(row, field, value)
        count += 1
    db.commit()
    return count


def market_medians(db: Session) -> dict[tuple[str, str], float]:
    buckets: dict[tuple[str, str], list[float]] = defaultdict(list)
    for job in active_jobs(db):
        if not job.salary_min and not job.salary_max:
            continue
        low = job.salary_min or job.salary_max or 0
        high = job.salary_max or job.salary_min or 0
        buckets[(job.country or "", job.currency or "")].append((low + high) / 2)
    medians = {}
    for key, values in buckets.items():
        values.sort()
        middle = len(values) // 2
        medians[key] = values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2
    return medians


def ranked_rows(db: Session, user: User, jobs: list[Job] | None = None) -> list[dict]:
    """Stored matches joined with jobs, ranked by the Ranker interface."""
    matches = db.scalars(select(Match).where(Match.user_id == user.id)).all()
    if not matches:
        return []
    jobs_by_id = {j.id: j for j in (jobs if jobs is not None else active_jobs(db))}
    medians = market_medians(db)
    rows = []
    for match in matches:
        job = jobs_by_id.get(match.job_id)
        if job is None or not job.active:
            continue
        rows.append({
            "match": {
                "id": match.id, "job_id": match.job_id, "match_score": match.match_score,
                "semantic_score": match.semantic_score, "skill_score": match.skill_score,
                "exp_fit": match.exp_fit, "edu_fit": match.edu_fit, "location_fit": match.location_fit,
                "matched_skills": match.matched_skills or [], "missing_skills": match.missing_skills or [],
            },
            "job": job,
            "median": medians.get((job.country or "", job.currency or "")),
        })
    ranker = matching.get_ranker()
    for row in rows:
        row["_median"] = row.pop("median")
    for row in rows:
        single = ranker.rank([{**row, "job": row["job"]}], row["_median"])
        row["rank_score"] = single[0]["rank_score"]
        row["rank_parts"] = single[0]["rank_parts"]
    rows.sort(key=lambda r: r["rank_score"], reverse=True)
    return rows


def explain(match: Match, job: Job) -> dict:
    weights = matching.WEIGHTS
    points = {
        "semantic": round(weights["semantic"] * match.semantic_score * 100, 1),
        "skill": round(weights["skill"] * match.skill_score * 100, 1),
        "experience": round(weights["experience"] * match.exp_fit * 100, 1),
        "education": round(weights["education"] * match.edu_fit * 100, 1),
        "location": round(weights["location"] * match.location_fit * 100, 1),
    }
    reasons = [
        f"Text similarity {match.semantic_score:.2f} of the 1.00 needed for full marks ({weights['semantic'] * 100:.0f}% weight).",
        f"{len(match.matched_skills or [])} of {len(match.matched_skills or []) + len(match.missing_skills or [])} "
        f"listed skills matched, related skills count half ({weights['skill'] * 100:.0f}% weight).",
        f"Experience fit {match.exp_fit:.2f} against {job.min_exp_years:g}+ years required "
        f"({weights['experience'] * 100:.0f}% weight).",
        f"Education fit {match.edu_fit:.2f} against '{job.education or 'not specified'}' "
        f"({weights['education'] * 100:.0f}% weight).",
        f"Location fit {match.location_fit:.2f}: {'remote' if job.is_remote else job.country or 'unknown'}"
        f"{' with visa sponsorship' if job.visa_sponsorship else ''} ({weights['location'] * 100:.0f}% weight).",
    ]
    gaps = []
    for skill in match.missing_skills or []:
        gaps.append(f"Add {skill}: it is listed in this job ad and you do not have it yet.")
    if match.exp_fit < 1:
        gaps.append(f"This role wants {job.min_exp_years:g}+ years; your resume shows less.")
    if match.location_fit < 1 and not job.is_remote:
        gaps.append("This role is not remote and is outside your target countries.")
    return {
        "job_id": job.id,
        "match_score": match.match_score,
        "weights": weights,
        "points": points,
        "reasons": reasons,
        "gaps": gaps[:10],
        "matched_skills": match.matched_skills or [],
        "missing_skills": match.missing_skills or [],
    }


def job_skills(job: Job) -> list[str]:
    return skilldict.normalize_list(job.skills or skilldict.extract(job.jd_text or ""))


def recompute_matches_for_all(db: Session) -> int:
    """Used after a job sync so every existing user sees the new jobs scored."""
    users = db.scalars(select(User).where(User.role == "jobseeker")).all()
    total = 0
    for user in users:
        total += recompute_matches(db, user)
    return total
