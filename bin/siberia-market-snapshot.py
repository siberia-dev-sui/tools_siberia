#!/usr/bin/env python3
"""Public funding snapshot collector.

Built-in public sources:
- Binance USD-M premium index endpoint
- Hyperliquid info/metaAndAssetCtxs endpoint

The output is normalized enough for a risk gate and paper-trading engine.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import parse, request


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: str, payload: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)


def http_json(url: str, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
    data = None
    headers = {"User-Agent": "siberia-market-snapshot/1.0"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = request.Request(url, data=data, method=method, headers=headers)
    with request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def norm_symbol(symbol: str) -> str:
    s = symbol.upper()
    for suffix in ("USDT", "USD", "-PERP", "PERP"):
        if s.endswith(suffix):
            s = s[: -len(suffix)]
    return s


def fetch_binance(symbols: list[str]) -> list[dict[str, Any]]:
    rows = []
    for symbol in symbols:
        qs = parse.urlencode({"symbol": symbol})
        url = f"https://fapi.binance.com/fapi/v1/premiumIndex?{qs}"
        started = time.perf_counter()
        try:
            payload = http_json(url)
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            rate = float(payload.get("lastFundingRate") or 0)
            rows.append({
                "venue": "binance-usdm",
                "symbol": norm_symbol(symbol),
                "raw_symbol": symbol,
                "funding_rate": rate,
                "funding_rate_bps": rate * 10000,
                "mark_price": float(payload.get("markPrice") or 0),
                "index_price": float(payload.get("indexPrice") or 0),
                "next_funding_time": payload.get("nextFundingTime"),
                "latency_ms": latency_ms,
                "ok": True,
            })
        except Exception as e:
            rows.append({
                "venue": "binance-usdm",
                "symbol": norm_symbol(symbol),
                "raw_symbol": symbol,
                "ok": False,
                "error": str(e),
            })
    return rows


def fetch_hyperliquid() -> list[dict[str, Any]]:
    started = time.perf_counter()
    try:
        payload = http_json("https://api.hyperliquid.xyz/info", method="POST", body={"type": "metaAndAssetCtxs"})
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
    except Exception as e:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return [{
            "venue": "hyperliquid",
            "ok": False,
            "latency_ms": latency_ms,
            "error": str(e),
        }]
    if not isinstance(payload, list) or len(payload) < 2:
        return [{"venue": "hyperliquid", "ok": False, "error": "unexpected_payload"}]
    universe = payload[0].get("universe", [])
    contexts = payload[1]
    rows = []
    for meta, ctx in zip(universe, contexts):
        coin = meta.get("name", "")
        try:
            rate = float(ctx.get("funding") or 0)
        except Exception:
            rate = 0.0
        rows.append({
            "venue": "hyperliquid",
            "symbol": norm_symbol(coin),
            "raw_symbol": coin,
            "funding_rate": rate,
            "funding_rate_bps": rate * 10000,
            "mark_price": float(ctx.get("markPx") or 0),
            "open_interest": float(ctx.get("openInterest") or 0),
            "latency_ms": latency_ms,
            "ok": True,
        })
    return rows


def build_opportunities(rows: list[dict[str, Any]], min_abs_diff_bps: float) -> list[dict[str, Any]]:
    by_symbol: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        if not row.get("ok"):
            continue
        by_symbol.setdefault(row["symbol"], []).append(row)

    opps = []
    for symbol, items in by_symbol.items():
        if len(items) < 2:
            continue
        items = sorted(items, key=lambda x: float(x.get("funding_rate_bps") or 0))
        low = items[0]
        high = items[-1]
        diff = float(high.get("funding_rate_bps") or 0) - float(low.get("funding_rate_bps") or 0)
        if abs(diff) < min_abs_diff_bps:
            continue
        opps.append({
            "symbol": symbol,
            "long_candidate": low["venue"],
            "short_candidate": high["venue"],
            "low_funding_bps": low.get("funding_rate_bps"),
            "high_funding_bps": high.get("funding_rate_bps"),
            "funding_diff_bps": diff,
            "venues": [x["venue"] for x in items],
        })
    return sorted(opps, key=lambda x: abs(x["funding_diff_bps"]), reverse=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Siberia public market snapshot collector")
    ap.add_argument("--binance-symbols", default="", help="Comma-separated symbols, e.g. BTCUSDT,ETHUSDT")
    ap.add_argument("--hyperliquid", action="store_true")
    ap.add_argument("--min-diff-bps", type=float, default=1.0)
    ap.add_argument("--out", default="state/market_snapshot.json")
    ap.add_argument("--heartbeat", default="state/market_snapshot.heartbeat")
    args = ap.parse_args()

    rows: list[dict[str, Any]] = []
    symbols = [s.strip().upper() for s in args.binance_symbols.split(",") if s.strip()]
    if symbols:
        rows.extend(fetch_binance(symbols))
    if args.hyperliquid:
        rows.extend(fetch_hyperliquid())

    payload = {
        "schema": "siberia.market-snapshot/v1",
        "checked_at": utc_now(),
        "markets": rows,
        "opportunities": build_opportunities(rows, args.min_diff_bps),
    }
    write_json(args.out, payload)
    hb = Path(args.heartbeat)
    hb.parent.mkdir(parents=True, exist_ok=True)
    hb.write_text(utc_now() + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
