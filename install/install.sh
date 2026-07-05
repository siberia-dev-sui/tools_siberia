#!/usr/bin/env bash
set -euo pipefail

PREFIX="/opt/siberia-tools"
ETC_DIR="/etc/siberia-tools"
STATE_DIR="/var/lib/siberia-tools"
LOG_DIR="/var/log/siberia-tools"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --prefix)
      PREFIX="$2"
      shift 2
      ;;
    --etc-dir)
      ETC_DIR="$2"
      shift 2
      ;;
    --state-dir)
      STATE_DIR="$2"
      shift 2
      ;;
    --log-dir)
      LOG_DIR="$2"
      shift 2
      ;;
    --help)
      cat <<EOF
Usage: ./install/install.sh [options]

Options:
  --prefix DIR     install binaries/docs under DIR       default: /opt/siberia-tools
  --etc-dir DIR    install config examples under DIR     default: /etc/siberia-tools
  --state-dir DIR  create state directory                default: /var/lib/siberia-tools
  --log-dir DIR    create log directory                  default: /var/log/siberia-tools
EOF
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

mkdir -p "$PREFIX/bin" "$PREFIX/docs" "$PREFIX/rust-templates"
mkdir -p "$ETC_DIR" "$STATE_DIR" "$LOG_DIR"

cp "$ROOT_DIR"/bin/*.py "$PREFIX/bin/"
cp -R "$ROOT_DIR"/docs/* "$PREFIX/docs/"
if [[ -d "$ROOT_DIR/rust-templates" ]]; then
  while IFS= read -r -d '' template_dir; do
    name="$(basename "$template_dir")"
    dest="$PREFIX/rust-templates/$name"
    mkdir -p "$dest"
    [[ -f "$template_dir/Cargo.toml" ]] && cp "$template_dir/Cargo.toml" "$dest/"
    [[ -f "$template_dir/Cargo.lock" ]] && cp "$template_dir/Cargo.lock" "$dest/"
    [[ -d "$template_dir/src" ]] && cp -R "$template_dir/src" "$dest/"
  done < <(find "$ROOT_DIR/rust-templates" -mindepth 1 -maxdepth 1 -type d -print0)
fi
cp -n "$ROOT_DIR"/configs/* "$ETC_DIR/" 2>/dev/null || true
mkdir -p "$ETC_DIR/systemd" "$ETC_DIR/cron"
cp "$ROOT_DIR"/systemd/* "$ETC_DIR/systemd/" 2>/dev/null || true
cp "$ROOT_DIR"/cron/* "$ETC_DIR/cron/" 2>/dev/null || true

chmod +x "$PREFIX"/bin/*.py

cat <<EOF
Installed tools_siberia

Prefix:  $PREFIX
Config:  $ETC_DIR
State:   $STATE_DIR
Logs:    $LOG_DIR

Next:
  cp $ETC_DIR/siberia.env.example $ETC_DIR/siberia.env
  nano $ETC_DIR/siberia.env
  python3 $PREFIX/bin/siberia-health.py --config $ETC_DIR/healthchecks.example.json --out $STATE_DIR/health.json
EOF
