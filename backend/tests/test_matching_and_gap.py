"""Match score, ranker, and the gap advisor / simulator."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.services import gap, matching, parser, skilldict

RESUME_TEXT = """Backend Engineer
SKILLS
Python, FastAPI, PostgreSQL, Docker
EXPERIENCE
Engineer | Acme | Jan 2022 - Present
- Built 4 services handling 12,000 requests per day.
"""


def make_job(**overrides):
    base = dict(
        id=1, title="Backend Engineer", company="Acme", location="Bengaluru, India", country="India",
        is_remote=False, visa_sponsorship=False, salary_min=1500000, salary_max=2000000, currency="INR",
        jd_text="Python FastAPI PostgreSQL Docker REST API", skills=["Python", "FastAPI", "PostgreSQL"],
        min_exp_years=2.0, education="B.Tech", source="seed",
        posted_at=datetime.now(timezone.utc) - timedelta(days=2), active=True,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def profile(**overrides):
    base = dict(exp_years=2.0, target_countries=["India"])
    base.update(overrides)
    return SimpleNamespace(**base)


def test_skill_fit_full_and_related():
    score, matched, missing = matching.skill_fit(["Python", "FastAPI", "docker"], ["Python", "FastAPI", "Docker"])
    assert score == 1.0 and not missing and len(matched) == 3

    score, matched, missing = matching.skill_fit(["Docker"], ["Kubernetes"])
    assert score == 0.5, "a related skill earns half credit"
    assert matched == ["Kubernetes"] and missing == []

    score, _, _ = matching.skill_fit(["Python"], [])
    assert score == 0.5, "a job with no listed skills is neutral"


def test_experience_and_education_fit():
    assert matching.experience_fit(0, 0) == 1.0
    assert matching.experience_fit(1, 4) == 0.25
    assert matching.experience_fit(9, 3) == 1.0
    assert matching.education_fit(0, "") == 1.0
    assert matching.education_fit(3, "B.Tech") == 1.0
    assert matching.education_fit(2, "B.Tech") == 0.5
    assert matching.education_fit(1, "M.Tech") == 0.0


def test_location_fit_rules():
    assert matching.location_fit("Germany", True, False, ["India"]) == 1.0
    assert matching.location_fit("India", False, False, ["india"]) == 1.0
    assert matching.location_fit("Germany", False, True, ["India"]) == 0.5
    assert matching.location_fit("Germany", False, False, ["India"]) == 0.0


def test_match_score_uses_documented_weights():
    parsed = parser.parse_resume(RESUME_TEXT)
    job = make_job()
    result = matching.compute_match(resume_text=RESUME_TEXT, parsed=parsed, profile=profile(), job=job, semantic=1.0)
    expected = 100 * (0.35 * 1.0 + 0.25 * result["skill_score"] + 0.15 * result["exp_fit"]
                      + 0.15 * result["edu_fit"] + 0.10 * result["location_fit"])
    assert abs(result["match_score"] - round(expected, 1)) < 0.11
    assert result["semantic_score"] == 1.0
    assert result["missing_skills"] == []


def test_semantic_is_capped():
    parsed = parser.parse_resume(RESUME_TEXT)
    high = matching.compute_match(resume_text=RESUME_TEXT, parsed=parsed, profile=profile(), job=make_job(), semantic=1.4)
    low = matching.compute_match(resume_text=RESUME_TEXT, parsed=parsed, profile=profile(), job=make_job(), semantic=0.15)
    assert high["semantic_score"] == 1.0, "above 1 is clamped"
    assert low["semantic_score"] == 0.15
    assert high["match_score"] > low["match_score"]


def test_ranker_orders_by_weighted_score():
    ranker = matching.Ranker()
    fresh = make_job(id=1, posted_at=datetime.now(timezone.utc))
    stale = make_job(id=2, posted_at=datetime.now(timezone.utc) - timedelta(days=90))
    rows = [
        {"job": fresh, "match": {"match_score": 70}},
        {"job": stale, "match": {"match_score": 70}},
    ]
    ranked = ranker.rank(rows, market_median=1750000)
    assert [row["job"].id for row in ranked] == [1, 2]
    assert abs(ranked[0]["rank_parts"]["match"] - 0.70) < 0.001
    assert ranked[0]["rank_score"] > ranked[1]["rank_score"]
    assert round(sum(matching.RANK_WEIGHTS.values()), 3) == 1.0


def test_ranker_trust_and_recency_helpers():
    assert matching.recency_score(None) == 0.5
    assert matching.recency_score(datetime.now(timezone.utc)) > 0.99
    assert matching.trust_score("recruiter") == 1.0
    assert matching.trust_score("unknown-source") == 0.65


def test_gap_prevalence_and_roadmap():
    jobs = [
        make_job(id=1, skills=["Python", "Kubernetes"]),
        make_job(id=2, skills=["Python", "Kubernetes"]),
        make_job(id=3, skills=["Python", "Terraform"]),
    ]
    parsed = {"skills": ["Python"], "experience": [], "education": []}
    plan = gap.build_roadmap(parsed, "Backend Engineer", jobs)
    missing = {item["skill"]: item for item in plan["top_missing_skills"]}
    assert "Kubernetes" in missing
    assert "Python" not in missing, "skills the user already has are never suggested"
    assert missing["Kubernetes"]["prevalence"] == 0.667
    assert missing["Kubernetes"]["course_url"].startswith("https://")
    assert missing["Kubernetes"]["eta_weeks"] > 0
    assert plan["timeline"], "a timeline is always produced"
    assert plan["jobs_analysed"] == 3


def test_gap_never_invents_urls():
    from seed.courses import COURSES

    parsed = {"skills": [], "experience": [], "education": []}
    jobs = [make_job(id=1, skills=["Communication"])]
    plan = gap.build_roadmap(parsed, "Recruiter", jobs)
    for item in plan["top_missing_skills"]:
        if item["course_url"]:
            assert item["course_url"] == COURSES[item["skill"]]["url"]


def test_simulator_moves_the_average_up():
    parsed = {"skills": ["Python"], "experience": [], "education": []}
    rows = [
        {"job_id": 1, "job_skills": ["Python", "Kubernetes"], "semantic": 0.8, "exp": 1.0, "edu": 1.0, "loc": 1.0},
        {"job_id": 2, "job_skills": ["Python", "Kubernetes"], "semantic": 0.7, "exp": 1.0, "edu": 1.0, "loc": 0.5},
        {"job_id": 3, "job_skills": ["Python", "Kubernetes", "Go"], "semantic": 0.6, "exp": 1.0, "edu": 1.0, "loc": 0.0},
    ]
    base = gap.simulate(rows, [], parsed)
    after = gap.simulate(rows, ["Kubernetes"], parsed)
    assert after["simulated_avg"] > base["baseline_avg"]
    assert after["delta"] > 0
    assert len(after["per_job"]) == 3
    assert after["added_skills"] == ["Kubernetes"]


def test_simulator_handles_no_rows():
    result = gap.simulate([], ["Go"], {"skills": []})
    assert result["baseline_avg"] == 0.0
    assert result["delta"] == 0.0


def test_role_jobs_prefers_title_matches():
    jobs = [
        make_job(id=1, title="Data Analyst", jd_text="SQL Excel dashboards"),
        make_job(id=2, title="Backend Engineer", jd_text="Python APIs"),
        make_job(id=3, title="Backend Engineer (Python)", jd_text="Python FastAPI"),
    ]
    top = gap.role_jobs(jobs, "Backend Engineer", limit=2)
    assert [job.id for job in top] == [2, 3]


def test_normalize_list_dedupes():
    assert skilldict.normalize_list(["python", "Python", "JS", "JavaScript"]) == ["Python", "JavaScript"]


def test_embedder_normalizes_at_the_tuning_constant():
    from app.services.embed import TFIDF_FULL_COSINE, TfidfEmbedder

    class Fixed(TfidfEmbedder):
        def similarity(self, left: str, right: str) -> float:
            return 0.30

    embedder = Fixed()
    assert TFIDF_FULL_COSINE == 0.30
    assert embedder.score("a", "b") == 1.0
    assert round(embedder.score("a", "b") / 2, 3) == 0.5
