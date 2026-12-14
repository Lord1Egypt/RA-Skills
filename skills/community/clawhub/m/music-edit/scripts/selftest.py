"""Offline smoke tests using only generated audio and a temporary directory."""

import csv
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from edit import SR, Session, ff, render


def frequency(x):
    y = x[len(x) // 4 : 3 * len(x) // 4, 0]
    return np.fft.rfftfreq(len(y), 1 / SR)[
        np.abs(np.fft.rfft(y * np.hanning(len(y)))).argmax()
    ]


def run(root):
    t = np.arange(6 * SR) / SR
    for name, hz in [("a", 440), ("b", 880)]:
        sf.write(
            root / (name + ".wav"),
            np.repeat((0.18 * np.sin(2 * np.pi * hz * t))[:, None], 2, axis=1),
            SR,
        )
    ff(["-i", root / "b.wav", "-b:a", "320k", root / "b.mp3"])
    spec = dict(
        title="Fit test",
        artist="Signal",
        target_seconds=9,
        sources={"a": dict(file="a.wav", bpm=120), "b": dict(file="b.mp3", bpm=120)},
        clips=[
            dict(src="a", bar=0, bars=2, to_bpm=96),
            dict(
                src="a",
                start=1,
                end=2,
                repeat=2,
                layers=[dict(src="b", start=1, end=2, offset_beats=2, gain=6)],
            ),
            dict(src="a", bar=1, bars=1, pitch=12, duration=2),
        ],
    )
    out = root / "fit"
    report = render(spec, root, out)
    assert report["seconds"] == 9
    x, s = sf.read(out / "fit.wav")
    assert s == SR and x.shape == (9 * s, 2)
    assert abs(frequency(x[: 5 * s]) - 440) < 1
    assert abs(frequency(x[5 * s : 6 * s]) - 440) < 2
    assert abs(frequency(x[6 * s : 7 * s]) - 880) < 2
    assert abs(frequency(x[7 * s :]) - 880) < 2
    with (out / "cues.csv").open() as f:
        assert [float(m["at"]) for m in csv.DictReader(f)] == [0, 5, 7]
    try:
        render(spec, root, out)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Overwrote an existing build")
    for patch in [
        dict(target_seconds=10),
        dict(clips=[dict(src="a", end=7)]),
        dict(clips=[dict(src="a", bars=1, layers=[dict(src="b", bars=2)])]),
    ]:
        try:
            Session(spec | patch, root).arrange()
        except ValueError:
            continue
        raise AssertionError("Expected validation error")
    print(
        "PASS 120 to 96 BPM at 440 Hz, octave shift, MP3 overlay, looping, cue times, length and range checks, overwrite refusal"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
