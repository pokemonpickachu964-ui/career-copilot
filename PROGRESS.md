# CareerCopilot — Progress

## Rules (Section 1)
- ONE server, ONE port. FastAPI serves /api and frontend at /. No dev server.
- Frontend calls only relative /api/ URLs. No localhost in frontend/src.
- Start/stop only via run.py. Never kill by port/name. No --reload.
- Non-interactive commands only. .venv/bin/python -m ...
- No torch/sentence-transformers/spaCy/transformers/Tesseract/Playwright.
- On failure: read error, change something, retry. After 2 failures use fallback.

## Phases
- [x] Phase 0 — Walking skeleton (health, React status page, 1 test, build, run, preview)
- [x] Phase 1 — Landing, auth, upload, parser, parse editor
- [x] Phase 2 — ATS analyzer (ring, sub-scores, fixes, ATS text)
- [x] Phase 3 — Jobs seed/filters/adapters, match dashboard, job detail
- [x] Phase 4 — Gap advisor roadmap + what-if simulator
- [x] Phase 5 — Tracker Kanban, feedback, analytics, recruiter, settings, delete data
- [x] Phase 6 — Polish (dark/light, states, 360px, a11y, PWA, strings.ts)
- [x] Phase 7 — XGBoost ranker (optional, only if 0-6 pass)
- [x] Phase 8 — Submission pack (README, reports, zip, clean-copy test)

## Gates per phase
1) (cd frontend && npm run build)  2) restart via run.py  3) pytest -q
4) /api/health  5) git commit + tick + make_zip

## Gate log (each phase, run from the project root)

| Phase | Build | Restart | pytest | /api/health | Commit |
| --- | --- | --- | --- | --- | --- |
| 0 Walking skeleton | ok | ok | 1 test ok | ok | 07f70c5 |
| 1 Landing/auth/upload/parser | ok | ok | ok | ok | 07f70c5 |
| 2 ATS analyzer | ok | ok | ok | ok | 07f70c5 |
| 3 Jobs/matches/explain | ok | ok | ok | ok | 07f70c5 |
| 4 Gap advisor + simulator | ok | ok | ok | ok | 07f70c5 |
| 5 Tracker/analytics/recruiter/settings | ok | ok | ok | ok | 07f70c5 |
| 6 Polish (dark mode, states, 360px, a11y, PWA, strings) | ok | ok | 45 passed | ok | see log |
| 7 XGBoost ranker + CI + Dockerfile | n/a | ok | 45 passed | ok | see log |
| 8 Submission pack (docs, zip, clean-copy) | ok | ok | 45 passed | ok | see log |

Notes:
- Tests: `cd backend && ../.venv/bin/python -m pytest -q` → 45 passed.
- Server is started and stopped only through run.py (or the process tool running `python3 run.py serve`).
- `python -m app.train_ranker` (run in backend/) → NDCG@10 0.9458 vs 0.9274 weighted baseline,
  labelled synthetic (see backend/seed/ranker_metrics.json).

## Definition of done

- [x] End-to-end API test: register → upload → ATS → matches → roadmap → simulate → application (`tests/test_e2e_flow.py`)
- [x] Unit tests: parser, ATS, skill matching, match score, gap advisor, simulator (45 tests, all pass)
- [x] Clean-copy test: `careercopilot.zip` → /tmp/clean → `python3 run.py start` (own venv, port 8080) →
      health ok, `/` 200, JS asset 200, ranker falls back to weighted without xgboost → `run.py stop`
- [x] README (Windows/macOS/Linux, demo accounts, env vars, deployment)
- [x] docs/PROJECT_REPORT.md (abstract → future scope, Mermaid architecture + ER, real output)
- [x] docs/DEMO_AND_QA.md (5-minute script + 15 Q&A that match the code)
- [x] careercopilot.zip built and offered for download; branch pushed to origin

### Follow-up fixes after review
- Demo sign-in loop (`401 → refresh 200 → 401`): tokens are now memory-first, refresh is single-flight and
  retried once, then the session ends with a notice. Server also accepts `X-Access-Token`. 51 tests green.
- Jobs page "Original posting" link: seeded sample postings are synthetic, so they no longer carry a
  placeholder `example.com` URL. Real ingested listings keep theirs; `services/links.py` sanitises both
  directions and startup sweeps old placeholders out of the database.

### Real market postings (user request)
- Live feed adapter (`services/market.py`, `market_feed.py`), committed snapshot of 503 open roles from
  the MIT-licensed SimplifyJobs list, startup seeding with retirement of dropped rows, and
  `POST /api/v1/jobs/market/refresh` (verified pulling through the network from the running server).
- Honest matching for title-only rows: `detail_level="title"` renormalises over semantic/skills/location
  and drops unpublished experience/education terms; separate TF-IDF space per detail level.
- UI: Matches scope chips (Real postings / Sample data / Everything, live by default), Jobs
  "Real postings only", live badges and apply links, title-level note on the job page, feed card in
  Settings with refresh.
- Tests 51 -> 57 (parsing, company cap, mapping, detail level, weights, seeded API + filters).

### Apply flow (user request)
- `GET /api/v1/jobs/{id}/apply` → 302 to the canonical employer URL (no auth, works where window.open is
  blocked); sample rows 409, unknown 404. Tracking params stripped from every stored/returned URL.
- Job page: primary "Apply on company site" anchor, full URL + Copy link, host shown in the list card;
  Matches rows gained the same button.
- Fixed staleness detection to compare job ids (a feed refresh with an unchanged count used to leave
  every user without matches). Tests 57 -> 58.

### UI copy trim (user request)
- Settings: removed the "Real postings feed" and "About this build" sections (version, matching weights,
  TF-IDF/embeddings, LLM wording, ranker metrics, feed/commit/snapshot rows) plus their dead state and
  effects; 270 -> 162 lines. Feed refresh remains available as `POST /api/v1/jobs/market/refresh`.
- Footer: dropped "built for a university submission" and the FastAPI/React/scikit-learn trust line
  (its string key removed too). Docs updated to match - no removed UI referenced anywhere.

### Preview resume check
- Existing process inspected first (single uvicorn on 0.0.0.0:3000, pid 24879, tracked); it was serving
  fine, so no restart was required to repair anything.
- Two dead ends fixed while checking: `/favicon.ico` and hash-less deep links (`/jobs/1135`) returned 404
  because `StaticFiles` only maps real files. `WebFiles` now serves `icon.svg` for favicon requests and
  falls back to `index.html` for extension-less misses, while `/api/*` keeps its JSON 404s. Tests 58 -> 59.
