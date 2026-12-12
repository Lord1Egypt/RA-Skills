#!/usr/bin/env bash
# Shared helpers for Auto-Memory scripts.  Source this file; do not execute it.
# Usage: source "$(dirname "$0")/_lib.sh"

# -- Constants ----------------------------------------------------------------

AD_BASE_URL="https://mainnet.auto-drive.autonomys.xyz/api"
# shellcheck disable=SC2034 # used by sourcing scripts
AD_DOWNLOAD_URL="https://public.auto-drive.autonomys.xyz/api"
AM_ENV_KEY_LINE_RE='^[[:space:]]*(export[[:space:]]+)?AUTO_DRIVE_API_KEY='

GREEN='\033[0;32m'
RED='\033[0;31m'
# shellcheck disable=SC2034 # used by sourcing scripts
YELLOW='\033[1;33m'
NC='\033[0m'

# -- Platform / dependency helpers -------------------------------------------

# Print a platform-appropriate install hint for one or more packages.
# Usage: am_install_hint <pkg> [pkg ...]
am_install_hint() {
  case "$(uname -s 2>/dev/null)" in
    Linux*)               echo "  Install: apt install $* (may require elevated privileges)" >&2 ;;
    Darwin*)              echo "  Install: brew install $*" >&2 ;;
    MINGW*|MSYS*|CYGWIN*) echo "  Install: winget install $* OR choco install $*" >&2 ;;
    *)                    echo "  Install: $*" >&2 ;;
  esac
}

# Warn Git Bash / Windows users about potential compatibility issues.
am_warn_git_bash() {
  case "$(uname -s 2>/dev/null)" in
    MINGW*|MSYS*|CYGWIN*)
      echo "Note: Running in Git Bash. For full compatibility, consider using WSL." >&2
      echo "WSL setup: https://learn.microsoft.com/en-us/windows/wsl/install" >&2
      ;;
  esac
}

