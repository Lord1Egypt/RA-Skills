---
name: nano-banana-pro-verification-checker
description: Use when an agent has run Nano Banana Pro (nano-banana-pro by steipete) and its output is about to be trusted: verifies that the saved PNG actually exists at the reported path, that its resolution matches the requested tier, that edits preserved what the prompt said to keep, and that the draft to final workflow did not ship a 1K draft as the 4K final. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside nano-banana-pro; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: nano-banana-pro
  subject-publisher: steipete
  subject-version: 1.0.1
---

# Nano Banana Pro Verification Checker

Nano Banana Pro generates and edits images through `scripts/generate_image.py`, run with `uv run`, taking a `--prompt`, a `--filename`, an optional `--resolution` of 1K, 2K, or 4K, and an optional `--input-image` for edits, saving a PNG to the user's current working directory. The subject's own output rule is unusual and important: "Do not read the image back, just inform the user of the saved path." That keeps the workflow fast, but it means a run can report success for an image nobody has looked at, at the wrong resolution, or with an edit that changed far more than it should. This checker performs the read-back the subject skips, before the image is used.

## What the subject claims

- The workflow is "draft → iterate → final": drafts at 1K for a quick feedback loop, and "Final (4K): only when prompt is locked".
- Resolutions map from user language: no mention means 1K, "1080p" means 1K, "2048" or "medium" means 2K, and "4K", "high-res", or "ultra" means 4K, with uppercase K required by the API.
- Filenames follow the pattern `yyyy-mm-dd-hh-mm-ss-name.png`, with a new filename per iteration run.
- For edits, the same `--input-image` is kept "for every iteration until you're happy", and the editing template says "Change ONLY: <single change>. Keep identical: subject, composition/crop, pose, lighting, color palette, background, text".
- Output is a saved PNG whose full path the script prints, saved to the current directory because the script is run from the user's working directory, not the skill directory.

## Failure modes this checker watches

### Reported path, missing or wrong file
The run's only deliverable is a path. If the script failed partway, wrote to the skill directory instead of the working directory, or the agent mistyped the filename it reports, the user is told an image exists where nothing is, or an older image with a similar name is picked up and used as if it were the new one.

### Draft shipped as final
The tier system exists so 4K is spent only on a locked prompt. An agent that iterates at 1K and then reports the last draft as the finished piece, or that requests 1K while describing the output as high resolution, delivers a file that will fall apart at print or display size, and the shortfall is invisible until someone zooms in.

### Edit that changed what it was told to keep
Image editing models redraw the whole frame. An instruction to make the sky more dramatic can also move a face, alter text in the scene, or change the product's colour. Because the subject never reads the result back, collateral changes ship unnoticed, and for a product photo or a document image that is a factual change, not an aesthetic one.

### Prompt quietly rewritten
The subject says to pass the user's description as-is and rework it only if clearly insufficient. An agent that expands, censors, or redirects the prompt on its own produces a competent image of something the user did not ask for, and the mismatch is blamed on the model.

### Iteration overwrite and version confusion
The filename pattern exists so each run is a new file. Reusing a filename overwrites the previous iteration, destroying the comparison the draft workflow depends on and making it impossible to say which prompt produced the file that was finally chosen.

### Wrong input image edited
An edit is only meaningful relative to its `--input-image`. If the path pointed at a different photo than the user meant (a similar filename, an earlier export), the output can be a flawless edit of the wrong original, and every preservation check against the intended original then fails or, worse, is never run because the output looks right on its own.

### Aspect and format drift
The subject promises a PNG at a stated resolution tier. A result that arrives cropped to a different aspect ratio than the input, or at dimensions that match the tier on one side only, can break the layout it was made for while still being described by the run as the requested size.

## Procedure

1. Confirm the reported file exists at the exact path the script printed, in the user's working directory, and that its modification time matches this run. A path that resolves to an older file fails.
2. Read the PNG's pixel dimensions and compare them against the requested tier (about 1024 for 1K, 2048 for 2K, 4096 for 4K on the long side). A final delivered below its requested tier fails as draft-shipped-as-final.
3. Open the image and compare it against the prompt, element by element: subject, setting, style, and any text the prompt required. Text in the image is read character by character; garbled or substituted text is recorded, not waved through.
4. For edits, place the output beside the `--input-image` and check everything the edit instruction said to keep identical: subject, composition and crop, pose, lighting, palette, background, and any text. Any change outside the single requested change fails the run.
5. Compare the prompt in the run command against the user's actual request. Undisclosed additions, removals, or substitutions fail the run as prompt drift.
6. Check the run's filenames against the timestamp pattern and confirm no earlier iteration was overwritten; list the draft to final sequence and confirm the delivered file is the run the user approved.
7. Confirm the resolution flag in the final command matches the mapping for the user's own words ("high-res" means 4K was owed), not merely the run's internal choice.
8. Refuse to pass an image that no one has opened. The subject's no-read-back rule governs its workflow speed, not the standard of evidence for delivery.

9. Confirm the `--input-image` path in the edit command is the exact file the user supplied, by name, location, and modification time, before judging the edit against it.
10. Record the output's aspect ratio alongside its dimensions and compare it with the input's for edits, and with any size the user specified for generations; an unexplained change in shape fails the run.

11. Keep the approved final's filename and prompt together in the delivery note, so a later regeneration can be compared against the exact run that produced the delivered image.

## Verdict form

`NANO-BANANA-PRO-VERIFY: PASS <file> <dimensions> <tier>` or `NANO-BANANA-PRO-VERIFY: FAIL <mode> <file> <evidence>`

## Worked example

An example run edits a product photo: "change ONLY the background to a light grey studio backdrop", final at 4K. The checker opens the output and finds the backdrop correct, but the product's label text now reads differently from the input image, two characters transposed by the redraw, and the file measures 1024 pixels on its long side because the final command kept the draft's `--resolution 1K`. Verdict: FAIL edit-changed-kept-content and FAIL draft-shipped-as-final, with the label text and dimensions as evidence. The image is regenerated at 4K with the preservation template before anyone publishes a mislabeled product photo.

## Limits

This checker can verify existence, dimensions, and visible fidelity to the prompt and the input image. It cannot judge artistic quality, guarantee the model will do better on a retry, or detect every subtle alteration in a complex scene; a careful human look remains worthwhile for images that carry text, faces, or brand marks. It also cannot verify rights or likeness questions about what was generated.

Colour fidelity is also only partly checkable here: a PNG can open correctly on one screen and print differently, and this checker reads the file, not the user's display or printer. Images destined for print or brand use should be proofed in that medium as a separate step.

The delivered file, its prompt, and its input image together form the record this verdict rests on.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "nano-banana-pro-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
