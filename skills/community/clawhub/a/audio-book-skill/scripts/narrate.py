#!/usr/bin/env python3
"""
narrate.py — portable long-form text-to-speech narration (Kokoro-82M / MLX).

Converts a plain-text narration script into a single MP3 (and a lossless
WAV master), fully locally. No cloud API, no per-character billing.
Sentence-aware chunking, resumable execution, and a job manifest recording
inputs / settings / outputs / verification for reproducibility.

Proven engine: the `mlx_audio.tts.generate` CLI (the same invocation used
to render real multi-part long-form narration). This wrapper adds
deterministic sentence-aware chunk boundaries, resume, ordered lossless
assembly, and a manifest around that CLI — it does not replace it.

This script does NOT rewrite your manuscript. Prepare a narration script
first with prepare_manuscript.py (or supply your own plain text).

Normal manuscript-to-MP3 workflow (one command):
    python3 narrate.py --input narration.txt --out-dir ./out \
        --voice af_heart --lang a

Key flags:
    --input PATH     Plain-text narration script (required).
    --out-dir DIR    Output directory (required). Created if missing.
    --voice NAME     Kokoro voice id (default: af_heart). See --list-voices.
    --lang CODE      Kokoro G2P/language code (default: a = American English;
                     b = British English; see Kokoro docs for the rest).
    --model REPO     MLX model repo (default: mlx-community/Kokoro-82M-bf16).
    --python BIN     Python interpreter that has mlx-audio installed
                     (default: the interpreter running this script).
    --speed FLOAT    Speaking rate multiplier (default: 1.0).
    --max-chars INT  Soft chunk-size cap in characters (default: 600).
    --resume         Reuse existing chunk WAVs when text + engine/model +
                     voice + synthesis settings match the manifest.
    --overwrite      Allow replacing existing output files (master WAV,
                     MP3, manifest.json, segment WAVs). Default: refuse.
                     Never allows replacing or deleting the input script,
                     even with this flag.
    --no-mp3         Stop after the lossless WAV master (skip MP3 encode).
    --list-voices    Print downloaded voice ids for the model and exit.

Output safety (1.1.1, extended in 1.1.2): before anything is written, every
planned output (manifest.json, <stem>_MASTER.wav, <stem>.mp3, the concat
list, and every segment WAV) is resolved and compared with the input
script, including through symlinks and hard links (os.path.samefile). Any
collision, or any output path that is itself a symlink, stops the run with
exit 2.

Stale-segment cleanup (1.1.2): the same upfront check also covers every
existing file that stale-segment cleanup could delete (each chunk's
seg_NNNN.wav and stale CLI outputs seg_NNNN_*.wav, plus, with --overwrite,
leftover segments from an earlier, longer render). If the input script is
one of those files, sits anywhere inside the segments folder, or any
cleanup candidate is a symlink, the run is refused with exit 2 before any
file is written or deleted, even with --overwrite. Right before each
deletion, cleanup checks again that the file is not a symlink, is not the
input script (resolved path or os.path.samefile), and resolves to a path
strictly inside the segments folder; otherwise it stops with exit 2. Existing
outputs are not replaced unless --overwrite is passed. The one exception
is --resume of a matching job (same manifest signature and chunk count):
it may rewrite that job's manifest.json and reuse or finish its own
segment WAVs, but it still refuses to replace an existing master WAV or
MP3 unless --overwrite is passed. ffmpeg runs with -n (never overwrite)
unless --overwrite is passed, and the concat list uses a unique temporary
name created exclusively in the output folder.

Exit codes: 0 ok, 2 bad args or refused output (collision / exists),
3 dependency/model error, 4 synthesis error.
"""

import argparse
import hashlib
import json
import os
import re
import tempfile
import subprocess
import sys
import wave
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1
DEFAULT_MODEL = "mlx-community/Kokoro-82M-bf16"
DEFAULT_VOICE = "af_heart"
DEFAULT_LANG = "a"
DEFAULT_MAX_CHARS = 600


