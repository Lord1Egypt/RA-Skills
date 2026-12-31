# 只由同目录入口 source。配置、凭据边界与 worktree 校验必须在 Git 操作之前完成。
umask 077
unset CDPATH GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
CONFIG="${HOME:?}/.perstate/config.yml"

ps_die() { printf '错误: %s\n' "$*" >&2; exit 1; }

[[ "$HOME" = /* && ! -L "$HOME/.perstate" && ! -L "$CONFIG" ]] || ps_die '状态目录或配置路径不安全。'
[[ ! -e "$CONFIG" || -f "$CONFIG" ]] || ps_die '配置必须是普通文件。'

ps_check_session() {
  [[ "$1" != -* && "$1" =~ ^[[:alnum:]_./@+:-]+$ ]] || ps_die '需要有效的 --session-id。'
}

ps_check_branch() {
  case "$1" in ''|-*|HEAD) ps_die '分支名无效。' ;; esac
  git check-ref-format "refs/heads/$1" >/dev/null || ps_die '分支名无效。'
}

# 仅解析本工具写入的两层配置，按字面量比较，拒绝重复或不完整的绑定。
ps_config() {
  [ -f "$CONFIG" ] || return 0
  awk -v key="$1:" 'index($0,key)==1 { if (seen++) exit 1; sub(/^[^:]+: */, ""); print }' "$CONFIG" || ps_die '配置项重复或不可读。'
}

ps_session_branch() {
  ps_check_session "$1"
  [ -f "$CONFIG" ] || return 0
  awk -v key="  $1:" '
    $0==key {
      if (seen++ || (getline)<=0 || $0 !~ /^    branch: .+/) exit 1
      sub(/^    branch: +/, ""); print
    }' "$CONFIG" || ps_die '会话绑定重复或格式无效。'
}

ps_paths() {
  local repo="${1%/}" parent rest
  ps_check_branch "$2"
  [[ "$repo" != *[[:cntrl:]]* ]] || ps_die '仓库地址包含非法字符。'
  case "$repo" in
    /*) ;;
    https://*|ssh://*|git@*:*)
      [[ "$repo" != *[[:space:]\?\#]* && "$repo" != https://*@* && "$repo" != ssh://*:*@* ]] || ps_die '请使用无内嵌凭据的仓库地址。' ;;
    *) ps_die '仓库必须是绝对本地路径或 SSH/HTTPS 地址。' ;;
  esac
  PS_NAME=${repo##*/}
  PS_NAME=${PS_NAME%.git}
  case "$PS_NAME" in ''|.*|-*) ps_die '仓库名无效。' ;; esac
  PS_BARE="$HOME/.perstate/$PS_NAME.git"
  parent="$HOME/.perstate/worktrees"
  [[ ! -L "$PS_BARE" && ! -L "$parent" ]] || ps_die '受管目录不能为符号链接。'
  parent="$parent/$PS_NAME"
  rest="$2"
  # 分支名可含斜杠，逐级检查尚未创建的路径，不能仅检查末级。
  while :; do
    [[ ! -L "$parent" && ! -e "$parent/.git" ]] || ps_die '无效的 worktree 父目录。'
    case "$rest" in */*) parent="$parent/${rest%%/*}"; rest=${rest#*/} ;; *) break ;; esac
  done
  PS_TREE="$parent/$rest"
  [ ! -L "$PS_TREE" ] || ps_die 'worktree 不能为符号链接。'
}

ps_check_origin() {
  local repo="$1" bare="$2" physical
  physical=$(cd -P -- "$bare" && pwd -P) || ps_die '未找到本地仓库，请先初始化。'
  [[ ! -L "$bare" && "$(git -C "$bare" rev-parse --is-bare-repository)" = true &&
     "$(git -C "$bare" rev-parse --absolute-git-dir)" = "$physical" ]] || ps_die '不是受管的裸仓库。'
  ps_check_urls "$repo" "$bare"
}

ps_check_urls() {
  [[ -n "$1" && "$(git -C "$2" remote get-url --all origin)" = "$1" &&
     "$(git -C "$2" remote get-url --push --all origin)" = "$1" ]] || ps_die 'origin 与配置的仓库不一致，已停止。'
}

