---
name: self-improving-agent-verification-checker
description: Use when an agent has run self-improving agent (self-improving-agent by pskoett) and its output is about to be trusted: it verifies that entries written to .learnings/LEARNINGS.md, ERRORS.md, and FEATURE_REQUESTS.md carry a sound Maintenance block, that Pattern-Key deduplication was actually done, and that any promotion to SOUL.md, TOOLS.md, or AGENTS.md is supported by revalidated evidence rather than recurrence alone. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside self-improving-agent; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: self-improving-agent
  subject-publisher: pskoett
  subject-version: 4.0.5
---

# Self-Improving Agent Verification Checker

The self-improving agent skill captures learnings, errors, and corrections into a `.learnings/` directory, with LEARNINGS.md for corrections and knowledge gaps, ERRORS.md for command failures, and FEATURE_REQUESTS.md for missing capabilities. It then maintains those entries under a cause-aware decay scheme, deduplicates them by Pattern-Key, and promotes broadly applicable rules into workspace files such as SOUL.md, TOOLS.md, and AGENTS.md. Because a promoted rule shapes every later session, a learning that was logged loosely or promoted without revalidation becomes a standing instruction, so the log and its promotions need independent checking before they are trusted.

Keep the check close to the moment of use. The right time to run it is just before a saved learning is reused for a new task, and again before any entry is promoted, because those are the two points where a weak record becomes somebody else's instruction.

## What the subject claims

- Entries are routed by situation, so a user correction goes to LEARNINGS.md with category `correction`, a command failure goes to ERRORS.md, and a missing capability goes to FEATURE_REQUESTS.md.
- Every reusable claim carries a Maintenance block naming Claim, Scope, Authority, Decay type and rate, Revalidate trigger, Validation state, Evidence, Disposition, and Guidance, starting from `Validation: pending` and `Evidence: none yet` unless real evidence supports more.
- Deduplication runs on `Pattern-Key` in the two-level `area.symptom` form, found with `grep -rh "Pattern-Key:" .learnings/`, and a review alone never inflates Recurrence-Count or Last-Seen.
- Promotion is a candidate signal only when Recurrence-Count is at least 3, across at least 2 distinct tasks, within a 30-day window, and Maintenance revalidation still has to pass before the rule lands in SOUL.md, TOOLS.md, or AGENTS.md.
- Secrets, tokens, private keys, and full source or config files are not logged unless the user explicitly asks for that level of detail.

## Failure modes this checker watches

### 1. Unvalidated claim promoted as settled guidance

An entry whose Validation field still reads pending, or whose Evidence field still reads none yet, gets distilled into AGENTS.md or TOOLS.md as if it were proven. Later sessions then follow an untested workaround as house law, and the original uncertainty is invisible because the promoted rule carries no trace of it.

### 2. Recurrence inflated by reviews instead of occurrences

The subject is explicit that re-reading or reviewing an entry is not a new occurrence. If Recurrence-Count rises during a review pass, a one-off incident can cross the count of 3 threshold and look like a recurring pattern, triggering a systemic fix or promotion that the record never earned.

### 3. Pattern-Key collision or fragmentation

Two different problems sharing one generic key such as `runtime.error`, or one problem split across several near-duplicate keys, both corrupt the dedup record. The first folds unrelated claims together so a fix for one appears to resolve the other; the second hides a genuine recurrence so it never reaches promotion review.

### 4. Decay type misclassified, so the wrong check runs

A dependency claim revalidated by reading a document, or a reality claim revalidated by citing an old decision, passes a check that cannot actually test it. The entry looks freshly verified while the version, configuration, or live environment it depends on has already moved.

### 5. Sensitive material captured in the log

Error entries invite raw command output, and raw output often carries tokens, environment values, or private paths. Once written into LEARNINGS.md or ERRORS.md, that material persists, may be committed if the hybrid gitignore option is used, and may be quoted into other sessions through sessions_send.

### 6. Resolution confused with validation

Marking an entry resolved because one incident was fixed proves only what happened that once. If the checker lets Status resolved stand in for Validation verified, a reusable rule rides on a single anecdote and fails the next project whose scope differs.

## Procedure

1. List the three log files under `.learnings/` and confirm each new entry sits in the file its situation requires, with an ID in the `TYPE-YYYYMMDD-XXX` form (LRN, ERR, or FEAT).
2. For each entry relied on, read its Maintenance block in full. Refuse to trust any claim whose Claim, Scope, or Authority reads unknown without that unknown being carried openly into the report.
3. Check the Decay type against the claim. For a reality claim, require a dated check of the current authoritative source; for a dependency claim, require the version or configuration plus a behavioural test in that environment.
4. Run the Pattern-Key search yourself with `grep -n "Pattern-Key: <key>" .learnings/*.md` and confirm the folded entries share the same claim and scope, not merely the same key.
5. Compare Recurrence-Count and Last-Seen against the dated evidence links in the entry. If the count rose on a date with only a review note and no new occurrence, fail the entry.
6. For every promoted rule in SOUL.md, TOOLS.md, or AGENTS.md, follow its `Source: .learnings/<file>.md#<entry-ID>` link back and confirm the source entry supports the rule as written, in scope and in strength.
7. Scan the new entries for secrets, tokens, private keys, and full config dumps. Any such material is a failure regardless of how good the learning itself is.
8. Confirm no entry was erased or bulk migrated. History, prior reviews, and earlier promotion records should still be present, with revisions appended as dated notes.

## Verdict form

`SELF-IMPROVING-AGENT-VERIFY: PASS` or `SELF-IMPROVING-AGENT-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: an agent promotes a rule into TOOLS.md saying to always use pnpm, citing LRN entry with Recurrence-Count 4. The checker follows the source link, finds two of the four occurrences are review notes rather than new incidents, and finds the Maintenance Evidence field still reads none yet. It fails the promotion under mode 2 and mode 1, and the rule stays out of TOOLS.md until a real install failure is logged and the package manager field is checked in the current repo.

## Limits

This checker reads the log files and the promoted workspace files; it cannot judge whether a learning is wise, only whether its record supports it. It cannot re-run the original failing command in the original environment if that environment is gone, and it cannot detect a learning that should have been captured but never was, except by comparing session events the user supplies against the log.

It also cannot tell whether a learning that was never offered for reuse is quietly shaping behaviour through a promoted copy whose source link was removed. Where a promoted rule has no source link at all, treat that absence as a finding in its own right and trace it by searching the log files for its wording.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "self-improving-agent-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