# ----------------------------- helpers ---------------------------------

def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def dep_versions(python_bin: str) -> dict:
    """Best-effort dependency version capture for the manifest."""
    out = {}
    probe = (
        "import sys,json;"
        "d={'python':sys.version.split()[0]};"
        "\nfor m in ('mlx','mlx_audio','misaki'):\n"
        "    try:\n        mod=__import__(m);"
        "d[m]=getattr(mod,'__version__','unknown')\n"
        "    except Exception:\n        d[m]='not-importable'\n"
        "print(json.dumps(d))"
    )
    try:
        r = subprocess.run([python_bin, "-c", probe],
                           capture_output=True, text=True, check=False)
        line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "{}"
        out.update(json.loads(line))
    except Exception:
        out["python"] = "unknown"
    try:
        ff = subprocess.run(["ffmpeg", "-version"],
                            capture_output=True, text=True, check=False)
        out["ffmpeg"] = ff.stdout.splitlines()[0] if ff.stdout else "unknown"
    except FileNotFoundError:
        out["ffmpeg"] = "not-found"
    return out


# --------------------------- chunking ----------------------------------

# Conservative sentence splitter: break on . ! ? (plus an optional closing
# quote/paren) followed by whitespace and a capital/quote/digit. Kept
# conservative so it does not shatter abbreviations the preprocessor
# already neutralized.
_SENTENCE_END = re.compile(
    r'(?<=[.!?])["\'\u201d\u2019\)\]]?\s+(?=[A-Z0-9"\'\u201c\u2018])'
)


def split_sentences(paragraph: str) -> list:
    parts = _SENTENCE_END.split(paragraph.strip())
    return [p.strip() for p in parts if p.strip()]


def hard_split_oversized(sentence: str, max_chars: int) -> list:
    """A single sentence longer than max_chars is split at the clause
    boundary (; : , —) nearest the cap, never mid-word; if no clause
    boundary exists, fall back to a word boundary. Documented behavior:
    oversized sentences are broken at the nearest safe boundary, never
    truncated."""
    if len(sentence) <= max_chars:
        return [sentence]
    chunks, remaining = [], sentence
    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        cut = max(window.rfind("; "), window.rfind(": "),
                  window.rfind(", "), window.rfind("\u2014"))
        if cut <= 0:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = max_chars - 1
        chunks.append(remaining[:cut + 1].strip())
        remaining = remaining[cut + 1:].strip()
    if remaining:
        chunks.append(remaining)
    return chunks


def build_chunks(text: str, max_chars: int) -> list:
    """Sentence-aware chunking: accumulate whole sentences up to max_chars
    so every chunk boundary falls between sentences (never mid-sentence),
    which prevents clipped words and unnatural joins. A blank-line
    paragraph break forces a boundary."""
    chunks = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        buf = ""
        for sentence in split_sentences(para):
            for piece in hard_split_oversized(sentence, max_chars):
                if not buf:
                    buf = piece
                elif len(buf) + 1 + len(piece) <= max_chars:
                    buf = f"{buf} {piece}"
                else:
                    chunks.append(buf)
                    buf = piece
        if buf:
            chunks.append(buf)
    return chunks


# --------------------------- synthesis ---------------------------------

def _chunk_artifacts(seg_dir: Path, prefix: str) -> list:
    """Existing files that belong to one chunk: its final segment
    (seg_NNNN.wav) and any CLI outputs for it (seg_NNNN_000.wav, ...).
    Matched exactly, so seg_0001 never picks up seg_00010."""
    if not seg_dir.is_dir():
        return []
    pat = re.compile(re.escape(prefix) + r"(?:_.*)?\.wav\Z")
    return sorted(q for q in seg_dir.iterdir() if pat.match(q.name))


class CleanupRefused(Exception):
    """A stale-segment cleanup candidate failed the input-protection guard."""


