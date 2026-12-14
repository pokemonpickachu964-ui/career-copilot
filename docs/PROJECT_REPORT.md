# CareerCopilot — Project Report

**AI resume screening, job matching and skill-gap platform**
Single-process Python application (FastAPI + SQLite + scikit-learn) with a React 18 front end.
Version 1.0.0.

---

## 1. Abstract

Job seekers apply blind. They rarely know whether an applicant tracking system (ATS) can read their
resume, why one posting scores well and another does not, or which specific skills stand between them
and the roles they want. CareerCopilot answers those three questions from a single resume upload: it
parses the resume into structured fields, scores it out of 100 with five explainable parts, ranks a
catalogue of jobs by a personal match percentage with a per-component breakdown, and converts the
skills that repeatedly appear in the target role's job ads into a week-by-week learning roadmap with
a what-if simulator. Recruiters use the same scoring engine from the other side of the desk.

Everything runs in-process: no message queue, no vector database, no external ML service, no API keys.

---

## 2. Problem statement

1. **Opaque screening.** ATS filters reject resumes for reasons candidates cannot see (missing
   keywords, unparseable layout, no quantified results).
2. **Effort is misdirected.** Candidates apply to roles where their skill overlap is low, or skip
   roles where they would rank in the top few.
3. **Advice is generic.** "Learn cloud" is not actionable; "Kubernetes appears in 46% of the backend
   ads you are targeting, costs about four weeks, here is the official tutorial and a project" is.
4. **Tracking is manual.** Applications live in spreadsheets, so nothing is measured.

---

## 3. Objectives

| # | Objective | How it is met | Where |
| --- | --- | --- | --- |
| O1 | Parse a resume deterministically | Section splitting, regex contact/date extraction, dictionary skill matching, per-field confidence | `services/parser.py`, `services/textract.py` |
| O2 | Score a resume like an ATS | 5 weighted parts, line-level findings with the points each fix is worth | `services/ats.py` |
| O3 | Explain every match | 0.35/0.25/0.15/0.15/0.10 components, each exposed numerically | `services/matching.py` |
| O4 | Turn gaps into a plan | Retrieval of top-20 role ads → skill prevalence → missing set → roadmap + simulator | `services/gap.py` |
| O5 | Serve both sides of the market | Job seeker flows + recruiter job posting and candidate ranking | `routers/*` |
| O6 | Stay honest and private | Consent gate, JSON logs with redaction, account deletion, synthetic ML metrics labelled | `logging_setup.py`, `routers/auth.py` |

---

## 4. Architecture

```mermaid
flowchart LR
    subgraph Browser
        UI["React 18 + TS strict<br/>HashRouter · Tailwind · Recharts"]
    end

    subgraph "Python process (uvicorn)"
        API["FastAPI<br/>/api/v1/* · /api/health · /api/docs"]
        AUTH["auth.py<br/>argon2 · JWT access+refresh"]
        subgraph Services
            TX["textract<br/>pypdf · python-docx"]
            P["parser<br/>sections · regex · dates"]
            ATS["ats<br/>5 scored parts"]
            MATCH["matching<br/>weighted match + Ranker"]
            EMB["embed<br/>TF-IDF (Embedder iface)"]
            GAP["gap<br/>retrieval · roadmap · simulator"]
            ADP["adapters<br/>Remotive · Arbeitnow · Adzuna · JSearch"]
            LLM["llm (optional)<br/>OpenAI-compatible"]
        end
        DB[("SQLite via SQLAlchemy 2<br/>backend/data/careercopilot.db")]
        STATIC["StaticFiles<br/>frontend/dist"]
    end

    UI -- "relative /api/*" --> API
    API --> AUTH
    API --> Services
    Services --> DB
    API --> STATIC
    ADP -. "on demand only" .-> Internet[("Job boards")]
    LLM -. "only if 3 env vars set" .-> Internet
```

Key decisions:

* **One server, one port.** FastAPI serves `/api` and mounts the built SPA at `/` *last*. No CORS, no
  second dev server, no host allow-list problems behind a proxy.
* **Parsing and scoring are synchronous.** A resume is parsed, scored and matched in well under a
  second locally (measured: 456 ms for upload + parse + 60-job rematch on the sample PDF).
