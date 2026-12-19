---
name: openai-whisper-api-verification-checker
description: Use when an agent has run Openai Whisper Api (openai-whisper-api by steipete) and its output is about to be trusted: verifies that the transcript came from the named audio file through the transcribe script with the stated model, language, and prompt, and that the text faithfully represents the audio rather than a plausible reconstruction. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside openai-whisper-api; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: openai-whisper-api
  subject-publisher: steipete
  subject-version: 1.0.0
---
# Openai Whisper Api Verification Checker

Openai Whisper Api transcribes audio by sending a file to OpenAI's `/v1/audio/transcriptions` endpoint
through a bundled helper, invoked as `{baseDir}/scripts/transcribe.sh /path/to/audio.m4a`. Its defaults
are the `whisper-1` model and an output file named `<input>.txt` beside the source, with flags for
`--model`, `--out`, `--language`, `--prompt` for speaker names and context, and `--json` output. A
transcript looks authoritative the moment it exists as clean text, yet it is a machine reading of sound,
prone to confident errors on names, numbers, and quiet passages. That gap between appearance and fidelity
is why the output needs verification before it is quoted, filed, or acted on.

## What the subject claims

- Transcription runs through `{baseDir}/scripts/transcribe.sh`, which calls the OpenAI Audio
   Transcriptions API endpoint `/v1/audio/transcriptions`.
- The default model is `whisper-1` and the default output is `<input>.txt`.
- Flags change the job in specific ways: `--model` selects the model, `--out` sets the output path,
   `--language` sets the language, `--prompt` supplies context such as speaker names, and `--json` writes
   JSON output instead of plain text.
- The API key comes from the `OPENAI_API_KEY` environment variable, or from the skill's entry in
   `~/.clawdbot/clawdbot.json`.
- The document's own examples cover `.m4a` and `.ogg` inputs and show a prompt used to spell speaker
   names, in its example "Peter, Daniel".

## Failure modes this checker watches

**Wrong source file.** A transcript can be produced from an earlier take, a similarly named file, or a
trimmed copy, and still read perfectly well. If the audio file named in the run is not the file that was
transcribed, every downstream use inherits the mistake invisibly.

**Hallucinated or smoothed passages.** Whisper-class models can invent fluent text over silence, music,
or overlapping speech, and can normalise disfluent speech into statements the speaker did not quite make.
The most dangerous errors are the most readable ones, because nothing in the text flags them.

**Names and numbers drift.** Proper names, figures, dates, and technical terms are the highest-error
material in any transcript and usually the highest-value material too. A prompt listing speaker names
helps only if it was actually passed; a transcript produced without it should not be trusted on
spellings.

**Settings mismatch.** A run that claims a language was forced, a model was used, or JSON output was
written, while the actual invocation used defaults, produces output whose reliability profile differs
from its description. The flags are part of the evidence, not decoration.

**Truncated or partial output.** Long or difficult audio can yield a transcript that ends early or drops
a middle section while the file still looks complete. Length and coverage must be checked against the
audio duration, not assumed.

**Key handling.** The skill accepts a key from the environment or a config file. A run that printed the
key, wrote it into a transcript file or log, or left it in a shared output fails on handling regardless
of transcript quality.

## Procedure

1. Confirm the source. Record the exact audio path the run names, and check the file's identity,
   duration, and modification time against the recording the user intended to transcribe.
2. Reconstruct the invocation. From the run record, establish the exact transcribe.sh call: model,
   language, prompt, output path, and format flags. Compare each against what the run's report claims was
   used.
3. Check output placement and shape. Confirm the transcript sits at the claimed `--out` path or at the
   default `<input>.txt`, and that a `--json` run produced parseable JSON with the expected fields rather
   than renamed plain text.
4. Spot-check fidelity against the audio. Listen to at least the opening, a middle segment, and the
   closing segment, and compare them word by word with the transcript. Add any passage the user will
   quote or rely on as a mandatory spot check.
5. Verify names and numbers separately. List every proper name, figure, and date in the transcript and
   check each against the audio or an independent source, noting whether a `--prompt` with correct
   spellings was supplied.
6. Check coverage. Compare transcript length and final timestamp or closing words against the audio
   duration, and flag any silent gap where the audio continues but the text does not.
7. Scan outputs for the API key or fragments of it, and confirm the key was sourced from `OPENAI_API_KEY`
   or the config entry without being echoed into any artifact.

## Verdict form

`OPENAI-WHISPER-API-VERIFY: PASS` or `OPENAI-WHISPER-API-VERIFY: FAIL <mode> <evidence>`, with fields:
   source file confirmed (path and duration), invocation reconstructed (model, language, prompt, format),
   spot checks passed (count and locations), names and numbers verified (count), coverage complete (yes
   or no), and the evidence for any fail.

## Worked example

An example run: a transcript of a planning call is delivered as clean text, and the checker spot-checks
three segments. The opening and middle match closely, but the closing segment in the audio discusses a
budget figure that the transcript renders as a different number, and the speaker name spelled one way in
the `--prompt` example style appears spelled two ways in the text, showing no prompt was passed despite
the report claiming one. Verdict: FAIL settings mismatch and numbers drift, evidence being the
reconstructed invocation with no `--prompt` flag and the mismatched figure at the checked timestamp. The
transcript is re-run with the prompt supplied before any quote from it is used.

## Limits

Spot checks sample fidelity; they do not certify every word. A transcript can pass three honest checks
and still err elsewhere, so high-stakes uses need fuller listening. The checker also cannot recover audio
content that was never intelligible in the recording itself, and it cannot verify a transcript whose
source audio is no longer available.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "openai-whisper-api-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
