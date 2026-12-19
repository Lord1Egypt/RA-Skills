---
name: sag-verification-checker
description: Use when an agent has run Sag (sag by steipete) and its output is about to be trusted: checks that sag speech was generated with the voice, model, and delivery tags the user asked for, that the audio file produced is the one delivered, and that long output was confirmed before generation. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside sag; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: sag
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Sag Verification Checker

Sag is an ElevenLabs text to speech CLI with a macOS say style interface. A plain sag command speaks a line with local playback, sag speak selects a voice such as Roger, sag voices lists voices, and sag prompting gives model specific tips, all requiring ELEVENLABS_API_KEY or SAG_API_KEY. It defaults to the eleven_v3 model, offers eleven_multilingual_v2 as stable and eleven_flash_v2_5 as fast, and shapes delivery with respelling, --normalize, --lang, and v3 audio tags such as [whispers] and [short pause]. Speech is consumed by ear, so wrong voice, wrong model behaviour, or a mismatched file can pass unnoticed unless the generation is checked.

Check the audio soon after generation, while the command, the environment voice defaults, and the output file from that run can still be tied together. Voice defaults and files at shared paths change between runs, and a later check may end up listening to a different take.

## What the subject claims

- Quick start commands `sag "Hello there"`, `sag speak -v "Roger" "Hello"`, `sag voices`, and `sag prompting`.
- Model notes naming eleven_v3 as the default expressive model, eleven_multilingual_v2 as stable, and eleven_flash_v2_5 as fast.
- Delivery rules that v3 does not support SSML break tags and uses `[pause]`, `[short pause]`, and `[long pause]` instead, while v2 and v2.5 support SSML break and do not expose phoneme through sag.
- Pronunciation guidance to first respell, add hyphens, or adjust casing, and to use `--normalize auto` for numbers, units, and URLs and `--lang` to guide normalisation.
- Voice defaults from `ELEVENLABS_VOICE_ID` or `SAG_VOICE_ID`, a stated default voice for Clawd, and an instruction to confirm voice and speaker before long output.

## Failure modes this checker watches

### 1. Wrong voice delivered

Generating with the environment default voice when a specific voice was requested, or with a name that resolved to a different voice ID, changes the speaker the listener hears. Because audio is rarely inspected as text, this mismatch can reach the listener uncorrected.

### 2. Model and tag mismatch

Putting SSML break tags into eleven_v3, where they are not supported, or pause tags into a workflow expecting SSML timing, produces flat or oddly timed delivery. The document rules differ by model, so tags valid for one model are a defect in another.

### 3. Long output generated without confirmation

Skipping the confirm voice and speaker step before a long passage spends API usage and the listener time on an unapproved voice or reading. The document makes confirmation the gate, and length is exactly when the gate matters.

### 4. Pronunciation left unfixed

Names, numbers, URLs, and units read literally without respelling or --normalize produce speech that mispronounces the load bearing words. A transcript of the input text looks correct while the audio says something else.

### 5. File generated but a different file delivered

In chat voice replies the workflow writes an audio file such as /tmp/voice-reply.mp3 and references it with a MEDIA line. A stale file from an earlier run at the same path, or a path typo, delivers the wrong recording while the text reply describes the new one.

## Procedure

1. Record the exact sag command used, including voice flag, model if set, --normalize and --lang options, and the audio tags in the text, and compare them with what was requested.
2. Check the tag style against the model: v3 uses bracket pause and delivery tags, v2 and v2.5 use SSML break, and flag any cross model use.
3. Confirm the voice name or ID against sag voices output or the ELEVENLABS_VOICE_ID and SAG_VOICE_ID defaults that were in effect.
4. For long output, look for evidence that voice and speaker were confirmed with the user before generation.
5. Verify the delivered audio file exists, was written at the time of this run, and has a duration consistent with the text length; listen to the opening and any names or numbers in it.
6. Check respelling or normalisation was applied to names, numbers, and URLs that the plain text would pronounce badly.
7. Refuse a PASS based on the input text alone; the evidence must include the generated audio or its file record.

## Verdict form

`SAG-VERIFY: PASS` or `SAG-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: a voice reply is requested in a named voice with dramatic pauses, generated on the default eleven_v3 model. The checker reads the command and finds SSML break tags in the text, which v3 does not support, and the output path holds a file timestamped from an earlier run. It files FAIL mode 2 with the tag evidence, and the line is regenerated with bracket pauses to a fresh file before delivery.

## Limits

This checker can verify the command, voice and model settings, tags, and file freshness, and can spot check the audio by listening, but it cannot fully judge performance quality or whether a voice suits a character. Pronunciation judgement for uncommon names depends on a reference the user supplies, and it cannot recover API usage spent on a rejected take.


It also cannot compare the generated voice against a reference recording unless one is supplied for the check. Without a reference, it can confirm the voice name and ID that were used, but not that the resulting sound matches a person the listener had in mind.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "sag-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
