#!/bin/sh
# 把链接期注入参数写进 wails.yaml 的 build.ldflags。
#
# 为什么需要：Wake 的 `wails3 build` 不读 CLI 的 ldflags（只有 -tags，且具名 profile
# 不接受任何覆盖参数），链接期取值只能写在清单里，所以构建前由本脚本改写 build.ldflags。
#
# 用法（由 Makefile 的 wake-build 目标在 wails3 build 之前调用）：
#   WAILS3_LDFLAGS='-X main.buildTime=2026-01-01T00:00:00Z' sh scripts/sync-wails3-ldflags.sh
#
# WAILS3_LDFLAGS：原样写成 build.ldflags 的一项，多个 -X 用空格分隔即可——Wake 会把整段
#   用空格拼成一个 -ldflags 参数，所以无需再拆分。为空时脚本只打印跳过信息，不改文件。
#
# git 提交不用写在这里：配置 project.commit_symbol 后 Wake 会自动追加 -X <symbol>=<revision>。
# 版本号 Wake 不会注入（project.version 只进安装包元数据；version_symbol 配 version_file 是
# 反过来从源码读版本），要把版本编进二进制就用本脚本的 -X。
# 只改顶格 build: 块下的 ldflags；targets / binaries 里的 ldflags 不动。
set -eu

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

config="${1:-wails.yaml}"
[ -f "$config" ] || die "找不到配置文件: $config"
grep -Eq '^build:[[:space:]]*$' "$config" || die "$config 缺少顶格 build: 块"

flags="${WAILS3_LDFLAGS:-}"
if [ -z "$flags" ]; then
  printf '没有 WAILS3_LDFLAGS，跳过 build.ldflags\n'
  exit 0
fi

# YAML 单引号内只需把 ' 写成 ''。
escaped=$(printf '%s' "$flags" | sed "s/'/''/g")

tmp1=$(mktemp "${TMPDIR:-/tmp}/wails-yaml.XXXXXX")
tmp2=$(mktemp "${TMPDIR:-/tmp}/wails-yaml.XXXXXX")
trap 'rm -f "$tmp1" "$tmp2"' 0 1 2 15

# 1) 删掉 build: 块里已有的 ldflags 及其列表项（支持块列表与跨行 flow 写法）。
awk '
  /^build:[[:space:]]*$/ { inbuild = 1; print; next }
  inbuild && /^[^[:space:]#]/ { inbuild = 0 }
  inbuild && /^  ldflags:/ { skipping = 1; next }
  skipping && /^[[:space:]]+-([[:space:]]|$)/ { next }
  skipping && /^   +/ { next }
  skipping { skipping = 0 }
  { print }
' "$config" >"$tmp1"

# 2) 在 build: 行后插入新的 ldflags（用 ENVIRON 传值，避免 awk -v 解释反斜杠转义）。
WAILS3_LDFLAGS_LINE="    - '$escaped'" awk '
  { print }
  /^build:[[:space:]]*$/ && !done {
    print "  ldflags:"
    print ENVIRON["WAILS3_LDFLAGS_LINE"]
    done = 1
  }
' "$tmp1" >"$tmp2"

[ "$(grep -c '^  ldflags:' "$tmp2" || true)" = 1 ] || die "build.ldflags 写入失败: $config"
grep -Fq -- "    - '$escaped'" "$tmp2" || die "build.ldflags 写入失败: $config"

cp "$tmp2" "$config"
printf '%s 的 build.ldflags 已同步\n' "$config"
