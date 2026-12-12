---
name: stickman-shorts
description: "Make a fact-checked vertical 3D stickman short (60 to 90 s) about a real case, in English and a second language, from topic to MP4: research, script, AI voices with word timings, code-built 3D scenes, sound, captions, render. Also says which outside video tools and skills to install, only when one beats what the pipeline already does. Use for \"stickman short\", \"faceless explainer\", \"make the next episode\", \"shorts channel\", \"mystery short\", \"Greek and English short\", or \"/shipyard:stickman-shorts\". For a video of your own app, use video instead."
---

# Shipyard stickman shorts

> Part of the Shipyard plugin (https://github.com/philipposk/shipyard/blob/main/INSTALL.md). It runs inside a shorts pipeline repo (Remotion, three.js, Python voice and audio tools); `references/pipeline.md` says what that repo holds and how to start one.

You produce one finished short per run, in two languages. You run every command yourself. The owner watches results and gives feedback; they do not type commands.

## Rules (always)

Read `${CLAUDE_PLUGIN_ROOT}/skills/new-app/references/working-rules.md` now, before any other step, and follow it. The rules below only add to it; where they speak of the student, here that is the channel owner.

- Read `docs/LEARNINGS.md` and `docs/SERIES.md` in the pipeline repo before anything else. They hold the owner's taste and every earlier lesson, and win over this skill. Add what you learn to `docs/LEARNINGS.md` before you finish.
- Real cases only. Fact-check the draft line by line with web search into `research/<id>-factcheck.md` BEFORE any voice is made. Expect to change most lines. No invented quotes, numbers or people; anonymous patients stay anonymous. End on an honest verdict, not on hype.
- The script, the fact judgement and every visual check stay on your own model. Routine coding goes to a helper agent on a smaller, cheaper model, with a written brief.
- Look at stills with your own eyes before any full render. A full render costs 15 to 40 minutes; a still costs seconds.
- Keys are read from the keys file by the script that needs them. Never print a key, never put one in the repo, never paste one into chat.
- No brand logos or copyrighted characters. CC0 models only, recorded in `assets/README.md`.
- Cheapest option that is still top quality. Paid voice (ElevenLabs) is worth it: robotic voices were the first complaint. Everything else in the pipeline is free.
- Outside tools: read `references/video-tools.md` before installing anything. Install one only for a named gap in this episode, never the whole list "just in case".
- One episode per run. Start the next one only when the owner asked for several episodes or for episodes back to back (a standing ask in `docs/LEARNINGS.md` counts); otherwise stop after the hand-over.

## Steps

1. **Pick** the next file from `docs/SEASON-1.md` or `research/TOPICS.md`. Each episode gets its own visual style: write a one-line style and a sound palette before scripting.
2. **Draft** 12 scenes: the hook in line 1, one story told step by step in words a 12-year-old gets, the skeptic's test, a turn, one big question, then the verdict stamp, a comment question and a teaser for the next file. About 150 words for 60 s, 200 for 75 to 80 s.
3. **Fact-check** (helper with web search), then rewrite. Put sources and caveats in `episodes/<slug>/episode.json`, with `text_<lang>` for the second language (a native-sounding rewrite, not a word-for-word translation). Run `python3 tools/check_episode.py episodes/<slug>`.
4. **Voice**: `python3 tools/voice_eleven.py episodes/<slug>`, then again with `--lang <code>` (ElevenLabs, word timings included). Free fallback: `uv run tools/voice.py` (Kokoro). Run it where the network allows it and commit the FLAC takes.
5. **Audio**: `python3 tools/assemble.py episodes/<slug> --keep-ms 220 --gap-line 0.18 --gap-scene 0.28` per language. It cuts silences over 0.25 s, adds score and effects from the `sound` cues, masters to -14 LUFS and writes `timeline.json`.
6. **Scenes**: `src/episodes/<id>/`, timed only from the timeline, never from English spelling. Use the cast helpers in `src/engine/cast.tsx`, `<Model>` for glTF props, `t(en, el)` for all on-screen text, and the shared archive board for the last scene. Read the vendored three.js skills in the repo's skills folder first.
7. **Check**: `npm run stills`, `npm run sheet -- <id>`, fix, repeat. Faces in the upper middle, characters 35 to 55% of frame height, labels above 62%, a close-up on every big reaction. Open the contact sheet image and look at it.
8. **Render** each language: `npm run render -- <id>` with a 2-hour timeout, in the foreground, one at a time. Compress with `ffmpeg -i in.mp4 -c:v libx264 -crf 23 -c:a aac -b:a 192k -movflags +faststart out.mp4`. Extract 8 frames and look at them. Optional: transcribe the final audio (`references/video-tools.md`, Whisper) and compare it with the script to catch a skipped or garbled line.
9. **Hand over** both MP4s, the contact sheet, what was not checked (usually the mix by ear), and the description text with sources, per language. Publishing is the owner's call.

## Done when

- Both language cuts render, play with sound, and match their timelines.
- `check_episode.py`, the unit tests and `npm run typecheck` pass.
- `docs/LEARNINGS.md` has this episode's lessons.

## If something fails

- No pipeline repo here: follow `references/pipeline.md`. Do not rebuild one from scratch when the owner already has one; ask where it is.
- The voice API cannot be reached from this computer (a cloud sandbox often cannot reach Hugging Face or ElevenLabs): run the voice step on the owner's own computer, push the takes to a branch, and fetch them.
- A render is killed or runs out of memory: render one cut at a time, close other renders, and check free disk first.
