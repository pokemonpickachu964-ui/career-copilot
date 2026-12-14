import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import errors, logging_setup
from app.config import DATA_DIR, settings
from app.db import Base, engine, SessionLocal
from app.routers import analytics, applications, auth, gap, jobs, matches, recruiter, resumes

logging_setup.configure()
log = logging.getLogger("careercopilot")

VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "uploads").mkdir(exist_ok=True)
    Base.metadata.create_all(bind=engine)
    from app.seed_db import seed_demo, write_test_jds

    db = SessionLocal()
    try:
        summary = seed_demo(db)
        write_test_jds()
        from app.models import Match, User
        from app.services import engine as match_engine

        from app.models import Resume
        from app.services import matching
        from app.services.report import build_and_store

        for seeker in db.query(User).filter(User.role == "jobseeker").all():
            for resume in db.query(Resume).filter(Resume.user_id == seeker.id).all():
                if not resume.ats_score:
                    build_and_store(db, seeker, resume, None)
            if match_engine.stale(db, seeker):
                match_engine.recompute_matches(db, seeker)
        version_file = DATA_DIR / "scoring.version"
        current = version_file.read_text().strip() if version_file.exists() else ""
        if current != matching.SCORING_VERSION:
            rebuilt = match_engine.recompute_all(db)
            version_file.write_text(matching.SCORING_VERSION)
            log.info("scoring_rebuilt", extra={"extra_fields": {"version": matching.SCORING_VERSION,
                                                               "matches": rebuilt}})
        log.info("startup_ok", extra={"extra_fields": {"seeded": summary,
                                                      "demo_mode": settings.DEMO_MODE}})
    except Exception:  # noqa: BLE001 - a seeding problem must not stop the API
        log.exception("seed_failed")
    finally:
        db.close()
    yield
    log.info("shutdown")


app = FastAPI(
    title="CareerCopilot API",
    version=VERSION,
    description="Resume screening, job matching and skill-gap analysis. Everything runs in-process.",
    openapi_url="/api/openapi.json",
    docs_url="/api/docs",
    redoc_url=None,
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=800)
errors.install(app)


@app.middleware("http")
async def request_log(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("request_failed", extra={"extra_fields": {"path": request.url.path, "rid": request_id}})
        raise
    elapsed = round((time.perf_counter() - started) * 1000, 1)
    if request.url.path.startswith("/api") and not request.url.path.startswith("/api/health"):
        log.info("request", extra={"extra_fields": {
            "rid": request_id, "method": request.method, "path": request.url.path,
            "status": response.status_code, "ms": elapsed}})
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/api/health", tags=["meta"])
def health():
    return {"app": "careercopilot", "status": "ok", "pid": os.getpid()}


@app.get("/api/metrics", tags=["meta"])
def metrics():
    from app.routers.analytics import public_metrics
    from app.db import SessionLocal as Local

    db = Local()
    try:
        return public_metrics(db)
    finally:
        db.close()


def _ranker_info() -> dict:
    try:
        from app.services.ranker_ml import info

        return info()
    except Exception:  # noqa: BLE001
        return {"active": "weighted", "fallback": "weighted"}


def _market_info() -> dict:
    from app.services import market

    return market.info()


@app.get("/api/meta", tags=["meta"])
def meta():
    return {
        "app": "careercopilot",
        "version": VERSION,
        "demo_mode": settings.DEMO_MODE,
        "llm_enabled": bool(settings.LLM_BASE_URL and settings.LLM_API_KEY and settings.LLM_MODEL),
        "embedding_provider": "provider" if (settings.EMBEDDING_MODEL and settings.LLM_API_KEY) else "tfidf",
        "ranker": _ranker_info(),
        "market": _market_info(),
        "demo_accounts": [
            {"role": "jobseeker", "email": "demo.jobseeker@careercopilot.dev"},
            {"role": "recruiter", "email": "demo.recruiter@careercopilot.dev"},
            {"role": "admin", "email": "demo.admin@careercopilot.dev"},
        ] if settings.DEMO_MODE else [],
    }


app.include_router(auth.router, prefix="/api/v1")
app.include_router(resumes.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(matches.router, prefix="/api/v1")
app.include_router(gap.router, prefix="/api/v1")
app.include_router(applications.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(recruiter.router, prefix="/api/v1")

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class WebFiles(StaticFiles):
    """The built SPA plus two small conveniences: a real /favicon.ico and a deep-link fallback.

    The router uses hash URLs, so `/jobs/12` is never a real server path — but a link without the hash
    (or a bare favicon request) should still land on the app instead of a bare 404. API paths keep
    their own JSON 404s.
    """

    async def get_response(self, path, scope):
        if path in {"favicon.ico", "apple-touch-icon.png"}:
            path = "icon.svg"
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404 or path.startswith("api/") or "." in Path(path).name:
                raise
            return await super().get_response("index.html", scope)


if DIST.is_dir():
    app.mount("/", WebFiles(directory=DIST, html=True), name="web")
