---
name: blogwatcher-verification-checker
description: Use when an agent has run Blogwatcher (blogwatcher by steipete) and its output is about to be trusted: verifies that the tracked blog list, scan counts, and article read state match the live feeds and the blogwatcher CLI's own listings. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside blogwatcher; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: blogwatcher
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Blogwatcher Verification Checker

Blogwatcher tracks blogs and RSS or Atom feeds through the `blogwatcher` CLI. An agent adds sources with `blogwatcher add`, lists them with `blogwatcher blogs`, scans for updates with `blogwatcher scan`, lists found items with `blogwatcher articles`, and marks items read with `blogwatcher read` or `blogwatcher read-all`. The scan output is small and easy to trust at a glance, which is exactly why it deserves a second look: a scan that silently missed a feed, double counted a post, or marked the wrong article read will shape every briefing built on it, and nothing in the output itself says so.

## What the subject claims

- It tracks blogs and RSS/Atom feeds, installed with `go install github.com/Hyaxia/blogwatcher/cmd/blogwatcher@latest`.
- `blogwatcher scan` reports per blog a source type and counts, in the form "Source: RSS | Found: 4 | New: 4", plus a total line such as "Found 4 new article(s) total!".
- `blogwatcher blogs` lists each tracked blog with its name and URL, as in the xkcd example showing `URL: https://xkcd.com`.
- Articles are managed by number: `blogwatcher read 1` marks one article read and `blogwatcher read-all` marks all of them read.
- Flags and options for each command are discoverable through `blogwatcher <command> --help`.

## Failure modes this checker watches

**Missed feed, reported as quiet.** A feed URL that moved, now redirects to an error page, or stopped publishing valid RSS can scan without complaint and report zero new items. The agent then reports "no updates" when the truth is "the watcher is blind on that source", and a real post is never seen.

**Found and New counts conflated.** The scan line carries two different numbers, Found and New. Reporting Found as the number of new articles inflates the update count, and a briefing built on it announces old posts as fresh news.

**Read state applied to the wrong article.** Articles are addressed by position number, so `blogwatcher read 1` marks whatever currently sits at position 1. If a scan landed between listing and marking, the number points at a different article, and an unread post is silently filed as read.

**Duplicate or phantom tracked blogs.** Adding the same blog twice under slightly different names or URLs makes one source count twice in scans, while a blog the agent believes it added may never have been added at all. Both errors pass unnoticed until counts stop matching the feed.

**Stale scan presented as current.** Scan output from an earlier run can be quoted after the feeds have moved on. Because the output carries no timestamp in the quoted form, yesterday's "4 new" can be presented as today's state of the blogs.

**Removal and rename confusion.** `blogwatcher remove "My Blog"` works by name, so two blogs with similar names invite removing or reporting on the wrong one. A scan summary that names blogs loosely, without the URLs from `blogwatcher blogs`, can attribute one blog's articles to another.

## Procedure

1. Re-run `blogwatcher blogs` yourself and compare the tracked list, names, and URLs against the list the subject's output claims. Any blog present in one and absent in the other is a finding.
2. For each blog in the report, fetch the feed URL directly and count the items the feed itself currently contains. Compare that count with the scan's Found figure for that blog.
3. Check the scan arithmetic: the per blog New figures must sum to the reported total of new articles, and New must never exceed Found for any single blog.
4. Before accepting any read or read-all claim, re-run `blogwatcher articles`, confirm which article each position number currently denotes, and confirm the marked items are the ones the report names.
5. Confirm the scan being quoted was run in this session. If the output cannot be tied to a fresh `blogwatcher scan`, treat it as stale and require a new scan.
6. Spot check one claimed new article: open its link from the feed and confirm it exists, its title matches, and its publication date is consistent with it being new since the previous scan.
7. Refuse any summary that reports new article counts without naming the blogs they came from, since per blog reconciliation is then impossible.

8. Check removals and renames: confirm every blog the report says was removed is absent from `blogwatcher blogs`, and that no similarly named blog was removed in its place.
9. Record the scan time and the CLI output you reconciled against, so a later reader can tell which scan the verdict belongs to.

## Verdict form

`BLOGWATCHER-VERIFY: PASS` or `BLOGWATCHER-VERIFY: FAIL <mode> <evidence>`, with fields: blogs checked, per blog Found and New reconciled against the live feed, read state items confirmed, and the evidence for any failure.

## Worked example

An example run: an agent reports that a scan of three tracked blogs found 6 new articles, 4 of them from a project blog. The checker re-runs `blogwatcher blogs` and finds only two blogs tracked; the project blog was never added. Fetching the two real feeds reconciles to 2 new articles, not 6. Verdict: FAIL phantom tracked blog, evidence being the `blogwatcher blogs` listing and the feed item counts. The 6 new claim never reaches the briefing.

Notice what the example turns on: nothing in the scan output itself
was false in isolation. The failure was a mismatch between the
watcher's state and the story told about it, which is why this
checker always reconciles two independent views, the CLI's own
listings and the feeds as served, before any number is trusted.
A scan that survives both views has earned its place in a briefing.

## Limits

This checker cannot verify that a feed's own contents are true, only that the watcher's counts and state match the feed as served. It cannot recover articles a feed dropped from its item list before any scan saw them, and it cannot tell whether a post the feed calls new was actually published earlier and only just added to the feed.

It also cannot judge whether a blog was worth tracking in the first place,
and it cannot detect articles that a feed published and withdrew between
two scans. Where the CLI's own state files are unavailable and only a
quoted summary survives, reconciliation against the live feeds is still
possible, but read state claims become unverifiable and must be reported
as such rather than passed.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "blogwatcher-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
