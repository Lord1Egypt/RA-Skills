#!/bin/bash
# A compatibility wrapper for an already installed, verified 1-SEC binary.
set -euo pipefail

BIN=""
CONFIG=""
PRESET=""

usage() {
  printf '%s\n' \
    'Usage: install-and-configure.sh --binary /absolute/path/to/1sec --config ./new.yaml [--preset safe]' \
    'Use a previously verified binary that declares rules-only-v1 in its setup help.' \
    'Creates only a new dry-run config. Does not install, start, run diagnostics or change an existing config.'
}
fail() { printf '%s\n' "$1" >&2; exit 1; }

if [[ $# -eq 1 && ( "$1" == --help || "$1" == -h ) ]]; then
  usage
  exit 0
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --live|--live=*) fail 'Live setup is not supported. Review a new dry-run config first.' ;;
    --version|--version=*) fail 'Install and verify the release separately; pass its absolute binary path.' ;;
    --binary|--config|--preset)
      [[ $# -ge 2 && -n "$2" && "$2" != -* ]] || fail 'Expected a value for a setup option.'
      case "$1" in
        --binary)
          [[ -z "$BIN" ]] || fail 'Choose only one --binary.'
          BIN="$2" ;;
        --config)
          [[ -z "$CONFIG" ]] || fail 'Choose only one --config.'
          CONFIG="$2" ;;
        --preset)
          [[ -z "$PRESET" ]] || fail 'Choose only one --preset.'
          PRESET="$2" ;;
      esac
      shift 2 ;;
    *) fail 'Unknown setup option. See --help.' ;;
  esac
done

[[ "$BIN" = /* && "$BIN" != //* && -f "$BIN" && -x "$BIN" ]] ||
  fail 'Pass an absolute local path to the installed, verified executable.'
[[ -n "$CONFIG" ]] || fail 'Choose an unused --config path.'
PRESET="${PRESET:-safe}"
case "$PRESET" in
  lax|safe|balanced|strict|vps-agent) ;;
  *) fail 'Choose a supported dry-run preset.' ;;
esac

# Old versions implement static help, but are not allowed to run setup via
# this wrapper. Check the exact capability line, not the version or a hint.
setup_help=$("$BIN" help setup 2>/dev/null) || fail 'Could not read setup help from the verified executable.'
capability='Rules-only setup contract: rules-only-v1'
supported=false
while IFS= read -r line; do
  if [[ "$line" == "$capability" || "$line" == "$capability"$'\r' ]]; then
    supported=true
    break
  fi
done <<< "$setup_help"
[[ "$supported" == true ]] || fail 'This binary does not support the safe rules-only setup contract. See 1-sec.dev/docs.'
exec -- "$BIN" setup --rules-only --config "$CONFIG" --preset "$PRESET"