ps_check_tree() {
  local bare="$1" branch="$2" tree="$3" common
  [[ -f "$tree/.git" && ! -L "$tree/.git" && ! -L "$tree" && ! -L "$tree/entities" && ! -L "$tree/schema" ]] || ps_die '无效的 worktree 或图谱目录。'
  common=$(git -C "$tree" rev-parse --git-common-dir) || ps_die '无法确认 worktree 所属仓库。'
  [[ "$common" = /* ]] || common="$tree/$common"
  [[ "$common" -ef "$bare" && "$(git -C "$tree" rev-parse --show-toplevel)" -ef "$tree" &&
     "$(git -C "$tree" symbolic-ref -q HEAD)" = "refs/heads/$branch" ]] || ps_die 'worktree 的仓库或分支不匹配。'
  # worktreeConfig 可能覆盖裸仓库里的 origin，包括单独配置的 push URL。
  ps_check_urls "$(git -C "$bare" remote get-url origin)" "$tree"
}

ps_local_only() {
  # 部分克隆也不能因缺失对象而按需拉取；禁止可选的 Git 索引刷新。
  export GIT_ALLOW_PROTOCOL='' GIT_NO_LAZY_FETCH=1 GIT_OPTIONAL_LOCKS=0
}

ps_bound_tree() {
  local repo branch
  repo=$(ps_config default_repo) || return 1
  branch=$(ps_session_branch "$1") || return 1
  [ -n "$branch" ] || ps_die '当前会话尚未绑定，请确认后先运行 prepare。'
  ps_paths "$repo" "$branch"
  if [ -n "$2" ]; then
    [[ -d "$2" && "$2" -ef "$PS_TREE" ]] || ps_die '--worktree 与会话绑定不一致。'
  fi
  ps_check_origin "$repo" "$PS_BARE"
  ps_check_tree "$PS_BARE" "$branch" "$PS_TREE"
  printf '%s\n' "$PS_TREE"
}

ps_read_tree() {
  local root tree home
  # 独立快照/基准只在无配置的隔离 HOME 中开放，绝不能覆盖已配置会话。
  if [[ ! -f "$CONFIG" && -n "${PERSTATE_OFFLINE_ROOT:-}" && -n "$2" ]]; then
    ps_check_session "$1"
    root=$(cd -P -- "$PERSTATE_OFFLINE_ROOT" && pwd -P) || ps_die '离线目录不存在。'
    tree=$(cd -P -- "$2" && pwd -P) || ps_die '离线图谱不存在。'
    home=$(cd -P -- "$HOME" && pwd -P) || ps_die 'HOME 不存在。'
    [[ "$root" != / && ( "$tree" = "$root" || "$tree" = "$root/"* ) && ! -L "$tree/entities" &&
       "$tree/" != "$home/.perstate/"* ]] || ps_die '图谱不在指定的离线范围内。'
    printf '%s\n' "$tree"
  else
    ps_bound_tree "$1" "$2"
  fi
}

# 锁住配置的读改写；只在准备成功后绑定，不把用户输入当作 sed 表达式。
ps_bind_session() (
  local tmp='' old
  ps_check_session "$1"
  ps_check_branch "$2"
  mkdir "$CONFIG.lock" 2>/dev/null || ps_die '配置正在更新，请稍后重试。'
  trap 'if [ -n "$tmp" ]; then rm -f -- "$tmp"; fi; rmdir "$CONFIG.lock"' EXIT
  old=$(ps_session_branch "$1")
  [ "$old" != "$2" ] || exit 0
  tmp=$(mktemp "$CONFIG.XXXXXXXX")
  awk -v key="  $1:" -v branch="$2" '
    /^sessions:$/ { sessions=1 }
    $0==key { print; getline; print "    branch: " branch; found=1; next }
    { print }
    END { if (!found) { if (!sessions) print "sessions:"; print key; print "    branch: " branch } }
  ' "$CONFIG" > "$tmp"
  mv -- "$tmp" "$CONFIG"
  tmp=''
)
