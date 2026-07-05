# tools_siberia

Portable operations toolkit for an advanced trading research server.

This repository packages the useful infrastructure patterns from the current VPS into a clean,
installable toolkit:

- exchange/API health checks
- usage and event ledger
- risk gate before execution
- watchdog and heartbeat monitor
- web/news radar for market events
- public market funding snapshot collector
- systemd and cron templates
- Rust collector template for low-latency ingestion

It is intentionally **not** an auto-trading bot. It is the safety and data layer you install before
connecting real execution.

## Quick Start

```bash
git clone https://github.com/siberia-dev-sui/tools_siberia.git
cd tools_siberia
cp configs/siberia.env.example .env
./install/install.sh --prefix /opt/siberia-tools
```

Run the tools locally first:

```bash
python3 bin/siberia-health.py --config configs/healthchecks.example.json
python3 bin/siberia-market-snapshot.py --binance-symbols BTCUSDT,ETHUSDT --hyperliquid
python3 bin/siberia-gate.py --policy configs/risk-policy.example.json --health state/health.json --market state/market_snapshot.json
```

## Recommended Server Layout

```text
/opt/siberia-tools/       toolkit binaries and docs
/etc/siberia-tools/       local config and secrets, not committed
/var/lib/siberia-tools/   state, snapshots, ledgers
/var/log/siberia-tools/   logs
```

## Tool Catalog

Read [docs/TOOL_CATALOG.md](docs/TOOL_CATALOG.md).

## Installation

Read [docs/INSTALL.md](docs/INSTALL.md).

## Trading Blueprint

Read [docs/TRADING_BLUEPRINT.md](docs/TRADING_BLUEPRINT.md).

## Security

Read [docs/SECURITY.md](docs/SECURITY.md).

Core rule: never put withdrawal keys on this server. Start with paper trading, then read-only keys,
then trading-only API keys with strict IP allowlists and minimal balances.

