#!/usr/bin/env python3
"""Render an approved video range or ordered cut list with rebased subtitles."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def srt_time(milliseconds):
    seconds, milliseconds = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


DESKTOP_FFMPEG = Path("/Applications/Video Transcriber AI.app/Contents/Resources/ffmpeg/ffmpeg")
LOCAL_FORMATS = "mov,matroska,avi,mpeg,mpegts,flv,ogg,mxf,asf"


def trusted_encoder(requested):
    on_path = shutil.which("ffmpeg")
    places = ([Path(on_path)] if on_path else []) + [DESKTOP_FFMPEG]
    allowed = [p.resolve() for p in places if p.is_file() and os.access(p, os.X_OK)]
    if not allowed:
        raise ValueError("install FFmpeg on the trusted PATH or use the supported desktop bundle")
    if requested == "ffmpeg":
        return str(allowed[0])
    path = Path(requested)
    if not path.is_absolute() or path.resolve() not in allowed:
        raise ValueError("--ffmpeg must match the trusted PATH or desktop FFmpeg")
    return str(path.resolve())


def time_range(start, end):
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in (start, end)) or not 0 <= start < end:
        raise ValueError("each cut requires finite source seconds with 0 <= start < end")
    return start, end


def read_plan(path, start, end):
    if path is None:
        return [time_range(start, end)], None
    if start is not None or end is not None:
        raise ValueError("--plan cannot be combined with --start or --end")
    if not path.is_file():
        raise ValueError("--plan must be a local JSON file")
    plan = json.loads(path.read_text(encoding="utf-8-sig"))
    cuts = plan.get("cuts") if isinstance(plan, dict) else None
    if not isinstance(cuts, list) or not 1 <= len(cuts) <= 12:
        raise ValueError("plan must contain 1 to 12 ordered cuts")
    title = plan.get("title")
    if title is not None and not isinstance(title, str):
        raise ValueError("plan title must be text")
    if not all(isinstance(cut, dict) for cut in cuts):
        raise ValueError("each cut must provide start and end")
    return [time_range(cut.get("start"), cut.get("end")) for cut in cuts], title


def preview_window(cuts, limit):
    if limit is None:
        return cuts
    result = []
    for start, end in cuts:
        if limit <= 0:
            break
        duration = min(end - start, limit)
        result.append((start, start + duration))
        limit -= duration
    return result


def clip_subtitles(cues, cuts):
    if not isinstance(cues, list):
        raise ValueError("subtitle JSON must be an array")
    valid = []
    for index, cue in enumerate(cues, 1):
        if not isinstance(cue, dict):
            raise ValueError(f"cue {index}: expected an object")
        first, last, content = (cue.get(key) for key in ("start", "end", "text"))
        if (type(first) not in (int, float) or type(last) not in (int, float)
                or not math.isfinite(first) or not math.isfinite(last)
                or not 0 <= first < last or not isinstance(content, str)
                or not content.strip()):
            raise ValueError(f"cue {index}: invalid start, end, or text")
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        valid.append((first, last, "\n".join(lines)))
    entries, offset = [], 0.0
    for start, end in cuts:
        for first, last, content in valid:
            left = round((offset + max(start, first) - start) * 1000)
            right = round((offset + min(end, last) - start) * 1000)
            if left < right:
                entries.append((left, right, content))
        offset += end - start
    if not entries:
        raise ValueError("no subtitles intersect the approved video range")
    return "\n".join(
        f"{index}\n{srt_time(left)} --> {srt_time(right)}\n{content}\n"
        for index, (left, right, content) in enumerate(sorted(entries), 1)
    )


def inspect_source(input_command):
    probe = subprocess.run(
        input_command + ["-map", "0:v:0", "-map", "0:a:0?", "-t", "0", "-f", "null", "-"],
        capture_output=True, text=True, check=True, shell=False,
    )
    details = probe.stderr.split("Stream mapping:", 1)[0]
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", details)
    duration = None
    if match:
        hours, minutes, seconds = map(float, match.groups())
        duration = hours * 3600 + minutes * 60 + seconds
    return bool(re.search(r"Stream #0:\d+.*\bAudio:", details)), duration


def edit_graph(cuts, has_audio, video, audio):
    graph, streams = [], []
    for i, (start, end) in enumerate(cuts):
        graph.append(f"[0:v:0]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{i}]")
        streams.append(f"[v{i}]")
        if has_audio:
            graph.append(f"[0:a:0]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{i}]")
            streams.append(f"[a{i}]")
    graph.append("".join(streams) + f"concat=n={len(cuts)}:v=1:a={int(has_audio)}[vcat]"
                 + ("[acat]" if has_audio else ""))
    graph.append(f"[vcat]{video}[vout]")
    if has_audio:
        graph.append(f"[acat]{audio}[aout]")
    return ";".join(graph)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("cues", type=Path, help="UTF-8 JSON cues using source seconds")
    parser.add_argument("output", type=Path, help="new .mp4 path")
    parser.add_argument("--start", type=float)
    parser.add_argument("--end", type=float)
    parser.add_argument("--plan", type=Path, help="ordered source cuts and optional title JSON")
    parser.add_argument("--title", help="clip title, or use the title stored in --plan")
    parser.add_argument("--preview-seconds", type=float, help="render only the opening of the cut")
    parser.add_argument("--show-title", action="store_true", help="show the title during the first 2.5 seconds")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--font", help="optional subtitle font family")
    cleanup = parser.add_mutually_exclusive_group()
    cleanup.add_argument("--denoise", action="store_true")
    cleanup.add_argument("--no-cleanup", action="store_true")
    args = parser.parse_args()

    source, output = args.source.resolve(), args.output.resolve()
    sidecar = output.with_suffix(".srt")
    plan_out = output.with_suffix(".edit.json")
    targets = [output, sidecar] + ([plan_out] if args.plan or args.preview_seconds is not None else [])
    if not source.is_file() or not args.cues.is_file():
        parser.error("source and captions must be readable local files")
    if output.suffix.lower() != ".mp4" or any(p.exists() or p.is_symlink() for p in targets):
        parser.error("output and sidecars must use new filenames")
    if args.preview_seconds is not None and not (math.isfinite(args.preview_seconds) and args.preview_seconds > 0):
        parser.error("--preview-seconds must be positive and finite")
    if args.font and not all(char.isalnum() or char in " -_" for char in args.font):
        parser.error("font family may contain letters, numbers, spaces, hyphens and underscores")

    try:
        encoder = trusted_encoder(args.ffmpeg)
        cuts, plan_title = read_plan(args.plan, args.start, args.end)
        title = args.title if args.title is not None else plan_title
        if not title or not title.strip() or "\x00" in title:
            raise ValueError("provide a valid title with --title or in the plan")
        if args.show_title and (len(title) > 70 or "\n" in title or "\r" in title):
            raise ValueError("on-screen title must be one line with at most 70 characters")
        rendered = preview_window(cuts, args.preview_seconds)
        srt = clip_subtitles(json.loads(args.cues.read_text(encoding="utf-8-sig")), rendered)
        input_command = [encoder, "-hide_banner", "-nostdin", "-protocol_whitelist", "file",
                         "-format_whitelist", LOCAL_FORMATS, "-i", str(source)]
        audio_present, duration = inspect_source(input_command)
        if duration is not None and any(end > duration + 0.05 or start >= duration for start, end in cuts):
            raise ValueError("a cut extends past the source duration")
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".clip-", dir=output.parent) as folder:
            temp = Path(folder)
            (temp / "clip.srt").write_text(srt, encoding="utf-8")
            video = "pad=ceil(iw/2)*2:ceil(ih/2)*2,subtitles=clip.srt"
            if args.font:
                video += f":force_style='FontName={args.font}'"
            if args.show_title:
                (temp / "title.txt").write_text(title, encoding="utf-8")
                video += (",drawtext=textfile=title.txt:expansion=none:fontcolor=white:"
                          "fontsize=h/24:x=(w-tw)/2:y=h/12:box=1:boxcolor=black@0.7:"
                          "boxborderw=8:enable='lt(t,2.5)'")
            filters = []
            if not args.no_cleanup:
                filters.append("highpass=f=65")
                if args.denoise:
                    filters.append("afftdn=nr=6")
                filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")
            origin = min(start for start, _ in rendered)
            span = max(end for _, end in rendered) - origin
            shifted = [(round(a - origin, 9), round(b - origin, 9)) for a, b in rendered]
            graph = edit_graph(shifted, audio_present, video, ",".join(filters) or "anull")
            command = (input_command[:2] + ["-loglevel", "error"] + input_command[2:-2]
                       + ["-ss", str(origin), "-t", str(span), "-i", str(source)])
            command.extend(["-filter_complex", graph, "-map", "[vout]", "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", "-crf", "19"])
            if audio_present:
                command.extend(["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
            command.extend(["-map_metadata", "-1", "-map_chapters", "-1",
                            "-metadata", f"title={title}",
                            "-movflags", "+faststart", "clip.mp4"])
            subprocess.run(command, cwd=temp, check=True, shell=False)
            artifacts = [temp / "clip.mp4", temp / "clip.srt"]
            if plan_out in targets:
                edit = {"title": title, "cuts": [{"start": a, "end": b} for a, b in cuts],
                        "rendered_cuts": [{"start": a, "end": b} for a, b in rendered],
                        "preview": args.preview_seconds is not None}
                plan_file = temp / "clip.edit.json"
                plan_file.write_text(json.dumps(edit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                artifacts.append(plan_file)
            published = []
            try:
                for artifact, target in zip(artifacts, targets):
                    os.link(artifact, target)
                    published.append(target)
            except OSError:
                for target in published:
                    target.unlink()
                raise
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Render failed: {exc}\n")
    for target in targets:
        print(target)


if __name__ == "__main__":
    main()
