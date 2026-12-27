# Outside video tools: when to install, and how

The owner collected these ten open-source tools and skills. Most of them solve problems this pipeline does not have (editing filmed footage, cutting long videos). Install one only when it closes a named gap in the episode at hand, and say which gap.

## How to install efficiently

- One tool at a time, at the moment it is needed. Never all of them.
- Before installing, open the repo page: licence, last commit, open security issues. Skip anything without a licence or untouched for a year. The awesome list below grades skills for safety; prefer graded ones.
- Agent skills: shallow clone (`git clone --depth 1`) into a scratch folder, read only that skill's `SKILL.md` and the one reference you need, then copy that one skill folder into the pipeline repo's skills folder and record it (source URL, commit, licence) in `docs/TOOLS.md`. Do not install a whole skill pack into the user's global skills: every installed skill costs context in every session.
- Python tools go in the pipeline's own environment (`uv` or a venv), never system-wide. Node tools as dev dependencies, pinned.
- A tool that needs a GPU or a paid service: ask first and say what it costs.
- After it helped once, write in `docs/LEARNINGS.md` what it was good for, so the next run knows without trying again.

## The ten, and when each earns its place

| Tool | Use it when | In this pipeline |
|---|---|---|
| [three.js skills](https://github.com/CloudAI-X/threejs-skills) | Building or fixing 3D scenes | Vendored already. Read before writing scene code. Use. |
| [Whisper](https://github.com/openai/whisper) | Checking a finished render says every line, or timing a take that came without word timings (Kokoro) | Use the `small` model on the final audio; compare with the script. ElevenLabs takes already have timings. |
| [FFmpeg skill](https://github.com/kajisho5/ffmpeg-skill) | You keep writing long ffmpeg filter chains by hand | Plain `ffmpeg` is enough for compress, frames and loudness. Install only for a complex edit you cannot get right. |
| [Motion Skills](https://github.com/iart-ai/motion-skills) | Kinetic text, title cards, transitions look flat | Copy only the one skill for the effect you need (for example kinetic captions). |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | A 2D, text-led bonus clip or teaser in HTML | Not for the 3D episodes: it has no 3D rig. |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Downloading a public-domain or CC-licensed archive clip, or your own upload to check it | Check the licence of every clip before use. Never re-use someone else's video. For studying other shorts (transcripts, formats), see `social-research.md`. |
| [claude-shorts](https://github.com/AgriciDaniel/claude-shorts) | Cutting an existing long video into vertical clips | Only for repurposing a long-form episode later. |
| [Ghost Editor](https://github.com/kurbaitaev/ghost-editor) | Polishing a filmed talking-head take | Not for this channel unless the owner films themselves. |
| [MotionClone](https://github.com/LPengYang/MotionClone) | Copying motion from a reference video onto AI video | Needs a GPU and AI video. Skip unless the owner asks for AI footage. |
| [Awesome video skills list](https://github.com/zhuyansen/awesome-claude-video-skills) | Looking for a skill for a gap none of the above covers | Search it, pick the best graded one, then install as above. |
