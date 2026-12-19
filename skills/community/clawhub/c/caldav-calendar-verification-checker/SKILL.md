---
name: caldav-calendar-verification-checker
description: Use when an agent has run Caldav Calendar (caldav-calendar by asleep123) and its output is about to be trusted: it verifies that vdirsyncer actually synced before and after the change, that khal list output matches the local .ics files, and that created or edited events carry the right date, time, calendar, and UID. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside caldav-calendar; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: caldav-calendar
  subject-publisher: asleep123
  subject-version: 1.0.1
---

# Caldav Calendar Verification Checker

Caldav Calendar syncs CalDAV calendars from providers such as iCloud, Google, Fastmail, and Nextcloud to local
`.ics` files with vdirsyncer, and reads and writes those files with khal. The workflow is sync first with
`vdirsyncer sync`, query with `khal list` or `khal search`, create with `khal new`, edit interactively with
`khal edit`, then sync again to push changes back to the server. Because the local copy and the server copy
are two different states joined by a sync step, an agent can easily report the local state as if it were the
calendar's truth, or create an event that never leaves the machine. This checker compares the claim against
the synced files before a schedule answer counts.

## What the subject claims

- "Always sync before querying or after making changes" with `vdirsyncer sync`.
- `khal list` shows today by default, and accepts ranges such as `khal list today 7d` and explicit dates, with
  `-a` selecting a specific calendar.
- `khal new 2026-01-15 10:00 11:00 "Meeting title"` creates an event, with `::` separating the title from a
  description, and a sync afterwards pushes it to the server.
- `khal search` finds events by text and supports `--format` with placeholders including `{start-date}`,
  `{title}`, `{calendar}`, and `{uid}`.
- khal caches events in `~/.local/share/khal/khal.db`, and deleting that cache is the documented fix when data
  looks stale after syncing.
- Setup pairs a vdirsyncer config at `~/.config/vdirsyncer/config` with a khal config at
  `~/.config/khal/config`, with `vdirsyncer discover` run the first time only.

## Failure modes this checker watches

**Answer read before sync.** If the agent queries khal without running `vdirsyncer sync` first, the answer
reflects the last sync, not the calendar. Events added on a phone or by another client are invisible, and the
agent reports a free slot that is actually booked.

**Created locally, never pushed.** A `khal new` writes a local `.ics` file. If the follow-up sync is skipped
or fails, the event exists only on this machine while the agent tells the user it is on their calendar, and it
never reaches the provider or their other devices.

**Stale khal cache.** The document itself warns that khal's cache at `~/.local/share/khal/khal.db` can serve
old data after a sync. A list read from a stale cache can show deleted events or miss new ones, and the output
looks authoritative either way.

**Wrong calendar or wrong time.** Events can land on the default calendar instead of the intended one when
`-a` is omitted, and times can shift when a date range, an all-day form, or a locale timeformat is misread.
The event exists, which makes the error quiet, but it exists in the wrong place or at the wrong hour.

**Interactive edit drift.** `khal edit` works through a menu (s, d, t, l, D, n, q) and steps through every
match for a search term. An edit or a `D` delete can land on the wrong match, and a session closed with `q`
mid-list can leave later matches half reviewed while the agent reports all of them handled.

**Conflict resolution hiding a change.** The example config sets `conflict_resolution = "a wins"` for the
iCloud pair. When the same event changed in two places, sync resolves it by discarding one side, and a plain
list afterwards gives no sign anything was lost.

## Procedure

1. Establish the sync evidence: confirm `vdirsyncer sync` ran before the query and after any create or edit,
   and that it completed without errors. No sync output, no trust.
2. Re-run `khal list` for the exact range in question, with an explicit `--format` of `{start-date}
   {start-time}-{end-time} {title} | {calendar} | {uid}`, and compare each claimed event against a line in
   that output.
3. Cross-check at least the changed events against the local `.ics` files under the vdirsyncer storage path.
   The UID, start, end, and summary in the file must match the khal output and the claim.
4. For a created event, verify the second sync happened after the file's modification time, so the event was
   eligible to reach the server. If sync status cannot be shown, report the event as local only.
5. If list output and the `.ics` files disagree, suspect the cache: note `~/.local/share/khal/khal.db`, have
   it removed per the subject's own instructions, and re-read before issuing a verdict.
6. For edits and deletes, list the full match set for the search term and confirm exactly which UID changed or
   disappeared. Refuse a verdict based on the first match alone.
7. Check the calendar name on every verified event. An event on the default calendar that was requested for a
   named calendar such as Work fails, even if the time is right.
8. Refuse to describe an event as "on your calendar" when only local state was verified. Say which layer was
   checked: local files, or server after sync.

## Verdict form

`CALDAV-CALENDAR-VERIFY: PASS` or `CALDAV-CALENDAR-VERIFY: FAIL <mode> <evidence>` with fields: range checked, sync evidence, event UID, calendar, and the layer verified (local or post-sync).

## Worked example

Example run: an agent creates "Dentist" for tomorrow at 14:00 with `khal new` and tells the user it is booked,
but never runs the second `vdirsyncer sync`. The checker finds the event in `khal list` and in a local `.ics`
file, yet no sync after the file's write time. Verdict: `CALDAV-CALENDAR-VERIFY: FAIL created-never-pushed
uid=<uid> layer=local-only`. The fix is one sync, then a re-check, before the booking is reported as real.

## Limits

This checker can compare local files, khal output, and sync evidence. It cannot log in to the provider to
confirm server state independently, and it cannot see changes made on other devices after the last sync. It
verifies that events match their claims, not that the user should hold the meeting, and it does not judge
timezone choices the user made deliberately.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "caldav-calendar-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
