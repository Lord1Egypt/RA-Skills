#!/bin/bash
# Local test for the real wrapper; fake executables only, no install or engine.
set -euo pipefail

dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
script="$dir/../scripts/install-and-configure.sh"
tmp="$(mktemp -d)"
trap 'rm -f -- "$tmp/fake binary" "$tmp/trace" "$tmp/out" "$tmp/err" "$tmp/keep.yml"; rmdir -- "$tmp"' EXIT
TRACE="$tmp/trace"
export TRACE
FAKE_MODE=supported
export FAKE_MODE
fake="$tmp/fake binary"
cat > "$fake" <<'FAKE'
#!/bin/bash
set -euo pipefail
printf '%s\0' "$@" >> "$TRACE"
if [[ $# -eq 2 && "$1" == help && "$2" == setup ]]; then
  case "$FAKE_MODE" in
    supported|writer_failure) printf '%s\n' 'Rules-only setup contract: rules-only-v1' ;;
    crlf) printf '%s\r\n' 'Rules-only setup contract: rules-only-v1' ;;
    old) printf '%s\n' 'Legacy setup help (unsupported rules-only-v1)' ;;
    broken) exit 7 ;;
    *) exit 91 ;;
  esac
elif [[ $# -eq 6 && "$1" == setup && "$2" == --rules-only && "$3" == --config && "$5" == --preset ]]; then
  [[ "$FAKE_MODE" != writer_failure ]] || exit 8
  [[ "$FAKE_MODE" = supported || "$FAKE_MODE" = crlf ]] || exit 92
  exit 0
else
  exit 93
fi
FAKE
chmod u+x "$fake"
printf %s preserved > "$tmp/keep.yml"

checks=0
expect_count() {
  local expected="$1" arg
  shift
  local got=()
  while IFS= read -r -d '' arg; do got+=("$arg"); done < "$TRACE"
  [[ "${#got[@]}" -eq "$expected" ]] || { printf '%s\n' 'Unexpected wrapper subprocess arguments' >&2; exit 1; }
  local idx=0
  for arg in "$@"; do
    [[ "${got[$idx]}" == "$arg" ]] || { printf '%s\n' 'Wrapper changed an exact argument' >&2; exit 1; }
    idx=$((idx+1))
  done
  checks=$((checks+1))
}
reject() {
  : > "$TRACE"
  if bash "$script" "$@" > "$tmp/out" 2> "$tmp/err"; then
    printf '%s\n' 'Unsafe or unsupported options returned success' >&2
    exit 1
  fi
}
: > "$TRACE"
bash "$script" --help > "$tmp/out" 2> "$tmp/err"
expect_count 0
reject; expect_count 0
reject --binary "$fake" --config ./new.yaml --live; expect_count 0
reject --binary "$fake" --config ./new.yaml --version v0.4.37; expect_count 0
reject --binary "$fake" --config -o; expect_count 0
reject --binary "$fake" --config ./new.yaml --config ./different.yml; expect_count 0
reject --binary "$fake" --config ./new.yaml --api-key FAKE-NON-SECRET; expect_count 0
reject --binary "$fake" --config ./new.yaml --preset fake; expect_count 0
reject --binary ./not-an-absolute-binary --config ./new.yaml; expect_count 0

FAKE_MODE=old
reject --binary "$fake" --config ./new.yaml
expect_count 2 help setup
FAKE_MODE=broken
reject --binary "$fake" --config ./new.yaml
expect_count 2 help setup

FAKE_MODE=supported
: > "$TRACE"
first="$tmp/new - rules.yml"
second="$tmp/different.yml"
bash "$script" --binary "$fake" --config "$first" > "$tmp/out" 2> "$tmp/err"
expect_count 8 help setup setup --rules-only --config "$first" --preset safe

FAKE_MODE=crlf
: > "$TRACE"
bash "$script" --binary "$fake" --config "$second" --preset balanced > "$tmp/out" 2> "$tmp/err"
expect_count 8 help setup setup --rules-only --config "$second" --preset balanced

FAKE_MODE=writer_failure
reject --binary "$fake" --config "$second"
expect_count 8 help setup setup --rules-only --config "$second" --preset safe

[[ "$(cat "$tmp/keep.yml")" == preserved && ! -e "$first" && ! -e "$second" ]]
printf 'PASS: %d wrapper fixture cases; only fake subprocesses, no config writes\n' "$checks"