* **Interfaces, not magic.** `Embedder` and `Ranker` are small classes, so TF-IDF can be swapped for
  provider embeddings and the weighted ranker for XGBoost without touching routers.
* **Honest data.** 60 seeded jobs are badged "Sample"; real postings only appear when a user triggers
  `POST /api/v1/jobs/sync`, and every real card keeps its source name and original link. The 60 seeded
  postings are synthetic, so they carry no outbound link at all: the job page says so ("sample posting —
  generated demo data") and the list tags them "Sample data". Blanking bad links is enforced twice —
  `services/links.clean_url` on the way in and out of the API, plus a startup sweep that clears any
  placeholder URL an older build left in the database.

### Data model (ER)

```mermaid
erDiagram
    USERS ||--o{ RESUMES : uploads
    USERS ||--o{ MATCHES : receives
    USERS ||--o{ APPLICATIONS : tracks
    USERS ||--o{ ROADMAPS : generates
    USERS ||--o{ FEEDBACK : emits
    JOBS ||--o{ MATCHES : scored_in
    JOBS ||--o{ APPLICATIONS : tracked_in
    JOBS ||--o{ FEEDBACK : about
    USERS ||--o{ JOBS : owns

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role "jobseeker|recruiter|admin"
        json target_countries
        json target_roles
        float exp_years
    }
    RESUMES {
        int id PK
        int user_id FK
        string filename
        json parsed_json
        float ats_score
        json sub_scores
    }
    SKILLS {
        int id PK
        string name UK
        string category
        json aliases
        json related
    }
    JOBS {
        int id PK
        string source
        string source_id
        string title
        string country
        bool is_remote
        bool visa_sponsorship
        json skills
        float min_exp_years
        datetime posted_at
        int owner_id FK
    }
    MATCHES {
        int id PK
        int user_id FK
        int job_id FK
        float semantic_score
        float skill_score
        float exp_fit
        float edu_fit
        float location_fit
        float match_score
        json matched_skills
        json missing_skills
    }
    ROADMAPS {
        int id PK
        int user_id FK
        string target_role
        json missing_skills
        json plan_json
        string llm_provider
    }
    APPLICATIONS {
        int id PK
        int user_id FK
        int job_id FK
        string status "saved|applied|interview|offer|rejected"
    }
    FEEDBACK {
        int id PK
        int user_id FK
        int job_id FK
        string action "view|save|apply|dismiss"
    }
```

Uniqueness: `users.email`, `skills.name`, `jobs(source, source_id)` (so a re-sync updates instead of
duplicating), `matches(user_id, job_id)`.

---

## 5. Modules

| Module | Responsibility | Notable details |
| --- | --- | --- |
| `app/main.py` | App wiring, health, metrics, meta, request logging, static mount | Static mount is the last statement in the file |
| `app/config.py` | `pydantic-settings`, `.env` at project root, `extra="ignore"` | JWT secret auto-generated into `backend/data/secret.key` when unset |
| `app/db.py` | Engine + session | `check_same_thread=False` for SQLite |
| `app/models.py` | 8 tables | JSON columns for lists, cascades on user deletion |
| `app/auth.py` | argon2 hashing, JWT issue/decode, role guard, login rate limit | 8 failures / 15 min per email |
| `app/errors.py` | Uniform `{type,title,status,detail}` | Handles HTTP, validation and unhandled errors |
| `app/logging_setup.py` | JSON logs | Redacts emails, bearer tokens, resume/JD text |
| `services/textract.py` | PDF/DOCX/TXT → text, 5 MB cap, image-only detection | Asks for a text-based file instead of guessing |
| `services/parser.py` | Sections, contact, jobs, education, projects, months of experience | Overlapping intervals merged, so tenure is never double counted |
| `services/skilldict.py` | 151 skills, aliases, related; boundary-safe matcher | Custom regex, not `\b` |
| `services/ats.py` | 5-part score + findings | Parts always sum to the total |
| `services/embed.py` | `Embedder` interface, TF-IDF default, provider option | 0.30 cosine = full semantic score |
| `services/matching.py` | Match %, ranker, education levels, trust table | Weights exported via `GET /api/v1/gap/weights` |
| `services/gap.py` | Role retrieval, prevalence, roadmap, simulator | Course URLs only from `seed/courses.py` |
| `services/engine.py` | Persists matches, joins, explains, recomputes after sync/post | Single place that touches `matches` |
| `services/ranker_ml.py` | Optional XGBoost ranker behind the same interface | Falls back to weighted on any error |
| `app/train_ranker.py` | Trains rank:pairwise, reports NDCG@10 labelled synthetic | Writes `backend/data/ranker.json` |
| `services/adapters.py` | 4 job-board adapters, 8 s timeout, per-source isolation | Failures are logged, never raised |
| `routers/*` | 8 routers, 35 paths | Role checks on recruiter/admin routes |
| `seed/*` | 151 skills, 60 jobs, curated course URLs, 3 sample resumes, 10 test JDs | Idempotent upserts at startup |

---

## 6. Algorithms

### 6.1 Resume parsing

1. Text extraction (PDF via `pypdf`, DOCX via `python-docx`, else TXT). Fewer than 40 non-space
   characters → 422 "this looks like an image".
2. Section split on heading lines matched against 7 canonical heading sets.
3. Contact via regex: email, phone (8–15 digits), profile URLs, and a place name taken from the
   pipe/comma-separated header line.
4. Experience: a line containing a date range starts a job; following bullet lines attach to it.
5. Months of experience, with overlaps counted once:

   `months = Σ (end − start + 1)` over the **merged union** of intervals, where an interval is
   `(year × 12 + month − 1)`. `"Present"` maps to today. Adjacent months merge as well.
6. Skills: dictionary matching (6.3).
7. Confidence per field: contact 1.0 with email+phone, else 0.6/0.2; experience/education 1.0 if any
   were parsed; skills `min(1, found / 8)`.

### 6.2 ATS score

`ATS = keywords(30) + impact(20) + verbs(15) + format(20) + contact(15)`

* **Keywords (30):** skills in ≥25% of the target role's top-20 ads, weighted by prevalence:
  `30 × Σ(prevalence of skills present) / Σ(prevalence of all required)`.
* **Impact (20):** `20 × min(1, quantified bullets / (0.6 × bullets))`; a bullet counts as quantified
  if it contains a percentage, a scaled number (`12k`, `3 lakh`, `2.5L`), a currency amount, or any
  integer of 2+ digits.
* **Verbs (15):** `15 × min(1, (bullets starting with a strong verb / bullets) / 0.7)`.
* **Format (20):** word count in 250–1000 (6), `experience`/`education`/`skills` headings (5/4/3),
  dated roles (2).
* **Contact (15):** email 4, phone 3, name 2, profile links 2, location 1, summary 2, projects 1
  (capped at 15).

Every part emits findings `{line, impact, fix}`; the impact values are the exact points lost, so the
fix list doubles as a scoring explanation.

### 6.3 Skill matching (boundary rules)

```
pattern(alias) = re.compile(
    r"(?<![A-Za-z0-9+#&\-])" + re.escape(alias) + r"(?![A-Za-z0-9+#&\-]|\.[A-Za-z0-9])",
    0 if len(alias) <= 2 else re.I )
```

Consequences (all covered by tests):

| Case | Result | Why |
| --- | --- | --- |
| `C++` | matches `C++` only | `+` blocks both sides; `C` is 1 char → case-sensitive |
| `C#` | matches `C#` only | `#` in the guard class |
| `C, C++ and C#` | three skills | each alias is matched separately |
| `Java` vs `JavaScript` | distinct | `S` blocks `Java` inside `JavaScript` |
| `R` | matches only `R` | 2-char alias is case-sensitive |
| `R&D`, `ready to roll` | no `R` | `&` and word boundary guard |
| `ready to go` | no `Go` | 2-char alias is case-sensitive |
| `Node.js.` | matches `Node.js` | the `.` lookahead only blocks a dotted *suffix* |

Aliases map to canonical names (`JS` → JavaScript, `Postgres`/`psql` → PostgreSQL), and each skill
carries related skills, which earn half credit in matching.

### 6.4 Match %

```
match% = 100 × (0.35·semantic + 0.25·skill + 0.15·experience + 0.15·education + 0.10·location)

semantic   = min(1, cosine / 0.30)      # TF-IDF, 1–2 grams, English stop words, sublinear tf
skill      = (exact + 0.5·related) / required        # 0.5 when the job lists no skills
experience = min(1, user_years / required_years)     # 1 when nothing is required
education  = 1 if user ≥ required, 0.5 if one level below, 0 if lower, 1 if unspecified
location   = 1 if remote or in target countries, 0.5 if visa sponsorship, else 0
```

Education levels: none 0, high school 1, diploma 2, bachelor 3, master 4, PhD 5.

The TF-IDF space is fitted on all active job documents (JD text + title + skills) and the resume is
projected into it. **0.30** was chosen empirically on the three sample resumes: at that cosine the
resume and its own role family share the same vocabulary (FastAPI/PostgreSQL/Docker in both), while
unrelated roles (data analyst vs C++ embedded) stay near 0.05–0.12.

### 6.5 Ranker

```
rank = 0.85·match + 0.07·recency + 0.05·salary_fit + 0.03·source_trust
recency     = max(0, 1 − age_days / 60)
salary_fit  = clamp(job_midpoint / country_median_midpoint, 0, 1); 0.5 if the job has no salary
source_trust = {seed 0.70, adzuna/jsearch 0.80, arbeitnow 0.85, remotive 0.90, recruiter 1.00}
```

`salary_fit` uses the median midpoint of active jobs in the same country and currency because the
specified schema has no candidate salary expectation (recorded in `DECISIONS.md`).

Because the ML ranker learns a broader notion of relevance, a 92.1% job can outrank a 100% one when
it is a better overall bet (visa sponsorship, freshness, salary). The Matches screen states which
ranker is active so the ordering is never unexplained.

### 6.6 Gap advisor (retrieve → generate)

1. **Retrieve:** score every job against the target role text
   `0.6·title_word_hits_norm + TF-IDF cosine(role, title+JD)`; take the top 20.
2. **Count:** for each skill, `prevalence = ads_containing_skill / 20`.
3. **Missing:** `prevalence ≥ 0.15`, not in the resume, and not a related skill (those already earn
   half credit). Sorted by prevalence, capped at 8.
4. **Generate:** for each missing skill, `why` (template or optional LLM wording), `course_url` from
   the curated `seed/courses.py` (official documentation only — never generated), `eta_weeks`,
   `project_idea` by skill category.
5. **Timeline:** skills packed into phases of at most ~6 weeks, labelled `Week a-b`.
6. **Estimate:** re-score the top-20 ads with all missing skills added and report the average gain.

### 6.7 Simulator

Single-variable change, everything else fixed:

```
new_match(j) = 100 × (0.35·semantic_j + 0.25·skill'(have ∪ added, job_j)
                      + 0.15·exp_j + 0.15·edu_j + 0.10·loc_j)
delta = mean_j new_match(j) − mean_j old_match(j)          over the top 20 jobs
```

It returns baseline vs simulated average, how many jobs crossed 70%, and per-job before/after.

### 6.8 Optional XGBoost ranker

`python -m app.train_ranker` builds 14 features per (user, job) pair, uses the real `feedback` table
where it exists, **adds synthetic rows** (a hidden utility over semantic/skill/location/recency), and
trains `XGBRanker(objective="rank:pairwise")` with `qid` = user. Held-out **NDCG@10 = 0.9458**
versus **0.9274** for the weighted baseline — on synthetic labels, and labelled as such in
`backend/data/ranker_metrics.json`, `GET /api/meta` and the Settings screen. If the model or xgboost
is missing, `matching.get_ranker()` returns the weighted ranker.

---

## 7. Real test output

Command, from the project root:

```
$ cd backend && ../.venv/bin/python -m pytest -q
.............................................                            [100%]
45 passed in 5.84s
```

Coverage by file:

| Test file | What it pins down |
| --- | --- |
| `test_api_smoke.py` (8) | health, OpenAPI/docs, public metrics, demo roles, demo never returns admin, register/login/refresh, error shape, pagination and filters, 401 without a token, 403 role checks |
| `test_parser.py` (8) | contact fields, sections, skill list, overlap maths, exact union arithmetic, date-range variants, undated bullets, sample PDFs parse, ATS plain text |
| `test_skills_and_ats.py` (8) | C/C++/C#, Java/JavaScript, R vs R&D, Go, `Node.js.`, aliases, related skills, ATS parts sum, weak-resume scoring, keyword threshold |
| `test_matching_and_gap.py` (17) | skill credit (exact/related/none), experience and education fits, location rules, documented weights, semantic clamp, ranker ordering and weights, gap prevalence and exclusion of known skills, no invented URLs, simulator delta, empty inputs, role retrieval order |
| `test_e2e_flow.py` (4) | full journey: register → upload PDF → ATS report → ranked matches → explain → roadmap → simulate → application → analytics → delete account; consent gate; unsupported types; image-only PDF message |
| `unit + e2e` shared | 45 total |

Measured locally on the sample data (demo job seeker, Aarav Sharma):

| Metric | Value |
| --- | --- |
| ATS score, sample resumes | **73.2 / 100** (backend: keywords 11.2/30, impact 20/20, verbs 15/15, format 12/20, contact 15/15), **71.0** (data analyst), **23.6** (fresher with no numbers) |
| Match distribution, 60 ads | best **100.0%**, average **51.6%**, median **50.8%**, 5 above 70%, 32 above 50% |
| Top 5 | 100.0 Backend Engineer (Python) · Nimbus Payments, India; 92.1 Backend Engineer (Python) · Nordwind, Germany; 90.4 Backend Engineer · Sahil Gulf Tech, UAE; 84.2 Senior Backend Engineer · Harbor Labs, USA; 67.0 Full Stack Engineer · Copper Stack, USA |
| Raw TF-IDF cosines | 0.602 (top match), 0.301 (4th), 0.012–0.015 (design/security roles); only 3 of 60 reach the 0.30 saturation point |
| Roadmap, "Backend Engineer" | 20 ads analysed, missing: Linux (40%), Go (15%), React (15%), TypeScript (15%); estimated average gain +4.1% |
| Upload + parse + 60-job rematch | ~450 ms |

---

## 8. Security, privacy and quality

* argon2 password hashing (`argon2-cffi`), JWT access (60 min) + refresh (30 days) in the
  `Authorization` header — no cookies, so the app works inside an iframe.
* Role checks on every recruiter and admin route (tests assert 403 for a job seeker).
* In-memory login rate limit: 8 failures per email per 15 minutes → 429.
* Uniform error shape; internal errors return a generic message while the traceback goes to logs.
* JSON logs redact emails, bearer tokens and resume/JD text; no resume content is ever logged.
* Consent checkbox is enforced server-side (400 without it); `DELETE /api/v1/account` removes the
  user and every row that belongs to them (verified in the e2e test).
* `frontend/src` contains no `localhost`, no `127.0.0.1` and no absolute URLs; every call is relative
  and starts with `/api/`.

---

## 9. Limitations

1. Rule-based parsing loses structure on two-column or design-heavy PDFs; the editor is the escape
   hatch. No OCR for scans.
2. TF-IDF similarity is lexical: synonyms that never appear in the JD text are not rewarded.
3. Sample jobs are samples; only synced sources are real postings, and a sync requires the network.
4. The ranker's ML quality is only measured on synthetic labels; the weighted ranker is the default
   on a machine without `xgboost` installed.
5. Rate limiting and caching are per-process, so a multi-worker deployment would need Redis.
6. Salary fit is a heuristic standing in for a candidate salary expectation field.

## 10. Future scope

1. Collect real feedback and retrain the pairwise ranker weekly; publish NDCG@10 from real data.
2. Provider embeddings behind the existing `Embedder` interface, A/B tested against TF-IDF.
3. Recruiter shortlists, notes and structured interviews on top of the same `feedback` table.
4. Alembic migrations and a managed PostgreSQL instance for multi-user production.
5. OCR fallback, and a resume builder that writes ATS-safe PDFs from the parsed structure.
6. Locale-aware copy (the `users.locale` field and `strings.ts` are ready for Hindi).
