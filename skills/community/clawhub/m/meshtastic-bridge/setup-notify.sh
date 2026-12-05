#!/usr/bin/env bash
# Lets the Meshtastic bridge start an OpenClaw agent turn when a radio message arrives.
#   bash setup-notify.sh [--agent mesh_reader] [--deliver-channel telegram --deliver-to <chat-id>]
#                        [--allow-non-loopback] [--allow-exec-agent]
#   (--telegram <chat-id> is a shorthand for --deliver-channel telegram --deliver-to <chat-id>)
#   bash setup-notify.sh --from-config   (as above, with the agent and delivery saved by setup.py)
# It creates a dedicated hook token, enables OpenClaw hooks and turns on notifications in the
# bridge config. The bridge calls the hook on 127.0.0.1; the script first checks the gateway's
# gateway.bind and stops if the gateway listens beyond loopback, because hooks would then be
# reachable (token-protected) from the network. --allow-non-loopback accepts that explicitly.
# Safe to re-run. Run it as the gateway user.
set -euo pipefail
DEST="${MESH_BRIDGE_HOME:-$HOME/meshtastic-bridge}"
ENV_FILE="${GATEWAY_ENV_FILE:-$HOME/.openclaw/gateway.systemd.env}"
TOKEN_FILE="$DEST/hook.token"
AGENT="mesh_reader"
DCH=""
DTO=""
ALLOW_NON_LOOPBACK=0
ALLOW_EXEC_AGENT=0
FROM_CONFIG=0
# Config helpers (token file, notify settings) live in meshcfg.py next to this script.
MESHCFG="$(cd "$(dirname "$0")" && pwd)/meshcfg.py"
while [ $# -gt 0 ]; do
  case "$1" in
    --from-config) FROM_CONFIG=1; shift ;;
    --agent) AGENT="$2"; shift 2 ;;
    --telegram) DCH="telegram"; DTO="$2"; shift 2 ;;
    --deliver-channel) DCH="$2"; shift 2 ;;
    --deliver-to) DTO="$2"; shift 2 ;;
    --allow-non-loopback) ALLOW_NON_LOOPBACK=1; shift ;;
    --allow-exec-agent) ALLOW_EXEC_AGENT=1; shift ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done

[ "$(id -u)" -ne 0 ] || { echo "Run as the gateway user, not root."; exit 1; }
# --from-config (used by the setup wizard): agent id and summary delivery come from the notify
# settings the wizard saved in config.json; they are checked below like command-line values.
if [ "$FROM_CONFIG" = 1 ]; then
  [ -f "$DEST/config.json" ] || { echo "Run install.sh first."; exit 1; }
  { read -r AGENT; read -r DCH; read -r DTO; read -r SAVED_ALLOW_EXEC; } < <(python3 "$MESHCFG" notify-settings "$DEST/config.json")
  [ "$SAVED_ALLOW_EXEC" = 1 ] && ALLOW_EXEC_AGENT=1
fi
[[ "$AGENT" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$ ]] || { echo "Invalid agent id: $AGENT"; exit 2; }
if [ -n "$DCH$DTO" ]; then
  [[ "$DCH" =~ ^[a-z][a-z0-9_-]{0,31}$ ]] || { echo "Invalid delivery channel: $DCH"; exit 2; }
  [[ "$DTO" =~ ^[A-Za-z0-9@:._+-]{1,128}$ ]] || { echo "Invalid delivery target: $DTO"; exit 2; }
fi
command -v openclaw >/dev/null || { echo "openclaw CLI not found on PATH."; exit 1; }
[ -f "$DEST/config.json" ] || { echo "Run install.sh first."; exit 1; }

