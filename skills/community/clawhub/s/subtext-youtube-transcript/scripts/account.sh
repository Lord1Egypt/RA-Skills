#!/usr/bin/env bash
# Check remaining Subtext credits and rate limit (0 credits).
#
# Usage:
#   account.sh

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_common.sh
source "${SCRIPT_DIR}/_common.sh"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  echo "Usage: account.sh" >&2
  exit 0
fi

subtext_get "account" "0"
