#!/usr/bin/env bash
# Save a memory experience to Auto Drive as part of the linked list chain
# Usage: automemory-save-memory.sh <data_file_or_string> [--agent-name NAME] [--state-file PATH]
# Env: AUTO_DRIVE_API_KEY (required),
#      AGENT_NAME (optional, default: the Name in the workspace's IDENTITY.md, else openclaw-agent),
#      OPENCLAW_WORKSPACE (optional, default: the workspace OpenClaw uses, see am_workspace_dir in _lib.sh)
# Output: JSON with cid, previousCid, chainLength (stdout)
#
# If the first argument is a file holding a single JSON value, it is used as the data payload.
# Any other text file (e.g. soul.md) is wrapped as {"type":"memory","filename":"...","content":"..."}.
# If the first argument is a plain string, it is wrapped as {"type":"memory","content":"..."}.
# A .json file that isn't valid JSON is refused, and so are files that may hold keys
# (.env, .passphrase, openclaw.json, or any file that sets AUTO_DRIVE_API_KEY).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=SCRIPTDIR/_lib.sh
source "$SCRIPT_DIR/_lib.sh"
am_warn_git_bash
am_require_tools curl jq

# Return 0 if $1 is a placeholder from OpenClaw's IDENTITY.md template, compared
# the way OpenClaw compares them: case, extra spaces, parentheses and en or em
# dashes ignored.
identity_placeholder() {
  local value
  value="$(printf '%s' "$1" | LC_ALL=C tr -s '[:space:]' ' ' | LC_ALL=C tr '[:upper:]' '[:lower:]')"
  value="${value# }"; value="${value% }"
  if [[ "$value" == \(*\) ]]; then
    value="${value#\(}"; value="${value%\)}"; value="${value# }"; value="${value% }"
  fi
  value="${value//$'\342\200\223'/-}"
  value="${value//$'\342\200\224'/-}"
  case "$value" in
    "not set yet" | "pick something you like" \
      | "ai? robot? familiar? ghost in the machine? something weirder?" \
      | "how do you come across? sharp? warm? chaotic? calm?" \
      | "your signature - pick one that feels right" \
      | "workspace-relative path, http(s) url, or data uri") return 0 ;;
  esac
  return 1
}

# Print the agent's name from an OpenClaw IDENTITY.md: the value of the last
# "Name:" line that isn't a placeholder, ignoring a list dash and Markdown
# emphasis around the label and value.
identity_name() {
  # shellcheck disable=SC2016 # backticks are literal Markdown, not shell expansion
  local re='^[[:space:]]*(-[[:space:]]*)?[*_`[:space:]]*[Nn][Aa][Mm][Ee][*_`[:space:]]*:[*_`[:space:]]*(.*[^*_`[:space:]])'
  local line value name=""
  [[ -f "$1" ]] || return 0
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" =~ $re ]] || continue
    value="${BASH_REMATCH[2]}"
    identity_placeholder "$value" || name="$value"
  done < "$1"
  printf '%s' "$name"
}

INPUT="${1:?Usage: automemory-save-memory.sh <data_file_or_string> [--agent-name NAME] [--state-file PATH]}"
AGENT_NAME="${AGENT_NAME:-}"
WORKSPACE="$(am_workspace_dir)"
STATE_FILE="$WORKSPACE/memory/automemory-state.json"
STATE_FILE_EXPLICIT=false

