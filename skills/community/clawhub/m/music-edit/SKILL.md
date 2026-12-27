---
name: music-edit
description: Compose original electronic scores, loops, jingles and frame-timed cues, or edit and remix recordings. Use the local synthesiser and sequencer alongside WAV, MP3 and FLAC takes for beat-aligned cuts, pitch or tempo changes, stem separation and scoring to picture.
license: MIT-0
metadata: {"version":"1.1.0","openclaw":{"emoji":"🎹","homepage":"https://github.com/LeoStehlik/music-edit","os":["darwin","linux"],"requires":{"bins":["bash","python3","ffmpeg"]},"envVars":[{"name":"MUSIC_PYTHON","required":false,"description":"Optional absolute path to the Python interpreter for local editing."},{"name":"MUSIC_STEMS_PYTHON","required":false,"description":"Optional interpreter for CPU separation with PyTorch and TorchAudio."},{"name":"MUSIC_WEIGHTS","required":false,"description":"Optional local path to the checksum-verified HDemucs weights."},{"name":"MUSIC_REMOTE","required":false,"description":"Optional trusted SSH destination. Leave unset for local rendering."},{"name":"MUSIC_REMOTE_BIN","required":false,"description":"Absolute path to the executable launcher on the optional remote host."},{"name":"MUSIC_REMOTE_DIR","required":false,"description":"Working directory on the optional remote host."}]}}
---

# Music Edit

Use the launcher in this skill. Run `bash "{baseDir}/scripts/music" doctor` first, substituting the installed skill directory for `{baseDir}`. The examples below use commands relative to that directory. Use absolute project paths when working elsewhere.

Read [setup](README.md#setup) if dependencies are missing. Local editing uses Bash, Python 3.10+, NumPy, SciPy, SoundFile and FFmpeg. Use the local mode by default. Orbital generates instrument sounds locally. The Blue Hour example adds two bundled piano takes. Neither requires network access or a model download. Render to fresh folders outside the skill, and keep source recordings intact.

The optional [SSH workflow](docs/workflow.md#render-on-another-machine) runs on an operator-configured host with existing SSH access. The optional [separator](references/stems.md) needs PyTorch, TorchAudio and a separate weights file. Use these paths only when requested. ACE Music can generate source material separately. This skill does not call it or control a video editor.

## Try the sequencer

Run `bash "{baseDir}/scripts/music" synth ident /path/to/new-session` to create an eight-second sting from scratch. Copy the resulting `recipe.json` to a new name next to it, edit the notes and use the render command for a new build.

## Try a picture edit

For a demonstration, run `bash "{baseDir}/scripts/music" demo /path/to/new-session`. The two versions of The Last Hairpin place the reveal at 15 and 17.5 seconds and finish at 30 seconds. Give the user both listening paths and the A/B timings.

## Compose or add a part

- For an original instrumental, use [the score reference](references/synth.md). Set the duration, tempo, motif and picture cues in JSON. Program the notes and percussion directly. Use a fixed seed for revisions. No model or source recording is needed.
- Start from `bash scripts/music synth orbital PROJECT/loop` for the 24-second Glimmer score, `bash scripts/music synth ident PROJECT/logo` for an eight-second sting or `bash scripts/music synth blue-hour PROJECT/ride` for synths under two recorded piano takes. Pick a fresh folder. These examples are starting points for edits.
- Revise a copy of the saved `recipe.json` beside it. Use `bash scripts/music render` for the next mix. A project-level `layers` array carries a part across several edits. `synth-cues.csv` gives trigger times relative to each synth source. Check offsets, crossfades and final frame positions separately.

## Work with recorded takes

1. Identify the source takes, what must survive the edit, and exact picture cues or target duration. Prefer a lossless source. For dialogue, mark where the music should recede. For a club mix, agree on the beat count of the intro and outro.
2. Run `bash scripts/music doctor` on a new setup. Run `bash scripts/music analyze FILE --bars` and `bash scripts/music inspect FILE` for each take. Treat tempo, phase and changes as clues. Verify the first downbeat, the last downbeat and the phrase around each transition. Check half and double time. A change of kick pattern can sound like a tempo change.
3. For expressive keys or drifting time, use seconds or independent grids. Keep decays, pickups and consonants. When combining takes, check key and phrasing. Test the join in a short cut before building the full edit.
4. If a vocal would repeat in a loop, find an instrumental passage or use [optional separation](references/stems.md). Listen for bleed when possible. Adding an extracted part over its original mix can double that part.

## Arrange and verify

- Read [the recipe reference](references/recipe.md) for precise units. Copy an arrangement into a new revision. For an editable piano cue, see [the 30-second ride](examples/piano/edit.json) and its [late reveal](examples/piano/late.json). Use [the ACE walkthrough](docs/piano.md) when working from generated takes. The bundled audio is sufficient to render both edits offline. The [extended](examples/system/extended.json) and [club](examples/system/club.json) examples show stem layering and timed vocal repeats.
- Render with `bash scripts/music render PROJECT/edit.json PROJECT/builds/v1`. Use a fresh output name. For a frame cue, divide the elapsed frame count by the actual frame rate. Set `target_seconds` and check individual marker positions in `cues.csv`.
- Inspect `report.json` for duration, loudness, true peak and `join_alerts`. A flagged onset deserves an audition. An empty list cannot establish musical continuity. Check for clipped words, ambience tails, drum flams and phase when playback is available. Say which checks you performed.
- Give the listener paths to the WAV and MP3, the timings of the key decisions and any compromises. Keep the recipe and cue sheet with the project. Use `bash scripts/music deliver DEST BUILD [BUILD ...]` to make a local listening folder when requested. Publishing music requires separate authorization.
