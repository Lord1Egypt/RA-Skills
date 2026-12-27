"""Compose, edit and master local stereo soundtracks from JSON recipes."""

import argparse
import csv
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from instruments import SR
from synth import synthesize


def samples(t):
    return int(round(t * SR))


def ff(args, data=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", *map(str, args)]
    return subprocess.run(cmd, input=data, stdout=subprocess.PIPE, check=True).stdout


def decode(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    buf = ff(
        [
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            path.resolve(),
            "-map",
            "0:a:0",
            "-ar",
            SR,
            "-ac",
            2,
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    x = np.frombuffer(buf, dtype="<f4").reshape(-1, 2)
    if not len(x) or not np.isfinite(x).all():
        raise ValueError(f"Empty or non-finite audio in {path}")
    return x


def level(x):
    return round(10 * math.log10(1e-12 + np.mean(np.square(x, dtype="float64"))), 2)


def analyze(path, bpm=None, zero=None, meter=4):
    x = decode(path).mean(axis=1)
    if len(x) < SR:
        raise ValueError("At least one second of audio needed")
    # Band-normalized onset strength. A quiet hat can give a cleaner grid than bass.
    bands = []
    for lo, hi in [(35, 145), (180, 2100), (5000, 15000)]:
        y = signal.sosfilt(
            signal.butter(2, [lo, hi], fs=SR, btype="bandpass", output="sos"), x
        )
        bands.append(
            np.sqrt(np.mean(y[: len(y) // 96 * 96].reshape(-1, 96) ** 2, axis=1))
        )
    rms = np.array(bands)
    z = np.log1p(
        10 * rms / np.maximum(np.percentile(rms, 97, axis=1, keepdims=True), 1e-6)
    )
    v = np.maximum(z[:, 4:] - z[:, :-4], 0).sum(axis=0)
    v = signal.convolve(v, signal.windows.hann(9), mode="same")
    ac = signal.correlate(v - v.mean(), v - v.mean(), mode="full", method="fft")[
        len(v) - 1 :
    ]
    ac /= max(ac[0], 1e-10)
    rates = np.arange(65, 201, 0.025)
    scores = sum(
        np.interp(30000 * k / rates, np.arange(len(ac)), ac, right=0) * w
        for k, w in [(1, 1), (2, 0.75), (4, 0.55), (8, 0.25)]
    )
    peaks = signal.find_peaks(scores, distance=80)[0]
    choices = sorted(peaks, key=lambda i: -scores[i])[:5]
    if bpm is None:
        if not choices or scores[choices[0]] < 0.12:
            raise ValueError("No stable pulse. Supply --bpm or edit by seconds.")
        bpm = rates[choices[0]]
    if (
        not 1 <= bpm <= 1000
        or meter < 1
        or (zero is not None and not 0 <= zero < len(x) / SR)
    ):
        raise ValueError("Invalid tempo or meter")
    period = 60 / bpm
    times = (np.arange(len(v)) + 3) / 500
    hist = np.bincount(
        (times % period / period * 256).astype(int).clip(0, 255),
        weights=v,
        minlength=256,
    )
    idx = np.argmax(sum(np.roll(hist, i) for i in range(-4, 5)))
    phase = round(idx * period / 256, 5)
    origin = zero if zero is not None else phase
    bars = []
    for b in range(int(np.ceil((len(x) / SR - origin) / (period * meter)))):
        a = origin + b * period * meter
        c = a + period * meter
        sl = rms[:, max(0, round(a * 500)) : round(c * 500)]
        if sl.size == 0:
            continue
        bars.append(
            dict(
                bar=b,
                start=round(a, 5),
                low=level(sl[0]),
                mid=level(sl[1]),
                high=level(sl[2]),
            )
        )
    jumps = (
        np.linalg.norm(
            np.diff(
                [[max(-65, r[k]) for k in ["low", "mid", "high"]] for r in bars], axis=0
            ),
            axis=1,
        )
        if bars
        else []
    )
    cuts = sorted(int(i + 1) for i in np.argsort(jumps)[::-1][:12] if jumps[i] > 6)
    return dict(
        duration=len(x) / SR,
        bpm=round(float(bpm), 4),
        candidates=[round(float(rates[i]), 3) for i in choices],
        onset_phase_seconds=phase,
        bar_origin_seconds=origin,
        beats_per_bar=meter,
        note="Pulse candidates can be half or double time. Verify downbeats and drift independently.",
        change_bars=cuts,
        bars=bars,
    )


def stretch(x, n, pitch):
    # Guard intervals absorb algorithmic latency and short end effects.
    if len(x) == n and pitch == 0:
        return x
    guard = min(SR // 2, len(x) - 1)
    tempo = len(x) / n
    data = np.pad(x, ((guard, guard), (0, 0)), mode="reflect").astype("<f4")
    filt = f"rubberband=tempo={tempo:.12g}:pitch={2 ** (pitch / 12):.12g}:channels=together:pitchq=quality:transients=mixed:window=long"
    out = ff(
        [
            "-ar",
            SR,
            "-ac",
            2,
            "-f",
            "f32le",
            "-i",
            "pipe:0",
            "-af",
            filt,
            "-f",
            "f32le",
            "pipe:1",
        ],
        data.tobytes(),
    )
    offset = round(guard / tempo)
    z = np.frombuffer(out, dtype="<f4").reshape(-1, 2)[offset : offset + n]
    if len(z) != n:
        raise ValueError(
            "Rubber Band returned a short clip. Use a longer source selection."
        )
    return z


def db(dbval):
    return 10 ** (dbval / 20)


def envelope(x, curve, head=0):
    xs, ys = zip(*curve)
    if xs[0] < 0 or xs[-1] > 1 or min(np.diff(xs), default=1) <= 0:
        raise ValueError("Curve positions must increase from 0 to 1")
    pos = np.array(xs) * (len(x) - head - 1) + head
    for i in range(0, len(x), SR * 4):
        chunk = x[i : i + SR * 4]
        chunk *= db(np.interp(np.arange(i, i + len(chunk)), pos, ys))[:, None]
    return x


def filters(x, c):
    for k, mode in [("hp", "highpass"), ("lp", "lowpass")]:
        if k not in c:
            continue
        vals = np.atleast_1d(c[k])
        if len(vals) < 1 or min(vals) < 10 or max(vals) >= SR / 2:
            raise ValueError("Bad filter cutoff")
        # Crossfade neighbouring filter responses, with a continuous phase progression.
        pos = np.linspace(0, len(vals) - 1, len(x), dtype=np.float32)
        z = np.zeros_like(x)
        for i, hz in enumerate(vals):
            sos = signal.butter(2, hz, fs=SR, btype=mode, output="sos")
            z += (
                signal.sosfilt(sos, x, axis=0)
                * np.maximum(0, 1 - abs(pos - i))[:, None]
            )
        x = z
    return x


def fade(x, seconds, at_end):
    n = min(len(x), samples(seconds))
    if n < 0:
        raise ValueError("Negative fade time")
    if n:
        scale = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
        if at_end:
            x[-n:] *= scale[::-1, None]
        else:
            x[:n] *= scale[:, None]


CLIP = {
    "src",
    "start",
    "end",
    "bar",
    "bars",
    "beats",
    "repeat",
    "duration",
    "to_bpm",
    "pitch",
    "gain",
    "curve",
    "hp",
    "lp",
    "reverse",
    "fade_in",
    "fade_out",
    "name",
    "xfade_ms",
    "layers",
    "offset",
    "offset_beats",
    "pan",
    "loop_ms",
}


def checked(obj, allowed):
    extra = set(obj) - allowed
    if extra:
        raise ValueError("Unknown fields: " + str(sorted(extra)))


def cross(prev, pre):
    n = min(len(prev), len(pre))
    if n:
        w = np.sin(np.linspace(0, np.pi / 2, n))[:, None] ** 2
        prev[-n:] = prev[-n:] * (1 - w) + pre[-n:] * w


class Session:
    def __init__(self, edl, root):
        self.spec = edl
        self.root = root
        self.sources = {}
        self.synth_cues = []
        checked(
            edl,
            {
                "title",
                "artist",
                "album",
                "sources",
                "clips",
                "layers",
                "xfade_ms",
                "lufs",
                "peak",
                "fade_in",
                "fade_out",
                "target_seconds",
                "tolerance",
            },
        )
        if not edl["clips"]:
            raise ValueError("No clips to render")
        cache = {}
        for key, d in edl["sources"].items():
            checked(d, {"file", "synth", "bpm", "zero", "meter"})
            if ("file" in d) == ("synth" in d):
                raise ValueError(f"{key} needs exactly one of file or synth")
            if not 1 <= d.get("bpm", 120) <= 1000 or d.get("meter", 4) < 1:
                raise ValueError("Bad grid")
            if "synth" in d:
                audio, events = synthesize(d)
                self.sources[key] = audio.astype(np.float32)
                self.synth_cues.extend({"src": key, **e} for e in events)
                del audio
                continue
            path = (root / Path(d["file"]).expanduser()).resolve()
            if path not in cache:
                cache[path] = decode(path)
            self.sources[key] = cache[path]

    def clip(self, c, head_s=0, layer=False):
        checked(c, CLIP)
        if layer and ("layers" in c or "xfade_ms" in c):
            raise ValueError("No nested layers or join fades on overlays")
        if not layer and ("offset" in c or "offset_beats" in c):
            raise ValueError("Offsets apply to layers only")
        key = c["src"]
        grid = self.spec["sources"][key]
        raw = self.sources[key]
        if (
            any(k in c for k in ["bar", "bars", "beats", "to_bpm"])
            and "bpm" not in grid
        ):
            raise ValueError("Provide a source bpm")
        beat = 60 / grid.get("bpm", 120)
        bar = grid.get("meter", 4) * beat
        if "start" in c and "bar" in c or len(set(c) & {"bars", "beats", "end"}) > 1:
            raise ValueError("Ambiguous range")
        t = grid.get("zero", 0) + c["bar"] * bar if "bar" in c else c.get("start", 0)
        end = (
            t + c["bars"] * bar
            if "bars" in c
            else t + c["beats"] * beat
            if "beats" in c
            else c.get("end", len(raw) / SR)
        )
        i, j = samples(t), samples(end)
        if i < 0 or j > len(raw) or i >= j:
            raise ValueError(f"Out of range {key} {t} to {end}")
        if c.get("to_bpm", 1) <= 0 or not -48 <= c.get("pitch", 0) <= 48:
            raise ValueError(
                "Check positive target tempo and pitch within four octaves"
            )
        if c.get("loop_ms", 14) < 0 or head_s < 0:
            raise ValueError("Negative transition time")
        if "to_bpm" in c and "duration" in c:
            raise ValueError("Choose duration or to_bpm")
        ratio = c["to_bpm"] / grid["bpm"] if "to_bpm" in c else 1
        length = samples(c["duration"]) if "duration" in c else round((j - i) / ratio)
        if not 0.01 <= length / (j - i) <= 100:
            raise ValueError("Duration change exceeds Rubber Band limits")
        if length < 48 or length > SR * 3600:
            raise ValueError("Bad duration")
        count = c.get("repeat", 1)
        if type(count) is not int or count < 1 or length * count > SR * 3600:
            raise ValueError("Bad repeat count")
        b = beat * length / (j - i)
        can_handle = not c.get("reverse") and not c.get("pitch") and length == j - i

        def handle(s):
            return min(i, length // 2, max(0, samples(s))) if can_handle else 0

        head = handle(head_s)
        loop = handle(c.get("loop_ms", 14) / 1000) if count > 1 else 0
        part = raw[i:j]
        if c.get("reverse"):
            part = part[::-1]
        part = stretch(part, length, c.get("pitch", 0))
        x = np.empty((length * count + head, 2), dtype=np.float32)
        if head:
            x[:head] = raw[i - head : i]
        for k in range(count):
            at = head + k * length
            x[at : at + length] = part
            if k and loop:
                cross(x[:at], raw[i - loop : i])
            if k and not loop:
                fade(x[at - length : at], 0.002, True)
                fade(x[at : at + length], 0.002, False)
        x = filters(x, c)
        if "curve" in c:
            envelope(x, c["curve"], head)
        if "pan" in c:
            p = c["pan"]
            if abs(p) > 1:
                raise ValueError("Bad pan")
            x[:, 0] *= min(1, 1 - p)
            x[:, 1] *= min(1, 1 + p)
        x *= db(c.get("gain", 0))
        fade(x, c.get("fade_in", 0.003 if layer else 0), False)
        fade(x, c.get("fade_out", 0.009 if layer else 0), True)
        self.add_layers(x[head:], c, b if "bpm" in grid else None)
        return x, head, (round(t, 6), round(end, 6))

    def add_layers(self, audio, parent, beat=None):
        for overlay in parent.get("layers", []):
            if "offset_beats" in overlay and beat is None:
                raise ValueError("Beat offsets require a parent clip with a bpm")
            offset = samples(
                overlay.get("offset", 0) + overlay.get("offset_beats", 0) * (beat or 0)
            )
            if offset < 0 or offset >= len(audio):
                raise ValueError("Layer outside clip")
            y, _, _ = self.clip(overlay, layer=True)
            view = audio[offset : offset + len(y)]
            if len(y) > len(view) + 2:
                raise ValueError(
                    f"Layer exceeds {parent.get('name', 'mix')} by {(len(y) - len(view)) / SR:.4f}s"
                )
            view += y[: len(view)]

    def arrange(self):
        sections = []
        marks = []
        cursor = 0
        for c in self.spec["clips"]:
            h = c.get("xfade_ms", self.spec.get("xfade_ms", 20)) / 1000 if cursor else 0
            x, head, t = self.clip(c, h)
            if head:
                cross(sections[-1], x[:head])
            elif cursor and h:
                fade(sections[-1], 0.003, True)
                fade(x, 0.003, False)
            sections.append(x[head:])
            marks.append(
                dict(
                    name=c.get("name", c["src"]),
                    at=round(cursor / SR, 6),
                    duration=round((len(x) - head) / SR, 6),
                    src=c["src"],
                    source_in=t[0],
                    source_out=t[1],
                    repeat=c.get("repeat", 1),
                    crossfade_ms=round(head * 1000 / SR, 3),
                )
            )
            cursor += len(x) - head
        y = np.concatenate(sections)
        if abs(
            len(y) / SR - self.spec.get("target_seconds", len(y) / SR)
        ) > self.spec.get("tolerance", 0.002):
            raise ValueError("Target length mismatch")
        # A continuous bed should not inherit the cut points of the recordings.
        self.add_layers(y, self.spec)
        fade(y, self.spec.get("fade_in", 0.003), False)
        fade(y, self.spec.get("fade_out", 0.015), True)
        return y, marks


def join_alerts(x, marks):
    """Flag sample steps at clip and loop joins for audition, including sharp attacks."""
    alerts = []
    for mark in marks:
        start = samples(mark["at"])
        period = samples(mark["duration"]) // mark["repeat"]
        for k in range(mark["repeat"]):
            i = start + k * period
            if i == 0:
                continue
            window = x[max(0, i - 481) : i + 480]
            adjacent = np.abs(np.diff(window, axis=0)).max(axis=1)
            step = float(np.abs(x[i] - x[i - 1]).max())
            if step > max(0.008, 2.1 * np.quantile(adjacent, 0.99)):
                alerts.append(
                    dict(at=round(i / SR, 6), name=mark["name"], step=round(step, 6))
                )
    return alerts


def loud(path):
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    r = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-af",
            "ebur128=peak=true:framelog=verbose",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
        text=True,
    )
    s = r.stderr.split("Summary:")[-1]
    result = dict(
        zip(
            ["lufs", "lra", "true_peak"],
            [
                float(re.search(pattern + r"\s+([-\d.inf]+)", s)[1])
                for pattern in ["I:", "LRA:", "Peak:"]
            ],
        )
    )
    if not all(map(math.isfinite, result.values())):
        raise ValueError("Invalid loudness. Check for silent output.")
    return result


def render(spec, root, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Choose a fresh output directory instead of {out}")
    sess = Session(spec, root)
    x, marks = sess.arrange()
    if not np.isfinite(x).all() or np.max(abs(x)) < 1e-6:
        raise ValueError("Invalid samples")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        f = tmp / "temp.wav"
        sf.write(f, x, SR, subtype="FLOAT")
        initial = loud(f)
        f.unlink()
        gain = min(
            spec.get("lufs", -16) - initial["lufs"],
            min(-0.5, spec.get("peak", -1.5)) - initial["true_peak"] - 0.1,
        )
        x *= db(gain)
        if not np.isfinite(x).all() or np.max(abs(x)) >= 1:
            raise ValueError("Clipping")
        name = out.name
        wav = tmp / (name + ".wav")
        mp3 = tmp / (name + ".mp3")
        sf.write(wav, x, SR, subtype="PCM_24")
        tags = [
            v
            for k in ["artist", "title", "album"]
            if k in spec
            for v in ["-metadata", k + "=" + spec[k]]
        ]
        ff(["-i", wav, "-codec:a", "libmp3lame", "-b:a", "320k", *tags, mp3])
        mp3check = loud(mp3)
        master = loud(wav)
        if mp3check["true_peak"] >= 0:
            raise ValueError("Lower peak ceiling for MP3 safe export")
        if len(decode(mp3)) != len(x):
            raise ValueError("MP3 sample count changed")
        report = dict(
            title=spec.get("title", name),
            seconds=len(x) / SR,
            rate=SR,
            master=master,
            mp3=mp3check,
            gain_db=round(gain, 3),
            markers=marks,
            join_alerts=join_alerts(x, marks),
        )
        if sess.synth_cues:
            report["synth"] = {
                "events": len(sess.synth_cues),
                "sheet": "synth-cues.csv",
                "timebase": "source before clip edits",
            }
            write_cues(tmp / "synth-cues.csv", sess.synth_cues)
        (tmp / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        recipe = json.loads(json.dumps(spec))
        for d in recipe["sources"].values():
            if "file" not in d:
                continue
            # Keep the whole project movable, including any saved build recipes.
            d["file"] = os.path.relpath(
                (root / Path(d["file"]).expanduser()).resolve(), out.resolve()
            )
        (tmp / "recipe.json").write_text(json.dumps(recipe, indent=2) + "\n")
        write_cues(tmp / "cues.csv", marks)
        if out.exists() or out.is_symlink():
            raise FileExistsError(f"Choose a fresh output directory instead of {out}")
        os.rename(tmp, out)
        return report


def write_cues(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def reject_nonfinite(value):
    raise ValueError(f"Invalid number {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="task", required=True)
    p = sub.add_parser("analyze")
    p.add_argument("file", type=Path)
    p.add_argument("--bpm", type=float)
    p.add_argument("--zero", type=float)
    p.add_argument("--meter", type=int, default=4)
    p.add_argument("--bars", action="store_true")
    p = sub.add_parser("render")
    p.add_argument("recipe", type=Path)
    p.add_argument("output", type=Path)
    p = sub.add_parser(
        "synth",
        description="Render a bundled score. Edit the resulting recipe.json and use music render for new cuts.",
    )
    p.add_argument("score", choices=("orbital", "ident", "blue-hour"))
    p.add_argument("output", type=Path)
    p = sub.add_parser("inspect")
    p.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.task in ("render", "synth"):
            if args.task == "synth":
                args.recipe = (
                    Path(__file__).resolve().parents[1]
                    / "examples"
                    / "synth"
                    / (args.score + ".json")
                )
            result = render(
                json.loads(args.recipe.read_text(), parse_constant=reject_nonfinite),
                args.recipe.resolve().parent,
                args.output.absolute(),
            )
        elif args.task == "inspect":
            result = loud(args.file)
        else:
            result = analyze(args.file, args.bpm, args.zero, args.meter)
            if not args.bars:
                result.pop("bars")
        print(json.dumps(result, indent=2))
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OverflowError,
        subprocess.CalledProcessError,
    ) as err:
        parser.error(str(err))
