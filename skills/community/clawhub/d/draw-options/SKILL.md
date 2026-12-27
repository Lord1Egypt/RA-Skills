---
name: draw-options
description: >-
  Draws the options for a decision on a tldraw offline canvas - side-by-side
  option cards with what each includes, pros and cons, plus a comparison matrix
  when scoping a feature - saved to one task-named file in a single tidy folder.
  Use this skill whenever the user says "draw the options", "diagram the
  options", "pros and cons on a canvas", "compare these options visually",
  "sketch the approaches in tldraw", "draw options", or "/draw-options" -
  even if they don't name the skill. Not for editing an existing canvas in
  general, and not for stress-testing a design by interview (grill-with-docs).
---

# Draw Options

Draws a decision's options on the user's tldraw offline desktop app through `scripts/oc.mjs` (Node 20+, no packages). `<skill>` below is the directory holding this file. Command details, exit codes and the `matrix` and `tree` spec formats are in [references/protocol.md](references/protocol.md).

## Step 0 — preflight

Run `node <skill>/scripts/oc.mjs check` first. Its `state` decides the rest:

| `state` | Meaning | Do |
| --- | --- | --- |
| `ready` | App installed and answering | Continue |
| `not-running` | Installed, server not answering | Ask the user to open tldraw offline, then rerun `check` once |
| `not-installed` | App not found | Say so |

If it is still not `ready`, the canvas path ends: give the options as a Mermaid diagram or table in chat and report `Canvas: not run`. Don't write a `.tldraw` file yourself.

## Workflow

1. **Collect the options** from the conversation: 2 to 4, each with a name, `includes`, `pros` and `cons`, at most 12 items per list and 120 characters per item. Leave out a pro or con you don't know. Set `recommended` (an option's exact name) or the matrix `recommendation` only when the user stated or agreed to that preference, because the canvas shows it as the user's choice, not yours.
2. **Pick layouts:**

   | When | Layouts |
   | --- | --- |
   | Always | `columns` |
   | The user is scoping what a feature does, or 3+ criteria are shared by every option | add `matrix` |
   | Choosing one option opens a follow-up decision you can name (put it in that option's `then` list) | add `tree` |

3. **Open the file:** `node <skill>/scripts/oc.mjs open "<name>"`, and keep the returned `id`. The name is `<task#>-<short-desc>`, or `<yyyy-mm-dd>-<short-desc>` with no task number. Don't rename the file later.
4. **Draw:** write the spec as JSON in your scratch folder, then `node <skill>/scripts/oc.mjs draw <id> columns spec.json`, and the same for `matrix` and `tree`. Layouts stack downward on one page. The builders size cards to their text and fail rather than overlap, so don't place shapes by hand.
5. **Finish:** `node <skill>/scripts/oc.mjs finish <id>` saves, measures the file and takes a screenshot. Look at the screenshot before reporting.

`columns` spec:

```json
{"title": "Report export", "question": "How should users export a report?", "recommended": "Emailed",
 "options": [
  {"name": "One-click", "includes": ["Export button"], "pros": ["Fast to build"], "cons": ["Times out on big reports"]},
  {"name": "Emailed", "includes": ["Request dialog"], "pros": ["Handles big reports"], "cons": ["Needs a job queue"]}]}
```

When `draw` returns `ok: false`, read `message`. `bad-spec` lists what to fix; `layout lints remain` means shorten the longest label or cell. Fix exactly that and retry once. A failed draw is rolled back, so the retry doesn't duplicate anything. After a second failure, stop, report it, and answer in chat.

## Files

- Files live in `~/.claude/diagrams/` (`--dir` overrides), outside every repo so nothing gets committed.
- One file per task. `open` with the same name finds the existing file, reopening it if it was closed, and the next `draw` adds below. `exists-not-open` means the app did not open it within 15 seconds: ask the user to open that file, then stop.
- Draw only on a document you created or opened here; the user's other canvases stay untouched.
- Shapes and text only, no pasted images. Keep real names, record IDs, credentials and personal data off the canvas.
- If `finish` sets `sizeWarning`, tell the user.
- For cleanup, `node <skill>/scripts/oc.mjs list` shows age and size. Run `remove <file> --yes` only for a file the user named.

## Report

```
Draw options
- Canvas: run | not run (<reason>)
- File: <path> (<bytes> bytes)
- Layouts: columns[, matrix][, tree]
- Lints: <number from finish>
- Screenshot viewed: yes | no
- Recommended option: <name> | none
```

Fill every slot. A value you did not observe is `not run` or `no`, and `File` comes only from a successful `finish`. If no options are worth drawing, say so instead of padding.

Verified on Windows only. Elsewhere `check` looks in the usual app-data location.
