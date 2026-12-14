"""Read and parse the public SimplifyJobs job feed (HTML table in a README, MIT licensed).

Kept separate from `market` so the parsing rules can be unit-tested without any network access.
"""
from __future__ import annotations

import base64
import json
import re
import urllib.request

REPO = "SimplifyJobs/New-Grad-Positions"
README = "README.md"
API = "https://api.github.com/repos/{repo}/contents/{path}"

ROW_RE = re.compile(r"<tr>(.*?)</tr>", re.S)
CELL_RE = re.compile(r"<td>(.*?)</td>", re.S)
LINK_RE = re.compile(r'href="([^"]+)"')
TAG_RE = re.compile(r"<[^>]+>")
AGE_RE = re.compile(r"(\d+)\s*([dhw])", re.I)
PER_COMPANY_CAP = 8

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS",
    "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY",
    "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
    "WI", "WY", "DC",
}
COUNTRIES = (
    ("india", "India"), ("canada", "Canada"), ("germany", "Germany"),
    ("united kingdom", "United Kingdom"), ("ireland", "Ireland"), ("australia", "Australia"),
    ("singapore", "Singapore"), ("netherlands", "Netherlands"), ("israel", "Israel"),
    ("japan", "Japan"), ("united arab emirates", "United Arab Emirates"),
    ("switzerland", "Switzerland"), ("france", "France"), ("spain", "Spain"),
    ("united states", "United States"), ("usa", "United States"),
)


def github_file(repo: str = REPO, path: str = README) -> tuple[bytes, str]:
    """Fetch one file from GitHub. Returns (content, blob sha) and needs no credentials."""
    request = urllib.request.Request(
        API.format(repo=repo, path=path),
        headers={"Accept": "application/vnd.github+json", "User-Agent": "careercopilot-market"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
        sha = payload.get("sha", "")
    return base64.b64decode(payload["content"]), sha


def text_of(cell: str) -> str:
    value = TAG_RE.sub(" ", cell)
    for entity, char in (("&amp;", "&"), ("&#39;", "'"), ("&quot;", '"'), ("&nbsp;", " ")):
        value = value.replace(entity, char)
    return re.sub(r"\s+", " ", value).strip()


def country_of(location: str) -> str:
    text = (location or "").lower()
    if not text:
        return ""
    if "remote" in text:
        return "Remote"
    for name, country in COUNTRIES:
        if name in text:
            return country
    tail = text.rsplit(",", 1)[-1].strip().upper()
    if tail in US_STATES:
        return "United States"
    return ""


def age_days(cell: str) -> int:
    match = AGE_RE.search(text_of(cell))
    if not match:
        return 30
    value, unit = int(match.group(1)), match.group(2).lower()
    return value * 7 if unit == "w" else value


def parse_rows(markdown: str, extract_skills=None) -> list[dict]:
    """Turn the README table into plain posting dicts, freshest first."""
    rows, seen, last_company = [], set(), ""
    for block in ROW_RE.findall(markdown):
        cells = CELL_RE.findall(block)
        if len(cells) < 5:
            continue
        company = text_of(cells[0]).replace("🔥", "").strip()
        if company in {"↳", "↳ ", "", "-"}:
            company = last_company
        last_company = company or last_company
        title = text_of(cells[1])
        location = text_of(cells[2])
        links = [url for url in LINK_RE.findall(cells[3]) if "simplify.jobs/p/" not in url]
        if not company or not title or not links:
            continue
        url = links[0].replace("&amp;", "&")
        key = (company.lower(), title.lower(), url)
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "company": company[:290],
            "title": title[:290],
            "location": location[:190] or "Not specified",
            "country": country_of(location),
            "url": url,
            "age_days": age_days(cells[4]),
            "skills": extract_skills(f"{title} {location}") if extract_skills else [],
        })
    rows.sort(key=lambda row: row["age_days"])
    # A single employer often posts the same role for many teams; keep the variety readable.
    capped, per_company = [], {}
    for row in rows:
        key = row["company"].lower()
        if per_company.get(key, 0) >= PER_COMPANY_CAP:
            continue
        per_company[key] = per_company.get(key, 0) + 1
        capped.append(row)
    return capped
