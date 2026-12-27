---
name: session-closer
version: 1.3.2
description: "Structured end-of-session protocol for OpenClaw agents. Produces a complete, consistent journal entry at session close — summary, full file surface (read/written/external APIs), one self-caught failure delta, one behavioral fingerprint. Also runs pattern-update for any tracked behavioral patterns that fired this session. Runs only when the user explicitly asks: 'log this,' 'log the session,' 'close out,' or 'write the journal.' Writes a local journal file, appending to today's file instead of overwriting it; creating the journal folder, writing the entry, running the optional scripts, git commit or push, and outside notifications each need the user's confirmation. No network calls, credentials, or schedules of its own."
homepage: https://github.com/highnoonoffice/hno-skills
source: https://github.com/highnoonoffice/hno-skills/tree/main/session-closer
config:
  - $OPENCLAW_WORKSPACE/memory/journal/YYYY-MM-DD.md — daily journal entry. Written manually by default; see Step 2.
  - $OPENCLAW_WORKSPACE/scripts/journal-writer.js — optional. Writes the journal entry from CLI flags if present. The skill works fully without it.
  - $OPENCLAW_WORKSPACE/scripts/pattern-update.js — optional. Updates tracked behavioral pattern scores if present. The skill works fully without it.
binaries: []
license: MIT-0
metadata:
  openclaw:
    envVars:
      - name: OPENCLAW_WORKSPACE
        description: Workspace root used to locate memory/journal/ and the optional scripts. If unset, use the current workspace root.
        required: false
---

# session-closer

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the session-closer skill (ClawHub: highnoonoffice/skills/session-closer) to close out this session with a complete journal entry.

