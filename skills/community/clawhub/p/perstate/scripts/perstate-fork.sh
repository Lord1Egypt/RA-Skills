#!/bin/bash
# 基于已绑定、与源一致的分支创建新分支，推送成功后才切换绑定。
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
# shellcheck source=perstate-common.bash
source "$SCRIPT_DIR/perstate-common.bash"

NEW_BRANCH='' SESSION_ID=''
while [ "$#" -gt 0 ]; do
  case "$1" in
    --name) NEW_BRANCH="$2"; shift 2 ;;
    --session-id) SESSION_ID="$2"; shift 2 ;;
    *) ps_die "未知参数: $1" ;;
  esac
done
ps_check_branch "$NEW_BRANCH"
current_tree=$(ps_bound_tree "$SESSION_ID" '')
current=$(git -C "$current_tree" symbolic-ref --short HEAD)
repo=$(ps_config default_repo)
ps_paths "$repo" "$NEW_BRANCH"
ps_check_origin "$repo" "$PS_BARE"
[ ! -e "$PS_TREE" ] || ps_die '目标 worktree 已存在。'
git -C "$PS_BARE" fetch --no-tags --no-recurse-submodules origin \
  "+refs/heads/$current:refs/remotes/origin/$current" >&2
if git -C "$PS_BARE" show-ref --verify --quiet "refs/heads/$NEW_BRANCH" ||
   git -C "$PS_BARE" show-ref --verify --quiet "refs/remotes/origin/$NEW_BRANCH"; then
  ps_die '分支已存在，请使用 switch。'
fi
base=$(git -C "$current_tree" rev-parse HEAD)
[ "$base" = "$(git -C "$PS_BARE" rev-parse --verify "refs/remotes/origin/$current")" ] || ps_die '当前分支未同步，已停止 fork。'
git -C "$PS_BARE" worktree add -b "$NEW_BRANCH" "$PS_TREE" "$base" >&2
ps_check_tree "$PS_BARE" "$NEW_BRANCH" "$PS_TREE"
ref="refs/heads/$NEW_BRANCH"
# 空的期望值仅允许新建，不覆盖检查后由其他会话创建的同名分支。
git -C "$PS_BARE" -c remote.origin.mirror=false push -u --no-follow-tags --recurse-submodules=no \
  --force-with-lease="$ref:" origin "$ref:$ref" >&2
ps_bind_session "$SESSION_ID" "$NEW_BRANCH"
printf 'Fork 完成: %s → %s\nworktree: %s\n' "$current" "$NEW_BRANCH" "$PS_TREE"