# Check that all listed commands exist; exit 1 with install hint if any are missing.
# Usage: am_require_tools curl jq
am_require_tools() {
  local _missing=()
  local _cmd
  for _cmd in "$@"; do
    command -v "$_cmd" &>/dev/null || _missing+=("$_cmd")
  done
  if [[ ${#_missing[@]} -gt 0 ]]; then
    echo -e "${RED}Error: Missing required tools: ${_missing[*]}${NC}" >&2
    am_install_hint "${_missing[@]}"
    exit 1
  fi
}

# -- Validation helpers ------------------------------------------------------

# Autonomys CID format: base32-encoded, starting with "baf".
AM_CID_RE='^baf[a-z2-7]{50,100}$'

# Return 0 if the argument looks like a valid Autonomys CID, 1 otherwise.
# Usage: am_valid_cid "$CID"
am_valid_cid() { [[ "${1:-}" =~ $AM_CID_RE ]]; }

# -- OpenClaw paths -----------------------------------------------------------

# Print path $1 with a leading ~ replaced by home directory $2.
am_expand_tilde() {
  case "$1" in
    \~) printf '%s\n' "$2" ;;
    \~/*) printf '%s\n' "$2/${1#\~/}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

# OpenClaw's state directory, config file and .env, found the way OpenClaw
# finds them, so setup saves the API key where the gateway reads it:
# $OPENCLAW_HOME stands in for $HOME, $OPENCLAW_STATE_DIR replaces ~/.openclaw,
# a named $OPENCLAW_PROFILE uses ~/.openclaw-<name>, and $OPENCLAW_CONFIG_PATH
# names the config file, whose directory then holds .env unless the state dir
# is set. $OPENCLAW_DIR, this skill's own override, puts both files in one
# directory.
AM_OPENCLAW_HOME="$(am_expand_tilde "${OPENCLAW_HOME:-$HOME}" "$HOME")"
AM_STATE_DIR="$(am_expand_tilde "${OPENCLAW_STATE_DIR:-}" "$AM_OPENCLAW_HOME")"
if [[ -z "$AM_STATE_DIR" ]]; then
  _am_profile_re='^[A-Za-z0-9][A-Za-z0-9_-]*$'
  _am_default_re='^[Dd][Ee][Ff][Aa][Uu][Ll][Tt]$'
  if [[ "${OPENCLAW_PROFILE:-}" =~ $_am_profile_re && ${#OPENCLAW_PROFILE} -le 64 ]] &&
    ! [[ "$OPENCLAW_PROFILE" =~ $_am_default_re ]]; then
    AM_STATE_DIR="$AM_OPENCLAW_HOME/.openclaw-$OPENCLAW_PROFILE"
  else
    AM_STATE_DIR="$AM_OPENCLAW_HOME/.openclaw"
  fi
  unset _am_profile_re _am_default_re
fi
if [[ -n "${OPENCLAW_DIR:-}" ]]; then
  AM_CONFIG_FILE="$OPENCLAW_DIR/openclaw.json"
  AM_ENV_FILE="$OPENCLAW_DIR/.env"
else
  _am_config_path="$(am_expand_tilde "${OPENCLAW_CONFIG_PATH:-}" "$AM_OPENCLAW_HOME")"
  AM_CONFIG_FILE="${_am_config_path:-$AM_STATE_DIR/openclaw.json}"
  if [[ -z "${OPENCLAW_STATE_DIR:-}" && -n "$_am_config_path" ]]; then
    AM_ENV_FILE="$(dirname "$_am_config_path")/.env"
  else
    AM_ENV_FILE="$AM_STATE_DIR/.env"
  fi
  unset _am_config_path
fi

# -- Workspace ----------------------------------------------------------------

AM_SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Return 0 if directory $1 holds one of the files OpenClaw creates in every
# agent workspace.
am_is_agent_workspace() {
  local file
  for file in AGENTS.md SOUL.md IDENTITY.md USER.md; do
    [[ -f "$1/$file" ]] && return 0
  done
  return 1
}

# Print the agent workspace: the one this skill is installed in, when the skill
# sits at <workspace>/skills/<name> in an agent workspace; else
# $OPENCLAW_WORKSPACE_DIR; else <state dir>/workspace, OpenClaw's default.
# $OPENCLAW_WORKSPACE overrides all of these.
# Usage: WORKSPACE="$(am_workspace_dir)"
am_workspace_dir() {
  if [[ -n "${OPENCLAW_WORKSPACE:-}" ]]; then
    printf '%s\n' "$OPENCLAW_WORKSPACE"
    return
  fi
  local skills_dir="${AM_SKILL_DIR%/*}"
  if [[ "${skills_dir##*/}" == skills ]] && am_is_agent_workspace "${skills_dir%/*}"; then
    printf '%s\n' "${skills_dir%/*}"
    return
  fi
  printf '%s\n' "${OPENCLAW_WORKSPACE_DIR:-$AM_STATE_DIR/workspace}"
}

# Earlier versions kept chain state here whatever workspace OpenClaw used.
AM_LEGACY_WORKSPACE="$HOME/.openclaw/workspace"
AM_LEGACY_STATE_FILE="$AM_LEGACY_WORKSPACE/memory/automemory-state.json"
# Written once a workspace has continued the legacy chain, so no other does.
# Best effort: save-memory only warns if it can't write it.
# shellcheck disable=SC2034 # used by sourcing scripts
AM_LEGACY_CONTINUED_FILE="$AM_LEGACY_STATE_FILE.continued"

# Print the state file to read the chain head from: the given one, or the
# legacy one when only that exists, so an existing chain keeps growing after
# the workspace lookup moved its state. The next save writes the given one.
# The legacy file is skipped when an agent works in its workspace, since it is
# then that agent's live state, and once another workspace has continued it.
# Pass quiet as the second argument to leave out the note about the legacy file.
# Usage: am_state_file_to_read "$WORKSPACE/memory/automemory-state.json" [quiet]
am_state_file_to_read() {
  if [[ ! -f "$1" && -f "$AM_LEGACY_STATE_FILE" && ! -f "$AM_LEGACY_CONTINUED_FILE" ]] &&
    ! am_is_agent_workspace "$AM_LEGACY_WORKSPACE"; then
    if [[ "${2:-}" != quiet ]]; then
      echo "Note: no chain state in $1 yet; continuing from $AM_LEGACY_STATE_FILE" >&2
    fi
    printf '%s\n' "$AM_LEGACY_STATE_FILE"
  else
    printf '%s\n' "$1"
  fi
}

# -- Functions ----------------------------------------------------------------

# The gateway injects AUTO_DRIVE_API_KEY only into agent runs it starts, so a
# plain terminal, or an agent run before the gateway restarts after setup, would
# otherwise not see the key setup saved. Reads only the last AUTO_DRIVE_API_KEY
# line, the one that wins when the file is sourced, and never sources the file.
# Accepts the single-quoted form automemory_save_key writes, plus bare,
# double-quoted and "export"-prefixed values written by hand. As when sourcing,
# the value ends at its closing quote or, unquoted, at the first whitespace, so
# a trailing "# comment" or a CRLF line ending is not read as part of the key.
am_load_saved_key() {
  if [[ -n "${AUTO_DRIVE_API_KEY:-}" || ! -r "$AM_ENV_FILE" ]]; then return 0; fi
  local line value escaped_quote="'\\''" quote="'"
  local single_quoted_re="^'([^']*('\\\\''[^']*)*)'" double_quoted_re='^"([^"]*)"' \
    bare_re='^([^[:space:]]*)'
  line=$(grep -E "$AM_ENV_KEY_LINE_RE" "$AM_ENV_FILE" 2>/dev/null | tail -n 1 || true)
  [[ -n "$line" ]] || return 0
  value="${line#*AUTO_DRIVE_API_KEY=}"
  if [[ "$value" =~ $single_quoted_re ]]; then
    value="${BASH_REMATCH[1]//"$escaped_quote"/$quote}"
  elif [[ "$value" =~ $double_quoted_re ]]; then
    value="${BASH_REMATCH[1]}"
  elif [[ "$value" =~ $bare_re ]]; then
    value="${BASH_REMATCH[1]}"
  fi
  value="${value//[[:space:]]/}"
  [[ -n "$value" ]] || return 0
  export AUTO_DRIVE_API_KEY="$value"
  # shellcheck disable=SC2034 # used by sourcing scripts
  AM_KEY_SOURCE="$AM_ENV_FILE"
}

# Verify an API key against the Auto Drive accounts endpoint.
# On success, sets AM_VERIFY_BODY with the JSON response.
# On failure, prints an error to stderr and returns 1.
# Usage: automemory_verify_key "$API_KEY"
automemory_verify_key() {
  local key="$1"
  echo "Verifying API key..."
  local response http_code body
  response=$(curl -sS -w "\n%{http_code}" "$AD_BASE_URL/accounts/@me" \
    -H "Authorization: Bearer $key" \
    -H "X-Auth-Provider: apikey")
  http_code=$(echo "$response" | tail -1)
  body=$(echo "$response" | sed '$d')

  if [[ "$http_code" -lt 200 || "$http_code" -ge 300 ]]; then
    echo -e "${RED}Error: API key verification failed (HTTP $http_code).${NC}" >&2
    echo "$body" >&2
    return 1
  fi
  # shellcheck disable=SC2034 # used by sourcing scripts
  AM_VERIFY_BODY="$body"
  echo -e "${GREEN}✓ API key verified${NC}"
}

# Save an API key to $AM_CONFIG_FILE and $AM_ENV_FILE, creating their
# directories if needed. The .env directory is made private when it is
# OpenClaw's own or new; $OPENCLAW_CONFIG_PATH can put .env in a shared
# directory such as $HOME, which is left alone.
# Temp files are cleaned up on exit via trap.
# Usage: automemory_save_key "$API_KEY"
automemory_save_key() {
  local key="$1"
  local env_dir
  env_dir="$(dirname "$AM_ENV_FILE")"

  if [[ ! -d "$env_dir" || "$AM_ENV_FILE" == "$AM_STATE_DIR/.env" || -n "${OPENCLAW_DIR:-}" ]]; then
    mkdir -p "$env_dir"
    chmod 700 "$env_dir" 2>/dev/null || echo "Warning: could not make $env_dir private" >&2
  fi
  mkdir -p "$(dirname "$AM_CONFIG_FILE")"

  # Collect temp files for cleanup
  _AM_TMPS=()
  trap 'rm -f "${_AM_TMPS[@]}"' EXIT

  # --- openclaw.json ---------------------------------------------------------
  # Write to .apiKey (not .env.AUTO_DRIVE_API_KEY) — the skill declares
  # primaryEnv: AUTO_DRIVE_API_KEY, so the gateway maps .apiKey to that
  # env var automatically.  This matches the documented config path:
  # skills.entries.auto-memory.apiKey
  if [[ ! -f "$AM_CONFIG_FILE" ]]; then
    local newtmp
    newtmp=$(mktemp)
    _AM_TMPS+=("$newtmp")
    jq -n --arg key "$key" \
      '{"skills": {"entries": {"auto-memory": {"enabled": true, "apiKey": $key}}}}' \
      > "$newtmp" && mv "$newtmp" "$AM_CONFIG_FILE"
    chmod 600 "$AM_CONFIG_FILE"
  else
    local jsontmp
    jsontmp=$(mktemp)
    _AM_TMPS+=("$jsontmp")
    jq --arg key "$key" \
      '.skills //= {} | .skills.entries //= {} | .skills.entries["auto-memory"] //= {} | .skills.entries["auto-memory"].apiKey = $key | .skills.entries["auto-memory"].enabled = true' \
      "$AM_CONFIG_FILE" > "$jsontmp" && mv "$jsontmp" "$AM_CONFIG_FILE"
    chmod 600 "$AM_CONFIG_FILE"
  fi
  echo -e "${GREEN}✓ Saved to $AM_CONFIG_FILE${NC}"

  # --- .env ------------------------------------------------------------------
  # Remove every line am_load_saved_key could read, including hand-written
  # "export" or indented ones, then append exactly one entry.
  if [[ -f "$AM_ENV_FILE" ]]; then
    local sedtmp
    sedtmp=$(mktemp)
    _AM_TMPS+=("$sedtmp")
    sed -E "/$AM_ENV_KEY_LINE_RE/d" "$AM_ENV_FILE" > "$sedtmp" && mv "$sedtmp" "$AM_ENV_FILE"
  fi
  # Single-quote the value so characters like #, $, and backticks are
  # preserved literally when the .env file is later sourced by bash.
  # The quotes go through variables because bash 3.2 keeps the backslashes of
  # an escaped replacement string, which wrote a line that could not be sourced.
  local quote="'" escaped_quote="'\\''"
  local safe_key="${key//"$quote"/$escaped_quote}"
  printf "AUTO_DRIVE_API_KEY='%s'\n" "$safe_key" >> "$AM_ENV_FILE"
  chmod 600 "$AM_ENV_FILE"
  echo -e "${GREEN}✓ Saved to $AM_ENV_FILE${NC}"
}
