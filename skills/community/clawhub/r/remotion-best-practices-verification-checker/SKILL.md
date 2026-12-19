---
name: remotion-best-practices-verification-checker
description: Use when an agent has run Remotion Best Practices (remotion-best-practices by am-will) and its output is about to be trusted: it verifies that the Remotion code follows the specific rule file that governs its topic, from animations and timing to captions, sequencing, and asset handling, and that compositions, dimensions, and durations are set the way the rules require. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside remotion-best-practices; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: remotion-best-practices
  subject-publisher: am-will
  subject-version: 1.0.0
---

# Remotion Best Practices Verification Checker

Remotion Best Practices is a rule library for building video in React with Remotion. Its main document is an
index: for each topic it points to a dedicated rule file under `rules/`, covering animations, timing,
sequencing, trimming, transitions, compositions, assets, audio, captions in several forms (display, SRT
import, transcription), fonts, images, videos, GIFs, Lottie, charts, 3D with Three.js, Tailwind, text
measurement, and metadata helpers such as `calculate-metadata`, `get-video-duration`, and `extract-frames`
built on Mediabunny. The skill's promise is that code written with it follows the current, topic-specific
pattern instead of a remembered approximation. The failure it invites is equally specific: an agent claims the
guidance while writing from memory, and the render still succeeds, so the deviation stays invisible until the
video itself misbehaves. This checker maps each part of the output back to the rule file that governs it.

## What the subject claims

- The skill is to be used "whenever you are dealing with Remotion code to obtain the domain-specific
  knowledge", by reading the individual rule files for detailed explanations and code examples.
- Animation and timing have separate rule files: `rules/animations.md` for fundamental animation skills and
  `rules/timing.md` for interpolation curves, covering linear, easing, and spring animations.
- Sequencing, trimming, and transitions are distinct topics with distinct files: `rules/sequencing.md` for
  delay, trim, and limiting item duration, `rules/trimming.md` for cutting the beginning or end of animations,
  and `rules/transitions.md` for scene transitions.
- Compositions are governed by `rules/compositions.md`, covering compositions, stills, folders, default props,
  and dynamic metadata, with `rules/calculate-metadata.md` for dynamically setting duration, dimensions, and
  props.
- Media facts come from Mediabunny-based helpers: `rules/get-video-duration.md`,
  `rules/get-video-dimensions.md`, `rules/get-audio-duration.md`, `rules/can-decode.md`, and
  `rules/extract-frames.md`.
- Captions have three separate routes: `rules/display-captions.md` for TikTok-style pages with word
  highlighting, `rules/import-srt-captions.md` for `.srt` files via `@remotion/captions`, and
  `rules/transcribe-captions.md` for transcribing audio into captions.
- Assets and embedding each have a named pattern: `rules/assets.md`, `rules/images.md` for the `Img`
  component, `rules/videos.md` for trimming, volume, speed, looping, and pitch, and `rules/gifs.md` for GIFs
  synchronized with the timeline.

## Failure modes this checker watches

**Rule file never opened.** The agent writes plausible Remotion from general knowledge and cites the skill,
but the pattern for the topic at hand, say spring timing or caption pages, differs from what the rule file
prescribes. The code renders, so nobody notices the guidance was never actually applied.

**Wrong rule for the job.** Adjacent topics have separate files for a reason. Trimming a sequence with the
animation-trimming approach, or styling captions by hand when the SRT import route through
`@remotion/captions` applies, produces subtly wrong behavior: captions out of sync, cuts landing a beat off,
GIFs drifting from the timeline.

**Hardcoded metadata the rules say to compute.** Duration, dimensions, and props are meant to be set
dynamically through `calculate-metadata` and the Mediabunny duration and dimension helpers. Hardcoded numbers
break the moment an asset changes, and the composition silently renders the wrong length or crops the frame.

**Frame and time confusion.** Remotion thinks in frames at a stated fps. Code that treats seconds as frames,
or mixes the two in sequencing delays and trims, shifts every element by a constant factor. The video still
plays; everything in it is simply early or late.

**Asset handling off pattern.** Images placed without the `Img` component, fonts loaded outside the font
rules, or audio trimmed and pitched by hand instead of through the audio rule's approach can produce flicker,
missing glyphs, or renders that differ between preview and final output.

**Decodability assumed.** The `can-decode` rule exists because not every video a user supplies can be decoded
by the browser. Skipping that check means the failure appears at render time, after the composition is built
around the asset.

## Procedure

1. List the topics the delivered code touches (animation, captions, audio, sequencing, and so on) and name the
   rule file for each from the subject's index. A topic with no matching rule file read is unverified by
   definition.
2. Open each matching rule file and compare the code against its stated pattern and examples, point by point:
   hooks used, component choices, parameter names, and ordering.
3. Check every composition definition against `rules/compositions.md` and `rules/calculate-metadata.md`.
   Duration, dimensions, and props that depend on assets must be computed, not hardcoded literals.
4. Where durations or dimensions of media are used, confirm they come from the Mediabunny helper route the
   rules describe, and that a decodability check exists for user-supplied video.
5. Audit frame arithmetic: every delay, trim, and duration should be in frames consistent with the composition
   fps, or converted explicitly. Flag any place seconds and frames are mixed without conversion.
6. For captions, identify which of the three routes applies (display, SRT import, transcription) and verify
   the code follows that route, including word highlighting for the TikTok-style display pattern where
   claimed.
7. For embedded media, verify images use the `Img` component, GIFs use the timeline-synchronized approach, and
   video and audio props (trim, volume, speed, pitch) match the corresponding rule files.
8. Refuse a pass for any section whose governing rule file cannot be produced and compared. "Standard
   Remotion" is not the claim being checked; the rule files are.

## Verdict form

`REMOTION-BEST-PRACTICES-VERIFY: PASS` or `REMOTION-BEST-PRACTICES-VERIFY: FAIL <mode> <evidence>` with fields: topics in scope, rule files compared, compositions checked, and the specific deviation found.

## Worked example

Example run: an agent delivers a product video whose captions were generated from an `.srt` file, with the
timing written by hand into an array. The checker maps captions to `rules/import-srt-captions.md`, which
prescribes the `@remotion/captions` import route, and finds the composition duration hardcoded at 900 frames
although the source video runs longer per `get-video-duration`. Verdict: `REMOTION-BEST-PRACTICES-VERIFY: FAIL
wrong-rule-route captions hand-built instead of @remotion/captions import; hardcoded-metadata duration=900
frames vs measured asset length`. The code is reworked against the two rule files before the render is
trusted.

## Limits

This checker compares code against the rule files as written. It cannot judge whether the resulting video is
beautiful, well paced, or on brand, and it does not render the composition, so runtime errors that only appear
at render time are outside its verdict. Where a rule file is ambiguous, the checker reports the ambiguity
rather than inventing a stricter rule.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "remotion-best-practices-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