_SEG_ANY = re.compile(r"seg_(\d+)(?:_.*)?\.wav\Z")


def stale_cleanup_candidates(seg_dir: Path) -> list:
    """Every existing entry in the segments folder that stale-segment
    cleanup could delete: seg_NNNN.wav and seg_NNNN_*.wav for any NNNN."""
    try:
        if not seg_dir.is_dir():
            return []
        return sorted(q for q in seg_dir.iterdir() if _SEG_ANY.match(q.name))
    except OSError:
        return []


def cleanup_guard(q: Path, seg_dir: Path, protected_input) -> str:
    """Return a refusal message if q must not be deleted, else ''.

    q may be deleted only if it is not a symlink, is not the input script
    (by resolved path or os.path.samefile), and resolves strictly inside
    the segments folder."""
    if q.is_symlink():
        return f"stale-segment cleanup candidate is a symlink, refusing to delete it: {q}"
    if protected_input is not None and _same_file(q, Path(protected_input)):
        return (f"stale-segment cleanup would delete the input script: "
                f"{q} -> {protected_input}")
    try:
        root = seg_dir.resolve()
        resolved = q.resolve()
        inside = resolved != root and root in resolved.parents
    except (OSError, RuntimeError):
        inside = False
    if not inside:
        return f"stale-segment cleanup candidate resolves outside the segments folder: {q}"
    return ""


def _guarded_unlink(q: Path, seg_dir: Path, protected_input) -> None:
    msg = cleanup_guard(q, seg_dir, protected_input)
    if msg:
        raise CleanupRefused(msg)
    q.unlink()


def clear_stale_chunk_artifacts(seg_dir: Path, prefix: str,
                                protected_input=None) -> None:
    """Remove a chunk's previous segment WAV and any stale CLI outputs
    before re-synthesizing that chunk.

    On a re-render (--overwrite, or --resume finishing a chunk that was not
    reused) the old seg_NNNN.wav is still on disk when the CLI writes its
    new seg_NNNN_000.wav. Without this, the lookup below would see both and
    concatenate them, doubling the chunk (and the whole narration).

    Every candidate is checked with cleanup_guard right before it is
    deleted (never a symlink, never the input script, strictly inside the
    segments folder)."""
    for q in _chunk_artifacts(seg_dir, prefix):
        if q.is_symlink() or q.is_file():
            _guarded_unlink(q, seg_dir, protected_input)


def remove_segments_from_longer_render(seg_dir: Path, chunk_count: int,
                                      protected_input=None) -> list:
    """With --overwrite, drop segment WAVs left by an earlier, longer render
    of this folder (seg_NNNN.wav / seg_NNNN_*.wav with NNNN >= chunk_count).
    They belong to no chunk of the new job and would fail verify_job.py as
    unlisted leftovers. Only called when --overwrite was passed.

    Every candidate is checked with cleanup_guard right before it is
    deleted (never a symlink, never the input script, strictly inside the
    segments folder)."""
    if not seg_dir.is_dir():
        return []
    pat = _SEG_ANY
    removed = []
    for q in sorted(seg_dir.iterdir()):
        m = pat.match(q.name)
        if m and int(m.group(1)) >= chunk_count and (q.is_symlink() or q.is_file()):
            _guarded_unlink(q, seg_dir, protected_input)
            removed.append(q.name)
    return removed


