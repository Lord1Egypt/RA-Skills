#!/usr/bin/env bash
# 工业图纸识图接线：开工前从 lis-skill-bus 拉取 cad-file-reader 的 cad-contract/v1。
# 命中 → 复用契约，不再重新解图；未命中 → 返回 hit=false，industrial 不自行解图。
# 用法: bash industrial_pull_contract.sh --project 项目 --building 楼栋 --floor 楼层 [--out out.json] [--entry-id id]
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CLIENT="$(dirname "$HERE")/skillbus_client.py"
PROJECT=""; BUILDING=""; FLOOR=""; OUT=""; ENTRY_ID=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project) PROJECT="$2"; shift 2;;
    --building) BUILDING="$2"; shift 2;;
    --floor) FLOOR="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --entry-id) ENTRY_ID="$2"; shift 2;;
    *) echo "未知参数: $1" >&2; exit 2;;
  esac
done
[[ -n "$PROJECT" ]] || { echo "需要 --project" >&2; exit 2; }
ARGS=(--project "$PROJECT" --building "$BUILDING" --floor "$FLOOR")
[[ -n "$ENTRY_ID" ]] && ARGS+=(--entry-id "$ENTRY_ID")
[[ -n "$OUT" ]] && ARGS+=(--out "$OUT")
python3 "$CLIENT" pull "${ARGS[@]}"
