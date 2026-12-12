#!/bin/sh
# 通用 fpk 打包脚本：把 GoReleaser 产出的 fpk 变体二进制打成 fnOS fpk。
#
# 放置位置：<repo>/scripts/package-fpk.sh（ROOT_DIR 优先用 git 根目录，非 git 时回退上一级目录）。
# 调用方式：由 Makefile 在 goreleaser 结束后调用，默认双架构，可传 amd64/arm64：
#   $(GORELEASER_ENV) APP_NAME=<APP> sh scripts/package-fpk.sh [amd64] [arm64]
#
# 前置条件：
#   - 已安装 fnpack（签名需 1.3.4+）
#   - GoReleaser 已产出 fpk 变体二进制：dist/<APP>-fpk_linux_<arch>*/<APP>-fpk
#   - <FPKG_DIR>/manifest 已存在，内含 __VERSION__ / __CHANGELOG__ 占位符
#   - <FPKG_DIR> 下为 fnpack 工程目录（脚本会把二进制拷到 <FPKG_DIR>/app/<APP>）
#
# 必填：
#   APP_NAME              应用名；同时作为包内二进制名与产物前缀默认值
# 可选：
#   FPK_ARTIFACT_PREFIX   产物文件名前缀，默认 = APP_NAME
#   FPK_BUILD_ID          GoReleaser build id，默认 = <APP_NAME>-fpk
#   FPK_BINARY_NAME       GoReleaser 产出的二进制名，默认 = <APP_NAME>-fpk
#   FPKG_DIR              fnpack 工程目录，默认 fpkg
#   DIST_DIR              GoReleaser 产物目录，默认 dist
#   GORELEASER_SKIP_FPK=1 显式跳过 fpk 打包
#   CHANGELOG             自定义更新内容；缺省按 git log 生成
#   RAW_VERSION / LINUX_FPK_VERSION  由 Makefile 的 GORELEASER_ENV 注入
#   FNPACK_DEVELOPER_KEY/CRT（PEM 内容）或 FNPACK_DEVELOPER_KEY_FILE/CRT_FILE（本地路径）
#   FNPACK_REQUIRE_SIGN=1 时缺签名材料直接失败
set -eu

die() {
  echo "❌ $*" >&2
  exit 1
}

APP_NAME="${APP_NAME:-}"
[ -n "$APP_NAME" ] || die "缺少 APP_NAME（应用名）"

FPK_ARTIFACT_PREFIX="${FPK_ARTIFACT_PREFIX:-$APP_NAME}"
FPK_BUILD_ID="${FPK_BUILD_ID:-${APP_NAME}-fpk}"
FPK_BINARY_NAME="${FPK_BINARY_NAME:-${APP_NAME}-fpk}"
FPKG_DIR="${FPKG_DIR:-fpkg}"
DIST_DIR="${DIST_DIR:-dist}"

# fnpack 只接受 x.y.z[-整数]；把 -rc.1/-beta.1/-alpha.1/-nightly.日期 转成合法版本。
# 渠道用不同整数段，避免不同渠道同序号撞成同一个 fpk 版本。
fnpack_compat_version() {
  raw="$1"
  seq=""
  case "$raw" in
    *-rc.*)
      base=${raw%-rc.*}
      seq=${raw##*-rc.}
      offset=300000
      ;;
    *-rc)
      base=${raw%-rc}
      seq=1
      offset=300000
      ;;
    *-beta.*)
      base=${raw%-beta.*}
      seq=${raw##*-beta.}
      offset=200000
      ;;
    *-beta)
      base=${raw%-beta}
      seq=1
      offset=200000
      ;;
    *-alpha.*)
      base=${raw%-alpha.*}
      seq=${raw##*-alpha.}
      offset=100000
      ;;
    *-alpha)
      base=${raw%-alpha}
      seq=1
      offset=100000
      ;;
    *-nightly.*)
      base=${raw%-nightly.*}
      seq=${raw##*-nightly.}
      offset=0
      ;;
    *-nightly)
      base=${raw%-nightly}
      seq=1
      offset=0
      ;;
    *)
      printf '%s\n' "$raw"
      return 0
      ;;
  esac

  case "$seq" in
    '' | *[!0-9]*) die "无法把版本 $raw 转成 fnpack 可接受的 x.y.z-整数" ;;
  esac
  seq=$(printf '%s' "$seq" | sed 's/^0*//')
  [ -n "$seq" ] || seq=0
  if [ "$offset" -eq 0 ]; then
    # nightly.YYYYMMDD → MMDD，保证同年内随日期递增。
    seq=$((seq % 10000))
  fi
  printf '%s-%s\n' "$base" "$((offset + seq))"
}

