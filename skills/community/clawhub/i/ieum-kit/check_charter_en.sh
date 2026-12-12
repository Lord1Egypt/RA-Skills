#!/usr/bin/env bash
# Charter check: compares the charter file's SHA-256 fingerprint with the one stamped at the start.
# Stamp once:  bash check_charter_en.sh --init CHARTER.md [proof-file]
# Check:       bash check_charter_en.sh CHARTER.md [proof-file]
# Proof file defaults to "<charter>.sha256". Exit codes: OK=0, CHANGED=1, MISSING=2
init=0
if [ "$1" = "--init" ]; then init=1; shift; fi
charter="$1"; proof="${2:-$1.sha256}"
if [ -z "$charter" ]; then echo "usage: bash check_charter_en.sh [--init] charter-file [proof-file]"; exit 2; fi
hash_lf() {
  if command -v sha256sum >/dev/null 2>&1; then tr -d '\r' < "$1" | sha256sum | cut -d' ' -f1
  else tr -d '\r' < "$1" | shasum -a 256 | cut -d' ' -f1; fi
}
if [ ! -f "$charter" ]; then echo "MISSING  charter file not found: $charter"; exit 2; fi
got=$(hash_lf "$charter")
if [ "$init" = 1 ]; then
  if [ -e "$proof" ]; then echo "REFUSED  fingerprint file already exists, not overwriting: $proof"; exit 3; fi
  printf 'sha256_lf: %s\n' "$got" > "$proof"
  echo "STAMPED  fingerprint stamped (${got:0:12}...) -> $proof"; exit 0
fi
if [ ! -f "$proof" ]; then echo "MISSING  fingerprint file not found: $proof  (run --init first)"; exit 2; fi
want=$(grep '^sha256_lf:' "$proof" | head -1 | sed 's/^sha256_lf:[[:space:]]*//' | tr -d '[:space:]')
if [ "$got" = "$want" ]; then echo "OK       charter unchanged (sha256 ${want:0:12}...)"; exit 0; fi
echo "CHANGED  charter has changed! now ${got:0:12}... / original ${want:0:12}..."
echo "         Tell the person you work with first. Change nothing."
exit 1
