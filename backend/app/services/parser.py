"""Rule-based resume parser: sections, contact details, jobs, education, skills."""
import re
from datetime import date

from app.services import skilldict

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

SECTION_HEADINGS = {
    "summary": ["summary", "profile", "objective", "about me", "career objective", "professional summary"],
    "experience": ["experience", "work experience", "employment", "professional experience",
                   "work history", "internships", "internship experience"],
    "education": ["education", "academic", "academics", "qualifications", "educational qualifications"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "skill set"],
    "projects": ["projects", "personal projects", "academic projects", "key projects"],
    "certifications": ["certifications", "certificates", "licenses", "courses"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments"],
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:(?:\+|00)\d{1,3}[\s\-.]?)?(?:\(?\d{2,5}\)?[\s\-.]?)?\d{3,5}[\s\-.]?\d{3,5}")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com|gitlab\.com)/[A-Za-z0-9_\-./%]+", re.I)
DATE_RANGE_RE = re.compile(
    r"(?:(?P<m1>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*)?(?P<y1>(?:19|20)\d{2})"
    r"\s*(?:-|–|—|to|until|through)\s*"
    r"(?:(?P<m2>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*)?"
    r"(?P<y2>(?:19|20)\d{2}|present|current|now|till date|date)",
    re.I,
)
NUMERIC_RANGE_RE = re.compile(r"(?P<m1>\d{1,2})/(?P<y1>(?:19|20)\d{2})\s*(?:-|–|—|to)\s*(?:(?P<m2>\d{1,2})/(?P<y2>(?:19|20)\d{2})|(?P<present>present|current))", re.I)
DEGREE_RE = re.compile(
    r"\b(b\.?tech|b\.?e\.?|b\.?sc|b\.?s\.?|b\.?a\.?|m\.?tech|m\.?e\.?|m\.?sc|m\.?s\.?|mca|bca|mba|ph\.?d|"
    r"bachelor(?:'s)?|master(?:'s)?|doctorate|diploma|high school|12th|10th)\b", re.I)
BULLET_RE = re.compile(r"^\s*[•▪◦‣∙·*\-–—›»]\s*")
ACTION_SECTION_SPLIT = re.compile(r"\s*[|·•]\s*|\s+[-–—]\s+|\s+at\s+", re.I)


