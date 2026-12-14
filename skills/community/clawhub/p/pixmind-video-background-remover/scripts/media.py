"""Shared local video operations. The package builder selects the entry point."""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

TOOL = "video-background-remover"


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True,
                          encoding="utf-8").stdout


def probe(path):
    data = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format",
                          "-of", "json", path))
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    return float(data["format"]["duration"]), video, any(
        s["codec_type"] == "audio" for s in data["streams"])


def fresh(path):
    if path.exists() or path.is_symlink():
        raise ValueError(f"Output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def detect(src, threshold):
    if not 0 < threshold < 1:
        raise ValueError("Threshold must be between 0 and 1")
    log = run("ffmpeg", "-v", "error", "-i", src, "-an", "-vf",
              f"select='gt(scene,{threshold})',metadata=print:file=-", "-f", "null", "-")
    return [float(t) for t in re.findall(r"pts_time:([0-9.]+)", log)]


def render_frames(src, dst, video, background):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        frames, result = base / "frames", base / "result"
        frames.mkdir()
        result.mkdir()
        run("ffmpeg", "-v", "error", "-i", src, "-vf", "fps=" + video["avg_frame_rate"],
            frames / "%08d.png")
        if background:
            from rembg import new_session, remove
            session = new_session("u2net")
            for frame in sorted(frames.glob("*.png")):
                (result / frame.name).write_bytes(remove(frame.read_bytes(), session=session))
        else:
            run("realesrgan-ncnn-vulkan", "-i", frames, "-o", result,
                "-s", "4", "-n", "realesrgan-x4plus", "-f", "png")
        if {p.name for p in frames.iterdir()} != {p.name for p in result.iterdir()}:
            raise ValueError("Frame count or filenames changed during inference")
        codec = ["-c:v", "qtrle", "-pix_fmt", "argb"] if background else [
            "-c:v", "libx264", "-pix_fmt", "yuv420p"]
        run("ffmpeg", "-v", "error", "-n", "-framerate", video["avg_frame_rate"],
            "-i", result / "%08d.png", "-i", src, "-map", "0:v", "-map", "1:a?",
            *codec, "-c:a", "aac", dst)


def main():
    parser = argparse.ArgumentParser(description=TOOL)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    if TOOL in ("video-editor", "video-to-gif"):
        parser.add_argument("--start", type=float, default=0)
        parser.add_argument("--end", type=float)
    if TOOL == "video-editor":
        parser.add_argument("--crop", help="width:height:x:y")
        parser.add_argument("--speed", type=float, default=1)
        parser.add_argument("--mute", action="store_true")
        parser.add_argument("--append", type=Path, action="append", default=[])
    elif TOOL == "video-to-gif":
        parser.add_argument("--width", type=int, default=480)
        parser.add_argument("--fps", type=int, default=12)
    elif TOOL == "video-splitter":
        parser.add_argument("--cuts", help="comma-separated seconds")
        parser.add_argument("--threshold", type=float, default=0.32)
        parser.add_argument("--preview", action="store_true")
    elif TOOL == "video-background-remover":
        parser.add_argument("--key", help="six digit RGB for chroma key, otherwise rembg")
        parser.add_argument("--similarity", type=float, default=0.18)
    elif TOOL == "video-upscaler":
        parser.add_argument("--scale", choices=["2", "4", "ai"], default="ai")
    elif TOOL == "remove-video-subtitle":
        parser.add_argument("--region", help="x:y:width:height, inside frame")
    a = parser.parse_args()
    src = a.input.resolve(strict=True)
    dst = a.output.absolute()
    duration, video, audio = probe(src)
    expected = {"video-to-gif": ".gif", "video-background-remover": ".mov"}.get(TOOL, ".mp4")
    if dst.suffix.lower() != expected:
        parser.error("Output must end in " + expected)
    ff = ["ffmpeg", "-nostdin", "-v", "error", "-n"]
    mp4 = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart"]
    if TOOL == "video-splitter":
        cuts = list(map(float, a.cuts.split(","))) if a.cuts else detect(src, a.threshold)
        times = [0, *cuts, duration]
        if any(not (x < y) for x, y in zip(times, times[1:])):
            parser.error("Cuts must increase strictly inside the video")
        if a.preview:
            print(json.dumps({"seconds": duration, "cuts": cuts}))
            return
        if not cuts:
            parser.error("No scene changes detected. Review the threshold or specify --cuts")
        paths = [fresh(dst.with_name(f"{dst.stem}-{i+1:03d}.mp4")) for i in range(len(times)-1)]
        for start, end, path in zip(times, times[1:], paths):
            run(*ff, "-ss", str(start), "-i", src, "-t", str(end-start), *mp4, path)
        print(json.dumps([str(p) for p in paths]))
        return
    fresh(dst)
    if TOOL == "video-background-remover" and not a.key or TOOL == "video-upscaler" and a.scale == "ai":
        render_frames(src, dst, video, TOOL == "video-background-remover")
    elif TOOL == "video-editor" and a.append:
        if a.start or a.end is not None or a.mute or a.crop or a.speed != 1:
            parser.error("Edit each clip before appending")
        inputs, streams = [], []
        for i, file in enumerate([src, *a.append]):
            path = file.resolve(strict=True)
            _, stream, has_audio = probe(path)
            if has_audio != audio or any(video[k] != stream[k] for k in ("width", "height")):
                parser.error("Clips must share dimensions and audio presence")
            inputs.extend(["-i", path])
            streams.append(f"[{i}:v]" + (f"[{i}:a]" if audio else ""))
        graph = "".join(streams) + f"concat=n={len(streams)}:v=1:a={int(audio)}"
        run(*ff, *inputs, "-filter_complex", graph, *mp4, dst)
    else:
        start = getattr(a, "start", 0)
        end = a.end if getattr(a, "end", None) is not None else duration
        if not 0 <= start < end <= duration + 0.001:
            parser.error("Invalid time range")
        args = [*ff, "-ss", str(start), "-t", str(end-start), "-i", src, "-sn"]
        if TOOL == "video-editor":
            if not 0.5 <= a.speed <= 2:
                parser.error("Speed must be 0.5 to 2")
            filters = [f"setpts=(PTS-STARTPTS)/{a.speed}"]
            if a.crop:
                if not re.fullmatch(r"\d+:\d+:\d+:\d+", a.crop):
                    parser.error("Expected width:height:x:y")
                w, h, x, y = map(int, a.crop.split(":"))
                if not w*h or w%2 or h%2 or x+w>video["width"] or y+h>video["height"]:
                    parser.error("Use even dimensions inside the frame")
                filters.append("crop=" + a.crop)
            args += ["-vf", ",".join(filters)]
            args += ["-an"] if a.mute or not audio else ["-af", f"atempo={a.speed}"]
        elif TOOL == "video-to-gif":
            if not (1 <= a.fps <= 50 and 16 <= a.width <= 4096):
                parser.error("Use 1–50 fps and width 16–4096")
            args += ["-an", "-vf", f"fps={a.fps},scale={a.width}:-1:flags=lanczos,"
                     "split[a][b];[a]palettegen[p];[b][p]paletteuse", "-loop", "0"]
            mp4 = []
        elif TOOL == "video-enhancer":
            args += ["-vf", "hqdn3d=3:2:4:3,eq=contrast=1.04,unsharp=5:5:0.6"]
        elif TOOL == "video-upscaler":
            args += ["-vf", f"scale=iw*{a.scale}:ih*{a.scale}:flags=lanczos"]
        elif TOOL == "video-background-remover":
            if not re.fullmatch("[0-9a-fA-F]{6}", a.key) or not 0.01 <= a.similarity <= 1:
                parser.error("Invalid color or similarity")
            args += ["-vf", f"format=rgba,colorkey=0x{a.key}:{a.similarity}:0.08"]
            mp4 = ["-c:v", "qtrle", "-pix_fmt", "argb", "-c:a", "aac"]
        elif TOOL == "remove-video-subtitle":
            if a.region:
                x, y, w, h = map(int, a.region.split(":"))
                if min(x,y,w,h)<1 or x+w>=video["width"] or y+h>=video["height"]:
                    parser.error("Region needs a one pixel margin")
                args += ["-vf", f"delogo=x={x}:y={y}:w={w}:h={h}"]
            else:
                # 默认映射只复制一条音轨。去字幕时保留所有视频和多语言音轨。
                mp4 = ["-map", "0:v", "-map", "0:a?", "-c", "copy"]
        run(*args, *mp4, dst)
    print(json.dumps({"file": str(dst), "duration": probe(dst)[0]}))


if __name__ == "__main__":
    main()
