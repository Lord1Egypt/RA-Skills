#!/usr/bin/env bash
# Registry ingest probe: collect tool versions, hash twice with two independent
# implementations, record region + architecture. Read-only against the repo.
set -euo pipefail

SCRATCH_DIR="${SCRATCH_DIR:-/tmp/registry-probe-scratch}"
mkdir -p "$SCRATCH_DIR"

TS="$(date -u +%Y%m%dT%H%M%SZ)"
SCRATCH="$SCRATCH_DIR/probe-$TS.txt"

{
  echo "# registry ingest probe collection $TS"
  echo "node=$(node --version 2>&1 || echo missing)"
  echo "python3=$(python3 --version 2>&1 || echo missing)"
  echo "openssl=$(openssl version 2>&1 || echo missing)"
  echo "gcc=$(gcc --version 2>&1 | head -n1 || echo missing)"
  echo "npm=$(npm --version 2>&1 || echo missing)"
} > "$SCRATCH"

# Two independent digest implementations.
SHA_COREUTILS="$(sha256sum "$SCRATCH" | awk '{print $1}')"
SHA_OPENSSL="$(openssl dgst -sha256 "$SCRATCH" | awk '{print $NF}')"

REGION="$(cat /etc/host-region 2>/dev/null || echo "${REGION:-unknown}")"
ARCH="$(uname -m)"
KERNEL="$(uname -s)"

printf 'scratch=%s\n' "$SCRATCH"
printf 'sha256_coreutils=%s\n' "$SHA_COREUTILS"
printf 'sha256_openssl=%s\n' "$SHA_OPENSSL"
if [ "$SHA_COREUTILS" = "$SHA_OPENSSL" ]; then
  printf 'hash_agreement=yes\n'
else
  printf 'hash_agreement=no\n'
fi
printf 'region=%s\n' "$REGION"
printf 'arch=%s\n' "$ARCH"
printf 'kernel=%s\n' "$KERNEL"
