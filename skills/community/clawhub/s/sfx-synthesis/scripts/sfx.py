#!/usr/bin/env python3
"""Generate retro sound effects as 16-bit mono WAV files.

Presets: jump, coin, hit, explosion, laser, powerup, blip (or "all").
Each preset picks its parameters at random inside a range, so different
--seed values give variations of the same kind of sound and the same seed
always gives the same file.

Synth model (one voice):
  oscillator  square (with duty), saw, triangle, sine or noise
  pitch       start frequency, slide in octaves per second, slide change
              (acceleration), one arpeggio jump, vibrato, optional repeat
              that restarts the slide at a higher base pitch
  envelope    attack -> sustain (with punch) -> decay, all in seconds
  filter      one-pole low-pass with a cutoff sweep (softens noise)

Only the Python 3.9+ standard library is used (wave, struct, math, random).
"""
import argparse
import json
import math
import os
import random
import struct
import sys
import wave

PRESETS = ("jump", "coin", "hit", "explosion", "laser", "powerup", "blip")

DEFAULTS = {
    "wave": "square", "freq": 440.0, "slide": 0.0, "slide_accel": 0.0,
    "duty": 0.5, "duty_sweep": 0.0, "vib_depth": 0.0, "vib_speed": 0.0,
    "arp_time": 0.0, "arp_mult": 1.0, "repeat": 0.0, "repeat_step": 1.0,
    "attack": 0.002, "sustain": 0.1, "punch": 0.0, "decay": 0.15,
    "lowpass": 0.0, "lowpass_sweep": 0.0, "min_freq": 30.0,
}


def preset_params(name, seed):
    """Parameter set for a preset. Ranges are starting values, tune by ear."""
    r = random.Random("%s:%d" % (name, seed))
    u = r.uniform
    p = dict(DEFAULTS)
    if name == "jump":
        p.update(wave="square", duty=u(0.25, 0.5), freq=u(260, 440), slide=u(1.5, 3.0),
                 sustain=u(0.05, 0.12), decay=u(0.08, 0.18))
    elif name == "coin":
        p.update(wave="square", duty=u(0.4, 0.5), freq=u(900, 1300),
                 arp_time=u(0.04, 0.08), arp_mult=r.choice([4 / 3, 3 / 2, 2.0]),
                 sustain=u(0.03, 0.08), punch=u(0.3, 0.6), decay=u(0.15, 0.3))
    elif name == "hit":
        p.update(wave=r.choice(["noise", "saw", "square"]), freq=u(150, 400),
                 slide=u(-6.0, -3.0), sustain=u(0.02, 0.06), punch=u(0.2, 0.5),
                 decay=u(0.08, 0.2))
        if p["wave"] == "noise":
            p.update(freq=u(800, 2000), slide=u(-4.0, -2.0))
    elif name == "explosion":
        p.update(wave="noise", freq=u(400, 1200), slide=u(-2.0, -0.8), slide_accel=u(0.0, 1.0),
                 sustain=u(0.1, 0.3), punch=u(0.3, 0.7), decay=u(0.4, 0.9),
                 lowpass=u(0.5, 0.9), lowpass_sweep=u(-1.2, -0.4), min_freq=40.0)
    elif name == "laser":
        p.update(wave=r.choice(["square", "saw"]), duty=u(0.2, 0.5), duty_sweep=u(-0.5, 0.5),
                 freq=u(700, 1500), slide=u(-10.0, -5.0), sustain=u(0.05, 0.12),
                 decay=u(0.05, 0.15))
    elif name == "powerup":
        p.update(wave=r.choice(["square", "triangle"]), freq=u(300, 500), slide=u(1.0, 2.5),
                 vib_depth=u(0.0, 0.08), vib_speed=u(8, 18), repeat=u(0.06, 0.12),
                 repeat_step=u(1.1, 1.3), sustain=u(0.2, 0.35), decay=u(0.15, 0.35))
    elif name == "blip":
        p.update(wave=r.choice(["square", "triangle"]), freq=u(500, 1000),
                 sustain=u(0.02, 0.05), decay=u(0.02, 0.06))
    else:
        raise ValueError("unknown preset %r" % name)
    return p


