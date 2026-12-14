#!/usr/bin/env bash
# List available YouTube caption tracks and video metadata via Subtext (0 credits).
#
# Usage:
#   languages.sh <video-url-or-id>

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_common.sh
source "${SCRIPT_DIR}/_common.sh"

if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  echo "Usage: languages.sh <video-url-or-id>" >&2
  exit "$([ $# -ge 1 ] && echo 0 || echo 2)"
fi

subtext_get "languages" "0" --data-urlencode "video=$1"