def synth_chunk(python_bin, model, voice, lang, speed, text, seg_dir, prefix,
                overwrite: bool = False, protected_input=None):
    """Synthesize one chunk to a single WAV via the proven CLI.

    We drive the CLI once per chunk with --join_audio so its output is
    exactly one WAV per chunk (deterministic naming), letting THIS script
    own chunk order, resume, and assembly rather than the CLI's internal
    auto-chunker."""
    cmd = [
        python_bin, "-m", "mlx_audio.tts.generate",
        "--model", model,
        "--voice", voice,
        "--lang_code", lang,
        "--speed", str(speed),
        "--join_audio",
        "--audio_format", "wav",
        "--output_path", str(seg_dir),
        "--file_prefix", prefix,
    ]
    clear_stale_chunk_artifacts(seg_dir, prefix, protected_input)
    r = subprocess.run(cmd, input=text, capture_output=True, text=True, check=False)
    if r.returncode != 0:
        raise RuntimeError(
            f"CLI exit {r.returncode}: {r.stderr.strip().splitlines()[-1:]}"
        )
    # Locate the produced WAV for this prefix.
    produced = _chunk_artifacts(seg_dir, prefix)
    if not produced:
        raise RuntimeError(f"no WAV produced for prefix {prefix}")
    # If the CLI emitted more than one (join failed), concat them here.
    target = seg_dir / f"{prefix}.wav"
    if len(produced) == 1:
        if produced[0] != target:
            for q in (produced[0], target):
                if q.is_symlink() or (protected_input is not None
                                      and _same_file(q, Path(protected_input))):
                    raise CleanupRefused(
                        f"refusing to rename onto or move the input script or a symlink: {q}")
            produced[0].rename(target)
    else:
        _concat_wavs(produced, target, overwrite=overwrite)
        for p in produced:
            if p != target and (p.is_symlink() or p.exists()):
                _guarded_unlink(p, seg_dir, protected_input)
    return target


def preflight(python_bin: str, model: str) -> None:
    """Fail fast with a clear message if the engine is not importable."""
    r = subprocess.run(
        [python_bin, "-c", "import mlx_audio.tts.generate"],
        capture_output=True, text=True, check=False,
    )
    if r.returncode != 0:
        print("[dep-error] mlx-audio is not importable by the chosen Python.\n"
              f"  python: {python_bin}\n"
              "  fix: install into that interpreter (see README):\n"
              "       pip install mlx-audio 'misaki[en]'\n"
              f"  detail: {r.stderr.strip().splitlines()[-1:] }",
              file=sys.stderr)
        sys.exit(3)


# ----------------------------- assembly --------------------------------

def wav_duration(path: Path) -> float:
    with wave.open(str(path), "r") as w:
        return w.getnframes() / float(w.getframerate())


def _ffmpeg_overwrite_flag(overwrite: bool) -> str:
    """ffmpeg output policy.

    -n tells ffmpeg to never overwrite an existing output file (it stops
    with an error instead), so it is the default and acts as a second guard
    behind the existence checks in main(). -y (overwrite) is passed only
    when the caller gave --overwrite after the user confirmed replacing
    existing outputs."""
    return "-y" if overwrite else "-n"


def _concat_wavs(segments: list, master: Path, overwrite: bool = False):
    """Loss-less ordered concatenation via ffmpeg concat demuxer (stream
    copy — no re-encode, so no repeated lossy generation loss).

    The concat list is written to a uniquely named temporary file created
    exclusively (mkstemp, O_EXCL) inside the output folder, so a predictable
    existing path is never truncated. ffmpeg receives the list's full path."""
    fd, tmp_name = tempfile.mkstemp(prefix=".narrate-concat-", suffix=".txt",
                                    dir=str(master.parent))
    listfile = Path(tmp_name)
    try:
        # Relative names resolved against the list file's own directory, so safe
        # mode stays on. Reject names the concat list syntax cannot carry safely.
        base = listfile.resolve().parent
        lines = []
        for seg in segments:
            rel = Path(seg).resolve().relative_to(base).as_posix()
            if any(c in rel for c in "'\\\n\r") or rel.startswith("-"):
                raise ValueError(f"segment path cannot be written to a concat list: {rel!r}")
            lines.append(f"file '{rel}'\n")
        with os.fdopen(fd, "w") as f:
            f.writelines(lines)
        subprocess.run(
            ["ffmpeg", _ffmpeg_overwrite_flag(overwrite), "-f", "concat",
             "-i", str(listfile), "-c", "copy", str(master)],
            check=True, capture_output=True, text=True,
        )
    finally:
        listfile.unlink(missing_ok=True)


