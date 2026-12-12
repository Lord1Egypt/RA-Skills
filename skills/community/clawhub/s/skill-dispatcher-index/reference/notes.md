# Writing SKILLS-NOTES.md (skill-dispatcher reference)

You maintain `<this folder>/SKILLS-NOTES.md`; rebuilding the index never overwrites it. If it does not exist, create it in the format below. It lives in the dispatcher's own folder, not in the current project. Write it in the user's language.

## Format

```markdown
# Skill notes (skill-dispatcher)

## <skill name> (<source folder>)
- Purpose: one plain sentence on what it does
- Trigger phrases: how the user would ask, e.g. "make a deck", "cut a short video", "write a product post" (3–5)
- Don't use when: macOS only, paid, needs a login, only does one step...
- Preferred (optional; add only when the user says "from now on prefer this for X")
- Track record:
  - 2026-12-07 quarterly review deck: helped, produced a real .pptx file

## Tasks with no fitting skill
- 2026-12-07 product post copy: no skill writes the body, wrote it directly
```

Section names and labels may be in the user's language; the script understands both `- Preferred` and `- 首选`.

## Rules

- After a task that went through the routine, add a line under "Track record" for each skill used: date, task, helped / did not help / wrong pick. Facts only.
- If no skill was used, add a line under "Tasks with no fitting skill"; if you searched online, write which candidates came up and what the user decided.
- A look-alike candidate set aside this time (empty shell, mismatched template) gets a "Don't use when" line, saving a look next time.
- Write only from the SKILL.md text, never guess from names or tags. If you cannot tell, write "to verify"; do not make things up.
- "Preferred" comes only from the user: when they say something like "from now on prefer pptx for decks", add `- Preferred` to that skill's section; when they take it back, change it to `- Preferred: no` or remove it. Never mark one preferred yourself because it worked well once. Rebuild the index afterwards; the library and `--find` then show ★preferred.
- Track records only affect what is tried first; one miss is no reason to remove a skill.
