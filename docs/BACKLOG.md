# Backlog — deliberately not built in this submission

These were excluded on purpose: a smaller thing that works beats a bigger thing that does not.
Each line names what exists today as the substitute.

## Out of scope this build

| Item | Substitute in this build |
| --- | --- |
| Expo / React Native mobile app | Responsive web app, usable at 360 px, PWA manifest |
| Google OAuth / social sign-in | Email + password (argon2) and `/auth/demo` |
| pgvector / vector database | TF-IDF in-process; `Embedder` interface is pluggable |
| Celery / Redis workers | Parsing and scoring run inside the request (milliseconds) |
| OCR for scanned PDFs | Clear 422 message asking for a text-based PDF/DOCX |
| BERT NER for parsing | Rule-based sections, regex and a 151-skill dictionary |
| LangChain | Direct HTTP call to any OpenAI-compatible API, 20 s timeout, templates on failure |
| Alembic migrations | `create_all` at startup; SQLite/PostgreSQL URL switch |
| Terraform / docker-compose | A single `Dockerfile`, labelled not tested in the sandbox |
| Sentry / APM | JSON logs with request ids and redaction |
| MLflow | `python -m app.train_ranker` writes metrics to stdout and a JSON file |
| Playwright / Vitest | pytest (45 tests) covering parser, ATS, matching, gaps and the API journey |
| mypy / ruff / black / ESLint / pre-commit | TypeScript `strict` + `tsc --noEmit` in the build; tests as the gate |
| Generated TypeScript client | Hand-written `frontend/src/api.ts` checked against `/api/openapi.json` |
| Idempotency keys, response caching | Not needed at this size; sync upserts by `(source, source_id)` |
| List virtualization | 12 jobs per page |
| LLM-assisted parsing | Deterministic rules, so results are explainable and free |
| Hindi / locale translation | `strings.ts` is the single source of copy; `locale` field exists on users |
| Email verification / password reset | Demo-first product; noted for a real deployment |
| Resume PDF export | Not requested; the ATS text view covers copy/paste |

## Known limitations

- The live feed is US-heavy new-grad hiring (415 of 503 rows are US, 28 remote, 5 India). Relevant for
  early-career candidates; an experienced candidate in India will see few local roles until a
  country-specific source is added. `fetch_market_jobs.py` is written so another GitHub-hosted feed can
  be plugged in beside it.
- The feed carries no descriptions, so live rows are matched on title + named skills + location only
  (`detail_level = "title"`). Fetching each employer ATS page for the full text needs network access
  this sandbox does not have; the Remotive/Arbeitnow/Adzuna adapters already do that in a normal
  deployment.
- `remotive.com` and `arbeitnow.com` are unreachable here (only github.com/api.github.com/registries
  are allow-listed), so their sync adapters cannot be exercised in this environment.

1. **Parse quality on unusual layouts.** Two-column PDFs and design-heavy resumes lose structure.
   The parse editor exists for exactly this reason; the user can fix and re-save.
2. **TF-IDF semantic similarity** is lexical. It rewards shared vocabulary, not synonyms. `0.30` is a
   tuned constant, not a learned threshold.
3. **The ranker is rule-based** unless the optional XGBoost model is trained (see below); its NDCG
   number is measured on **synthetic** feedback and is labelled as such.
4. **Sample jobs.** 60 seeded ads with realistic structure, but they are samples and are badged
   "Sample". Only synced sources (Remotive/Arbeitnow/Adzuna/JSearch) are real postings.
5. **Salary fit is a heuristic** because the schema has no user salary expectation: a job scores
   against the median of its own country/currency band (documented in `DECISIONS.md`).
6. **Login rate limiting is per-process memory.** Restarting clears counters; multiple workers
   would each keep their own.
7. **No OCR**, so image-only PDFs are rejected with a clear message.

## Next steps if this continued

1. Store feedback-weighted labels in production, retrain the pairwise ranker weekly, and report
   NDCG@10 from real clicks instead of synthetic rows.
2. Add `EmbeddingModel` providers (OpenAI/Groq) behind the existing interface, with a per-provider
   tuning constant and an A/B check against TF-IDF on the same resume set.
3. Recruiter shortlists and candidate notes with the same `feedback` table.
4. Alembic migrations before the first multi-instance deployment.
5. OCR fallback (Tesseract or a hosted document AI) behind a feature flag.