def encode_mp3(master: Path, mp3: Path, overwrite: bool = False):
    subprocess.run(
        ["ffmpeg", _ffmpeg_overwrite_flag(overwrite), "-i", str(master),
         "-codec:a", "libmp3lame", "-qscale:a", "2", str(mp3)],
        check=True, capture_output=True, text=True,
    )


# --------------------------- output safety -----------------------------

def _same_file(a: Path, b: Path) -> bool:
    """True if a and b are the same path after resolving symlinks, or the
    same existing file (hard links included)."""
    try:
        if a.resolve() == b.resolve():
            return True
    except (OSError, RuntimeError):
        pass
    try:
        if os.path.lexists(a) and os.path.lexists(b):
            return os.path.samefile(a, b)
    except OSError:
        pass
    return False


def check_output_safety(input_path: Path, planned: list, final_outputs: list,
                        manifest_path: Path, seg_paths: list,
                        resume_match: bool, overwrite: bool) -> list:
    """Return a list of refusal messages (empty = safe to write).

    planned: every path this run may create or replace.
    final_outputs: master WAV and MP3 (refused if they exist unless --overwrite).
    resume_match: --resume with a manifest whose signature and chunk count match.
    """
    problems = []
    for p in planned:
        if p.is_symlink():
            problems.append(f"output path is a symlink, refusing to write through it: {p}")
        if _same_file(p, input_path):
            problems.append(f"output path would overwrite the input script: {p} -> {input_path}")
    seg_dir = manifest_path.parent / "segments"
    if seg_dir.is_symlink():
        problems.append(f"segments folder is a symlink, refusing to write through it: {seg_dir}")
    if problems:
        return problems  # never offer --overwrite for an input collision
    if overwrite:
        return problems

    existing = []
    for p in final_outputs:
        if p.exists():
            existing.append(p)
    if manifest_path.exists() and not resume_match:
        existing.append(manifest_path)
    for p in seg_paths:
        if p.exists() and not resume_match:
            existing.append(p)
    if existing:
        names = ", ".join(str(p) for p in existing[:6])
        more = "" if len(existing) <= 6 else f" (+{len(existing) - 6} more)"
        hint = ("use --resume to continue that job, " if manifest_path.exists() and not resume_match else "")
        problems.append(
            f"refusing to overwrite existing output file(s): {names}{more}. "
            f"Choose a new --out-dir, {hint}or pass --overwrite only after the "
            "user confirms replacing them.")
    return problems


# ------------------------------- main ----------------------------------

def list_voices(model_repo: str):
    hub = Path.home() / ".cache/huggingface/hub"
    slug = "models--" + model_repo.replace("/", "--")
    vdirs = list((hub / slug).glob("snapshots/*/voices"))
    if not vdirs:
        print("No downloaded voices found yet. Voices download on first "
              "synthesis; run one short narration to populate the cache.")
        return
    voices = sorted(p.stem for p in vdirs[0].glob("*.safetensors"))
    print(f"{len(voices)} voices for {model_repo}:")
    print(" ".join(voices))


