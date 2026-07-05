# Trading Blueprint

This toolkit is meant to support a staged path to automated trading.

## Stage 0: Data Only

Goal: no orders, no keys.

- collect funding snapshots
- collect exchange health
- record latency
- build dashboard
- write usage/events ledger

Deliverable: `state/market_snapshot.json`, `state/health.json`, dashboard panels.

## Stage 1: Paper Trading

Goal: simulate fills conservatively.

- use real snapshots
- model taker/maker fees
- model slippage
- model funding receipt/payment
- write every simulated decision to ledger
- block if risk gate fails

Deliverable: paper PnL with drawdown and missed-opportunity report.

## Stage 2: Human-Approved Execution

Goal: the bot proposes; a human approves.

- executor receives a signed decision packet
- risk gate runs again immediately before order
- order size is tiny
- all actions are logged

Deliverable: small controlled fills with manual approval.

## Stage 3: Limited Automatic Execution

Goal: automatic, but constrained.

- trading-only keys
- IP allowlist
- max notional per symbol
- max daily loss
- max imbalance
- emergency stop file
- watchdog must be green

Deliverable: live system that can be stopped by deleting/creating a single kill-switch file.

## Recommended First Strategy

Start with **cross-venue funding differential**, not high-frequency scalping.

Why:

- does not require colocated latency
- can be measured before trading
- edge can be expressed in bps
- risk gate can block weak spreads
- paper trading is realistic enough to validate

Signal:

```text
same asset
funding_rate_venue_a - funding_rate_venue_b > threshold
estimated_edge > fees + slippage + borrow/capital buffer
both venues healthy
position imbalance below limit
```

Execution concept:

```text
long on venue where long side is favored
short on venue where short side is favored
rebalance when drift exceeds threshold
exit when funding edge collapses or risk gate blocks
```

## Do Not Start With

- blind market-making without inventory controls
- meme coin sniping
- latency arbitrage from a normal VPS
- strategies that need withdrawal keys
- strategies that rely on LLM decisions for order placement

