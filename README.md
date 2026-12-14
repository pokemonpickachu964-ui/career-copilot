# CareerCopilot

Upload a resume once → get ranked against jobs in India and abroad → see the exact skill gaps →
get an improvement roadmap → track applications.

Built as a single Python app: FastAPI serves the API under `/api` and the built React app at `/`.
No Docker, no external database, no API keys required.

---

## What it does

- **Real postings, matched to your resume.** A snapshot of live openings from a public GitHub feed
  (MIT licensed, rebuilt daily, employer apply links) is seeded at startup, and
  `POST /api/v1/jobs/market/refresh` (or `scripts/fetch_market_jobs.py`) refreshes it. Sample ads stay
  for the scripted demo; every surface labels which is which.

| Module | What you get |
| --- | --- |
| **ATS Resume Analyzer** | A score out of 100 in five explainable parts (keywords 30, quantified achievements 20, action verbs 15, parseability 20, contact/sections 15), a line-level fix list with the points each fix is worth, and a plain-text "what the ATS sees" view. |
| **Job Match Engine** | 503 live postings + 60 sample ads ranked by a personal match %: 0.35 semantic + 0.25 skills + 0.15 experience + 0.15 education + 0.10 location, then ordered by 0.85 match + 0.07 recency + 0.05 salary fit + 0.03 source trust. Every % has a "why this %" breakdown. |
| **Gap Advisor** | Reads the top 20 ads for a target role, counts skill prevalence, keeps what you lack, and returns a week-by-week roadmap with official documentation links and a practice project. The what-if simulator shows the match you gain per skill. |
| **Tracker + Recruiter** | A Kanban tracker (drag and drop, plus a dropdown for touch/keyboard), feedback events, analytics charts, and a recruiter portal that ranks candidates against a posted job. |

---

## Project summary

Everything a reviewer used to find in **Settings → About this build** and **Settings → Real postings
feed** is documented here instead of in the app. The same values are available at runtime from
`GET /api/meta` (no auth).

### Real postings feed

