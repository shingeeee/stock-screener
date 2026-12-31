#!/usr/bin/env bash
set -euo pipefail

# Weekly runner script for local cron / launchd or manual refresh
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${ROOT_DIR}/.venv/bin/python"
if [ ! -x "$PY" ]; then
  PY="python3"
fi

cd "$ROOT_DIR"
"$PY" run_screener.py --market ALL --refresh --top 20
"$PY" export_dashboard.py --template docs/index.html --output docs/index.html

if [ "${SEND_SMTP:-0}" = "1" ] && [ -n "${REPORT_TO:-${GMAIL_USER:-}}" ]; then
  "$PY" send_report.py --smtp --to "${REPORT_TO:-$GMAIL_USER}" --top 5
else
  "$PY" send_report.py --dry-run --top 5
fi