1. Find the skill. If it is installed, open its folder (usually skills/session-closer/ or ~/.openclaw/skills/session-closer/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/session-closer so I can install it.
2. Read SKILL.md first, including "Hard Rules". Open references/journal-format.md for the full journal format, and references/pattern-keys.md only if my workspace tracks behavioral patterns.
3. Walk me through the close one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check things read-only first: where my journal lives (memory/journal/ or my workspace's equivalent), whether today's journal file already exists and what it contains, whether the optional scripts/journal-writer.js or scripts/pattern-update.js exist (the skill works without them), and the full list of files read, files written, and external calls from this session.
5. Before writing or appending to the journal, running either optional script, creating the journal folder, committing, pushing, or sending a close summary anywhere, show me exactly what will be written or sent and wait for my explicit yes. Never overwrite an existing journal entry; append a new dated section instead. Never copy secret values into the journal or a summary. A yes for one step is not a yes for the next.
6. When you finish, give me a short receipt: the journal file path and what was added, the summary, delta, and fingerprint, any pattern scores updated, whether anything was committed, pushed, or sent, and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop each time the user asks to log or close a session.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Log this session before I start a new one."
   - "Write today's journal entry and update my tracked patterns."
   - "Close out, then commit the journal if I approve."
2. **Inspect the existing setup, read-only.** Find the journal folder and check whether today's file already exists; if it does, read it so the new entry is appended, not written over it. Check whether the optional journal-writer or pattern-update scripts exist, and say plainly if they do not (write the journal by hand instead). Gather the full file surface: files read, files written, and external calls.
3. **Propose a short plan in plain language.** Show the draft journal entry (summary, fingerprint, delta, files accessed, what shipped, decisions made, open threads), say whether it will be a new file or an appended section, and say whether pattern-update, git sync, or a close summary applies.
4. **Confirm before any write, overwrite, commit, push, or send.** Get an explicit yes before creating the journal folder or file, writing or appending the entry, running an optional script for the first time, committing, pushing, or sending a close summary. Each of these needs its own yes.
5. **Execute and report a receipt.** Write only what was approved, then report the journal path, what was added, any pattern updates, and anything committed, pushed, or sent, for example "Appended today's entry to memory/journal/2026-12-22.md. Pattern scores updated for 2 keys. Nothing committed or sent."

Forces a complete, consistent session close. No skipping fields. No half-baked logs.

## When to Run

Only when the user explicitly asks:

- User says: "log this," "log the session," "close out," or "write the journal"
- User asks to close the session before a `/new` reset

Never start the close sequence on your own.

## Close Sequence (run in order)

### 1. Gather the full file surface

Before writing anything, collect:
- **Files Read** — every file opened this session, including startup files
- **Files Written/Edited** — every file created or modified
- **External APIs** — every external call fired (GitHub, CMS APIs, image/model APIs,
  messaging platforms, anything that left the session)

Do not sample. All of them.

Redaction: list credential, key, and token files by name only. Never copy their
contents, or any secret value, into the journal or the close summary.

### 2. Write the journal entry

**Manual write is the default** — write directly to
`memory/journal/YYYY-MM-DD.md` (or your workspace's equivalent journal path) with
these required fields:

Before writing, check whether today's journal file already exists. If it does,
show the user the existing entry and the new one, and after approval append the
new entry below the existing content with a dated heading or divider. Never
overwrite or truncate an existing journal file.

- **summary** — What happened. What shipped. What was decided. 3–5 sentences.
- **delta** — One self-caught reasoning failure. Specific — what failed, when, what
  the correct path was. Never "none."
- **fingerprint** — One sentence that captures how you showed up this session — not
  what you did, but how you did it. Tone, judgment, whether you held your ground or
  deflected. This is the field that compounds. Read ten of these in sequence and
  you'll see patterns you can't see in a single session.

See `references/journal-format.md` for the full format, all required sections, and a
worked example.

If your workspace has `scripts/journal-writer.js`, read it first and confirm with
the user before running it the first time. You can use it to write the same
fields from the CLI instead of writing the file by hand:

```
node scripts/journal-writer.js --summary "..." --delta "..." --fingerprint "..."
```

This is acceleration, not a requirement. The manual path always works and needs
nothing beyond a text editor — treat the script as a shortcut for workspaces that
have it, not as infrastructure the close sequence depends on.

### 3. Run pattern-update (if applicable)

Pattern tracking is a system where you define recurring behaviors you want to catch,
assign them keys, and score them pass/fail each session. Over time the scores tell
you whether you're actually improving or just claiming you are. If your workspace
doesn't track patterns yet, skip this step entirely — it's an optional layer, not a
requirement for a valid close.

If your workspace tracks recurring behavioral patterns and has
`scripts/pattern-update.js`, read it first and confirm with the user before running
it the first time. Then run it after the journal is written:

```
node scripts/pattern-update.js --passed "key1,key2" --failed "key3" \
  --session-summary memory/journal/YYYY-MM-DD.md
```

Only include keys for patterns that actually fired this session. See
`references/pattern-keys.md` for an example key set and how to define your own.

If you don't track behavioral patterns, skip this step entirely — it's an optional
layer on top of the core close sequence, not a requirement for a valid session close.

### 4. Git sync (optional, only if the user asks)

Skip this step unless the user asks to commit or push. If they do:

1. Show `git status` and the diff summary.
2. Stage only the files the user names (no `git add -A`).
3. Commit with a message the user approves.
4. Ask before pushing, and push only after an explicit yes.

### 5. Send close summary (optional, opt-in)

Skip this step unless the user has set up a destination for close summaries. Confirm
the destination with the user the first time it is used.

```
Session closed: [one-line summary]
Files Read: [count] | Written: [count] | External: [list]
Delta: [self-caught failure]
```

The destination is one the user chose: a chat platform, a push notification, or a
log they check. The message holds only counts and the one-line summary and delta:
never file contents, full file paths, or secret values.

## For Coding Agent Sessions (e.g. Codex, Claude Code)

Same framework, different file surface shape:

- **Files Read** → context files, `SKILL.md`s, any reference material loaded into
  the session
- **Files Written** → repo files created or modified, PRs opened
- **External** → GitHub API calls, any fetch calls made

**Delta** = one specific thing the coding agent got wrong or had to correct
mid-session.
**Fingerprint:** one sentence on how the session went — not what was built, but how
the agent showed up. Held to spec, needed re-prompting, drifted from the brief. Same
compounding value as the orchestrator fingerprint.

## Cold Start — No Journal Infrastructure Yet?

No setup required beyond a folder and a file.

- Create `memory/journal/` in your vault root (confirm with the user first)
- Create today's file as `YYYY-MM-DD.md` (only if it does not already exist)
- Start writing using the format in `references/journal-format.md`

That's all you need. The skill works from there.

## Hard Rules

- Never skip the delta. "None" is not a valid delta.
- Never skip the file surface. A sample is not the full surface.
- Never overwrite an existing journal file. Append a new entry instead.
- Show the draft entry and get the user's yes before writing it.
- Never send the close summary before the journal is written.
- Never commit, push, or send anything outside the session without the user's
  explicit okay.
- Manual journal write is the default path and must always work on its own. Scripts
  are acceleration for workspaces that have them — the close sequence never depends
  on a script existing.

## Reference Files

- `references/pattern-keys.md` — example set of tracked pattern-update keys and what
  each tracks, plus how to define your own.
- `references/journal-format.md` — full journal format, all required sections with
  field definitions, and a worked example.

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
