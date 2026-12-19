---
name: session-logs-verification-checker
description: Use when an agent has run Session-logs (session-logs by guogang1024) and its output is about to be trusted: verifies that quotations and summaries attributed to past conversations match the session JSONL records, that cost and message counts recompute from the files, and that the right agent's sessions were searched. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside session-logs; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: session-logs
  subject-publisher: guogang1024
  subject-version: 1.0.0
---

# Session-logs Verification Checker

Session-logs searches an agent's own conversation history in the session JSONL files under `~/.clawdbot/agents/<agentId>/sessions/`, using `jq` and `rg` against the `sessions.json` index and the per-session `<session-id>.jsonl` transcripts. Its queries extract user and assistant text, count messages and tokens, break down tool usage, and sum cost from `message.usage.cost.total`. Answers built from old conversations carry unusual weight, because the user cannot easily re-read thousands of lines to check them. A misattributed quote or a cost figure summed from the wrong files becomes the remembered past. This checker recomputes the claim from the raw JSONL before it settles.

The files are the past, as far as this instrument is concerned. An answer about an old conversation is only as good as its match to the lines actually stored.

## What the subject claims

- Session logs live at `~/.clawdbot/agents/<agentId>/sessions/`, with `sessions.json` as the "Index mapping session keys to session IDs" and one `.jsonl` transcript per session.
- Each line carries `type`, an ISO `timestamp`, `message.role` of user, assistant, or toolResult, and `message.content[]` where text is isolated by filtering `type=="text"`.
- Cost per response sits at `message.usage.cost.total`, and a session total is the sum over the file.
- "Sessions are append-only JSONL (one JSON object per line)," and deleted sessions carry a `.deleted.<timestamp>` suffix.
- Cross-session phrase search runs through `rg -l "phrase"` over the session files.
- A tool usage breakdown comes from filtering content blocks with `type == "toolCall"` and counting by name, and the fast text-only hint pipes text blocks through `rg` for a keyword.

## Failure modes this checker watches

**Quote drift.**
A passage presented as what the user or the assistant said is a paraphrase, a merge of two messages, or text from a thinking or toolResult block rather than a text block. Memory of the conversation quietly rewrites itself.

**Wrong corpus.**
The search ran over a different agentId's directory, included `.deleted` sessions the user believes are gone, or missed the parent session entirely, so "you never said that" and "you said that" are both artifacts of the file set chosen.

**Role confusion.**
Assistant output is attributed to the user, or a tool result is quoted as something a person said. In disputes about who decided what, this is the consequential error.

**Arithmetic that does not recompute.**
A cost total, message count, or daily summary was produced by a query with a silent flaw, such as `jq` without `-s` on a multi-object file, and the figure is wrong while looking precise.

**Date boundary slips.**
Sessions are assigned to days by the first line's timestamp, so a session spanning midnight, or one in a different timezone offset, lands on the wrong day in a daily summary.

**Sampling presented as the whole.**
The subject's own tips suggest `head` and `tail` for sampling large sessions. An answer drawn from a sampled head of a several-megabyte file, then stated as what the session concluded, inverts the record: the ending is exactly the part never read.

## Procedure

1. Record the exact sessions directory searched, including the agentId, and list the files the query touched, noting any `.deleted.<timestamp>` files included or excluded.
2. For every quoted passage in the answer, locate it in the raw JSONL with `rg` and confirm the role, the session, and that the text comes from a content block with `type=="text"`.
3. Confirm the quoted words match the file exactly; mark anything shortened, merged, or reordered as paraphrase, not quotation.
4. Recompute every reported figure independently: message and role counts with `jq -s`, cost by summing `message.usage.cost.total`, and compare against the reported numbers.
5. Check the session's first and last timestamps against any date claim, and confirm which session the `sessions.json` index maps to the conversation in question.
6. Where the answer claims something was never said, confirm the search covered all session files for the agent, not a sample, and that the search terms included plausible variants.
7. Where a claim rests on part of a long session, confirm the whole file was processed, or record the claim as drawn from a sample with its bounds stated.
8. Refuse to pass an answer whose quotations cannot be located in the files, or whose totals do not recompute.

## Verdict form

`SESSION-LOGS-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: sessions directory and file set searched, quotations located (count), figures recomputed, deleted sessions included or excluded, date basis.

## Worked example

An example run: an agent answers that the user approved a budget figure "last Tuesday," quoting a sentence from a past session. The checker searches the JSONL files and finds the sentence in an assistant message proposing the figure, while the user's next message asked for changes. The verdict is FAIL role-confusion, with the session file, line roles, and timestamps as evidence, and the answer is corrected before it hardens into shared memory.

On a passing run, every quotation is found verbatim in a text block under the role it was attributed to, and the cost and count figures in the answer match a fresh recomputation to the last decimal the files support.

## Limits

This checker verifies claims against the session files that exist on disk. It cannot recover sessions that were deleted without the suffix convention, stored under another agentId, or never written. Exact match checking can miss a true quotation that differs only in whitespace or escaping, which the checker should report as near match rather than pass silently. It verifies the record, not whether the record itself captured everything that was said outside these sessions.

It also cannot authenticate the logs themselves: a JSONL file edited after the fact would pass every internal check in this procedure. Where the stakes justify it, file timestamps and external copies are the next line of evidence, outside this checker's scope.

Quote sparingly and attribute exactly. A verified paraphrase, labeled as one, serves the user better than a confident quotation that the files only almost contain.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "session-logs-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
