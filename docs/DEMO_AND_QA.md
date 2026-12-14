# Demo script and evaluator Q&A

Everything below was run against the local server started with `python run.py`. Numbers are the ones
the app actually produces on the seeded data.

---

## A. Five-minute demo script

**Before you start:** `python run.py` (or `python run.py start`), open the printed URL, have the
project folder ready. Nothing else is needed — no keys, no Docker, no network after the first run.

| Time | Step | What to say | What they should see |
| --- | --- | --- | --- |
| 0:00–0:30 | Landing page | "One upload feeds three products: ATS score, ranked jobs, gap roadmap." | Live status card: API healthy, 60 jobs, 151 skills, resumes parsed. Three product cards, "Try the demo". |
| 0:30–0:50 | Click **Try the demo** | "This signs into a seeded job seeker: Aarav Sharma, backend engineer, 2 years." | Redirects to *Matches* with a ranked list. |
| 0:50–1:30 | Matches page | "Not a black box: 100% for the Bengaluru backend job, 92.1% for the Berlin one, 90.4% for the UAE one. The order also weighs freshness, salary fit and source trust — the line under the title says so." | Score rings, matched/missing chips, four stats, "Why this %" button. |
| 1:30–2:00 | Click **Why this %** on the top card | "Here are the exact points: semantic 35% weight, skills 25%, experience 15%, education 15%, location 10%." | Modal with points per component and the gap list. |
| 2:00–2:40 | Open the job, show the split view | "Resume on the left, job description on the right, and this is a real match, not a keyword count." | Two-column layout with skill chips highlighted by match. |
| 2:40–3:20 | **Resume → ATS report** | "73.2 out of 100. Keywords lose the most because the backend ads ask for Linux and Go; impact and verbs are full marks." | Score ring, five bars, keyword chips, fix list with point values, then the **What the ATS sees** tab. |
| 3:20–4:00 | **Gap advisor** | "It retrieved the 20 backend ads, counted skills, and kept only what he lacks. Each item has a real docs link, an ETA in weeks and a practice project." | Timeline phases, cards with prevalence %, official links. |
| 4:00–4:40 | What-if simulator | "Tick two more skills and rerun: the average match on his top 20 jobs moves up, and the 70%+ count is shown before and after." | Slider + chips, then baseline → simulated with the delta. |
| 4:40–5:00 | **Tracker**, then switch to **Demo recruiter** | "Drag a card or use the dropdown. And the same engine seen by a recruiter: candidates ranked for a posted job." | Kanban columns; recruiter portal; candidate list with match rings. |

**Optional 30-second extras if time remains**

* `Settings` → shows the active ranker (XGBoost with NDCG@10 0.9458 on **synthetic** labels, or the
  weighted fallback) and the delete-my-data button.
* `Matches` → the scope chips switch between **Real postings (503)**, **Sample data (60)** and everything.
  Every live row has an **Apply on company site ↗** button that lands on the employer's own ATS page
  (`GET /api/v1/jobs/{id}/apply` → 302), and the job page shows the full URL plus a copy button in case
  the browser blocks the tab.
* `Jobs` → tick **Real postings only** to see just the live feed; filter country = Germany, remote only; every card keeps its source, sample rows are labelled
  "Sample data", and only real ingested listings show an *Original posting* link.
* `/api/docs` → the OpenAPI UI with 35 documented paths.

---

## B. Fifteen likely questions, with answers that match the code

**0. Why is a 92.1% job above a 100% one?**
The match % answers "how well does this ad fit my resume"; the list is ordered by the ranker, which
also weighs freshness (7%), salary fit (5%) and source trust (3%) — and, when the optional XGBoost
model is active, by a learned blend. The line under the page title names the active ranker, and the
"rank score" chip on each card shows the combined number. Sort by match if you want pure fit: the
stat card and the minimum-match slider do that.

**1. Is the match score a real ML model or a formula?**
Both are available. The default is a documented formula — `100 × (0.35·semantic + 0.25·skill +
0.15·experience + 0.15·education + 0.10·location)` — where semantic is TF-IDF cosine divided by 0.30
and capped at 1. The optional XGBoost `rank:pairwise` model replaces only the *ordering* step
(`GET /api/meta` reports which is active). Nothing is a black box: "Why this %" shows the points each
component contributed.

**2. Where does the semantic score come from?**
`sklearn.feature_extraction.text.TfidfVectorizer` with English stop words, 1–2 grams, sublinear tf,
fitted on all active job documents; the resume is projected into the same space and compared with
cosine similarity. A cosine of 0.30 maps to a full 1.0, which is why the function is
`min(1, cosine / 0.30)`.

**3. Why 0.30 and not something else?**
It was tuned on the three sample resumes: at 0.30 a resume and its own role family share most
vocabulary; unrelated roles (data analyst vs C++ embedded) land at 0.05–0.12. The constant lives in
`services/embed.py` (`TFIDF_FULL_COSINE`) so it can be re-tuned or replaced per provider.

**4. How do you stop "C" matching "C++", or "Java" matching "JavaScript"?**
A custom regex instead of `\b`:
`(?<![A-Za-z0-9+#&\-])alias(?![A-Za-z0-9+#&\-]|\.[A-Za-z0-9])`, case-insensitive only when the alias
is longer than 2 characters. `test_skills_and_ats.py` asserts C/C++/C#, Java/JavaScript, R vs "R&D",
Go vs "ready to go", and `Node.js.` at the end of a sentence.

