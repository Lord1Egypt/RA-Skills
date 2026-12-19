---
name: clawddocs-verification-checker
description: Use when an agent has run Clawdbot Documentation Expert (clawddocs by nicholasspisak) and its output is about to be trusted: verifies that cited doc paths, config snippets, and source URLs match the live Clawdbot documentation and that the answer came from the page it claims. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside clawddocs; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: clawddocs
  subject-publisher: nicholasspisak
  subject-version: 1.2.2
---

# Clawdbot Documentation Expert Verification Checker

Clawddocs answers Clawdbot questions from the official documentation. It routes a question through a decision tree (setup questions to `providers/` or `start/`, configuration to `gateway/` or `concepts/`, automation to `automation/`), searches with scripts such as `./scripts/search.sh` and `./scripts/fetch-doc.sh`, offers ready config patterns from `snippets/common-configs.md`, and is told to cite the source URL at `https://docs.clawd.bot/<path>`. A fluent answer with a plausible snippet can still rest on the wrong page, a stale cache, or a setting the docs never named, and the user will paste that config into a live gateway. That is why the answer gets checked against the docs themselves before it counts.

## What the subject claims

- A decision tree maps question types to doc areas, for example "How do I set up X?" to `providers/` or `start/`, and "How do I automate X?" to `automation/cron-jobs` or `automation/webhook`.
- Search and fetch run through named scripts: `./scripts/sitemap.sh`, `./scripts/search.sh discord`, `./scripts/fetch-doc.sh gateway/configuration`, and `./scripts/recent.sh 7` for recently updated docs.
- The cached sitemap carries a "1-hour TTL", and `./scripts/cache.sh refresh` forces a refresh.
- Config answers draw on `snippets/common-configs.md`, covering provider setup, gateway configuration, retry settings, cron jobs, and skills configuration.
- Its workflow ends with "Cite the source URL when answering", with links of the form `https://docs.clawd.bot/<path>`, and its worked example answers a Discord mention question with the `requireMention` setting from `providers/discord`.

## Failure modes this checker watches

**Right answer, wrong page.** The decision tree sends a question to a category, but categories overlap: a Discord mention setting lives under providers, while a similar sounding gateway option may not exist. An answer that cites a real page which does not contain the claimed setting sends the user editing the wrong config section.

**Snippet drift.** A snippet from `snippets/common-configs.md` or from memory may no longer match the current doc page, because the docs moved and the snippet did not. The user pastes a retired key into a current gateway and the setting silently does nothing.

**Stale cache presented as current.** The skill itself notes the sitemap cache has a 1-hour TTL and offers `recent.sh` and `track-changes.sh` precisely because docs change. An answer built on an unrefreshed cache can describe last month's configuration surface as today's.

**Invented setting names.** Config keys are easy to hallucinate in a plausible shape, as the worked example's `requireMention` shows how specific a real key looks. A fabricated key fails silently in a JSON config, so the user believes a behavior is set when nothing is.

**Version blind answers.** The skill ships version tracking (`track-changes.sh snapshot`, `since 2026-01-01`), which means answers can depend on which doc version was read. Advice correct for one Clawdbot version can be wrong for the version the user runs, and an answer that never states its source version hides that risk.

**Answer assembled from search titles.** The search scripts return titles and paths before any page is fetched. An answer that paraphrases a search result listing without running `fetch-doc.sh` can be fluent, plausible, and entirely ungrounded in the page it cites.

## Procedure

1. Take every doc path the answer cites and fetch that page at `https://docs.clawd.bot/<path>` directly. Confirm the page exists and contains the setting, command, or procedure the answer attributes to it.
2. Compare any config snippet in the answer key by key against the fetched page and against `snippets/common-configs.md`. Flag any key present in the answer but absent from both sources.
3. Check cache freshness: note whether the answer relied on the cached sitemap, and if the question concerns recent changes, require evidence from `./scripts/recent.sh` or a fresh fetch rather than the cache.
4. Re-run the routing: state which decision tree branch the question belongs to and confirm the cited page sits in that branch's area. A citation from an unrelated category needs explicit justification.
5. For any claim of the form "the docs say X changed", require the version tracking evidence, such as a `track-changes.sh since` output or a dated page, and record which doc state the answer rests on.
6. Confirm every URL in the answer resolves and that quoted phrases appear on the page they are quoted from, not merely on a neighboring page.
7. Refuse config advice that ships without at least one fetched doc page behind it. Search result titles alone are not a source.

8. Confirm the answer's procedure steps appear in the cited doc in the same order of operations, not merely on the same page in an unrelated section.
9. Check any claim about what changed recently against `./scripts/recent.sh` output for the stated window, rather than against the answer's own summary of it.

## Verdict form

`CLAWDOCS-VERIFY: PASS` or `CLAWDOCS-VERIFY: FAIL <mode> <evidence>`, with fields: question, decision tree branch used, doc paths fetched, snippet keys reconciled, cache state, and the evidence for any failure.

## Worked example

An example run: an agent answers a question about making a Discord bot respond only when mentioned, supplying a snippet with `requireMention` and citing `providers/discord`. The checker fetches that page and finds the setting present, then checks the rest of the snippet and finds a second key, presented as a guild default, that appears neither on the page nor in `snippets/common-configs.md`. Verdict: FAIL invented setting name, evidence being the fetched page text and the snippet diff. The user gets the one verified key, not the pair.

The pattern generalizes beyond one snippet. Documentation answers
fail at the seams: between the search listing and the page, between
the snippet file and the current docs, between the cached sitemap
and today's documentation. This checker works those seams in order,
because a config the user pastes into a live gateway deserves the
same care as code shipped to production.

## Limits

This checker verifies answers against the documentation as served at check time. It cannot verify that following the docs will produce the desired behavior in the user's own gateway, which depends on their version and environment, and it cannot judge whether the user asked the right question, only whether the answer matches the docs it claims to rest on.

It also cannot detect documentation errors themselves: if the official
page is wrong, this checker will certify an answer that faithfully
repeats the error, and the finding belongs upstream with the docs.
Where the scripts cannot run in the checking environment, direct page
fetches at the cited URLs are the fallback evidence, and a verdict
resting on them should say so.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "clawddocs-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