# A radio message is untrusted input, and anyone with a channel key can send one. The agent that
# handles radio-triggered turns must therefore not be able to run commands or write files (it
# could otherwise be talked into changing the whitelist or running the setup scripts). Its OpenClaw
# tool policy must deny exec and file writes; see the README, "A restricted agent for radio
# turns". --allow-exec-agent accepts an agent with those tools explicitly (it can then also answer
# over the radio with vmesh).
if [ "$ALLOW_EXEC_AGENT" != 1 ]; then
  DENY="$(openclaw config get "agents.entries.$AGENT.tools.deny" 2>/dev/null || true)"
  # denied NAME: is NAME listed in the deny list? A whole group counts, or every tool in it.
  denied() { [[ $DENY == *"\"$1\""* ]]; }
  denies_runtime() { denied group:runtime || { denied exec && denied process; }; }
  denies_fs() { denied group:fs || { denied write && denied edit && denied apply_patch; }; }
  # Cross-agent session tools would let the turn hand the message on to a less restricted agent.
  denies_sessions() { denied group:sessions || { denied sessions_send && denied sessions_spawn; }; }
  if ! denies_runtime || ! denies_fs || ! denies_sessions; then
    echo "Agent '$AGENT' may run commands or write files (agents.entries.$AGENT.tools.deny does not deny"
    echo "group:runtime, group:fs and group:sessions (or each of their tools), or could not be read). Radio-triggered turns need a restricted agent: create one"
    echo "as described in the README (\"A restricted agent for radio turns\") and rerun with --agent <id>,"
    echo "or rerun with --allow-exec-agent if a radio message may start a turn on an agent with shell access."
    echo "Nothing was changed."
    exit 1
  fi
else
  echo "WARNING: --allow-exec-agent: radio messages start turns on '$AGENT', which can run commands and write files."
fi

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
# last_value TEXT: the last line of a config value, without blanks and quotes (bash only, no pipes).
last_value() { local v="${1##*$'\n'}"; v="${v//[[:space:]]/}"; printf '%s' "${v//\"/}"; }
BIND="$(last_value "$BIND_RAW")"
PORT_RAW="$(openclaw config get gateway.port 2>/dev/null || true)"
PORT="$(last_value "$PORT_RAW")"
PORT="${PORT//[^0-9]/}"
PORT="${PORT:-18789}"

EXPOSED=""
is_loopback "$BIND" || EXPOSED="$EXPOSED gateway.bind=$BIND"

# Startup options in the gateway's user unit override the saved config (--bind, --port).
if ! EXEC="$(systemctl --user show openclaw-gateway -p ExecStart --value 2>/dev/null)" || [ -z "$EXEC" ]; then
  stop_unknown "Could not read the start command of the openclaw-gateway user unit, so its startup options (--bind, --port) cannot be checked."
fi
# unit_opt NAME: the value of the first --NAME VALUE or --NAME=VALUE in the unit's start command.
unit_opt() { local re="--$1[= ]+([^ ;]+)"; if [[ $EXEC =~ $re ]]; then printf '%s' "${BASH_REMATCH[1]}"; fi; }
UNIT_BIND="$(unit_opt bind)"
[ -z "$UNIT_BIND" ] || is_loopback "$UNIT_BIND" || EXPOSED="$EXPOSED unit:--bind=$UNIT_BIND"
UNIT_PORT="$(unit_opt port)"
UNIT_PORT="${UNIT_PORT//[^0-9]/}"
[ -z "$UNIT_PORT" ] || PORT="$UNIT_PORT"  # the port the gateway really uses: probed below and used for the hook URL

# What the running gateway really listens on, whatever set its address or port (config, startup
# options, environment): every listening TCP socket of the unit's main process.
command -v ss >/dev/null || stop_unknown "Cannot check which address the gateway listens on ('ss' from iproute2 is not installed)."
GW_PID="$(systemctl --user show openclaw-gateway -p MainPID --value 2>/dev/null || true)"
GW_PID="${GW_PID//[^0-9]/}"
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
PORT_FOUND=0
UNIQUE_PORTS=()
for p in $PORTS; do
  [ "$p" = "$PORT" ] && PORT_FOUND=1
  case " ${UNIQUE_PORTS[*]} " in *" $p "*) ;; *) UNIQUE_PORTS+=("$p") ;; esac
