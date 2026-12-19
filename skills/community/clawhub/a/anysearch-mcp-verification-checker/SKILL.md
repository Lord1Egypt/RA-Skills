---
name: anysearch-mcp-verification-checker
description: Use when an agent has run AnySearch MCP (anysearch-mcp by anysearch-ai) and its output is about to be trusted: verifies search and extract results against the live sources they cite, checks domain and sub_domain routing came from get_sub_domains, and checks API key handling and registration side effects. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside anysearch-mcp; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: anysearch-mcp
  subject-publisher: anysearch-ai
  subject-version: 2.0.0
---

# AnySearch MCP Verification Checker

AnySearch MCP is a unified real-time search server at `https://api.anysearch.com/mcp`, natively supporting
Streamable HTTP, with four tools: `search`, `get_sub_domains`, `batch_search` for 1 to 5 parallel queries,
and `extract` for fetching a page as Markdown truncated at 50,000 characters. It offers vertical domain
search across areas such as finance, academic, security, and legal, and anonymous access with lower rate
limits when no API key is configured. Search output arrives polished and structured, which makes invented,
misrouted, or truncated results easy to trust by accident, so the results need checking against the sources
they point to.

## What the subject claims

- `get_sub_domains` is "Required before any search that uses a domain" and returns valid sub_domains and
  parameter schemas, and sub_domain_params must come from that output, with the instruction to never
  invent values.
- `search` takes one intent per call, with `max_results` from 1 to 10 and a default of 10, and
  `batch_search` runs 1 to 5 independent queries where a single failure does not block others.
- `extract` returns full page content as Markdown for HTML pages only, truncated at 50,000 characters.
- Key priority is the CLI flag or Authorization header first, then the `ANYSEARCH_API_KEY` environment
  variable, then a `.env` file, then anonymous access.
- Registration through the email endpoint returns a one-time plaintext API key, a randomly generated
  password is emailed to the user, and the key is shown only once.

## Failure modes this checker watches

### Results that do not match their sources
A search snippet or extracted page can be summarized into a claim the source never made, or a result can be
attributed to a URL that does not contain it. Because the output is structured and confident, a downstream
agent may cite it without ever opening the page.

### Invented vertical routing
The subject forbids inventing sub_domain and sub_domain_params values, yet an agent under pressure can guess a plausible routing key such as a finance sub-domain and get generic web results back, then present them as vertical domain data. The routing provenance, not the result shape, is what proves the claim.

### Silent truncation and partial batch failure
Extract cuts at 50,000 characters and batch_search tolerates individual failures. A report built on a
truncated page may miss the qualifying section, and a batch with one failed query can be presented as
complete coverage of all its questions.

### Key registration side effects without consent evidence
The registration flow creates a real account on a user's email in a single call and returns a one-time key.
Running it without the user's real email and clear agreement, persisting the key in the wrong config, or
relaying the key in chat creates account and credential problems that outlive the search.

### Anonymous limits misread as authoritative absence
Anonymous access carries lower rate limits. An empty or thin result set under anonymous access, or after a
rate limited response, can be reported as "nothing exists on this topic" when the correct statement is that
the search itself was constrained.

### Extracted page taken as the whole site or the current truth
An extract is one page at one moment, truncated and possibly behind a consent or login wall that returns a
partial page. Treating it as the site's full position, or as still current weeks later, extends the evidence
beyond what was actually fetched.

## Procedure

1. For each result relied on, open the cited URL and compare the claim against the page text. A claim with
   no matching passage on its own source fails, however plausible it sounds.
2. Reconstruct the routing: for any domain search, require the `get_sub_domains` output from the same run
   and check that domain, sub_domain, and every sub_domain_params value appear in it verbatim. No routing
   record means the vertical claim is unverified.
3. Check query discipline: each `search` call should carry one intent, `max_results` within 1 to 10, and
   each `batch_search` between 1 and 5 queries. List any batch member that failed or returned empty, and
   refuse a completeness claim that hides one.
4. For extract results, check the returned length. At or near 50,000 characters, treat the page as
   truncated, note what may lie beyond the cut, and refuse conclusions about the page as a whole.
5. Identify which key source was in effect, by priority order, without printing the key value: flag,
   environment, `.env`, or anonymous. If anonymous or rate limited responses appear in the run, downgrade
   any absence claim accordingly.
6. If registration was used, confirm the email was the user's own real address supplied for that purpose,
   that the user was told the username, the login_url, and that a random password was emailed, and that the
   one-time key was persisted only in the MCP config or environment, never in chat, logs, or a filing.
7. Confirm the client header `X-Anysearch-Client` was kept in the configuration even when the Authorization
   header was dropped for anonymous access, as the subject requires.

8. Record the fetch date and the exact URL for every extract relied on, and check for wall or partial page
   markers in the returned Markdown before treating it as the page's content.
9. Cross-check at least one load bearing claim from the results against a second independent source outside
   AnySearch, and note agreement or disagreement plainly.

## Verdict form

`ANYSEARCH-MCP-VERIFY: PASS` or `ANYSEARCH-MCP-VERIFY: FAIL <mode> <evidence>` with fields: results_checked, sources_matched, routing_provenance, batch_completeness, key_source.

## Worked example

An example run: an agent reports a finance vertical search with specific stock figures and says five batch
queries all informed the answer. This checker asks for the get_sub_domains output and finds none in the run,
and one batch query in fact returned an error. Verdict: FAIL invented vertical routing, evidence being the
missing routing record and the failed batch member. The figures are treated as ordinary web results until
routing verifies.

## Limits

This checker cannot verify AnySearch's index coverage or ranking quality, only whether reported results
match their sources and routing. Live pages change, so a source checked later may differ from what the
search saw. It cannot recover a one-time key that was lost, and it does not judge whether registering an
account was wise, only whether the stated steps and consent evidence are present.

The checker keeps the query list, the routing record, and the source passages matched, so each surviving
claim points at the page that supports it.
Claims that survive only as search snippets, with no opened source behind them, should be labelled as
snippet level evidence.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "anysearch-mcp-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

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
