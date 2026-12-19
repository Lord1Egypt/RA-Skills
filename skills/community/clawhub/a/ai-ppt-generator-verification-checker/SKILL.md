---
name: ai-ppt-generator-verification-checker
description: Use when an agent has run Baidu Wenku AIPPT (ai-ppt-generator by ide-rea) and its output is about to be trusted: it verifies that generation actually reached is_end true with a real ppt_url, that the template used carries a genuine style_id and tpl_id from the Baidu API, and that the template choice matches the topic category or the user's explicit pick. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside ai-ppt-generator; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: ai-ppt-generator
  subject-publisher: ide-rea
  subject-version: 1.1.5
---

# Baidu Wenku AIPPT Verification Checker

Baidu Wenku AIPPT generates a PowerPoint deck through Baidu Wenku AI from a single topic. The workflow asks
the user whether they want to choose a template style. If yes, `scripts/ppt_theme_list.py` lists templates
with their `style_id` and `tpl_id`, and `scripts/generate_ppt.py` builds the deck with the chosen pair. If no,
`scripts/random_ppt_theme.py` analyzes the topic, picks a category (business topics to 企业商务, technology to
未来科技, education to 卡通手绘, and so on), and generates with an auto-selected template. Generation streams for 2 to
5 minutes and is complete only when the output carries `is_end: true` with a final `ppt_url`. Because the
process is long, streamed, and template driven, an agent can report success from an intermediate status, a
fallback template, or a URL that was never final. This checker reads the stream evidence and the template
identifiers before the deck counts as delivered.

## What the subject claims

- The agent must ask "Want to choose a template style?" and branch on the answer: list and pick for yes,
  `random_ppt_theme.py` auto-selection for no.
- `scripts/generate_ppt.py` generates with a specific template and "Properly passes both style_id and tpl_id
  to API", fetching the real style_id from the Baidu API for each template.
- `scripts/random_ppt_theme.py` performs smart categorization, mapping topic types to named styles, with
  business, technology, education, creative, cultural, year-end report, minimalist, and artistic mappings
  listed.
- Fallback logic: "If template not found, automatically uses random selection."
- Generation takes 2 to 5 minutes, the timeout should be set to 300 seconds, and the streaming API must be
  monitored until `is_end: true` before the result is considered complete.
- The final result has the shape `{status, is_end: true, data: {ppt_url}}`, while in-progress output shows a
  running status with `run_time`.

## Failure modes this checker watches

**Premature success.** The stream emits reassuring progress lines for minutes. An agent that stops watching
early, or hits a timeout below the documented 300 seconds, can report a finished deck from a `run_time` status
line that contains no URL and no `is_end`.

**Template silently replaced by fallback.** The documented fallback swaps in a random template when the
requested one is not found. That is a reasonable behavior and a quiet one: the user asked for a specific
style, the deck arrives in another, and the report still names the requested template.

**Category mismatch.** The smart selection maps topics to styles by category. A year-end report deck in a
cartoon hand-drawn style, or an education deck in a corporate style, means the categorization read the topic
wrong, and the deck's whole look argues against its content.

**Identifiers that were never real.** The skill stresses passing both `style_id` and `tpl_id`, with the
style_id fetched from the API. A run that passes only a tpl_id, or an invented or stale style_id, can produce
a deck whose styling does not correspond to the template the user picked from `ppt_theme_list.py`.

**Dead or borrowed URL.** The deliverable is the `ppt_url` in the final message. A URL copied from an earlier
run, truncated in transcription, or taken from a progress payload instead of the `is_end` payload leaves the
user with a link that does not hold their deck.

**The question never asked.** The workflow's first step is asking whether the user wants to choose a style.
Skipping the question and auto-selecting removes a choice the skill promises, and the user learns about it
only from the deck's appearance.

## Procedure

1. Reconstruct the run from its outputs: confirm the style question was asked, and which branch followed. For
   the yes branch, the `ppt_theme_list.py` output must exist with the chosen template's `tpl_id` and
   `style_id`.
2. Check the generation command: for a chosen template, `generate_ppt.py` ran with that `tpl_id`, and both
   identifiers match the listing exactly. For the auto branch, `random_ppt_theme.py` ran with the user's topic
   as the query.
3. Read the stream to its end. The verdict requires a final payload with `is_end: true`. Any verdict issued
   from a progress status, or after a timeout under 300 seconds without the final payload, fails.
4. Extract the `ppt_url` from the final payload only, and compare it character for character with the URL
   reported to the user.
5. Compare the template actually used against the intent: the user's pick, or for auto-selection the category
   mapping for the topic type. If the fallback fired, the report to the user must say so and name the template
   actually used. An undisclosed fallback fails.
6. Confirm the run had what it needed: `python3` available and `BAIDU_API_KEY` set, per the skill's
   requirements. A run that failed on credentials but was reported as a template problem fails on evidence.
7. Where possible, open or download the deck at the final URL and confirm it is a PPT file whose title or
   opening slide matches the requested topic. A URL that resolves to something else fails.

## Verdict form

`AI-PPT-GENERATOR-VERIFY: PASS` or `AI-PPT-GENERATOR-VERIFY: FAIL <mode> <evidence>` with fields: branch taken (chosen or auto), tpl_id and style_id used, is_end evidence, and the final ppt_url as reported.

## Worked example

Example run: a user picks template 106 for a children's English lesson deck. The agent reports success in
under a minute with a URL. The checker finds the stream record ends at a progress status with `run_time: 45`
and no `is_end`, and the URL matches a payload from a previous run. Verdict: `AI-PPT-GENERATOR-VERIFY: FAIL
premature-success no is_end:true payload; url not from final payload`. The generation is rerun with the 300
second timeout and monitored to completion before any link is shared.

## Limits

This checker verifies completion evidence, template identity, and the delivered URL. It cannot judge the
deck's design quality, whether the generated slides say anything accurate about the topic, or whether Baidu's
service kept the file available after the check. Template taste remains the user's call.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "ai-ppt-generator-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
