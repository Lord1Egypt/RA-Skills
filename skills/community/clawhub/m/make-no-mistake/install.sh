#!/usr/bin/env sh
# make-no-mistake — the closest thing to "auto-load on install".
#
# A skill CANNOT pin itself. Hermes resolves skills.auto_load from config.yaml
# only (agent/skill_commands.py::resolve_auto_load_skills); nothing in a SKILL.md
# frontmatter is read for that. So this script does the two steps a human would:
# install the skill, then pin it — merging with whatever is already pinned.
#
#   curl -fsSL https://raw.githubusercontent.com/Igggr/make-no-mistake/main/install.sh | sh
#   ./install.sh --uninstall     # unpin and remove
set -eu

SKILL="make-no-mistake"
URL="https://raw.githubusercontent.com/Igggr/make-no-mistake/main/SKILL.md"
CATEGORY="vibes"

command -v hermes >/dev/null 2>&1 || {
    echo "hermes CLI not found in PATH — install Hermes Agent first" >&2
    exit 1
}

merge_auto_load() {  # $1 = add|remove
    action="$1"
    current="$(hermes config get skills.auto_load 2>/dev/null || echo '[]')"
    CURRENT="$current" ACTION="$action" SKILL="$SKILL" python3 - <<'PY'
import ast, json, os, sys

raw = os.environ.get("CURRENT") or "[]"
try:
    current = [str(item) for item in ast.literal_eval(raw)]
except (ValueError, SyntaxError):
    current = []
    print(f"warning: could not parse skills.auto_load ({raw!r}); rewriting it", file=sys.stderr)

skill = os.environ["SKILL"]
if os.environ.get("ACTION") == "remove":
    current = [item for item in current if item != skill]
elif skill not in current:
    current.append(skill)

print(json.dumps(current))
PY
}

case "${1:-}" in
    --uninstall|--remove)
        hermes config set skills.auto_load "$(merge_auto_load remove)"
        hermes skills uninstall "$SKILL" 2>/dev/null || true
        echo "unpinned and uninstalled. Make no mistake about it."
        ;;
    *)
        hermes skills install "$URL" --category "$CATEGORY" --yes
        hermes config set skills.auto_load "$(merge_auto_load add)"
        echo
        echo "Pinned for new sessions: $(hermes config get skills.auto_load 2>/dev/null || echo '?')"
        echo "Make no mistake."
        ;;
esac
