#!/bin/sh
# scripts/wg.sh — run wg-skills, preferring an installed binary >= MIN, else pinned npx.
# Stamped by tooling/generate-manifests.mjs from release-meta.json (v1.2.0).
set -eu
MIN="1.0.0"
PIN="1.2.0"
PKG="@wundergraph/skills-cli"
export WG_SKILL="${WG_SKILL:-graphql-schema-and-federation}"

ver_ge() {
  awk -v a="$1" -v b="$2" 'BEGIN{
    split(a,x,"."); split(b,y,".");
    for(i=1;i<=3;i++){
      if(x[i]+0>y[i]+0) exit 0;
      if(x[i]+0<y[i]+0) exit 1;
    }
    exit 0;
  }'
}

probe_version() {
  "$1" version --json 2>/dev/null | grep -Eo '"version":"[0-9]+\.[0-9]+\.[0-9]+"' | head -n1 | grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' || true
}

# 1. Global PATH binary (skip untrusted repo-local ./bin to prevent CWD hijacking)
if command -v "wg-skills" >/dev/null 2>&1; then
  BIN="$(command -v "wg-skills")"
  V="$(probe_version "$BIN")"
  if [ -n "$V" ] && ver_ge "$V" "$MIN"; then exec "$BIN" "$@"; fi
  echo "wg-skills ${V:-unknown} is older than $MIN; falling back to pinned npx $PIN" >&2
fi

# 2. Project-installed node_modules/.bin
if [ -x "./node_modules/.bin/wg-skills" ]; then
  V="$(probe_version "./node_modules/.bin/wg-skills")"
  if [ -n "$V" ] && ver_ge "$V" "$MIN"; then exec "./node_modules/.bin/wg-skills" "$@"; fi
fi

# 3. Pinned npx with sandbox-writable cache
if command -v npx >/dev/null 2>&1; then
  export npm_config_cache="${npm_config_cache:-${TMPDIR:-/tmp}/wg-npm-cache}"
  exec npx -y "$PKG@$PIN" "$@"
fi

cat >&2 <<EOF
wg-skills >= $MIN not found and Node/npx is unavailable. Ask the user to install via:
  brew install wundergraph/tap/wg-skills
  npm install -D $PKG@$PIN
  https://github.com/wundergraph/skills/releases/tag/v$PIN
EOF
exit 127
