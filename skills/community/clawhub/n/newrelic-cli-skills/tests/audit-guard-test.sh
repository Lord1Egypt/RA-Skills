#!/bin/bash
# Guard for the ClawHub security-audit findings (issue #25).
# Each check encodes one finding so a regression fails locally before publishing.
#
# Usage: tests/audit-guard-test.sh [check_name ...]
# With no arguments every check runs. Exit status is 0 only if all selected pass.

set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
cd "$REPO_ROOT"

GUARD="tests/audit-guard-test.sh"
EXPECTED_VERSION="1.0.17"

ALL_CHECKS="check_package_manifest check_no_sudo check_no_transmission_urls
check_description_scoped check_tool_scope_declared check_purpose_short
check_write_gate_section check_profile_writes_confined check_api_key_quoted
check_output_bounds check_macros_split check_no_vague_blockers
check_install_precision check_size_budgets check_version check_links"

REASON=""
fail() {
  REASON=$1
  return 1
}

# Tracked and untracked-but-not-ignored files that exist, one per line.
all_files() {
  git ls-files --cached --others --exclude-standard | while IFS= read -r f; do
    [ -f "$f" ] && printf '%s\n' "$f"
  done
}

# all_files minus anything with export-ignore set: the published package.
packaged_files() {
  all_files | while IFS= read -r f; do
    [ "$(git check-attr export-ignore -- "$f" | awk '{print $NF}')" = "set" ] ||
      printf '%s\n' "$f"
  done
}

# Everything outside docs/ except this guard (which names the forbidden strings).
source_files() { all_files | grep -v '^docs/' | grep -vx "$GUARD"; }
packaged_sources() { packaged_files | grep -vx "$GUARD"; }

# Text between the first two '---' lines of SKILL.md.
frontmatter() { awk 'NR==1{next} /^---$/{exit} {print}' SKILL.md; }

# Frontmatter folded onto one line with single spaces.
frontmatter_flat() { frontmatter | tr '\n' ' ' | tr -s ' '; }

# grep a pattern across a newline-separated file list on stdin; prints hits.
grep_files() {
  pattern=$1
  while IFS= read -r f; do
    grep -nE -- "$pattern" "$f" 2>/dev/null | sed "s|^|$f:|" || true
  done
}

first_hit() { printf '%s\n' "$1" | head -1 | cut -c1-160; }

check_package_manifest() {
  files=$(packaged_files)
  count=$(printf '%s\n' "$files" | grep -c . || true)
  [ "$count" -ge 15 ] || fail "only $count packaged files; export-ignore detection is broken" || return 1
  printf '%s\n' "$files" | grep -qx 'SKILL.md' || fail "SKILL.md is not in the package" || return 1
  if printf '%s\n' "$files" | grep -q '^docs/'; then fail "docs/ is in the package"; return 1; fi
  if printf '%s\n' "$files" | grep -qx 'README.md'; then fail "README.md is in the package"; return 1; fi
}

check_no_sudo() {
  hits=$(source_files | grep_files 'sudo')
  [ -z "$hits" ] || fail "$(first_hit "$hits")"
}

check_no_transmission_urls() {
  hits=$(packaged_sources | grep_files 'api\.github\.com|/releases/download/')
  [ -z "$hits" ] || fail "$(first_hit "$hits")"
}

check_description_scoped() {
  flat=$(frontmatter_flat)
  for want in \
    'Use only when the user explicitly names New Relic, NRQL, or the newrelic CLI,' \
    'continuing a New Relic task already under way in this conversation' \
    'Do not use for generic questions' \
    'NRQL' \
    'newrelic CLI'; do
    case "$flat" in
      *"$want"*) ;;
      *) fail "frontmatter lacks: $want"; return 1 ;;
    esac
  done
  case "$flat" in
    *'Use when user asks about'*) fail "frontmatter still has the unscoped trigger"; return 1 ;;
  esac
}