shift
while [[ $# -gt 0 ]]; do
  case "$1" in
    --agent-name)
      if [[ $# -lt 2 ]]; then echo "Error: --agent-name requires a value" >&2; exit 1; fi
      AGENT_NAME="$2"; shift 2 ;;
    --state-file)
      if [[ $# -lt 2 ]]; then echo "Error: --state-file requires a value" >&2; exit 1; fi
      STATE_FILE="$2"; STATE_FILE_EXPLICIT=true; shift 2 ;;
    *) shift ;;
  esac
done

if [[ -z "$AGENT_NAME" ]]; then
  AGENT_NAME="$(identity_name "$WORKSPACE/IDENTITY.md")"
  AGENT_NAME="${AGENT_NAME:-openclaw-agent}"
fi

# Validate explicit --state-file: reject traversal, resolve physically, verify within $HOME.
# Skipped for the default path, which comes from the install location and OpenClaw's env vars.
if [[ "$STATE_FILE_EXPLICIT" == true ]]; then
  if [[ "$STATE_FILE" == *..* ]]; then
    echo "Error: State file path must not contain '..': $STATE_FILE" >&2; exit 1
  fi
  HOME_REAL="$(cd "$HOME" && pwd -P)"
  # Convert to absolute, normalize $HOME to physical path.
  if [[ "$STATE_FILE" != /* ]]; then
    STATE_FILE_CHECK="$(pwd -P)/$STATE_FILE"
  else
    STATE_FILE_CHECK="$STATE_FILE"
  fi
  if [[ "$STATE_FILE_CHECK" == "$HOME/"* ]]; then
    STATE_FILE_CHECK="$HOME_REAL/${STATE_FILE_CHECK#"$HOME/"}"
  elif [[ "$STATE_FILE_CHECK" == "$HOME" ]]; then
    STATE_FILE_CHECK="$HOME_REAL"
  fi
  # Resolve parent physically if it exists (catches symlinks).
  STATE_FILE_DIR="$(dirname "$STATE_FILE_CHECK")"
  STATE_FILE_BASE="$(basename "$STATE_FILE_CHECK")"
  if [[ -d "$STATE_FILE_DIR" ]]; then
    STATE_FILE_CHECK="$(cd "$STATE_FILE_DIR" && pwd -P)/$STATE_FILE_BASE"
  fi
  if [[ "$STATE_FILE_CHECK" != "$HOME_REAL/"* ]]; then
    echo "Error: State file path must be within home directory" >&2
    exit 1
  fi
  STATE_FILE="$STATE_FILE_CHECK"
fi

am_load_saved_key
if [[ -z "${AUTO_DRIVE_API_KEY:-}" ]]; then
  echo "Error: AUTO_DRIVE_API_KEY not set." >&2
  echo "Get a free key at https://ai3.storage (sign in with Google/GitHub → Developers → Create API Key)" >&2
  exit 1
fi

TMPDIR_MEMORY=$(mktemp -d)
trap 'rm -rf "$TMPDIR_MEMORY"' EXIT
DATA_FILE="$TMPDIR_MEMORY/data.json"

# Determine if input is a file or a string
if [[ -f "$INPUT" ]]; then
  case "$(basename "$INPUT")" in
    .passphrase | openclaw.json | .env.* | *.env)
      echo "Error: refusing to save $INPUT: it may hold a key or passphrase, and uploads are public and permanent." >&2
      exit 1 ;;
  esac
  if grep -qE "$AM_ENV_KEY_LINE_RE" "$INPUT"; then
    echo "Error: refusing to save $INPUT: it sets AUTO_DRIVE_API_KEY, and uploads are public and permanent." >&2
    exit 1
  fi
  if [[ $(jq -s length "$INPUT" 2>/dev/null) == 1 ]]; then
    DATA_FILE="$INPUT"
  elif [[ "$INPUT" == *.json ]]; then
    echo "Error: $INPUT is not valid JSON. A .json file must hold exactly one JSON value." >&2
    exit 1
  # A NUL byte marks a binary file. Checked with tr rather than `file`, which slim
  # container images such as node:22-slim and ubuntu:24.04 don't include.
  elif [[ $(LC_ALL=C tr -d '\000' <"$INPUT" | wc -c) -ne $(wc -c <"$INPUT") ]]; then
    echo "Error: $INPUT is a binary file. Upload it with automemory-upload.sh, then save a memory that records its CID." >&2
    exit 1
  else
    jq -n --rawfile content "$INPUT" --arg filename "$(basename "$INPUT")" \
      '{type: "memory", filename: $filename, content: $content}' > "$DATA_FILE"
  fi
else
  # Wrap the plain string as a simple memory object
  jq -n --arg content "$INPUT" '{type: "memory", content: $content}' > "$DATA_FILE"
fi

# Read previous CID and chain length from state file
PREVIOUS_CID="null"
CHAIN_LENGTH=0
STATE_FILE_IN="$STATE_FILE"
if [[ "$STATE_FILE_EXPLICIT" == false ]]; then
  STATE_FILE_IN="$(am_state_file_to_read "$STATE_FILE")"
fi
if [[ -f "$STATE_FILE_IN" ]]; then
  PREVIOUS_CID=$(jq -r '.lastCid // empty' "$STATE_FILE_IN" 2>/dev/null || echo "null")
  CHAIN_LENGTH=$(jq -r '.chainLength // 0' "$STATE_FILE_IN" 2>/dev/null || echo "0")
  [[ -z "$PREVIOUS_CID" ]] && PREVIOUS_CID="null"
  # Reject a corrupted/tampered state file CID rather than propagating it into the chain
  if [[ "$PREVIOUS_CID" != "null" ]] && ! am_valid_cid "$PREVIOUS_CID"; then
    echo "Warning: State file contains invalid CID '$PREVIOUS_CID' — starting new chain" >&2
    PREVIOUS_CID="null"
    CHAIN_LENGTH=0
  fi
fi

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%S.000Z")

# Build the experience JSON with header/data structure. The data goes in with
# --slurpfile rather than --argjson because Linux caps one argument at 128 KiB.
EXPERIENCE=$(jq -n \
  --arg name "$AGENT_NAME" \
  --arg ts "$TIMESTAMP" \
  --arg prev "$PREVIOUS_CID" \
  --slurpfile data "$DATA_FILE" \
  '{
    header: {
      agentName: $name,
      agentVersion: "1.0.0",
      timestamp: $ts,
      previousCid: (if $prev == "null" then null else $prev end)
    },
    data: $data[0]
  }')

# Write to temp file and upload via the upload script
SAFE_AGENT_NAME=$(tr -cd 'A-Za-z0-9_-' <<<"$AGENT_NAME")
SAFE_AGENT_NAME="${SAFE_AGENT_NAME:-agent}"
TMPFILE="$TMPDIR_MEMORY/auto-memory-${SAFE_AGENT_NAME}-$(date -u +%Y%m%dT%H%M%S).json"
echo "$EXPERIENCE" > "$TMPFILE"
CID=$(bash "$SCRIPT_DIR/automemory-upload.sh" "$TMPFILE" --json --compress)

if [[ -z "$CID" ]]; then
  echo "Error: Upload failed — no CID returned" >&2
  exit 1
fi

# Validate CID format
if ! am_valid_cid "$CID"; then
  echo "Error: Invalid CID format returned: $CID" >&2
  exit 1
fi

# Update state file
NEW_LENGTH=$((CHAIN_LENGTH + 1))
mkdir -p "$(dirname "$STATE_FILE")"
jq -n \
  --arg cid "$CID" \
  --arg ts "$TIMESTAMP" \
  --argjson len "$NEW_LENGTH" \
  '{lastCid: $cid, lastUploadTimestamp: $ts, chainLength: $len}' > "$STATE_FILE"
chmod 600 "$STATE_FILE"
if [[ "$STATE_FILE_IN" != "$STATE_FILE" ]] &&
  ! printf '%s\n' "$STATE_FILE" 2>/dev/null >"$AM_LEGACY_CONTINUED_FILE"; then
  echo "Warning: could not write $AM_LEGACY_CONTINUED_FILE, so another workspace may also continue the chain in $AM_LEGACY_STATE_FILE" >&2
fi

# Pin latest CID to MEMORY.md for session continuity (if it exists)
MEMORY_FILE="$WORKSPACE/MEMORY.md"
if [[ -f "$MEMORY_FILE" ]]; then
  if grep -q "^## Auto-Memory Chain" "$MEMORY_FILE"; then
    if grep -q "^\- \*\*Latest CID:\*\*" "$MEMORY_FILE"; then
      # Portable sed -i (works on both macOS and Linux)
      SEDTMP=$(mktemp "${MEMORY_FILE}.XXXXXX")
      sed "s|^- \*\*Latest CID:\*\*.*|- **Latest CID:** \`$CID\` (chain length: $NEW_LENGTH, updated: $TIMESTAMP)|" "$MEMORY_FILE" > "$SEDTMP" && mv "$SEDTMP" "$MEMORY_FILE"
    else
      # Backticks below are literal Markdown, not shell expansion
      # shellcheck disable=SC2016
      printf '- **Latest CID:** `%s` (chain length: %d, updated: %s)\n' "$CID" "$NEW_LENGTH" "$TIMESTAMP" >> "$MEMORY_FILE"
    fi
  else
    # Backticks below are literal Markdown, not shell expansion
    # shellcheck disable=SC2016
    printf '\n## Auto-Memory Chain\n- **Latest CID:** `%s` (chain length: %d, updated: %s)\n' "$CID" "$NEW_LENGTH" "$TIMESTAMP" >> "$MEMORY_FILE"
  fi
fi

# Output structured result
jq -n \
  --arg cid "$CID" \
  --arg prev "$PREVIOUS_CID" \
  --argjson len "$NEW_LENGTH" \
  '{cid: $cid, previousCid: (if $prev == "null" then null else $prev end), chainLength: $len}'
