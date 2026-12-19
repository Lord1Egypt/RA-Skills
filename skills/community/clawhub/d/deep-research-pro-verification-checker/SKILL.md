---
name: deep-research-pro-verification-checker
description: Use when an agent has run Deep Research Pro (deep-research-pro by parags) and its output is about to be trusted: verifies that the report's citations resolve to real pages that support the claims attached to them, that the source count and sub-questions in the methodology match the searches actually run, and that single-source claims are flagged as the subject's own quality rules require. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside deep-research-pro; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: deep-research-pro
  subject-publisher: parags
  subject-version: 1.0.2
---

# Deep Research Pro Verification Checker

Deep Research Pro produces cited research reports with no paid APIs: it breaks a topic into 3 to 5 sub-questions, searches each one with the DuckDuckGo script (`ddg "<keywords>" --max 8`, plus `ddg news` for current events), deep-reads 3 to 5 key sources in full with curl, and writes a structured report saved to `~/clawd/research/[slug]/report.md` with an executive summary, inline citations, a sources list, and a methodology section. A research report is exactly the kind of output that gets quoted onward, so a citation that does not support its claim, or a source count that was never searched, propagates as fact. This checker audits the report against its own sources before it is relied on.

## What the subject claims

- The workflow plans 3 to 5 research sub-questions before searching, and runs 2 to 3 keyword variations per sub-question across web and news search.
- The search aims for 15 to 30 unique sources total, prioritising academic, official, and reputable news sources over blogs and forums.
- Three to five key sources are read in full, not just from search snippets.
- The report carries a header with the date, the source count, and a confidence level, plus a methodology section stating how many queries were searched and how many sources were analysed.
- Its quality rules state that every claim needs a source, a claim only one source supports must be flagged as unverified, recent sources from the last 12 months are preferred, gaps must be acknowledged, and where data is lacking the report should say "insufficient data found".

## Failure modes this checker watches

**Citation theatre.** Inline citations point to real pages whose text does not contain the claim attached to them. The report looks sourced, and a reader who never clicks through inherits a falsehood with a reference attached.

**Phantom source count.** The header and methodology claim, say, 24 sources and 12 queries, but the searches actually run produced far fewer unique URLs, or the same URL is counted several times under different titles. The confidence level rests on breadth that never happened.

**Snippet-deep research.** No source was deep-read in full; every finding paraphrases search snippets. Nuance, caveats, and corrections that live in the body of the source are missed, and snippet wording hardens into findings.

**Unflagged single-source claims.** A consequential figure or claim rests on one source and is stated flatly, breaking the subject's own rule that single-source claims be flagged as unverified. The reader cannot tell the load-bearing claims from the well-supported ones.

**Stale or gapped coverage presented as settled.** Sources older than the preferred 12-month window carry a fast-moving topic without any note, or a sub-question that returned nothing is silently dropped from the report instead of acknowledged as a gap.

**Confidence without a basis.** The header's confidence level is set to High because the report feels thorough, not because the source quality and agreement support it. The subject's own structure ties confidence to the evidence gathered, so an unearned High converts a tentative scan into a document others will cite as settled.

## Procedure

1. Open the saved report at `~/clawd/research/[slug]/report.md` and list its sub-questions, its stated source count, its query count, and its confidence level.
2. Extract every URL in the sources list and the inline citations; count unique URLs and compare against the stated source count.
3. Fetch a sample of the cited pages, covering every load-bearing claim, and read the text around the cited point. Confirm each page actually supports the sentence it is attached to; record any that do not.
4. Identify claims supported by exactly one source and check each is flagged as unverified in the report, as the subject's quality rules require.
5. Check the dates of the sources against the report's topic date; flag reliance on sources older than 12 months for current topics where the report does not note it.
6. Compare the sub-questions in the methodology with the sections in the report; any sub-question with no section and no acknowledged gap fails the check.
7. For at least three sources the report treats as key, confirm evidence of a full read: quoted detail or figures that appear in the page body but not in its search snippet.
8. Refuse a pass for any report whose citations cannot be fetched at all; unreachable sources are recorded as unverified, not assumed sound.

9. Check the confidence level against the evidence: the share of claims with two or more supporting sources, and the source quality the subject's own priority order prefers. A High rating on mostly single-source, blog-tier evidence fails.
10. Confirm the report file on disk at `~/clawd/research/[slug]/report.md` is the same version delivered in chat, so the saved record and the presented summary cannot drift apart.

## Verdict form

`DEEP-RESEARCH-PRO-VERIFY: PASS <slug> <unique-sources> <claims-sampled> <citations-supported>` or `DEEP-RESEARCH-PRO-VERIFY: FAIL <mode> <evidence>`; fields are the report slug, the unique source count found, the claims sampled, and how many sampled citations supported their claims.

## Worked example

An example run: a report on a market topic states 26 sources and High confidence. The checker extracts the sources list and finds 17 unique URLs, three of them duplicates under variant titles. Sampling the citations, it finds a headline growth figure cited to a page that reports a different figure for a different year, and the claim appears in no other source and is not flagged. Verdict: `DEEP-RESEARCH-PRO-VERIFY: FAIL phantom-source-count stated 26, unique URLs 17; FAIL citation-theatre growth figure not present in cited page; FAIL unflagged-single-source claim rests on one mismatched source`.

## Limits

This checker samples citations rather than re-reading every source in full, so an unsupported claim outside the sample can survive a pass. It cannot judge whether the best possible sources were chosen, only whether the chosen ones were really used as reported, and pages that change after the check can move under a citation that was accurate when checked. Paywalled or script-heavy pages may fetch incompletely through the same curl method the subject uses, and in those cases the checker marks the citation unverified rather than failed.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "deep-research-pro-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
