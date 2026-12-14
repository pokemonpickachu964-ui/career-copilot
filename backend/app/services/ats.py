"""Explainable ATS score: five parts that always add up to 100."""
import re

from app.services import skilldict

ACTION_VERBS = {
    "led", "built", "designed", "developed", "implemented", "launched", "improved", "reduced",
    "increased", "delivered", "owned", "migrated", "automated", "optimized", "optimised",
    "architected", "mentored", "managed", "created", "shipped", "drove", "achieved",
    "spearheaded", "streamlined", "scaled", "integrated", "analysed", "analyzed", "coordinated",
    "established", "negotiated", "resolved", "tested", "deployed", "refactored", "wrote",
    "presented", "automating", "building", "leading", "designed", "engineered", "trained",
    "partnered", "reduced", "generated", "designed",
}
QUANT_RE = re.compile(r"(\d+(?:\.\d+)?\s*%|\b\d+(?:\.\d+)?\s*(?:k|m|bn|lakh|crore|lpa|x)\b|[₹$€£]\s?\d|\b\d{2,}\b)")
WEAK_OPENERS = {"responsible", "worked", "helped", "assisted", "involved", "was", "were", "did", "participated"}

MAX = {"keywords": 30, "impact": 20, "verbs": 15, "format": 20, "contact": 15}


def _finding(line: str, impact: float, fix: str, part: str) -> dict:
    return {"line": line[:160], "impact": round(impact, 1), "fix": fix, "part": part}


def _bullets(parsed: dict) -> list[str]:
    out: list[str] = []
    for job in parsed.get("experience") or []:
        out.extend(b for b in (job.get("bullets") or []) if b.strip())
    for project in parsed.get("projects") or []:
        out.extend(b for b in (project.get("detail") or []) if b.strip())
    return out


def keyword_part(parsed: dict, required: list[tuple[str, float]]) -> tuple[float, list[dict]]:
    have = {s.lower() for s in parsed.get("skills") or []}
    findings: list[dict] = []
    if not required:
        return MAX["keywords"] * 0.7, [_finding("No job descriptions found for this role",
                                                -MAX["keywords"] * 0.3,
                                                "Pick a target role with sample jobs to get keyword feedback.",
                                                "keywords")]
    hits = 0
    weight_total = sum(w for _, w in required) or 1.0
    gotten = 0.0
    for skill, prevalence in required:
        if skill.lower() in have:
            hits += 1
            gotten += prevalence
        else:
            findings.append(_finding(
                f"Missing keyword: {skill} (in {int(prevalence * 100)}% of target job ads)",
                -round(MAX["keywords"] * prevalence / weight_total, 1),
                f"Add '{skill}' to your skills or a bullet that genuinely used it.",
                "keywords"))
    score = MAX["keywords"] * (gotten / weight_total)
    findings.sort(key=lambda f: f["impact"])
    return score, findings[:14]


def impact_part(bullets: list[str]) -> tuple[float, list[dict]]:
    findings: list[dict] = []
    if not bullets:
        return 0.0, [_finding("No experience bullets found", -MAX["impact"],
                              "Add 3-5 bullets per role, each ending in a measurable result.", "impact")]
    quantified = [b for b in bullets if QUANT_RE.search(b)]
    ratio = len(quantified) / len(bullets)
    score = MAX["impact"] * min(1.0, ratio / 0.6)
    for bullet in bullets:
        if not QUANT_RE.search(bullet):
            findings.append(_finding(bullet, -round(MAX["impact"] / max(len(bullets), 1), 1),
                                     "Add a number: %, users, latency, revenue, hours saved.",
                                     "impact"))
    return score, findings[:12]


def verb_part(bullets: list[str]) -> tuple[float, list[dict]]:
    findings: list[dict] = []
    if not bullets:
        return 0.0, [_finding("No experience bullets found", -MAX["verbs"],
                              "Start every bullet with a strong verb such as Built, Led, Reduced.", "verbs")]
    strong = 0
    for bullet in bullets:
        first = re.sub(r"[^A-Za-z]", "", bullet.split()[0]).lower() if bullet.split() else ""
        if first in ACTION_VERBS:
            strong += 1
        elif first in WEAK_OPENERS:
            findings.append(_finding(bullet, -1.5,
                                     f"Replace '{bullet.split()[0]}' with a strong verb (Built, Led, Delivered).",
                                     "verbs"))
        else:
            findings.append(_finding(bullet, -1.0,
                                     "Open with an action verb so the reader knows what you did.", "verbs"))
    score = MAX["verbs"] * min(1.0, (strong / len(bullets)) / 0.7)
    return score, findings[:12]


