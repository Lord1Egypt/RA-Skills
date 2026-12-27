---
name: insights
description: "Find what keeps going wrong in your agent chats (Claude Code only) and turn it into fixes that stick, then check later whether each fix helped. Use for \"what keeps going wrong in my chats\", \"find patterns in my chats\", \"did my fix work\", \"did that rule help\"."
---

# Shipyard insights

> Part of the Shipyard plugin. It needs the full plugin installed (https://github.com/philipposk/shipyard/blob/main/INSTALL.md): its scripts and key guard do not work on their own.

> It reads chats from Claude Code only, for now. Chats from Codex, Cursor and other agents are not read yet. In any other agent, say so before step 0: with no such chats on this computer, the miner finds nothing and says why.

Read `${CLAUDE_PLUGIN_ROOT}/skills/new-app/references/working-rules.md` now, before any other step, unless you already read it in this session. The rules below only add to it.

The loop: **count, find the pattern, fix it with the smallest thing that works, record the fix, count again.** A fix nobody measures is a guess. Each run judges the last run's fixes before proposing new ones.

## Rules (always)

- The chats are private. Read them only after the person says yes (step 0). The scripts run on this computer and send nothing anywhere, but what they print comes back into this chat: never paste samples, project names or chat text into an issue, a pull request, a commit or anything public. Describe the pattern instead.
- Never edit the files in `~/.shipyard/insights` by hand. Use the two scripts: they check every entry and keep the files private to the person.
- Change nothing outside this chat without a clear yes for that one change: no edits to the person's instruction files, settings, hooks or skills on your own. Proposals first, written to a scratch folder, each with what it changes and how to undo it.
- Prefer the smallest fix: an existing skill or a setting before a new rule, a rule before a hook, a hook before a new skill. Never a fix that only moves the problem (a rule that tells the agent to ask more, to cure stopping too often).
- One signal per fix in the ledger, so a verdict means something. A fix the scripts cannot count gets a private signal first (`references/signals.md`).

## 0. Ask before reading the chats

Ask once, in plain words, and wait for a yes:

> To find what keeps going wrong, a script reads every chat saved on this computer from Claude Code only (not Codex, Cursor or other agents), and that agent's own session reviews if there are any. Nothing is sent anywhere. It saves daily numbers in `~/.shipyard/insights`, and its report comes back into this chat: counts, the names of your project folders, tool names, and a few short samples (up to 140 characters each) of your own messages, the agent's messages, and commands that failed, which can include file paths and names. The script blanks what looks like a key, a password, a long token, an email address or a phone number, but it cannot know every kind. I recommend numbers only first. Numbers only, or samples too?

- **Numbers only:** use `--no-samples` (no samples and no project names). Patterns then come from the numbers and the tool names alone; say so when a proposal rests on that.
- **With samples:** use `--samples 3` below.
- **No:** stop here. Offer the ledger check alone (`insights-ledger.mjs check` reads only the saved numbers) if fixes are already tracked.

## 1. Judge the earlier fixes

```bash
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-mine.mjs" --no-samples     # or --samples 3, only when they chose samples
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" check
```

The first run reads every chat on the computer (a few minutes for thousands of chats; `--days 90` is faster). It merges its daily counts (numbers only) into the saved history, so days whose chats were later cleaned up stay, and saves the report to `~/.shipyard/insights/report.md` (private; it holds the same samples). Claude Code only: typing `/insights` first refreshes the session reviews the report adds at the end. `check` exits with 1 when a fix made things worse. Read `references/ledger.md` for what each verdict means, and pass on each fix's **Next** line: keep what is **working** (retire it once it has held a month), make stronger what shows **no clear change**, undo or rework what is **worse**, wait on **too early**, and do not judge on **not enough data**.

## 2. Find the patterns

From the report, pick at most three signals, by rate per 100 sessions and by trend (rising beats high but falling). A signal that fired fewer than 5 times is not a pattern yet. For each, look at the samples, the projects and the tools named, and say in one plain sentence what actually happens ("the key guard blocks recursive searches in app folders, about 40 times a week"). Check the session reviews at the end of the report for friction the signals miss: the "Did the signals catch them?" line shows, per signal, how many of the sessions the reviews flagged the signal also caught. A low share means the person words it differently; propose a private signal from their samples.

## 3. Match each pattern to a fix

Read `references/fixes.md`. For every pattern, first look for what already exists: the skills this agent has (Shipyard's own and others), `${CLAUDE_PLUGIN_ROOT}/skills/new-skill/references/external-skills.md`, and the person's instruction files. Then propose one fix per pattern, with: where it goes, the exact text or command, the signal it should lower, and how to undo it. Recommend one when there are options.

- A repeated job with steps: a skill. Hand over to `/shipyard:new-skill` with the pattern and its numbers, or enrich the Shipyard skill that owns the job.
- Something every Shipyard user would hit: file it with `/shipyard:idea` (no private details), and fix it locally meanwhile.
- A rule the agent keeps breaking: one line in the instruction file the person's agent reads in every session, worded as what to do.

## 4. Apply what is approved, then record it

Write each proposal to a scratch folder first (a patch, or the new file), show it, and wait for a yes per fix. After a fix is applied, record it on the day it took effect, right after a miner run so the ledger records where the signal stood before (its baseline, kept even if the chats are later cleaned up):

```bash
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-ledger.mjs" add --change "<what changed, in a few words>" --signal <id>
```

When `add` says the baseline is too small for a verdict, say so: pick a signal that fires more often, or a longer `--baseline-days`.

A private signal goes in through `node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-mine.mjs" signals --import <file.json>` (format in `references/signals.md`), again with a yes.

## 5. Report

Reply in a few lines: the verdicts on earlier fixes with their next step, the patterns found (with their numbers), what was applied and recorded, and what is waiting for a yes. Point to `~/.shipyard/insights/report.md` for the full report. Say when to run it again: in two weeks, or after a week of normal work for a fix to get a verdict. The session-start check reminds the person when it is due.

## Done when

- Every earlier fix has a verdict, and every new fix is either recorded in the ledger or waiting in the scratch folder for a yes.
- The person said yes before any chat was read, and nothing private left this computer.
