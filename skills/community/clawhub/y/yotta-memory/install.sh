#!/usr/bin/env bash
# yotta-memory 多智能体安装脚本（YottaSkills）
# Node 安装器 bin/install.js 是唯一真源；本脚本只做 Node 定位、Windows Git Bash
# 路径转换与参数透传，退出码原样返回。
# 用法:
#   bash install.sh --agent <name>  # 按智能体默认用户级目录安装
#   bash install.sh --dir <path>    # 装到指定目录（用户改过目录的智能体）
#   bash install.sh -g              # 装到全部已知智能体用户级目录
#   bash install.sh                 # 检测并安装到已存在的项目级目录
#   bash install.sh --list          # 列出智能体 -> 默认目录
#   bash install.sh --dry-run       # 只显示将写入的目标，不写文件
#   bash install.sh --version       # 显示版本
#   bash install.sh --help          # 显示帮助
# 退出码: 0 成功 / 1 安装失败 / 2 用法错误 / 4 目标错误
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_IS_WINDOWS=0
case "$(uname -s)" in
  MINGW*|MSYS*)
    SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W)"
    _IS_WINDOWS=1
    ;;
  CYGWIN*)
    _IS_WINDOWS=1
    ;;
esac

if command -v node >/dev/null 2>&1; then
  NODE_BIN="node"
elif command -v nodejs >/dev/null 2>&1; then
  NODE_BIN="nodejs"
else
  echo "安装失败: 未找到 Node.js（需要 Node 18 或更高版本）。请先安装 Node.js 后重试。" >&2
  exit 1
fi

convert_dir_arg() {
  local value="$1"
  if [ "$_IS_WINDOWS" = "1" ] && command -v cygpath >/dev/null 2>&1; then
    cygpath -w "$value"
    return 0
  fi
  printf '%s' "$value"
}

args=()
while [ "$#" -gt 0 ]; do
  if [ "$1" = "--dir" ]; then
    if [ "$#" -lt 2 ] || [ -z "${2:-}" ]; then
      exec "$NODE_BIN" "$SOURCE_DIR/bin/install.js" --dir
    fi
    args+=("--dir" "$(convert_dir_arg "$2")")
    shift 2
    continue
  fi
  args+=("$1")
  shift
done

exec "$NODE_BIN" "$SOURCE_DIR/bin/install.js" ${args[@]+"${args[@]}"}
