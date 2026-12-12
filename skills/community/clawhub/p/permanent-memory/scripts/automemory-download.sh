#!/usr/bin/env bash
# Download a file from Auto Drive by CID
# Usage: automemory-download.sh <cid> [output_path]
# Tries the public download API first (handles server-side decompression); falls back to
# the public gateway if the API fails. Needs no API key.
# If output_path is omitted, outputs to stdout.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=SCRIPTDIR/_lib.sh
source "$SCRIPT_DIR/_lib.sh"
am_warn_git_bash
am_require_tools curl

CID="${1:?Usage: automemory-download.sh <cid> [output_path]}"
OUTPUT="${2:-}"

# Validate CID format
if ! am_valid_cid "$CID"; then
  echo "Error: Invalid CID format: $CID" >&2
  exit 1
fi

# Validate output path: reject traversal, resolve physically, verify within $HOME.
if [[ -n "$OUTPUT" ]]; then
  if [[ "$OUTPUT" == *..* ]]; then
    echo "Error: Output path must not contain '..': $OUTPUT" >&2; exit 1
  fi
  OUTPUT_DIR_PART="$(dirname "$OUTPUT")"
  OUTPUT_BASE="$(basename "$OUTPUT")"
  OUTPUT_RESOLVED="$(cd "$OUTPUT_DIR_PART" 2>/dev/null && pwd -P)/$OUTPUT_BASE" || {
    echo "Error: Could not resolve output path — directory does not exist: $OUTPUT_DIR_PART" >&2; exit 1
  }
  HOME_REAL="$(cd "$HOME" && pwd -P)"
  if [[ "$OUTPUT_RESOLVED" != "$HOME_REAL/"* ]]; then
    echo "Error: Output path must be within home directory" >&2
    exit 1
  fi
  if [[ -L "$OUTPUT_RESOLVED" || -d "$OUTPUT_RESOLVED" ]]; then
    echo "Error: Output path must not be a symlink or a directory: $OUTPUT" >&2
    exit 1
  fi
  OUTPUT="$OUTPUT_RESOLVED"
  # Download into a new private directory beside the destination and rename the
  # file into place afterwards, so curl never writes through the destination path.
  PARTIAL_DIR="$(mktemp -d "$(dirname "$OUTPUT")/.automemory-download.XXXXXX")"
  trap 'rm -rf "$PARTIAL_DIR"' EXIT
  PARTIAL="$PARTIAL_DIR/download"
fi

GATEWAY="https://gateway.autonomys.xyz"

download_to_file() {
  local URL="$1" DEST="$2"
  shift 2
  RESPONSE=$(curl -sS -w "\n%{http_code}" "$URL" "$@" -o "$DEST")
  echo "$RESPONSE" | tail -1
}

# mv moves the file into a directory, or a symlink to one, that appeared at the
# destination during the download, so check the destination again first.
place_download() {
  if [[ -L "$OUTPUT" || -d "$OUTPUT" ]]; then
    echo "Error: Output path became a symlink or a directory during the download: $OUTPUT" >&2
    exit 1
  fi
  mv -f "$PARTIAL" "$OUTPUT"
}

# The download API is public. Don't send a saved key: a stale or revoked one turns its 200 into a 401.
if [[ -z "$OUTPUT" ]]; then
  # Output to stdout — try download API first, fall back to gateway
  curl -sS --fail "$AD_DOWNLOAD_URL/downloads/$CID" 2>/dev/null \
    || curl -sS --fail "$GATEWAY/file/$CID"
else
  HTTP_CODE=$(download_to_file "$AD_DOWNLOAD_URL/downloads/$CID" "$PARTIAL")
  if [[ "$HTTP_CODE" -ge 200 && "$HTTP_CODE" -lt 300 ]]; then
    place_download
    echo "Saved to: $OUTPUT" >&2
  else
    echo "Error: API download failed (HTTP $HTTP_CODE); trying gateway" >&2
    HTTP_CODE=$(download_to_file "$GATEWAY/file/$CID" "$PARTIAL")
    if [[ "$HTTP_CODE" -lt 200 || "$HTTP_CODE" -ge 300 ]]; then
      echo "Error: Gateway download also failed (HTTP $HTTP_CODE)" >&2
      exit 1
    fi
    place_download
    echo "Saved to: $OUTPUT (via public gateway; the file may be in compressed form)" >&2
  fi
fi
