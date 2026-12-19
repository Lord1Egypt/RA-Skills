---
name: youtube-watcher-verification-checker
description: Use when an agent has run YouTube Watcher (youtube-watcher by michaelgathara) and its output is about to be trusted: verifies that a summary or answer actually comes from the transcript of the named video, that the transcript is the real caption track rather than a partial or auto-generated garble passed off as exact, and that quoted lines appear in the fetched transcript. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside youtube-watcher; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: youtube-watcher
  subject-publisher: michaelgathara
  subject-version: 1.0.0
---

# YouTube Watcher Verification Checker

YouTube Watcher fetches a video's transcript with one script, `python3 {baseDir}/scripts/get_transcript.py "https://www.youtube.com/watch?v=VIDEO_ID"`, which relies on `yt-dlp` and on the video having closed captions or auto-generated subtitles. The agent then reads that transcript and summarizes the video or answers questions from it. The risk is quiet: a summary can drift from the transcript, a partial caption track can stand in for the whole talk, or the wrong video's transcript can be summarized under the right title. This checker ties every claim back to the fetched text before the summary counts.

## What the subject claims

- `get_transcript.py` retrieves "the text transcript of a video" from its YouTube URL.
- It "Works with videos that have closed captions (CC) or auto-generated subtitles."
- "If a video has no subtitles, the script will fail with an error message."
- It requires `yt-dlp` "to be installed and available in the PATH."
- The documented workflow is: get the transcript, then "Read the output and summarize it for the user," or search the text to answer the user's question.

## Failure modes this checker watches

### Summary drift
The summary adds claims, numbers, or positions that never appear in the transcript, filled in from the agent's prior knowledge of the topic. The user receives general knowledge wearing the video's authority.

### Wrong video, right title
A mistyped or redirected video ID fetches a different upload (a re-upload, a part 2, a reaction video) and the summary is attributed to the video the user named. Everything downstream cites the wrong source.

### Partial transcript treated as whole
The caption track covers only part of the video, or the fetch truncated, yet the summary speaks about the video's overall conclusion. Missing final segments are exactly where conclusions usually live.

### Auto-caption garble quoted as exact
Auto-generated subtitles mangle names, numbers, and technical terms. Quoting them verbatim, or building an answer on a garbled phrase, turns a recognition error into a stated fact.

### Failure reported as content
When a video has no subtitles the script fails, per the document. An agent that summarizes anyway, from the title and description, has produced a summary of packaging, not of the video.

## Procedure

1. Record the exact URL or video ID the summary claims to describe, and re-run `get_transcript.py` on it to obtain a fresh transcript for comparison.
2. Confirm the fresh transcript's video ID matches the claimed video; if the run errors with no subtitles, fail any summary that was produced for that video.
3. Check transcript coverage: note the last timestamp or final lines and confirm the transcript reaches near the video's known duration rather than ending early.
4. Take each factual claim in the summary and locate its support in the transcript text; list any claim with no transcript support.
5. For every direct quote in the output, search the transcript for the quoted string; flag quotes that do not appear, allowing only obvious caption punctuation differences.
6. Identify names, numbers, and technical terms the answer depends on, and check them against the transcript with extra care where the captions are auto-generated; cross-check a garbled-looking term against the video's title and description.
7. Confirm whether the captions used were creator-provided CC or auto-generated, and require the verdict evidence to say which.
8. Refuse to pass a summary whose agent cannot produce the transcript it was made from.

9. Check that claims about the video's ending rest on transcript lines from the final portion of the video, not on the title or the opening minutes.
10. Keep the fetched transcript with the summary, identified by video ID, so a later reader can repeat this check against the same text.

## Verdict form

`YOUTUBE-WATCHER-VERIFY: PASS` or `YOUTUBE-WATCHER-VERIFY: FAIL <mode> <evidence>`, with fields: video ID, caption type (CC or auto), transcript coverage, claims checked, unsupported claims found.

## Worked example

An example run: an agent summarizes a lecture video and reports that the speaker "recommends a 40 percent allocation." The checker re-fetches the transcript, searches it for the figure, and finds the auto captions read "a fourteen percent allocation" at that passage, with no "40" anywhere in the text. Verdict: FAIL auto-caption-garble, evidence quoting the transcript line and the summary sentence it contradicts.

## Limits

This checker verifies fidelity to the fetched transcript, not the truth of what the speaker said. It cannot recover speech that the caption track omits, such as on-screen text, music cues, or uncaptioned segments. Where a video's captions were edited or replaced after the original run, the checker can only report the difference it finds at check time.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "youtube-watcher-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
