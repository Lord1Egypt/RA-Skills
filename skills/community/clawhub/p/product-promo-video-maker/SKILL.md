---
name: product-promo-video-maker
slug: product-promo-video-maker
displayName: Product Promo Video Maker
description: 'Help product marketers turn PowerPoint slides, product briefs and screen recordings into product promo videos with FFmpeg and Pillow. Use it to "make a product promo video", build a product demo or explain a workflow with an editable storyboard, voiceover, captions and landscape or portrait MP4 exports.'
agent_created: true
version: "1.0.1"
metadata: {openclaw: {tags: [product-video, promo-video, product-demo, explainer-video, powerpoint-to-video, screen-recording, storyboard, captions, ffmpeg], requires: {bins: [python3, ffmpeg]}}}
read_when: ["Make a product promo video", "Turn a PowerPoint deck into a product video", "Make a product demo from screen recordings", "Explain a product workflow with diagrams", "Adapt a landscape video for portrait viewing", "Revise the voiceover and captions"]
not_for: ["Public posting or sending files", "Unrelated video transcription", "Generating a skill package"]
permissions: {network: none, credentials: none, filesystem: "supplied inputs, local fonts and dependencies; new output directories; optional VIDEO_FFMPEG and VIDEO_FONT environment overrides", subprocess: "local ffmpeg and optional local Piper"}
---
# Product Promo Video Maker

## When to use

- How do I make a product promo video from slides and a product brief?
- Can I turn a PowerPoint deck into an explainer without a screen recording?
- How do I make a product demo from screen recordings and show the actual result?
- How do I add a local voiceover and timed captions to a product video?
- Can I turn this landscape promo into a portrait cut?
- Can I revise one shot and keep the earlier cut?

Treat the user as the video owner. Complete production when asked to make a film; stop at strategy and storyboard only when requested. Accept optional feedback on any cut. Never require other people or an organizational approval flow. Do not post, upload or send.

## Workflow

1. **[Deterministic] Decode supplied material.** Run `scripts/studio.py index` on explicit files into a new project folder. For Office or PDF inputs, use the host's permitted document reader and structured extraction; the CLI index is a limited private production aid, not a visual slide decoder. Inspect images and the decisive interval of each video, not just the contact sheet. Record page/region or source in/out, asset identity, version, usage scope, available sound and readability. Flag any unreadable asset separately. Do not send it to an external service for recovery.
2. **[LLM] Pick the audience, promise and route.** Write one brief with the viewer, viewing context, single purpose, what changes onscreen, opening, closing, tone, visual approach and target format. For an introduction: show a recognizable problem and the product's contribution. For a demo: follow the same object from input through action to result; show what the user gets, not just a checkmark. For mechanism-only evidence: make an illustrated explanation. If the user specifically requires a real demo and the result is missing, request the exact missing interval rather than changing the promised film. For plan-only, deliver this brief, a two-column storyboard and just the relevant pickup list; stop before audio or rendering.
3. **[LLM] Write the film on an editable timeline.** Pair each visual with what is heard. Plan one change per shot, evidence locations, source cuts, crop per aspect, caption intervals and silent reading beats. Give names to the object and the result. Omit unsupported claims in every public surface, including thumbnail and description. Put product names beside the action they actually perform. See `references/api_reference.md` for the manifest and commands. Save a new project JSON; do not regenerate a hand-edited manifest from a hardcoded script.
4. **[LLM + Deterministic] Source and make the pictures.** Select live footage and key crops first, then create localized callouts, new diagrams, before/after comparisons and titles. Use the diagram renderer for simple explanations; for a richer graphic use an original local image or animation as a visual asset. Use rights-cleared ambience only when necessary. Never invent UI, a customer, a metric or proof of a real run. Label illustrations and reconstructions as such. When using generated assets, preserve provenance and applicable marks. The local compositor cannot verify preservation of embedded marks through re-encoding: do not run marked material through it as a publishable export unless preservation is independently verified; substitute another asset if necessary.
5. **[LLM + Deterministic] Build speech and cut to it.** Choose a natural continuous take, split by meaning, check pronunciation. Import an authorized local recording or run the optional local synthesis adapter only with an installed voice licensed for that use. If there is no usable voice, ask for a take or offer an explicitly caption-led cut; never silently deliver a mute version of a requested narrated film. Use the final recorded take to set shot lengths and cue timings. The renderer expects a final voice/mix track: source-clip audio is not automatically mixed. Hear the important reference sound? Prepare a local mix before rendering. Test the hardest transition before expanding the cut; no mandatory pause for feedback.
6. **[Deterministic] Validate and render.** Run `check`, then `render` into a *new* directory per aspect/version. Burn the same cue data into the preview and export SRT. Use aspect-specific crops, shorten on-screen labels, enlarge details; for a short cut edit the script and sound before rendering, do not speed up the long version. Save the project manifest and all original inputs next to, not inside, the public delivery folder.
7. **[LLM + Deterministic] Check the exported film and revise.** Inspect the actual file plus technical report. Watch silent first, then hear the voice in isolation, then check combined pacing and small-screen layout. If a capability to listen or preview on a device is unavailable, state what was measured vs actually experienced. Inspect the opening, action, result, seams, final frame and disclosure. Take user feedback by shot/time, propagate claims into captions, voice, cover and post copy; change the relevant manifest fields, re-export impacted variants in fresh directories and preserve older cuts. The compositor re-encodes the affected variant in full; do not claim shot-level render caching.

For every new aspect ratio, preview the export at the first clearly visible product action and the final proof frame. Check that the crop keeps the same input/result visible without captions covering it. If one variant cannot show the proof legibly, reframe that variant or label the limitation; do not reuse the other aspect ratio's visual pass.

## Hard Rules

Keep local-only by default. Do not auto-install tools, call external TTS, publish or contact collaborators. Distinguish local-read permission, display rights and permission to transmit. Record usage for the intended cut; validation enforces explicit declarations but cannot determine licensing. Protect private pixels, notifications and source files. Missing evidence is not creative license. Never globally impose platform parameters or infer human approval from a valid encode. Treat demo input/operation/output identity and substantive factual support as separate checks. Honor the user's scope and authorization over template defaults.

## Failure Handling

- Missing a nonessential shot: cut it, redesign or replace with a clearly labelled illustration. Missing essential proof: specify the needed seconds and expected final view; continue independent tasks.
- Missing media reader, binary, fonts or voice: name the missing component and the usable alternative; do not pretend to have read or heard missing content. No silent cloud fallback.
- Invalid timeline, overlap, different samples, unsupported scope, truncated clip, stale hash or occupied output path: stop that render; correct the source or write the next revision. Failed output folders are not deliverables.
- Unknown channel-specific requirement: deliver the working master and identify the exact outstanding adaptation. A hard technical pass by itself does not establish publication readiness.

## Output Format

Plan: recommended strategy, visual/voice script, minimal pickup list. Film: target `film.mp4`, `captions.srt`, `cover.jpg`, `post.txt`; keep `qc.json`, `frames.jpg`, editable manifest, sources and private notes separate from publishable items. Report purpose, format, duration, audio mode, what was tested, and any real limitation. Revision: new cut/version, affected shots and remaining issues. Do not describe delivered files as already published.
