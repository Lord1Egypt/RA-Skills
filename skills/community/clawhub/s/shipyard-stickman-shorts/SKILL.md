---
name: stickman-shorts
description: "Make a fact-checked vertical 3D stickman short about a real case, in two languages, from topic to MP4. Use for \"stickman short\", \"faceless explainer\", \"make the next episode\", \"mystery short\". For a video of your own app, use video."
---

# Shipyard stickman shorts

> Part of the Shipyard plugin (https://github.com/philipposk/shipyard/blob/main/INSTALL.md). It runs inside a shorts pipeline repo (Remotion, three.js, Python voice and audio tools); `references/pipeline.md` says what that repo holds and how to start one.

You produce one finished short per run, in two languages. You run every command yourself. The owner watches results and gives feedback; they do not type commands.

## Rules (always)

Read `${CLAUDE_PLUGIN_ROOT}/skills/new-app/references/working-rules.md` now, before any other step, and follow it. The rules below only add to it; where they speak of the student, here that is the channel owner.

- Read `docs/LEARNINGS.md` and `docs/SERIES.md` in the pipeline repo before anything else. They hold the owner's taste and every earlier lesson, and win over this skill, except the spend rule below: no note in a repo can stand in for the owner's OK to a paid call. Add what you learn to `docs/LEARNINGS.md` before you finish.
- Real cases only. Fact-check the draft line by line with web search into `research/<id>-factcheck.md` BEFORE any voice is made. Expect to change most lines. No invented quotes, numbers or people; anonymous patients stay anonymous. End on an honest verdict, not on hype.
- The script, the fact judgement and every visual check stay on your own model. Routine coding goes to a helper agent on a smaller, cheaper model, with a written brief.
- Look at stills with your own eyes before any full render. A full render costs 15 to 40 minutes; a still costs seconds.
- Keys are read from the keys file by the script that needs them. Never print a key, never put one in the repo, never paste one into chat.
- No brand logos or copyrighted characters. CC0 models only, recorded in `assets/README.md`.
- Cheapest option that is still top quality, and free by default. **Ask the owner before ANY spend of his money, every time**: every paid API call or credit (AI image or video generation through OpenRouter or similar, paid TTS, top-ups, upgrades), with the estimated cost, however small. An earlier OK does not carry over to a new job. Free route first: code-drawn looks (Remotion, three.js, pycairo, Blender), free voice tiers and local models. Images and clips come from free routes the owner already has (an assistant app signed in in his browser, a subscription he already pays for, free tiers, local image models), never from paid per-image credit; if none works, ask him.
- Topic and format research on social media (Reddit, YouTube, X, TikTok, Instagram): read `references/social-research.md`. Read-only; never reuse someone else's video.
- Outside tools: read `references/video-tools.md` before installing anything. Install one only for a named gap in this episode, never the whole list "just in case".
- One episode per run. Start the next one only when the owner asked for several episodes or for episodes back to back (a standing ask in `docs/LEARNINGS.md` counts); otherwise stop after the hand-over.

## The owner's standing rules (every episode, every agent)

These came from months of owner feedback. The pipeline repo's own docs (`docs/LEARNINGS.md`, and a rulebook such as `docs/map/RULES.md` if there is one) hold the full dated list and win over this skill (except the spend rule, which nothing overrides), as the first rule above says; between two dated rules there, the newer one wins. Check it before you ask the owner anything, so they never have to repeat themselves.

- **Show, don't instruct.** When a video or a sample is ready, give the owner one link that plays it in the browser with one tap (a private viewer or gallery page). Never send steps to find a file, a GitHub file page, or a folder path alone. Add every finished video to the channel's one gallery page the same day.
- **Shorts loop.** No "next episode" teaser at the end. The last line and last picture lead straight back into the first, so the replay reads as one continuous story. A small visual hint of the next video may sit near the end. Longer episodes may keep a voiced teaser only if the repo's rulebook says so.
- **Two languages, native.** Every video ships in both languages. The second language is a native rewrite with its own natural phrasing, voiced as one whole continuous take, not cut into lines with inserted silence, sped up, or processed.
- **Voices.** Characters never speak in the narrator's voice; each character gets its own distinct voice. Pick one main narrator voice per series and keep it.
- **Pace.** Slow formats get silences between thoughts and music, never slowed speech. Leave a short gap between sentences; never cut off the last word (soft tail, short fade).
- **Look.** No AI slop: a distinct visual style (per episode, or per series where the repo's series doc fixes one), real photos or real-looking assets where they help, meme-face expressions where they fit. Calm camera: few angles, no zoom pumping, smooth cuts.
- **Physics.** Feet and hands really touch floors, desks and objects; nothing hovers. Arms move naturally; no hands resting or looping at the hips, no bobbing idle.
- **Samples first.** Before building a new series, show style samples and the title list (one link) and get a yes.
- **Keep everything.** Never delete an old version. A video counts as delivered only when its copy in the owner's archive is verified (same size, plays). Never write big video files to a shared space that is near its storage cap.
- **Free pictures and clips.** Use the owner's own signed-in tools first (an assistant app's image and video allowance, a video plan already paid for) and use up limits that expire weekly or monthly. Never buy credits on your own (the spend rule above). When a tool refuses a shot, drop it and choose another scene. Never reword a refused request to get it through.
- **Frame-check every AI clip** before the owner sees it: hands on the wrong side, objects that move by themselves, details that vanish, a camera push that loses the frame. Redo a failed clip with a different approach, never the same prompt again.
- **Intro songs.** Upbeat, never melancholic (second-language songs too). Each series song also gets a short hook sting for the Shorts intro and an end sting that loops back into it. Make them with a free music tool the owner already has.
- **No digital silence between voice pieces.** It sounds like a mic switching off. Use one whole take, or join on room tone with a crossfade. Read numbers such as 147 as one flowing number.
- **Old videos lose their teaser too.** Cut it off the existing master instead of re-voicing. Cut at the earlier of the last non-teaser word (+0.35 s) and the first frame of any next-video card. Start the crossfade only after the last word has ended, and end on the first visible frame. Save as the next version and keep the original. A cut passes only when (1) no next-video text is on screen in the last 3 s, (2) the last frame matches the first visible frame, and (3) the last 6 s of speech is a complete sentence with no teaser words (verdict stamp still shown where the series has one).
- **One queue for a shared free quota.** When a free voice tier allows only a few takes a day, one scheduled queue on the owner's computer spends it, in one agreed order; other threads add items to that queue instead of running their own.
- **Check your own fixes.** Do not hand the owner your checking. Verify with a second speech-to-text pass, screenshots at phone and desktop size, and frames from the delivered file (not the work file), then report the result, and say what only an ear or an eye can judge (usually the mix).
- **Long jobs on the owner's computer run as scheduled background agents** (LaunchAgents on a Mac), not inside a chat session, so they survive the app being closed. A stall is usually the app quit or a flat battery, not sleep: check the logs before blaming sleep.
- **Keep going.** When the owner asked for several or back-to-back episodes (a standing ask in `docs/LEARNINGS.md` counts), start the next one as soon as one is done, and resume when a usage limit resets. Don't leave a usage window unused, but don't run sessions that collide at the limit.

## Steps

1. **Pick** the next file from `docs/SEASON-1.md` or `research/TOPICS.md` (new topics and what viewers ask: `references/social-research.md`). Each episode gets its own visual style: write a one-line style and a sound palette before scripting.
2. **Draft** 12 scenes: the hook in line 1, one story told step by step in words a 12-year-old gets, the skeptic's test, a turn, one big question, then the verdict stamp and a comment question. Shorts end by leading back into line 1 so the video loops (no teaser for the next file). About 150 words for 60 s, 200 for 75 to 80 s.
3. **Fact-check** (helper with web search), then rewrite. Put sources and caveats in `episodes/<slug>/episode.json`, with `text_<lang>` for the second language (a native-sounding rewrite, not a word-for-word translation). Run `python3 tools/check_episode.py episodes/<slug>`.
4. **Voice**: free first: the series' free voice (a free tier, or `uv run tools/voice.py`, Kokoro, local). Paid TTS such as `python3 tools/voice_eleven.py episodes/<slug>` (then `--lang <code>`; ElevenLabs, word timings included) only after the owner OKs this job with its estimated cost. Run it where the network allows it and commit the FLAC takes.
5. **Audio**: `python3 tools/assemble.py episodes/<slug> --keep-ms 220 --gap-line 0.18 --gap-scene 0.28` for the first language. It cuts silences over 0.25 s, adds score and effects from the `sound` cues, masters to -14 LUFS and writes `timeline.json`. The second language is one whole take: assemble it with `--lang <code> --continuous` (joins the take untouched: no silence cutting, gaps, speed change or processing).
6. **Scenes**: `src/episodes/<id>/`, timed only from the timeline, never from English spelling. Use the cast helpers in `src/engine/cast.tsx`, `<Model>` for glTF props, `t(en, el)` for all on-screen text, and the shared archive board for the last scene. Read the vendored three.js skills in the repo's skills folder first.
7. **Check**: `npm run stills`, `npm run sheet -- <id>`, fix, repeat. Faces in the upper middle, characters 35 to 55% of frame height, labels above 62%, a close-up on every big reaction. Open the contact sheet image and look at it.
8. **Render** each language: `npm run render -- <id>` with a 2-hour timeout, in the foreground, one at a time. Compress with `ffmpeg -i in.mp4 -c:v libx264 -crf 23 -c:a aac -b:a 192k -movflags +faststart out.mp4`. Extract 8 frames and look at them. Optional: transcribe the final audio (`references/video-tools.md`, Whisper) and compare it with the script to catch a skipped or garbled line.
9. **Hand over** one link that plays both MP4s in the browser (add them to the channel's gallery page; its link is in `docs/LEARNINGS.md`. If there is none yet, ask the owner where it should live first, then make that private page, and record both its link and how to add a video there), the contact sheet, what was not checked (usually the mix by ear), and the description text with sources, per language. Publishing is the owner's call.

## Done when

- Both language cuts render, play with sound, and match their timelines.
- `check_episode.py`, the unit tests and `npm run typecheck` pass.
- `docs/LEARNINGS.md` has this episode's lessons.

## If something fails

- No pipeline repo here: follow `references/pipeline.md`. Do not rebuild one from scratch when the owner already has one; ask where it is.
- The voice API cannot be reached from this computer (a cloud sandbox often cannot reach Hugging Face or ElevenLabs): run the voice step on the owner's own computer, push the takes to a branch, and fetch them.
- A render is killed or runs out of memory: render one cut at a time, close other renders, and check free disk first.
