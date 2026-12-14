from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_db
from app.models import Application, Feedback, Job, Match, User
from app.routers.jobs import serialize
from app.schemas import ApplicationIn, ApplicationPatch, FeedbackIn

router = APIRouter(tags=["applications"])
STATUSES = ["saved", "applied", "interview", "offer", "rejected"]


def _own(db: Session, user: User, app_id: int) -> Application:
    row = db.get(Application, app_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found")
    return row


def _shape(db: Session, row: Application) -> dict:
    job = db.get(Job, row.job_id)
    return {
        "id": row.id, "job_id": row.job_id, "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        "job": serialize(job) if job else None,
    }


@router.get("/applications")
def list_applications(status: str | None = None, db: Session = Depends(get_db),
                      user: User = Depends(current_user)):
    stmt = select(Application).where(Application.user_id == user.id)
    if status:
        stmt = stmt.where(Application.status == status)
    rows = db.scalars(stmt.order_by(Application.updated_at.desc())).all()
    return {"items": [_shape(db, r) for r in rows], "statuses": STATUSES}


@router.post("/applications", status_code=201)
def create_application(payload: ApplicationIn, db: Session = Depends(get_db),
                       user: User = Depends(current_user)):
    if payload.status not in STATUSES:
        raise HTTPException(status_code=422, detail=f"Status must be one of {', '.join(STATUSES)}")
    job = db.get(Job, payload.job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    existing = db.scalars(select(Application).where(Application.user_id == user.id,
                                                   Application.job_id == job.id)).first()
    if existing:
        existing.status = payload.status
        existing.updated_at = datetime.now(timezone.utc)
        db.commit()
        return _shape(db, existing)
    row = Application(user_id=user.id, job_id=job.id, status=payload.status)
    db.add(row)
    db.add(Feedback(user_id=user.id, job_id=job.id,
                    action="apply" if payload.status != "saved" else "save"))
    db.commit()
    db.refresh(row)
    return _shape(db, row)


@router.patch("/applications/{app_id}")
def update_application(app_id: int, payload: ApplicationPatch, db: Session = Depends(get_db),
                       user: User = Depends(current_user)):
    if payload.status not in STATUSES:
        raise HTTPException(status_code=422, detail=f"Status must be one of {', '.join(STATUSES)}")
    row = _own(db, user, app_id)
    row.status = payload.status
    row.updated_at = datetime.now(timezone.utc)
    db.add(Feedback(user_id=user.id, job_id=row.job_id,
                    action="apply" if payload.status in {"applied", "interview", "offer"} else "save"))
    db.commit()
    db.refresh(row)
    return _shape(db, row)


@router.delete("/applications/{app_id}")
def delete_application(app_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    row = _own(db, user, app_id)
    db.delete(row)
    db.commit()
    return {"deleted": True}


@router.post("/feedback", status_code=201)
def add_feedback(payload: FeedbackIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if payload.action not in {"view", "save", "apply", "dismiss"}:
        raise HTTPException(status_code=422, detail="Action must be view, save, apply or dismiss")
    if db.get(Job, payload.job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found")
    row = Feedback(user_id=user.id, job_id=payload.job_id, action=payload.action)
    db.add(row)
    if payload.action == "save":
        existing = db.scalars(select(Application).where(Application.user_id == user.id,
                                                       Application.job_id == payload.job_id)).first()
        if existing is None:
            db.add(Application(user_id=user.id, job_id=payload.job_id, status="saved"))
    db.commit()
    return {"saved": True, "id": row.id}
