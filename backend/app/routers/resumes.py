import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_db
from app.models import Resume, User
from app.services import ats, engine, parser, textract
from app.schemas import ParsedPatch

router = APIRouter(prefix="/resumes", tags=["resumes"])
log = logging.getLogger("careercopilot.resumes")


def _own(db: Session, user: User, resume_id: int) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


def _report(db: Session, user: User, resume: Resume, role: str | None) -> dict:
    parsed = resume.parsed_json or {}
    target = (role or (user.target_roles or ["Software Engineer"])[0] or "Software Engineer").strip()
    jobs = engine.active_jobs(db)
    from app.services.gap import role_jobs

    top = role_jobs(jobs, target, limit=20)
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


@router.post("/upload", status_code=201)
async def upload(
    file: UploadFile = File(...),
    consent: bool = Form(False),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if not consent:
        raise HTTPException(status_code=400, detail="Please tick the consent box before uploading your resume.")
    data = await file.read()
    try:
        text = textract.extract_text(data, file.filename or "resume.txt")
    except textract.ParseError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.message)
    parsed = parser.parse_resume(text)
    parsed["raw_text"] = text[:20000]
    resume = Resume(user_id=user.id, filename=(file.filename or "resume")[:200], parsed_json=parsed)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    report = _report(db, user, resume, None)
    engine.recompute_matches(db, user)
    log.info("resume_uploaded", extra={"extra_fields": {"user_id": user.id, "resume_id": resume.id,
                                                        "words": parsed.get("word_count", 0)}})
    return {"resume_id": resume.id, "filename": resume.filename, "parsed": parsed,
            "ats_score": report["score"]}


@router.post("/sample", status_code=201)
def load_sample(name: str = Query(default="aarav_sharma_backend.pdf"),
                db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Demo convenience: copy one of the seeded sample resumes onto this account."""
    from app.services.resume_files import ensure_sample_resumes

    files = ensure_sample_resumes()
    if name not in files:
        raise HTTPException(status_code=404, detail="Unknown sample resume")
    path = files[name]
    try:
        text = textract.extract_text(path.read_bytes(), path.name)
    except textract.ParseError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.message)
    parsed = parser.parse_resume(text)
    parsed["raw_text"] = text[:20000]
    resume = Resume(user_id=user.id, filename=path.name, parsed_json=parsed)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    report = _report(db, user, resume, None)
    engine.recompute_matches(db, user)
    return {"resume_id": resume.id, "filename": resume.filename, "ats_score": report["score"],
            "parsed": parsed}


@router.get("/samples")
def sample_list():
    from app.services.resume_files import ensure_sample_resumes

    return {"samples": sorted(ensure_sample_resumes())}


@router.get("")
def list_resumes(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id)
                      .order_by(Resume.uploaded_at.desc(), Resume.id.desc())).all()
    return [{"id": r.id, "filename": r.filename, "ats_score": r.ats_score,
             "uploaded_at": r.uploaded_at.isoformat() if r.uploaded_at else None} for r in rows]


@router.get("/{resume_id}/parsed")
def get_parsed(resume_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    resume = _own(db, user, resume_id)
    parsed = dict(resume.parsed_json or {})
    text = parsed.pop("raw_text", None)
    return {"resume_id": resume.id, "filename": resume.filename, "parsed": parsed,
            "ats_score": resume.ats_score, "word_count": len((text or "").split())}


@router.patch("/{resume_id}/parsed")
def patch_parsed(resume_id: int, payload: ParsedPatch, db: Session = Depends(get_db),
                 user: User = Depends(current_user)):
    resume = _own(db, user, resume_id)
    current = dict(resume.parsed_json or {})
    raw = current.pop("raw_text", None)
    merged = {**current, **payload.parsed}
    if raw:
        merged["raw_text"] = raw
    resume.parsed_json = merged
    db.commit()
    engine.recompute_matches(db, user)
    return {"resume_id": resume.id, "saved": True}


@router.get("/{resume_id}/ats-report")
def ats_report(resume_id: int, role: str | None = Query(default=None, max_length=120),
               db: Session = Depends(get_db), user: User = Depends(current_user)):
    resume = _own(db, user, resume_id)
    return _report(db, user, resume, role)
