# Writing a score

Start from an empty score or an example. Run the launcher from the skill folder. Each command requires a fresh output directory and leaves a WAV, MP3, editable `recipe.json`, `report.json`, `cues.csv` and `synth-cues.csv`.

| Command | What to listen for |
|---|---|
| `bash scripts/music synth orbital builds/loop` | [Orbital Return](../examples/synth/orbital.json), a 24-second, 160 BPM liquid drum and bass loop. The break lasts through a 2.275-second clock sweep. Seventeen stereo ticks follow the animation's chart. |
| `bash scripts/music synth ident builds/logo` | [Signal Check](../examples/synth/ident.json), an eight-second channel ident. The last kick and impact land on frame 180 at 30 fps. |
| `bash scripts/music synth blue-hour builds/ride` | [The Last Hairpin, Blue Hour](../examples/synth/blue-hour.json). A continuous electronic accompaniment under two existing ACE piano takes. The swell peaks at the road reveal, frame 375 at 25 fps. |

The first two use just the synthesiser. The third decodes two bundled piano recordings and keeps references to them. All three run on CPU with the normal audio dependencies. No model or external samples need to be downloaded.

## Try changing one thing

Copy `builds/logo/recipe.json` to `builds/later.json`. In the sequence, move the hit and chord on frames 180–183 to frames 195–198. Move the wash on bar 3 to frame 195 as well. Keep the 240-frame duration. Render with `bash scripts/music render builds/later.json builds/logo-b`. The kick now starts at 6.5 seconds, and the last chord has less time to decay. Check the end on headphones.

When a recipe uses recordings, keep your copy beside the saved recipe or adjust the relative file paths.

## Write a new score

This example plays two bars at 120 BPM. Move the last bell by changing its frame number. Save as `call.json` and run `bash scripts/music render call.json builds/call`.

```json
{
  "title": "Call and response",
  "target_seconds": 4,
  "sources": {
    "call": {
      "bpm": 120,
      "synth": {
        "seed": 17,
        "bars": 2,
        "fps": 25,
        "patterns": {
          "pulse": [
            {"voice": "kick", "beat": 0, "velocity": 0.62},
            {"voice": "hat", "beat": 0.5, "pan": -0.3},
            {"voice": "rim", "beat": 1.5, "pan": 0.3}
          ]
        },
        "sequence": [
          {"pattern": "pulse", "repeat": 4, "every": 2},
          {"voice": "wash", "notes": [50, 57, 65, 69], "beats": 6},
          {"voice": "ping", "beat": 1, "note": 69},
          {"voice": "ping", "bar": 1, "beat": 0.5, "note": 65},
          {"voice": "ping", "frame": 75, "note": 74, "name": "Reveal"}
        ]
      }
    }
  },
  "clips": [{"src": "call"}]
}
```

## Time, expression and sound

- Set `bpm` on the source. Its grid starts at zero. `meter` defaults to four beats per bar. Choose exactly one synth length, `bars`, `seconds` or `frames`. For video, set `fps` inside `synth`. Use the actual frame rate, such as 29.97002997003 for 30000/1001.
- Each entry in `sequence` plays an instrument or calls a named pattern. Choose a zero-based `bar` plus an optional `beat`, an absolute `seconds` value or a zero-based `frame`. Omitted positions start at zero. Fractions of beats are welcome. Frame numbers are whole numbers. Bar and beat positions follow the tempo. Seconds and frames stay fixed.
- A pattern contains a list of instrument events. Times inside it are offsets from the pattern start. `repeat` counts total plays. `every` sets the distance in beats between starts, defaulting to one bar. Patterns cannot call other patterns.
- Each instrument accepts a `name` for the sheet and a `velocity` from 0 to 3, with 1 the normal level. Pitched instruments take MIDI notes, with A4 at 69. `transpose` shifts all pitched events in semitones. Keep notes within 0–127 after transposition.
- Set `levels` on the synth to rebalance voices in dB. For example, `"levels": {"hat": -6, "click": null}` turns the hats down and mutes the ticks. Muting keeps the random sequence intact. A fixed `seed` repeats noise, phase and timing variations in the same software environment. Changing event order can change later variations.
- `loop` defaults to false. Enable it for cyclic music so pickups, delay and room tails wrap across the boundary. For a finite sting, leave it off and schedule time for the last note to decay. Use the WAV for looping. Short edge ramps protect the cut.
- A synth source can run from 0.25 to 120 seconds and hold up to 4,096 expanded events. Build longer pieces from multiple clips. The rack holds stereo buses in RAM. Pick a short phrase to audition revisions.

| Voice | Controls |
|---|---|
| `kick`, `snare` | Both duck the accompaniment. Set `ghost: true` for a lighter snare and reduce velocity. |
| `hat`, `rim` | `pan` from -1 to 1. Hats accept `length` in seconds up to 0.42 and `humanize: true` for small timing and level variations. |
| `ride`, `down` | Stereo cymbal or low impact with a noise tail. |
| `stab`, `reese` | `note` plus `beats` or `length` in seconds. Both default to one beat. `reese` also accepts `slide` from -24 to 24 for a pitch sweep. |
| `ping` | Struck keys with stereo delay. Requires `note`. Optional `pan`, `bright` from -1 to 2, and `length` or `beats`. |
| `wash` | `notes` is a chord of up to 12 MIDI notes. Length defaults to one bar. Its attack starts 105 ms before the cue where possible. |
| `click` | A pitched tick with `pan` and optional `note`, default 89. |
| `riser` | The time specifies the peak of the swell. Set the lead-in using `length` or `beats`. |
| `impact` | A filtered descending impact tuned with `note`. |

For a note duration choose `length` in seconds or `beats`. The resulting duration must be between 0.005 and 16 seconds, with a shorter limit for hats.

## Mix with existing takes

Use any synth source as a [normal clip or layer](recipe.md). To continue a score through several picture cuts, use a project-level `layers` array. It starts on the assembled timeline after clip crossfades. Give each layer an `offset` in seconds, a `gain` in dB and any other clip effects you need. The layer has to fit. There is no single parent tempo for `offset_beats` at this level.

`synth-cues.csv` reports the trigger samples and times in each original synth source, including repeated events and muted voices. `cues.csv` reports main clip positions in the assembled edit. An offset, stretch, trim or reverse can change where a trigger ends up. Verify the final mix against picture. The start of a pad or swell can precede its musical cue.
