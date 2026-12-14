"""Idempotent seeding: skills, sample jobs, demo accounts, sample resumes."""
import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import Job, Resume, Skill, User
from app.services import market, parser, textract
from app.services.links import is_external_url
from app.services.resume_files import ensure_sample_resumes
from seed.jobs import build_jobs
from seed.resumes import DEMO_ACCOUNTS, SAMPLE_CANDIDATES
from seed.skills_seed import SKILLS

log = logging.getLogger("careercopilot.seed")

TEST_JD_DIR = Path(__file__).resolve().parents[1] / "seed" / "test_jds"


def seed_skills(db: Session) -> int:
    existing = {s.name: s for s in db.scalars(select(Skill)).all()}
    added = 0
    for entry in SKILLS:
        row = existing.get(entry["name"])
        if row is None:
            db.add(Skill(name=entry["name"], category=entry["category"],
                         aliases=entry["aliases"], related=entry["related"]))
            added += 1
        else:
            row.category = entry["category"]
            row.aliases = entry["aliases"]
            row.related = entry["related"]
    db.commit()
    return added


def seed_jobs(db: Session) -> int:
    existing = {(j.source, j.source_id): j for j in db.scalars(select(Job)).all()}
    added = 0
    for data in build_jobs():
        key = (data["source"], data["source_id"])
        row = existing.get(key)
        if row is None:
            db.add(Job(**data))
            added += 1
        else:  # sync updates the row instead of duplicating it
            for field, value in data.items():
                setattr(row, field, value)
    db.commit()
    # Older builds stored example.com placeholders; strip anything that is not a real listing so the
    # UI never shows a dead "original posting" link.
    stale = 0
    for job in db.scalars(select(Job).where(Job.url != "")).all():
        if not is_external_url(job.url):
            job.url = ""
            stale += 1
    if stale:
        db.commit()
        log.info("cleared_placeholder_urls", extra={"extra_fields": {"count": stale}})
    return added


def seed_market(db: Session) -> int:
    """Upsert the real, live postings snapshot. Retires rows the feed has stopped listing."""
    from datetime import datetime, timedelta, timezone

    rows = market.rows()
    if not rows:
        return 0
    existing = {(j.source, j.source_id): j
                for j in db.scalars(select(Job).where(Job.source == market.SOURCE)).all()}
    added = 0
    for data in rows:
        row = existing.get((data["source"], data["source_id"]))
        if row is None:
            row = Job(**data)
            db.add(row)
            existing[(data["source"], data["source_id"])] = row
            added += 1
        else:
            for field, value in data.items():
                setattr(row, field, value)
    # anything the current snapshot no longer lists is retired: the feed moves old rows out daily
    current = {(data["source"], data["source_id"]) for data in rows}
    cutoff = datetime.now(timezone.utc) - timedelta(days=market.MAX_AGE_DAYS)
    retired = 0
    for key, row in existing.items():
        posted = row.posted_at
        if posted is not None and posted.tzinfo is None:
            posted = posted.replace(tzinfo=timezone.utc)
        fresh = bool(posted) and posted >= cutoff
        active = fresh and key in current
        if row.active and not active:
            retired += 1
        row.active = active
    if retired:
        log.info("market_retired", extra={"extra_fields": {"count": retired}})
    db.commit()
    return added


def seed_applications_feedback(db: Session, user: User, jobs: list[Job]) -> None:
    from app.models import Application, Feedback

    if db.scalars(select(Application).where(Application.user_id == user.id)).first():
        return
    statuses = ["saved", "applied", "applied", "interview", "offer", "rejected", "saved"]
    for status, job in zip(statuses, jobs):
        db.add(Application(user_id=user.id, job_id=job.id, status=status))
    for job in jobs[:6]:
        db.add(Feedback(user_id=user.id, job_id=job.id, action="view"))
    db.add(Feedback(user_id=user.id, job_id=jobs[0].id, action="save"))
    db.commit()


