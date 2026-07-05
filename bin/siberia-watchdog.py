#!/usr/bin/env python3
"""Small watchdog for heartbeat files and commands."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: str, payload: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)


def check_heartbeat(chk: dict[str, Any]) -> dict[str, Any]:
    p = Path(chk["path"])
    max_age = float(chk.get("max_age_seconds", 60))
    if not p.exists():
        return {"name": chk["name"], "ok": False, "status": "missing", "path": str(p)}
    age = time.time() - p.stat().st_mtime
    return {
        "name": chk["name"],
        "ok": age <= max_age,
        "status": "up" if age <= max_age else "stale",
        "path": str(p),
        "age_seconds": round(age, 2),
        "max_age_seconds": max_age,
    }


def check_command(chk: dict[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            chk["cmd"],
            timeout=float(chk.get("timeout_seconds", 5)),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "name": chk["name"],
            "ok": proc.returncode == 0,
            "status": "up" if proc.returncode == 0 else "failed",
            "returncode": proc.returncode,
            "latency_ms": latency_ms,
            "stdout": proc.stdout[-500:],
            "stderr": proc.stderr[-500:],
        }
    except Exception as e:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "name": chk["name"],
            "ok": False,
            "status": "error",
            "latency_ms": latency_ms,
            "error": str(e),
        }


def run_once(config: dict[str, Any]) -> dict[str, Any]:
    results = []
    for chk in config.get("checks", []):
        if chk.get("type") == "heartbeat_file":
            results.append(check_heartbeat(chk))
        elif chk.get("type") == "command":
            results.append(check_command(chk))
        else:
            results.append({"name": chk.get("name", "unknown"), "ok": False, "status": "unknown_type"})
    ok = sum(1 for r in results if r["ok"])
    return {
        "schema": "siberia.watchdog/v1",
        "checked_at": utc_now(),
        "ok": ok,
        "total": len(results),
        "status": "up" if ok == len(results) else "degraded",
        "checks": results,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Siberia watchdog")
    ap.add_argument("--config", default="configs/watchdog.example.json")
    ap.add_argument("--out", default=None, help="Override state_out from config")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=float, default=30)
    args = ap.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    out = args.out or config.get("state_out", "state/watchdog.json")

    while True:
        payload = run_once(config)
        write_json(out, payload)
        print(json.dumps(payload, indent=2, sort_keys=True))
        if args.once:
            return 0 if payload["ok"] == payload["total"] else 2
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