done
if [ "$PORT_FOUND" = 0 ]; then
  [ "${#UNIQUE_PORTS[@]}" = 1 ] || stop_unknown "The gateway listens on several ports (${UNIQUE_PORTS[*]}) and none is the configured one ($PORT), so the hook port is unclear."
  PORT="${UNIQUE_PORTS[0]}"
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

hooks_enabled() { local v; v="$(openclaw config get hooks.enabled 2>/dev/null || true)"; [ "$(last_value "$v")" = "true" ]; }
# Is the gateway environment file's token ours? Compared line by line in bash, so the token is
# never passed to another program and can't show up in process listings.
ours() {
  [ -s "$TOKEN_FILE" ] && [ -f "$ENV_FILE" ] || return 1
  local token line
  token="$(< "$TOKEN_FILE")"
  while IFS= read -r line || [ -n "$line" ]; do
    [ "$line" = "OPENCLAW_HOOKS_TOKEN=$token" ] && return 0
  done < "$ENV_FILE"
  return 1
}

RESTART_NEEDED=0
if hooks_enabled && ours; then
  echo "== OpenClaw hooks already set up by this script."
  # The hook may only start turns on the agent checked above; switching agents (e.g. from main to
  # mesh_reader) must update the gateway's allowlist too, or it would reject the notifications.
  WANT="[\"$AGENT\"]"
  HAVE="$(openclaw config get hooks.allowedAgentIds 2>/dev/null || true)"
  # Compare whole values with all whitespace removed (the CLI prints arrays as indented JSON).
  if [ "${HAVE//[[:space:]]/}" != "$WANT" ]; then
    openclaw config set hooks.allowedAgentIds "$WANT" --strict-json --dry-run
    openclaw config set hooks.allowedAgentIds "$WANT" --strict-json
    echo "Hook agent allowlist set to $WANT."
    RESTART_NEEDED=1
  fi
elif hooks_enabled; then
  echo "OpenClaw hooks are already enabled for something else. To avoid breaking that setup, this script stops here."
  echo "Point the bridge at your existing hook by hand: see 'Notify your agent' in the README: https://github.com/GrewingM/openclaw-skill-meshtastic-bridge#readme"
  exit 1
else
  echo "== hook token"
  umask 077
  python3 "$MESHCFG" new-token "$TOKEN_FILE"  # keeps an existing token
  chmod 600 "$TOKEN_FILE"
  export OPENCLAW_HOOKS_TOKEN="$(cat "$TOKEN_FILE")"
  if [ -f "$ENV_FILE" ]; then
    # Rewrite the file in place (same file, same permissions): every line except an old token
    # line, then the new token. printf is a bash builtin, so the token is in no process's argv.
    KEEP=()
    while IFS= read -r line || [ -n "$line" ]; do
      case "$line" in OPENCLAW_HOOKS_TOKEN=*) ;; *) KEEP+=("$line") ;; esac
    done < "$ENV_FILE"
    KEEP+=("OPENCLAW_HOOKS_TOKEN=$OPENCLAW_HOOKS_TOKEN")
    printf '%s\n' "${KEEP[@]}" > "$ENV_FILE"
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
if [ -n "$DCH$DTO" ]; then
  python3 "$MESHCFG" enable-notify "$DEST/config.json" "$AGENT" "$PORT" "$DCH" "$DTO"
else
  python3 "$MESHCFG" enable-notify "$DEST/config.json" "$AGENT" "$PORT"
fi
systemctl --user restart meshtastic-bridge.service
echo
if [ "$RESTART_NEEDED" = 1 ]; then
  echo "Last step: restart the gateway so it loads the token:  systemctl --user restart openclaw-gateway"
else
  echo "No gateway restart needed."
fi
echo "Test: send a private radio message to the bridge node, then:  tail -n 5 $DEST/data/notifylog.jsonl"