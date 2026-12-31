# search、info 和 index 共用同一套路径规则和记录流。调用前必须已校验 WORKTREE。
ps_index_setup() {
  local key
  cd -- "$WORKTREE" || ps_die '无法进入 worktree。'
  [[ ! -L entities && ! -L .git ]] || ps_die '图谱或 Git 目录不能是符号链接。'
  [[ ! -e entities || -d entities ]] || ps_die 'entities 必须是目录。'
  PS_HEAD=''
  if [[ -f .git || -d .git ]]; then
    PS_HEAD=$(git rev-parse --verify HEAD 2>/dev/null || true)
  fi
  # 不能用仓库名和分支拼文件名：不同快照可能同名，分支还可能含斜杠。
  key=$(pwd -P | git hash-object --stdin)
  PS_INDEX_DIR="$HOME/.perstate/.index"
  PS_INDEX_FILE="$PS_INDEX_DIR/$key.content"
}

ps_index_safe() {
  [[ ! -L "$PS_INDEX_DIR" && ( ! -e "$PS_INDEX_DIR" || ( -d "$PS_INDEX_DIR" && -O "$PS_INDEX_DIR" ) ) &&
     ! -L "$PS_INDEX_FILE" && ( ! -e "$PS_INDEX_FILE" || ( -f "$PS_INDEX_FILE" && -O "$PS_INDEX_FILE" ) ) ]]
}

ps_index_fresh() {
  local header
  [[ -n "$PS_HEAD" ]] && ps_index_safe && [[ -f "$PS_INDEX_FILE" ]] &&
    IFS= read -r header < "$PS_INDEX_FILE" && [[ "$header" = "perstate/2 $PS_HEAD" ]]
}

# 路径始终来自 find 的参数，不能从正文中提取。写入和读取缓存时都检查层级；
# 跳过含控制字符的文件名，确保每条路径恰好占一行。
PS_INDEX_AWK='
function kind(path,    parts,n) {
  if (path ~ /[[:cntrl:]]|\/(\.\.?)?\//) return 0
  n = split(path, parts, "/")
  if (parts[1] != "entities") return 0
  if (n == 3 && parts[3] == "entity.md") return 1
  if (n == 4 && parts[4] ~ /^.+\.md$/ && parts[4] != "..md" && parts[4] != "...md") return 2
  return 0
}'

ps_index_records() {
  [[ ! -L entities ]] || ps_die 'entities 不能是符号链接。'
  [[ -d entities ]] || return 0
  # BSD awk 不能用 NUL 作记录分隔符。按批传参，每行正文加冒号，永不解释为路径。
  LC_ALL=C find -P entities -mindepth 2 -maxdepth 3 -type f -name '*.md' -print0 |
    LC_ALL=C xargs -0 -n 512 awk "$PS_INDEX_AWK"'
      BEGIN {
        for (i=1; i<ARGC; i++) {
          path = ARGV[i]
          if (!kind(path)) continue
          print "F:" path
          while ((rc = (getline line < path)) > 0) print ":" line
          if (rc < 0) exit 1
          close(path)
        }
        exit
      }'
}

# 无 HEAD 时不复用快照；缓存不可用时直接流式处理同样的普通文件。
ps_index_stream() {
  if [[ -n "$PS_HEAD" ]] && ! ps_index_fresh; then
    bash "$SCRIPT_DIR/perstate-index.sh" --session-id "$SESSION_ID" --worktree "$WORKTREE" >/dev/null 2>&1 || true
  fi
  if ps_index_fresh; then
    cat "$PS_INDEX_FILE"
  else
    ps_index_records
  fi
}
