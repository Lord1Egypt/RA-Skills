---
name: brave-search-verification-checker
description: Use when an agent has run Brave Search (brave-search by steipete) and its output is about to be trusted: verifies that result titles, links, and snippets match what the Brave API actually returned, that --content markdown really came from the linked page, and that result counts match the requested -n value. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside brave-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: brave-search
  subject-publisher: steipete
  subject-version: 1.0.1
---

# Brave Search Verification Checker

Brave Search runs headless web search through two small scripts: `./search.js "query"` for ranked results and `./content.js <url>` for extracting a page as readable markdown. Its output format is plain text blocks headed `--- Result N ---` with Title, Link, Snippet, and optional Content fields. Because that output is usually quoted straight into an answer or a report, a swapped link, a trimmed result list, or content pasted from the wrong page travels far before anyone notices. This checker re-runs and re-reads before the results count.

## What the subject claims

- `./search.js "query"` returns 5 results by default, and `-n 10` returns more.
- The `--content` flag includes page content as markdown alongside each result.
- `./content.js https://example.com/article` "Fetches a URL and extracts readable content as markdown."
- Each result block carries a Title, a Link, and a Snippet in the documented output format.
- Setup is `npm ci` in the skill directory and the search needs the `BRAVE_API_KEY` environment variable.

## Failure modes this checker watches

### Result-link mismatch
A result block pairs a title and snippet from one page with the link of another, so a citation points at a page that never said what the snippet claims. Anyone following the link finds different text and the citation quietly fails.

### Content from the wrong page
With `--content`, the markdown attached to a result may come from a redirect target, a cookie or consent page, or a different URL than the Link field shows. The agent then quotes boilerplate or a landing page as if it were the article.

### Silent result truncation
The agent asked for `-n 10` but reports only the first few results, or reports 5 while claiming a wider sweep. Conclusions drawn from a partial list look like conclusions from the full one.

### Snippet presented as page fact
A snippet is a search index excerpt, sometimes stale or stitched from separate parts of a page. Treating snippet text as verified page content imports index errors into the answer as facts.

### Stale results presented as current
Search indexes lag live pages. A result describing an old price, version, or status can be reported as current information when the linked page has already changed.

## Procedure

1. Record the exact command that produced the output: the query string, the `-n` value, and whether `--content` was set. Refuse to verify output whose command is unknown.
2. Re-run `./search.js` with the same query and flags, and compare the two outputs block by block: count, order, Title, Link, and Snippet for each `--- Result N ---` block.
3. Check the result count against the requested `-n` value (default 5). If fewer blocks were reported than returned, flag the missing ones by number.
4. For each link the answer relies on, run `./content.js` on that URL and confirm the page's own title and opening text match the result's Title and the quoted content.
5. Where `--content` markdown is quoted, confirm a distinctive sentence from the quote appears in the `./content.js` extraction of the same URL, not merely in the snippet.
6. Mark every claim that rests only on a Snippet as snippet-sourced in the verdict evidence; do not let it pass as page-verified.
7. For time-sensitive claims (prices, versions, statuses), open the linked page content and compare its date or version markers against what the result block implied.
8. Confirm no result block was reordered, merged, or split between the raw output and the reported version.

9. Cross-check one factual claim from the results against a second, independent source the search did not return, and record whether the Brave result agrees.
10. Keep the raw search output with the report, so a later reader can repeat this comparison without trusting the summary of it.

## Verdict form

`BRAVE-SEARCH-VERIFY: PASS` or `BRAVE-SEARCH-VERIFY: FAIL <mode> <evidence>`, with fields: query, flags (-n and --content), blocks checked, links re-extracted, mismatches found.

## Worked example

An example run: an agent searches `./search.js "widget firmware 2.4 release notes" -n 10 --content` and reports that version 2.4 "adds offline mode," quoting the content block of Result 3. The checker re-runs the search, then runs `./content.js` on Result 3's link. The live page is the 2.3 notes; the offline-mode sentence appears only in Result 7, a different vendor's page. Verdict: FAIL content-from-wrong-page, evidence naming Result 3's link and the page where the sentence actually appears.

## Limits

This checker cannot verify that Brave's index itself is accurate or complete; it verifies that the reported output faithfully matches what the API returned and what the linked pages contain at check time. It cannot detect a page that changed between the original search and the re-run, beyond noting the difference. Ranking quality and source trustworthiness are judgment calls outside this procedure.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "brave-search-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
