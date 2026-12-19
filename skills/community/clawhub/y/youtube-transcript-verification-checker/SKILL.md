---
name: youtube-transcript-verification-checker
description: Use when an agent has run YouTube Transcript (youtube-transcript by xthezealot) and its output is about to be trusted: verifies that the transcript JSON belongs to the requested video, that the language matches the requested priority, and that any summary stays inside what the full_text actually says. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside youtube-transcript; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: youtube-transcript
  subject-publisher: xthezealot
  subject-version: 1.0.1
---

# YouTube Transcript Verification Checker

YouTube Transcript fetches a video's captions with `python3 scripts/fetch_transcript.py <video_id_or_url> [languages]` and returns JSON carrying `video_id`, `title`, `author`, `full_text`, and a timestamped `transcript` array. Because YouTube blocks cloud IPs, the script routes through a residential IP by way of a WireGuard VPN, checking the VPN and bringing it up if needed. The summary an agent then writes from `full_text` is usually the only version anyone reads, so errors at the fetch stage, wrong video, wrong language, truncated captions, become confident prose with no visible seam. This checker verifies the JSON against the request and the summary against the JSON before the summary is trusted.

## What the subject claims

- The entry point is `python3 scripts/fetch_transcript.py <video_id_or_url> [languages]`, accepting a bare ID such as `dQw4w9WgXcQ`, a full watch URL, or an ID with a language list such as `"fr,en,de"`.
- Output is JSON with `video_id`, `title`, `author`, `full_text`, and a timestamped `transcript` array.
- The workflow is: run the script, the script checks VPN and brings it up if needed, it returns the JSON, and the agent summarizes the `full_text` field as needed.
- Default language priority is `en, fr, de, es, it, pt, nl`, overridable with the second argument, for example `"ja,ko,zh"`.
- Setup, per its `references/SETUP.md`, requires WireGuard VPN configuration on a cloud VPS because transcript fetching goes through a residential IP proxy to bypass YouTube's cloud IP blocks.

## Failure modes this checker watches

**Wrong video, fluent summary.** Video IDs are 11 opaque characters, and URLs get pasted, trimmed and re-copied. If the fetched `video_id` differs from the requested one, the summary describes a different video entirely while naming the right title in the agent's framing. Nothing in fluent prose reveals the swap; only comparing the ID fields does.

**Wrong language presented as the original.** With a default priority of seven languages, a video without English captions returns French or German text, and an agent can summarize it, or quote it, as if it were the video's English words. Machine-translated paraphrase then circulates as quotation, and any claim about what the speaker "said" is one translation removed from the evidence.

**Truncated transcript treated as complete.** Caption fetches can stop early on long videos or fail partway and still return a partial `transcript` array. A summary built on the first half confidently reports that the video "never mentions" whatever was answered in the second half. Absence claims are the most dangerous output a partial transcript produces.

**Summary drift beyond the text.** The subject's workflow ends with the agent summarizing `full_text` "as needed". Summaries add connective claims, sharpen hedges into assertions, and import background knowledge. Each addition is invisible unless the summary is checked back against the transcript line by line for its load-bearing claims.

**Auto-generated captions read as verbatim.** Where captions are auto-generated rather than creator-supplied, names, numbers and technical terms are routinely misheard. Quoting such a transcript as exact wording, especially for figures or proper names, gives recognition errors the authority of a transcript.

## Procedure

1. Record the requested video ID or URL and extract the canonical 11-character ID from it. Compare with the `video_id` field in the returned JSON. Any mismatch fails the run before anything else is read.
2. Compare the JSON `title` and `author` with the video the user named or linked. A title that differs beyond punctuation is evidence of a wrong fetch, not a detail.
3. Determine which language the transcript is actually in, and compare with the requested language argument, or with the default priority `en, fr, de, es, it, pt, nl` when none was given. If the returned language is not the first available language the user expected, the summary must say so.
4. Check completeness: note the start time of the first entry and the end time of the last entry in the timestamped `transcript` array, and compare the span with the video's duration. A span far short of the duration marks the transcript partial, and all absence claims are refused.
5. Confirm `full_text` is consistent with the `transcript` array by sampling the beginning, middle and end: each sampled passage in one should appear in the other.
6. Audit the summary: for each factual claim in it, locate the supporting passage in `full_text`. Claims with no passage, including imported background and sharpened hedges, are struck or flagged before delivery.
7. If the summary quotes the speaker, confirm the quoted words appear in the transcript exactly, and note whether the captions were auto-generated when that can be determined, so quotes carry the right weight.

## Verdict form

`YOUTUBE-TRANSCRIPT-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: requested video ID, returned video_id, title match, language returned, transcript span versus video duration, summary claims checked.

## Worked example

An example run: a user links a 48-minute interview and the agent summarizes it, concluding the guest "never addresses pricing". The checker compares the transcript span with the duration and finds the last timestamp at 21 minutes, so the fetch returned less than half the captions. The verdict is `FAIL truncated-transcript` with the span and duration as evidence: the pricing discussion sits at minute 34, inside the part never fetched, and the summary's central claim was an artifact of the cutoff.

## Limits

This checker verifies the transcript against the request and the summary against the transcript. It cannot verify the captions against the actual audio; that would need an independent listen or a second caption source. It cannot tell whether a creator-supplied caption file itself misstates the speech, and it cannot recover captions for videos where transcripts are disabled or unavailable in any requested language.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "youtube-transcript-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
