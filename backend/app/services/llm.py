"""Optional LLM wording. Used only when LLM_BASE_URL, LLM_API_KEY and LLM_MODEL are set."""
import json
import logging

import httpx

from app.config import settings

log = logging.getLogger("careercopilot.llm")


def enabled() -> bool:
    return bool(settings.LLM_BASE_URL and settings.LLM_API_KEY and settings.LLM_MODEL)


def wording_for_gaps(role: str, skills: list[str]) -> dict[str, str] | None:
    """Return {skill: one-line why} or None on any problem. Never invents URLs."""
    if not enabled() or not skills:
        return None
    prompt = (
        "You are a career coach. For each skill in this JSON list, write one short sentence "
        "(max 25 words) saying why a candidate for the role should learn it. Reply with JSON "
        "only: an object mapping each skill name to the sentence. No URLs.\n"
        f"Role: {role}\nSkills: {json.dumps(skills)}"
    )
    try:
        response = httpx.post(
            f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
            json={
                "model": settings.LLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "response_format": {"type": "json_object"},
            },
            timeout=20.0,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            return None
        return {str(k): str(v)[:300] for k, v in parsed.items() if isinstance(v, (str, int, float))}
    except Exception as exc:  # noqa: BLE001 - any failure falls back to templates
        log.warning("llm_wording_failed", extra={"error": type(exc).__name__})
        return None
