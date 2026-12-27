# sfx.py parameters

`python3 scripts/sfx.py PRESET --seed N --dump` prints a JSON object with these keys. Edit it and render with
`--from-json FILE`. Missing keys take the default; unknown keys are an error.

| Key | Default | Unit / range | Effect |
|---|---|---|---|
| `wave` | `"square"` | `square`, `saw`, `triangle`, `sine`, `noise` | Oscillator shape. Square and saw are bright and buzzy, triangle is soft, sine is pure, noise is texture |
| `freq` | 440 | Hz | Starting pitch. For noise it sets how often a new random value is picked (higher = hissier) |
| `slide` | 0 | octaves per second | Pitch change over time. +2 doubles the pitch twice per second; negative falls |
| `slide_accel` | 0 | octaves per second squared | Makes the slide speed up (positive) or slow down (negative) |
| `duty` | 0.5 | 0.05-0.95 | Square wave: fraction of each cycle that is high. 0.5 is hollow, 0.125-0.25 is thin and nasal |
| `duty_sweep` | 0 | per second | Changes duty over time (square only); gives lasers a moving timbre |
| `vib_depth` | 0 | fraction of pitch | Vibrato depth: 0.05 wobbles pitch by +/- 5% |
| `vib_speed` | 0 | Hz | Vibrato rate |
| `arp_time` | 0 | seconds (0 = off) | When the single pitch jump happens |
| `arp_mult` | 1 | ratio | Pitch multiplier at `arp_time`: 4/3 is up a fourth, 1.5 a fifth, 2 an octave, below 1 goes down |
| `repeat` | 0 | seconds (0 = off) | Restart the slide every `repeat` seconds |
| `repeat_step` | 1 | ratio | Base pitch multiplier applied at each repeat (1.12 is about two semitones up per step) |
| `attack` | 0.002 | seconds (minimum 0.001) | Fade-in time; longer makes swells |
| `sustain` | 0.1 | seconds | Time at full level after the attack |
| `punch` | 0 | 0-1 | Extra level at the start of the sustain that falls to normal across it; makes sounds snappier |
| `decay` | 0.15 | seconds | Fade-out time to silence |
| `lowpass` | 0 | 0-1 (0 = off) | Low-pass cutoff; lower is duller |
| `lowpass_sweep` | 0 | octaves per second | Moves the cutoff over time; negative closes the filter (explosion rumble) |
| `min_freq` | 30 | Hz | Lowest pitch a falling slide can reach |

Total length = `attack + sustain + decay`. Pitch is clamped between `min_freq` and 45% of the sample rate.

Semitone maths: to move a sound by `n` semitones, multiply `freq` by `2 ** (n / 12)`. Three semitones up:
`freq * 1.189`; an octave down: `freq * 0.5`.

Example: a softer, longer coin.

```json
{ "wave": "triangle", "freq": 988, "arp_time": 0.07, "arp_mult": 1.3348,
  "sustain": 0.06, "punch": 0.4, "decay": 0.35 }
```

(988 Hz is close to B5; 1.3348 is a fourth up, close to E6.)
