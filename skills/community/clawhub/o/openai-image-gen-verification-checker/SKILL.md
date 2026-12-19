---
name: openai-image-gen-verification-checker
description: Use when an agent has run Openai Image Gen (openai-image-gen by steipete) and its output is about to be trusted: verifies that every PNG in the batch matches its entry in prompts.json, that the count, model, size and quality match the gen.py flags actually requested, and that the index.html gallery shows the files that were really produced. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside openai-image-gen; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: openai-image-gen
  subject-publisher: steipete
  subject-version: 1.0.1
---

# Openai Image Gen Verification Checker

Openai Image Gen batch-generates images through the OpenAI Images API. Its script `scripts/gen.py` either samples random but structured prompts or takes a supplied `--prompt`, renders them with flags such as `--count`, `--model`, `--size` and `--quality`, and leaves three artifacts in the output directory: the `*.png` images, a `prompts.json` file mapping each prompt to its file, and an `index.html` thumbnail gallery. That trio is exactly where trust can quietly break. A gallery can be opened and admired while the prompt mapping is stale, the count is short, or the images came from a different run. This checker verifies the trio against each other and against the request before any image is presented as the result of a stated prompt.

## What the subject claims

- It generates a handful of "random but structured" prompts and renders them via the OpenAI Images API, using `scripts/gen.py`.
- It needs only the `OPENAI_API_KEY` environment variable as setup.
- Flags control the run: `--count 16 --model gpt-image-1.5`, `--prompt "..." --count 4`, and `--size 1536x1024 --quality high --out-dir ./out/images` are its own examples.
- Output lands in `~/Projects/tmp/openai-image-gen-*/` when that tree exists, otherwise `./tmp/...`, and consists of `*.png` images, `prompts.json` described as the "prompt ↔ file mapping", and `index.html` described as a "thumbnail gallery".

## Failure modes this checker watches

**Count shortfall presented as a full batch.** The API can fail or time out partway through a batch, leaving fewer PNG files than the `--count` that was requested. If nobody counts, a run asked for 16 images and quietly delivered 11 reads as a complete success, and downstream work built on the missing five fails later for no visible reason.

**Prompt to file mapping drift.** `prompts.json` is the only record of which prompt produced which image. If the mapping is regenerated, truncated, or taken from an earlier run in the same output directory, an image gets credited to the wrong prompt. Anyone reusing that prompt to reproduce the image will get a different picture and no explanation.

**Gallery that does not match the disk.** `index.html` is a thumbnail gallery generated at run time. If files were deleted, renamed, or added after generation, the gallery can show thumbnails for images that no longer exist, or omit the newest files entirely. The gallery is the artifact most people actually look at, so its drift is the drift that gets believed.

**Parameter substitution.** A run requested at `--size 1536x1024 --quality high` with a named model can silently fall back to defaults if flags were dropped or the model name was mistyped and corrected by hand in the retelling. The images still look plausible, so only a dimension and metadata check catches that the delivered batch is not the batch that was ordered and paid for.

**Wrong directory, wrong run.** Because the default output path depends on whether `~/Projects/tmp` exists, two runs on different machines, or before and after that folder was created, land in different places. An agent can easily present the previous run's gallery as this run's result, especially when the timestamped folder names look alike.

## Procedure

1. Establish the request of record: the exact prompt or random sampler mode, the `--count`, `--model`, `--size`, `--quality` and `--out-dir` values used. If the invoking command is not recorded, treat the run as unverifiable on parameters and say so.
2. Locate the actual output directory the run wrote to, following the subject's own rule (the timestamped folder under `~/Projects/tmp` if present, else `./tmp`), and confirm its timestamp matches this run, not an earlier one.
3. Count the `*.png` files on disk and compare the count with the requested `--count` and with the number of entries in `prompts.json`. All three numbers must agree.
4. Open `prompts.json` and check that every file it names exists in the directory, and that every PNG in the directory is named in it. Refuse a batch with an orphan in either direction.
5. Check the pixel dimensions of a sample of the PNG files (all of them if the batch is small) against the requested `--size`. A mismatch fails the parameter check even when the images look right.
6. Open `index.html` and confirm every thumbnail it references resolves to a file in the same directory, and that the number of thumbnails equals the PNG count.
7. Confirm no `OPENAI_API_KEY` value appears in `prompts.json`, `index.html`, or any log the run left behind. The key belongs in the environment only.
8. Only then report the batch, naming the output directory, the verified count, and the prompt source (sampled or supplied) alongside the images.

## Verdict form

`OPENAI-IMAGE-GEN-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: output directory, requested count, PNG count on disk, prompts.json entry count, size checked, gallery thumbnail count.

## Worked example

An example run: an agent requests `--count 16 --model gpt-image-1.5 --size 1536x1024` and presents the gallery as complete. The checker counts 13 PNG files, finds 13 entries in `prompts.json`, but counts 16 thumbnails in `index.html`, three of which point to files absent from the directory. The verdict is `FAIL gallery-drift` with the three missing filenames as evidence: the gallery survived from a fuller earlier attempt in the same folder, and presenting it would have credited the run with three images it never produced.

## Limits

This checker verifies that the files, the mapping, and the gallery agree with each other and with the recorded request. It cannot judge whether an image is good, on brief aesthetically, or free of content problems. It cannot prove which model actually rendered an image beyond what file metadata and dimensions support, and it cannot recover prompts for a run whose `prompts.json` was never written.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "openai-image-gen-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
