"""Decode bounded 16-bit PCM recordings into short level windows."""

from array import array
import math
import os
import stat
import sys
import wave


def read_windows(path):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path.resolve(strict=True), flags), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 32 * 1024 * 1024:
            raise ValueError("Choose a local WAV file up to 32 MiB.")
        with wave.open(source, "rb") as wav:
            channels = wav.getnchannels()
            rate = wav.getframerate()
            frames = wav.getnframes()
            if (wav.getsampwidth() != 2 or channels not in (1, 2) or not 8000 <= rate <= 48000
                    or not 0 < frames <= 90 * rate):
                raise ValueError("Use 16-bit PCM mono or stereo at 8–48 kHz, up to 90 seconds.")
            step = max(1, rate // 50)
            windows = []
            for start in range(0, frames, step):
                count = min(step, frames - start)
                raw = wav.readframes(count)
                if len(raw) != count * channels * 2:
                    raise ValueError("The WAV file ended before the declared recording length.")
                samples = array("h", raw)
                if sys.byteorder == "big":
                    samples.byteswap()
                mean_square = sum(value * value for value in samples) / (len(samples) * 32768 ** 2)
                level = 10 * math.log10(mean_square) if mean_square else -120.0
                windows.append((start, start + count, level))
    return rate, frames, windows
