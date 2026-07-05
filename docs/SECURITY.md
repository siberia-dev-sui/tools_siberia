# Security Model

This toolkit is designed for trading infrastructure, so the default posture is defensive.

## Non-Negotiable Rules

1. Never store withdrawal-enabled keys on the server.
2. Start with paper trading only.
3. Use read-only keys for monitoring.
4. Use trading-only keys only after paper trading has passed.
5. IP-allowlist every exchange key that supports it.
6. Keep balances small until execution is proven.
7. Every real order must pass a risk gate.
8. Every execution attempt must write an append-only ledger event.
9. Add a kill switch before adding strategy complexity.

## Recommended Key Classes

| Key type | Allowed | Use |
|---|---:|---|
| Public endpoints | yes | market data, funding, order books |
| Read-only key | yes | balances, positions, fills |
| Trading key | later | orders only, no withdrawals |
| Withdrawal key | never | not stored here |

## Deployment Separation

Recommended split:

- `data` server: collectors, market snapshots, dashboards
- `executor` server: order placement, isolated keys, strict firewall
- `operator` machine: manual approvals and emergency controls

For a small first version, one server is acceptable if it runs **paper mode only**.

## Risk Gate Requirements

Before any executor sends an order, it should check:

- health endpoints are up
- snapshot age is fresh
- venue latency is below threshold
- estimated edge exceeds fees and slippage
- maximum position size is not exceeded
- drawdown limit is not breached
- symbol is allowlisted
- mode is explicitly `paper` or `live`

`bin/siberia-gate.py` implements the portable gate contract.

## Secrets

Use `/etc/siberia-tools/siberia.env` or your secrets manager. Never commit:

- API keys
- private keys
- seed phrases
- exchange account IDs
- bearer tokens
- webhook secrets

