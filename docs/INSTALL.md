# Installation Guide

This guide assumes a fresh Ubuntu/Debian-style VPS.

## 1. Base Packages

```bash
sudo apt-get update
sudo apt-get install -y git python3 python3-venv python3-pip curl jq ca-certificates
```

Optional for Rust collectors:

```bash
curl https://sh.rustup.rs -sSf | sh
source "$HOME/.cargo/env"
```

## 2. Clone and Install

```bash
git clone https://github.com/siberia-dev-sui/tools_siberia.git
cd tools_siberia
cp configs/siberia.env.example .env
./install/install.sh --prefix /opt/siberia-tools
```

The installer copies:

- `bin/*` to `/opt/siberia-tools/bin`
- `docs/*` to `/opt/siberia-tools/docs`
- config examples to `/etc/siberia-tools`
- systemd templates to `/etc/siberia-tools/systemd`
- cron examples to `/etc/siberia-tools/cron`

It does not enable trading, systemd services, cron jobs, or secrets by itself.

## 3. Configure

```bash
sudo mkdir -p /etc/siberia-tools
sudo cp configs/*.example.json /etc/siberia-tools/
sudo cp configs/siberia.env.example /etc/siberia-tools/siberia.env
sudo nano /etc/siberia-tools/siberia.env
```

Do not commit `/etc/siberia-tools/siberia.env`.

## 4. Run Smoke Tests

```bash
python3 /opt/siberia-tools/bin/siberia-health.py \
  --config /etc/siberia-tools/healthchecks.example.json \
  --out /var/lib/siberia-tools/health.json

python3 /opt/siberia-tools/bin/siberia-market-snapshot.py \
  --binance-symbols BTCUSDT,ETHUSDT,SOLUSDT \
  --hyperliquid \
  --out /var/lib/siberia-tools/market_snapshot.json

python3 /opt/siberia-tools/bin/siberia-gate.py \
  --policy /etc/siberia-tools/risk-policy.example.json \
  --health /var/lib/siberia-tools/health.json \
  --market /var/lib/siberia-tools/market_snapshot.json \
  --out /var/lib/siberia-tools/gate_decision.json
```

## 5. Optional: systemd Watchdog

```bash
sudo cp systemd/siberia-watchdog.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now siberia-watchdog.service
sudo systemctl status siberia-watchdog.service
```

Before enabling, edit the paths inside the service if your prefix differs.

## 6. Optional: cron

```bash
crontab -l > /tmp/current-cron
cat cron/siberia.cron.example >> /tmp/current-cron
crontab /tmp/current-cron
```

Review every cron line before installing. The defaults collect health and snapshots only.

## 7. Upgrade

```bash
cd tools_siberia
git pull
./install/install.sh --prefix /opt/siberia-tools
```

Configs under `/etc/siberia-tools` are not overwritten unless you copy them manually.

