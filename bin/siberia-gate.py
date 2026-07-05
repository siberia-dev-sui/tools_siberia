#!/usr/bin/env python3
"""Pre-execution risk gate.

The gate is intentionally conservative. It returns exit code 0 only when the
current inputs satisfy policy. Anything missing or stale blocks execution.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return None


def age_seconds(value: str | None) -> float | None:
    t = parse_time(value)
    if t is None:
        return None
    return (datetime.now(timezone.utc) - t).total_seconds()


def load_json(path: str | None, default: Any) -> Any:
    if not path:
        return default
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path: str | None, payload: dict[str, Any]) -> None:
    if not path:
        return
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)


def main() -> int:
    ap = argparse.ArgumentParser(description="Siberia risk gate")
    ap.add_argument("--policy", default="configs/risk-policy.example.json")
    ap.add_argument("--health", default="state/health.json")
    ap.add_argument("--market", default="state/market_snapshot.json")
    ap.add_argument("--positions", default=None)
    ap.add_argument("--out", default="state/gate_decision.json")
    args = ap.parse_args()

    policy = load_json(args.policy, {})
    health = load_json(args.health, {})
    market = load_json(args.market, {})
    positions = load_json(args.positions, {})

    reasons: list[str] = []
    warnings: list[str] = []

    kill_switch = policy.get("kill_switch_file")
    if kill_switch and Path(kill_switch).exists():
        reasons.append(f"kill_switch_present:{kill_switch}")

    max_age = float(policy.get("max_snapshot_age_seconds", 120))
    m_age = age_seconds(market.get("checked_at") or market.get("generated_at"))
    if m_age is None:
        reasons.append("market_snapshot_missing_timestamp")
    elif m_age > max_age:
        reasons.append(f"market_snapshot_stale:{round(m_age, 1)}s")

    if health:
        if int(health.get("up", 0)) < int(health.get("total", 0)):
            reasons.append("health_not_all_up")
        max_latency = float(policy.get("max_endpoint_latency_ms", 2500))
        for endpoint in health.get("endpoints", []):
            if float(endpoint.get("latency_ms") or 0) > max_latency:
                reasons.append(f"endpoint_latency_high:{endpoint.get('name')}")
    else:
        reasons.append("health_snapshot_missing")

    allowed = set(policy.get("allowed_symbols", []))
    min_edge = float(policy.get("min_opportunity_edge_bps", 3.0))
    max_spread = float(policy.get("max_spread_bps", 12.0))
    opportunities = market.get("opportunities", [])
    passing = []
    for opp in opportunities:
        symbol = opp.get("symbol")
        edge = abs(float(opp.get("funding_diff_bps") or opp.get("edge_bps") or 0))
        spread = float(opp.get("max_spread_bps") or opp.get("spread_bps") or 0)
        if allowed and symbol not in allowed:
            continue
        if edge < min_edge:
            continue
        if spread > max_spread:
            continue
        passing.append(opp)

    if not passing:
        reasons.append("no_opportunity_passes_policy")

    daily_pnl = float(positions.get("daily_pnl_usd", 0) or 0)
    max_dd = float(policy.get("max_daily_drawdown_usd", 0) or 0)
    if max_dd > 0 and daily_pnl < -max_dd:
        reasons.append(f"daily_drawdown_exceeded:{daily_pnl}")

    open_notional = float(positions.get("open_notional_usd", 0) or 0)
    max_notional = float(policy.get("max_open_notional_usd", 0) or 0)
    if max_notional > 0 and open_notional > max_notional:
        reasons.append(f"open_notional_exceeded:{open_notional}")

    mode = policy.get("mode", "paper")
    if mode not in {"paper", "live"}:
        reasons.append(f"invalid_mode:{mode}")
    if mode == "live":
        warnings.append("live_mode_enabled")

    decision = {
        "schema": "siberia.gate-decision/v1",
        "checked_at": utc_now(),
        "decision": "BLOCK" if reasons else "ALLOW",
        "mode": mode,
        "reasons": reasons,
        "warnings": warnings,
        "passing_opportunities": passing[:10],
    }
    write_json(args.out, decision)
    print(json.dumps(decision, indent=2, sort_keys=True))
    return 2 if reasons else 0


if __name__ == "__main__":
    raise SystemExit(main())

