"""Sample postings must never link to a dead placeholder; real sources keep their link."""
from app.services.links import clean_url, is_external_url


def test_real_listing_urls_are_kept():
    for url in ("https://remotive.com/jobs/123",
                "http://arbeitnow.com/view/abc",
                "https://www.linkedin.com/jobs/view/42"):
        assert is_external_url(url)
        assert clean_url(url) == url


def test_placeholders_and_junk_are_dropped():
    for url in ("", None, "   ",
                "https://example.com/sample-jobs/001",
                "https://example.org/x",
                "http://localhost:3000/jobs/1",
                "javascript:alert(1)",
                "data:text/html,hi",
                "/jobs/1",
                "not-a-url"):
        assert not is_external_url(url), url
        assert clean_url(url) == ""


def test_samples_have_no_link_but_real_ingest_does():
    from app.services.adapters import remotive_row
    from seed.jobs import build_jobs

    assert all(job["url"] == "" for job in build_jobs())

    real = {"id": 7, "title": "Backend Engineer", "company_name": "Acme", "candidate_required_location": "Remote",
            "url": "https://remotive.com/jobs/7", "publication_date": "2025-01-01T00:00:00",
            "salary": "", "description": "Python, FastAPI"}
    assert remotive_row(real)["url"] == "https://remotive.com/jobs/7"

    fake = dict(real, url="https://example.com/sample-jobs/007")
    assert remotive_row(fake)["url"] == ""
