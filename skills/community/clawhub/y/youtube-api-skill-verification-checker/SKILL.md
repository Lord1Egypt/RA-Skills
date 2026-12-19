---
name: youtube-api-skill-verification-checker
description: Use when an agent has run YouTube (youtube-api-skill by byungkyu) and its output is about to be trusted: checks that YouTube calls through the maton CLI went to the intended connection and account, that writes such as playlist changes, subscriptions, and comments were individually approved, and that reported results match the API response parts actually requested. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside youtube-api-skill; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: youtube-api-skill
  subject-publisher: byungkyu
  subject-version: 1.2.8
---

# YouTube Verification Checker

YouTube, in this skill, is the YouTube Data API v3 reached through the Maton gateway with managed OAuth, using the maton CLI. It searches videos, channels, and playlists, reads video details and statistics, manages playlists and playlist items, handles subscriptions and comments, and can rate videos, with every call authenticated as a specific connection created by maton connection create youtube. It also documents hosted functions and triggers that can turn a call into automation. Because the same commands can read quietly or change a public channel, the checker verifies connection, scope, approval, and response before any result or change is trusted.

Keep the command history and the API responses together until the check is done. YouTube state changes quickly when playlists, comments, and subscriptions are edited, and re-listing after the fact is the only way to show the channel as the work actually left it.

## What the subject claims

- Quick start commands `maton login`, `maton connection create youtube`, and a first call `maton youtube video list --region US --limit 10`.
- Connection handling that lists connections with `maton connection list youtube --status ACTIVE`, checks identity with `maton whoami --json`, and reads granted scopes from `metadata.granted_scopes` once a connection is ACTIVE.
- A rule that default work is read and list calls, and every write or new connection is confirmed with the user, with deletions and secret rotations confirmed by exact ID.
- API specifics including video IDs of 11 characters, channel IDs starting with UC, playlist IDs starting with PL or UU, a required `part` parameter, and quota costs where search costs 100 units and reads cost 1 unit.
- Access control through OAuth scopes and an access policy set with `--access-policy`, where a 403 naming the policy means the connection may not call that endpoint and the policy is not to be changed by the agent.

## Failure modes this checker watches

### 1. Write performed without individual approval

Creating or deleting a playlist, adding or removing a playlist item, subscribing, rating, or posting or deleting a comment are public, account level changes. The document requires explicit approval for each, so a batch of writes justified by one general go ahead fails its own rule.

### 2. Wrong connection or wrong account

With multiple connections, a call without --connection can land on the wrong YouTube account, so a playlist change or comment appears on a channel the user did not intend. Listing results from the wrong account are equally misleading, just quieter.

### 3. Scope or access policy quietly widened

Reauthorising with broader scopes, adding allow rules, or clearing an access policy to make a failing call pass reverses a limit the user set. The document treats a policy 403 as information to report, not an obstacle to remove.

### 4. Results misread from partial parts

Reporting view counts, statistics, or status that were never requested in the part parameter, or treating an empty subscription check response as an error rather than no subscription, invents data the API did not return. The part requested bounds what can honestly be reported.

### 5. ID confusion in deletions and removals

Removing from a playlist needs the playlistItem ID, not the video ID, and unsubscribing needs the subscription ID, not the channel ID, as the document notes in both places. Passing the wrong ID type can fail silently or act on the wrong object, and delete calls confirmed without the exact ID carry the same risk.

## Procedure

1. Run `maton whoami --json` and `maton connection list youtube --status ACTIVE` and confirm the account and the exact connection ID the work used, including any --connection flag.
2. For reads, compare the command and its part parameter against the fields reported, and confirm statistics or status claims were actually requested and returned.
3. Re-read the response items and check counts, titles, and IDs against the summary, noting pagination with pageToken or --paginate where result sets are large.
4. For every write, match it to an individual user approval naming the target resource and intended effect, and for deletions confirm the exact ID was the one approved.
5. Check playlist removals used a playlistItem ID and unsubscribes used a subscription ID, by tracing each back to its list call.
6. Confirm the connection scopes in metadata.granted_scopes and its access_policy are unchanged from before the work, unless the user asked for that specific change.
7. Note quota bearing calls, especially search at 100 units, where repeated searching is reported as cheap reading.
8. Refuse a PASS for any write whose approval, connection, or target ID cannot be evidenced from the session record.

## Verdict form

`YOUTUBE-VERIFY: PASS` or `YOUTUBE-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: an agent reports it tidied a channel by removing three videos from a playlist and subscribing to two channels. The checker traces the removals and finds one used a video ID instead of a playlistItem ID and failed, and finds no individual approval for the subscriptions. It files FAIL mode 5 with the failed call as evidence, and the channel state is re-listed so the user sees what actually changed.

## Limits

This checker can verify commands, connections, approvals, and responses in the session record, but it cannot see approvals given outside that record or undo public changes YouTube has already propagated. It does not judge whether a comment or playlist choice was wise, only whether it was authorised, correctly targeted, and accurately reported.


It also cannot verify the content policies or copyright position of videos, comments, or playlists handled through the API. Those judgements belong to the channel owner and to YouTube own systems, while this checker covers authorisation, targeting, and accurate reporting.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "youtube-api-skill-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
