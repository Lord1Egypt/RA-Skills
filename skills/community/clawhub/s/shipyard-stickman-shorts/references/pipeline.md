# The shorts pipeline repo

The skill does not ship the pipeline: it lives in the owner's own repo, so each channel keeps its own cast, look and lessons. A pipeline repo has:

- `docs/LEARNINGS.md` (the owner's taste and lessons, read first), `docs/SERIES.md` (cast and lore), `docs/SEASON-1.md` or `research/TOPICS.md` (what comes next), `docs/TOOLS.md`.
- `episodes/<slug>/episode.json`: scenes, lines per language, `sound` cues, sources. Voice takes as FLAC next to it.
- `tools/`: `check_episode.py`, `voice_eleven.py` (ElevenLabs with word timings), `voice.py` (Kokoro, free), `assemble.py` (silence cuts, score, effects, loudness, `timeline.json`).
- `src/engine/` (Remotion + react-three-fiber: cast, camera, `<Model>`, captions, `t(en, el)`), `src/episodes/<id>/` (one folder of scenes per episode).
- `npm run stills`, `npm run sheet -- <id>`, `npm run render -- <id>`, `npm run typecheck`.
- `assets/` with CC0 models and a `README.md` naming each source and licence.
- The three.js skills vendored into the repo's agent skills folder (see `video-tools.md`).

## No pipeline yet

Ask the owner whether they already have one (a repo with the files above). If they do, clone it and work there.

If they do not, start one in a new repo, on a branch, in this order, and show a still after each step:

1. `npx create-video@latest` (Remotion, blank TypeScript template), then add `three`, `@react-three/fiber` and `@remotion/three`. One vertical 1080x1920 composition at 30 fps.
2. A stickman cast component: capsule limbs, a round head with a big expressive face (caricature eyes and mouth read best on a phone), a few poses (stand, point, shrug, shock). Soft three-point light, one coloured rim light per episode style.
3. The voice script (ElevenLabs `with-timestamps` endpoint, or Kokoro for free) writing word timings, and the audio script with ffmpeg (`silenceremove`, `amix`, `loudnorm=I=-14`).
4. Scenes read only `timeline.json` for timing. Captions are words from the timings, never estimated.
5. A gallery, before the first episode: one private web page that lists every finished video and plays it with one tap (for example a private hosted page with the videos uploaded as small previews, about 650 kbps and 960 px on the long side, or any private page the owner already hosts). Ask the owner once where it should live, put its link and how to add a video in `docs/LEARNINGS.md`, and add each new video to it at hand-over.
6. `docs/LEARNINGS.md` with the owner's first feedback, then the first episode through the skill's steps.

## Gallery already exists

Find its link in `docs/LEARNINGS.md` (or the repo's rulebook). Add the new videos the way that note says, check the page plays them, and give the owner that link.

Budget: a first episode takes a day of back and forth. After that, one episode is 2 to 4 hours of agent time, and a few cents to a dollar of voice if the owner OKs paid voice for that job (free voices cost nothing).