**5. How is months of experience calculated without double counting?**
Each date range becomes `(start_month_index, end_month_index)`; "Present" maps to today; intervals are
merged and the union length is summed. Two overlapping jobs therefore never inflate tenure — pinned
by `test_overlapping_jobs_counted_once`.

**6. What does the ATS score actually measure, and why 100?**
Five parts: keywords 30, quantified achievements 20, action verbs 15, parseability/format 20,
contact & standard sections 15. Every part returns the lines that gained or lost points with a
concrete fix, so the score is auditable: the sub-scores always sum to the total (asserted in tests).

**7. Is a scanned PDF supported?**
No OCR in this build. If a PDF yields fewer than 40 non-space characters we return a 422 that says it
looks like an image and asks for a text-based PDF, DOCX or TXT. That is honest and testable.

**8. Where do job adverts come from, and are they real?**
60 seeded sample ads (India, US, EU, remote; badged "Sample", dates relative to today). Real postings
arrive through adapters for Remotive and Arbeitnow (no key), plus Adzuna and JSearch when keys exist.
Sync is manual (`POST /api/v1/jobs/sync`, admin only), each source has an 8 s timeout, and a failure
is logged rather than raised — the weighted ranker and the UI keep working.

**9. How does the gap advisor avoid hallucinating links?**
`course_url` is only ever read from `seed/courses.py`, a curated list of official documentation pages
(one per skill, empty for 10 soft skills where no official doc exists). The optional LLM can only
rewrite the one-sentence "why"; its JSON is validated and discarded on any error, and it is never
allowed to produce URLs. `test_gap_never_invents_urls` enforces it.

**10. What does the simulator change?**
Only the skill component. Everything else (semantic, experience, education, location) is held fixed
per job, so the delta is attributable. It returns baseline and simulated averages over the top 20
jobs, plus how many jobs crossed 70% before and after (`POST /api/v1/gap/simulate`).

**11. How do you prove the end-to-end flow works?**
`backend/tests/test_e2e_flow.py` walks register → upload a real PDF → ATS report → ranked matches →
explain → roadmap → simulate → save application → analytics → delete account, and asserts along the
way. Full suite: `45 passed`.

**12. What about privacy and the DPDP Act / GDPR basics?**
Consent is a server-enforced checkbox (400 without it), logs are JSON and redact emails, tokens and
resume/JD text, and `DELETE /api/v1/account` removes the user and all their rows (verified by the e2e
test returning 401 afterwards). Passwords are argon2 hashes; tokens are header-based, not cookies.

**13. Why is there no React dev server?**
The preview proxies a single host, so one FastAPI process serves `/api` and the built SPA from
`frontend/dist` (mounted last). Frontend code only calls relative `/api/...` URLs; `grep` for
`localhost`/`127.0.0.1` in `frontend/src` returns nothing.

**14. How does the XGBoost ranker report its quality?**
`python -m app.train_ranker` prints and stores NDCG@10 with `"synthetic": true`. On this machine:
0.9458 for the model versus 0.9274 for the weighted baseline on held-out synthetic groups. It is
listed as synthetic everywhere it appears — `ranker_metrics.json`, `/api/meta` and Settings — because
the real feedback table is far too small to claim production quality.

**15. What would you do with two more weeks?**
Collect real feedback and retrain weekly on it; add provider embeddings behind the existing
`Embedder` interface and A/B them against TF-IDF; recruiter shortlists and interviews on the same
`feedback` table; Alembic + PostgreSQL for multi-instance deploys; OCR fallback; locale-aware copy
(the `users.locale` field and `strings.ts` are already in place).

---

## C. If something goes wrong during the demo

| Symptom | Cause | Fix |
| --- | --- | --- |
| Page loads but data is missing | Server was restarted on a different port | Use the URL printed by `run.py`, not an old tab |
| "Upload a resume first" on Matches | You are in a fresh account | Click **Load a sample resume** on the Resume page |
| Jobs sync says "unreachable" | Sandbox has no outbound access | Expected: the seed data is what the demo uses |
| `python run.py` prints "Server did not become healthy" | Port taken or install failed | Read the tail of `server.log`; `python run.py status`, then `stop` and start again |
| A score looks low | Deliberate: the sample job set is a realistic spread | Show "Why this %" — the breakdown explains it |
| Apply opens a blank tab | The employer's ATS blocked embedding; the job page always shows the raw URL and a **Copy link** button | Copy the URL into a normal browser tab — it is the same listing the 302 points at |
| A live posting sits at 40% although the title fits | The feed publishes the role, not the description, so the % uses title + named skills + location. Open the posting — the note under the heading says exactly this |
| You want fresher live postings | There is no refresh control in the UI by design | `POST /api/v1/jobs/market/refresh` or `python scripts/fetch_market_jobs.py`; the bundled snapshot keeps the 503 postings working with no network |
| Sample job has no "Original posting" link | The 60 sample postings are synthetic demo data — there is no real listing behind them | Correct on purpose: a link would 404. Sync a real source (`POST /api/v1/jobs/sync`) and those rows do carry the original link |
| "Your session ended" banner after an update | An old access token was cached by the browser | Sign in again with a demo button; tokens are now held in memory first, so this repairs itself |
