"""Build an ATS report for a resume and store the score on the row."""
from sqlalchemy.orm import Session

from app.models import Resume, User
from app.services import ats, engine, textract
from app.services.gap import role_jobs


def build_and_store(db: Session, user: User, resume: Resume, role: str | None) -> dict:
    parsed = resume.parsed_json or {}
    target = (role or (user.target_roles or ["Software Engineer"])[0] or "Software Engineer").strip()
    top = role_jobs(engine.active_jobs(db), target, limit=20)
    required = ats.required_skills_from_jds([j.jd_text or "" for j in top])
    plain = textract.ats_plain_text(parsed.get("raw_text") or engine.resume_document(parsed))
    report = ats.build_report(parsed, required, plain)
    report["target_role"] = target
    report["jobs_compared"] = len(top)
    resume.ats_score = report["score"]
    resume.sub_scores = {key: {"score": part["score"], "max": part["max"], "label": part["label"]}
                         for key, part in report["sub_scores"].items()}
    db.commit()
    return report