# ROOT_DIR 以脚本自身位置为准（放 script 目录上一级），与调用时的 cwd 无关：
# 优先用脚本所在目录的 git 根，非 git 仓库时回退到脚本上一级目录。
script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
if ROOT_DIR=$(cd "$script_dir" && git rev-parse --show-toplevel 2>/dev/null); then
  cd "$ROOT_DIR"
else
  cd "$(CDPATH='' cd -- "$script_dir/.." && pwd)"
fi

if [ "${GORELEASER_SKIP_FPK:-}" = "1" ]; then
  echo "[fpk] GORELEASER_SKIP_FPK=1，跳过 fpk 打包"
  exit 0
fi

if [ "$#" -eq 0 ]; then
  set -- amd64 arm64
fi
for arch in "$@"; do
  case "$arch" in
    amd64 | arm64) ;;
    *)
      echo "❌ 不支持的 FPK 架构：${arch}（可选 amd64/arm64）" >&2
      exit 2
      ;;
  esac
done

if ! command -v fnpack >/dev/null 2>&1; then
  echo "❌ 未找到 fnpack，无法生成 fpk；安装 fnpack 或设置 GORELEASER_SKIP_FPK=1" >&2
  exit 1
fi
[ -f "$FPKG_DIR/manifest" ] || die "缺少 $FPKG_DIR/manifest（fnpack 工程目录不完整）"

# fnpack 默认要求已导入证书；无签名材料时必须显式 --nosign。
fnpack_build_help=$(fnpack build --help 2>&1 || true)
case "$fnpack_build_help" in
  *--nosign*) nosign_supported=1 ;;
  *) nosign_supported=0 ;;
esac

# 版本只来自 Makefile 的 GORELEASER_ENV（RAW_VERSION = 去 v 的 RawVersion）。
# 缺变量直接失败，不在脚本里用 git describe 另算一份，避免与 Makefile 的定义分叉。
tag="${GORELEASER_CURRENT_TAG:-}"
version="${RAW_VERSION:-}"
if [ -z "$version" ]; then
  [ -n "$tag" ] || die "缺少 RAW_VERSION（由 Makefile 的 GORELEASER_ENV 注入）或 GORELEASER_CURRENT_TAG"
  version=$(printf '%s' "$tag" | sed 's|^refs/tags/||; s|^v||')
fi
tag=$(printf '%s' "${tag:-v${version}}" | sed 's|^refs/tags/||')

# 时间戳版（v20260101123456）没有 x.y.z 段，fnpack manifest 只认 x.y.z[-整数]：
# 该形态不出 fpk（spec §3.3），直接跳过，不算失败。
if printf '%s' "$version" | grep -Eq '^[0-9]{14}$'; then
  echo "[fpk] 时间戳版本 $version 生成不了 fnpack manifest（只认 x.y.z[-整数]），跳过 fpk"
  exit 0
fi

# 文件名里的包版本：由 Makefile 的 LINUX_FPK_VERSION 统一给出（rc/beta/alpha/nightly
# 一律把 - 换成 .）；单独执行本脚本时按同一规则兜底。
pkg_version="${LINUX_FPK_VERSION:-}"
if [ -z "$pkg_version" ]; then
  pkg_version=$(printf '%s' "$version" | tr '-' '.')
fi

