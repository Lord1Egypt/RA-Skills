---
name: sonoscli-verification-checker
description: Use when an agent has run Sonoscli (sonoscli by steipete) and its output is about to be trusted: verifies that playback, volume, and grouping commands reached the speaker the user named, that post-command status confirms the intended state rather than the assumed one, and that discovery or SSDP fallbacks did not silently retarget a different room. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside sonoscli; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: sonoscli
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Sonoscli Verification Checker

Sonoscli controls Sonos speakers on the local network through the `sonos` CLI: `sonos discover` finds
speakers, `sonos status --name "Kitchen"` reports state, and `sonos play`, `pause`, `stop`, `sonos volume
set 15`, grouping commands, favorites, queue operations, and Spotify search via SMAPI change what a
household hears. Speaker control fails in a particular way: commands are fire-and-forget from the agent's
side, rooms have similar names, and a command that landed on the wrong speaker or no speaker still produces
a confident report. This checker confirms state on the actual device after the command, before the report
counts.

## What the subject claims

- Discovery and control run through the `sonos` binary, starting with `sonos discover` and `sonos status
  --name "Kitchen"`.
- Playback control is `sonos play|pause|stop --name "Kitchen"` and volume is `sonos volume set 15 --name
  "Kitchen"`.
- Grouping is managed with `sonos group status|join|unjoin|party|solo`.
- Favorites and queue work through `sonos favorites list|open` and `sonos queue list|play|clear`.
- Spotify search goes "via SMAPI" with `sonos smapi search --service "Spotify" --category tracks "query"`,
  and Spotify Web API search is optional, requiring `SPOTIFY_CLIENT_ID/SECRET`.
- "If SSDP fails, specify `--ip <speaker-ip>`" as the discovery fallback.

## Failure modes this checker watches

**Wrong-room landing.** The command targeted a speaker whose name resembles the intended one, or a stale
`--ip` address now assigned to a different speaker, so music started or stopped in the wrong room. In a home
this wakes a child, silences a gathering, or plays content where it was never wanted, while the report names
the room the user asked for.

**Assumed state.** The agent reports "playing" or "volume set to 15" from the command it sent, without
reading status back. The speaker was offline, grouped to a coordinator that ignored the command, or queued
something else entirely, and the report describes intent rather than fact.

**Group side effects.** A `group join`, `party`, or `solo` changed the grouping for speakers outside the
request, or a volume or playback command sent to one member actually applied through the group coordinator
to every room in the group. The blast radius of a group command is the group, not the named speaker.

**Queue and favorite mismatch.** `sonos queue play` or `favorites open` started a different entry than the
one reported, because the list shifted or an index was taken from an earlier listing. The user hears the
wrong album, playlist, or radio station and is told it is the right one.

**Volume overshoot.** A relative or mis-scaled volume change set a level far from the intended one, or a
`volume set` landed while the household was asleep. Volume errors are the loudest kind, literally, and the
least forgivable at night.

## Procedure

1. Before trusting any report, run `sonos discover` and record the current name-to-address mapping. Confirm
the speaker named in the report exists in discovery with that exact name; a name matched by approximation is
a FAIL on wrong-room landing.
2. Run `sonos status --name "<speaker>"` after the command and compare the reported playback state, current
track or source, and volume against the claim. Any field taken from the command rather than from status is
unverified; a contradiction is a FAIL on assumed state.
3. If the `--ip` fallback was used, confirm the address from the fresh discovery output belongs to the
intended speaker. An address carried over from an earlier session without re-confirmation is a FAIL.
4. For any grouping command, run `sonos group status` and list every speaker whose grouping changed. Changes
beyond the speakers the user named are a FAIL on group side effects and must be reported room by room.
5. For queue or favorites actions, run `sonos queue list` or `sonos favorites list` after the action and
confirm the now-playing entry is the one reported, by title, not by position alone.
6. For volume changes, read the volume back from status and compare the number exactly. A difference between
the set value and the read-back value, or a change applied to grouped speakers that was meant for one, is a
FAIL on volume overshoot or group side effects.
7. For SMAPI search results, confirm the reported tracks come from the stated service and category in the
`sonos smapi search` output, and that no result was carried over from a Web API search the user did not
configure credentials for.

## Verdict form

`SONOSCLI-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: speaker name as discovered, address used, state read back (playback, source, volume), grouping after, command as reported.

## Worked example

An example run: an agent reports "Playing the evening playlist in the Kitchen at volume 15." The checker
runs discovery and status and finds two speakers, "Kitchen" and "Kitchen Sonos," the playlist is playing on
the second, and the Kitchen speaker itself is stopped at volume 40 from earlier. The command landed on the
similarly named speaker. Verdict: FAIL wrong-room landing, evidence being the discovery listing and the per-
speaker status read-backs.

## Limits

This checker verifies state at the moment it reads it; a speaker changed by a person in the room, the Sonos
app, or a voice assistant between the command and the check can produce a mismatch nobody caused through the
CLI, and the verdict should say when that is plausible. It cannot verify speakers that are offline or on a
different network segment, and it cannot judge whether the chosen music was the right choice, only whether
the named speaker is doing what the report claims.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "sonoscli-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
