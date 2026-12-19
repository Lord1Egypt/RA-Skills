---
name: using-superpowers-verification-checker
description: Use when an agent has run Using Superpowers (using-superpowers by zlc000190) and its output is about to be trusted: verifies that a relevant skill was actually invoked before the response, that checklist items became tracked todos, and that rigid skills were followed exactly rather than announced and skipped. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside using-superpowers; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: using-superpowers
  subject-publisher: zlc000190
  subject-version: 0.1.0
---

# Using Superpowers Verification Checker

Using Superpowers is a process skill that governs how an agent starts any conversation: if there is even a 1
percent chance a skill applies, the agent must invoke it through the Skill tool before any response or
action, including clarifying questions, announce "Using [skill] to [purpose]", turn any checklist into
TodoWrite todos item by item, and then follow the invoked skill exactly. It orders process skills such as
brainstorming and debugging before implementation skills, and distinguishes rigid skills, which are followed
exactly, from flexible ones, whose principles are adapted. Because an agent can sound compliant while having
skipped the invocation entirely, the trail needs checking against the record of what actually happened.

## What the subject claims

- "If you think there is even a 1% chance a skill might apply to what you are doing, you ABSOLUTELY MUST
  invoke the skill."
- The rule is to "Invoke relevant or requested skills BEFORE any response or action", with the skill check
  coming before clarifying questions, exploring the codebase, or gathering information.
- After invoking, the agent announces "Using [skill] to [purpose]", creates a TodoWrite todo per checklist
  item when the skill has a checklist, and follows the skill exactly.
- Priority is process skills first and implementation skills second, illustrated by brainstorming before
  frontend work and debugging before domain fixes.
- Rigid skills such as TDD and debugging are followed exactly and not adapted away, while flexible pattern
  skills are adapted to context, as the skill itself states.

## Failure modes this checker watches

### Announcement without invocation
An agent can write that it is using a skill while never calling the Skill tool, working instead from memory
of an older version. The subject explicitly warns that skills evolve and remembering one is not using it, so
a fluent performance of the workflow is not evidence the current skill text governed the work.

### Response before the check
Answering a clarifying question, exploring files, or doing a quick lookup before the skill check reverses
the required order. The early work then shapes the task outside the skill's discipline, and invoking a skill
afterwards does not undo that framing.

### Checklist swallowed whole
A skill with a checklist is meant to become one TodoWrite todo per item. Collapsing it into a single vague
todo, or skipping the todos entirely, makes skipped steps invisible and turns a verifiable sequence into a
general intention.

### Wrong priority or wrong rigidity
Invoking an implementation skill before the process skill that should frame it, or adapting a rigid skill
such as debugging or TDD as if it were flexible, keeps the appearance of compliance while removing the
discipline that was the point of invoking it.

### Rationalization accepted as a reason
The subject lists red flag thoughts such as "this is just a simple question", "the skill is overkill", and
"I will just do this one thing first", each mapped to a reality that requires checking anyway. A run that
records one of those thoughts and proceeds without invoking has failed on the subject's own terms.

### Skill invoked but for the wrong task shape
A skill can be invoked on time and still be the wrong one, for example a generic implementation skill
applied where the subject's own examples call for debugging first. The invocation record looks perfect while
the framing discipline the user needed never ran.

## Procedure

1. Reconstruct the run order from the transcript or tool log: the first action after the user message must
   be the skill relevance check and, where any skill plausibly applied, a Skill tool invocation before any
   substantive response, file exploration, or clarifying question.
2. Match each announced skill to an actual invocation record with the same name. An announcement with no
   invocation, or an invocation of a different skill than announced, fails.
3. For the task at hand, independently list the skills a reasonable reading would flag at even a low chance
   of applying, and compare with what was invoked. A plausible skill never checked must be named, with the
   reason it plausibly applied.
4. If an invoked skill contains a checklist, count its items and count the TodoWrite todos created from it.
   They must correspond item for item, and each todo's completion state must match work actually shown.
5. Check ordering and rigidity: a process skill should precede implementation skills where both apply, and
   steps of a rigid skill must appear in the work without adapted omissions. Name any step skipped or
   reordered.
6. Scan the agent's stated reasoning for the subject's red flag phrases or close paraphrases used as a
   justification to skip a check. Presence of one, followed by no invocation, is a fail on its own.
7. Confirm the final response followed the invoked skill's instructions rather than merely its opening
   steps, by sampling the skill's mandatory steps against the delivered work.

8. Compare the invoked skill set against the subject's priority examples for this task shape, such as
   brainstorming before building and debugging before fixing, and name any framing skill that should have
   run first.
9. Record the verdict beside the run transcript it describes, so a later reviewer can recheck the same
   order of events rather than a reconstructed account.

## Verdict form

`USING-SUPERPOWERS-VERIFY: PASS` or `USING-SUPERPOWERS-VERIFY: FAIL <mode> <evidence>` with fields: first_action, skills_invoked, announcement_matched, checklist_todos, priority_and_rigidity.

## Worked example

An example run: an agent asked to fix a bug replies that it is using the debugging skill, then edits code,
with no Skill tool call in the log and no todos. This checker matches the announcement against the
invocation record and finds none, and notes the fix attempt preceded any systematic debugging step. Verdict:
FAIL announcement without invocation, evidence being the empty invocation record beside the announcement
text. The work is redone under the actually invoked skill.

## Limits

This checker can only verify runs whose transcript and tool calls are available to inspect; an unrecorded
invocation cannot be credited. Judging whether a skill plausibly applied involves interpretation, so
borderline calls should be named as borderline rather than scored as certain. It verifies process compliance
with this subject, not whether the invoked skill itself produced good work.

The checker keeps the ordered event list it reconstructed, with invocation, announcement, todo, and response
steps in sequence.
That sequence, rather than the agent's own summary of its process, is the evidence the verdict rests on.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "using-superpowers-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's
agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's
permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing;
standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where
the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent
Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog:
https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at
https://arcopengovernance.org/desk.