def main():
    ap = argparse.ArgumentParser(description="Portable Kokoro long-form narration.")
    ap.add_argument("--input", type=Path)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--lang", default=DEFAULT_LANG)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--python", default=sys.executable, dest="python_bin")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--overwrite", action="store_true",
                    help="Allow replacing existing output files (master WAV, "
                         "MP3, manifest.json, segment WAVs). Never allows "
                         "replacing the input script.")
    ap.add_argument("--no-mp3", action="store_true")
    ap.add_argument("--list-voices", action="store_true")
    args = ap.parse_args()

    if args.list_voices:
        list_voices(args.model)
        return

    if not args.input or not args.out_dir:
        ap.error("--input and --out-dir are required (unless --list-voices)")
    if not args.input.is_file():
        ap.error(f"input not found: {args.input}")

    out_dir = args.out_dir
    seg_dir = out_dir / "segments"

    text = args.input.read_text(encoding="utf-8")
    text_hash = sha256_text(text)
    chunks = build_chunks(text, args.max_chars)
    if not chunks:
        print("[error] no narratable text after chunking", file=sys.stderr)
        sys.exit(4)

    sig_basis = json.dumps({
        "text_hash": text_hash, "voice": args.voice, "lang": args.lang,
        "model": args.model, "speed": args.speed, "max_chars": args.max_chars,
        "schema": SCHEMA_VERSION,
    }, sort_keys=True)
    settings_sig = sha256_text(sig_basis)

    manifest_path = out_dir / "manifest.json"
    prior = None
    if manifest_path.is_file():
        try:
            prior = json.loads(manifest_path.read_text())
        except Exception:
            prior = None

    can_resume = (
        args.resume and prior is not None
        and prior.get("settings_sig") == settings_sig
        and prior.get("chunk_count") == len(chunks)
    )
    if args.resume and not can_resume:
        print("[resume] text/settings changed since last run — re-rendering all.")

    # Output safety: decide every path this run may write, then refuse before
    # creating folders or files if any of them aliases the input script or is
    # a symlink, or if an existing output would be replaced without
    # --overwrite (see check_output_safety and the module docstring).
    stem = args.input.stem
    master = out_dir / f"{stem}_MASTER.wav"
    mp3 = None if args.no_mp3 else out_dir / f"{stem}.mp3"
    seg_paths = [seg_dir / f"seg_{i:04d}.wav" for i in range(len(chunks))]
    # Files the mlx-audio CLI may emit for a chunk before this script renames
    # them to seg_NNNN.wav (e.g. seg_NNNN_000.wav).
    cli_leftovers = sorted({q for i in range(len(chunks))
                            for q in seg_dir.glob(f"seg_{i:04d}_*.wav")})
    final_outputs = [master] + ([mp3] if mp3 else [])
    # Stale-segment cleanup candidates (1.1.2): every existing seg_*.wav in
    # the segments folder, including leftover higher-numbered segments from
    # an earlier, longer render that --overwrite would remove. They are
    # deletion candidates, so they join the input-collision check, and any
    # of them that is a symlink is refused too.
    cleanup_candidates = stale_cleanup_candidates(seg_dir)
    planned = [manifest_path] + final_outputs + seg_paths + cli_leftovers
    for q in cleanup_candidates:
        if q not in planned:
            planned.append(q)
    problems = check_output_safety(args.input, planned, final_outputs,
                                   manifest_path, seg_paths + cli_leftovers,
                                   can_resume, args.overwrite)
    collision = [m for m in problems if "overwrite the input script" in m
                 or "is a symlink" in m]
    for q in cleanup_candidates:
        if q.is_symlink():
            msg = f"stale-segment cleanup candidate is a symlink, refusing to delete it: {q}"
            if msg not in problems:
                problems.append(msg)
                collision.append(msg)
        else:
            msg = cleanup_guard(q, seg_dir, args.input)
            if msg and "outside" in msg:
                problems.append(msg)
                collision.append(msg)
    # The input script must not live inside the segments folder at all.
    try:
        if seg_dir.exists() or seg_dir.is_symlink():
            in_res = args.input.resolve()
            seg_res = seg_dir.resolve()
            if in_res == seg_res or seg_res in in_res.parents:
                msg = (f"input script is inside the segments folder, which "
                       f"cleanup may modify: {args.input}")
                problems.append(msg)
                collision.append(msg)
    except (OSError, RuntimeError):
        pass
    if collision:
        # Input-protection refusals are never lifted by --overwrite.
        problems = collision + [m for m in problems if m not in collision]
    if problems:
        for msg in problems:
            print(f"[refused] {msg}", file=sys.stderr)
        sys.exit(2)

    preflight(args.python_bin, args.model)
    seg_dir.mkdir(parents=True, exist_ok=True)

    if args.overwrite:
        try:
            dropped = remove_segments_from_longer_render(seg_dir, len(chunks),
                                                         args.input)
        except CleanupRefused as e:
            print(f"[refused] {e}", file=sys.stderr)
            sys.exit(2)
        if dropped:
            print(f"[overwrite] removed {len(dropped)} segment file(s) from an "
                  f"earlier, longer render: {', '.join(dropped)}")

    print(f"[plan] {len(chunks)} chunks | voice={args.voice} lang={args.lang} "
          f"model={args.model} speed={args.speed}")

    segments = []
    for i, chunk in enumerate(chunks):
        prefix = f"seg_{i:04d}"
        seg = seg_dir / f"{prefix}.wav"
        chunk_hash = sha256_text(chunk)
        reuse = (
            can_resume and seg.is_file()
            and i < len(prior.get("chunks", []))
            and prior["chunks"][i]["hash"] == chunk_hash
        )
        if reuse:
            segments.append(seg)
            continue
        try:
            seg = synth_chunk(args.python_bin, args.model, args.voice,
                              args.lang, args.speed, chunk, seg_dir, prefix,
                              overwrite=args.overwrite,
                              protected_input=args.input)
        except CleanupRefused as e:
            print(f"[refused] {e}", file=sys.stderr)
            sys.exit(2)
        except Exception as e:  # noqa: BLE001
            print(f"[synth-error] chunk {i}: {e}", file=sys.stderr)
            sys.exit(4)
        segments.append(seg)
        print(f"  [{i + 1}/{len(chunks)}] {seg.name}")

    _concat_wavs(segments, master, overwrite=args.overwrite)
    total = round(wav_duration(master), 2)

    if mp3 is not None:
        encode_mp3(master, mp3, overwrite=args.overwrite)

    # Verification: assembled duration vs sum of chunk durations (detects
    # dropped/duplicated/clipped segments).
    seg_sum = round(sum(wav_duration(s) for s in segments), 2)
    dur_delta = round(abs(total - seg_sum), 3)
    verify_ok = dur_delta < 0.5  # ffmpeg stream-copy rounding tolerance

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input": {"path": str(args.input), "sha256": text_hash,
                  "chars": len(text)},
        "engine": {"kind": "mlx_audio.tts.generate CLI",
                   "model": args.model, "voice": args.voice,
                   "lang": args.lang, "speed": args.speed,
                   "sample_rate_hz": 24000},
        "settings_sig": settings_sig,
        "chunk_count": len(chunks),
        "max_chars": args.max_chars,
        "chunks": [{"index": i, "hash": sha256_text(c), "chars": len(c),
                    "segment": f"segments/seg_{i:04d}.wav"}
                   for i, c in enumerate(chunks)],
        "outputs": {"master_wav": master.name,
                    "mp3": (mp3.name if mp3 else None),
                    "duration_sec": total},
        "verification": {"segment_sum_sec": seg_sum,
                         "assembled_sec": total,
                         "delta_sec": dur_delta,
                         "ordered_join_ok": verify_ok},
        "dependencies": dep_versions(args.python_bin),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2))

    status = "OK" if verify_ok else "WARN(duration-mismatch)"
    print(f"[done] {status}  duration={total}s  master={master.name}"
          + (f"  mp3={mp3.name}" if mp3 else "")
          + f"  manifest={manifest_path.name}")
    if not verify_ok:
        print(f"[verify] assembled {total}s vs segment-sum {seg_sum}s "
              f"(delta {dur_delta}s) — inspect segments for drop/dupe.",
              file=sys.stderr)


if __name__ == "__main__":
    main()