# 更新内容：默认取最近一个可达 tag 到 HEAD 的提交摘要；可用 CHANGELOG 覆盖。
changelog="${CHANGELOG:-}"
if [ -z "$changelog" ]; then
  prev_tag=$(git describe --tags --abbrev=0 2>/dev/null || true)
  if [ -n "$prev_tag" ]; then
    changelog=$(git log --oneline --no-decorate "$prev_tag"..HEAD 2>/dev/null || true)
  else
    changelog=$(git log --oneline --no-decorate -20 2>/dev/null || true)
  fi
  changelog=$(printf '%s' "$changelog" | head -20 | sed 's/^[a-f0-9]* //' | tr '\n' ';' | sed 's/;$/./')
fi

# fnpack 的 manifest 版本比 Release/tag 更严格，只在这里做兼容转换，不改外部版本号。
fpk_version=$(fnpack_compat_version "$version")
if ! printf '%s' "$fpk_version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+(-[0-9]+)?$'; then
  die "fpk manifest 版本 $fpk_version 不符合 fnpack 要求（x.y.z[-整数]）"
fi
if [ "$fpk_version" != "$version" ]; then
  echo "[fpk] manifest 版本：$version → ${fpk_version}（fnpack 只接受 x.y.z[-整数]）"
fi

# sed 替换串里的 \ & | 需要转义（提交标题里可能出现）。
version_escaped=$(printf '%s' "$fpk_version" | sed -e 's/\\/\\\\/g' -e 's/&/\\&/g' -e 's/|/\\|/g')
changelog_escaped=$(printf '%s' "$changelog" | sed -e 's/\\/\\\\/g' -e 's/&/\\&/g' -e 's/|/\\|/g')

# fnpack >=1.3.4 支持开发者证书签名。签名材料不写进仓库；PEM 内容只在临时目录落盘，退出即删。
sign_dir=""
sign_enabled=0
sign_key=""
sign_crt=""

