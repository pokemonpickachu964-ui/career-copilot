"""Parser: sections, contact, date maths, overlap handling."""
from app.services import parser
from app.services.resume_files import ensure_sample_resumes
from app.services.textract import ats_plain_text, extract_text

CV = """Jane Doe
Pune, India | jane.doe@example.com | +91 90000 11111
https://github.com/janedoe

SUMMARY
Backend engineer with 3 years of experience.

SKILLS
Python, FastAPI, PostgreSQL, Docker

EXPERIENCE
Backend Engineer | Acme Ltd | Jan 2022 - Dec 2023
- Built 12 endpoints that served 40,000 requests per day.
- Reduced latency by 25%.

Senior Backend Engineer | Beta Corp | Jul 2023 - Present
- Led a team of 3 engineers.
- Cut cloud cost by 18%.

EDUCATION
B.Tech in Computer Science, Pune University, 2021
"""


def test_contact_details():
    parsed = parser.parse_resume(CV)
    contact = parsed["contact"]
    assert contact["email"] == "jane.doe@example.com"
    assert contact["name"] == "Jane Doe"
    assert "+91" in contact["phone"]
    assert any("github.com" in link for link in contact["links"])
    assert "Pune" in contact["location"]


def test_sections_and_skills():
    parsed = parser.parse_resume(CV)
    assert parsed["skills"][:4] == ["Python", "FastAPI", "PostgreSQL", "Docker"]
    assert {"experience", "education", "skills", "summary"}.issubset(set(parsed["sections_found"]))
    assert parsed["confidence"]["experience"] == 1.0
    assert parsed["confidence"]["education"] == 1.0


def test_overlapping_jobs_counted_once():
    parsed = parser.parse_resume(CV)
    assert len(parsed["experience"]) == 2
    # Jan 2022 -> Dec 2023 is 24 months, Jul 2023 -> now overlaps by 6 months.
    months = parsed["total_months_experience"]
    # Jan 2022 to today, merged: the 6 overlapping months are only counted once.
    naive = sum(months_in_range for months_in_range in
                [len(range(0, 24)), len(range(0, 42))])
    assert months < naive
    assert 55 <= months <= 62, months


def test_union_maths_is_exact():
    assert parser.total_months([]) == 0
    assert parser.total_months([(0, 11)]) == 12
    assert parser.total_months([(0, 11), (6, 17)]) == 18  # overlap merged
    assert parser.total_months([(0, 5), (6, 11)]) == 12  # adjacent months merged


def test_range_parsing_variants():
    assert parser.parse_ranges("Jan 2020 - Mar 2021")
    assert parser.parse_ranges("05/2019 to 07/2020")
    assert parser.parse_ranges("2021 - Present")
    assert parser.parse_ranges("no dates here") == []


def test_empty_experience_keeps_bullets():
    text = "Sam Rao\nsam@example.com\n\nEXPERIENCE\nWeb Developer | Freelance\n- Built sites for clients.\n"
    parsed = parser.parse_resume(text)
    assert len(parsed["experience"]) == 1
    assert parsed["experience"][0]["bullets"] == ["Built sites for clients."]


def test_sample_resumes_parse_from_pdf():
    for name, path in ensure_sample_resumes().items():
        text = extract_text(path.read_bytes(), name)
        parsed = parser.parse_resume(text)
        assert parsed["contact"]["email"], name
        assert parsed["skills"], name
        assert parsed["word_count"] > 60, name


def test_ats_plain_text_collapses_blank_lines():
    assert ats_plain_text("a\n\n\n b  c\n") == "a\nb c"
