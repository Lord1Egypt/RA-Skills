# From first listen to picture lock

## Move the reveal

This exercise uses the original synthesized rhythm study. For the new solo piano pair, follow [the piano walkthrough](piano.md). After [setup](../README.md#setup), run `bash scripts/music demo study --study` for the keys and drums exercise. Listen to the cut at 15 seconds. The reveal now needs to land one bar later. The obvious change is to play the filtered rhythm for three bars. The less obvious one is to move **both** source entries in the next section by a bar too. Otherwise the harmony jumps backwards and you hear the same change twice.

```bash
.venv/bin/python - <<'PY'
import json
from pathlib import Path
edit = json.loads(Path("study/edit.json").read_text())
edit["title"] = "The last hairpin (late reveal)"
turn, ridge = edit["clips"][1:3]
turn["bars"] = 3
for clip in (ridge, ridge["layers"][0]):
    clip.update(bar=3, bars=3)
with open("study/late.json", "x") as f:
    json.dump(edit, f, indent=2)
PY
bash scripts/music render study/late.json study/late
bash scripts/music deliver delivery/study study/cut study/late
```

Check `study/late/cues.csv`. The cues should read **0, 10, 17.5, 25**. The take still ends at 30. Drop the two WAVs on separate tracks at the same start frame and solo each in turn. Judge the corner and the reveal with the camera sound in place.

## Rescue a song from two takes

Start with the exact passages worth saving. “I like A better” is hard to edit. “Keep A until the singer takes a breath, use B's instrumental bridge, then return to A for the last line” is a workable map.

1. Analyze each take with `bash scripts/music analyze FILE --bars`. Check the tempo candidates and find a real downbeat by ear or in a waveform. Mark pickups before bar one. Verify the grid near the end too.
2. Write a short recipe containing only the outgoing two bars of A and the incoming two bars of B. Give each take its own `bpm` and `zero`. If the second part drags, use `to_bpm`. If the chords fight, try moving the cut before changing pitch.
3. Audition the join, particularly the bass and vocal. Two snares in quick succession often mean the downbeats are misaligned. A stronger crossfade alone may just make the double hit quieter.
4. Save the longer arrangement under a new name. Let a clean instrumental section carry any added bars. Use an isolated vocal sparingly to answer the first line. Keep the original ending if the room decay is good.
5. Check the report for true peaks and flagged joins. Send the listener the two timestamps you most want feedback on. Revise the recipe from the original recordings each time.

## Leave room for a voice

A piano performance may slow down just before the last chord. Cut by seconds and leave that hesitation in. This clip takes 20 seconds of a recording starting at 7.5 seconds. It eases down from 3 to 4 seconds into the edit, sits 8 dB lower through second 12 and returns by second 14.

```json
{
  "src": "piano", "start": 7.5, "end": 27.5,
  "curve": [[0, 0], [0.15, 0], [0.20, -8], [0.60, -8], [0.70, 0], [1, 0]],
  "fade_out": 0.6
}
```

Put this in the `clips` array and set `sources.piano.file` to the recording. The curve is relative to the selected music. Mix narration and location sound in your video editor. Master loudness normalization can change the overall level while preserving the dip.

## Render on another machine

Install this repository and its audio dependencies on the render host. The controlling machine needs Bash, Python 3.10+, this checkout and an existing SSH setup with a verified host key. Configure a trusted SSH alias and absolute paths appropriate to your own machine. Keep these environment variables outside the Git checkout.

```bash
export MUSIC_REMOTE=studio
export MUSIC_REMOTE_BIN=/opt/music-edit/scripts/music
export MUSIC_REMOTE_DIR=/srv/audio/projects
bash scripts/music doctor
bash scripts/music analyze 'ride/first take.wav'
```

The launcher forwards arguments over SSH. Paths refer to the remote working directory and files stay there. Stage recipes and audio separately. Use `unset MUSIC_REMOTE` to return to local execution. For an agent, set the variables in its process environment or a private launcher. Use only a host and paths the operator controls. A remote workstation can expose a read-only listening folder to a laptop independently of the editor.

## Verify the installation

Run `bash scripts/music selftest` and `.venv/bin/python -m unittest discover -s tests -v`. The tests use bundled piano takes and synthetic signals. They check pitch after a tempo change, timing through repeats, layered MP3 playback, project relocation, collision handling and invalid edits. Stem separation is optional and requires separate weights.
