"""Optional four-stem extraction for arranging intros, breaks and loops."""

import argparse
import hashlib
import os
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio
from scipy.signal import resample_poly


def split(path, folder, model_file):
    with model_file.open("rb") as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024**2), b""):
            digest.update(block)
    if (
        digest.hexdigest()
        != "a004b2790d73ffeaa535db458a1a79b539dfdbafbccc31f275d07e632ebd7816"
    ):
        raise ValueError("HDemucs weights checksum mismatch")
    rate = 44100
    raw, s = sf.read(path, dtype="float32", always_2d=True)
    if s != 48000 or raw.shape[1] != 2:
        raise ValueError("Provide 48 kHz stereo WAV")
    model = torchaudio.models.hdemucs_high(sources=["drums", "bass", "other", "vocals"])
    model.load_state_dict(torch.load(model_file, map_location="cpu", weights_only=True))
    model.eval()
    y = resample_poly(raw, 147, 160, axis=0).T.copy()
    ref = y.mean(axis=0)
    std = max(ref.std(), 1e-7)
    a = torch.from_numpy((y - ref.mean()) / std)
    frames = a.shape[-1]
    result = torch.zeros((4, 2, frames))
    weights = torch.zeros(frames)
    chunk = rate * 10
    overlap = rate * 2
    ramp = torch.sin(torch.linspace(0, np.pi / 2, overlap)) ** 2
    with torch.inference_mode():
        for start in range(0, frames, chunk - overlap):
            end = min(start + chunk, frames)
            piece = torch.nn.functional.pad(a[:, start:end], (0, chunk - (end - start)))
            stems = model(piece[None])[0, :, :, : end - start]
            w = torch.ones(end - start)
            if start:
                w[:overlap] = ramp
            if end < frames:
                w[-overlap:] = 1 - ramp
            result[:, :, start:end] += stems * w
            weights[start:end] += w
            print(f"{end / rate:.2f} / {frames / rate:.2f} s", flush=True)
            if end == frames:
                break
    result = (result / weights * std + ref.mean() / 4).numpy()
    folder.mkdir(exist_ok=False, parents=True)
    for name, signal in zip(model.sources, result):
        data = resample_poly(signal.T, 160, 147, axis=0)[: len(raw)]
        sf.write(folder / (name + ".wav"), data, s, subtype="FLOAT")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument(
        "--weights",
        type=Path,
        default=Path(
            os.environ.get(
                "MUSIC_WEIGHTS", Path.home() / ".cache/music-edit/hdemucs.pt"
            )
        ),
    )
    opt = p.parse_args()
    if opt.destination.exists():
        p.error("Use a new folder")
    torch.set_num_threads(8)
    if not opt.weights.is_file():
        p.error("Missing weights. See references/stems.md")
    opt.destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=opt.destination.parent) as tmp:
        stage = Path(tmp) / "stems"
        split(opt.source, stage, opt.weights)
        if opt.destination.exists():
            p.error("Use a new folder")
        stage.rename(opt.destination)
