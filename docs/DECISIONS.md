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
