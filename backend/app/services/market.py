"""Real, currently-open postings pulled from a public GitHub feed.

Why GitHub: the feed is community-maintained, rebuilt daily from company ATS links, MIT licensed, and
reachable without an API key. Every row keeps the employer's own apply URL, so nothing here is
generated. A snapshot is committed (`seed/market_jobs.json`) so the app works with no network at all;
`refresh()` re-pulls the live feed when GitHub is reachable.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.services import market_feed
from app.services.links import clean_url

log = logging.getLogger("careercopilot.market")

SNAPSHOT = Path(__file__).resolve().parents[2] / "seed" / "market_jobs.json"
SOURCE = "simplify-newgrad"
MAX_AGE_DAYS = 45

SENIORITY_YEARS = (("senior", 5.0), ("staff", 6.0), ("principal", 8.0), ("lead", 5.0),
                   ("engineer 2", 2.0), ("engineer ii", 2.0), ("engineer 1", 0.0),
                   ("engineer i", 0.0), ("junior", 0.0), ("new grad", 0.0),
                   ("graduate", 0.0), ("intern", 0.0))


def _snapshot() -> dict:
    try:
        return json.loads(SNAPSHOT.read_text())
    except (OSError, ValueError):
        return {"count": 0, "jobs": [], "fetched_at": None, "feed": None}


def info() -> dict:
    data = _snapshot()
    return {
        "source": SOURCE,
        "feed": data.get("feed"),
        "commit": (data.get("commit") or "")[:10],
        "fetched_at": data.get("fetched_at"),
        "count": data.get("count", len(data.get("jobs") or [])),
        "license": data.get("license"),
        "note": "Real postings, refreshed from the public feed; each row keeps the employer's apply URL.",
    }


def _years_for(title: str) -> float:
    text = title.lower()
    for token, years in SENIORITY_YEARS:
        if token in text:
            return years
    return 0.0


def _jd_text(row: dict) -> str:
    """The feed carries the role, the employer and the apply link — not the full description, so we
    never invent one. Kept short and boilerplate-free: this text is also the semantic base for
    title-level matching, and a shared sentence would make every posting look alike."""
    return f"{row['title']} at {row['company']} in {row['location']}."


def to_row(row: dict, now: datetime | None = None) -> dict:
    """Map one snapshot entry to the fields Job needs."""
    now = now or datetime.now(timezone.utc)
    url = clean_url(row.get("url"))
    return {
        "source": SOURCE,
        "source_id": _stable_id(url),
        "title": (row.get("title") or "")[:290],
        "company": (row.get("company") or "")[:290],
        "location": (row.get("location") or "Not specified")[:190],
        "country": row.get("country") or "",
        "is_remote": "remote" in (row.get("country") or "").lower()
        or "remote" in (row.get("location") or "").lower(),
        "visa_sponsorship": False,
        "salary_min": 0.0,
        "salary_max": 0.0,
        "currency": "",
        "jd_text": _jd_text(row),
        "skills": list(row.get("skills") or [])[:12],
        "min_exp_years": _years_for(row.get("title") or ""),
        "education": "",
        "url": url,
        "posted_at": now - timedelta(days=int(row.get("age_days") or 0)),
        "active": True,
    }


def _stable_id(url: str) -> str:
    return "ngp-" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


def rows() -> list[dict]:
    """Snapshot rows that still have a usable apply link."""
    now = datetime.now(timezone.utc)
    entries = []
    for raw in _snapshot().get("jobs") or []:
        row = to_row(raw, now)
        if row["url"] and row["title"] and row["company"]:
            entries.append(row)
    return entries


def is_title_only(jd_text: str | None) -> bool:
    return bool(jd_text) and jd_text.strip().startswith(TITLE_ONLY)


def _payload(parsed: list[dict], sha: str) -> str:
    import json as _json

    payload = {
        "source": SOURCE,
        "feed": f"https://github.com/{market_feed.REPO}",
        "file": market_feed.README,
        "license": "MIT",
        "commit": sha,
        "fetched_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "note": "Real postings from the community-maintained SimplifyJobs list; nothing generated.",
        "count": len(parsed),
        "jobs": parsed,
    }
    return _json.dumps(payload, indent=1) + "\n"


def refresh(limit: int = 600) -> dict:
    """Re-pull the live feed. Never raises: on any failure the committed snapshot stays in place."""
    from app.services.skilldict import extract  # noqa: PLC0415  (only needed on a live refresh)

    try:
        raw, sha = market_feed.github_file()
        parsed = market_feed.parse_rows(raw.decode("utf-8", "replace"), extract)[:limit]
        if not parsed:
            return {"ok": False, "reason": "feed returned no rows"}
        SNAPSHOT.write_text(_payload(parsed, sha))
        log.info("market_refreshed", extra={"extra_fields": {"count": len(parsed), "commit": sha[:10]}})
        return {"ok": True, "count": len(parsed), "commit": sha[:10]}
    except Exception as exc:  # network, HTTP, parse: the snapshot is the fallback
        log.warning("market_refresh_failed", extra={"extra_fields": {"error": str(exc)[:200]}})
        return {"ok": False, "reason": str(exc)[:200]}
