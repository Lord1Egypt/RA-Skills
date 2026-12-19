---
name: prismfy-search-verification-checker
description: Use when an agent has run Prismfy Web Search | Free Google (prismfy-search by uroboros1205) and its output is about to be trusted: verifies that the engine named in the answer is the engine actually queried, that time and domain filters were applied, that cached results are disclosed as cached, and that quota claims match search.sh --quota. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside prismfy-search; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: prismfy-search
  subject-publisher: uroboros1205
  subject-version: 1.3.8
---

# Prismfy Web Search Verification Checker

Prismfy Search routes web queries through a bundled `search.sh` helper to the Prismfy API, across engines such as `brave`, `google`, `reddit`, `github`, `arxiv`, and `hackernews`, with `--time`, `--domain`, and `--page` filters and a `--quota` check against the `PRISMFY_API_KEY`. Its output is a set of results with titles, URLs, snippets, and an engine attribution, often summarized into an answer. Search results get quoted as fact downstream, so a wrong engine, a dropped filter, or a stale cached page presented as live can mislead every step that follows. This checker verifies the result set against the command that supposedly produced it.

The evidence for this checker is the raw `search.sh` output, kept beside the polished answer. Titles, URLs, snippets, engine attributions, and any cached flag all live in that raw output, and an answer that cannot be laid beside it has nothing to be checked against.

## What the subject claims

- Search runs through the helper with a stated shape: `bash search.sh [--engine X] [--engines X,Y] [--time X] [--domain X] [--page N] <query>`.
- The engine table marks which engines are free: `brave` and `google` (with limits) are free, while `reddit`, `github`, `arxiv`, and `hackernews` are paid, and the default with no engine flag "uses `brave` + `yahoo` in parallel".
- "Cached results are free": a repeated recent query returns instantly without using quota, and the output carries a cached result line that should be mentioned to the user.
- Results "come back with title, URL, snippet, and which engine found it", and `bash search.sh --quota` shows the plan, searches used, searches remaining, and when the quota resets.
- Error states are named: a 401 means the key should start with `ss_live_`, and "Engine not available on your plan" means the chosen engine is outside the current plan.

- The implementation steps require the agent to answer the underlying question using the content, list sources with titles and URLs, and summarize discussion sentiment for Reddit and Hacker News results rather than pasting raw snippets.

- Setup is verifiable in one step: `bash search.sh --quota` should show the plan, searches used, and searches remaining once `PRISMFY_API_KEY` is set.
- The troubleshooting section ties a 401 to the key format: keys start with `ss_live_` and are "shown only once", so a lost key means creating a new one in Dashboard, API Keys.
- Natural language requests are first class: the document shows conversational asks mapped to engines, such as searching Reddit for opinions and GitHub for repos.

## Failure modes this checker watches

**Engine substitution presented as the requested engine.** An agent asked for Reddit opinion or an arXiv paper may quietly fall back to the free default engines and present general web results as community or academic findings. The sentiment summary then describes sources that were never queried.

**Filter dropped in transit.** A `--time week` or `--domain docs.python.org` constraint can be lost between the natural language request and the `search.sh` invocation, returning older or off-domain results that look responsive but answer a different question.

**Cached result presented as live.** The subject says cached results are free and flagged. If the flag is stripped in the summary, a user can act on a result set that predates a release, a price change, or a news event while believing it is current.

**Quota claims without the quota check.** Statements about searches remaining are only grounded in `search.sh --quota`. An answer that asserts quota, or blames quota for an empty result, without that output is guessing about the account state.

**Snippet promoted to fact.** The helper returns snippets, which are fragments chosen by the engine. A summary that treats a snippet as the page's full claim, especially for GitHub repos or arXiv abstracts the subject tells the agent to summarize, can invert what the source says.

**Plan boundary crossed silently.** Several engines are paid-only. If a run reports results from `reddit` or `arxiv` while the account is on the free tier, either the engine label is wrong or the results came from somewhere else. The subject names the exact error, "Engine not available on your plan", and a result set that never surfaced it while claiming a paid engine deserves suspicion.

## Procedure

1. Recover the exact `search.sh` invocation behind the answer: engine flags, time filter, domain, page, and query text. Compare it with what the user asked for.
2. Check the engine attribution on each result against the invocation. If the answer claims a paid engine, confirm the plan allows it; if it claims the default, expect brave and yahoo attributions.
3. Confirm every requested filter appears in the invocation. A missing `--time` or `--domain` is a fail, not a detail.
4. Look for the cached result line in the raw output. If present, confirm the presented answer discloses that the results were cached and free.
5. For any quota statement, run or read `bash search.sh --quota` and compare plan, used, and remaining figures exactly.
6. Open at least one cited URL per engine used and confirm the title and snippet match the source, and that any summary of a discussion, repo, or abstract is supported by the page itself.
7. Refuse to pass an answer whose results carry no engine attribution, since the subject guarantees attribution on every result.

8. Where the answer summarizes sentiment or an abstract, keep the raw result list beside the summary and check that every claim in the summary traces to a listed result, not to the agent's prior knowledge of the topic.

9. Keep the raw output, including any error lines, with the answer; an error line that was retried away still belongs in the record of how the results were obtained.
10. If two engines disagree on a fact the answer depends on, name the disagreement in the answer instead of silently picking one.
11. Check the page parameter when the answer cites deep results: a claim drawn from page 2 should show `--page 2` in the invocation.

## Verdict form

`PRISMFY-SEARCH-VERIFY: PASS` or `PRISMFY-SEARCH-VERIFY: FAIL <mode> <evidence>` with fields: query, engines invoked, filters applied, cached (yes/no), quota figures checked (yes/no), sources opened.

## Worked example

An example run: an agent is asked to search Reddit for opinions on Bun versus Node and reports a balanced summary of Reddit sentiment. The checker recovers the invocation and finds no `--engine reddit` flag; the run used the free default pair, and the results are blog posts. The checker issues FAIL engine-substitution, evidence: invocation lacks the reddit engine while the answer attributes opinions to Reddit. The answer is rerun with the correct engine or relabeled before it is trusted. The corrected run, on the paid plan, returns results actually attributed to the reddit engine, and the summary is rewritten from those threads before it is passed on.

The checker also notes the cached flag was present on the corrected run's first query and missing from the summary, a second, smaller correction recorded with the first.

## Limits

This checker verifies that the invocation, attribution, filters, and quota statements match the output. It cannot judge whether the engines themselves indexed the web correctly, cannot see results beyond the page returned, and cannot verify anything about the Prismfy service beyond what `search.sh` reports. It also cannot tell whether a result was cached by Prismfy or freshly fetched beyond the flag the helper prints, and it cannot audit searches run outside `search.sh` in the same task.

Engine quality differs by topic in ways a single check cannot map. This checker can show that the engine named was the engine used; whether that engine is the best witness for a given question stays a judgment call for the agent and the user.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "prismfy-search-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
