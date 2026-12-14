"""Optional preparation of two fresh ACE piano takes. Adjust timings for new performances."""

from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf

RATE = 48000


def prep(source, base):
    audio, rate = sf.read(source, always_2d=True)
    if rate != RATE or audio.shape[1] != 2 or len(audio) < 34.2 * rate:
        raise ValueError("Expected 48 kHz stereo piano takes of at least 34.2 seconds")
    # Keep pedal weight while removing subsonic offsets in both recordings.
    x = signal.sosfiltfilt(
        signal.butter(2, 31, "highpass", fs=rate, output="sos"), audio, axis=0
    )
    if base == "still":
        # The soft take had a wash of energy around 10 kHz, well above the notes.
        x = signal.sosfiltfilt(signal.butter(3, 3500, fs=rate, output="sos"), x, axis=0)
        x[:480] *= np.sin(np.linspace(0, np.pi / 2, 480))[:, None] ** 2
        # The long cut's 17.07 s high-register entrance gets a 430 ms head.
        x = np.pad(x, ((round(0.43 * rate), 0), (0, 0)))
    else:
        # Keep the more distant take at a similar stereo width to the opening.
        x = 0.84 * x + 0.16 * x.mean(axis=1, keepdims=True)
    # Only retain the range the recipes use plus room for incoming pre-roll.
    if base == "glass":
        x = x[round(16 * rate) : round(29.18 * rate)]
    else:
        x = x[: round(34.56 * rate)]
    if not np.isfinite(x).all() or abs(x).max() >= 1:
        raise ValueError("Adjust input gain first")
    with Path(base + ".flac").open("xb") as out:
        sf.write(out, x, rate, format="FLAC", subtype="PCM_24")


if __name__ == "__main__":
    for name in ("still", "glass"):
        prep(name + ".wav", name)
