#!/usr/bin/env bash
# Lets the Meshtastic bridge start an OpenClaw agent turn when a radio message arrives.
#   bash setup-notify.sh [--agent main] [--deliver-channel telegram --deliver-to <chat-id>] [--allow-non-loopback]
#   (--telegram <chat-id> is a shorthand for --deliver-channel telegram --deliver-to <chat-id>)
# It creates a dedicated hook token, enables OpenClaw hooks and turns on notifications in the
# bridge config. The bridge calls the hook on 127.0.0.1; the script first checks the gateway's
# gateway.bind and stops if the gateway listens beyond loopback, because hooks would then be
# reachable (token-protected) from the network. --allow-non-loopback accepts that explicitly.
# Safe to re-run. Run it as the gateway user.
set -euo pipefail
DEST="${MESH_BRIDGE_HOME:-$HOME/meshtastic-bridge}"
ENV_FILE="${GATEWAY_ENV_FILE:-$HOME/.openclaw/gateway.systemd.env}"
TOKEN_FILE="$DEST/hook.token"
AGENT="main"
DCH=""
DTO=""
ALLOW_NON_LOOPBACK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --agent) AGENT="$2"; shift 2 ;;
    --telegram) DCH="telegram"; DTO="$2"; shift 2 ;;
    --deliver-channel) DCH="$2"; shift 2 ;;
    --deliver-to) DTO="$2"; shift 2 ;;
    --allow-non-loopback) ALLOW_NON_LOOPBACK=1; shift ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done

[ "$(id -u)" -ne 0 ] || { echo "Run as the gateway user, not root."; exit 1; }
[[ "$AGENT" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$ ]] || { echo "Invalid agent id: $AGENT"; exit 2; }
if [ -n "$DCH$DTO" ]; then
  [[ "$DCH" =~ ^[a-z][a-z0-9_-]{0,31}$ ]] || { echo "Invalid delivery channel: $DCH"; exit 2; }
  [[ "$DTO" =~ ^[A-Za-z0-9@:._+-]{1,128}$ ]] || { echo "Invalid delivery target: $DTO"; exit 2; }
fi
command -v openclaw >/dev/null || { echo "openclaw CLI not found on PATH."; exit 1; }
[ -f "$DEST/config.json" ] || { echo "Run install.sh first."; exit 1; }

# Where does the gateway listen? Three sources, and any address beyond loopback counts:
#  1. gateway.bind in the OpenClaw config (a successful read with no value = default, loopback);
#  2. a --bind option in the gateway's systemd unit, which overrides the config at startup;
#  3. every address the running gateway process (the unit's main PID) actually listens on.
# If any of them cannot be established, the script stops before anything is changed.
stop_unknown() {
  echo "$1"
  echo "Nothing was changed."
  exit 1
}
is_loopback() { case "$1" in ""|undefined|null|loopback|localhost|127.*|::1|"[::1]") return 0 ;; *) return 1 ;; esac; }

if ! BIND_RAW="$(openclaw config get gateway.bind 2>/dev/null)"; then
  stop_unknown "Could not read gateway.bind from the OpenClaw config. Set it explicitly (openclaw config set gateway.bind loopback) and rerun."
fi
BIND="$(printf '%s\n' "$BIND_RAW" | tail -1 | tr -d '[:space:]"')"
PORT="$(openclaw config get gateway.port 2>/dev/null | tail -1 | tr -dc '0-9' || true)"
PORT="${PORT:-18789}"

EXPOSED=""
is_loopback "$BIND" || EXPOSED="$EXPOSED gateway.bind=$BIND"

# Startup options in the gateway's user unit override the saved config (--bind, --port).
if ! EXEC="$(systemctl --user show openclaw-gateway -p ExecStart --value 2>/dev/null)" || [ -z "$EXEC" ]; then
  stop_unknown "Could not read the start command of the openclaw-gateway user unit, so its startup options (--bind, --port) cannot be checked."
fi
unit_opt() { printf '%s\n' "$EXEC" | grep -oE -- "--$1[= ]+[^ ;]+" | head -1 | sed -E "s/--$1[= ]+//" || true; }
UNIT_BIND="$(unit_opt bind)"
[ -z "$UNIT_BIND" ] || is_loopback "$UNIT_BIND" || EXPOSED="$EXPOSED unit:--bind=$UNIT_BIND"
UNIT_PORT="$(unit_opt port | tr -dc '0-9')"
[ -z "$UNIT_PORT" ] || PORT="$UNIT_PORT"  # the port the gateway really uses: probed below and used for the hook URL

# What the running gateway really listens on, whatever set its address or port (config, startup
# options, environment): every listening TCP socket of the unit's main process.
command -v ss >/dev/null || stop_unknown "Cannot check which address the gateway listens on ('ss' from iproute2 is not installed)."
GW_PID="$(systemctl --user show openclaw-gateway -p MainPID --value 2>/dev/null | tr -dc '0-9' || true)"
[ -n "$GW_PID" ] && [ "$GW_PID" != 0 ] || stop_unknown "The openclaw-gateway user unit is not running, so its listening address cannot be checked. Start the gateway and rerun."
SOCKETS="$(ss -ltnpH 2>/dev/null | grep -F "pid=$GW_PID," | awk '{print $4}' || true)"
[ -n "$SOCKETS" ] || stop_unknown "The gateway process ($GW_PID) has no listening socket that can be seen, so its address cannot be checked."
PORTS=""
for s in $SOCKETS; do
  addr="${s%:*}"; port="${s##*:}"
  PORTS="$PORTS $port"
  is_loopback "$addr" || EXPOSED="$EXPOSED listening:$s"
