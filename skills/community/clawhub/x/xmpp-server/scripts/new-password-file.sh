#!/usr/bin/env bash
# Writes a new random password to a file only the current user can read.
# It never prints the password and refuses to replace an existing file.
# Usage: bash new-password-file.sh PATH
set -eu

path="${1:-}"
if [ -z "$path" ]; then
  echo "usage: new-password-file.sh PATH" >&2
  exit 2
fi
if [ -e "$path" ]; then
  echo "$path already exists; it was left unchanged" >&2
  exit 1
fi
command -v openssl >/dev/null 2>&1 || { echo "openssl is not installed" >&2; exit 1; }

umask 077
mkdir -p "$(dirname "$path")"
# Letters and digits only, so the password survives any prompt or config file.
openssl rand -hex 24 > "$path"
chmod 600 "$path"
echo "wrote a new password to $path (not shown)"
