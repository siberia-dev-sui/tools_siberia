#!/usr/bin/env python3
"""Append-only usage/event ledger."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_meta(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    return json.loads(raw)


def cmd_log(args: argparse.Namespace) -> int:
    path = Path(args.ledger)
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "ts": utc_now(),
        "node": args.node,
        "unit": args.unit,
        "amount": float(args.amount),
        "status": args.status,
        "meta": parse_meta(args.meta),
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, sort_keys=True) + "\n")
    print(json.dumps(event, indent=2, sort_keys=True))
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    totals: dict[tuple[str, str, str], float] = defaultdict(float)
    count = 0
    path = Path(args.ledger)
    if not path.exists():
        print(json.dumps({"events": 0, "totals": []}, indent=2))
        return 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            event = json.loads(line)
            count += 1
            key = (event.get("node", ""), event.get("unit", ""), event.get("status", "ok"))
            totals[key] += float(event.get("amount", 0))
    rows = [
        {"node": n, "unit": u, "status": s, "amount": amount}
        for (n, u, s), amount in sorted(totals.items())
    ]
    print(json.dumps({"events": count, "totals": rows}, indent=2, sort_keys=True))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Siberia usage/event ledger")
    ap.add_argument("--ledger", default="state/usage_ledger.jsonl")
    sub = ap.add_subparsers(required=True)

    log = sub.add_parser("log")
    log.add_argument("--node", required=True)
    log.add_argument("--unit", required=True)
    log.add_argument("--amount", default=1)
    log.add_argument("--status", default="ok")
    log.add_argument("--meta", help="JSON object")
    log.set_defaults(func=cmd_log)

    summary = sub.add_parser("summary")
    summary.set_defaults(func=cmd_summary)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

