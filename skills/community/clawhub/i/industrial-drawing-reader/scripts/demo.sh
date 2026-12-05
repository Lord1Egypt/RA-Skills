#!/usr/bin/env bash
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$SKILL_DIR/examples/demo_output}"
# 1) generate sample DXF if missing
SAMPLE="$SKILL_DIR/examples/sample_pid.dxf"
if [ ! -f "$SAMPLE" ]; then
  "$SKILL_DIR/scripts/run_pid.sh" --help > /dev/null 2>&1 || true
  RT_PY="${CODEX_RUNTIME_PY:-$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3}"
  if [[ -x "$RT_PY" ]]; then PY="$RT_PY"; else PY="python3"; fi
  PYTHONPATH="$SKILL_DIR/scripts" "$PY" "$SKILL_DIR/scripts/make_sample_pid.py" "$SAMPLE"
fi
# 2) run pipeline
"$SKILL_DIR/scripts/run_pid.sh" "$SAMPLE" -o "$OUT"
# 3) validate
"$SKILL_DIR/scripts/pid_validate.sh" "$SKILL_DIR/schemas/pid-v0.schema.json" "$OUT/industrial-drawing-reader-v0.json"
