#!/usr/bin/env bash
# Runs demo-recorder for an agent: records a demo video and GIF of a web page from a script of steps.
#   demo-recorder.sh doctor                   what is installed and what is missing (changes nothing)
#   demo-recorder.sh install                  download the tool, its packages and the Chromium it records with
#   demo-recorder.sh where                    print the folder the tool is in (its examples are in examples/)
#   demo-recorder.sh init [file]              write a commented starter script (default: demo.yaml)
#   demo-recorder.sh check <script> [opts]    check the script, then run its steps without recording
#   demo-recorder.sh record <script> [opts]   record the script and write the video files
set -euo pipefail

# The commit of demo-recorder this skill uses. The project has no release tags yet:
# bump this to the release commit (or switch to a tag) on every release.
COMMIT="ef65d6a59bdb10f622175f8c0c8e6dd7c42eb52c"
REPO="https://github.com/macman321/demo-recorder.git"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CACHE="${DEMO_RECORDER_HOME:-$HOME/.cache/demo-recorder}"
ME="demo-recorder.sh"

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

# Where the tool is (or will be). Prints a path; downloads nothing.
app_dir() {
  # Installed from the project's own repository (scripts/ at its root, or openclaw-skill/scripts/
  # in a checkout): the tool is right here.
  local root
  for root in "$HERE/.." "$HERE/../.."; do
    if [ -f "$root/bin/demo-recorder.js" ] && [ -f "$root/package.json" ]; then
      (cd "$root" && pwd)
      return
    fi
  done
  say "$CACHE/app-${COMMIT:0:12}"
}

node_ok() {
  command -v node >/dev/null 2>&1 \
    && node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' 2>/dev/null
}

need_node() {
  command -v node >/dev/null 2>&1 || fail "Node.js is needed. Install Node.js 20 or newer (https://nodejs.org) and try again."
  node_ok || fail "Node.js 20 or newer is needed. This machine has $(node -v). Install a newer one and try again."
}

tool_ready() {
  local app="$1"
  [ -f "$app/bin/demo-recorder.js" ] && [ -d "$app/node_modules/playwright" ] && [ -d "$app/node_modules/yaml" ]
}

chromium_ready() {
  local app="$1"
  (cd "$app" && node --input-type=module -e '
    import { chromium } from "playwright";
    import { existsSync } from "node:fs";
    process.exit(existsSync(chromium.executablePath()) ? 0 : 1);' >/dev/null 2>&1)
}

# Prints the ffmpeg that will be used, or returns 1.
ffmpeg_path() {
  if [ -n "${DEMO_RECORDER_FFMPEG:-}" ]; then
    [ -x "$DEMO_RECORDER_FFMPEG" ] && say "$DEMO_RECORDER_FFMPEG" && return 0
    return 1
  fi
  command -v ffmpeg 2>/dev/null
}

FFMPEG_FIX="Install it (macOS: brew install ffmpeg; Debian/Ubuntu: sudo apt-get install -y ffmpeg), or set DEMO_RECORDER_FFMPEG to an ffmpeg binary."

doctor() {
  local app missing=0
  app="$(app_dir)"
  if node_ok; then
    say "ok       Node.js $(node -v)"
  else
    say "MISSING  Node.js 20 or newer. Fix: install it from https://nodejs.org"
    missing=1
  fi
  if ffmpeg_path >/dev/null; then
    say "ok       ffmpeg ($(ffmpeg_path))"
  else
    say "MISSING  ffmpeg. Fix: $FFMPEG_FIX"
    missing=1
  fi
  if tool_ready "$app"; then
    say "ok       demo-recorder ($app)"
    if node_ok && chromium_ready "$app"; then
      say "ok       Chromium for Playwright"
    else
      say "MISSING  Chromium for Playwright. Fix: $ME install"
      missing=1
    fi
  else
    say "MISSING  demo-recorder and its packages. Fix: $ME install"
    say "MISSING  Chromium for Playwright. Fix: $ME install"
    missing=1
  fi
  if [ "$missing" = 0 ]; then
    say "Ready to record."
  else
    say "Not ready yet: fix the lines marked MISSING, then run $ME doctor again."
    return 1
  fi
}

install() {
  need_node
  command -v npm >/dev/null 2>&1 || fail "npm is needed (it comes with Node.js). Install Node.js 20 or newer and try again."
  local app
  app="$(app_dir)"
  if [ ! -f "$app/bin/demo-recorder.js" ]; then
    command -v git >/dev/null 2>&1 || fail "git is needed to download demo-recorder. Install git and try again."
    mkdir -p "$CACHE"
    remove_tmp "$app"
    say "Downloading demo-recorder ($COMMIT) into $app"
    {
      git init --quiet "$app.tmp" \
        && git -C "$app.tmp" fetch --quiet --depth 1 "$REPO" "$COMMIT" \
        && git -C "$app.tmp" -c advice.detachedHead=false checkout --quiet FETCH_HEAD
    } >&2 || { remove_tmp "$app"; fail "Could not download demo-recorder from $REPO. Check the internet connection and try again."; }
    mv "$app.tmp" "$app"
  fi
  if ! tool_ready "$app"; then
    say "Installing its two packages (playwright, yaml). No install scripts are run."
    (cd "$app" && npm ci --ignore-scripts --no-audit --no-fund >&2) \
      || fail "npm could not install the packages in $app. Check the internet connection and try again."
  fi
  if ! chromium_ready "$app"; then
    say "Downloading the Chromium that Playwright records with (once; about 600 MB on disk on a Mac)."
    (cd "$app" && npx --no-install playwright install chromium >&2) \
      || fail "Could not download Chromium. Check the internet connection and try again. On Linux you may need: (cd \"$app\" && npx playwright install --with-deps chromium)"
  fi
  say "demo-recorder is installed in $app"
  ffmpeg_path >/dev/null || say "Still missing: ffmpeg. $FFMPEG_FIX"
}

run_tool() {
  local command="$1"
  need_node
  local app
  app="$(app_dir)"
  tool_ready "$app" || fail "demo-recorder is not installed yet. Run: $ME install"
  local arg validate_only=0
  for arg in "$@"; do
    [ "$arg" = "--no-run" ] && validate_only=1
  done
  if [ "$command" != init ] && [ "$validate_only" = 0 ]; then
    chromium_ready "$app" || fail "Chromium for Playwright is not installed yet. Run: $ME install"
    if [ "$command" = record ]; then
      ffmpeg_path >/dev/null || fail "ffmpeg was not found. $FFMPEG_FIX"
    fi
  fi
  exec node "$app/bin/demo-recorder.js" "$@"
}

case "${1:-}" in
  doctor) doctor ;;
  install) install ;;
  where) app_dir ;;
  init | check | record) run_tool "$@" ;;
  *) fail "Usage: $ME doctor | install | where | init [file] | check <script> [options] | record <script> [options]" ;;
esac
