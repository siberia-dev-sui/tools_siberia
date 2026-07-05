#!/usr/bin/env python3
"""Lightweight web/news radar for market events.

Uses public GDELT document search. No API key.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib import parse, request


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def hit_id(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]


def load_seen(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return set(x.strip() for x in path.read_text(encoding="utf-8").splitlines() if x.strip())


def save_seen(path: Path, seen: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(sorted(seen)) + "\n", encoding="utf-8")


def gdelt(query: str, limit: int) -> list[dict]:
    qs = parse.urlencode({
        "query": query,
        "mode": "artlist",
        "format": "json",
        "sort": "datedesc",
        "maxrecords": str(limit),
    })
    url = f"https://api.gdeltproject.org/api/v2/doc/doc?{qs}"
    req = request.Request(url, headers={"User-Agent": "siberia-web-radar/1.0"})
    with request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    rows = []
    for item in payload.get("articles", []):
        article_url = item.get("url", "")
        if not article_url:
            continue
        rows.append({
            "id": hit_id(article_url),
            "query": query,
            "title": item.get("title", ""),
            "url": article_url,
            "domain": item.get("domain", ""),
            "seen_date": item.get("seendate", ""),
            "source": "gdelt",
            "captured_at": utc_now(),
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Siberia web/news radar")
    ap.add_argument("--query", action="append", required=True, help="Can be repeated")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--out", default="state/web_radar.jsonl")
    ap.add_argument("--seen", default="state/web_radar.seen")
    args = ap.parse_args()

    out = Path(args.out)
    seen_path = Path(args.seen)
    seen = load_seen(seen_path)
    new_rows = []
    for query in args.query:
        for row in gdelt(query, args.limit):
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            new_rows.append(row)

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as f:
        for row in new_rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    save_seen(seen_path, seen)
    print(json.dumps({"captured_at": utc_now(), "new": len(new_rows), "out": str(out)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

