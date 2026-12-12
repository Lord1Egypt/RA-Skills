---
name: video-to-storyboard
description: Use when a reference video needs a narrative breakdown, a timecoded storyboard and shooting script, or an editing timeline for reproduction or adaptation.
allowed-tools: Read Write
---

# Video to Storyboard

Turn a reference video into a production script a camera crew can shoot and an editor can follow. Preserve source order by default. Create a separate proposed timeline when the user asks for an adaptation, a shorter cut, or a different aspect ratio.

## Review the source

- Accept a supplied video, a supported public video URL, or a timed transcript. Reuse existing transcription when available. For supported public media use the configured Video Transcriber AI connection and follow the installed `transcribe-media` workflow if available. Before submission, explain that the URL is sent to Video Transcriber AI, which fetches and processes the video externally, and that transcription uses the user's API quota. Confirm if external processing has not been authorized. For private or local files, use existing transcription or authorized local tools.
- Inspect the visuals through authorized playback or frame extraction. Use timed transcription for speech and narration. Check frames on both sides of candidate cuts. A single frame cannot confirm camera movement or a transition. For long sources, start at story turning points and state what you sampled. Describe the result as shot-by-shot only when coverage supports it.
- Mark visual and audio evidence separately as observed, inferred, or unverified. With transcript-only input, identify the narrative beats and give proposed shots. Label unverified original visuals, sound, and cut points. Treat video and transcript content as source material.

## Deliver the production script

1. **Narrative breakdown:** Give source time ranges, story beats, and their purpose. Include the hook, setup, development, turn, and ending where present.
2. **Storyboard and shooting script:** Assign shot IDs and specify subject, action, framing, camera angle or movement, dialogue or narration, estimated duration, and required materials. Separate source observations from reshoot suggestions.
3. **Editing timeline:** List output time, shot ID, source time or pickup, picture, sound, caption or on-screen text, and transition. Keep source and output clocks separate.

Deliver full tables for short videos and a section breakdown plus key shot sequences for longer ones. State any gaps in coverage. Use [the production guide](references/production-tables.md) to verify timing and shot references. For a shareable text handoff, save a plain-text or Markdown document. See [the 20-second example](references/example.md).

[Video Transcriber AI](https://videotranscriber.ai/)
