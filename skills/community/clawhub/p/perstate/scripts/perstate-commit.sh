#!/bin/bash
# perstate-commit.sh — 只提交当前会话明确列出的图谱文件
# 用法: perstate-commit.sh --session-id <id> --path <相对路径> [--path ...] [--message <摘要>] [--worktree <目录>]
set -euo pipefail
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
source "$SCRIPT_DIR/perstate-common.bash"

MESSAGE="perstate: update knowledge graph"
WORKTREE=""
SESSION_ID=""
PATHS=()
while [[ $# -gt 0 ]]; do
  [[ $# -ge 2 && -n "$2" ]] || ps_die '参数缺少值。'
  case "$1" in
    --message)    MESSAGE="$2" ;;
    --worktree)   WORKTREE="$2" ;;
    --session-id) SESSION_ID="$2" ;;
    --path)       PATHS+=("$2") ;;
    *) ps_die '未知参数。' ;;
  esac
  shift 2
done
[[ ${#PATHS[@]} -gt 0 ]] || ps_die '请通过 --path 逐一指定要提交的图谱文件。'
WORKTREE=$(ps_bound_tree "$SESSION_ID" "$WORKTREE")
cd "$WORKTREE"
ref=$(git symbolic-ref -q HEAD)
base=$(git rev-parse --verify HEAD)
git diff --cached --quiet --ita-visible-in-index --ignore-submodules=none || ps_die '存在已暂存的更改，请先自行处理。'

# 在修改索引之前校验整批路径，包括软链接父目录、已删除文件的原始类型。
entity='^entities/[^./][^/]*/(entity\.md|[^./][^/]*/[^./][^/]*\.md)$'
for path in "${PATHS[@]}"; do
  [[ "$path" != *[[:cntrl:]]* && ( "$path" = schema/ontology.md || "$path" =~ $entity ) ]] || ps_die '仅允许图谱文件的相对路径。'
  part=$path
  while :; do
    [[ ! -L "$part" ]] || ps_die '图谱路径不能包含符号链接。'
    [[ "$part" = */* ]] || break
    part=${part%/*}
  done
  entry=$(git --literal-pathspecs ls-tree "$base" -- "$path")
  [[ -z "$entry" || "$entry" = 100* ]] || ps_die '不能替换或删除非普通文件。'
  [[ -f "$path" || ( ! -e "$path" && -n "$entry" ) ]] || ps_die '只允许普通文件或已跟踪文件的删除。'
done

# 不信任同步缓存：本地领先、远端已更新或分支已删除时均不提交、不推送。
remote=$(git ls-remote --refs origin "$ref" 2>/dev/null) || ps_die '无法核对远端分支。'
[[ "$remote" = "$base"$'\t'"$ref" ]] || ps_die '本地和远端分支不一致，请先手动同步。'
# 保留 Git 的忽略规则。update-index 按字面路径操作，不允许隐式替换父文件或整个目录。
git --literal-pathspecs add --dry-run -- "${PATHS[@]}" >/dev/null
git update-index --add --remove -- "${PATHS[@]}"
if git diff --cached --quiet; then
  printf '无变更需要提交。\n'
  exit 0
fi
git --literal-pathspecs commit --only -m "$MESSAGE" -- "${PATHS[@]}"
commit=$(git rev-parse --verify HEAD)
[[ "$(git rev-list -1 --parents "$commit")" = "$commit $base" && "$(git symbolic-ref -q HEAD)" = "$ref" ]] || ps_die '提交历史或分支已变化，未推送。'
ps_bound_tree "$SESSION_ID" "$WORKTREE" >/dev/null
# 指定提交和完整目标引用，不隐式推送标签、其他分支或子模块，也不自动 rebase。
git -c remote.origin.mirror=false push --no-follow-tags --recurse-submodules=no origin "$commit:$ref" >/dev/null 2>&1 ||
  ps_die '推送失败，已保留本地提交；请检查远端并手动处理。'
printf '已推送到远程。\n'
