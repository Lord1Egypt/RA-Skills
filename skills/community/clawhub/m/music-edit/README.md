# Music Edit

Keep the quiet opening from one piano take. Borrow the lift from a second take. Land it on the moment the road opens up and the valley appears.

This ClawHub edition includes both audio sources, the score, prompts, arrangements and offline rendering tools for [The Last Hairpin](docs/piano.md). It is based on [Leo Stehlik’s Music Edit](https://github.com/LeoStehlik/music-edit/tree/a21449aae48ed2f2b20d50cf1558968dbee2e470). This distribution uses [MIT-0](LICENSE).

## Setup

Run these commands from the installed skill folder. Bash, Python 3.10 or later with venv support and FFmpeg with Rubber Band, ebur128 and libmp3lame are required. The Python dependencies are NumPy, SciPy and SoundFile. The optional source-generation, remote-rendering and stem workflows are independent of this setup.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/music doctor
bash scripts/music selftest
bash scripts/music demo "$HOME/Music/Hairpin-demo"
```

Open `cut/cut.mp3` and `late/late.mp3` inside the new project. Start at 12 seconds to compare the two reveals. The first opens up at 15 seconds. The second holds the corner for an extra 2.5 seconds. Both return to the same closing passage.

The launcher discovers a local `.venv` or takes a trusted interpreter path from `MUSIC_PYTHON`. The examples use Bash explicitly so they also work after an archive install without executable bits. If the skill is reinstalled, recreate the environment or keep it outside the skill with `MUSIC_PYTHON`.

## Try a brief

> Take the opening from the first WAV and the chorus from the second. Give me 30 seconds with a lift at the 15-second cut and a quieter last five seconds. Keep both takes intact. Deliver a 24-bit WAV, a listening MP3 and a cue sheet.

See [the recipe reference](references/recipe.md), [editing to picture](docs/workflow.md), [the piano walkthrough](docs/piano.md) and [the extended and club mixes](docs/remixes.md). Use `bash scripts/music demo --study NEW_DIR` for the separate synthetic rhythm exercise.

## Local and optional operations

The default tools process user-selected local recordings and write outputs to a new directory. Inspect unfamiliar recipes before rendering because their source paths select local files. The editor keeps decoded audio in memory. An automated join check cannot judge a musical transition.

The optional CPU separator needs a separate model download and TorchAudio. The optional SSH mode uses existing host verification and SSH authentication. Its target must be an executable launcher on a trusted workstation. These modes are configured explicitly. The core workflow needs no credentials.
