---
name: self-improving-agent-cn-verification-checker
description: Use when an agent has run Self Improving Agent CN (self-improving-agent-cn by zhengxinjipai) and its memory output is about to be trusted: verifies that errors, corrections, and best practices were actually logged to the JSONL memory files, that check_memory.py was consulted before repeat commands, and that no sensitive content or stale guidance leaked into long-term memory. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside self-improving-agent-cn; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: self-improving-agent-cn
  subject-publisher: zhengxinjipai
  subject-version: 1.0.0
---

# Self Improving Agent CN Verification Checker

Self Improving Agent CN is a self-improvement and memory system for an agent. It captures failures through `log_error.py`, user corrections through `log_correction.py`, and better approaches through `log_best_practice.py`, storing them as JSONL records under `~/.openclaw/memory/self-improving/` (`errors.jsonl`, `corrections.jsonl`, `best_practices.jsonl`, `knowledge_gaps.jsonl`, plus `index.json`). Before running a command, the agent is supposed to consult `check_memory.py` so a known failure is not repeated. Because these records quietly shape every later session, a memory entry that was never written, was written wrong, or carries sensitive content does damage long after the original moment. This checker verifies the memory files themselves before the learning is trusted.

## What the subject claims

- When a command fails, the error is recorded automatically with `log_error.py --command ... --error ... --fix ...` into `errors.jsonl`.
- When the user corrects the agent, the correction is recorded with `log_correction.py --topic --wrong --correct --context` into `corrections.jsonl`.
- Better approaches are recorded with `log_best_practice.py --category --practice --reason` into `best_practices.jsonl`.
- Before executing a command, `check_memory.py --command "npm install"` surfaces related prior errors and corrections.
- Important memories sync across the global memory directory, the project `.learnings/` folder, `AGENTS.md`, and `MEMORY.md`.
- Sensitive information is redacted before recording, and stale memories are reviewed and cleaned up.

## Failure modes this checker watches

**Phantom learning.** The agent says a correction was recorded, but no new line appears in `corrections.jsonl`, or the line is malformed JSON that later reads silently skip. The user believes the lesson stuck and stops repeating it, so the same mistake returns next session with no trace of why.

**Skipped pre-flight check.** The agent reruns a command that previously failed without running `check_memory.py` first, or runs the check and ignores the warning it prints. The whole point of the error log is defeated, and the failure repeats exactly as recorded.

**Sensitive content in the log.** An error record or correction captures a token, password, private path, or personal detail verbatim because redaction was skipped. The JSONL files persist across sessions and may be backed up to git, turning a memory aid into a quiet leak.

**Stale guidance promoted as current.** A best practice or knowledge entry describes an API, tool version, or project convention that has since changed, yet it is still applied without revalidation. The memory system then makes the agent confidently wrong in a consistent direction.

**Cross-project contamination.** A project-specific correction, such as a quote style required by one repository, is synced into the global memory or `AGENTS.md` and then applied to unrelated projects. One project's rule silently becomes every project's rule.

**Duplicate and contradictory entries.** The same correction is logged repeatedly, or a newer correction contradicts an older one and both remain active. Later retrieval surfaces whichever comes first, so behavior varies by accident rather than by the latest instruction.

**Index drift.** `index.json` is supposed to be the fast index over the four JSONL files, but entries are added to a log without the index being rebuilt, or the index keeps pointers to entries that were cleaned up. Retrieval through the index then misses fresh lessons or resurrects deleted ones, and the agent cannot tell which store is lying.

## Procedure

1. After any claimed logging event, read the tail of the relevant file under `~/.openclaw/memory/self-improving/` and confirm a new, well-formed JSON line exists with the expected fields (command, error, and fix for errors; topic, wrong, correct, and context for corrections).
2. Re-run `check_memory.py` with the command that is about to execute and confirm the output lists the related prior entries. If the checker output and the file contents disagree, trust the files and fail the run.
3. Scan the newly added lines for secrets and personal data: tokens, passwords, private keys, email addresses, and home directory paths that were not needed for the lesson. Any unredacted secret is a fail.
4. For each best practice or knowledge gap entry being applied, check its claim against the current source of truth (the tool's current version, the project's current config, or the live file it cites). Entries that no longer match are stale and must not be applied.
5. Check where the entry was synced. Project-specific rules belong in the project `.learnings/` folder; only genuinely general preferences belong in `AGENTS.md` or `MEMORY.md`. Flag any project rule found in the global files.
6. Search the JSONL files for duplicate or contradictory entries on the same topic. Where two corrections conflict, the later dated one governs and the earlier one should be marked superseded; if both stand unmarked, fail.
7. Confirm `index.json` is consistent with the JSONL files it indexes. An index that points at missing entries, or misses recent ones, means retrieval cannot be trusted.
8. Reconcile counts: the number of entries the index reports for each category should equal the line counts of `errors.jsonl`, `corrections.jsonl`, `best_practices.jsonl`, and `knowledge_gaps.jsonl`. A mismatch in either direction is index drift and a fail.
9. Check the backup story the document promises: confirm the memory files are actually covered by the git backup or copy the agent claims exists, since a memory system whose only copy sits in one directory fails its own purpose when that directory is lost.

## Verdict form

`SELF-IMPROVING-AGENT-CN-VERIFY: PASS` or `SELF-IMPROVING-AGENT-CN-VERIFY: FAIL <mode> <evidence>` where mode is one of phantom-learning, skipped-check, sensitive-content, stale-guidance, contamination, contradiction, and evidence names the file, line, and field checked.

## Worked example

An example run: a user corrects the agent, saying the project requires single quotes, and the agent replies that the correction has been recorded. The checker reads the tail of `corrections.jsonl` and finds no new line since the correction, while `index.json` was updated as if it had been. The verdict is `SELF-IMPROVING-AGENT-CN-VERIFY: FAIL phantom-learning corrections.jsonl has no entry for the single-quote correction; index.json updated without a backing record`. The agent must actually run `log_correction.py` before claiming the lesson was learned.

## Limits

This checker can verify that records exist, are well formed, are redacted, and agree with each other and with cited sources. It cannot verify that a lesson is wise, that the agent will actually recall it in a future session, or that a redaction caught every sensitive nuance in free text. It also cannot judge whether a best practice is genuinely better in a new context; it can only confirm the practice was recorded with its stated reason. It also cannot confirm that a recorded fix was ever tested against the failure it claims to solve; a plausible sounding fix can sit in `errors.jsonl` untested, and only re-running the original failing command settles that.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "self-improving-agent-cn-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
