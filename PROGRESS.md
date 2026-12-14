# CareerCopilot — Progress

## Rules (Section 1)
- ONE server, ONE port. FastAPI serves /api and frontend at /. No dev server.
- Frontend calls only relative /api/ URLs. No localhost in frontend/src.
- Start/stop only via run.py. Never kill by port/name. No --reload.
- Non-interactive commands only. .venv/bin/python -m ...
- No torch/sentence-transformers/spaCy/transformers/Tesseract/Playwright.
- On failure: read error, change something, retry. After 2 failures use fallback.

## Phases
- [ ] Phase 0 — Walking skeleton (health, React status page, 1 test, build, run, preview)
- [ ] Phase 1 — Landing, auth, upload, parser, parse editor
- [ ] Phase 2 — ATS analyzer (ring, sub-scores, fixes, ATS text)
- [ ] Phase 3 — Jobs seed/filters/adapters, match dashboard, job detail
- [ ] Phase 4 — Gap advisor roadmap + what-if simulator
- [ ] Phase 5 — Tracker Kanban, feedback, analytics, recruiter, settings, delete data
- [ ] Phase 6 — Polish (dark/light, states, 360px, a11y, PWA, strings.ts)
- [ ] Phase 7 — XGBoost ranker (optional, only if 0-6 pass)
- [ ] Phase 8 — Submission pack (README, reports, zip, clean-copy test)

## Gates per phase
1) (cd frontend && npm run build)  2) restart via run.py  3) pytest -q
4) /api/health  5) git commit + tick + make_zip
