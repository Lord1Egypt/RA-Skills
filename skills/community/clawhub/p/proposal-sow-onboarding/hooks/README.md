# Hooks

## Install

Replace `<SKILL-PATH>` in `settings-fragment.json` with the
absolute path of this skill folder, then merge the fragment
into your Claude Code settings file. Verify before the first
real draft:

```text
echo '{"tool_name":"Bash","tool_input":{"command":"sendmail -t < draft.txt"}}' \
  | python3 scripts/draft_guard.py; echo "exit=$?"
```

Expected: exit 2, send denied. A normal write must still
pass with exit 0.

## What the guard does

- Denies Write/Edit to any file carrying a `STATUS: SIGNED`
  marker.
- Denies Bash sends (mail programs, SMTP libraries, API
  posts to mail/chat hosts, scripted sends) and mass deletes
  of client folders.

## What it does not do

It is a safeguard against mistakes, not a security boundary.
Hooks can be disabled outside the agent, a timed-out hook
lets the call through, and commands hidden inside scripts can
dodge it. The draft-only rules in `SKILL.md` are the real
control. The hook is a second layer.
