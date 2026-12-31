#!/bin/bash
# perstate-info.sh [--status] [--session-id <id>] [--worktree <path>]
# --status 只查看配置和已有会话，不准备 worktree，也不写入缓存。
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
source "$SCRIPT_DIR/perstate-common.bash"
source "$SCRIPT_DIR/perstate-index.bash"

WORKTREE=''
SESSION_ID=''
STATUS_ONLY=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --worktree) WORKTREE=${2:?需要 worktree 路径}; shift 2 ;;
    --session-id) SESSION_ID=${2:?需要会话 ID}; shift 2 ;;
    --status) STATUS_ONLY=true; shift ;;
    *) ps_die "未知参数: $1" ;;
  esac
done

ps_local_only
if [[ "$STATUS_ONLY" = false || -n "$WORKTREE" ]]; then
  WORKTREE=$(ps_read_tree "$SESSION_ID" "$WORKTREE")
fi

printf '═══════════════════════════════════════\n  perstate 信息\n═══════════════════════════════════════\n'
printf '\n── 初始化配置 ──\n'
if [[ ! -f "$CONFIG" ]]; then
  echo '  状态: 未初始化（config 不存在）'
  echo '  提示: 请先执行 /perstate init'
else
  # 旧配置或 origin 可能含凭据。不输出原始地址，也不尝试按 URL 格式脱敏。
  repo=$(ps_config default_repo)
  branch=$(ps_config default_branch)
  if [[ -n "$repo" ]]; then echo '  默认仓库: 已配置'; else echo '  默认仓库: 未配置'; fi
  printf '  默认分支: %s\n' "${branch:-未配置}"
fi

printf '\n── 当前会话 ──\n'
if [[ -n "$SESSION_ID" ]]; then
  branch=$(ps_session_branch "$SESSION_ID")
  printf '  会话 ID: %s\n' "$SESSION_ID"
  if [[ -n "$branch" ]]; then
    printf '  绑定分支: %s\n' "$branch"
  else
    echo '  绑定: 未绑定'
  fi
else
  echo '  会话 ID: 未提供（传 --session-id 查看）'
fi
if [[ "$STATUS_ONLY" = true ]]; then
  echo '═══════════════════════════════════════'
  exit 0
fi

ps_index_setup
printf '\n── 记忆统计 ──\n'
if [[ -n "$PS_HEAD" ]]; then
  printf '  分支:   %s\n' "$(git symbolic-ref -q --short HEAD || printf detached)"
fi
printf '  路径:   %s\n\n' "$WORKTREE"

# 按文件统计；实体和不合法的索引记录都不参与关系有效期计数。
counts=$(ps_index_stream | LC_ALL=C awk "$PS_INDEX_AWK"'
  /^F:/ {
    k = kind(substr($0,3))
    if (k == 1) entities++
    if (k == 2) relations++
    next
  }
  k == 2 && /^:valid_until:/ {
    if ($0 ~ /^:valid_until:[[:space:]]*null[[:space:]]*$/) valid++
    else expired++
    k = 0
  }
  END { print entities+0, relations+0, valid+0, expired+0, relations-valid-expired }')
read -r entities relations valid expired missing <<< "$counts"
printf '  实体数:        %s\n  关系总数:      %s\n' "$entities" "$relations"
printf '    ├ 有效:      %s\n    ├ 已取代:    %s\n    └ 未声明:    %s\n' "$valid" "$expired" "$missing"
printf '\n  最近提交:\n'
if [[ -z "$PS_HEAD" ]] || ! git --no-pager log --oneline -5 2>/dev/null; then
  echo '  无 git 历史'
fi
printf '\n═══════════════════════════════════════\n'
