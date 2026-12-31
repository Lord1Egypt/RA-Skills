#!/bin/bash
# --read 只解析已有绑定；普通 prepare 在 worktree 就绪之后才保存绑定。
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
# shellcheck source=perstate-common.bash
source "$SCRIPT_DIR/perstate-common.bash"

SESSION_ID='' REPO='' BRANCH='' READ_MODE=false NO_SYNC=false FORCE_SYNC=false SYNC_WINDOW=60
while [ "$#" -gt 0 ]; do
  case "$1" in
    --session-id) SESSION_ID="$2"; shift 2 ;;
    --repo) REPO="$2"; shift 2 ;;
    --branch) BRANCH="$2"; shift 2 ;;
    --read) READ_MODE=true; shift ;;
    --no-sync) NO_SYNC=true; shift ;;
    --force-sync) FORCE_SYNC=true; shift ;;
    --sync-window) SYNC_WINDOW="$2"; shift 2 ;;
    *) ps_die "未知参数: $1" ;;
  esac
done

ps_check_session "$SESSION_ID"
if [ "$READ_MODE" = true ] || [ "$NO_SYNC" = true ]; then ps_local_only; fi
[[ "$SYNC_WINDOW" =~ ^[0-9]{1,9}$ ]] || ps_die '同步窗口必须是非负整数。'
[ -f "$CONFIG" ] || ps_die '尚未配置，请先初始化。'
configured=$(ps_config default_repo)
[[ -z "$REPO" || "$REPO" = "$configured" ]] || ps_die '不能覆盖已配置的仓库。'
REPO="$configured"
current=$(ps_session_branch "$SESSION_ID")
if [ "$READ_MODE" = true ]; then
  [[ "$FORCE_SYNC" = false && ( -z "$BRANCH" || "$BRANCH" = "$current" ) ]] || ps_die '只读模式不能同步或切换绑定。'
  ps_bound_tree "$SESSION_ID" ''
  exit 0
fi
[[ "$NO_SYNC" = false || "$FORCE_SYNC" = false ]] || ps_die '同步参数冲突。'
BRANCH=${BRANCH:-${current:-$(ps_config default_branch)}}
ps_paths "$REPO" "$BRANCH"
ps_check_origin "$REPO" "$PS_BARE"
if [ -e "$PS_TREE" ]; then
  ps_check_tree "$PS_BARE" "$BRANCH" "$PS_TREE"
fi

# 缓存键不把分支当作文件路径。缺失的本地分支不能覆盖 --no-sync。
cache_dir="$HOME/.perstate/.sync"
cache_key=$(printf '%s\n%s\n' "$REPO" "$BRANCH" | git hash-object --stdin)
cache="$cache_dir/$cache_key.cache"
[[ ! -L "$cache_dir" && ! -L "$cache" ]] || ps_die '同步缓存路径无效。'
local_ref="refs/heads/$BRANCH"
remote_ref="refs/remotes/origin/$BRANCH"
need_sync=false
if [ "$NO_SYNC" = false ]; then
  last=0
  if [ -f "$cache" ]; then IFS= read -r last < "$cache" || last=0; fi
  [[ "$last" =~ ^[0-9]{1,12}$ ]] || last=0
  now=$(date +%s)
  if [[ "$FORCE_SYNC" = true || $((now - 10#$last)) -ge $((10#$SYNC_WINDOW)) || $((10#$last)) -gt "$now" ]] ||
     ! git -C "$PS_BARE" show-ref --verify --quiet "$local_ref"; then
    git -C "$PS_BARE" fetch --no-tags --no-recurse-submodules origin "+$local_ref:$remote_ref" >&2
    need_sync=true
  fi
fi

if ! git -C "$PS_BARE" show-ref --verify --quiet "$local_ref"; then
  git -C "$PS_BARE" show-ref --verify --quiet "$remote_ref" || ps_die '未找到目标分支；请先同步或使用 fork。'
  git -C "$PS_BARE" branch --no-track "$BRANCH" "$remote_ref" >&2
fi
if [ ! -d "$PS_TREE" ]; then
  git -C "$PS_BARE" worktree add "$PS_TREE" "$BRANCH" >&2
fi
ps_check_tree "$PS_BARE" "$BRANCH" "$PS_TREE"
if [ "$need_sync" = true ] && git -C "$PS_BARE" show-ref --verify --quiet "$remote_ref"; then
  git -C "$PS_TREE" merge --ff-only "$remote_ref" >&2
  ps_check_tree "$PS_BARE" "$BRANCH" "$PS_TREE"
  mkdir -p "$cache_dir"
  tmp=$(mktemp "$cache.XXXXXXXX")
  date +%s > "$tmp"
  mv -- "$tmp" "$cache"
fi
ps_bind_session "$SESSION_ID" "$BRANCH"
printf '%s\n' "$PS_TREE"
