#!/usr/bin/env bash
# 正式链路：lis-skill-bus 拉取 cad-contract/v1 → industrial-drawing-reader 消费契约。
# 未命中契约时退出码 3，不降级为 industrial 自行解图。
# 用法: bash industrial_bus_run.sh --project 项目 --drawing /path/drawing.dxf [-o outdir] [industrial 参数...]
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="${SKILLS_DIR:-$HOME/.codex/skills}"
INDUSTRIAL="$SKILLS_DIR/industrial-drawing-reader/scripts/run_pid.sh"
PROJECT=""; BUILDING=""; FLOOR=""; ENTRY_ID=""; DRAWING=""; OUT=""; EXTRA=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project) PROJECT="$2"; shift 2;;
    --building) BUILDING="$2"; shift 2;;
    --floor) FLOOR="$2"; shift 2;;
    --drawing) DRAWING="$2"; shift 2;;
    -o|--out) OUT="$2"; shift 2;;
    --entry-id) ENTRY_ID="$2"; shift 2;;
    --) shift; EXTRA=("$@"); break;;
    *) EXTRA+=("$1"); shift;;
  esac
done
[[ -n "$PROJECT" && -n "$DRAWING" ]] || { echo "需要 --project 与 --drawing" >&2; exit 2; }
[[ -x "$INDUSTRIAL" || -f "$INDUSTRIAL" ]] || { echo "缺少 $INDUSTRIAL（请先安装 industrial-drawing-reader）" >&2; exit 127; }
OUT="${OUT:-$(mktemp -d "${TMPDIR:-/tmp}/industrial-bus-run.XXXXXX")}"
mkdir -p "$OUT"
ENTRY="$OUT/bus-entry.json"
bash "$HERE/industrial_pull_contract.sh" --project "$PROJECT" --building "$BUILDING" \
  --floor "$FLOOR" ${ENTRY_ID:+--entry-id "$ENTRY_ID"} --out "$ENTRY" >/dev/null
if [[ ! -f "$ENTRY" ]]; then
  echo "[industrial_bus_run] 未命中 cad-contract/v1：不降级自行解图" >&2
  exit 3
fi
python3 - "$ENTRY" "$DRAWING" <<'PY'
import json, os, sys
entry=json.load(open(sys.argv[1], encoding="utf-8"))
if entry.get("schema") != "cad-contract/v1":
    raise SystemExit(3)
source=(entry.get("source") or {}).get("file") or ""
drawing=sys.argv[2]
if source and os.path.realpath(source) != os.path.realpath(drawing):
    raise SystemExit(4)
PY
bash "$INDUSTRIAL" "$DRAWING" --bus-entry "$ENTRY" -o "$OUT" ${EXTRA[@]+"${EXTRA[@]}"}
echo "$OUT"
