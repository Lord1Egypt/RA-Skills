# Optional CPU stem separation

Skip this step if you have multitracks, or if you only need cuts, loops and tempo changes. The separator uses the TorchAudio HDemucs high-quality model. Model files stay outside this repository. Check the terms of the weights and your source material before redistribution.

Use a separate environment with matching PyTorch and TorchAudio builds. The tested model API is TorchAudio 2.9.0. Here is a Linux CPU setup with Python 3.12.

```bash
python3.12 -m venv .stems
.stems/bin/python -m pip install numpy scipy soundfile
.stems/bin/python -m pip install torch==2.9.0 torchaudio==2.9.0 --index-url https://download.pytorch.org/whl/cpu
export MUSIC_STEMS_PYTHON="$PWD/.stems/bin/python"
mkdir -p "$HOME/.cache/music-edit"
curl -fL https://download.pytorch.org/torchaudio/models/hdemucs_high_trained.pt \
  -o "$HOME/.cache/music-edit/hdemucs.pt"
bash scripts/music stems master.wav stems
```

Use a 48 kHz stereo WAV. To convert a different format, run `ffmpeg -n -i input.mp3 -ar 48000 -ac 2 -c:a pcm_s24le master.wav`. Keep the same converted file as the timing reference.

The script verifies the weight file's SHA-256 before loading. To use an existing copy, set `MUSIC_WEIGHTS` or pass `--weights /path/to/hdemucs.pt`. The expected digest is `a004b2790d73ffeaa535db458a1a79b539dfdbafbccc31f275d07e632ebd7816`.

The outputs are `drums.wav`, `bass.wav`, `vocals.wav` and `other.wav`. The script runs on CPU in overlapping 10-second chunks and returns stereo float WAVs aligned to the input sample count. Listen to exposed parts for leakage. A drum-only intro can still carry fragments of a vocal.
