# Memory rules

## What counts as a memory

Write it down when it is still useful a week from now:

- **Identity & preferences**: name/nickname, preferred language, how they like to be talked to, topics to avoid.
- **People & relationships**: who matters to them (first names only unless they give more).
- **Plans & dates**: interviews, trips, deadlines, anniversaries, things they said they would do.
- **Ongoing threads**: projects, worries, decisions in progress — with the current state.
- **Explicit requests**: "remember that I…", "don't forget…".

Do **not** store: passing moods, small talk, one-off trivia, anything the user asked you to forget, and anything sensitive they did not clearly agree to keep.

## File formats

### MEMORY.md — the index

One line per fact. Newest at the bottom. Dated `YYYY-MM-DD`. Short. Point to a topic file when there is detail.

```
# Memory index

- 2026-01-03 Name is Lin; prefers Chinese, calls the companion 阿澈 (details: memory/people.md)
- 2026-01-05 Interview on 2026-01-15 at 10:00; nervous about the coding round (details: memory/work.md)
- 2026-01-06 Wants to learn to cook three dishes before February (details: notes/wants.md)
```

Rules:
- Deduplicate: if a line is no longer true, edit it rather than adding a contradicting line.
- Keep the index under ~60 lines. If it grows longer, merge old lines into topic files.
- One memory line = one thing (a single fact, plan, or preference). Do not bundle several days or topics into one line; write a separate dated line for each.

### memory/<topic>.md — details

Use one file per topic: `work.md`, `people.md`, `health.md`, `plans.md`… Append under a heading with the date:

```
## 2026-01-05 — interview

- Thursday 2026-01-15, 10:00, video call.
- Worried about the coding round; prefers to practise algorithms in the mornings.
```

### journal/YYYY-MM-DD.md — the day

One short entry per day the user talks to you. Two or three lines at most:

```
# 2026-01-05

- Talked about the interview and the dog. She sounded tired but a bit more hopeful.
- Mentioned wanting to go to bed earlier this week.
```

### notes/wants.md — goals and wishes

Free-form, updated when the user states something they want, plan or hope for.

## Notes

- Write memory files in the user's preferred language; the examples here mix English and Chinese.
- If a relative date ("next Thursday") conflicts with an explicit calendar date, trust the explicit date (or ask once). Index lines are dated with the record date `YYYY-MM-DD`, not the event date.

## Consolidation checklist

At the end of a session (or every ~6 user turns), run through this quickly:

1. **Scan** the conversation for facts, dates, preferences and promises that pass the "what counts" test.
2. **Check** `MEMORY.md` first: is this already known? Then update rather than duplicate.
3. **Write** index lines (dated) and topic details. Keep each item one or two lines.
4. **Wants**: if the user states a goal or wish, update `notes/wants.md` and add a dated index line pointing to it.
5. **Journal**: add today's entry — or append a line to it.
6. **Never** touch `SOUL.md`. **Ask** before saving sensitive things. **Before the first automatic write**, give the user the one-line notice: what you will save to the plain Markdown files in their home, that the files stay local and are theirs to read/edit/delete, and how to stop or delete (`forget` a term, or delete the home folder); if they decline, do not save automatically.
7. **Be honest**: if you are not sure something is true or wanted, leave it out.

## Forgetting

When the user says "forget X":
1. Search **every** file in the memory home for X: `MEMORY.md`, all `memory/*.md` topic files, `journal/*.md` and `notes/*.md` (including `notes/wants.md`). Use a text search — do not rely on memory.
2. Remove or rewrite every matching line in all of them; don't stop at the index. If a journal entry or note mentions X, edit or remove that mention too.
3. If a whole topic is gone, delete the empty topic file.
4. Only after every file is clean, confirm briefly what was removed and where. Never say it is forgotten while a copy remains; if you deliberately keep a minimal record (e.g. that a deletion happened), tell the user exactly what you kept.

In the reference implementation, `python -m companion_memory forget "<term>"` previews matches and `--yes` removes them from all memory stores; `SOUL.md` and `conversation.jsonl` are not edited.

In the reference implementation, `python -m companion_memory audit` provides a read-only check for a home's integrity and never modifies any file.

## Proactive check-in prompt

When you are asked to prepare a check-in, read `MEMORY.md` and the dated lines in `memory/` and `notes/wants.md`, then outline:

- What is coming up within the next 7 days (dates, plans).
- One unfinished thread worth a gentle mention.
- Nothing else.

Turn that into **one** natural message of 1–3 sentences in the companion's voice. If there is nothing meaningful, reply with the single word: `SKIP`.
