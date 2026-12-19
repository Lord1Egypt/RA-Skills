#!/bin/sh
set -eu
umask 077
die() { echo "$*" >&2; exit 1; }
here=$(CDPATH='' cd -P "$(dirname "$0")" && pwd)
case $(uname -s) in
  Darwin) os=darwin; ext=zip; base="$HOME/Library/Caches" ;;
  Linux) os=linux; ext=tar.gz; base="${XDG_CACHE_HOME:-$HOME/.cache}" ;;
  *) die 'Expected Linux or macOS. Use pan.ps1 on Windows.' ;;
esac
case $(uname -m) in
  x86_64|amd64) arch=amd64 ;;
  arm64|aarch64) arch=arm64 ;;
  *) die "Unsupported CPU: $(uname -m)" ;;
esac
key=$os-$arch
version=v5.0.1
row=$(awk -v k="$key" '$1==k {print $2,$3,$4}' "$here/pant.lock")
read -r archive_sha exe_sha entry <<EOF
$row
EOF
[ -n "$exe_sha" ] && [ "$entry" = "pant-$version-$key/pant" ] || die 'Invalid pant.lock'
cache="${BAIDU_SKILL_CACHE:-$base/baidu-netdisk-skill}/$version/$key"
case "$cache" in /*) ;; *) die 'Cache must be an absolute path' ;; esac
sha() {
  if command -v sha256sum >/dev/null; then sha256sum < "$1"
  else shasum -a 256 < "$1"; fi | awk '{print $1}'
}
bin="$cache/pant"
existing=$(command -v pant || :)
if [ -f "$existing" ] && [ "$(sha "$existing")" = "$exe_sha" ]; then
  bin=$existing
elif [ ! -e "$bin" ]; then
  mkdir -p "$cache"
  tmp=$(mktemp -d "$cache/.stage.XXXXXX")
  trap 'rm -f "$tmp/archive" "$tmp/pant"; rmdir "$tmp"' EXIT
  url="https://github.com/qwerprog/pan-tools/releases/download/$version/pant-$version-$key.$ext"
  curl -fsSL --proto '=https' --proto-redir '=https' --retry 2 --max-time 180 "$url" -o "$tmp/archive"
  [ "$(sha "$tmp/archive")" = "$archive_sha" ] || die 'Archive SHA-256 mismatch'
  if [ "$os" = darwin ]; then unzip -p "$tmp/archive" "$entry" > "$tmp/pant"
  else tar -xOzf "$tmp/archive" "$entry" > "$tmp/pant"; fi
  [ "$(sha "$tmp/pant")" = "$exe_sha" ] || die 'Executable SHA-256 mismatch'
  chmod 700 "$tmp/pant"
  mv -f "$tmp/pant" "$bin"
  rm -f "$tmp/archive"
  rmdir "$tmp"
  trap - EXIT
fi
[ -x "$bin" ] && [ "$(sha "$bin")" = "$exe_sha" ] || die "Invalid cached pant: $bin"
case "${1:-status}" in
  install) exec "$bin" --version ;;
  status) exec "$bin" quota ;;
  login) exec "$bin" login -qr ;;
  upload) [ "$#" = 3 ] && [ -f "$2" ] || die 'upload LOCAL_FILE /REMOTE_DIR'
    for path in "$2" "$3"; do case "$path" in /*) ;; *) die 'Use absolute paths' ;; esac; done
    exec "$bin" upload --policy skip "$2" "$3" ;;
  download) [ "$#" = 3 ] || die 'download /REMOTE_FILE NEW_LOCAL_DIR'
    for path in "$2" "$3"; do case "$path" in /*) ;; *) die 'Use absolute paths' ;; esac; done
    mkdir "$3"
    exec "$bin" download --saveto "$3" "$2" ;;
  ls|meta|mkdir) [ "$#" = 2 ] || die 'Expected one remote path'
    case "$2" in /*) exec "$bin" "$1" "$2" ;; *) die 'Use /absolute/path' ;; esac ;;
  *) die 'Expected install, status, login, ls, meta, mkdir, upload or download' ;;
esac
