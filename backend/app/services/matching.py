"""Explainable match % and the ranker behind it."""
import re
from datetime import datetime, timezone

from app.services import skilldict

WEIGHTS = {"semantic": 0.35, "skill": 0.25, "experience": 0.15, "education": 0.15, "location": 0.10}
RANK_WEIGHTS = {"match": 0.85, "recency": 0.07, "salary": 0.05, "trust": 0.03}
RELATED_CREDIT = 0.5
SOURCE_TRUST = {"seed": 0.70, "remotive": 0.90, "arbeitnow": 0.85, "adzuna": 0.80,
                "jsearch": 0.80, "recruiter": 1.00, "employer": 1.00, "simplify-newgrad": 0.90}

# A live feed often ships only the role title and the apply link. Scoring a posting like that with the
# experience/education terms would invent requirements the employer never stated, so those weights are
# dropped and the remaining evidence is renormalised. `detail_level` says which mode was used.
TITLE_ONLY_WEIGHTS = ("semantic", "skill", "location")

# Bump when the scoring rules change: stored matches are then rebuilt once at startup.
SCORING_VERSION = "3"

EDU_LEVELS = [
    (5, re.compile(r"\bph\.?\s?d\b|doctorate", re.I)),
    (4, re.compile(r"\bm\.?tech\b|\bm\.?e\.?\b|\bm\.?sc\b|\bm\.?s\.?\b|\bmba\b|master", re.I)),
    (3, re.compile(r"\bb\.?tech\b|\bb\.?e\.?\b|\bb\.?sc\b|\bb\.?s\.?\b|\bbca\b|bachelor", re.I)),
    (2, re.compile(r"\bdiploma\b|polytechnic", re.I)),
    (1, re.compile(r"high school|12th|10th|hsc|ssc", re.I)),
]


def edu_level(text: str | None) -> int:
    if not text:
        return 0
    for level, pattern in EDU_LEVELS:
        if pattern.search(text):
            return level
    return 0


def highest_education(parsed: dict) -> int:
    levels = [edu_level(str(e.get("degree") or e.get("line") or "")) for e in parsed.get("education") or []]
    return max(levels) if levels else 0


def user_years(parsed: dict, profile_years: float = 0.0) -> float:
    parsed_years = float(parsed.get("total_years_experience") or 0.0)
    return max(parsed_years, float(profile_years or 0.0))


def skill_fit(resume_skills: list[str], job_skills: list[str]) -> tuple[float, list[str], list[str]]:
    required = skilldict.normalize_list(job_skills or [])
    if not required:
        return 0.5, [], []
    have = {s.lower(): s for s in resume_skills}
    related = {r.lower() for r in skilldict.related_skills(resume_skills)}
    matched: list[str] = []
    missing: list[str] = []
    credit = 0.0
    for skill in required:
        key = skill.lower()
        if key in have:
            matched.append(skill)
            credit += 1.0
        elif key in related:
            matched.append(skill)
            credit += RELATED_CREDIT
        else:
            missing.append(skill)
    return min(1.0, credit / len(required)), matched, missing


def experience_fit(years: float, required_years: float) -> float:
    if not required_years or required_years <= 0:
        return 1.0
    return min(1.0, years / required_years)


def education_fit(user_level: int, required_text: str) -> float:
    required = edu_level(required_text)
    if required == 0:
        return 1.0
    if user_level >= required:
        return 1.0
    if user_level == required - 1:
        return 0.5
    return 0.0


def location_fit(job_country: str, is_remote: bool, visa: bool, target_countries: list[str]) -> float:
    targets = {c.strip().lower() for c in (target_countries or []) if c and c.strip()}
    country = (job_country or "").strip().lower()
    if is_remote:
        return 1.0
    if country and country in targets:
        return 1.0
    if visa:
        return 0.5
    return 0.0


# Feeds that publish only the role, employer and apply link. They are matched on the evidence they
# actually provide, never against requirements we made up for them.
TITLE_ONLY_SOURCES = {"simplify-newgrad"}


