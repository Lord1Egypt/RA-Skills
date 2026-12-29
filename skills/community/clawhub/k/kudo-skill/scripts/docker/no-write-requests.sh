#!/bin/sh
# Stops with an error if a Nuclei check in the list sends a write request, or if one of the files cannot be read.
#   no-write-requests LIST
set -eu
found=$(xargs cat < "$1" | grep -cE '^\s*(- *)?(method: *(POST|PUT|PATCH|DELETE|PURGE)|(-? *\|?\s*)(POST|PUT|PATCH|DELETE|PURGE) [/{])' || true)
xargs ls < "$1" > /dev/null
[ "$found" = 0 ] || { echo "$found lines send a write request" >&2; exit 1; }
