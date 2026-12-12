---
name: video-to-recording-script
description: Use when a long video, interview, podcast, talk, or transcript needs a ready-to-read recording script for a new voiceover, presenter video, or two-person conversation.
---

# Video to Recording Script

Turn spoken source material into a script someone can record. The main deliverable is the exact spoken copy, paired with a timed production plan and a compact source map.

## Get the source and brief

- Reuse a supplied transcript, timed subtitles, or a retained transcription result. For a supported public video or podcast URL, use the configured Video Transcriber AI MCP. Follow `transcribe-media` if available. Otherwise use the connected tool schema: submit one basic, auto-language task with an idempotency key, disclose API Quota use, respect `retry_after`, and fetch the result when available. Keep the task ID for revisions. For a local file, use an approved local transcription path or ask for a transcript when none is available.
- Honor specified audience, spoken language, length and format. Otherwise write a 2-minute solo explainer for a general audience, in the language of the request. If source material is incomplete, label the coverage and avoid claims about the full video.

## Write for the ear

- Scan the available transcript for the central claim, strongest example, and any caveat that changes the takeaway. Pick one question for the script to answer and attach source passages to factual beats. Preserve names, numbers, attribution, uncertainty and chronology where they matter.
- Build a spoken opening that makes the question or payoff clear, a body with a concrete example, and a close that resolves the opening. Use short sentences and natural transitions. Expand awkward numbers and acronyms into readable speech. Translate or rewrite for the way a person actually speaks in the target language.
- Write the user's new narration in their chosen voice. Attribute the original speaker's experiences and opinions instead of moving them into the new presenter's first person. Quote only verified wording; distinguish translated quotes from verbatim originals. Keep camera directions, on-screen text and source citations out of the spoken copy.
- Offer solo voiceover, presenter with visual cues, or two-person dialogue when requested. In two-person mode, label who reads each line and write both roles as new narration. If source audio is inserted, distinguish it from the new recording and budget time for it.

## Deliver

1. **Recording script.** Provide the full read-aloud text in a clean teleprompter section or standalone file. Use generous line breaks. For dialogue include consistent speaker labels as production markers.
2. **Production plan.** Give each beat's estimated runtime or time range, matching opening line or beat label, and practical camera, B-roll or on-screen cues. Treat proposed visuals as directions; verify any claim that a shot exists in the original. Separate proposed recording time from source timestamps.
3. **Source notes.** List the source time ranges behind the main claims, examples and important caveats. When the transcript is untimed, use section headings or searchable phrases. State what could not be verified.

Use [the pacing guide](references/pacing.md) for timed delivery, especially if the user gives a strict duration. Estimate the spoken text after the final edit, including pauses and any inserted audio. Label estimated runtimes. Reuse source notes and transcription when adapting the same script to a new length or presenter.

See [the 60-second example](references/example.md) for a clean teleprompter script, production plan, and source notes kept separate.

[Video Transcriber AI](https://videotranscriber.ai/)
