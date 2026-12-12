#!/bin/sh
# 把 GORELEASER_ENV 注入的 RAW_VERSION 写入 wails.yaml 的 project.version。
#
# 用法（由 Makefile 的 wake-build 目标在 wails3 build 之前调用）：
#   sh scripts/sync-wails3-version.sh [wails.yaml]
#
# 只改 project: 块下的 version 行；顶格的 schema version（version: 3）保持原样。
# 发布版本必须以字面量写在 project.version 里；若项目改用 version_file / version_symbol，
# 请自行保证该文件由流水线生成，本脚本会失败并提示。
set -eu

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

version="${RAW_VERSION:-}"
[ -n "$version" ] || die '缺少 RAW_VERSION（由 Makefile 的 GORELEASER_ENV 注入）'
printf '%s' "$version" | grep -Eq '^([0-9]+\.[0-9]+\.[0-9]+([-+][0-9A-Za-z.-]+)?|[0-9]{8,14})$' \
  || die "版本号不合法: $version"

config="${1:-wails.yaml}"
[ -f "$config" ] || die "找不到配置文件: $config"

grep -Eq '^[[:space:]]+version_file:' "$config" \
  && die "$config 使用了 project.version_file；本规范要求 project.version 为字面量"
grep -Eq '^[[:space:]]+version_symbol:' "$config" \
  && die "$config 使用了 project.version_symbol；本规范要求 project.version 为字面量"

tmp=$(mktemp "${TMPDIR:-/tmp}/wails-yaml.XXXXXX")
trap 'rm -f "$tmp"' 0 1 2 15

if ! awk -v v="$version" '
  /^project:/ { inproj = 1; print; next }
  inproj && /^[^[:space:]#]/ { inproj = 0 }
  inproj && /^[[:space:]]+version:/ {
    sub(/version:[[:space:]]*.*/, "version: \"" v "\"")
    found = 1
  }
  { print }
  END { if (!found) exit 3 }
' "$config" >"$tmp"; then
  rm -f "$tmp"
  die "没找到 project.version：$config（该文件不是 Wake 清单，或缺少 project: 块）"
fi

grep -Fq "version: \"$version\"" "$tmp" || die "版本号写入失败: $config"

cp "$tmp" "$config"
printf '%s 的 project.version 已同步为 %s\n' "$config" "$version"
