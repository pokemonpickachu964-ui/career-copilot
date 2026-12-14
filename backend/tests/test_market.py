"""The live-postings feed: parsing, mapping and the API contract around it."""
from datetime import datetime, timezone

from app.services import market, market_feed, matching
from app.services.links import is_external_url

README_FIXTURE = """
<table>
<tr>
<td><strong><a href="https://example.com/c/Acme">🔥 Acme</a></strong></td>
<td>Backend Engineer New Grad</td>
<td>Bengaluru, India</td>
<td><div><a href="https://boards.greenhouse.io/acme/jobs/1">Apply</a>
<a href="https://simplify.jobs/p/abc">Simplify</a></div></td>
<td>3d</td>
</tr>
<tr>
<td><strong><a href="https://example.com/c/Acme">↳</a></strong></td>
<td>Data Engineer, New Grad</td>
<td>Remote in USA</td>
<td><a href="https://jobs.ashbyhq.com/acme/2">Apply</a></td>
<td>1w</td>
</tr>
<tr>
<td>Broken Row</td><td>No link</td><td>Nowhere</td><td>nothing</td><td>2d</td>
</tr>
</table>
"""


def test_feed_parsing_keeps_real_apply_links():
    rows = market_feed.parse_rows(README_FIXTURE)
    assert len(rows) == 2  # the row without an apply link is dropped
    first, second = rows
    assert first["company"] == "Acme" and first["url"] == "https://boards.greenhouse.io/acme/jobs/1"
    assert first["country"] == "India" and first["age_days"] == 3
    assert second["company"] == "Acme"  # "↳" means "same employer as above"
    assert second["country"] == "Remote" and second["age_days"] == 7
    assert all(is_external_url(row["url"]) for row in rows)


def test_company_cap_keeps_the_list_varied():
    big = "<table>" + "".join(
        f"<tr><td>Same Co</td><td>Role {index}</td><td>Remote</td>"
        f'<td><a href="https://jobs.example.org/{index}">Apply</a></td><td>{index + 1}d</td></tr>'
        for index in range(market_feed.PER_COMPANY_CAP + 5)
    ) + "</table>"
    rows = market_feed.parse_rows(big)
    assert len(rows) == market_feed.PER_COMPANY_CAP
    assert len({row["title"] for row in rows}) == market_feed.PER_COMPANY_CAP


def test_market_row_mapping():
    row = market.to_row({"title": "Junior Backend Engineer", "company": "Acme", "location": "Pune, India",
                        "country": "India", "url": "https://boards.greenhouse.io/acme/1",
                        "age_days": 2, "skills": ["Python"]},
                       now=datetime(2026, 1, 10, tzinfo=timezone.utc))
    assert row["source"] == market.SOURCE
    assert row["url"] == "https://boards.greenhouse.io/acme/1"
    assert row["posted_at"].day == 8
    assert row["min_exp_years"] == 0.0
    assert "Acme" in row["jd_text"] and len(row["jd_text"]) < 200
    assert row["source_id"].startswith("ngp-")

    dropped = market.to_row({"title": "X", "company": "Y", "location": "Z",
                             "url": "https://example.com/sample-jobs/001"})
    assert dropped["url"] == ""


def test_live_postings_are_scored_on_the_evidence_they_have():
    class Job:
        def __init__(self, source, text):
            self.source, self.jd_text = source, text

    full = Job("seed", "Backend Engineer. Python, FastAPI, PostgreSQL, Docker. 3+ years. B.Tech.")
    thin = Job(market.SOURCE, "Backend Engineer at Acme in Pune, India.")
    assert matching.detail_level(full) == "full"
    assert matching.detail_level(thin) == "title"


def test_title_level_weights_ignore_requirements_that_were_never_published():
    weights = {k: matching.WEIGHTS[k] for k in matching.TITLE_ONLY_WEIGHTS}
    assert abs(sum(weights.values()) - (1 - matching.WEIGHTS["experience"] - matching.WEIGHTS["education"])) < 1e-9


def test_market_is_seeded_and_filterable(client, auth):
    page = client.get("/api/v1/jobs?limit=10&real_only=true", headers=auth).json()
    assert page["items"], "the bundled snapshot should be seeded at startup"
    assert all(item["source"] != "seed" for item in page["items"])
    assert all(item["is_live"] and not item["is_sample"] for item in page["items"])
    assert all(item["detail_level"] == "title" for item in page["items"])
    assert all(is_external_url(item["url"]) for item in page["items"])

    samples = client.get("/api/v1/jobs?limit=10&source=seed", headers=auth).json()["items"]
    assert all(item["is_sample"] for item in samples)

    info = client.get("/api/v1/jobs/market/info", headers=auth).json()
    assert info["count"] > 0 and info["active_in_db"] > 0
    assert "github.com" in (info["feed"] or "")


def test_apply_endpoint_redirects_to_the_employer_listing(client, auth):
    live = client.get("/api/v1/jobs?limit=1&real_only=true", headers=auth).json()["items"][0]
    assert live["url"].startswith("http")
    assert "utm_" not in live["url"] and "ref=Simplify" not in live["url"]
    assert live["host"] and live["host"] not in {"simplify.jobs", "example.com"}

    # no credentials needed: the tab that opens must land on the posting, not on a login page
    response = client.get(f"/api/v1/jobs/{live['id']}/apply", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"] == live["url"]

    sample = client.get("/api/v1/jobs?limit=1&source=seed", headers=auth).json()["items"][0]
    blocked = client.get(f"/api/v1/jobs/{sample['id']}/apply", follow_redirects=False)
    assert blocked.status_code == 409
    assert client.get("/api/v1/jobs/999999/apply", follow_redirects=False).status_code == 404