def _ensure_user(db: Session, account: dict, resume_files: dict[str, Path]) -> tuple[User, bool]:
    user = db.scalars(select(User).where(User.email == account["email"])).first()
    created = False
    if user is None:
        user = User(name=account["name"], email=account["email"],
                    password_hash=hash_password(account["password"]), role=account["role"],
                    target_countries=account.get("target_countries") or [],
                    target_roles=account.get("target_roles") or [],
                    exp_years=account.get("exp_years") or 0.0)
        db.add(user)
        db.commit()
        db.refresh(user)
        created = True
    if account.get("resume_files"):
        if not db.scalars(select(Resume).where(Resume.user_id == user.id)).first():
            for name in account["resume_files"]:
                path = resume_files.get(name)
                if path is None:
                    continue
                text = textract.extract_text(path.read_bytes(), path.name)
                parsed = parser.parse_resume(text)
                parsed["raw_text"] = text[:20000]
                db.add(Resume(user_id=user.id, filename=path.name, parsed_json=parsed))
            db.commit()
    return user, created


def seed_demo(db: Session) -> dict:
    summary = {"skills": seed_skills(db), "jobs": seed_jobs(db), "market": seed_market(db),
               "users": 0, "resumes": 0}
    resume_files = ensure_sample_resumes()
    resume_lookup = {name: path for name, path in resume_files.items()}

    before = db.query(Resume).count()
    users = {}
    for account in [*DEMO_ACCOUNTS, *SAMPLE_CANDIDATES]:
        user, created = _ensure_user(db, account, resume_lookup)
        users[account["email"]] = user
        summary["users"] += int(created)
    summary["resumes"] = db.query(Resume).count() - before

    recruiter = users.get("demo.recruiter@careercopilot.dev")
    if recruiter is not None and not db.scalars(select(Job).where(Job.owner_id == recruiter.id)).first():
        for job in db.scalars(select(Job).where(Job.source == "seed").limit(4)).all():
            job.owner_id = recruiter.id
        db.commit()

    seeker = users.get("demo.jobseeker@careercopilot.dev")
    jobs = db.scalars(select(Job).where(Job.source == "seed").limit(7)).all()
    if seeker and jobs:
        seed_applications_feedback(db, seeker, jobs)
    return summary


def write_test_jds() -> list[Path]:
    """Ten extra test job descriptions, used by the tests and the gap advisor."""
    TEST_JD_DIR.mkdir(parents=True, exist_ok=True)
    texts = {
        "jd01_backend_python.txt": "Backend Engineer. Python, FastAPI, PostgreSQL, Docker, AWS, REST API. 3+ years. B.Tech.",
        "jd02_frontend_react.txt": "Frontend Engineer. React, TypeScript, CSS, Accessibility, Jest. 2+ years. Bachelor.",
        "jd03_data_analyst.txt": "Data Analyst. SQL, Excel, Power BI, Statistics, Python. 2+ years. Bachelor.",
        "jd04_data_engineer.txt": "Data Engineer. Python, SQL, Airflow, dbt, Snowflake, Kafka. 3+ years.",
        "jd05_ml_engineer.txt": "ML Engineer. Python, scikit-learn, PyTorch, NLP, MLOps, Docker. 3+ years.",
        "jd06_devops.txt": "DevOps Engineer. AWS, Terraform, Kubernetes, Docker, Linux, CI/CD. 4+ years.",
        "jd07_mobile_android.txt": "Android Developer. Kotlin, Android, REST API, Git, Unit Testing. 2+ years.",
        "jd08_product_manager.txt": "Product Manager. Product Management, Agile, Analytics, SQL, Communication. 4+ years.",
        "jd09_designer.txt": "Product Designer. Figma, UI Design, UX Design, Design Systems, Accessibility. 3+ years.",
        "jd10_cpp_systems.txt": "Systems Engineer. C++, C, Linux, Embedded Systems, Git. 3+ years.",
    }
    paths = []
    for name, body in texts.items():
        path = TEST_JD_DIR / name
        path.write_text(body + "\n")
        paths.append(path)
    return paths