abspath() {
  case "$1" in
    /*) printf '%s\n' "$1" ;;
    *) printf '%s/%s\n' "$(CDPATH='' cd -- "$(dirname "$1")" && pwd)" "$(basename "$1")" ;;
  esac
}

prepare_signing() {
  key_file="${FNPACK_DEVELOPER_KEY_FILE:-}"
  crt_file="${FNPACK_DEVELOPER_CRT_FILE:-}"
  key_content="${FNPACK_DEVELOPER_KEY:-}"
  crt_content="${FNPACK_DEVELOPER_CRT:-}"

  if [ -z "$key_file" ] && [ -n "$key_content" ]; then
    sign_dir=$(mktemp -d "${TMPDIR:-/tmp}/fpk-sign.XXXXXX")
    key_file="$sign_dir/developer.key"
    (
      umask 077
      printf '%s\n' "$key_content" >"$key_file"
    )
  fi
  if [ -z "$crt_file" ] && [ -n "$crt_content" ]; then
    [ -n "$sign_dir" ] || sign_dir=$(mktemp -d "${TMPDIR:-/tmp}/fpk-sign.XXXXXX")
    crt_file="$sign_dir/developer.crt"
    (
      umask 077
      printf '%s\n' "$crt_content" >"$crt_file"
    )
  fi

  if [ -z "$key_file" ] && [ -z "$crt_file" ]; then
    if [ "${FNPACK_REQUIRE_SIGN:-}" = "1" ]; then
      die "FNPACK_REQUIRE_SIGN=1，但未提供 FNPACK_DEVELOPER_KEY/CRT（或 *_FILE）签名材料"
    fi
    echo "⚠️ 未提供开发者签名材料，生成未签名 fpk；仅可用于本地调试/手动安装，不能提交开发者中心上架"
    return 0
  fi

  [ -n "$key_file" ] && [ -n "$crt_file" ] || die "fpk 签名必须同时提供私钥与证书"
  [ -f "$key_file" ] || die "签名私钥不存在：$key_file"
  [ -f "$crt_file" ] || die "签名证书不存在：$crt_file"
  case "$fnpack_build_help" in
    *--cert*) ;;
    *) die "当前 fnpack 不支持 --key/--cert 签名参数，请升级到 fnpack 1.3.4+（以 fnpack build --help 为准）" ;;
  esac

  sign_key=$(abspath "$key_file")
  sign_crt=$(abspath "$crt_file")
  sign_enabled=1
  echo "[fpk] 已配置开发者证书签名（证书：${sign_crt}）"
}

verify_signature() {
  [ "$sign_enabled" -eq 1 ] || return 0
  tar -tzf "$1" 2>/dev/null | grep -q 'META-INF/developer.crt' \
    || die "签名包缺少 META-INF/developer.crt：$1"
}

# 先备份真实 manifest 再设 trap，避免 prepare_signing 失败时用空备份覆盖原文件。
manifest_backup=$(mktemp "${TMPDIR:-/tmp}/fpk-manifest.XXXXXX")
cp "$FPKG_DIR/manifest" "$manifest_backup"
cleanup() {
  if [ -n "$sign_dir" ]; then
    rm -rf "$sign_dir"
  fi
  rm -f "$FPKG_DIR/app/$APP_NAME"
  cp "$manifest_backup" "$FPKG_DIR/manifest" 2>/dev/null || true
  rm -f "$manifest_backup"
}
trap cleanup EXIT INT TERM

prepare_signing

for arch in "$@"; do
  # manifest 的 platform 按产物架构填写：单个 fpk 只包含一种架构的二进制，
  # ARM 设备无法执行 x86-64 二进制，审核要求不得填 all（fnpack 取值：x86/arm/all）。
  case "$arch" in
    amd64) fpk_platform=x86 ;;
    arm64) fpk_platform=arm ;;
  esac

  sed -e "s|__VERSION__|$version_escaped|g" -e "s|__CHANGELOG__|$changelog_escaped|g" \
    -e "s|__PLATFORM__|$fpk_platform|g" \
    "$manifest_backup" >"$FPKG_DIR/manifest.tmp"
  mv "$FPKG_DIR/manifest.tmp" "$FPKG_DIR/manifest"

  # 打包输入是 goreleaser 的 fpk 变体二进制；用 glob 定位，容忍 goreleaser 自行加的 v1/v8.0 后缀。
  bin=""
  for candidate in "$DIST_DIR/${FPK_BUILD_ID}_linux_${arch}"*/"$FPK_BINARY_NAME"; do
    if [ -f "$candidate" ]; then
      bin="$candidate"
      break
    fi
  done
  if [ -z "$bin" ]; then
    echo "❌ 缺少 $DIST_DIR/${FPK_BUILD_ID}_linux_${arch}*/${FPK_BINARY_NAME}（goreleaser 构建未产出？）" >&2
    exit 1
  fi

  mkdir -p "$FPKG_DIR/app"
  cp "$bin" "$FPKG_DIR/app/$APP_NAME"
  chmod 0755 "$FPKG_DIR/app/$APP_NAME"

  if [ "$sign_enabled" -eq 1 ]; then
    (cd "$FPKG_DIR" && fnpack build --key "$sign_key" --cert "$sign_crt")
  elif [ "$nosign_supported" -eq 1 ]; then
    (cd "$FPKG_DIR" && fnpack build --nosign)
  else
    (cd "$FPKG_DIR" && fnpack build)
  fi
  # 成品名：<APP>-<FpkVersion>-linux-<arch>.fpk（spec §4.1），与客户端拼的下载名一致。
  fpk_out="$DIST_DIR/$FPK_ARTIFACT_PREFIX-$pkg_version-linux-$arch.fpk"
  mv "$FPKG_DIR/$APP_NAME.fpk" "$fpk_out"
  verify_signature "$fpk_out"
  echo "✓ 已生成 $fpk_out"
done

# GoReleaser 的 checksum 只算 deb；fpk 在这里才产出，补进同一份 SHA256SUMS。
sums="$DIST_DIR/SHA256SUMS"
[ -s "$sums" ] || {
  echo "❌ 缺少 ${sums}（goreleaser checksum 未生成？）" >&2
  exit 1
}

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1"
  else
    shasum -a 256 "$1"
  fi
}

for arch in "$@"; do
  (cd "$DIST_DIR" && hash_file "$FPK_ARTIFACT_PREFIX-$pkg_version-linux-$arch.fpk") >>"$sums"
done
# 与 GoReleaser 的 checksum 一样按文件名排序，保证输出稳定。
LC_ALL=C sort -k2,2 "$sums" -o "$sums"

echo "✓ 已将 fpk 追加到 $sums"