def render(p, rate):
    unknown = set(p) - set(DEFAULTS)
    if unknown:
        raise ValueError("unknown parameter(s): %s" % ", ".join(sorted(unknown)))
    q = dict(DEFAULTS)
    q.update(p)
    if q["wave"] not in ("square", "saw", "triangle", "sine", "noise"):
        raise ValueError("wave must be square, saw, triangle, sine or noise")
    attack = max(0.001, q["attack"])  # >= 1 ms avoids a click at the start
    sustain, decay = max(0.0, q["sustain"]), max(0.001, q["decay"])
    total = attack + sustain + decay
    n = int(total * rate)
    nyquist_safe = rate * 0.45
    rng = random.Random(1234)  # noise is part of the sound, keep it repeatable
    phase, noise_val, lp = 0.0, rng.uniform(-1, 1), 0.0
    out = []
    for i in range(n):
        t = i / rate
        # pitch
        ts = t % q["repeat"] if q["repeat"] > 0 else t
        base = q["freq"]
        if q["repeat"] > 0:
            base *= q["repeat_step"] ** int(t / q["repeat"])
        octaves = q["slide"] * ts + 0.5 * q["slide_accel"] * ts * ts
        f = base * 2.0 ** octaves
        if q["arp_time"] > 0 and t >= q["arp_time"]:
            f *= q["arp_mult"]
        if q["vib_depth"] > 0:
            f *= 1.0 + q["vib_depth"] * math.sin(2 * math.pi * q["vib_speed"] * t)
        f = min(max(f, q["min_freq"]), nyquist_safe)
        # oscillator
        prev_phase = phase
        phase = (phase + f / rate) % 1.0
        w = q["wave"]
        if w == "square":
            duty = min(max(q["duty"] + q["duty_sweep"] * t, 0.05), 0.95)
            s = 1.0 if phase < duty else -1.0
        elif w == "saw":
            s = 2.0 * phase - 1.0
        elif w == "triangle":
            s = 4.0 * abs(phase - 0.5) - 1.0
        elif w == "sine":
            s = math.sin(2 * math.pi * phase)
        else:
            if phase < prev_phase:  # new random value once per cycle
                noise_val = rng.uniform(-1, 1)
            s = noise_val
        # envelope
        if t < attack:
            env = t / attack
        elif t < attack + sustain:
            env = 1.0 + q["punch"] * (1.0 - (t - attack) / max(sustain, 1e-9))
        else:
            env = max(0.0, 1.0 - (t - attack - sustain) / decay)
        s *= env
        # low-pass (cutoff 0..1, 0 = off)
        if q["lowpass"] > 0:
            cut = min(max(q["lowpass"] * 2.0 ** (q["lowpass_sweep"] * t), 0.01), 1.0)
            lp += cut * cut * (s - lp)
            s = lp
        out.append(s)
    return out


def write_wav(path, samples, rate, volume):
    peak = max((abs(s) for s in samples), default=0.0) or 1.0
    gain = volume / peak
    frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s * gain)) * 32767))
                      for s in samples)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Generate retro sound effects as 16-bit mono WAV.",
        epilog="examples:\n"
               "  sfx.py jump                          # jump_1.wav\n"
               "  sfx.py coin --seed 7 --out sfx/coin.wav\n"
               "  sfx.py hit --count 5 --out sfx/hit.wav   # hit_1.wav .. hit_5.wav\n"
               "  sfx.py all --out sfx/                 # one of every preset\n"
               "  sfx.py laser --seed 3 --dump > laser.json   # edit, then:\n"
               "  sfx.py --from-json laser.json --out laser_tweaked.wav",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("preset", nargs="?", choices=PRESETS + ("all",), help="sound to make")
    ap.add_argument("--seed", type=int, default=1, help="variation number (default 1)")
    ap.add_argument("--count", type=int, default=1, help="write N variations: seeds seed..seed+N-1")
    ap.add_argument("--out", help="output .wav path, or a folder ending in / (default: PRESET_SEED.wav)")
    ap.add_argument("--rate", type=int, default=44100, help="sample rate (default 44100)")
    ap.add_argument("--volume", type=float, default=0.8,
                    help="peak level 0..1 (default 0.8, about -2 dBFS)")
    ap.add_argument("--dump", action="store_true", help="print the parameters as JSON instead of writing")
    ap.add_argument("--from-json", metavar="FILE", help="render a parameter JSON (from --dump)")
    ap.add_argument("--list", action="store_true", help="list presets")
    args = ap.parse_args(argv)

    if args.list:
        print("\n".join(PRESETS))
        return 0
    try:
        if not 8000 <= args.rate <= 192000:
            raise ValueError("--rate must be between 8000 and 192000")
        if not 0.0 < args.volume <= 1.0:
            raise ValueError("--volume must be in (0, 1]")
        if args.count < 1:
            raise ValueError("--count must be >= 1")
        if args.from_json:
            with open(args.from_json, encoding="utf-8") as f:
                params = json.load(f)
            if not isinstance(params, dict):
                raise ValueError("%s must hold a JSON object" % args.from_json)
            out = args.out or os.path.splitext(os.path.basename(args.from_json))[0] + ".wav"
            write_wav(out, render(params, args.rate), args.rate, args.volume)
            print(out)
            return 0
        if not args.preset:
            ap.error("give a preset, --from-json FILE or --list")
        names = PRESETS if args.preset == "all" else (args.preset,)
        seeds = range(args.seed, args.seed + args.count)
        if args.dump:
            print(json.dumps({n: {s: preset_params(n, s) for s in seeds} for n in names}
                             if len(names) * len(seeds) > 1 else
                             preset_params(names[0], args.seed), indent=2))
            return 0
        multi = len(names) * len(seeds) > 1
        for name in names:
            for seed in seeds:
                if args.out and args.out.endswith(("/", os.sep)):
                    os.makedirs(args.out, exist_ok=True)
                    path = os.path.join(args.out, "%s_%d.wav" % (name, seed))
                elif args.out:
                    stem, ext = os.path.splitext(args.out)
                    path = "%s_%s%d%s" % (stem, (name + "_") if len(names) > 1 else "",
                                          seed, ext or ".wav") if multi else args.out
                else:
                    path = "%s_%d.wav" % (name, seed)
                parent = os.path.dirname(path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                write_wav(path, render(preset_params(name, seed), args.rate), args.rate, args.volume)
                print(path)
    except (OSError, ValueError, TypeError) as e:
        print("sfx: error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
