"""Outbound link hygiene.

Sample postings are synthetic demo rows: they have no real listing behind them, so they carry an
empty ``url`` instead of a dead placeholder. Anything ingested from a real source is kept only when
it is a plain http(s) address — never a javascript:/data:/relative value, and never a placeholder
domain that would 404 on the user.
"""
from urllib.parse import urlparse

PLACEHOLDER_HOSTS = {"example.com", "example.org", "example.net", "localhost", "127.0.0.1"}


def is_external_url(url: str | None) -> bool:
    """True only for links a user can safely open in a new tab."""
    if not url:
        return False
    candidate = url.strip()
    if not candidate.lower().startswith(("http://", "https://")):
        return False
    host = (urlparse(candidate).hostname or "").lower()
    if not host or "." not in host:
        return False
    return not (host in PLACEHOLDER_HOSTS or any(host.endswith("." + p) for p in PLACEHOLDER_HOSTS))


def clean_url(url: str | None) -> str:
    """Return the url when it is usable, otherwise an empty string."""
    return url.strip() if is_external_url(url) else ""
