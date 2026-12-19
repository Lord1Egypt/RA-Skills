---
name: openai-whisper-verification-checker
description: Use when an agent has run Openai Whisper (openai-whisper by steipete) and its output is about to be trusted: verifies that the transcript came from the claimed audio file with the claimed model and task, that timestamps and segments in srt output line up with the audio, and that names, numbers, and low-confidence passages were not silently polished into false certainty. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside openai-whisper; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: openai-whisper
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Openai Whisper Verification Checker

Openai Whisper transcribes audio locally with the Whisper CLI, no API key involved: `whisper /path/audio.mp3
--model medium --output_format txt --output_dir .` produces a text transcript, and `--task translate
--output_format srt` produces a translated, timestamped subtitle file. Models download to `~/.cache/whisper`
on first run, the install's default model is `turbo`, and the document's own guidance is smaller models for
speed, larger for accuracy. A transcript looks like a record of what was said, which is exactly the danger:
it carries no visible confidence, and a wrong name, number, or negation reads exactly as clean as a right
one. This checker verifies provenance and spot-checks the transcript against the audio before it is quoted,
filed, or acted on.

## What the subject claims

- Transcription is local, through the `whisper` CLI, with "no API key" required.
- The quick-start form is `whisper /path/audio.mp3 --model medium --output_format txt --output_dir .`
- Translation plus subtitles come from `whisper /path/audio.m4a --task translate --output_format srt`.
- "Models download to `~/.cache/whisper` on first run."
- "`--model` defaults to `turbo` on this install," and "Use smaller models for speed, larger for accuracy."

## Failure modes this checker watches

**Provenance swap.** The transcript presented does not come from the audio file named, because several files
were transcribed in a batch and outputs were matched to the wrong inputs, or an older transcript of a
similar recording was reused. Every downstream quote is then attributed to a conversation that never
contained it.

**Model downgrade, silently.** The run used a small or default model where accuracy mattered, and the report
does not say so. Names, technical terms, and accented speech degrade first, and the reader has no way to
know the transcript was produced at the fast setting rather than the careful one.

**Hallucinated passages.** Whisper is known to invent text over silence, music, or noise, and to loop
repeated phrases. A transcript that includes a fluent sentence nobody spoke can put words in a real person's
mouth.

**Number and name corruption.** Figures, dates, and proper names are transcribed phonetically and wrong,
while the surrounding prose stays clean enough that nobody spot-checks them. These are precisely the tokens
most likely to be quoted and acted on.

**Timestamp drift in srt output.** Segment boundaries in the subtitle file slide away from the actual
speech, so clips cut by timestamp start mid-word or miss the quoted line entirely, and a translation task
transcript gets treated as a verbatim record of the original language.

## Procedure

1. Establish provenance: match the transcript file to its audio file by name, output directory, and
modification time, and confirm the `whisper` command that produced it, including `--model`, `--task`, and
`--output_format`. An unmatched transcript is a FAIL on provenance swap.
2. Compare the transcript's implied duration with the audio's actual duration. A transcript far longer than
the audio can support, or dense text across long silent stretches, points at hallucinated passages.
3. Listen to three sampled segments, at the start, middle, and end, and compare word for word. Add a fourth
sample at any passage the transcript renders with unusual fluency over what should be noise, music, or
crosstalk.
4. Extract every number, date, and proper name in the transcript and verify each against the audio at its
location. Any one that cannot be confirmed is flagged in the verdict, not corrected silently.
5. If a smaller or default model was used for material the user will quote or file, require a re-run at a
larger model for the quoted passages and diff the two. Differences in names or numbers settle in favor of
the larger model's reading only after a listen confirms it.
6. For `srt` output, check five segment timestamps against the audio: each segment's text should begin
within a second of its start stamp. Systematic drift is a FAIL on timestamp drift.
7. For `--task translate` output, confirm the deliverable is labeled as a translation everywhere it is
presented, and that no passage is quoted as the speaker's original words.

## Verdict form

`OPENAI-WHISPER-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: audio file, transcript file, model used, task (transcribe/translate), segments spot-checked (n), names and numbers verified (n of total).

## Worked example

An example run: a meeting transcript names a vendor and a price of 15,000. The checker samples the audio at
that passage and hears a different vendor name and 50,000, and finds the run used the default `turbo` model
although the report implied a careful pass. A re-run of that segment at a larger model confirms the audio.
Verdict: FAIL model downgrade and number corruption, evidence being the sampled timestamps and the two
models' differing readings.

## Limits

This checker samples; it does not re-listen to every second, so errors outside the sampled segments and the
extracted names and numbers can survive a PASS. Heavily overlapping speech, strong accents, and poor
recordings limit what any verification can certify, and a larger model's reading is evidence, not ground
truth, until a human ear confirms the disputed passage. It also cannot verify audio that has been deleted
after transcription.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "openai-whisper-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
