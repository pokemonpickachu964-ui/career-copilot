"""Skill matching boundaries and the ATS score parts."""
from app.services import ats, parser, skilldict


def test_c_does_not_match_cpp_or_csharp():
    assert skilldict.extract("Experience with C++ only") == ["C++"]
    assert skilldict.extract("Experience with C# only") == ["C#"]
    assert "C" in skilldict.extract("Wrote firmware in C")
    found = skilldict.extract("C, C++ and C# are different")
    assert found == ["C", "C++", "C#"]


def test_java_is_not_javascript():
    assert skilldict.extract("I write JavaScript") == ["JavaScript"]
    assert skilldict.extract("I write Java") == ["Java"]
    assert skilldict.extract("I write Java and JavaScript") == ["Java", "JavaScript"]


def test_r_is_case_sensitive_and_ignores_rd():
    assert skilldict.extract("Analysed data with R") == ["R"]
    assert "R" not in skilldict.extract("Led R&D projects")
    assert "R" not in skilldict.extract("ready to roll")


def test_go_is_not_english():
    assert "Go" in skilldict.extract("Backend services in Go")
    assert "Go" not in skilldict.extract("ready to go")


def test_nodejs_at_sentence_end():
    found = skilldict.extract("We used Node.js.")
    assert found == ["Node.js"]


def test_aliases_map_to_canonical_names():
    assert skilldict.canonical("postgres") == "PostgreSQL"
    assert skilldict.canonical("js") == "JavaScript"
    assert "PostgreSQL" in skilldict.extract("We use Postgres and psql")


def test_related_skills_exist():
    assert "Kubernetes" in skilldict.related_skills(["Docker"])
    assert skilldict.dictionary()["Python"].category == "language"


def test_ats_parts_sum_to_score():
    parsed = parser.parse_resume(
        "Ann Lee\nann@example.com | +91 9000000000\n"
        "SUMMARY\nBackend engineer with 2 years building APIs.\n"
        "SKILLS\nPython, FastAPI, PostgreSQL\n"
        "EXPERIENCE\nEngineer | Acme | Jan 2022 - Present\n"
        "- Built 5 services handling 2,000 requests per second.\n"
        "EDUCATION\nB.Tech Computer Science, 2021\n"
    )
    report = ats.build_report(parsed, [("Python", 1.0), ("FastAPI", 0.8), ("Kubernetes", 0.5)], "plain text")
    assert sum(part["score"] for part in report["sub_scores"].values()) == report["score"]
    assert 0 <= report["score"] <= 100
    assert report["fixes"], "missing Kubernetes must produce at least one fix"
    assert any("Kubernetes" in fix["line"] for fix in report["fixes"])
    assert all(part["score"] <= part["max"] for part in report["sub_scores"].values())


def test_weak_resume_scores_low():
    weak = parser.parse_resume(
        "Rahul\n\nEXPERIENCE\nWeb Developer\n- Responsible for websites.\n- Helped with bugs.\n\nSKILLS\nHTML\n"
    )
    report = ats.build_report(weak, [("Python", 1.0), ("SQL", 1.0)], "plain")
    assert report["score"] < 55
    assert any(fix["part"] == "impact" for fix in report["fixes"])


def test_required_skills_threshold():
    jds = ["Python and SQL", "Python and Docker", "SQL and Docker", "Python and Kubernetes"]
    ranked = ats.required_skills_from_jds(jds, threshold=0.5)
    names = [name for name, _ in ranked]
    assert names[0] in {"Python", "SQL"}
    assert "Kubernetes" not in names
