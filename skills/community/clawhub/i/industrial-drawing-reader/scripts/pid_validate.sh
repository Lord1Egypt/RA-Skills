#!/usr/bin/env bash
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RTPY="${CODEX_RUNTIME_PY:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3}"
if [[ -x "$RTPY" ]]; then PY="$RTPY"; else PY="python3"; fi
exec "$PY" "$SKILL_DIR/scripts/pid_validate.py" "$@"
