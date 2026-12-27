# Recipe reference

A recipe is a JSON object with `sources` and an ordered array of `clips`. Every clip names one source. Each source supplies either a recording in `file` or an editable [synth score](synth.md) in `synth`. The mixer uses 48,000 stereo frames per second. It rounds boundaries to whole samples.

## A four-bar phrase, twice, then a different take

```json
{
  "title": "Two versions, one chorus",
  "artist": "Studio session",
  "sources": {
    "a": {"file": "first.wav", "bpm": 120, "zero": 0.125},
    "b": {"file": "second.mp3", "bpm": 100}
  },
  "target_seconds": 24,
  "clips": [
    {"name": "Opening", "src": "a", "bar": 4, "bars": 4, "repeat": 2},
    {"name": "Answer", "src": "b", "bar": 8, "bars": 4, "to_bpm": 120,
     "fade_out": 0.35}
  ]
}
```

This uses 8 seconds of A twice and fits 9.6 seconds of B into 8. B needs at least 28.8 seconds of source. Its first beat must be at zero or you must set `zero`. This example assumes the two phrases work together harmonically.

## Addressing time

| Field | Meaning |
|---|---|
| `sources.ID.file` | Local audio path relative to the recipe. Home expansion and absolute paths also work. The first audio stream is decoded. |
| `bpm`, `zero`, `meter` | Source tempo, seconds at the chosen downbeat (default 0), beats per bar (default 4). Different IDs can reference different grids on one file. |
| `src`, `name` | Required source ID and optional cue sheet label. |
| `bar` or `start` | Zero-based bar relative to the grid, or absolute seconds. Omitting both starts at file time zero. |
| `bars`, `beats` or `end` | Choose a length in bars or beats, or an exclusive absolute end in seconds. Omit all three to play through the file. Fractions work. |
| `repeat` | Total plays including the first. Effects, fades and layers span the combined result. |
| `duration` or `to_bpm` | Seconds per play or new tempo, preserving pitch. Use one. |
| `pitch`, `reverse` | Relative semitones, and a boolean to play each selection backwards. |
| `target_seconds`, `tolerance` | Project duration guard. Default tolerance is 0.002 seconds. A mismatch fails the render. |

Use seconds for a free piano performance. For a fixed 25 fps shot, 375 elapsed frames is 15 seconds. If the preceding phrase ends at 10 seconds, a clip of `duration: 5` lands the next cue on the cut. For a big change, rearrange whole phrases first. Heavy stretching can blur attacks.

## Transitions and layering

- A join uses up to 20 ms of **incoming pre-roll** over the outgoing tail. The downbeat stays at the requested time. Set `xfade_ms` per project or clip. `loop_ms` defaults to 14 for internal repetitions. Reversed or processed selections that lack usable pre-roll use short edge fades. Set `xfade_ms` to 0 for adjacent unaltered cuts.
- `gain` is in dB. `curve` is a list of [fraction, dB] points over the clip including repeats. For example, `[[0,0],[0.2,-8],[0.7,-8],[1,0]]` pulls the music down behind a line of speech and lets it return.
- `hp` and `lp` are high-pass and low-pass cutoffs in Hz. A list crossfades between filtered signals at evenly spaced positions. `pan` ranges from -1 to 1 and attenuates the opposite channel. `fade_in` and `fade_out` are seconds.
- `layers` holds independent clips one level deep. `offset` in seconds and `offset_beats` in the edited parent beat add together. A layer must fit. Automate layers separately because the parent clip effects are applied before summing. Repeat an overlay explicitly.
- To make a vocal echo, place the same short vocal three times, at offsets of 0, 1.5 and 3 beats. Try gains of -4, -8 and -12 dB and progressively lower the low-pass cutoff. Check the last repeat clears the next lyric.

A top-level `layers` array can carry a continuous recording or synth part under the entire sequence, through clip joins. Its `offset` is measured in seconds from the beginning of the mix. It applies before global fades and mastering. See [Blue Hour](../examples/synth/blue-hour.json) for a working arrangement.

## Master and delivery

Global `fade_in` and `fade_out` apply after assembly. Linear gain aims for `lufs` (default -16) while respecting the WAV `peak` ceiling (default -1.5 dBTP). The editor leaves the dynamics intact, so a high transient can leave the track quieter than requested. The MP3 is measured separately and a true peak of 0 dBTP or more fails the build.

Each render creates a fresh folder. Its basename supplies the WAV and MP3 filenames. `title`, `artist` and `album` become MP3 tags. `recipe.json` uses paths relative to the build. Move the project as a unit to keep those references intact. `report.json` contains loudness, peak, markers and possible abrupt steps at main clip and loop joins. `cues.csv` records each main clip start, length, source range, repeat count and actual crossfade in milliseconds. Use unique titles when collecting builds with `deliver`.