def format_part(parsed: dict) -> tuple[float, list[dict]]:
    findings: list[dict] = []
    score = 0.0
    words = int(parsed.get("word_count") or 0)
    if 250 <= words <= 1000:
        score += 6
    elif words < 250:
        findings.append(_finding(f"Resume is short ({words} words)", -6,
                                 "Aim for 350-800 words: more evidence of your work.", "format"))
    else:
        findings.append(_finding(f"Resume is long ({words} words)", -6,
                                 "Trim to under 1000 words; keep the most relevant 2 pages.", "format"))
    sections = set(parsed.get("sections_found") or [])
    for needed, points in (("experience", 5), ("education", 4), ("skills", 3)):
        if needed in sections:
            score += points
        else:
            findings.append(_finding(f"Missing '{needed.title()}' section heading", -points,
                                     f"Add a plain-text '{needed.title()}' heading; ATS parsers look for it.",
                                     "format"))
    if (parsed.get("experience") or []) and not findings:
        score += 2
    elif not parsed.get("experience"):
        findings.append(_finding("No dated work experience could be parsed", -2,
                                 "Write dates as 'Jan 2022 - Mar 2024' on the company line.", "format"))
    if QUANT_RE.search(" ".join(b for j in parsed.get("experience") or [] for b in j.get("bullets") or [])):
        score += 0.0
    return min(score, MAX["format"]), findings


def contact_part(parsed: dict) -> tuple[float, list[dict]]:
    contact = parsed.get("contact") or {}
    findings: list[dict] = []
    score = 0.0
    checks = [
        ("email", contact.get("email"), 4, "Add a professional email address near the top."),
        ("phone", contact.get("phone"), 3, "Add a phone number with country code, e.g. +91 98xxxxxx12."),
        ("name", contact.get("name"), 2, "Put your full name as the first line of the resume."),
        ("links", contact.get("links"), 2, "Add a LinkedIn or GitHub URL in plain text."),
        ("location", contact.get("location"), 1, "State the city and country you are applying from."),
    ]
    for label, value, points, fix in checks:
        if value:
            score += points
        else:
            findings.append(_finding(f"Missing {label}", -points, fix, "contact"))
    sections = set(parsed.get("sections_found") or [])
    if "summary" in sections:
        score += 2
    else:
        findings.append(_finding("No Summary section", -2,
                                 "Add a 2-line Summary naming your role and years of experience.", "contact"))
    if "projects" in sections or (parsed.get("projects") or []):
        score += 1
    return min(score, MAX["contact"]), findings


def build_report(parsed: dict, required: list[tuple[str, float]], ats_text: str) -> dict:
    keyword_score, keyword_findings = keyword_part(parsed, required)
    bullets = _bullets(parsed)
    impact_score, impact_findings = impact_part(bullets)
    verb_score, verb_findings = verb_part(bullets)
    format_score, format_findings = format_part(parsed)
    contact_score, contact_findings = contact_part(parsed)
    parts = {
        "keywords": {"label": "Keyword coverage vs target role", "score": round(keyword_score, 1), "max": MAX["keywords"],
                     "findings": keyword_findings},
        "impact": {"label": "Quantified achievements", "score": round(impact_score, 1), "max": MAX["impact"],
                   "findings": impact_findings},
        "verbs": {"label": "Strong action verbs", "score": round(verb_score, 1), "max": MAX["verbs"],
                  "findings": verb_findings},
        "format": {"label": "Parseability and format", "score": round(format_score, 1), "max": MAX["format"],
                   "findings": format_findings},
        "contact": {"label": "Contact details and sections", "score": round(contact_score, 1), "max": MAX["contact"],
                    "findings": contact_findings},
    }
    total = round(sum(p["score"] for p in parts.values()), 1)
    findings = [f for p in parts.values() for f in p["findings"]]
    findings.sort(key=lambda f: f["impact"])
    if total >= 80:
        verdict = "Strong: this resume will clear most ATS filters."
    elif total >= 60:
        verdict = "Good base: a few fixes will lift you past most filters."
    elif total >= 40:
        verdict = "Needs work: important keywords and numbers are missing."
    else:
        verdict = "Weak: the ATS is likely to filter this out. Start with the top fixes."
    return {
        "score": total,
        "verdict": verdict,
        "sub_scores": parts,
        "fixes": findings[:20],
        "ats_text": ats_text,
        "keyword_match": {
            "have": [s for s in (parsed.get("skills") or [])],
            "missing": [s for s, _ in required if s.lower() not in {x.lower() for x in (parsed.get("skills") or [])}],
        },
    }


def required_skills_from_jds(jd_texts: list[str], threshold: float = 0.25) -> list[tuple[str, float]]:
    """Skills that appear in at least `threshold` of the target role's job ads."""
    if not jd_texts:
        return []
    counts: dict[str, int] = {}
    for jd in jd_texts:
        for skill in set(skilldict.extract(jd)):
            counts[skill] = counts.get(skill, 0) + 1
    total = len(jd_texts)
    ranked = [(skill, count / total) for skill, count in counts.items() if count / total >= threshold]
    ranked.sort(key=lambda pair: pair[1], reverse=True)
    return ranked[:18]
