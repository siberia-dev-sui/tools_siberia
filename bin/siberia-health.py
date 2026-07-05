#!/usr/bin/env python3
"""HTTP health checker for trading infrastructure.

No third-party dependencies. Writes a JSON snapshot that dashboards, gates and
watchdogs can consume.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request, error


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str, payload: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)


def check_endpoint(endpoint: dict[str, Any], default_timeout: int) -> dict[str, Any]:
    name = endpoint["name"]
    method = endpoint.get("method", "GET").upper()
    body = endpoint.get("body")
    timeout = int(endpoint.get("timeout_seconds", default_timeout))
    expect_status = set(endpoint.get("expect_status", [200]))
    headers = {"User-Agent": "siberia-health/1.0"}
    headers.update(endpoint.get("headers", {}))

    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")

    req = request.Request(endpoint["url"], data=data, method=method, headers=headers)
    started = time.perf_counter()
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            status = int(resp.status)
            ok = status in expect_status
            return {
                "name": name,
                "url": endpoint["url"],
                "ok": ok,
                "status": "up" if ok else "bad_status",
                "http": status,
                "latency_ms": latency_ms,
                "checked_at": utc_now(),
            }
    except error.HTTPError as e:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        ok = int(e.code) in expect_status
        return {
            "name": name,
            "url": endpoint["url"],
            "ok": ok,
            "status": "up" if ok else "http_error",
            "http": int(e.code),
            "latency_ms": latency_ms,
            "error": str(e),
            "checked_at": utc_now(),
        }
    except Exception as e:  # network and timeout errors
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "name": name,
            "url": endpoint["url"],
            "ok": False,
            "status": "down",
            "http": None,
            "latency_ms": latency_ms,
            "error": str(e),
            "checked_at": utc_now(),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description="Siberia HTTP health checker")
    ap.add_argument("--config", default="configs/healthchecks.example.json")
    ap.add_argument("--out", default="state/health.json")
    args = ap.parse_args()

    cfg = load_json(args.config)
    default_timeout = int(cfg.get("timeout_seconds", 8))
    endpoints = cfg.get("endpoints", [])
    results = [check_endpoint(e, default_timeout) for e in endpoints]
    up = sum(1 for r in results if r["ok"])
    payload = {
        "schema": "siberia.health/v1",
        "checked_at": utc_now(),
        "up": up,
        "total": len(results),
        "endpoints": results,
    }
    write_json(args.out, payload)
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if up == len(results) else 2


if __name__ == "__main__":
    raise SystemExit(main())

