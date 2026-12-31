#!/bin/bash
# ship_pr.sh — one command for the whole GitHub squash-PR flow, with the
# hygiene traps baked in:
#   * commit author hijack: many agent shells export GIT_AUTHOR_NAME/EMAIL
#     which silently override git config; this script refuses to ship commits
#     whose author differs from the repo's configured identity.
#   * PR body quoting: long/multilingual bodies passed via -b "..." break shell
#     parsing (heredoc nesting); this script only accepts --body-file.
#   * post-merge drift: after gh pr merge --delete-branch, the local clone must
#     go back to the base branch and fast-forward, otherwise later flows run on
#     a stale checkout.
#
# Usage:
#   ship_pr.sh <repo-path> <branch> <base> <title> <body-file> [--dry-run]
#
# Precondition: the branch already exists locally with the work committed.
# Exit codes: 0 = merged and cleaned up, 1 = refused (author/branch/state),
# 2 = usage or remote error.
set -euo pipefail

REPO="${1:?repo path}"; BRANCH="${2:?branch}"; BASE="${3:?base branch}"
TITLE="${4:?title}"; BODY_FILE="${5:?body file}"
DRYRUN=0
EXPECT_AUTHOR=""
for arg in "${@:6}"; do
  case "$arg" in
    --dry-run) DRYRUN=1 ;;
    --expect-author=*) EXPECT_AUTHOR="${arg#--expect-author=}" ;;
  esac
done

cd "$REPO"
CUR=$(git branch --show-current)
[ "$CUR" = "$BRANCH" ] || { echo "REFUSED: current branch is '$CUR', expected '$BRANCH' (commit your work on the branch first)."; exit 1; }
git diff --quiet && git diff --cached --quiet || { echo "REFUSED: uncommitted changes in working tree."; exit 1; }
[ -f "$BODY_FILE" ] || { echo "REFUSED: body file not found: $BODY_FILE"; exit 1; }

# per-repo convention file: .ship-author holds the expected "Name <email>" line
# precedence: --expect-author flag > .ship-author file > git config identity
if [ -z "$EXPECT_AUTHOR" ] && [ -f "$REPO/.ship-author" ]; then
  EXPECT_AUTHOR=$(head -n 1 "$REPO/.ship-author" | tr -d '\r\n')
fi

TIP_AN=$(git log -1 --format='%an'); TIP_AE=$(git log -1 --format='%ae')
TIP_ID="$TIP_AN <$TIP_AE>"
if [ -n "$EXPECT_AUTHOR" ]; then
  if [ "$TIP_ID" != "$EXPECT_AUTHOR" ]; then
    echo "REFUSED: branch tip author '$TIP_ID' differs from expected '$EXPECT_AUTHOR'."
    echo "  Shell env GIT_AUTHOR_NAME/GIT_AUTHOR_EMAIL probably hijacked the commit."
    echo "  Re-commit with: env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_COMMITTER_NAME -u GIT_COMMITTER_EMAIL git commit --amend --reset-author --no-edit"
    exit 1
  fi
else
  CFG_ID="$(git config user.name || true) <$(git config user.email || true)>"
  CFG_ID="${CFG_ID/' <>'/''}"
  if [ -n "$(git config user.name || true)" ] && [ "$TIP_ID" != "$CFG_ID" ]; then
    echo "REFUSED: branch tip author '$TIP_ID' differs from repo identity '$CFG_ID'."
    echo "  If this repo has an established convention different from git config, pass it explicitly: --expect-author="Name <email>""
    echo "  Otherwise re-commit with: env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_COMMITTER_NAME -u GIT_COMMITTER_EMAIL git commit --amend --reset-author --no-edit"
    exit 1
  fi
fi

REMOTE_URL=$(git remote get-url origin 2>/dev/null || true)
case "$REMOTE_URL" in
  *github.com*) : ;;
  *) echo "REFUSED: origin is not a github.com remote ('$REMOTE_URL'); this script only handles gh-based flows."; exit 1 ;;
esac

run() {
  if [ "$DRYRUN" = "1" ]; then echo "DRY: $*"; else echo "+ $*"; "$@"; fi
}

run git fetch --prune origin
run git push -u origin "$BRANCH"
run gh pr create --head "$BRANCH" --base "$BASE" --title "$TITLE" --body-file "$BODY_FILE"
run gh pr merge "$BRANCH" --squash --delete-branch
run git fetch --prune origin
run git checkout "$BASE"
run git pull --ff-only origin "$BASE"

echo "----"
git log --oneline -1
git branch --show-current
echo "VERDICT: shipped and cleaned up — back on '$BASE', branch '$BRANCH' merged via squash PR."
