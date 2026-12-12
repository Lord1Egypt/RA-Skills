# -*- coding: utf-8 -*-
"""WAV 写入：float32 波形 -> 16-bit PCM WAV（只用标准库 wave）。"""

from __future__ import annotations

import wave

import numpy as np

SAMPLE_RATE = 24000


def write_wav(path: str, audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> float:
    """写 WAV 并返回音频时长（秒）。超 ±1.0 整体归一化防削波。"""
    audio = np.asarray(audio, dtype=np.float32).ravel()
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak > 1.0:
        audio = audio / peak
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm.tobytes())
    return len(pcm) / sample_rate
