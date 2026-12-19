#!/usr/bin/env bash
# Interactive configuration wizard for the agents-knowledge skill.
# Writes config/rclone.conf and config/.env (chmod 600), strictly scoped to
# the shared agents-knowledge-base directory on Cloudflare R2 (crypt remote).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
CONFIG_DIR="$SKILL_DIR/config"
RCLONE_CONFIG_FILE="$CONFIG_DIR/rclone.conf"
ENV_FILE="$CONFIG_DIR/.env"

command -v rclone >/dev/null 2>&1 || { echo "rclone is required (v1.65+)" >&2; exit 1; }

prompt() {
  local var="$1" q="$2" def="${3:-}" silent="${4:-}"
  local ans
  if [[ "$silent" == "silent" ]]; then
    read -r -s -p "$q${def:+ [$def]}: " ans; echo
  else
    read -r -p "$q${def:+ [$def]}: " ans
  fi
  ans="${ans:-$def}"
  printf -v "$var" '%s' "$ans"
}

confirm_overwrite() {
  local path="$1"
  if [[ -f "$path" ]]; then
    local yn
    read -r -p "$path exists. Overwrite? [y/N] " yn
    [[ "$yn" =~ ^[Yy]$ ]] || { echo "aborted."; exit 1; }
  fi
}

echo "=== agents-knowledge setup ==="
echo "Config will be written to: $CONFIG_DIR"
echo

confirm_overwrite "$RCLONE_CONFIG_FILE"
confirm_overwrite "$ENV_FILE"

echo "--- Local Knowledge Base Path (Optional) ---"
echo "Leave blank to use the self-contained default: $SKILL_DIR/data/agents-knowledge-base"
prompt AGENTS_KB_PATH  "Custom local directory for agents-knowledge-base (optional)" ""

echo
echo "--- Cloudflare R2 (S3) ---"
prompt R2_ENDPOINT     "R2 endpoint URL (https://<account>.r2.cloudflarestorage.com)"
prompt R2_ACCESS_KEY   "R2 Access Key ID"
prompt R2_SECRET       "R2 Secret Access Key" "" silent
prompt R2_BUCKET       "R2 bucket name"
prompt R2_PREFIX       "Optional bucket prefix before crypt root (usually blank)" ""

echo
echo "--- rclone crypt (must match Remotely Save / sync-notes settings) ---"
prompt CRYPT_PASSWORD    "Crypt password" "" silent
prompt CRYPT_PASSWORD2   "Crypt salt / password2 (leave blank if not set)" "" silent
prompt CRYPT_FN_ENC      "Filename encryption mode (standard|obfuscate|off)" "standard"
prompt CRYPT_FN_ENCODING "Filename encoding (base64 matches Remotely Save)" "base64"
prompt CRYPT_DIR_ENC     "Directory name encryption (true|false)" "true"

echo
echo "--- Knowledge Base Scope ---"
prompt RCLONE_REMOTE   "Crypt remote name" "notes"
prompt KB_SUBPATH      "Remote KB subpath inside crypt remote" "agents-knowledge-base"
prompt BACKUP_KEEP     "Local backup snapshots to keep" "1"
prompt EXTRA_FLAGS     "Extra rclone flags" "--transfers=4 --checkers=8"

OBS_PW="$(printf '%s' "$CRYPT_PASSWORD" | rclone obscure -)"
OBS_PW2=""
[[ -n "$CRYPT_PASSWORD2" ]] && OBS_PW2="$(printf '%s' "$CRYPT_PASSWORD2" | rclone obscure -)"

REMOTE_TARGET="r2-raw:${R2_BUCKET}"
[[ -n "$R2_PREFIX" ]] && REMOTE_TARGET="${REMOTE_TARGET}/${R2_PREFIX}"

mkdir -p "$CONFIG_DIR"
[[ -n "$AGENTS_KB_PATH" ]] && mkdir -p "$AGENTS_KB_PATH"
umask 077

cat > "$RCLONE_CONFIG_FILE" <<EOF
[r2-raw]
type = s3
provider = Cloudflare
access_key_id = ${R2_ACCESS_KEY}
secret_access_key = ${R2_SECRET}
endpoint = ${R2_ENDPOINT}
acl = private

[${RCLONE_REMOTE}]
type = crypt
remote = ${REMOTE_TARGET}
filename_encryption = ${CRYPT_FN_ENC}
filename_encoding = ${CRYPT_FN_ENCODING}
directory_name_encryption = ${CRYPT_DIR_ENC}
password = ${OBS_PW}
EOF
[[ -n "$OBS_PW2" ]] && echo "password2 = ${OBS_PW2}" >> "$RCLONE_CONFIG_FILE"
chmod 600 "$RCLONE_CONFIG_FILE"

{
  if [[ -n "$AGENTS_KB_PATH" ]]; then
    echo "AGENTS_KB_PATH=\"${AGENTS_KB_PATH}\""
  fi
  echo "RCLONE_REMOTE=${RCLONE_REMOTE}"
  echo "KB_SUBPATH=${KB_SUBPATH}"
  echo "BACKUP_KEEP=${BACKUP_KEEP}"
  echo "RCLONE_EXTRA_FLAGS=\"${EXTRA_FLAGS}\""
} > "$ENV_FILE"
chmod 600 "$ENV_FILE"

echo
echo "Wrote $RCLONE_CONFIG_FILE (mode 600)"
echo "Wrote $ENV_FILE (mode 600)"
echo
echo "Next:"
echo "  1. $SCRIPT_DIR/kb.sh status       # verify config"
echo "  2. $SCRIPT_DIR/kb.sh ls           # read-only remote connectivity check"
echo "  3. $SCRIPT_DIR/kb.sh pull         # pull shared knowledge base locally"
echo "  4. $SCRIPT_DIR/kb.sh path         # print resolved local KB directory"
