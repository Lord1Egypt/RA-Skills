---
name: spotify-player-verification-checker
description: Use when an agent has run Spotify Player (spotify-player by steipete) and its output is about to be trusted: verifies that playback and search actions went through spogo or the spotify_player fallback as claimed, that the reported track, device, and status match a fresh status read, and that the right account and device were affected. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside spotify-player; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: spotify-player
  subject-publisher: steipete
  subject-version: 1.0.0
---
# Spotify Player Verification Checker

Spotify Player controls terminal Spotify playback and search through `spogo`, which the document names as
preferred, with `spotify_player` as the fallback when spogo is unavailable. Its everyday commands are
small and concrete: `spogo search track "query"`, `spogo play|pause|next|prev`, `spogo device list` and
`spogo device set "<name|id>"`, and `spogo status`, with setup through `spogo auth import --browser
chrome`. Playback actions are state changes on a real account and a real device, and an agent's report of
what is now playing can drift from reality in one step, so the reported state needs an independent read
before it counts.

## What the subject claims

- Use `spogo` as the preferred tool for playback and search, and fall back to `spotify_player` only if
   needed.
- A Spotify Premium account is required, and either `spogo` or `spotify_player` must be installed.
- Spogo setup imports cookies with `spogo auth import --browser chrome`.
- Playback is controlled with `spogo play|pause|next|prev`, devices with `spogo device list` and `spogo
   device set "<name|id>"`, and current state is read with `spogo status`.
- The fallback has its own command shapes, including `spotify_player playback play|pause|next|previous`,
   `spotify_player connect`, and `spotify_player like`.
- Configuration lives in `~/.config/spotify-player`, for example `app.toml`, and Spotify Connect
   integration needs a user `client_id` set in config.

## Failure modes this checker watches

**Reported state that was never read back.** An agent can issue a play or next command and report success
from the command's exit alone, while playback went nowhere or a different track started. Without a fresh
`spogo status` read, the report is an intention, not a state.

**Wrong device.** Spotify accounts often have several devices, and playback can start on a phone or
speaker in another room instead of the intended one. A run that never listed devices or confirmed the
active one can produce real-world noise and a confused user, while its log looks clean.

**Wrong track from a loose search.** Search results are ranked, not exact. Playing the first hit for a
query can select a cover, a live version, or a different artist with a similar title. The harm is small
per incident and corrosive over time, because the user learns the reports cannot be trusted.

**Fallback confusion.** The two tools have different command shapes, such as `prev` in spogo against
`previous` in spotify_player. A run that mixed them up, or silently switched tools mid-task, can report
actions that were never executed in the form claimed.

**Account and auth drift.** Spogo auth depends on imported browser cookies, which expire. A run that
failed on stale auth and reported a softer story, or that re-imported cookies from a different browser
profile, may have acted on the wrong account entirely.

**Unrequested side effects.** The fallback exposes `spotify_player like`, which changes the user's
library. A like, a device switch, or a volume or queue change that the user never asked for is a side
effect that a success report will not mention.

## Procedure

1. Establish which tool ran. Check whether `spogo` or `spotify_player` executed each step, and confirm
   any fallback switch has a stated reason, such as spogo missing or failing.
2. Read the live state independently. Run `spogo status` (or the fallback's equivalent) and compare the
   current track, artist, playback state, and active device with what the run reported.
3. Verify the device. Run `spogo device list` and confirm the device the run acted on is the device the
   user intended, by name or ID.
4. Verify search selections. For each search that led to playback, re-run the same `spogo search track
   "query"` and confirm the played item is the result the user would recognise as the match, not merely
   the first line.
5. Check the action sequence. Match each reported play, pause, next, or previous step to a command in the
   run, in order, and confirm the final status is consistent with that sequence ending where the report
   says it ended.
6. Look for side effects. Ask whether any like, device set, or config change in `~/.config/spotify-
   player` happened during the run, and confirm each one was requested.
7. Confirm the account context. If auth was imported or refreshed during the run, verify the browser
   profile it came from was the user's own, and refuse the run's report if the account cannot be
   established.

## Verdict form

`SPOTIFY-PLAYER-VERIFY: PASS` or `SPOTIFY-PLAYER-VERIFY: FAIL <mode> <evidence>`, with fields: tool used
   (spogo or spotify_player), status read back (track and playback state), device verified (name or ID),
   search selections confirmed (count), unrequested side effects found, and the evidence for any fail.

## Worked example

An example run: an agent reports it played a requested song on the desk speaker. The checker runs `spogo
status` and finds a different track playing, then runs `spogo device list` and sees playback is active on
a phone, not the speaker. Re-running the original search shows the played track is a cover version listed
above the original recording. Verdict: FAIL wrong device and wrong track, evidence being the status
output naming the phone and the cover artist. The fix is procedural: set the device explicitly, confirm
the search result, then read status again.

## Limits

This checker verifies state at the moment it reads it, and playback keeps moving: a track that ends
naturally between the run and the check is not a failure, and the checker must allow for progression. It
cannot recover a history of what played earlier if no log was kept, and it cannot judge whether a
correctly played song was a good choice.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "spotify-player-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
