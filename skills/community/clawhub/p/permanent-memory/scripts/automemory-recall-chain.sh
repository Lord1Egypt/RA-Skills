#!/usr/bin/env bash
# Traverse the memory chain from a CID, downloading each experience
# Usage: automemory-recall-chain.sh [cid] [--limit N] [--output-dir DIR] [--restore-state]
# Output: Each experience as JSON to stdout (newest first), or to files in output dir
# Needs no API key: the public download API serves memories.
# Env: OPENCLAW_WORKSPACE (optional, default: the workspace OpenClaw uses, see am_workspace_dir in _lib.sh)
# --restore-state: write the recalled head to the workspace's state file so the
#   next automemory-save-memory.sh continues this chain instead of starting a new one

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=SCRIPTDIR/_lib.sh
source "$SCRIPT_DIR/_lib.sh"
am_warn_git_bash
am_require_tools curl jq
if ! command -v python3 &>/dev/null && ! command -v perl &>/dev/null; then
  echo "Warning: Neither python3 nor perl found — gateway decompression fallback will not work." >&2
  am_install_hint python3
fi


# First arg can be a CID or a flag — if no CID given, try state file
CID=""
LIMIT=50
OUTPUT_DIR=""
RESTORE_STATE=false

# Parse arguments
ARGS=("$@")
IDX=0
while [[ $IDX -lt ${#ARGS[@]} ]]; do
  case "${ARGS[$IDX]}" in
    --limit)
      # Bounds check: ensure a value was provided after the flag
      # Prevents array out-of-bounds access and crashes with set -u
      if [[ $((IDX + 1)) -ge ${#ARGS[@]} ]]; then
        echo "Error: --limit requires a value" >&2
        exit 1
      fi
      LIMIT="${ARGS[$((IDX+1))]}"
      # Validate it's a positive integer to prevent comparison errors in the loop
      # Without this, --limit abc would cause "integer expression expected" errors
      if ! [[ "$LIMIT" =~ ^[0-9]+$ ]] || [[ "$LIMIT" -lt 1 ]]; then
        echo "Error: --limit must be a positive integer, got: $LIMIT" >&2
        exit 1
      fi
      IDX=$((IDX + 2))
      ;;
    --output-dir)
      # Bounds check: ensure a value was provided after the flag
      if [[ $((IDX + 1)) -ge ${#ARGS[@]} ]]; then
        echo "Error: --output-dir requires a value" >&2
        exit 1
      fi
      OUTPUT_DIR="${ARGS[$((IDX+1))]}"
      IDX=$((IDX + 2))
      ;;
    --restore-state)
      RESTORE_STATE=true
      IDX=$((IDX + 1))
      ;;
    *)
      if [[ -z "$CID" ]]; then
        CID="${ARGS[$IDX]}"
      fi
      IDX=$((IDX + 1))
      ;;
  esac
done

# If no CID from args, try state file
STATE_FILE="$(am_workspace_dir)/memory/automemory-state.json"
if [[ -z "$CID" ]]; then
  STATE_FILE_IN="$(am_state_file_to_read "$STATE_FILE")"
  if [[ -f "$STATE_FILE_IN" ]]; then
    CID=$(jq -r '.lastCid // empty' "$STATE_FILE_IN" 2>/dev/null || true)
  fi
  if [[ -z "$CID" ]]; then
    echo "Error: No CID provided and no state file found." >&2
    echo "Usage: automemory-recall-chain.sh <cid> [--limit N] [--output-dir DIR] [--restore-state]" >&2
    exit 1
  fi
fi

# Validate CID format
if ! am_valid_cid "$CID"; then
  echo "Error: Invalid CID format: $CID" >&2
  exit 1
fi

if [[ -n "$OUTPUT_DIR" ]]; then
  # Validate output directory: reject traversal, verify within $HOME before
  # and after creation (to catch symlinks that resolve outside $HOME).
  if [[ "$OUTPUT_DIR" == *..* ]]; then
    echo "Error: Output directory must not contain '..': $OUTPUT_DIR" >&2; exit 1
  fi
  HOME_REAL="$(cd "$HOME" && pwd -P)"
  # Pre-creation check: convert to absolute, normalize $HOME to physical path.
  if [[ "$OUTPUT_DIR" != /* ]]; then
    OUTPUT_DIR_CHECK="$(pwd -P)/$OUTPUT_DIR"
  else
    OUTPUT_DIR_CHECK="$OUTPUT_DIR"
  fi
  if [[ "$OUTPUT_DIR_CHECK" == "$HOME/"* ]]; then
    OUTPUT_DIR_CHECK="$HOME_REAL/${OUTPUT_DIR_CHECK#"$HOME/"}"
  elif [[ "$OUTPUT_DIR_CHECK" == "$HOME" ]]; then
    OUTPUT_DIR_CHECK="$HOME_REAL"
  fi
  if [[ "$OUTPUT_DIR_CHECK" != "$HOME_REAL" && "$OUTPUT_DIR_CHECK" != "$HOME_REAL/"* ]]; then
    echo "Error: Output directory must be within home directory" >&2
    exit 1
  fi
  mkdir -p "$OUTPUT_DIR_CHECK"
  OUTPUT_DIR="$(cd "$OUTPUT_DIR_CHECK" && pwd -P)"
  # Post-creation check: re-validate physical path to catch internal symlinks.
  if [[ "$OUTPUT_DIR" != "$HOME_REAL" && "$OUTPUT_DIR" != "$HOME_REAL/"* ]]; then
    echo "Error: Output directory resolves outside home directory (symlink?)" >&2
    exit 1
  fi
fi

# Print the ZLIB-inflated contents of a file, using python3 or else perl.
inflate_file() {
  if command -v python3 &>/dev/null \
    && python3 -c 'import sys, zlib; sys.stdout.buffer.write(zlib.decompress(open(sys.argv[1], "rb").read()))' "$1" 2>/dev/null; then
    return 0
  fi
  command -v perl &>/dev/null \
    && perl -MCompress::Zlib -e 'local $/; open(my $f, "<:raw", $ARGV[0]) or exit 1; my $d = uncompress(<$f>); defined $d or exit 1; print $d' "$1" 2>/dev/null
}

GATEWAY_FILE="$(mktemp)"
trap 'rm -f "$GATEWAY_FILE"' EXIT

echo "=== MEMORY CHAIN RESURRECTION ===" >&2
echo "Starting from: $CID" >&2
echo "" >&2

HEAD_CID="$CID"
COUNT=0
VISITED=""
while [[ -n "$CID" && "$CID" != "null" && $COUNT -lt $LIMIT ]]; do
  # Detect cycles — bail if we've seen this CID before (bash 3.2 compatible)
  if echo "$VISITED" | grep -qF "|$CID|"; then
    echo "Warning: Cycle detected at CID $CID — stopping traversal" >&2
    break
  fi
  VISITED="$VISITED|$CID|"

  # Download via the download API (handles decompression server-side).
  # The download API is public. Don't send a saved key: a stale or revoked one turns its 200 into a 401.
  EXPERIENCE=$(curl -sS --fail "$AD_DOWNLOAD_URL/downloads/$CID" 2>/dev/null || true)

  # Fall back to the public gateway if the API fails. Memories are uploaded with
  # --compress (ZLIB) and the gateway returns the stored bytes, so compressed
  # entries are inflated here. They are read from a file because bash variables
  # drop NUL bytes.
  if [[ -z "$EXPERIENCE" ]] || ! echo "$EXPERIENCE" | jq empty 2>/dev/null; then
    EXPERIENCE=""
    if curl -sS --fail "https://gateway.autonomys.xyz/file/$CID" -o "$GATEWAY_FILE" 2>/dev/null; then
      if [[ -s "$GATEWAY_FILE" ]] && jq empty "$GATEWAY_FILE" 2>/dev/null; then
        EXPERIENCE=$(cat "$GATEWAY_FILE")
        echo "[$COUNT] Fetched $CID via gateway" >&2
      else
        EXPERIENCE=$(inflate_file "$GATEWAY_FILE" || true)
        if [[ -n "$EXPERIENCE" ]]; then
          echo "[$COUNT] Fetched $CID via gateway (decompressed client-side)" >&2
        fi
      fi
    fi
  fi

  if [[ -z "$EXPERIENCE" ]]; then
    echo "Error: Failed to download CID $CID via API and gateway — chain broken at depth $((COUNT + 1))" >&2
    break
  fi

  # Validate JSON
  if ! echo "$EXPERIENCE" | jq empty 2>/dev/null; then
    echo "Warning: Non-JSON response for CID $CID — chain broken at depth $((COUNT + 1))" >&2
    echo "Response preview: $(echo "$EXPERIENCE" | head -c 200)" >&2
    break
  fi

  if [[ -n "$OUTPUT_DIR" ]]; then
    printf -v ENTRY_NUMBER '%04d' "$COUNT"
    echo "$EXPERIENCE" > "$OUTPUT_DIR/$ENTRY_NUMBER-$CID.json"
    echo "[$COUNT] Saved $CID" >&2
  else
    echo "$EXPERIENCE"
  fi

  # Follow the chain — check header.previousCid first (Autonomys Agents format),
  # then fall back to root-level previousCid for compatibility
  PREV=$(echo "$EXPERIENCE" | jq -r '.header.previousCid // .previousCid // empty' 2>/dev/null || true)
  CID="${PREV:-}"
  # Validate next CID in chain
  if [[ -n "$CID" && "$CID" != "null" ]] && ! am_valid_cid "$CID"; then
    echo "Warning: Invalid CID format in chain: $CID — stopping traversal" >&2
    break
  fi
  COUNT=$((COUNT + 1))
done

if [[ "$RESTORE_STATE" == true && $COUNT -eq 0 ]]; then
  echo "Error: --restore-state found nothing to restore. The state file is unchanged." >&2
  exit 1
fi

# Restore state file so subsequent save-memory calls continue the chain
if [[ "$RESTORE_STATE" == true && $COUNT -gt 0 ]]; then
  mkdir -p "$(dirname "$STATE_FILE")"
  # Detect whether traversal was truncated by --limit (chain may be longer than $COUNT)
  TRUNCATED=false
  if [[ $COUNT -ge $LIMIT && -n "$CID" && "$CID" != "null" ]]; then
    TRUNCATED=true
  fi
  jq -n \
    --arg cid "$HEAD_CID" \
    --arg ts "$(date -u +"%Y-%m-%dT%H:%M:%S.000Z")" \
    --argjson len "$COUNT" \
    --argjson truncated "$TRUNCATED" \
    '{lastCid: $cid, lastUploadTimestamp: $ts, chainLength: $len, chainTruncated: $truncated}' > "$STATE_FILE"
  chmod 600 "$STATE_FILE"
  if [[ "$TRUNCATED" == true ]]; then
    echo "State restored: lastCid=$HEAD_CID, chainLength>=$COUNT (truncated by --limit $LIMIT)" >&2
  else
    echo "State restored: lastCid=$HEAD_CID, chainLength=$COUNT" >&2
  fi
elif [[ $COUNT -gt 0 ]]; then
  STATE_FILE_IN="$(am_state_file_to_read "$STATE_FILE" quiet)"
  if [[ ! -f "$STATE_FILE_IN" ]]; then
    echo "" >&2
    echo "Note: there is no local memory state, so the next automemory-save-memory.sh will start a new chain." >&2
    echo "If this is your own chain, run this again with --restore-state so new memories link to $HEAD_CID." >&2
  fi
fi

echo "" >&2
echo "=== CHAIN COMPLETE ===" >&2
echo "Total memories recalled: $COUNT" >&2
if [[ $COUNT -ge $LIMIT ]]; then
  echo "Warning: Hit limit of $LIMIT entries. Use --limit N to retrieve more." >&2
fi
