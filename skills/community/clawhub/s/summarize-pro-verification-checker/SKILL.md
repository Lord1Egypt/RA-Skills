---
name: summarize-pro-verification-checker
description: Use when an agent has run Summarize Pro (summarize-pro by mkpareek0315) and its output is about to be trusted: it verifies the summary against the original text for fabricated or dropped facts, checks the stated word counts and any requested length, confirms names, numbers, and dates survived exactly, and checks the history and stats bookkeeping the skill claims to keep. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside summarize-pro; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: summarize-pro
  subject-publisher: mkpareek0315
  subject-version: 1.0.0
---

# Summarize Pro Verification Checker

Summarize Pro is a 20-feature local summarizer. It produces quick summaries, TL;DRs capped at 50 words, bullet points, ELI5 versions, key takeaways, action items, executive and meeting and email summaries, comparison summaries, multi-language summaries, and custom-length summaries, and it keeps its bookkeeping in `~/.openclaw/summarize-pro/` across `settings.json`, `history.json`, `saved.json`, and `templates.json`. Its own behavior rules are strict: always count words, never add information not in the original, and preserve names, numbers, dates, and quotes exactly. A summary is trusted precisely because it is shorter than reading the source, which makes it the easiest place for an invention or a dropped caveat to hide. This checker reads the summary against the source before it counts.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- Every summary shows word reduction stats: original words to summary words, with the percentage reduction.
- TL;DR mode produces 1 to 2 sentences, maximum 50 words.
- Custom length requests are respected as closely as possible, with the actual count shown against the requested count.
- Behavior rule 2 and rule 9: "Be accurate, never add information not in the original text" and "Never fabricate, if something isn't in the text, don't include it in the summary".
- Behavior rule 4: "Preserve key facts, names, numbers, dates, quotes must stay accurate".
- Action items extraction lists each task with who is responsible and the deadline if mentioned, and says honestly when no clear action items are found.
- Every summary is auto-logged to `history.json` (last 100 entries kept), stats in `settings.json` are updated after every summary, and all processing is local with no external API calls or network requests.

## Failure modes this checker watches

**Fabricated content in fluent form.** A summary that adds a plausible motive, figure, or conclusion the source never stated is the central failure this skill's own rules name. Because the reader chose not to read the original, the invention is unlikely to be caught downstream.

**Dropped negations and caveats.** Compression pressure removes qualifiers first: "not approved", "up to", "proposed", and "pending review" are small words carrying the whole meaning. A summary that turns a conditional claim into a settled fact misleads more than one that drops a detail.

**Numbers and names altered in transit.** A date shifted by a digit, a figure rounded into a different value, or a name attached to the wrong action survives proofreading because the sentence still reads smoothly. Rule 4 exists because these are the errors summaries actually make.

**Word counts and length claims that are wrong.** The skill promises stats on every summary and near-exact counts for custom lengths. A stated "500 words to 80 words (84 percent reduction)" that nobody recomputed, or a 50-word summary delivered in 90 words, breaks the measurable part of the contract while the prose looks fine.

**Action items invented or reassigned.** The action items format names an owner and a deadline per task. Filling those fields from inference rather than the text assigns real obligations to real people that the source never created.

**Bookkeeping drift.** If summaries are not logged to `history.json`, stats in `settings.json` stop matching the work done, and saved summaries in `saved.json` cannot be trusted to be the summaries the user approved.

**Comparison verdict stronger than its sources.** The comparison format ends with a verdict on which text is stronger or more credible. That judgment can quietly rest on claims one of the texts never made, or on the summary's own paraphrase of them, so the verdict inherits and amplifies errors from both sides of the table.

## Procedure

1. Obtain the original text and the summary as delivered, plus the format used (default, TL;DR, bullets, executive, meeting, custom length, or another named feature) and any length or language the user requested.
2. Read the summary claim by claim and trace each factual claim to the original text. Any claim with no source passage is listed as fabricated, with the summary's wording quoted.
3. Scan the original for negations, conditions, and qualifiers attached to its main claims, and confirm each one survived into the summary or that its omission is immaterial and noted.
4. Extract every name, number, date, and quoted phrase in the summary and compare each character for character against the original. Any alteration fails the check with both versions shown.
5. Recount words in the original and the summary and recompute the reduction percentage. Compare against the stats line the skill displayed.
6. For custom length requests, count the delivered summary and compare against the requested words or sentences; for TL;DR, confirm the 50-word maximum and the 1 to 2 sentence shape.
7. For action items, confirm each task, owner, and deadline appears in the source as stated, and that people listed as mentioned actually appear in the text.
8. For translated summaries, confirm the output is actually in the requested language throughout, not only in its header.
9. Read `history.json` and confirm the summary was logged with matching format, topic, and word counts, and that `settings.json` totals moved by the right amounts.
10. For comparison summaries, trace every cell of the comparison table to its own source text separately, and check the verdict cites only claims that survived that tracing.
11. Refuse to pass a summary whose original text is unavailable for comparison.

## Verdict form

`SUMMARIZE-PRO-VERIFY: PASS` or `SUMMARIZE-PRO-VERIFY: FAIL <mode> <evidence>` with fields: format used, claims traced vs untraced, qualifier check result, names and numbers compared, word counts recomputed (original, summary, reduction) vs displayed, length request compliance, and history and stats bookkeeping result.

## Worked example

A user asks for an executive summary of a report stating that a vendor contract is "proposed, not yet approved, with pricing up to 40,000 dollars pending legal review". The delivered summary says the company "approved a 40,000 dollar vendor contract". The checker traces the claim back and finds the approval invented, the negation dropped, and "up to" lost, converting a ceiling into a price. The verdict is `SUMMARIZE-PRO-VERIFY: FAIL fabricated-and-dropped-qualifier source says proposed and not approved, summary says approved; source says up to 40,000, summary states 40,000 as the price`. The summary is rewritten from the source before it circulates.


The word counts on the corrected summary are also recounted and shown, so the measurable parts of the contract and the faithful parts are verified in the same pass.

## Limits

This checker verifies fidelity to the provided original; it cannot detect that the original itself was the wrong document, incomplete, or already misleading. Judgments about which points are most important involve taste, and the checker flags only omissions that change factual meaning. For very long sources it samples the highest-risk claims (figures, dates, decisions, negations) rather than re-deriving every sentence.


It also cannot audit the local-only privacy claim beyond the files under `~/.openclaw/summarize-pro/`; network behavior of the host environment is a separate surface.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "summarize-pro-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