done
# The hook URL needs the port the gateway answers on: the configured or startup port if the
# process listens there, otherwise its only listening port.
if ! printf '%s\n' $PORTS | grep -qx "$PORT"; then
  set -- $(printf '%s\n' $PORTS | sort -u)
  [ "$#" = 1 ] || stop_unknown "The gateway listens on several ports ($*) and none is the configured one ($PORT), so the hook port is unclear."
  PORT="$1"
fi

if [ -n "$EXPOSED" ]; then
  if [ "$ALLOW_NON_LOOPBACK" != 1 ]; then
    echo "The OpenClaw gateway is not limited to this machine:$EXPOSED"
    echo "Enabling hooks would make /hooks/agent reachable from the network (it still needs the hook token)."
    echo "Limit the gateway to loopback (gateway.bind and any --bind in its unit), or rerun with --allow-non-loopback if that exposure is intended."
    exit 1
  fi
  echo "WARNING: the gateway is reachable beyond loopback ($EXPOSED ); hooks will be too (token-protected), because of --allow-non-loopback."
fi

hooks_enabled() { [ "$(openclaw config get hooks.enabled 2>/dev/null | tail -1 | tr -d '[:space:]"' || true)" = "true" ]; }
# The token reaches grep on stdin (-f -), never as an argument, so it can't show up in process
# listings. printf is a shell builtin, so it doesn't start a process either.
ours() { [ -s "$TOKEN_FILE" ] && [ -f "$ENV_FILE" ] && printf 'OPENCLAW_HOOKS_TOKEN=%s\n' "$(cat "$TOKEN_FILE")" | grep -qxF -f - "$ENV_FILE"; }

RESTART_NEEDED=0
if hooks_enabled && ours; then
  echo "== OpenClaw hooks already set up by this script: leaving the gateway config as it is."
elif hooks_enabled; then
  echo "OpenClaw hooks are already enabled for something else. To avoid breaking that setup, this script stops here."
  echo "Point the bridge at your existing hook by hand: see README, 'Notify your agent'."
  exit 1
else
  echo "== hook token"
  umask 077
  [ -s "$TOKEN_FILE" ] || python3 -c 'import secrets; print(secrets.token_hex(32))' > "$TOKEN_FILE"
  chmod 600 "$TOKEN_FILE"
  export OPENCLAW_HOOKS_TOKEN="$(cat "$TOKEN_FILE")"
  if [ -f "$ENV_FILE" ]; then
    TMP="$(mktemp)"
    grep -v '^OPENCLAW_HOOKS_TOKEN=' "$ENV_FILE" > "$TMP" || true
    printf 'OPENCLAW_HOOKS_TOKEN=%s\n' "$OPENCLAW_HOOKS_TOKEN" >> "$TMP"
    cat "$TMP" > "$ENV_FILE"
    rm -f "$TMP"
    echo "Token added to $ENV_FILE (OPENCLAW_HOOKS_TOKEN)."
  else
    echo "NOTE: $ENV_FILE not found. Add OPENCLAW_HOOKS_TOKEN (value in $TOKEN_FILE) to the gateway environment yourself."
  fi

  echo "== OpenClaw config (validated with --dry-run first)"
  openclaw config set hooks.path /hooks --dry-run
  openclaw config set hooks.token '${OPENCLAW_HOOKS_TOKEN}' --dry-run
  openclaw config set hooks.allowedAgentIds "[\"$AGENT\"]" --strict-json --dry-run
  openclaw config set hooks.allowRequestSessionKey false --dry-run
  openclaw config set hooks.enabled true --dry-run
  echo "Dry run OK, applying."
  openclaw config set hooks.path /hooks
  openclaw config set hooks.token '${OPENCLAW_HOOKS_TOKEN}'
  openclaw config set hooks.allowedAgentIds "[\"$AGENT\"]" --strict-json
  openclaw config set hooks.allowRequestSessionKey false
  # The running gateway may refuse to hot-apply this one (it needs the new token in its
  # environment); the value is still saved, and a gateway restart applies it.
  openclaw config set hooks.enabled true || true
  hooks_enabled || { echo "hooks.enabled was not saved; check 'openclaw config get hooks.enabled'."; exit 1; }
  RESTART_NEEDED=1
fi

echo "== bridge config"
python3 - "$DEST/config.json" "$AGENT" "$PORT" "$DCH" "$DTO" <<'PY'
import json, sys
path, agent, port, channel, to = sys.argv[1:6]
cfg = json.load(open(path, encoding="utf-8"))
n = cfg.setdefault("notify", {})
n.update({"enabled": True, "url": f"http://127.0.0.1:{port}/hooks/agent",
          "token_file": "hook.token", "agent_id": agent})
n.setdefault("max_per_hour", 10)
if channel and to:
    n.update({"deliver_channel": channel, "deliver_to": to})
with open(path, "w", encoding="utf-8") as f:
    json.dump(cfg, f, indent=2, ensure_ascii=False)
print(f"notify on -> {n['url']} (agent {agent}, summary to {n.get('deliver_channel') or 'nowhere'} {n.get('deliver_to') or ''})")
PY
systemctl --user restart meshtastic-bridge.service
echo
if [ "$RESTART_NEEDED" = 1 ]; then
  echo "Last step: restart the gateway so it loads the token:  systemctl --user restart openclaw-gateway"
else
  echo "No gateway restart needed."
fi
echo "Test: send a private radio message to the bridge node, then:  tail -n 5 $DEST/data/notifylog.jsonl"