def _norm_heading(line: str) -> str:
    cleaned = re.sub(r"[^a-z& ]", " ", line.lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def split_sections(text: str) -> tuple[dict[str, list[str]], list[str]]:
    """Group lines under headings; return (sections, preamble lines)."""
    sections: dict[str, list[str]] = {key: [] for key in SECTION_HEADINGS}
    preamble: list[str] = []
    current = None
    for raw in text.split("\n"):
        line = raw.strip()
        heading = _norm_heading(line)
        matched = None
        if heading and len(heading) <= 40:
            for key, words in SECTION_HEADINGS.items():
                if heading in words:
                    matched = key
                    break
        if matched:
            current = matched
            continue
        if current:
            sections[current].append(line)
        else:
            preamble.append(line)
    return sections, preamble


def parse_contact(text: str, preamble: list[str]) -> dict:
    head = "\n".join(preamble[:15]) if preamble else "\n".join(text.split("\n")[:15])
    name = ""
    for line in (preamble or text.split("\n")):
        candidate = line.strip()
        if not candidate or EMAIL_RE.search(candidate) or URL_RE.search(candidate):
            continue
        if len(candidate) > 60 or any(ch.isdigit() for ch in candidate):
            continue
        if 1 <= len(candidate.split()) <= 4:
            name = candidate
            break
    email = EMAIL_RE.search(text)
    phones = [m.group(0).strip() for m in PHONE_RE.finditer(head)]
    phone = ""
    for candidate in phones:
        digits = re.sub(r"\D", "", candidate)
        if 8 <= len(digits) <= 15:
            phone = candidate
            break
    links = sorted({m.group(0) for m in URL_RE.finditer(text)})
    location = ""
    place = re.compile(r"\b(india|usa|united states|uk|united kingdom|germany|canada|singapore|uae|"
                       r"australia|france|netherlands|spain|sweden|ireland|poland|remote|dubai|"
                       r"bengaluru|bangalore|mumbai|pune|delhi|gurugram|hyderabad|chennai|noida|kochi)\b",
                       re.I)
    for line in preamble[:8]:
        for segment in re.split(r"[|,]", line):
            if place.search(segment) and not EMAIL_RE.search(segment) and not URL_RE.search(segment):
                location = segment.strip()
                break
        if location:
            break
    return {
        "name": name,
        "email": email.group(0) if email else "",
        "phone": phone,
        "links": links[:4],
        "location": location,
    }


def _month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def parse_ranges(line: str) -> list[tuple[int, int]]:
    """(start_month_index, end_month_index) intervals found on a line."""
    today = date.today()
    today_index = _month_index(today.year, today.month)
    out = []
    for match in NUMERIC_RANGE_RE.finditer(line):
        start = _month_index(int(match.group("y1")), max(1, min(12, int(match.group("m1")))))
        if match.group("present"):
            end = today_index
        else:
            end = _month_index(int(match.group("y2")), max(1, min(12, int(match.group("m2") or 1))))
        if end >= start:
            out.append((start, end))
    if out:
        return out
    for match in DATE_RANGE_RE.finditer(line):
        y1 = int(match.group("y1"))
        m1 = MONTHS.get((match.group("m1") or "jan")[:3].lower(), 1)
        tail = match.group("y2")
        if tail.lower() in {"present", "current", "now", "till date", "date"}:
            end = today_index
        else:
            y2 = int(tail)
            m2 = MONTHS.get((match.group("m2") or "dec")[:3].lower(), 12)
            end = _month_index(y2, m2)
        start = _month_index(y1, m1)
        if end >= start:
            out.append((start, end))
    return out


def total_months(intervals: list[tuple[int, int]]) -> int:
    """Union of intervals, so overlapping jobs are not double counted."""
    if not intervals:
        return 0
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return sum(end - start + 1 for start, end in merged)


def _split_title_company(line: str) -> tuple[str, str]:
    parts = [p.strip(" ,;") for p in ACTION_SECTION_SPLIT.split(line) if p.strip(" ,;")]
    parts = [re.sub(DATE_RANGE_RE, "", p).strip(" ,;-(–—") for p in parts]
    parts = [re.sub(NUMERIC_RANGE_RE, "", p).strip(" ,;-(–—") for p in parts]
    parts = [p for p in parts if p and not re.fullmatch(r"[\d\s\-–—/]+", p)]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def parse_experience(lines: list[str]) -> list[dict]:
    jobs: list[dict] = []
    current: dict | None = None
    pending_header = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        intervals = parse_ranges(line)
        is_bullet = bool(BULLET_RE.match(raw))
        if intervals and not is_bullet:
            title, company = _split_title_company(line)
            if not title and pending_header:
                title, company = _split_title_company(pending_header)
            current = {"title": title, "company": company,
                       "months": total_months(intervals), "bullets": [],
                       "period": line[:60]}
            jobs.append(current)
            pending_header = ""
            continue
        if is_bullet:
            if current is None and pending_header:
                title, company = _split_title_company(pending_header)
                current = {"title": title, "company": company, "months": 0,
                           "bullets": [], "period": "no dates found"}
                jobs.append(current)
                pending_header = ""
            if current is not None:
                current["bullets"].append(BULLET_RE.sub("", raw).strip())
            continue
        if current is None:
            pending_header = line
        elif not current["bullets"] and not current["title"]:
            current["title"], current["company"] = _split_title_company(line)
        elif len(line) > 30:
            current["bullets"].append(line)
    for job in jobs:
        job["bullets"] = [b for b in job["bullets"] if b][:12]
    return jobs


def parse_education(lines: list[str]) -> list[dict]:
    out: list[dict] = []
    for raw in lines:
        line = raw.strip()
        if not line or BULLET_RE.match(raw) and len(line) < 8:
            continue
        if not DEGREE_RE.search(line) and not re.search(r"(19|20)\d{2}", line):
            continue
        years = re.findall(r"(19|20)\d{2}", line)
        degree = DEGREE_RE.search(line)
        out.append({
            "degree": degree.group(0) if degree else "",
            "line": line,
            "year": re.search(r"(?:19|20)\d{2}", line).group(0) if years else "",
        })
        if len(out) >= 6:
            break
    return out


def parse_projects(lines: list[str]) -> list[dict]:
    projects: list[dict] = []
    current: dict | None = None
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if BULLET_RE.match(raw):
            if current:
                current["detail"].append(BULLET_RE.sub("", raw).strip())
            continue
        current = {"name": line[:120], "detail": []}
        projects.append(current)
        if len(projects) >= 8:
            break
    return projects


def parse_resume(text: str) -> dict:
    sections, preamble = split_sections(text)
    contact = parse_contact(text, preamble)
    experience = parse_experience(sections["experience"])
    skills = skilldict.extract(text)
    if not skills and sections["skills"]:
        skills = skilldict.extract("\n".join(sections["skills"]))
    education = parse_education(sections["education"])
    projects = parse_projects(sections["projects"])
    intervals: list[tuple[int, int]] = []
    for line in sections["experience"]:
        intervals.extend(parse_ranges(line))
    months = total_months(intervals)
    confidence = {
        "contact": 1.0 if contact["email"] and contact["phone"] else (0.6 if contact["email"] else 0.2),
        "experience": 1.0 if experience else 0.0,
        "education": 1.0 if education else 0.0,
        "skills": round(min(1.0, len(skills) / 8), 2),
        "projects": 1.0 if projects else 0.0,
    }
    sections_found = [k for k, v in sections.items() if any(v)]
    return {
        "contact": contact,
        "summary": " ".join(l for l in sections["summary"] if l)[:1200],
        "experience": experience,
        "education": education,
        "skills": skills,
        "projects": projects,
        "certifications": [l.strip() for l in sections["certifications"] if l.strip()][:10],
        "achievements": [l.strip() for l in sections["achievements"] if l.strip()][:10],
        "total_months_experience": months,
        "total_years_experience": round(months / 12, 2),
        "sections_found": sections_found,
        "confidence": confidence,
        "word_count": len(text.split()),
    }
