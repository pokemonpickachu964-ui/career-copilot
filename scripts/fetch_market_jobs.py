"""Refresh the committed snapshot of real, currently-open postings.

The app itself can refresh from Settings -> Sources; this script is the offline/CI equivalent:
    .venv/bin/python scripts/fetch_market_jobs.py [--limit 200]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services import market, market_feed  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args()

    from app.services.skilldict import extract

    raw, sha = market_feed.github_file()
    parsed = market_feed.parse_rows(raw.decode("utf-8", "replace"), extract)[: args.limit]
    market.SNAPSHOT.write_text(market._payload(parsed, sha))  # noqa: SLF001
    print(f"wrote {len(parsed)} real postings -> {market.SNAPSHOT.relative_to(ROOT)} (commit {sha[:10]})")
    first = parsed[0]
    print("newest:", first["title"], "|", first["company"], "|", first["location"], "|", first["url"][:60])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
