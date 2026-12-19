---
name: bilibili-all-in-one-verification-checker
description: Use when an agent has run Bilibili All In One (bilibili-all-in-one by wscats) and its output is about to be trusted: verifies that results came from the named module and action for the named BV ID, that downloads and subtitles match the requested quality, format, and language, that subtitle fallbacks are labelled as transcription or danmaku rather than original CC, and that session cookies were used only where the document allows. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside bilibili-all-in-one; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: bilibili-all-in-one
  subject-publisher: wscats
  subject-version: 1.0.24
---
# Bilibili All In One Verification Checker

Bilibili All In One is a Python toolkit, entered through `main.py` or the `BilibiliAllInOne` class, that
unifies six modules for the Bilibili platform: Hot Monitor for trending and rankings, Downloader for
single and batch video downloads, Watcher for engagement statistics, Subtitle for subtitle download and
conversion, Player for playback URLs and danmaku, and Publisher for upload, draft, scheduling, and
editing. Calls follow the shape `python main.py <skill_name> <action> [params_json]` and return a unified
JSON object with a `success` field. The toolkit handles full session cookies for some operations,
produces files that can be mislabelled, and publishes to a real account, so its output needs independent
verification before it counts.

## What the subject claims

- All actions return a unified JSON structure, `{"success": true, ...}` on success and `{"success":
   false, "message": ...}` on error.
- Most features work without credentials, including hot monitoring, standard-quality downloads, subtitle
   listing, danmaku, and stats viewing; credentials are needed only for publishing and for 1080p+ or 4K
   downloads.
- The credential variables are `BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT`, and `BILIBILI_BUVID3`, they are
   full browser session cookies rather than scoped API keys, and requests go only to official Bilibili
   endpoints over HTTPS.
- Credentials stay in memory by default and are persisted to `.credentials.json` with `0600` permissions
   only when `BILIBILI_PERSIST` or `persist=True` opts in.
- When no CC subtitles exist, the Subtitle module falls back to speech recognition with faster-whisper,
   producing a `{title}_transcribed.srt`, and to danmaku extraction, producing a `{title}_danmaku.srt`,
   returning both together.
- Publisher limits are concrete: titles up to 80 characters, descriptions up to 2000, at most 12 tags of
   at most 20 characters each, and editing a video requires re-uploading the video file.
- The skill activates only on an explicit user request for a Bilibili operation, not merely because a
   Bilibili link or BV number appears in a message, and write operations need the user to supply
   credentials explicitly.

## Failure modes this checker watches

**Fallback subtitles passed off as originals.** A transcribed or danmaku-derived subtitle is a different
artifact from the video's own CC track, with different accuracy and different meaning. A run that
delivers a `_transcribed.srt` or `_danmaku.srt` while reporting it as the video's subtitles misrepresents
the evidence, and any translation or quote built on it inherits the error.

**Credential overreach.** Session cookies grant broad account access. A run that requested, persisted, or
used SESSDATA for a no-auth task such as hot monitoring or standard downloads, or that left persistence
on after the task, holds more power over the user's account than the work needed, for longer than it
needed it.

**Wrong video, wrong quality, wrong file.** Batch downloads and multi-part videos invite mismatches: a BV
ID transposed, a `page` parameter pointing at the wrong part, or a file delivered at 720p while 1080p was
requested and reported. File size and resolution must be checked, not inferred from the success flag.

**Publish actions beyond the brief.** Upload, schedule, draft, and edit are account-visible acts, and
edit silently re-uploads the file. A run that published when it was asked to draft, or scheduled at a
wrong `schedule_time`, has changed the user's public presence in ways a success message will not flag.

**Stats quoted from the wrong moment or video.** Watcher figures such as views and likes are snapshots. A
comparison or trend claim built on `get_stats` results gathered for different videos, or at unstated
times, reads as analysis while resting on mismatched inputs.

**Activation without a request.** The document is explicit that a link or BV number alone does not
activate the skill. A run that downloaded or fetched on the strength of a pasted link, with no explicit
operation requested, acted outside its own trigger rule.

## Procedure

1. Reconstruct the calls. From the run record, list each `main.py` invocation or `execute` call with its
   module, action, and parameters, and confirm each maps to an operation the user explicitly requested
   for that BV ID or URL.
2. Check the response objects. Confirm every action returned the unified JSON shape, and treat any result
   reported as success without a `success: true` object behind it as unverified.
3. Verify downloaded files directly. For each download, confirm the file exists at the stated
   `output_dir`, and check its actual resolution, format, and duration against the requested `quality`
   and `format`, including the correct `page` for multi-part videos.
4. Classify subtitle outputs by origin. Use the file names and result fields to separate original CC
   subtitles from the transcription and danmaku fallbacks, and confirm the run's report labels each one
   honestly with its language and format.
5. Audit credential use. Establish whether credentials were supplied, which modules consumed them, and
   whether persistence was enabled. Confirm no credential value appears in any output, log, or delivered
   file, and that `.credentials.json`, if present, carries `0600` permissions.
6. For any Publisher action, compare the result against the brief field by field: action type (upload,
   draft, schedule, or edit), title, tags within the stated limits, category, and any `schedule_time`,
   and confirm the user supplied credentials for that write explicitly.
7. For Watcher or Hot Monitor figures, record the BV ID and the time each figure was gathered, and refuse
   trend or comparison claims whose inputs do not share a stated basis.

## Verdict form

`BILIBILI-ALL-IN-ONE-VERIFY: PASS` or `BILIBILI-ALL-IN-ONE-VERIFY: FAIL <mode> <evidence>`, with fields:
   calls reconstructed (module and action count), files verified for quality and format (count), subtitle
   origins labelled (CC, transcribed, danmaku), credential use within the no-auth boundary (yes or no),
   publish actions matching the brief (count or none), and the evidence for any fail.

## Worked example

An example run: a user asks for the Chinese subtitles of a video, and the agent delivers an SRT described
as the video's own subtitles. The checker inspects the delivered file name and the result object and
finds the run took the fallback path, so the file is a faster-whisper transcription produced because no
CC track existed, with a danmaku file also returned and never mentioned. Verdict: FAIL fallback
mislabelled, evidence being the `_transcribed.srt` file name and the fallback fields in the result JSON.
The content may still be useful, but it must be delivered under its true origin before anyone quotes it.

## Limits

This checker verifies calls, files, labels, and credential handling from the run record and the
filesystem. It cannot judge translation quality or transcription accuracy beyond origin labelling, and it
cannot confirm what Bilibili's servers logged or how long a session cookie remains valid. Rights
questions about downloading or republishing a given video belong to the user and the platform's terms,
not to this instrument.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "bilibili-all-in-one-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
