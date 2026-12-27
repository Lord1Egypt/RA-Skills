---
name: sfx-synthesis
description: Makes retro and placeholder sound effects procedurally - oscillators (square, saw, triangle, sine, noise), envelopes, pitch slides, arpeggios, vibrato and filters - with a stdlib-only generator (sfx.py) that writes 16-bit WAV presets for jump, coin, hit, explosion, laser, powerup and blip with seeded variations, plus runtime synthesis notes for Godot, Unity, Unreal and Web Audio. Use when the user says "I need sound effects", "placeholder sounds", "retro sfx", "8-bit sounds", "chiptune jump sound", "generate a coin sound", "sfxr-style", "procedural audio", "make variations of this sound" or "synthesize sounds in code".
---

# SFX synthesis

Most retro game sounds are one oscillator with a pitch that slides and a volume that rises fast and falls away.
Change the waveform, the slide direction and the envelope lengths and the same tiny synth produces jumps, coins,
lasers, hits and explosions. Render them to WAV files for the game (cheap, consistent), and keep the parameters so
any sound can be regenerated or varied later.

## Check first

- **Placeholder or final?** Generated sounds are excellent placeholders and can be final art in a retro style. Ask
  which; final sounds deserve more tuning and a listen on several speakers.
- **Where audio files live and how they are imported.** Short effects as 16-bit WAV are standard for games
  (Godot imports WAV as `AudioStreamWAV`, Unity as an `AudioClip`, Unreal as a `SoundWave`, browsers decode WAV with
  `decodeAudioData`). Match the project's folder and naming conventions.
- **Mix setup.** Generated files are peak-normalised; final levels belong to the mix (load `audio-mixing`).
- **Python 3.9+** to run `scripts/sfx.py` (standard library only, no network).

## Playbook

### 1. The synth model in one paragraph

A sound is: an **oscillator** (square with a duty cycle, saw, triangle, sine, or noise) whose **frequency** starts
somewhere, **slides** up or down in octaves per second (optionally accelerating), may **jump** once (arpeggio, the
coin's second note), may **wobble** (vibrato), and may **repeat** its slide at a higher base pitch (power-up
ladders); multiplied by an **envelope** (attack -> sustain with optional punch -> decay); optionally passed
through a **low-pass filter** whose cutoff sweeps down (softens noise into rumble).

```ts
// Core loop, per sample (the shipped script does exactly this, plus more options).
t = i / rate;
f = base * 2 ** (slide * t + 0.5 * accel * t * t);        // exponential slide sounds natural
if (t >= arpTime) f *= arpMult;
phase = (phase + f / rate) % 1;
s = phase < duty ? 1 : -1;                                // square; saw = 2*phase-1; noise = new random per cycle
env = t < A ? t / A : t < A + S ? 1 + punch * (1 - (t - A) / S) : 1 - (t - A - S) / D;
out[i] = s * Math.max(env, 0);
```

### 2. Recipes

Starting values; `sfx.py` picks random values inside these ranges per seed.

| Sound | Wave | Start pitch | Slide (oct/s) | Envelope (A / S / D, s) | Extra |
|---|---|---|---|---|---|
| Jump | square, duty 0.25-0.5 | 260-440 Hz | +1.5 to +3 | 0 / 0.05-0.12 / 0.08-0.18 | - |
| Coin | square | 900-1300 Hz | 0 | 0 / 0.03-0.08 / 0.15-0.3 | jump to 4/3, 3/2 or 2x at 40-80 ms; punch 0.3-0.6 |
| Hit / hurt | noise, saw or square | 150-400 Hz (noise 800-2000) | -6 to -2 | 0 / 0.02-0.06 / 0.08-0.2 | punch 0.2-0.5 |
| Explosion | noise | 400-1200 Hz | -2 to -0.8 | 0 / 0.1-0.3 / 0.4-0.9 | low-pass 0.5-0.9 sweeping down, punch |
| Laser | square or saw | 700-1500 Hz | -10 to -5 | 0 / 0.05-0.12 / 0.05-0.15 | duty sweep |
| Power-up | square or triangle | 300-500 Hz | +1 to +2.5 | 0 / 0.2-0.35 / 0.15-0.35 | repeat every 60-120 ms, each step 1.1-1.3x higher; light vibrato |
| Blip / menu | square or triangle | 500-1000 Hz | 0 | 0 / 0.02-0.05 / 0.02-0.06 | - |

Why these work: rising pitch reads as positive or upward (jump, power-up), falling pitch as loss or impact
(hit, laser, explosion); noise reads as physical texture; a two-note jump up a fourth or fifth reads as "reward".

### 3. Generate files with the script

```
python3 scripts/sfx.py jump                              # writes jump_1.wav
python3 scripts/sfx.py coin --seed 7 --out audio/sfx/coin.wav
python3 scripts/sfx.py hit --count 5 --out audio/sfx/hit.wav   # hit_1.wav ... hit_5.wav (round-robin set)
python3 scripts/sfx.py all --out audio/sfx/placeholder/  # one of each preset
python3 scripts/sfx.py --list
python3 scripts/sfx.py --help
```

| Option | Meaning |
|---|---|
| `PRESET` | jump, coin, hit, explosion, laser, powerup, blip, or all |
| `--seed N` | which variation (default 1); same seed = identical file |
| `--count N` | write N variations, seeds `seed` to `seed + N - 1` |
| `--out PATH` | file path, or a folder ending in `/` |
| `--rate HZ` | sample rate (default 44100) |
| `--volume V` | peak level 0-1 (default 0.8, about -2 dBFS) |
| `--dump` | print the parameters as JSON instead of writing audio |
| `--from-json FILE` | render a parameter file (edit a `--dump` output) |

