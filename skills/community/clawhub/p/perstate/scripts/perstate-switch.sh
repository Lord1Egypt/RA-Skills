#!/bin/bash
# 仅切换到已存在的分支，prepare 成功前不更改绑定。
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
# shellcheck source=perstate-common.bash
source "$SCRIPT_DIR/perstate-common.bash"

NAME='' SESSION_ID=''
while [ "$#" -gt 0 ]; do
  case "$1" in
    --name) NAME="$2"; shift 2 ;;
    --session-id) SESSION_ID="$2"; shift 2 ;;
    *) ps_die "未知参数: $1" ;;
  esac
done
ps_check_branch "$NAME"
current=$(ps_session_branch "$SESSION_ID")
if [ "$current" = "$NAME" ]; then
  ps_bound_tree "$SESSION_ID" '' >/dev/null
  printf '已在 %s，无需切换。\n' "$NAME"
  exit 0
fi
WORKTREE=$(bash "$SCRIPT_DIR/perstate-prepare.sh" --session-id "$SESSION_ID" --branch "$NAME" --force-sync)
printf '已切换: %s → %s\nworktree: %s\n' "${current:-未绑定}" "$NAME" "$WORKTREE"
