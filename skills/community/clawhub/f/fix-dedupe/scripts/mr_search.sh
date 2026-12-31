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
  # --global: search all repos of the REPO owner (fix may live in another repo)
  if [ "${4:-}" = "--global" ]; then
    OWNER="${REPO%%/*}"
    FOUND=0
    for k in "${KEYS[@]}"; do
      OUT=$(gh search prs --owner "$OWNER" --state open "$k" --limit 20 --json repository,number,title,author 2>/dev/null | python3 -c "
import json,sys
try:
    d=json.load(sys.stdin)
except Exception:
    d=[]
for m in d:
    print('  %s#%s  %s  (%s)' % (m['repository']['nameWithOwner'], m['number'], m['title'][:70], (m.get('author') or {}).get('login','')))
") || { echo "gh search error on '$k'" >&2; continue; }
      if [ -n "$OUT" ]; then
        FOUND=1
        echo "[github/$OWNER] open PR(s) matching '$k':"
        echo "$OUT"
      fi
    done
    if [ "$FOUND" = "1" ]; then
      echo "VERDICT: matches listed above — check whether one already fixes the problem."
      exit 1
    fi
    echo "OK: no open MR/PR matching the keywords."
    exit 0
  fi
  for k in "${KEYS[@]}"; do
    OUT=$(gh pr list --repo "$REPO" --state open --search "$k" --limit 20 2>&1) || { echo "gh error: $OUT" >&2; exit 2; }
    if [ -n "$OUT" ]; then
      FOUND=1
      echo "[github/$REPO] open PRs matching '$k':"
      echo "$OUT"
    fi
  done
elif [ "$HOST" = "gitlab" ]; then
  # --global: search all projects visible to the token (fix may live in another repo)
  if [ "${4:-}" = "--global" ]; then
    FOUND=1
    for k in "${KEYS[@]}"; do
      OUT=$(glab api "merge_requests?scope=all&state=opened&search=$k&per_page=20" 2>/dev/null) || { echo "glab error on '$k'" >&2; continue; }
      echo "[gitlab/global] open MR(s) matching '$k':"
      printf '%s' "$OUT" | python3 -c "
import json,sys
for m in json.load(sys.stdin):
    full = m.get('references',{}).get('full') or ('%s!%s' % (m.get('project_id',''), m.get('iid','')))
    print('  %s  %s -> %s  (%s)' % (full, m.get('title','')[:60], m.get('target_branch',''), m.get('author',{}).get('username','')))
"
    done
    echo "VERDICT: matches listed above — check whether one already fixes the problem."
    exit 1
  fi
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
