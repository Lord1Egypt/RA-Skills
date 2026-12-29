#!/usr/bin/env bash
# Starts, stops or checks the 3D memory map on this machine (127.0.0.1 only).
#   memory-map.sh start [namespace[,namespace...]]   your Supermemory memory (needs SUPERMEMORY_API_KEY)
#   memory-map.sh sample                             made-up sample data, no key
#   memory-map.sh status | stop
set -euo pipefail

VERSION="v0.1.1"   # the release of the viewer this skill uses
REPO="https://github.com/macman321/memory-graph-3d.git"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CACHE="${MEMORY_MAP_HOME:-$HOME/.cache/memory-graph-3d}"
RUN="$CACHE/run"
PIDFILE="$RUN/server.pid"
URLFILE="$RUN/url"
LOG="$RUN/server.log"

say() { printf '%s\n' "$*"; }
fail() { printf '%s\n' "$*" >&2; exit 1; }

# Remove a half-downloaded "<app>.tmp" folder. Refuses anything that is not inside the cache folder.
remove_tmp() {
  local target="${1:-}.tmp"
  [ -n "${1:-}" ] && [ -n "${CACHE:-}" ] || fail "Refusing to remove: the app folder or the cache folder is empty."
  case "$target" in
    *..*) fail "Refusing to remove $target: the path contains '..'." ;;
    "$CACHE"/?*) ;;
    *) fail "Refusing to remove $target: it is not inside $CACHE." ;;
  esac
  rm -rf "$target"
}

running() { [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }

stop() {
  if running; then
    kill "$(cat "$PIDFILE")" 2>/dev/null || true
    say "Memory map stopped."
  else
    say "Memory map was not running."
  fi
  rm -f "$PIDFILE" "$URLFILE"
}

app_dir() {
  # Installed from the project's own repository: the viewer is right here.
  if [ -f "$HERE/../demo/server.mjs" ] && [ -f "$HERE/../dist/memory-graph-3d.js" ]; then
    (cd "$HERE/.." && pwd)
    return
  fi
  local app="$CACHE/app-$VERSION"
  if [ ! -f "$app/demo/server.mjs" ]; then
    command -v git >/dev/null || fail "git is needed to download the viewer. Install git and try again."
    mkdir -p "$CACHE"
    remove_tmp "$app"
    git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$VERSION" "$REPO" "$app.tmp" >&2 \
      || fail "Could not download the viewer from $REPO. Check the internet connection and try again."
    mv "$app.tmp" "$app"
  fi
  say "$app"
}

start() {
  local mode="$1" namespaces="${2:-}"
  command -v node >/dev/null || fail "Node.js is needed. Install Node.js 18 or newer and try again."
  node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 18 ? 0 : 1)' \
    || fail "Node.js 18 or newer is needed. This machine has $(node -v)."

  local key=""
  if [ "$mode" = live ]; then
    key="${SUPERMEMORY_API_KEY:-${SUPERMEMORY_OPENCLAW_API_KEY:-}}"
    [ -n "$key" ] || fail "No Supermemory key found. Set SUPERMEMORY_API_KEY (or skills.entries.memory-graph-3d.apiKey in openclaw.json) and try again. To see sample data instead: memory-map.sh sample"
    if [ -z "$namespaces" ]; then
      namespaces="openclaw_$(hostname | tr -c 'A-Za-z0-9\n' '_')"
      say "No namespaces given: trying $namespaces (the OpenClaw Supermemory plugin's usual name for this machine)."
    fi
    printf '%s' "$namespaces" | grep -Eq '^[A-Za-z0-9_:-]{1,100}(,[A-Za-z0-9_:-]{1,100})*$' \
      || fail "Namespaces may only contain letters, digits, _ : and -, separated by commas."
  fi

  local app
  app="$(app_dir)"
  running && stop >/dev/null
  mkdir -p "$RUN"
  chmod 700 "$RUN"

  # First free port from 4173 up.
  local port
  port="$(node -e '
    const net = require("net");
    const tryPort = (p) => p > 4193 ? (console.log(""), 0) : net.createServer().once("error", () => tryPort(p + 1))
      .once("listening", function () { this.close(() => console.log(p)); }).listen(p, "127.0.0.1");
    tryPort(4173);')"
  [ -n "$port" ] || fail "No free port between 4173 and 4193. Stop another program using them and try again."

  # The key is handed over in the environment only: never on the command line, never written to disk.
  (
    cd "$app"
    if [ "$mode" = live ]; then
      export SUPERMEMORY_API_KEY="$key" SUPERMEMORY_NAMESPACES="$namespaces"
    else
      unset SUPERMEMORY_API_KEY SUPERMEMORY_NAMESPACES
      # A sample run must not pick up a key from a .env file in a development checkout.
      export SUPERMEMORY_NAMESPACES=""
    fi
    PORT="$port" nohup node demo/server.mjs >"$LOG" 2>&1 &
    echo $! >"$PIDFILE"
  )

  local url="http://localhost:$port/?theme=dark"
  [ "$mode" = live ] || url="$url&size=agents"
  local i
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
    if node -e 'fetch(process.argv[1]).then((r) => process.exit(r.ok ? 0 : 1), () => process.exit(1))' "http://127.0.0.1:$port/api/mode" 2>/dev/null; then
      printf '%s' "$url" >"$URLFILE"
      if [ "$mode" = live ]; then
        say "Memory map is running on your own memory: $url"
        say "Showing: $namespaces. A large memory can take up to a minute to load the first time."
      else
        say "Memory map is running on sample data: $url"
      fi
      say "It is only reachable from this machine. Stop it with: memory-map.sh stop"
      return
    fi
    running || break
    sleep 0.3
  done
  rm -f "$PIDFILE"
  fail "The memory map did not start. Details are in $LOG"
}

case "${1:-}" in
  start) start live "${2:-}" ;;
  sample) start sample ;;
  stop) stop ;;
  status)
    if running; then say "Memory map is running: $(cat "$URLFILE" 2>/dev/null || echo "address unknown")"; else say "Memory map is not running."; fi ;;
  *) fail "Usage: memory-map.sh start [namespaces] | sample | status | stop" ;;
esac
