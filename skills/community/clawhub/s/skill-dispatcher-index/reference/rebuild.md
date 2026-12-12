# Rebuilding the index (skill-dispatcher reference)

Read this when the user says "rebuild the skills index" (重建技能索引), just installed or removed skills, `--check` reports a stale index, the index is over a week old, or `<this folder>` has no `SKILLS-INDEX.md` yet.

## Steps

1. Run (try `python3`, then `python`; on Windows `py` also works):
   ```bash
   python3 <this folder>/scripts/index_skills.py --write-index
   ```
   The script rewrites `SKILLS-INDEX.md` and `SKILLS-LIBRARY.html` and prints which skills were added, removed or changed.
   It also reads local Claude Code, Codex and Antigravity session logs to count how many sessions used each skill (counts and dates only, no conversation content). Add `--no-usage` if the user does not want that.
2. Tell the user in a sentence or two: how many skills, which were added and removed; and that they can double-click `SKILLS-LIBRARY.html` to browse all their skills (always mention it on the first build).
   If the script reported folders without a SKILL.md or broken links, tell the user those skills may be badly installed or have dead links, and cannot be used now.
3. Fill in notes (only what is needed, not all at once): for added or changed skills whose description says "read the body", is marked *body*, or is too vague to tell what it does, `--peek` or read its SKILL.md and write a plain one-line purpose in `SKILLS-NOTES.md` (format in `reference/notes.md`). Clear descriptions need nothing.
4. For removed skills, mark their section in `SKILLS-NOTES.md` as "(uninstalled)" instead of deleting it; the user may reinstall.

## Which folders are scanned

Without folder arguments, the script scans each tool's standard skills folder: `~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills`, `~/.gemini/skills`, `~/.gemini/config/skills`, `~/.cursor/skills`, `~/.trae/skills`, `~/.openclaw/skills`, `~/.doubao/skills`, the places `CLAUDE_CONFIG_DIR` and `CODEX_HOME` point to, plus custom folders scanned last time.

If the user keeps skills elsewhere, pass the folder; later rebuilds keep it:
```bash
python3 <this folder>/scripts/index_skills.py --write-index D:/my-skills
```

`python3 <this folder>/scripts/index_skills.py --check` only checks whether the index is stale (exit code 1 if so). Run it when unsure.

## Files

All in `<this folder>` (where the dispatcher's own SKILL.md lives):

| File | Written by | Contents |
| --- | --- | --- |
| `SKILLS-INDEX.md` | the script, **never edit by hand** | Every skill's name, source, description, keywords, use count and path. Do not read it whole; use `--find` |
| `SKILLS-LIBRARY.html` | the script | The skill library page for the user |
| `SKILLS-NOTES.md` | you | Plain-language purposes, preferred marks, track records; never overwritten by a rebuild |
| `.skills-inventory.json` | the script | Machine-readable list read by `--find`, `--peek` and `--check` |

## Without Python

You would have to scan by hand: list the folders in the standard places above, find each `SKILL.md`, read its `name` and `description`, and write the table in the `SKILLS-INDEX.md` format. It is much slower and costs context; suggest the user install Python 3.
