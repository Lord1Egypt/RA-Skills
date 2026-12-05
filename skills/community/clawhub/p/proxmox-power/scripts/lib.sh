#!/usr/bin/env bash
# Shared config loader for the proxmox-power skill.
CONFIG_FILE="${PROXMOX_POWER_CONFIG:-$HOME/.config/proxmox-power/config.env}"
if [ ! -f "$CONFIG_FILE" ]; then
  echo "ERROR: config not found at $CONFIG_FILE. Copy config.example.env from the skill folder there and fill it in." >&2
  exit 3
fi
# shellcheck disable=SC1090
. "$CONFIG_FILE"
SERVER_NAME="${SERVER_NAME:-server}"
SSH_USER="${SSH_USER:-root}"
SSH_KEY="${SSH_KEY:-$HOME/.ssh/proxmox_power_shutdown}"
SSH_KEY="${SSH_KEY/#\~/$HOME}"
WOL_SENDER="${WOL_SENDER:-auto}"
WOL_BROADCASTS="${WOL_BROADCASTS:-255.255.255.255}"
WAKE_TIMEOUT="${WAKE_TIMEOUT:-300}"
SHUTDOWN_TIMEOUT="${SHUTDOWN_TIMEOUT:-180}"
if [ -z "${SERVER_HOST:-}" ]; then
  echo "ERROR: SERVER_HOST is not set in $CONFIG_FILE." >&2
  exit 3
fi
is_up() { ping -c"${1:-2}" -W3 "$SERVER_HOST" >/dev/null 2>&1; }
