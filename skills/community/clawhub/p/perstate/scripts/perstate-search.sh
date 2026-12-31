#!/bin/bash
# perstate-search.sh --session-id <id> [--worktree <path>] <关键词正则> [--limit N] [--hop N] [--valid-only]
# 反向查找用 --reverse <目标实体 ID>，按字面量匹配，不展开通配符。
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
source "$SCRIPT_DIR/perstate-common.bash"
source "$SCRIPT_DIR/perstate-index.bash"

WORKTREE=''
SESSION_ID=''
KEYWORD=''
LIMIT=20
REVERSE=''
HOP=0
VALID_ONLY=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --worktree) WORKTREE=${2:?需要 worktree 路径}; shift 2 ;;
    --session-id) SESSION_ID=${2:?需要会话 ID}; shift 2 ;;
    --limit) LIMIT=${2:?需要数量上限}; shift 2 ;;
    --reverse) REVERSE=${2:?需要目标实体 ID}; shift 2 ;;
    --hop) HOP=${2:?需要跳数}; shift 2 ;;
    --valid-only) VALID_ONLY=true; shift ;;
    -*) ps_die "未知参数: $1" ;;
    *) KEYWORD=$1; shift ;;
  esac
done

# 只允许单个路径分量；多跳中的 ID 也可能来自不可信的关系文件名。
component() {
  [[ -n "$1" && "$1" != . && "$1" != .. && "$1" != */* && "$1" != *[[:cntrl:]]* ]]
}
if [[ ! "$LIMIT" =~ ^[0-9]{1,9}$ ]] || (( 10#$LIMIT == 0 )); then
  ps_die '--limit 必须是正整数（最多 9 位）。'
fi
[[ "$HOP" =~ ^[0-9]{1,9}$ ]] || ps_die '--hop 必须是非负整数（最多 9 位）。'
LIMIT=$((10#$LIMIT))
HOP=$((10#$HOP))
if [[ -n "$REVERSE" ]]; then
  component "$REVERSE" || ps_die '--reverse 需要单个实体 ID。'
elif [[ -z "$KEYWORD" ]]; then
  ps_die '请提供关键词或 --reverse <目标实体 ID>。'
fi

ps_local_only
WORKTREE=$(ps_read_tree "$SESSION_ID" "$WORKTREE")
ps_index_setup
if [[ ! -d entities ]]; then
  echo '无 entities 目录，知识图为空。'
  exit 0
fi

# 只将已通过层级校验的候选路径传回 shell。正文即使含 F: 或 ===FILE: 也只是文本。
# 通过环境变量传递正则，避免 awk -v 将反斜杠再解释一遍。
matches=$(ps_index_stream | LC_ALL=C PS_QUERY="$KEYWORD" PS_TARGET="$REVERSE" awk "$PS_INDEX_AWK"'
  BEGIN { query = ENVIRON["PS_QUERY"]; target = ENVIRON["PS_TARGET"] }
  /^F:/ {
    path = substr($0,3)
    k = kind(path)
    if (target != "") {
      n = split(path, parts, "/")
      if (k == 2 && parts[n] == target ".md") print path
      k = 0
    }
    next
  }
  k && /^:/ && substr($0,2) ~ query { print path; k = 0 }')

if [[ -n "$REVERSE" ]]; then
  printf '═══ 反向查找: 谁指向 %s ═══\n' "$REVERSE"
else
  printf '═══ 检索: %s ═══\n\n' "$KEYWORD"
fi

# HEAD 不变时缓存也可能过时。重新检查所有上级目录和叶子，再从原文件取摘要。
count=0
frontier=''
while IFS= read -r file; do
  [[ "$file" = entities/* && "$file" != */../* && "$file" != */*/*/*/* ]] || continue
  dir=${file%/*}
  [[ ! -L entities && ! -L "${dir%/*}" && ! -L "$dir" && ! -L "$file" && -f "$file" ]] || continue
  result=$(PS_QUERY="$KEYWORD" PS_TARGET="$REVERSE" awk -v valid="$VALID_ONLY" '
    BEGIN { query = ENVIRON["PS_QUERY"]; target = ENVIRON["PS_TARGET"] }
    function value(s) { sub(/^[^:]+:[[:space:]]*/, "", s); return s }
    /^label:/ && !label_seen++ { label = value($0) }
    /^from:/ && !from_seen++ { from = value($0) }
    /^type:/ && !type_seen++ { type = value($0) }
    /^to:/ && !to_seen++ { to = value($0) }
    /^valid_until:/ && !date_seen++ { active = ($0 ~ /^valid_until:[[:space:]]*null[[:space:]]*$/) }
    target == "" && !hit && $0 ~ query { hit = 1; sub(/^[[:space:]]*/, ""); snippet = substr($0,1,80) }
    END {
      n = split(FILENAME, parts, "/")
      if (n == 4 && valid == "true" && !active) exit
      if (target != "") {
        print "  " from " --" type "--> " target
        print "    file: " FILENAME
      } else if (hit) {
        if (n == 3) print "实体: " parts[2] " (" label ")"
        else print "关系: " from " --" type "--> " to
        if (snippet != "") print "   " snippet
      }
    }' "$file")
  [[ -n "$result" ]] || continue
  printf '%s\n' "$result"
  if [[ "$dir" != entities/*/* ]]; then frontier+="${dir#entities/}"$'\n'; fi
  count=$((count + 1))
  if (( count >= LIMIT )); then break; fi
done <<< "$matches"

if [[ -n "$REVERSE" ]]; then
  if (( count == 0 )); then echo '  无结果。'; fi
  exit 0
fi
if (( count == 0 )); then echo '无匹配结果。'; exit 0; fi
printf '\n共 %s 条匹配。\n' "$count"

# 逐级验证后才展开下一层；不可在未检查的目录上使用 */ 或跟随链接。
if (( HOP > 0 )) && [[ -n "$frontier" ]]; then
  printf '\n═══ %s 跳遍历 ═══\n' "$HOP"
  visited=$'\n'
  shopt -s nullglob dotglob
  for ((hop=1; hop<=HOP; hop++)); do
    printf '%s\n' "--- 第 $hop 跳 ---"
    next=''
    count=0
    while IFS= read -r eid; do
      component "$eid" || continue
      [[ "$visited" != *$'\n'"$eid"$'\n'* ]] || continue
      visited+="$eid"$'\n'
      [[ ! -L entities && ! -L "entities/$eid" && -d "entities/$eid" ]] || continue
      for dir in "entities/$eid"/*; do
        component "${dir##*/}" && [[ ! -L "$dir" && -d "$dir" ]] || continue
        for file in "$dir"/*.md; do
          target=${file##*/}
          target=${target%.md}
          component "$target" && [[ ! -L "$file" && -f "$file" ]] || continue
          if [[ "$VALID_ONLY" = true ]]; then
            awk '/^valid_until:/ { active = ($0 ~ /^valid_until:[[:space:]]*null[[:space:]]*$/); exit }
                 END { exit !active }' "$file" || continue
          fi
          printf '  %s --%s--> %s\n' "$eid" "${dir##*/}" "$target"
          next+="$target"$'\n'
          count=$((count + 1))
          if (( count >= LIMIT )); then break 3; fi
        done
      done
    done <<< "$frontier"
    frontier=$next
    [[ -n "$frontier" ]] || break
  done
fi