| | |
| --- | --- |
| Source | [SimplifyJobs/New-Grad-Positions](https://github.com/SimplifyJobs/New-Grad-Positions) — employer links collected by a community project, rebuilt daily |
| Licence | MIT |
| Snapshot in this build | **503 open postings**, 278 employers, commit `e25539bd96`, fetched `2026-12-14T10:41:19Z` |
| Stored in | `backend/seed/market_jobs.json` (committed, so the app runs with no network) |
| Refresh | `POST /api/v1/jobs/market/refresh` (auth required) or `python scripts/fetch_market_jobs.py` |
| Apply | `GET /api/v1/jobs/{id}/apply` → `302` to the employer's own ATS page; tracking parameters are stripped |
| Matching | The feed publishes role, employer, location and link — not the description. Those rows are `detail_level: "title"`, scored on semantic + skills + location only, with the experience/education weights dropped rather than inventing requirements |
| Housekeeping | Rows the feed stops listing are retired (`active = false`) on the next refresh; they are never deleted, so tracker history stays intact |

The 60 synthetic ads stay for the scripted demo because they are the only postings with a full
description (which the ATS, roadmap and what-if demos need). Every surface labels which source a row
came from.

### Build details

| | |
| --- | --- |
| Version | `1.0.0` |
| Embeddings | `tfidf` (TF-IDF over resume + job documents; cosine ≥ 0.30 counts as a full semantic match). Provider embeddings only if `EMBEDDING_MODEL` + an LLM key are set |
| LLM wording | off — roadmap text comes from templates; with `LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL` the model rewrites the same validated JSON, and any failure falls back to templates |
| Match formula | 0.35 semantic + 0.25 skills + 0.15 experience + 0.15 education + 0.10 location |
| Rank formula (fallback) | 0.85 match + 0.07 recency + 0.05 salary fit + 0.03 source trust |
| Ranker | active: `XGBoost XGBRanker(rank:pairwise)`, 14 features, NDCG@10 **0.9458** vs **0.9274** for the weighted baseline |
| Ranker caveat | labels include synthetic generator rows (`"synthetic": true` in `/api/meta`) because the feedback table is small on a fresh install, so NDCG@10 is a pipeline check, not a production quality claim |
| ATS maxima | keywords 30, quantified impact 20, action verbs 15, parseability 20, contact/sections 15 |
| Tests | 59 (parser, ATS, skill boundaries, matching, ranker, gap advisor, simulator, API smoke, role checks, one end-to-end journey) |

---

## Run it (Windows, macOS, Linux)

Requirements: **Python 3.11–3.13** and internet access for the first run (packages are installed
into `.venv`). Node is **not** needed — `frontend/dist` is committed.

```bash
# 1. unzip / clone, then from the project root:
python run.py
```

`run.py` creates `.venv`, installs `backend/requirements.txt` (first run only), picks a free port,
starts uvicorn, and prints the URL, e.g. `http://localhost:3000`. Open that URL.

On Windows use `python run.py`; on macOS/Linux `python3 run.py` also works. Everything else is identical.

Other commands (same file, all non-interactive):

```bash
python run.py start    # detached, returns when /api/health answers (prints READY port=...)
python run.py status   # is it running?
python run.py stop     # stops only the server this folder started
```

`stop` uses the PID that our own server reports on `/api/health`, so it never touches other processes.

### First look

1. Open `http://localhost:<port>` → click **Try the demo** (job seeker) or **Demo recruiter**.
2. The job seeker demo already has a parsed resume, 563 ranked jobs (503 live + 60 sample), a roadmap
   and some tracker cards.

### Demo accounts

All passwords are `Demo1234!`.

| Role | Email | Notes |
| --- | --- | --- |
| Job seeker | `demo.jobseeker@careercopilot.dev` | Aarav Sharma, backend engineer, 2 years, resume + matches + applications seeded |
| Recruiter | `demo.recruiter@careercopilot.dev` | Meera Iyer, owns 4 sample jobs so the candidate list has data |
| Admin | `demo.admin@careercopilot.dev` | Can trigger `POST /api/v1/jobs/sync` |

Two extra seeded candidates (`priya.nair@example.com`, `rohan.mehta@example.com`, same password)
exist so the recruiter candidate list is not a single row.

No sign-up needed: **Try the demo** uses `POST /api/v1/auth/demo` and works only while `DEMO_MODE=true`.

---

## Configuration

Everything works with no `.env`. Copy `.env.example` to `.env` to override.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///backend/data/careercopilot.db` | Any SQLAlchemy URL; PostgreSQL needs only this line |
| `JWT_SECRET` | auto-generated into `backend/data/secret.key` | Token signing |
| `ACCESS_TOKEN_MINUTES` / `REFRESH_TOKEN_DAYS` | 60 / 30 | Token lifetimes |
| `DEMO_MODE` | `true` | Enables `POST /api/v1/auth/demo` and the demo account list |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | empty | Optional OpenAI-compatible API for roadmap wording (20 s timeout, JSON validated, templates on any failure) |
| `EMBEDDING_MODEL` | empty | Optional provider embeddings; needs the LLM key and base URL |
| `ADZUNA_APP_ID`, `ADZUNA_API_KEY`, `JSEARCH_API_KEY` | empty | Optional extra job sources; without them the seed data is used |

Runtime state lives in `backend/data/` (database, generated secret, uploads) and is git-ignored.

---

## API

- Health: `GET /api/health` → `{"app":"careercopilot","status":"ok","pid":…}`
- Metrics: `GET /api/metrics` (public, aggregate only)
- OpenAPI: `/api/openapi.json`, Swagger UI: `/api/docs`
- Everything else: `/api/v1/...` and requires `Authorization: Bearer <access_token>`

Highlights: `POST /auth/register|login|refresh|demo`, `POST /resumes/upload` (PDF/DOCX/TXT, 5 MB,
consent required), `GET /resumes/{id}/ats-report`, `GET /jobs` (country, remote, visa, role,
experience, salary, pagination), `GET /matches`, `GET /jobs/{id}/explain`, `POST /gap/roadmap`,
`POST /gap/simulate`, `CRUD /applications`, `POST /feedback`, `GET /analytics/me`,
`POST /recruiter/jobs`, `GET /recruiter/jobs/{id}/candidates`, `POST /jobs/sync` (admin),
`DELETE /account`.

`GET /api/v1/jobs/{id}/apply` redirects (302) to the employer's own listing, with no auth required, so
the Apply button works even when a popup would be blocked.

Errors always look like `{"type", "title", "status", "detail"}`.

Auth accepts the access token in `Authorization: Bearer <token>` (the contract) or in an
`X-Access-Token` header as a fallback, and the client sends both — some embedded preview frames and
proxies drop the first. Access tokens are kept in memory for the page lifetime and cached in
localStorage only to survive a reload, so a stale cached token can never win over a fresh one.

---

## Tests

```bash
cd backend && ../.venv/bin/python -m pytest -q
```

59 tests: parser, ATS, skill boundaries (C vs C++ vs C#, Java vs JavaScript, R vs R&D,
Go vs "ready to go", `Node.js.`), match score, ranker, gap advisor, simulator, API smoke tests,
role checks, and one end-to-end journey (register → upload → ATS → matches → roadmap → simulate →
application → delete account).

Rebuild the frontend only if you change `frontend/src` (needs Node 18+):

```bash
cd frontend && npm install && npm run build
```

---

## Deployment

The app is a single uvicorn process, so any host that can run Python works:

```bash
python run.py start     # or: .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

- Bind to `0.0.0.0` and let the platform inject `PORT` (run.py reads `PORT` first).
- Set `JWT_SECRET` and `DEMO_MODE=false` in production.
- Point `DATABASE_URL` at PostgreSQL if you need more than one instance; tables are created at startup.
- `frontend/dist` is served by FastAPI, so there is no separate static host and no CORS setup.

A `Dockerfile` and a GitHub Actions workflow are included and labelled **not tested in the sandbox**.

### Optional XGBoost ranker

```bash
.venv/bin/python -m pip install -r backend/requirements-ml.txt
cd backend && ../.venv/bin/python -m app.train_ranker
```

This trains `XGBRanker(objective="rank:pairwise")` on the `feedback` table plus synthetic rows and
prints NDCG@10 (0.9458 here versus 0.9274 for the weighted baseline — **synthetic labels**, labelled
as such everywhere). The weighted ranker remains the fallback if xgboost is absent.

---

## Layout

```
run.py                     launcher: serve / start / stop / status
backend/app/               main.py, config.py, db.py, models.py, schemas.py, auth.py, errors.py
backend/app/routers/       auth, resumes, jobs, matches, gap, applications, analytics, recruiter
backend/app/services/      parser, ats, matching, gap, embed, adapters, llm, engine, textract,
                           links, market + market_feed, report, ranker_ml
backend/seed/              skills, jobs, courses, sample resumes (+ PDFs, 10 test JDs),
                           market_jobs.json (503 live postings)
backend/tests/             59 tests
frontend/src/              React 18 + TS strict + Tailwind, HashRouter, Recharts
frontend/dist/             committed build (a laptop needs only Python)
docs/                      PROJECT_REPORT.md, DEMO_AND_QA.md, DECISIONS.md, BACKLOG.md
scripts/make_zip.py        builds careercopilot.zip without caches, databases or secrets
scripts/fetch_market_jobs.py  refreshes the live-postings snapshot from the public feed
```

## Honest scope notes

See `docs/BACKLOG.md` for what is deliberately **not** built, and `docs/DECISIONS.md` for small
engineering choices (salary fit without a salary field, why the ranker is computed per request, and
why 10 soft skills have no course link).
