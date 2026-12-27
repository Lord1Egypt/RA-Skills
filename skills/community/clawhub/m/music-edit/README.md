# Music Edit

Write a bass line and drum break for a 24-second animation. Move the final chord of a channel ident by fifteen frames. Or carry a synth line across five edits of two piano takes.

Music Edit 1.1.0 adds Orbital, a CPU synthesiser and pattern sequencer with thirteen instruments. The instruments, editable scores, two piano recordings and normal editing tools all ship together. This ClawHub edition is based on [Leo Stehlik’s Music Edit](https://github.com/LeoStehlik/music-edit/tree/4679f4b61a6881672136877b877043c199f5a6f8) and uses [MIT-0](LICENSE).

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

## Try the three new scores

```bash
bash scripts/music synth orbital "$HOME/Music/Orbital"
bash scripts/music synth ident "$HOME/Music/Ident"
bash scripts/music synth blue-hour "$HOME/Music/Blue-Hour"
```

* **Orbital Return** uses 494 events, including 17 chart ticks and a 2.275-second clock sweep. Its 16 bars at 160 BPM make a 24-second loop.
* **Signal Check** is an eight-second ident. The logo lands six seconds in, at frame 180 at 30 fps.
* **Blue Hour** layers the synthesiser under two recorded piano takes. The rise peaks at 15 seconds and the last chord fades out at 30.

Every build includes a WAV, MP3, editable `recipe.json`, a report and cue sheets. [Write a new score](references/synth.md) or start from one of the examples. The synth sheet reports trigger times before any clip edits.

## Try a brief

> Take the opening from the first WAV and the chorus from the second. Give me 30 seconds with a lift at the 15-second cut and a quieter last five seconds. Keep both takes intact. Deliver a 24-bit WAV, a listening MP3 and a cue sheet.

See [the recipe reference](references/recipe.md), [editing to picture](docs/workflow.md), [the piano walkthrough](docs/piano.md) and [the extended and club mixes](docs/remixes.md). Use `bash scripts/music demo --study NEW_DIR` for the separate synthetic rhythm exercise.

## Local and optional operations

The default tools synthesise instruments or process user-selected local recordings and write outputs to a new directory. Inspect unfamiliar recipes before rendering because their source paths select local files. The editor keeps decoded audio in memory. An automated join check cannot judge a musical transition.

The optional CPU separator needs a separate model download and TorchAudio. The optional SSH mode uses existing host verification and SSH authentication. Its target must be an executable launcher on a trusted workstation. These modes are configured explicitly. The core workflow needs no credentials.
