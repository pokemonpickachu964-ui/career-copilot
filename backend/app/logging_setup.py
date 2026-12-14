"""JSON logs. Never log resume text, email addresses, passwords or tokens."""
import json
import logging
import re
import sys
import time

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.I)
REDACT_KEYS = {"password", "token", "access_token", "refresh_token", "authorization",
               "resume_text", "jd_text", "parsed_json", "detail_text"}


def redact(value):
    if isinstance(value, str):
        value = EMAIL_RE.sub("[email]", value)
        return BEARER_RE.sub(r"\1[token]", value)
    if isinstance(value, dict):
        return {k: ("[redacted]" if k.lower() in REDACT_KEYS else redact(v)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage())[:500],
        }
        for key, value in getattr(record, "extra_fields", {}).items():
            payload[key] = redact(value)
        if record.exc_info and record.levelno >= logging.ERROR:
            payload["error"] = redact(self.formatException(record.exc_info))[-1200:]
        return json.dumps(payload, ensure_ascii=False)


def configure() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    for noisy in ("uvicorn.access", "httpx", "httpcore", "multipart"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").handlers = [handler]
    logging.getLogger("uvicorn.error").propagate = False
