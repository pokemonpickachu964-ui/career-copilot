"""Outbound link hygiene.

Sample postings are synthetic demo rows: they have no real listing behind them, so they carry an
empty ``url`` instead of a dead placeholder. Anything ingested from a real source is kept only when
it is a plain http(s) address — never a javascript:/data:/relative value, and never a placeholder
domain that would 404 on the user.
"""
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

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


# Campaign/referral noise added by aggregators. Employers' ATS pages do not need any of it, and
# carrying it makes the "apply" link look like a tracking redirect instead of the real listing.
TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "utm_id",
                   "ref", "referrer", "embed", "gh_src", "trk", "trackingid", "lever-source",
                   "src", "fbclid", "gclid"}


def canonical_url(url: str | None) -> str:
    """The employer's own listing, without aggregator tracking parameters."""
    if not is_external_url(url):
        return ""
    parsed = urlparse(url.strip())
    query = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
             if key.lower() not in TRACKING_PARAMS]
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path or "/", "", urlencode(query), ""))


def clean_url(url: str | None) -> str:
    """Return the employer's canonical link when it is usable, otherwise an empty string."""
    return canonical_url(url)


def host_of(url: str | None) -> str:
    return (urlparse(url or "").hostname or "").removeprefix("www.")
