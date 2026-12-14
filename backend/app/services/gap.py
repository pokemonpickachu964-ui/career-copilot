"""Gap advisor: retrieve the target role's ads, then explain what is missing."""
from seed.courses import COURSES, PROJECT_IDEAS

from app.services import matching, skilldict
from app.services.embed import embedder_for


def role_jobs(jobs: list, target_role: str, limit: int = 20) -> list:
    """Top ads for a target role: title match first, then TF-IDF on the JD text."""
    role = (target_role or "").strip().lower()
    if not role:
        role = "software engineer"
    words = [w for w in role.replace("/", " ").split() if len(w) > 2]
    scored = []
    embedder = embedder_for([job.jd_text or "" for job in jobs])
    for job in jobs:
        title = (job.title or "").lower()
        title_hits = sum(1 for w in words if w in title)
        lexical = embedder.similarity(role, f"{job.title} {job.jd_text or ''}")
        scored.append((title_hits * 0.6 + lexical, job))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [job for _, job in scored[:limit]]


def skill_prevalence(jobs: list) -> list[tuple[str, float]]:
    counts: dict[str, int] = {}
    for job in jobs:
        skills = set(skilldict.normalize_list(job.skills or skilldict.extract(job.jd_text or "")))
        for skill in skills:
            counts[skill] = counts.get(skill, 0) + 1
    total = max(1, len(jobs))
    ranked = [(skill, count / total) for skill, count in counts.items()]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return ranked


def _blurb(skill: str, prevalence: float, role: str) -> str:
    pct = int(round(prevalence * 100))
    return f"{skill} appears in {pct}% of the {role} ads we analysed, so recruiters screen for it."


def course_for(skill: str) -> tuple[str, int]:
    entry = COURSES.get(skill)
    if not entry:
        return "", 3
    return entry["url"], int(entry["weeks"])


def project_for(skill: str) -> str:
    entry = skilldict.dictionary().get(skill)
    category = entry.category if entry else "default"
    template = PROJECT_IDEAS.get(category) or PROJECT_IDEAS["default"]
    return template.format(skill=skill)


def build_roadmap(parsed: dict, target_role: str, jobs: list, llm_wording: dict | None = None) -> dict:
    role = (target_role or "").strip() or "Software Engineer"
    top_jobs = role_jobs(jobs, role)
    # Skill prevalence needs postings that actually state requirements. Title-only feed rows cannot,
    # so they only count as evidence when nothing richer exists for this role.
    detailed = [job for job in top_jobs if matching.detail_level(job) == "full"]
    prevalence = skill_prevalence(detailed or top_jobs)
    have = set(skilldict.normalize_list(parsed.get("skills") or []))
    have_lower = {s.lower() for s in have}
    related = {r.lower() for r in skilldict.related_skills(list(have))}

    missing: list[dict] = []
    for skill, share in prevalence:
        if skill.lower() in have_lower:
            continue
        if skill.lower() in related:
            continue  # related skill earns half credit already
        if share < 0.15:
            continue
        url, weeks = course_for(skill)
        item = {
            "skill": skill,
            "prevalence": round(share, 3),
            "why": _blurb(skill, share, role),
            "course_url": url,
            "eta_weeks": weeks,
            "project_idea": project_for(skill),
        }
        if llm_wording and skill in llm_wording:
            item["why"] = str(llm_wording[skill])[:300]
        missing.append(item)
        if len(missing) >= 8:
            break

    missing.sort(key=lambda item: (-item["prevalence"], item["eta_weeks"]))
    delta = estimate_delta(top_jobs, list(have), [m["skill"] for m in missing])
    phases = _timeline(missing)
    return {
        "target_role": role,
        "jobs_analysed": len(top_jobs),
        "have_skills": sorted(have),
        "top_missing_skills": missing,
        "score_delta_estimate": delta,
        "timeline": phases,
        "llm_provider": "llm" if llm_wording else "template",
    }


