"""Transcribe Vietnamese audio files with Eliana-ASR, entirely on this machine.

    python scripts/transcribe.py interview.mp3 [more files...] [--json] [--output DIR] [--device cpu]

The model is loaded once per run, so pass every file in one call. Output is lower-case Vietnamese without
punctuation. No server is started and nothing is sent over the network; the only download is the model
itself from Hugging Face on first use.

    --json        print one JSON object per file: {"file", "text", "duration_seconds", "processing_seconds"}
    --output DIR  also write <DIR>/<file name>.txt for each input
    --device      cpu (default), cuda, cuda:1 or mps
    --threads N   CPU threads (default: at most 8)
"""
import argparse
import json
import sys
import time
from pathlib import Path

MODEL_ID = "nhathoangdev/Eliana-ASR-1.0-vi"
SAMPLE_RATE = 16000


def transcribe_file(model, path: Path) -> dict:
    from eliana_asr.audio import load_audio

    if not path.is_file():
        raise FileNotFoundError(f"no such file: {path}")
    start = time.perf_counter()
    waveform = load_audio(str(path))
    text = model.transcribe(waveform, sample_rate=SAMPLE_RATE)
    return {"text": text, "duration_seconds": round(len(waveform) / SAMPLE_RATE, 2),
            "processing_seconds": round(time.perf_counter() - start, 2)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--threads", type=int, default=None)
    args = parser.parse_args()

    from eliana_asr import ElianaASR

    print(f"[eliana-asr] loading {MODEL_ID} on {args.device}", file=sys.stderr)
    model = ElianaASR.from_pretrained(MODEL_ID, device=args.device, num_threads=args.threads)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)

    failed = 0
    for path in args.files:
        try:
            result = transcribe_file(model, path)
        except Exception as err:
            print(f"{path}: {err}", file=sys.stderr)
            failed += 1
            continue
        if args.output:
            (args.output / f"{path.stem}.txt").write_text(result["text"] + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps({"file": str(path), **result}, ensure_ascii=False))
        else:
            print(result["text"] if len(args.files) == 1 else f"{path}: {result['text']}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
