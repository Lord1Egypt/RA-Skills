"""Build source-speed review previews, retaining a separate, explicit audio interval."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

VERSION = 2
# Include all encoding choices in cache identity. Increase VERSION for changes
# to processing semantics which are not otherwise reflected in the arguments.
ENCODE = ["-vf", "scale=960:640:force_original_aspect_ratio=decrease:"
          "force_divisible_by=2:flags=lanczos,setsar=1,fps=30",
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "2",
          "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "112k",
          "-map_metadata", "-1", "-map_chapters", "-1", "-movflags", "+faststart"]
THUMB = ["-map", "0:v:0", "-an", "-frames:v", "1", "-vf",
         "scale=380:380:force_original_aspect_ratio=decrease:flags=lanczos",
         "-q:v", "3", "-map_metadata", "-1", "-update", "1"]


def checked(path):
    """Normalize '..' without resolving symlinks. Check before opening media."""
    if str(path).startswith(("\\\\", "//")):
        raise ValueError("Use a local path, not a network share")
    path = Path(os.path.abspath(path))
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Refusing linked path {part}")
    return path


def read(path):
    return json.loads(checked(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        tmp = Path(stage) / "data.json"
        tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                       encoding="utf-8")
        os.replace(tmp, path)


def digest(path):
    h = hashlib.sha256()
    with checked(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def key(data):
    encoded = json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def stamp(path):
    info = checked(path).stat()
    if not stat.S_ISREG(info.st_mode) or not info.st_size:
        raise ValueError(f"Expected nonempty local file {path}")
    return [str(path), info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino]


def relative(path, folder):
    try:
        return Path(os.path.relpath(path, folder)).as_posix()
    except ValueError:  # Different drive letters
        return path.as_posix()


def run(cmd):
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=900)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", "replace")[-1200:] or "Media command failed")
    return result.stdout


def span(record):
    start = record["source_in"]
    end = record["source_out"]
    speed = record.get("speed", 1)
    if (any(type(x) not in (int, float) or not math.isfinite(x) for x in (start, end, speed))
            or start < 0 or end <= start or speed <= 0):
        raise ValueError("Invalid source bounds or speed")
    if not math.isfinite((end - start) / speed) or round(end - start, 8) == 0:
        raise ValueError("Invalid source duration")
    return start, round(end - start, 8), speed


def media_input(path, start=None, length=None):
    args = ["-protocol_whitelist", "file", "-threads", "2"]
    if start is not None:
        args += ["-ss", str(start)]
    if length is not None:
        args += ["-t", str(length)]
    return args + ["-i", str(path)]


def tempo(ratio):
    # Avoid skipping samples above 2x and support ratios below 0.5x.
    if not 1/256 <= ratio <= 256:
        raise ValueError("Unsupported independent audio rate")
    count = max(1, math.ceil(abs(math.log2(ratio))))
    return ",".join(["atempo=%.10f" % (ratio ** (1 / count))] * count)


def encode(args, visual, audio, path, audio_path, thumb, video):
    ff = [args.ffmpeg, "-nostdin", "-v", "error", "-xerror", "-filter_threads", "1"]
    image_args = media_input(path)
    if visual is not None:
        start, length, rate = visual
        cmd = ff + media_input(path, start, length)
        if audio:
            cmd += media_input(audio_path, audio[0], audio[1])
        cmd += ["-map", "0:v:0", "-map", "1:a:0" if audio else "0:a:0?"]
        if audio and audio[2] != rate:
            cmd += ["-af", tempo(audio[2] / rate)]
        run(cmd + ["-t", str(length)] + ENCODE + [str(video)])
        streams = json.loads(run([args.ffprobe, "-v", "error", "-show_entries",
                                  "stream=codec_type,duration", "-of", "json", str(video)]))["streams"]
        durations = {s["codec_type"]: float(s.get("duration", 0)) for s in streams}
        if abs(durations.get("video", -1) - length) > 0.08:
            raise ValueError("Video preview ended outside the requested interval")
        if audio and abs(durations.get("audio", -1) - length) > 0.08:
            raise ValueError("Independent audio missing or shorter than the preview")
        image_args = media_input(video, round(length * 0.5, 6))
    run(ff + image_args + THUMB + [str(thumb)])
    if not thumb.is_file() or thumb.stat().st_size < 4:
        raise ValueError("No thumbnail produced")


def reusable(receipt, files):
    try:
        data = read(receipt)
        return all(data[p.suffix] == digest(p) for p in files)
    except (FileNotFoundError, KeyError, TypeError, json.JSONDecodeError, UnicodeError):
        return False


def render(args, spec):
    clip, visual, audio, path, audio_path, fingerprint = spec
    thumb = checked(args.cache / (fingerprint + ".jpg"))
    video = checked(args.cache / (fingerprint + ".mp4"))
    receipt = checked(args.cache / (fingerprint + ".json"))
    files = [thumb, video] if visual else [thumb]
    reused = reusable(receipt, files)
    if not reused:
        with tempfile.TemporaryDirectory(dir=args.cache) as tmp:
            directory = Path(tmp)
            try:
                encode(args, visual, audio, path, audio_path,
                       directory / thumb.name, directory / video.name)
            except ValueError as exc:
                raise ValueError(f"{clip['id']}: {exc}") from exc
            for final in files:
                os.replace(directory / final.name, final)
            write(receipt, {p.suffix: digest(p) for p in files})
    clip["thumb"] = relative(thumb, args.output.parent)
    if visual:
        clip["preview"] = relative(video, args.output.parent)
    return clip["id"], reused


def prepare(args):
    args.plan, args.output, args.cache = map(checked, [args.plan, args.output, args.cache])
    if args.output.suffix.lower() != ".json" or args.output in (
            args.plan, checked(args.pins) if args.pins else None,
            checked(args.proxies) if args.proxies else None):
        raise ValueError("Use a separate JSON output")
    if args.output.exists() and not args.replace:
        raise ValueError("Output exists; create a new version or use --replace")
    plan = read(args.plan)
    proxies = read(args.proxies) if args.proxies else {}
    pins = read(args.pins) if args.pins else {}
    if not isinstance(proxies, dict) or not isinstance(pins, dict):
        raise ValueError("Mappings must be JSON objects keyed by asset_id")
    clips = plan["candidates"]
    ids = {c["id"] for c in clips}
    if not clips or len(ids) != len(clips):
        raise ValueError("Empty or duplicate candidate IDs")
    sources = {}
    for c in clips:
        # No media access here. Register original paths before applying --ids
        # because the independent audio may belong to a different candidate.
        src = Path(os.path.abspath(args.plan.parent / c["source"]))
        if sources.setdefault(c["asset_id"], src) != src:
            raise ValueError(f"Conflicting sources for {c['asset_id']}")
    if args.ids:
        selected = set(args.ids)
        if selected - ids:
            raise ValueError(f"Unknown candidates {sorted(selected - ids)}")
        clips = plan["candidates"] = [c for c in clips if c["id"] in selected]
        for beat in plan["beats"]:
            beat["selected"] = [name for name in beat["selected"] if name in selected]
    retained_assets = {c["asset_id"] for c in clips}
    stamps, hashes = {}, {}

    def identify(path, expected=None):
        if path not in stamps:
            stamps[path] = stamp(path)
        if expected is not None or stamps[path][1] <= 16 * 1024 * 1024 or args.hash_all:
            if path not in hashes:
                hashes[path] = digest(path)
        if expected is not None and (not isinstance(expected, str)
                                     or hashes[path] != expected.lower()):
            raise ValueError(f"Source digest mismatch for {path.name}")
        return [stamps[path], hashes.get(path)]

    def bind(record, photo=False):
        asset = record["asset_id"]
        src = sources.get(asset)
        if record.get("source"):
            explicit = Path(os.path.abspath(args.plan.parent / record["source"]))
            if src and explicit != src:
                raise ValueError(f"Conflicting source for {asset}")
            src = sources.setdefault(asset, explicit)
            record["source"] = relative(src, args.output.parent)
        if not src:
            raise ValueError(f"No source for {asset}")
        if asset not in retained_assets:
            # --ids may have removed the candidate which defined this audio file.
            record["source"] = relative(src, args.output.parent)
        if args.require_pins and asset not in pins:
            raise ValueError(f"No pin for {asset}")
        if asset in pins and not isinstance(pins[asset], str):
            raise ValueError(f"Invalid pin for {asset}")
        expected = pins.get(asset, record.get("sha256"))
        original = identify(src, expected)
        if photo or asset not in proxies:
            return src, [asset, original]
        proxy = proxies[asset]
        if isinstance(proxy, str):
            proxy = {"path": proxy}
        path = Path(os.path.abspath(args.proxies.parent / proxy["path"]))
        if args.require_pins and not proxy.get("sha256"):
            raise ValueError(f"No proxy pin for {asset}")
        return path, [asset, original, identify(path, proxy.get("sha256"))]

    specs = []
    for c in clips:
        c.pop("preview", None)
        c.pop("preview_speed", None)
        c.pop("thumb", None)
        if c["kind"] not in ("photo", "video"):
            raise ValueError(f"Unknown media type for {c['id']}")
        photo = c["kind"] == "photo"
        path, identity = bind(c, photo)
        visual = None if photo else span(c)
        audio = audio_path = audio_identity = None
        if c.get("audio_source") is not None:
            if photo:
                raise ValueError("Only videos support independent audio in previews")
            audio = span(c["audio_source"])
            if abs(visual[1] / visual[2] - audio[1] / audio[2]) > 0.080000001:
                raise ValueError(f"{c['id']}: unequal audio and visual durations")
            audio_path, audio_identity = bind(c["audio_source"])
        fingerprint = key([VERSION, ENCODE, THUMB, c["id"], identity, visual, audio_identity, audio])
        specs.append((c, visual, audio, path, audio_path, fingerprint))
    if args.output in stamps:
        raise ValueError("Refusing to overwrite an input")
    args.cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        statuses = list(pool.map(lambda s: render(args, s), specs))
    for path, original in stamps.items():
        if stamp(path) != original:
            raise ValueError(f"Source changed during preparation: {path}")
    write(args.output, plan)
    return {"rebuilt": [name for name, hit in statuses if not hit],
            "reused": [name for name, hit in statuses if hit]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--proxies", type=Path, help="JSON map of source IDs to time-aligned proxies")
    parser.add_argument("--pins", type=Path, help="JSON map of source IDs to trusted SHA-256")
    parser.add_argument("--require-pins", action="store_true", help="Require pins for all inputs, including proxies")
    parser.add_argument("--hash-all", action="store_true", help="Hash even large, unpinned media")
    parser.add_argument("--replace", action="store_true", help="Replace an existing output JSON, never the input")
    parser.add_argument("--ids", nargs="+", help="Output only these candidate IDs")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    try:
        print(json.dumps(prepare(parser.parse_args()), ensure_ascii=True))
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f"Preview preparation failed: {exc}")


if __name__ == "__main__":
    main()
