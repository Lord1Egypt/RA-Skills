#!/bin/bash
# perstate-prune.sh [Nd] [--session-id <id>] [--execute]
# 只清理过期且安全的本地 worktree，保留分支、会话绑定和索引。
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
# shellcheck source=perstate-common.bash
source "$SCRIPT_DIR/perstate-common.bash"

DAYS='' SESSION_ID='' EXECUTE=false
while [ "$#" -gt 0 ]; do
  case "$1" in
    --execute)
      [ "$EXECUTE" = false ] || ps_die '重复的 --execute。'
      EXECUTE=true ;;
    --session-id)
      [[ -z "$SESSION_ID" && -n "${2:-}" && "$2" != -* ]] || ps_die '缺失或重复的 --session-id。'
      SESSION_ID=$2
      ps_check_session "$SESSION_ID"
      shift ;;
    *)
      [[ -z "$DAYS" && "$1" =~ ^[1-9][0-9]{0,8}d$ ]] || ps_die '用法: perstate-prune.sh [Nd] [--session-id <id>] [--execute]（天数为正整数）'
      DAYS=${1%d} ;;
  esac
  shift
done
DAYS=${DAYS:-30}
if [ ! -f "$CONFIG" ]; then
  printf 'config.yml 不存在，无需清理。\n'
  exit 0
fi

# 禁止按需拉取缺失的对象，也不让 status 把刷新后的索引写回磁盘。
ps_local_only
REPO=$(ps_config default_repo)
DEFAULT_BRANCH=$(ps_config default_branch)
ps_paths "$REPO" "$DEFAULT_BRANCH"
ps_check_origin "$REPO" "$PS_BARE"
NOW=$(date +%s)
CUTOFF=$((NOW - DAYS * 86400))
if [[ "$OSTYPE" = darwin* ]]; then MTIME=(stat -f %m); else MTIME=(stat -c %Y); fi

# 在子 shell 校验单条记录，异常或不受管的 worktree 不参与清理。
candidate() (
  local path="$1" branch="$2" mtime gitdir guard status
  [[ -n "$path" && -n "$branch" && "$branch" != "$DEFAULT_BRANCH" ]] || return 1
  ps_paths "$REPO" "$branch" 2>/dev/null || return 1
  [[ -d "$PS_TREE" && "$path" = "$(cd -P -- "$PS_TREE" && pwd -P)" ]] || return 1
  ps_check_tree "$PS_BARE" "$branch" "$PS_TREE" 2>/dev/null || return 1
  mtime=$("${MTIME[@]}" "$PS_TREE") || return 1
  [ "$mtime" -lt "$CUTOFF" ] || return 1

  # 分离索引即使只读也会被 Git 刷新时间戳。跳过它和可能隐藏改动的索引项。
  gitdir=$(git -C "$path" rev-parse --absolute-git-dir) || return 1
  for guard in "$gitdir"/*.lock "$gitdir"/sharedindex.*; do [ ! -e "$guard" ] || return 1; done
  git -C "$path" -c core.fsmonitor=false ls-files -sv | awk '$1 != "H" || $2 == "160000" { exit 1 }' || return 1
  status=$(git -C "$path" -c core.fsmonitor=false -c core.untrackedCache=false status \
    --porcelain --ignored --untracked-files=all --ignore-submodules=none 2>&1) || return 1
  [ -z "$status" ] || return 1

  # 不按当前会话过滤；任一会话绑定了该分支都必须保留。读取失败也不清理。
  awk -v name="$branch" '$1 == "branch:" && $2 == name { exit 1 }' "$CONFIG"
)

printf 'perstate 本地清理（%s 天前）\n── worktree ──\n' "$DAYS"
# NUL 分隔避免路径中的空格、换行或多行锁定原因被误当作其他记录。
git -C "$PS_BARE" worktree list --porcelain -z | {
  found=false path='' branch='' protected=false
  while IFS= read -r -d '' field; do
    case "$field" in
      'worktree '*) path=${field#worktree } ;;
      'branch refs/heads/'*) branch=${field#branch refs/heads/} ;;
      locked|locked\ *|prunable|prunable\ *) protected=true ;;
      '')
        if [ "$protected" = false ] && candidate "$path" "$branch"; then
          found=true
          printf '  - %s\n' "$path"
          if [ "$EXECUTE" = true ]; then
            git -C "$PS_BARE" worktree remove -- "$path" || ps_die "移除失败: $path"
            printf '  已移除 worktree: %s\n' "$path"
          fi
        fi
        path='' branch='' protected=false ;;
    esac
  done
  if [ "$found" = false ]; then printf '  无可清理的 worktree\n'; fi
}

if [ "$EXECUTE" = true ]; then
  printf '清理完成。\n'
else
  printf '以上为待清理项。确认后执行：\n  bash %q %q' "$0" "${DAYS}d"
  if [ -n "$SESSION_ID" ]; then printf ' --session-id %q' "$SESSION_ID"; fi
  printf ' --execute\n'
fi