def _timeline(missing: list[dict]) -> list[dict]:
    phases, used_weeks, index = [], 0, 1
    for item in missing:
        if not phases or used_weeks + item["eta_weeks"] > 6:
            phases.append({"phase": index, "label": f"Weeks {used_weeks + 1}-{used_weeks + 4}",
                           "skills": [], "weeks": 0})
            index += 1
            used_weeks = 0
        phases[-1]["skills"].append(item["skill"])
        phases[-1]["weeks"] += item["eta_weeks"]
        used_weeks += item["eta_weeks"]
    for position, phase in enumerate(phases, start=1):
        start = sum(p["weeks"] for p in phases[: position - 1]) + 1
        end = start + max(1, phase["weeks"]) - 1
        phase["label"] = f"Week {start}-{end}"
        phase["phase"] = position
    return phases


def _skill_component(job_skills: list[str], have: list[str]) -> float:
    score, _, _ = matching.skill_fit(have, job_skills)
    return score


def match_with_extra(job, semantic: float, parsed: dict, profile_years: float, edu_level: int,
                     extra_skills: list[str]) -> float:
    have = skilldict.normalize_list(list(parsed.get("skills") or []) + list(extra_skills))
    skill = _skill_component(job.skills or [], have)
    exp = matching.experience_fit(max(float(parsed.get("total_years_experience") or 0), profile_years),
                                  float(job.min_exp_years or 0))
    edu = matching.education_fit(edu_level, job.education or "")
    total = (matching.WEIGHTS["semantic"] * semantic + matching.WEIGHTS["skill"] * skill
             + matching.WEIGHTS["experience"] * exp + matching.WEIGHTS["education"] * edu
             + matching.WEIGHTS["location"] * 0.5)
    return round(100 * total, 1)


def estimate_delta(top_jobs: list, have: list[str], missing: list[str]) -> dict:
    if not top_jobs:
        return {"avg_gain": 0.0, "jobs_above_70_gain": 0}
    baseline = []
    improved = []
    for job in top_jobs:
        base_skill = _skill_component(job.skills or [], have)
        new_skill = _skill_component(job.skills or [], have + missing)
        base = 100 * 0.25 * base_skill
        new = 100 * 0.25 * new_skill
        baseline.append(base)
        improved.append(new)
    gain = sum(improved) / len(improved) - sum(baseline) / len(baseline)
    return {"avg_gain": round(gain, 1), "jobs_above_70_gain": 0}


def simulate(rows: list[dict], added: list[str], parsed: dict) -> dict:
    """Recompute the skill part with the added skills; everything else is fixed."""
    base_scores, new_scores = [], []
    base_have = skilldict.normalize_list(parsed.get("skills") or [])
    extended = skilldict.normalize_list(base_have + list(added or []))
    for row in rows:
        job_skills = row["job_skills"]
        base_skill, _, _ = matching.skill_fit(base_have, job_skills)
        new_skill, _, _ = matching.skill_fit(extended, job_skills)
        other = (matching.WEIGHTS["semantic"] * row["semantic"]
                 + matching.WEIGHTS["experience"] * row["exp"]
                 + matching.WEIGHTS["education"] * row["edu"]
                 + matching.WEIGHTS["location"] * row["loc"])
        base_scores.append(round(100 * (other + matching.WEIGHTS["skill"] * base_skill), 1))
        new_scores.append(round(100 * (other + matching.WEIGHTS["skill"] * new_skill), 1))
    if not rows:
        return {"baseline_avg": 0.0, "simulated_avg": 0.0, "delta": 0.0,
                "baseline_above_70": 0, "simulated_above_70": 0, "added_skills": added, "per_job": []}
    base_avg = sum(base_scores) / len(base_scores)
    new_avg = sum(new_scores) / len(new_scores)
    return {
        "baseline_avg": round(base_avg, 1),
        "simulated_avg": round(new_avg, 1),
        "delta": round(new_avg - base_avg, 1),
        "baseline_above_70": sum(1 for s in base_scores if s >= 70),
        "simulated_above_70": sum(1 for s in new_scores if s >= 70),
        "added_skills": extended[len(base_have):],
        "per_job": [{"job_id": row["job_id"], "before": b, "after": a}
                    for row, b, a in zip(rows, base_scores, new_scores)],
    }
