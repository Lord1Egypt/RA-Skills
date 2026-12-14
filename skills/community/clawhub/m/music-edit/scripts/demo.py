"""Render the piano A/B edits, or generate the synthetic timing study."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from edit import SR, render
from scipy import signal

BEAT = 60 / 96
CHORDS = [
    (38, 57, 62, 65, 76),
    (34, 53, 57, 62, 69),
    (41, 57, 60, 65, 72),
    (36, 55, 60, 64, 67),
]


def synth(ride):
    """Use a muted key sound for the first take and a moving bass for the second."""
    rng = np.random.default_rng(42)
    audio = np.zeros((20 * SR, 2))
    t = np.arange(SR * 4) / SR

    def add(beat, x, pan=0):
        pos = round(beat * BEAT * SR)
        part = audio[pos : pos + len(x)]
        part += x[: len(part), None] * np.sqrt([1 - pan, 1 + pan])

    def note(midi, at, level, pan=0, decay=1.0):
        phase = 2 * np.pi * 440 * (2 ** ((midi - 69) / 12)) * t
        wave = (
            np.sin(phase)
            + 0.44 * np.sin(phase * 2.002) * np.exp(-3 * t)
            + 0.16 * np.sin(phase * 3.006) * np.exp(-5 * t)
        )
        add(at, level * wave * (1 - np.exp(-170 * t)) * np.exp(-t / decay), pan)

    kick = 0.27 * np.sin(2 * np.pi * 49 * t - 5 * np.exp(-52 * t)) * np.exp(-10 * t)
    kick *= 1 - np.exp(-2500 * t)  # Start each kick at zero, even on a hard cut.
    noise = signal.sosfilt(
        signal.butter(2, 7000, fs=SR, btype="high", output="sos"),
        rng.standard_normal(SR),
    )
    hat = noise * np.exp(-t[:SR] * 32)
    for bar in range(8):
        start = bar * 4
        chord = CHORDS[bar % 4]
        if not ride and bar >= 6:
            chord = CHORDS[0]
            if bar == 7:
                break
        if not ride:
            note(chord[0], start, 0.135, decay=1.35)
            for i, key in enumerate(chord[1:]):
                note(key, start + 0.022 * i, 0.077, (i - 1.5) * 0.24, 1.05)
            if bar != 6:
                note(chord[3] + 12, start + 1.5, 0.072, 0.15)
                note(chord[2] + 12, start + 2.5, 0.065, -0.25)
        else:
            for i in range(4):
                add(start + i, kick)
                add(start + i + 0.5, 0.043 * hat, (-1) ** i * 0.5)
                note(chord[0], start + i + 0.25, 0.13, decay=0.28)
                note(chord[i + 1], start + i + 0.5, 0.056, (-1) ** i * 0.4, 0.26)
    for delay, attenuation in [(0.46875, 0.2), (0.9375, 0.13), (0.091, 0.09)]:
        n = round(SR * delay)
        audio[n:] += attenuation * audio[:-n, ::-1]
    audio[-SR // 5 :] *= np.linspace(1, 0, SR // 5)[:, None]
    return audio


def demo(folder, study=False):
    if folder.exists() or folder.is_symlink():
        raise FileExistsError(folder)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        root = Path(tmp)
        examples = Path(__file__).parent.parent / "examples"
        if study:
            spec = json.loads((examples / "ridge.json").read_text())
            for name in ["keys", "ride"]:
                sf.write(
                    root / (name + ".wav"), synth(name == "ride"), SR, subtype="PCM_24"
                )
            (root / "edit.json").write_text(json.dumps(spec, indent=2) + "\n")
        else:
            for src in (examples / "piano").iterdir():
                if src.suffix in {".json", ".flac"}:
                    shutil.copyfile(src, root / src.name)
            spec = json.loads((root / "edit.json").read_text())
            late = json.loads((root / "late.json").read_text())
            render(late, root, root / "late")
        report = render(spec, root, root / "cut")
        if folder.exists():
            raise FileExistsError(folder)
        root.rename(folder)
    for mark in report["markers"]:
        print(f"{mark['at']:6.2f}s  {mark['name']}")
    print("Listen to", folder / "cut" / "cut.mp3")
    if not study:
        print("Compare with", folder / "late" / "late.mp3")
    print("Revise", folder / "edit.json", "and render to a fresh folder.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--study",
        action="store_true",
        help="Generate the original keys and drums timing exercise instead",
    )
    args = parser.parse_args()
    try:
        demo(args.folder.absolute(), study=args.study)
    except FileExistsError as exc:
        parser.error(f"Choose a new demo folder instead of {exc}")
