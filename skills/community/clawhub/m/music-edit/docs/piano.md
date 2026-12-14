# One score, two piano performances, two picture cuts

The first version of *The Last Hairpin* used a synthesized keyboard and a drum machine. It proved we could land a cue on a frame. The feedback from the rider was more useful. The music sounded “meh”.

So we took the drums out, wrote a D minor piano miniature and had **ACE Music V1 Flash** play it four ways. Two performances gave us what we needed. We kept the opening of one and the high register of the other. We could then move the reveal by 2.5 seconds without asking a model to play the piece again.

[Listen to the first cut](https://raw.githubusercontent.com/LeoStehlik/music-edit/main/docs/the-last-hairpin.mp3) · [Listen to the late reveal](https://raw.githubusercontent.com/LeoStehlik/music-edit/main/docs/the-last-hairpin-late.mp3)

## What to listen for

Play each version from 12 seconds. In the first cut, the B-flat harmony gives way to a high phrase over a low F at 15 seconds. In the other, the pianist lingers on a suspended C before the same high phrase arrives at 17.5. Both reach the same descending passage at 22.4 and return to the quiet take for the last five seconds.

| Scene | [First cut](../examples/piano/edit.json) | [Late reveal](../examples/piano/late.json) | Take |
|---|---:|---:|---|
| First light | 0–10 | 0–10 | Still |
| The turn | 10–15 | 10–17.5 | Still |
| Ridge reveal | 15–22.4 | 17.5–22.4 | Glass |
| Descent | 22.4–25 | 22.4–25 | Glass |
| Last light | 25–30 | 25–30 | Still |

The point of the second cut is to change where the audience feels the release. The picture editor gets the same start, the same closing movement and the same running time. No wholesale tempo change is needed.

## Rebuild both versions offline

From a [configured checkout](../README.md#setup), run the following in a fresh directory name.

```bash
bash scripts/music demo piano-session
bash scripts/music inspect piano-session/cut/cut.mp3
bash scripts/music inspect piano-session/late/late.mp3
bash scripts/music deliver listening piano-session/cut piano-session/late
```

The two prepared FLAC sources and both JSON recipes are in [examples/piano](../examples/piano). The demo copies them to your session. Edit `piano-session/edit.json` and render to a fresh folder to try another cut. Read the resulting cue sheet alongside the waveform. The numbers in the table are editorial boundaries. A piano hammer attack can sit a few milliseconds either side of one.

## How we made the takes

The [score](../examples/piano/still.abc) is in 4/4 at a nominal 96 BPM. The melody opens with A, F, E, D. It returns higher when the road opens up. The first two performances went through the theme twice in the time we wanted for one statement. We wrote out the note lengths in 32nd-note units, simplified the opening harmony and recorded two more passes.

| Source | Direction | Seed |
|---|---|---:|
| [Still](../examples/piano/still.txt) | An intimate, hesitant nocturne. Leave space between the notes and let the final low D ring. | 6121703 |
| [Glass](../examples/piano/glass.txt) | A warmer room, gently moving left hand and a clear treble line at the crest. | 6121704 |

We ran [ACE Music V1 Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) locally using the 0.1.1 CLI, F16 weights, two passes and Vulkan. ACE is an optional tool for making source material. Music Edit runs independently once you have the recordings.

With a working `acemusic` installation, these commands request new performances. Run them in a separate directory so you keep the bundled performances and any edits intact.

```bash
mkdir fresh-piano && cd fresh-piano
src=../examples/piano
acemusic run "$(cat "$src/still.txt")" --score "$src/still.abc" --duration 35 --seed 6121703 -o still.wav
acemusic run "$(cat "$src/glass.txt")" --score "$src/still.abc" --duration 35 --seed 6121704 -o glass.wav
bash ../scripts/music analyze still.wav --bars
bash ../scripts/music analyze glass.wav --bars
```

Treat the seeds as a record of these sessions. Another backend, checkpoint or run may play the notes differently. Listen before reusing a timestamp.

## Where the splice lives

Our Glass take reached its low F around 16.57 seconds. The score alone would have put it at 17.5. We measured the take, kept 565 ms of lead-in, then set the recipe to start at 0.565 in the prepared file. That left enough audio for a 185 ms crossfade **before** the new attack. The piano keeps its natural decay across the cut.

[prepare.py](../examples/piano/prepare.py) preserves that preparation step. It filters low-frequency drift, softens a high-frequency wash in Still, pads the start of Still by 430 ms, narrows Glass slightly and retains the source windows used by the recipes. The script writes new FLAC files and refuses existing outputs. To experiment with the same preparation from `fresh-piano`, check the timing first and adjust a copy of the script for your takes.

```bash
cp "$src/prepare.py" prepare.py
../.venv/bin/python prepare.py
cp "$src/edit.json" "$src/late.json" .
bash ../scripts/music render edit.json first-pass
bash ../scripts/music render late.json later-pass
```

A useful habit for the next shoot is to generate several performances of one theme, mark the phrases that earn a place in the film, and do the timing in the edit. You get to keep the bar you love even when the shot changes.
