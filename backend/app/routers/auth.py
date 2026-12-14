import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (check_rate_limit, clear_failures, current_user, hash_password, issue_tokens,
                      note_failure, verify_password)
from app.config import settings
from app.db import get_db
from app.models import User
from app.schemas import DemoIn, LoginIn, ProfilePatch, RefreshIn, RegisterIn, UserOut
from seed.resumes import DEMO_ACCOUNTS

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger("careercopilot.auth")

SELF_SERVE_ROLES = {"jobseeker", "recruiter"}


def user_payload(user: User) -> dict:
    return UserOut(
        id=user.id, name=user.name, email=user.email, role=user.role, locale=user.locale or "en",
        target_countries=user.target_countries or [], target_roles=user.target_roles or [],
        exp_years=user.exp_years or 0.0,
    ).model_dump()


def _tokens(user: User) -> dict:
    data = issue_tokens(user.id)
    data["user"] = user_payload(user)
    return data


@router.post("/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    role = payload.role if payload.role in SELF_SERVE_ROLES else "jobseeker"
    email = payload.email.lower().strip()
    if db.scalars(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password),
                role=role, target_countries=["India"], target_roles=[], exp_years=0.0)
    db.add(user)
    db.commit()
    db.refresh(user)
    log.info("register", extra={"extra_fields": {"user_id": user.id, "role": user.role}})
    return _tokens(user)


@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    check_rate_limit(email)
    user = db.scalars(select(User).where(User.email == email)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        note_failure(email)
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    clear_failures(email)
    log.info("login", extra={"extra_fields": {"user_id": user.id, "role": user.role}})
    return _tokens(user)


@router.post("/refresh")
def refresh(payload: RefreshIn, db: Session = Depends(get_db)):
    from app.auth import decode_token

    user_id = decode_token(payload.refresh_token, "refresh")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return _tokens(user)


@router.post("/demo")
def demo(payload: DemoIn, db: Session = Depends(get_db)):
    if not settings.DEMO_MODE:
        raise HTTPException(status_code=404, detail="Demo mode is turned off")
    role = payload.role if payload.role in SELF_SERVE_ROLES else "jobseeker"
    account = next((a for a in DEMO_ACCOUNTS if a["role"] == role), DEMO_ACCOUNTS[0])
    user = db.scalars(select(User).where(User.email == account["email"])).first()
    if user is None:
        raise HTTPException(status_code=503, detail="Demo data is still being prepared. Try again in a moment.")
    log.info("demo_login", extra={"extra_fields": {"role": user.role}})
    return _tokens(user)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_payload(user)


@router.patch("/me")
def patch_me(payload: ProfilePatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if payload.name is not None:
        user.name = payload.name.strip()[:200] or user.name
    if payload.locale is not None:
        user.locale = payload.locale[:10]
    if payload.target_countries is not None:
        user.target_countries = [c.strip()[:80] for c in payload.target_countries if c.strip()][:10]
    if payload.target_roles is not None:
        user.target_roles = [r.strip()[:120] for r in payload.target_roles if r.strip()][:10]
    if payload.exp_years is not None:
        user.exp_years = max(0.0, min(60.0, float(payload.exp_years)))
    db.commit()
    db.refresh(user)
    return user_payload(user)


@router.delete("/account")
def delete_account(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Removes the user and all rows that belong to them (cascades)."""
    from app.models import Application, Feedback, Match, Resume, Roadmap

    for model in (Feedback, Application, Match, Roadmap, Resume):
        for row in db.scalars(select(model).where(model.user_id == user.id)).all():
            db.delete(row)
    db.commit()
    db.delete(user)
    db.commit()
    log.info("account_deleted", extra={"extra_fields": {"user_id": user.id}})
    return {"deleted": True}
