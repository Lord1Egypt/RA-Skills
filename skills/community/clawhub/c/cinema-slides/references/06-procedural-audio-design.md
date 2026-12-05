# 06 — Full-Film Procedural Orchestra, Composer Playbook & Frame-Exact Foley (v15)

Music carries half the emotional arc of cinema. Never ship a silent-by-default deck (`DEFAULT_MUTED_AUDIO_RISK`), never buzz endlessly on constant oscillators (`CONSTANT_DRONE_AUDIO_RISK`), and never reduce an entire multi-chapter film to phantom random clicks. Treat your deck as a **three-act film score** written specifically for the subject.

---

## 1. Law Zero: Always Sound-Ready by Default (`muted = false`)

- **NEVER initialize `let muted = true`** when `#ui` has no persistent audio toggle — most viewers never discover the `M` shortcut and watch the entire film in silence (`DEFAULT_MUTED_AUDIO_RISK`).
- Keep `muted = false` at startup. Call `scenes[0].enter()` before setting `window.ready = true` so `audio.setScene(...)` caches `pendingScore`; the moment the presenter first clicks or presses any key, `audio.unlock()` starts both `AudioContext` and Chapter 0's musical phrases automatically.

---

## 2. Three-Act Film Composer's Playbook (Compose Topic-Native Scores — Zero Canned Songs)

Rather than pasting a canned song, design a **coherent harmonic & orchestrational arc** tailored to the thesis's own emotional curve:

1. **Pick One Home Key & Mode + One 3–5 Note Leitmotif**:
   - *Wonder / Clarity / Discovery*: **Lydian** or **Major Pentatonic** (e.g. D Lydian `D–E–F#–G#–A–B–C#`).
   - *Investigation / Suspense / Mechanism*: **Dorian** or **Natural Minor** (e.g. D Dorian `D–E–F–G–A–B–C`, or A Minor).
   - *Mythic / Cosmic / Reckoning*: **Phrygian / Open 5ths** (`D–Eb–G–A–C`).
   - Encode a short recognizable **Leitmotif** (3–5 notes using `audio.piano` / `audio.pluck`) that returns altered across acts: pure and sparse in Act I → inverted or rhythmic at double-tempo in Act II escalation → warm solo echo in the Finale.
2. **Evolve Tempo (`bpm`), Register & Instrumentation Across Acts**:
   - **Act I — Setup / Question (`bpm: 60–72`, sparse transparency)**: Breathing `piano` single notes or distant `pluck` with light room reverb, plus long quiet pauses.
   - **Act II — Escalation / Compression (`bpm: 76–108`, rhythmic drive & low weight)**: Introduce bowed `bass` roots (`D2`, `C2`, `Bb1`) every 2–4 beats, crisp `marimba` or tight `pluck` ostinatos, and rising harmonic tension (`G` → `Bb` → `A7sus4`).
   - **Climax — Surge / Overload (`bpm: 112–136`, full ensemble)**: Layered `bass` + driving `marimba`/`piano` + wide breathing `strings` chords + sub `boom` punctuation — punctuated by a sudden **1–2s drop to near-silence** right before the final perspective shift!
   - **Act III — Orbit / Aftermath (`bpm: 56–66`, stripped scale)**: Drop percussion completely; sustain wide open 5th `strings` + solitary high `piano` recall of the opening motif.

---

## 3. Three Synchronized Audio Layers (Engine API)

### Layer 1 — Musical Score & Phrase Sequencer (`audio.setScene({ bpm, phrases })`)
- **`audio.noteToFreq(note)`**: Accepts note strings (`'D4'`, `'F#3'`, `'Bb1'`), MIDI (`0–127`), or Hz.
- **`audio.setScene({ bpm, air, airFreq, airQ, onEnter, phrases }, { delayMs = 0 })`**: Implements genuine **Cinema J-Cut & L-Cut Sound Bridges**:
  - **L-Cut Outgoing Tail**: Immediately halts *new* note triggers from the previous act (`stopPhrases()`) while letting active reverb, string pads, and piano decays carry naturally across the cut instead of hard-muting;
  - **J-Cut Pre-Lap (`delayMs = Math.round(transDur * 350)`)**: Ramps incoming spatial `ambience` right as the visual cut begins, then brings in Act B's musical motif cleanly ~35% into the transition (`jump()` passes `delayMs: 0` for instant score switching).
- **`audio.registerTransitionSound(type, fn)` & Apex-Locked Foley**: Register custom audio beds for bespoke `registerTransition` cuts, and lock cut impacts (`whoosh`, `slam`, `chime`) to the visual crossover apex (`Math.round(dur * 420)` ms) rather than `t = 0`.
- **5 Expressive Orchestra Voices** (routed through warm `DynamicsCompressorNode` + hall reverb):
  - **`audio.piano(note, { vel, dur, pan })`**: Warm felt-hammer acoustic piano (`AudioBuffer`).
  - **`audio.bass(note, { dur, gain, pan })`**: Smooth bowed cello / sub root with subtle vibrato (`AudioBuffer`).
  - **`audio.strings(notes, { atk, hold, rel, gain, brightness })`** *(alias `swells`)*: Swept lowpass harmonic ensemble swells with guaranteed `.stop()` & `onended` cleanup.
  - **`audio.pluck(noteOrFreq, { gain, pan, decay, bright })`**: Karplus-Strong physical string.
  - **`audio.marimba(noteOrFreq, { gain, pan })`**: Crisp percussive mallet strike.
  - **`audio.boom(gain)`**: Cinema low-end drop impact.

### Layer 2 — Keyframe-Exact Physical Event Foley (`st.cue` & `audio.schedule`)
- **Strict Anti-Ghost-Foley Rule**: Every `foley()` / `st.cue()` cue (`snap`, `clack`, `creak`, `thud`, `chime`, `water`, `paper`) MUST be frame-locked inside `render()` to a **real visible physical motion or contact happening on screen at that exact millisecond** (e.g., rolling marble collision, ink splatter impact, moving leaf fold, ticking hand). NEVER fire phantom `creak`/`chime`/`thud` noises over frozen motionless scenes just to fill silence (`physicalCues` disconnected from visible geometry is a failure).
- **Synchronized Dramatic Silence**: Any musical dropout or climatic pause (e.g., halting underscore while a clock hand freezes for 2 seconds) MUST lock to the **exact same chapter, beat, and second window** as the visual freeze (`current === targetIdx && beat === targetBeat && ...`) — never leave silence accidentally offset in an adjacent chapter!
- Use **`audio.schedule(ms, fn)`** for multi-hit rhythmic echoes cancelled automatically on chapter switch.

### Layer 3 — Spatial Air & Zero-Drone Discipline
- Set `air` (`0` inside quiet rooms, subtle `0.04–0.16` outdoors/water) using random-walk noise only.
- **Target Live Loudness Window**: Aim for comfortable active-phrase `AnalyserNode` output around **`rms ∈ [0.015, 0.14]`** with **`peak < 0.92`** (`AUDIO_CLIPPING_RISK` above `0.98`), and immediate drop below `0.001` upon `M` mute.
- **Ban Both Endless Oscillators & Looping Sine-Sum Buffers**: Every `createOscillator()` MUST have a matching finite `.stop()`, and no `Math.sin` chord stack may ever loop continuously (`CONSTANT_DRONE_AUDIO_RISK`).
