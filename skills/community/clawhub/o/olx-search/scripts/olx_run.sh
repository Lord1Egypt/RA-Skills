#!/usr/bin/env bash
# olx_run.sh — запуск olx_search.py з інтерпретатором, де є curl_cffi, без ручних шляхів.
# Приклад: bash scripts/olx_run.sh --query "iphone 13 128" --price-from 4000 --price-to 9000 --summary
set -eu
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [ -n "${OLX_PYTHON:-}" ]; then
  PY="$OLX_PYTHON"
elif [ -x "$SKILL_DIR/.venv/bin/python" ]; then
  PY="$SKILL_DIR/.venv/bin/python"
else
  PY=python3
fi
exec "$PY" "$SKILL_DIR/scripts/olx_search.py" "$@"