Output: mono, 16-bit PCM WAV, peak-normalised. The script exits non-zero on bad options or unknown parameters.

### 4. Tune by editing parameters

```
python3 scripts/sfx.py laser --seed 3 --dump > tools/sfx/laser.json
# edit tools/sfx/laser.json: e.g. "slide": -12 for a faster zap, "decay": 0.25 for a longer tail
python3 scripts/sfx.py --from-json tools/sfx/laser.json --out audio/sfx/laser.wav
```

Keep the JSON files in the repo next to the generated WAVs so sounds can be regenerated or varied later. Every
parameter is described in [references/parameters.md](references/parameters.md).

Listening checklist for each sound:

- Does it read at a glance with eyes closed (good vs bad, small vs big)?
- Is it short enough for how often it plays (a sound every 0.2 s must be under 0.2 s or it smears)?
- Does it clash with music key or other sounds? Shift `freq` by a few semitones (multiply by `2 ** (n/12)`).
- Is the top end tiring? Lower pitch, switch square to triangle, or add a little low-pass.

### 5. Variations and layering

- Generate 3-5 seeds per frequent sound (`--count 5`) and play them round-robin with small pitch/volume
  randomisation in the engine (see `audio-mixing`).
- Layer for weight: a short noise burst (transient) + a square/saw drop (body) + a long filtered noise (tail) make a
  bigger hit than any single preset. Render layers separately and mix them in the engine, or sum them offline.
- Match the effect to the visual timing: the sound starts on the hit frame, and hit-stop or flashes from
  `game-juice` land on the same frame.

### 6. Synthesise at runtime (optional)

Pre-rendered files are the default. Runtime synthesis is worth it for endless variation (pitch tied to combo
count, engine hum tied to speed) or chiptune music systems.

**Web Audio** (no samples needed):

```ts
function playJump(ctx: AudioContext, out: AudioNode) {
  const t = ctx.currentTime;
  const osc = ctx.createOscillator();
  osc.type = "square";
  osc.frequency.setValueAtTime(330, t);
  osc.frequency.exponentialRampToValueAtTime(330 * 4, t + 0.15);   // +2 octaves in 0.15 s
  const env = ctx.createGain();
  env.gain.setValueAtTime(0.0001, t);                               // exponential ramps cannot start at 0
  env.gain.exponentialRampToValueAtTime(0.3, t + 0.005);
  env.gain.setValueAtTime(0.3, t + 0.08);
  env.gain.exponentialRampToValueAtTime(0.0001, t + 0.25);
  osc.connect(env).connect(out);
  osc.start(t);
  osc.stop(t + 0.26);
}
```

Create or resume the `AudioContext` after a user gesture; connect `out` to the SFX bus gain node.

**Godot 4:** `AudioStreamGenerator` on an `AudioStreamPlayer`; each frame call
`get_stream_playback().get_frames_available()` and `push_frame(Vector2(s, s))` for that many samples. Keep
`buffer_length` small (0.05-0.1 s) for low latency. GDScript per-sample loops are slow; pre-render to an
`AudioStreamWAV` (16-bit data in a `PackedByteArray`) when the sound is fixed.

**Unity:** build the samples in C# with the same loop into a `float[]` (range -1..1), then
`var clip = AudioClip.Create("jump", data.Length, 1, 44100, false); clip.SetData(data, 0);` and play it on an
`AudioSource` routed to the SFX mixer group. `OnAudioFilterRead` exists for streaming synthesis but runs on the audio
thread: no allocations or Unity API calls inside it.

**Unreal 5:** MetaSounds has oscillator nodes (sine, saw, square, triangle), noise, AD/ADSR envelopes and filters;
drive frequency with an envelope multiplied into the base pitch, and expose parameters (start pitch, slide) as
inputs set from Blueprint or C++.

### 7. Finish and track the files

- Trim leading silence (the script starts at the first sample) and keep a short decay rather than a cut.
- Name placeholders clearly (`sfx_jump_placeholder_1.wav` or a `placeholder/` folder) so they are found and
  replaced before release if they are not final.
- Add a row to `ASSETS.md` stating the files were generated by the project's own script (no third-party licence),
  see `asset-licensing`.
- Check levels in the actual mix; generated files all peak at the same level but differ in loudness (square and
  noise sound louder than sine and triangle at the same peak).

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Click at the start | Zero attack time | Attack of at least 1-2 ms (the script enforces 1 ms) |
| Click at the end | Sound cut while loud | Let decay reach zero; fade out in the engine when stopping early |
| Harsh, whistling high sounds | High pitch square/saw aliasing, too much top end | Lower start pitch, triangle wave, low-pass |
| Laser and hit sound identical | Same wave and slide | Change wave, slide speed and noise use per sound |
| All variations sound the same | Ranges too narrow or one seed reused | Use `--count`, widen ranges in the JSON |
| Explosion sounds like static | Noise without low-pass or too high a rate | Lower noise freq, add low-pass sweep down |
| Coin sound out of tune with the music | Arbitrary start pitch | Shift by semitones to match the music's key |
| Web build plays nothing | AudioContext not resumed | Create/resume on first user input |
| Generated sounds too loud compared to others | Peak-normalised square/noise | Set levels in the mix, not in the file |

## Done when

- [ ] Each needed sound exists as a 16-bit WAV in the project's audio folder, with its parameter JSON or seed recorded.
- [ ] Frequent sounds have 3-5 variations played round-robin.
- [ ] No clicks at start or end; nothing harsh at normal listening volume on laptop speakers and headphones.
- [ ] Sounds start on the matching visual frame.
- [ ] Placeholder files are clearly named and listed in ASSETS.md as generated.
- [ ] Levels are set in the mix (see `audio-mixing`), not by re-generating louder files.
