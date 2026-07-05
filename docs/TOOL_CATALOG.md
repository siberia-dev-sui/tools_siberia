# Tool Catalog

## `siberia-health.py`

Checks public or private HTTP endpoints, records latency and status, and writes a JSON health snapshot.

Typical use:

```bash
python3 bin/siberia-health.py --config configs/healthchecks.example.json --out state/health.json
```

Trading use:

- exchange API health
- RPC health
- internal bot health
- dashboard status rail

## `siberia-market-snapshot.py`

Collects public funding data from supported venues and writes a normalized snapshot.

Built-ins:

- Binance USD-M funding/premium index
- Hyperliquid `metaAndAssetCtxs`

Typical use:

```bash
python3 bin/siberia-market-snapshot.py --binance-symbols BTCUSDT,ETHUSDT --hyperliquid --out state/market_snapshot.json
```

Trading use:

- funding radar
- cross-venue funding differential
- paper trading inputs

## `siberia-gate.py`

Reads health, market snapshot, positions and a risk policy. Returns `ALLOW` or `BLOCK`.

Typical use:

```bash
python3 bin/siberia-gate.py \
  --policy configs/risk-policy.example.json \
  --health state/health.json \
  --market state/market_snapshot.json \
  --positions state/positions.example.json \
  --out state/gate_decision.json
```

Trading use:

- pre-order risk check
- paper executor guard
- live executor kill-switch guard

## `siberia-usage.py`

Append-only JSONL ledger for cost, signals, decisions and execution attempts.

Typical use:

```bash
python3 bin/siberia-usage.py log --node funding-radar --unit signal --amount 1
python3 bin/siberia-usage.py summary --ledger state/usage_ledger.jsonl
```

Trading use:

- API usage
- signals generated
- blocked trades
- paper fills
- live order attempts

## `siberia-watchdog.py`

Monitors heartbeat files and optional commands. Writes a watchdog status JSON.

Typical use:

```bash
python3 bin/siberia-watchdog.py --config configs/watchdog.example.json --once
```

Trading use:

- collector heartbeat
- executor heartbeat
- stale-data detection
- service-level health

## `siberia-web-radar.py`

Lightweight web/news radar using public endpoints. Writes deduplicated JSONL hits.

Typical use:

```bash
python3 bin/siberia-web-radar.py --query "Hyperliquid listing" --out state/web_radar.jsonl
```

Trading use:

- listings
- delistings
- exchange incidents
- exploit/depeg/news detection

## Rust Collector Template

`rust-templates/collector` is a minimal Rust project for fast market-data collectors.

Use it when Python is too slow or when you want a small always-on binary:

```bash
cp -r rust-templates/collector my-collector
cd my-collector
cargo build --release
```

