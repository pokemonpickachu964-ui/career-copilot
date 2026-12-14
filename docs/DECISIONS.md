# Decisions log

Small, deliberate choices made while building. One line each.

- **Salary fit without a salary expectation field**: we compare a job's salary midpoint with the
  median midpoint of active jobs in the same country and currency, capped at 1.0; jobs with no
  salary score 0.5 (neutral, never punished). No user salary field was added to keep the schema as specified.
- **Resume text storage**: the cleaned text is kept in `resumes.parsed_json["raw_text"]` (20k chars)
  so matching and the ATS text view do not need to re-parse the file. It is never logged.
- **Ranker is computed per request**, not stored: `matches` has no rank column in the given schema,
  and ranking is cheap (60 jobs, in-memory weights).
- **TF-IDF space** is fitted on all active job documents for each recompute; the resume is a query
  vector in that space, which matched the 0.30 cosine constant on the sample resumes.
- **Curated course links only**: 10 soft-skills/HR skills have no official documentation page, so
  they return an empty `course_url` and the UI says so instead of inventing a link.
- **Demo data** is seeded on startup and is idempotent (upsert by unique keys), so restarts never duplicate jobs.
- **Recruiter candidates** are limited to users who already have a stored match for that job, so a
  recruiter never sees a profile the ranking never scored.
- **Admin is never available through /auth/demo**; only jobseeker and recruiter, as specified.
- **Login rate limit** is a plain in-memory dict (8 failures per 15 minutes per email) because a
  shared store (Redis) is out of scope for this build.
- **XGBoost model is shipped pre-trained** (`backend/seed/ranker_model.json`) and copied into
  `backend/data/` on first use. It is trained on synthetic + real feedback and every place that shows
  its NDCG labels it as synthetic. Without `xgboost-cpu` installed the import fails and the weighted
  ranker is used — the clean-copy test exercises exactly that path.
- **The ranker is asked once per batch**, not per row: the ML model normalises its scores across the
  batch, so calling it per row would have flattened every score to 100.
- **`backend/requirements-ml.txt` is optional** and kept out of `requirements.txt`, so `python run.py`
  never pulls a 100 MB wheel for a demo.
- **Sample resumes have dates relative to today** (`seed/resumes.py` builds labels from
  `date.today()`), so the seeded "2 years of experience" never drifts as time passes.
- **Each sample resume belongs to its own profile**: the demo job seeker has the backend resume, and
  two extra seeded candidates (Priya, Rohan) give the recruiter portal a real candidate list.
- **Session tokens live in memory first, localStorage second.** Some embedded preview frames can
  read a previously stored value while silently refusing writes. Reading localStorage first made the
  client resend a dead access token forever (401 -> refresh 200 -> 401), which showed up as "Something
  went wrong / Sign in to continue". Memory is now the source of truth for the page load, localStorage
  only bootstraps it, and a still-failing retry ends the session once with a clear notice instead of
  looping.
- **`X-Access-Token` is accepted next to `Authorization: Bearer`.** A proxy that drops the
  Authorization header would otherwise make every signed-in page look unauthenticated.
- **401s are logged with the reason and header presence** (`auth_missing` / `auth_rejected`), never
  the token itself, so this class of bug is diagnosable from `server.log` next time.
- **Synthetic sample jobs have no outbound link.** They are generated rows, so an "Original posting"
  link would be a dead URL. Seeded jobs store an empty `url`, the job page shows "sample posting —
  generated demo data" instead of a link, and the list tags the row "Sample data". Real sources
  (Remotive, Arbeitnow, Adzuna, JSearch, recruiter posts) keep their real link; `services/links.clean_url`
  drops anything that is not a plain http(s) URL, on ingest and on serialisation, and startup clears
  placeholders left by older builds.
- **Real postings come from a public GitHub feed, snapshotted into the repo.** This build must run
  keyless and, in this environment, only `github.com` / `api.github.com` / package registries are
  reachable — `remotive.com` and `arbeitnow.com` are blocked, so their adapters stay in the app for
  normal deployments but cannot be exercised here. The
  [SimplifyJobs New-Grad-Positions](https://github.com/SimplifyJobs/New-Grad-Positions) feed is MIT
  licensed, rebuilt daily from employers' own ATS links, and readable through the GitHub contents API
  without a key. `seed/market_jobs.json` is a snapshot (503 open roles, commit recorded) so the app
  works with no network; `POST /api/v1/jobs/market/refresh` re-pulls it live and `scripts/fetch_market_jobs.py`
  does the same offline. The refresh is deliberately not exposed as a Settings button: the page keeps to
  account actions, and feed maintenance stays an API/CLI operation.
- **Live postings are matched on the evidence they publish, never on invented requirements.** The feed
  ships role, employer, location and apply URL — no description. Such rows are `detail_level = "title"`:
  the experience and education terms are dropped and the remaining weights (semantic, skills, location)
  are renormalised, because scoring them against requirements nobody published would be fabrication.
  Rich sample ads keep the full five-term formula. The two populations also get separate TF-IDF spaces,
  so 500 short titles cannot distort the similarity scale of the 60 full job descriptions.
- **Seeded sample postings stay.** They are the only ads with full descriptions, so they still carry the
  ATS/roadmap/what-if demos. Every surface labels the two sources and offers a filter (`real_only`,
  `sample_only`, `Real postings only`), and Matches opens on real postings when the feed is present.
- **"Apply" is a server-side 302, not `window.open`.** Sandboxed preview frames, popup blockers and
  mobile browsers silently drop JS-opened tabs, which is exactly how an "apply" link ends up doing
  nothing. `GET /api/v1/jobs/{id}/apply` answers `302 Location: <employer listing>` and needs no
  credentials, so a plain anchor lands on the company's own page. The job page also shows the full URL
  with a copy button, and the application is still recorded in the tracker on click.
- **Links are canonicalised.** Aggregator tracking (`utm_*`, `ref`, `embed`, …) is stripped from stored
  and returned URLs, so the button goes to the employer's listing rather than a referral redirect.