check_tool_scope_declared() {
  line=$(frontmatter | grep -E '^allowed-tools: ' || true)
  [ -n "$line" ] || fail "no top-level allowed-tools" || return 1
  case "$line" in
    *'Bash(newrelic nrql query:*)'*) ;;
    *) fail "allowed-tools does not name read-only newrelic commands"; return 1 ;;
  esac
  # A grant must never pre-approve writes: no blanket newrelic or scripts entry,
  # and no write verb in any entry.
  if printf '%s\n' "$line" | grep -qE 'Bash\(newrelic:|Bash\(scripts|create|update|delete|revoke|remove| add|default|diagnose|validate'; then
    fail "allowed-tools pre-approves a write or blanket command"; return 1
  fi
  # profile list accepts --show-keys/-s, which prints unmasked keys for every
  # stored profile, so its grant must be an exact invocation with no wildcard.
  case "$line" in
    *'Bash(newrelic profile list:'*) fail "profile list grant allows trailing flags such as --show-keys"; return 1 ;;
  esac
  case "$line" in
    *'Bash(newrelic profile list --format JSON)'*) ;;
    *) fail "allowed-tools lacks the exact masked profile inventory command"; return 1 ;;
  esac
  hits=$(packaged_sources | grep_files 'newrelic profile list.*(--show-keys| -s( |$))')
  [ -z "$hits" ] || fail "$(first_hit "$hits")" || return 1
  grep -qF 'Never pass `--show-keys`' diagnostics/SKILL.md ||
    fail "diagnostics/SKILL.md does not forbid --show-keys" || return 1
  grep -q 'pre-approves read-only commands only' SKILL.md ||
    fail "SKILL.md does not explain the allowed-tools scope"
}

check_purpose_short() {
  bytes=$(frontmatter | awk '/^    purpose: >/{on=1; next} /^    requires:/{on=0} on' | wc -c | tr -d ' ')
  [ "$bytes" -gt 0 ] || fail "purpose block not found" || return 1
  [ "$bytes" -le 900 ] || fail "purpose is $bytes bytes (limit 900)"
}

check_write_gate_section() {
  grep -qx '## Write operations' SKILL.md || fail "SKILL.md has no '## Write operations' heading" || return 1
  grep -q 'There is no automation or batch bypass\.' SKILL.md ||
    fail "SKILL.md lacks the no-bypass rule" || return 1
  grep -qE '^\| `profile delete` .*re-entering the API key' SKILL.md ||
    fail "profile delete is not marked as losing the stored key" || return 1
  grep -qE '^\| `usermanagement users delete`, `groups delete` .*\| No \|' SKILL.md ||
    fail "user and group deletion is not marked irreversible"
}

check_profile_writes_confined() {
  offenders=$(packaged_sources | while IFS= read -r f; do
    grep -qE 'newrelic profile (add|default|delete)' "$f" 2>/dev/null && printf '%s\n' "$f"
  done | grep -vx 'diagnostics/SKILL.md' || true)
  [ -z "$offenders" ] || fail "profile writes outside diagnostics/SKILL.md: $(printf '%s' "$offenders" | tr '\n' ' ')" || return 1
  grep -q 'Persistent configuration change' diagnostics/SKILL.md ||
    fail "diagnostics/SKILL.md lacks the persistent-change warning" || return 1
  grep -qF '[ -n "$PREVIOUS_DEFAULT" ]' diagnostics/SKILL.md ||
    fail "default restore is not guarded against an empty previous default" || return 1
  grep -q 'stop without deleting a profile' diagnostics/SKILL.md ||
    fail "diagnostics/SKILL.md lacks the stop rule for profile deletion"
}

check_api_key_quoted() {
  hits=$(source_files | grep_files '--(apiKey|accountId) \$')
  [ -z "$hits" ] || fail "$(first_hit "$hits")"
}

check_output_bounds() {
  f=aimonitoring/references/datasets.md
  grep -qx '## Output bounds' "$f" || fail "$f has no '## Output bounds' heading" || return 1
  grep -qF '.[:20]' "$f" || fail "$f lacks the bounded-sample example"
}

check_macros_split() {
  [ -f nrql/references/macros.md ] || fail "nrql/references/macros.md does not exist" || return 1
  grep -qF 'references/macros.md' nrql/SKILL.md || fail "nrql/SKILL.md does not link the macro reference" || return 1
  n=$(grep -ci 'macro' nrql/SKILL.md || true)
  [ "$n" -le 6 ] || fail "nrql/SKILL.md still has $n lines mentioning macros (limit 6)"
}