def detail_level(job) -> str:
    """'full' when the posting carries a real description, 'title' when it is role + link only."""
    return "title" if getattr(job, "source", "") in TITLE_ONLY_SOURCES else "full"


def compute_match(
    *,
    resume_text: str,
    parsed: dict,
    profile,
    job,
    semantic: float,
) -> dict:
    resume_skills = skilldict.normalize_list(parsed.get("skills") or [])
    skill_score, matched, missing = skill_fit(resume_skills, job.skills or skilldict.extract(job.jd_text or ""))
    years = user_years(parsed, getattr(profile, "exp_years", 0.0) or 0.0)
    exp = experience_fit(years, float(job.min_exp_years or 0))
    edu = education_fit(highest_education(parsed), job.education or "")
    loc = location_fit(job.country, bool(job.is_remote), bool(job.visa_sponsorship),
                       getattr(profile, "target_countries", []) or [])
    parts = {
        # `semantic` arrives normalized to 0..1 by the Embedder (cosine / tuning constant)
        "semantic": round(max(0.0, min(1.0, semantic)), 3),
        "skill": round(skill_score, 3),
        "experience": round(exp, 3),
        "education": round(edu, 3),
        "location": round(loc, 3),
    }
    level = detail_level(job)
    if level == "title":
        weights = {k: WEIGHTS[k] for k in TITLE_ONLY_WEIGHTS}
        total = sum(weights.values())
        score = sum(weights[k] * parts[k] for k in weights) / total
    else:
        score = sum(WEIGHTS[k] * v for k, v in parts.items())
    match_score = round(100 * score, 1)
    return {
        "semantic_score": parts["semantic"],
        "skill_score": parts["skill"],
        "exp_fit": parts["experience"],
        "edu_fit": parts["education"],
        "location_fit": parts["location"],
        "match_score": match_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "detail_level": level,
    }


def recency_score(posted_at) -> float:
    if not posted_at:
        return 0.5
    now = datetime.now(timezone.utc)
    stamp = posted_at if posted_at.tzinfo else posted_at.replace(tzinfo=timezone.utc)
    days = max(0.0, (now - stamp).total_seconds() / 86400.0)
    return max(0.0, 1.0 - days / 60.0)


def salary_fit(job, market_median: float | None) -> float:
    if not job.salary_min and not job.salary_max:
        return 0.5
    low = job.salary_min or job.salary_max or 0
    high = job.salary_max or job.salary_min or 0
    midpoint = (low + high) / 2
    if not market_median or market_median <= 0:
        return 0.7
    return max(0.0, min(1.0, midpoint / market_median))


def trust_score(source: str) -> float:
    return SOURCE_TRUST.get((source or "").lower(), 0.65)


class Ranker:
    """0.85 match + 0.07 recency + 0.05 salary + 0.03 source trust."""

    name = "weighted"

    def rank(self, rows: list[dict], market_median: float | None = None) -> list[dict]:
        for row in rows:
            match = row["match"]["match_score"] / 100.0
            rec = recency_score(getattr(row["job"], "posted_at", None))
            median = row.get("_median", market_median)
            sal = salary_fit(row["job"], median)
            trust = trust_score(getattr(row["job"], "source", "seed"))
            row["rank_parts"] = {"match": round(match, 3), "recency": round(rec, 3),
                                 "salary": round(sal, 3), "source_trust": round(trust, 3)}
            row["rank_score"] = round(100 * (RANK_WEIGHTS["match"] * match + RANK_WEIGHTS["recency"] * rec
                                             + RANK_WEIGHTS["salary"] * sal + RANK_WEIGHTS["trust"] * trust), 2)
        return sorted(rows, key=lambda r: r["rank_score"], reverse=True)


def get_ranker() -> Ranker:
    try:
        from app.services.ranker_ml import MLRanker  # optional Phase 7 model

        ranker = MLRanker.load_if_available()
        if ranker is not None:
            return ranker
    except Exception:
        pass
    return Ranker()
