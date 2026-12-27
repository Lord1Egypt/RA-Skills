#!/bin/sh
# 百度收录 Skill —— CLI 安装器（Linux / macOS）
#
# 按当前平台从站平 CDN 下载对应的单文件 CLI，用同目录 checksums.txt 校验 sha256，
# 补执行位后打印 "CLI=<绝对路径>"。包内不含二进制，首次使用跑一次即可。
#
# 用法：sh scripts/install.sh
# 环境变量：BAIDU_SEO_CLI_BASE  默认 https://zhanzhang.cdn.bcebos.com/skill/bin
set -eu

BASE=${BAIDU_SEO_CLI_BASE:-https://zhanzhang.cdn.bcebos.com/skill/bin}
DIR=$(cd "$(dirname "$0")" && pwd)

os=$(uname -s 2>/dev/null || echo unknown)
arch=$(uname -m 2>/dev/null || echo unknown)
case "$arch" in
  x86_64|amd64) arch=amd64 ;;
  aarch64|arm64) arch=arm64 ;;
  *) echo "不支持的架构: $arch" >&2; exit 2 ;;
esac
case "$os" in
  Linux)  os=linux ;;
  Darwin) os=darwin ;;
  MINGW*|MSYS*|CYGWIN*) echo "Windows 请用: powershell -ExecutionPolicy Bypass -File scripts\\install.ps1" >&2; exit 2 ;;
  *) echo "不支持的系统: $os" >&2; exit 2 ;;
esac

NAME="baidu-seo-cli-${os}-${arch}"
DEST="$DIR/$NAME"

fetch() { # $1=url $2=out
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --retry 3 --connect-timeout 10 --max-time 300 -o "$2" "$1"
  elif command -v wget >/dev/null 2>&1; then
    wget -q -T 30 -O "$2" "$1"
  else
    echo "需要 curl 或 wget 才能下载 CLI" >&2; exit 3
  fi
}

echo "==> 下载 $BASE/$NAME"
fetch "$BASE/$NAME" "$DEST"
echo "==> 下载 checksums.txt"
fetch "$BASE/checksums.txt" "$DIR/checksums.txt"

echo "==> 校验 sha256"
if command -v sha256sum >/dev/null 2>&1; then
  ( cd "$DIR" && grep " $NAME\$" checksums.txt | sha256sum -c - )
elif command -v shasum >/dev/null 2>&1; then
  ( cd "$DIR" && grep " $NAME\$" checksums.txt | shasum -a 256 -c - )
else
  echo "警告：本机没有 sha256sum/shasum，跳过完整性校验" >&2
fi

chmod +x "$DEST"
if [ "$os" = darwin ] && command -v xattr >/dev/null 2>&1; then
  xattr -d com.apple.quarantine "$DEST" 2>/dev/null || true
fi

if ! "$DEST" version >/dev/null 2>&1; then
  echo "自检失败：$DEST 无法执行（宿主可能是 noexec 沙箱），见 SKILL.md 第 6 步" >&2
  exit 4
fi

echo "CLI=$DEST"