check_no_vague_blockers() {
  hits=$(packaged_sources | grep_files '[Bb]lockers')
  [ -z "$hits" ] || fail "$(first_hit "$hits")"
}

check_install_precision() {
  f=references/installation.md
  grep -qF 'tag `v<VERSION>`' "$f" || fail "$f does not pin the Scoop URL to the release tag" || return 1
  grep -q 'not a local test of Snap' "$f" || fail "$f lacks the Snap caveat"
}

check_size_budgets() {
  over=""
  while read -r file limit; do
    size=$(wc -c < "$file" | tr -d ' ')
    [ "$size" -le "$limit" ] || over="$over $file=$size>$limit"
  done <<'EOF'
SKILL.md 11300
references/installation.md 8000
aimonitoring/references/datasets.md 25500
VERSION 3000
EOF
  [ -z "$over" ] || fail "over budget:$over"
}

check_version() {
  [ "$(head -1 VERSION)" = "$EXPECTED_VERSION" ] || fail "VERSION line 1 is not $EXPECTED_VERSION" || return 1
  frontmatter | grep -qx "version: $EXPECTED_VERSION" || fail "frontmatter version is not $EXPECTED_VERSION"
}

# GitHub heading slugs of a Markdown file, one per line.
heading_slugs() {
  awk '/^```/{code=!code; next} !code && /^#+ /{sub(/^#+ +/, ""); print}' "$1" |
    tr '[:upper:]' '[:lower:]' |
    sed -e 's/[^a-z0-9 _-]//g' -e 's/ /-/g'
}

# Local Markdown link targets of a file (outside code fences), one per line.
link_targets() {
  awk '/^```/{code=!code; next} !code' "$1" |
    grep -oE '\]\([^)]+\)' |
    sed -e 's/^](//' -e 's/)$//' -e 's/ .*$//' |
    grep -vE '^(https?:|mailto:)' || true
}

check_links() {
  bad=""
  for f in $( { packaged_sources; echo README.md; all_files | grep '^docs/'; } | grep '\.md$' | sort -u ); do
    dir=$(dirname "$f")
    for target in $(link_targets "$f"); do
      path=${target%%#*}
      anchor=""
      case "$target" in *'#'*) anchor=${target#*#} ;; esac
      if [ -z "$path" ]; then
        resolved=$f
      else
        resolved=$(cd "$dir" 2>/dev/null && d=$(dirname "$path") && cd "$d" 2>/dev/null &&
          printf '%s/%s\n' "$(pwd)" "$(basename "$path")") || resolved=""
        resolved=${resolved#"$REPO_ROOT"/}
      fi
      if [ -z "$resolved" ] || [ ! -e "$resolved" ]; then
        bad="$bad $f->$target(missing)"; continue
      fi
      case "$f" in
        docs/*) ;;
        *) case "$resolved" in docs/*) bad="$bad $f->$target(links into docs/)"; continue ;; esac ;;
      esac
      if [ -n "$anchor" ] && [ -f "$resolved" ]; then
        heading_slugs "$resolved" | grep -qx -- "$anchor" || bad="$bad $f->$target(no such heading)"
      fi
    done
  done
  [ -z "$bad" ] || fail "broken links:$bad"
}

if [ "$#" -gt 0 ]; then
  SELECTED=$*
else
  SELECTED=$ALL_CHECKS
fi

if [ -z "$(all_files)" ]; then
  printf 'FAIL: no files found; run this guard from a git checkout\n'
  exit 1
fi

status=0
for check in $SELECTED; do
  case " $(echo $ALL_CHECKS) " in
    *" $check "*) ;;
    *) printf 'FAIL %s: unknown check\n' "$check"; status=1; continue ;;
  esac
  REASON=""
  if "$check"; then
    printf 'PASS %s\n' "$check"
  else
    printf 'FAIL %s: %s\n' "$check" "$REASON"
    status=1
  fi
done

exit "$status"
