#!/bin/bash
# mr_search: search open MRs/PRs for keywords (step 4 of fix-dedupe).
# Usage: mr_search.sh <github|gitlab> <OWNER/REPO> <keyword[,keyword2,...]>
# Requires gh (github) or glab (gitlab) authenticated. Read-only queries.
set -u
HOST="${1:-}"; REPO="${2:-}"; KW="${3:-}"
if [ -z "$HOST" ] || [ -z "$REPO" ] || [ -z "$KW" ]; then
  echo "usage: mr_search.sh <github|gitlab> <OWNER/REPO> <keyword[,keyword...]>" >&2
  exit 2
fi
IFS=',' read -r -a KEYS <<< "$KW"
FOUND=0
if [ "$HOST" = "github" ]; then
  for k in "${KEYS[@]}"; do
    OUT=$(gh pr list --repo "$REPO" --state open --search "$k" --limit 20 2>&1) || { echo "gh error: $OUT" >&2; exit 2; }
    if [ -n "$OUT" ]; then
      FOUND=1
      echo "[github/$REPO] open PRs matching '$k':"
      echo "$OUT"
    fi
  done
elif [ "$HOST" = "gitlab" ]; then
  ENC=$(printf '%s' "$REPO" | sed 's|/|%2F|g')
  for k in "${KEYS[@]}"; do
    OUT=$(glab api "projects/$ENC/merge_requests?state=opened&search=$k&per_page=20" 2>/dev/null) || { echo "glab error on '$k'" >&2; continue; }
    COUNT=$(printf '%s' "$OUT" | python3 -c "import json,sys;d=json.load(sys.stdin);print(len(d))" 2>/dev/null || echo 0)
    if [ "$COUNT" != "0" ]; then
      FOUND=1
      echo "[gitlab/$REPO] $COUNT open MR(s) matching '$k':"
      printf '%s' "$OUT" | python3 -c "
import json,sys
for m in json.load(sys.stdin):
    print('  !%s  %s -> %s  (%s)' % (m.get('iid'), m.get('title','')[:70], m.get('target_branch',''), m.get('author',{}).get('username','')))
"
    fi
  done
else
  echo "host must be github or gitlab" >&2
  exit 2
fi
if [ "$FOUND" = "0" ]; then
  echo "OK: no open MR/PR matching the keywords."
  exit 0
fi
echo "VERDICT: matches found — check whether one already fixes the problem before writing your own."
exit 1
