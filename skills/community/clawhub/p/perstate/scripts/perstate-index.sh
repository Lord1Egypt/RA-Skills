#!/bin/bash
# perstate-index.sh --session-id <id> [--worktree <path>] [--check|--rebuild]
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
source "$SCRIPT_DIR/perstate-common.bash"
source "$SCRIPT_DIR/perstate-index.bash"

WORKTREE=''
SESSION_ID=''
REBUILD=false
CHECK_ONLY=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --worktree) WORKTREE=${2:?需要 worktree 路径}; shift 2 ;;
    --session-id) SESSION_ID=${2:?需要会话 ID}; shift 2 ;;
    --rebuild) REBUILD=true; shift ;;
    --check) CHECK_ONLY=true; shift ;;
    *) ps_die "未知参数: $1" ;;
  esac
done

ps_local_only
WORKTREE=$(ps_read_tree "$SESSION_ID" "$WORKTREE")
ps_index_setup
ps_index_safe || ps_die '索引路径不安全。'
if [[ "$CHECK_ONLY" = true ]]; then
  if ps_index_fresh; then echo fresh; else echo stale; fi
  exit 0
fi
if [[ "$REBUILD" = false ]] && ps_index_fresh; then exit 0; fi

# HEAD 与内容一同原子替换，避免并发读到半份索引或错配的元数据。
mkdir -p "$PS_INDEX_DIR"
chmod 700 "$PS_INDEX_DIR"
tmp=$(mktemp "$PS_INDEX_DIR/.building.XXXXXXXX")
trap 'if [[ -n "$tmp" ]]; then rm -f -- "$tmp"; fi' EXIT
trap 'exit 130' HUP INT TERM
{
  printf 'perstate/2 %s\n' "$PS_HEAD"
  ps_index_records
} > "$tmp"
ps_index_safe || ps_die '索引路径不安全。'
mv -f -- "$tmp" "$PS_INDEX_FILE"
tmp=''
printf '索引已构建: %s\n' "$PS_INDEX_FILE" >&2
