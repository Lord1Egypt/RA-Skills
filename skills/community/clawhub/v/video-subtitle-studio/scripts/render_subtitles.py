#!/usr/bin/env python3
"""Render caption styles from one source-relative caption file."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


DEFAULT_STYLES = ("minimal", "keyword", "follow", "bilingual", "speakers", "brand")
STYLES = DEFAULT_STYLES + ("pop", "karaoke", "lower-third", "high-contrast", "word-spotlight")
LAYOUTS = {"landscape": (1920, 1080), "portrait": (1080, 1920), "square": (1080, 1080)}
SPEAKER_COLORS = ("#84DDFF", "#FFBF8F", "#BAED8B", "#F4AAEB")
DESKTOP_FFMPEG = Path("/Applications/Video Transcriber AI.app/Contents/Resources/ffmpeg/ffmpeg")
LOCAL_VIDEO_FORMATS = "mov,matroska,avi,mpeg,mpegts,flv,ogg,mxf,asf"


def trusted_ffmpeg(requested):
    on_path = shutil.which("ffmpeg")
    candidates = ([Path(on_path)] if on_path else []) + [DESKTOP_FFMPEG]
    allowed = [path.resolve() for path in candidates if path.is_file() and os.access(path, os.X_OK)]
    if not allowed:
        raise ValueError("Install FFmpeg on the trusted system PATH or use the supported desktop bundle")
    if requested == "ffmpeg":
        return str(allowed[0])
    override = Path(requested)
    if not override.is_absolute() or override.resolve() not in allowed:
        raise ValueError("--ffmpeg must match the trusted PATH encoder or supported desktop bundle")
    return str(override.resolve())


def seconds(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("expected a finite, nonnegative timestamp")
    return float(value)


def ass_time(timestamp):
    minutes, centis = divmod(round(timestamp * 100), 6000)
    hours, minutes = divmod(minutes, 60)
    whole, centis = divmod(centis, 100)
    return f"{hours}:{minutes:02}:{whole:02}.{centis:02}"


def srt_time(timestamp):
    total_seconds, millis = divmod(round(timestamp * 1000), 1000)
    minutes, whole = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{whole:02},{millis:03}"


def ass_text(text):
    return (text.replace("\\", "＼").replace("{", "｛").replace("}", "｝")
            .replace("\r", "").replace("\n", r"\N"))


def ass_color(rgb, alpha="00"):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", rgb):
        raise ValueError(f"expected hex color #RRGGBB, got {rgb!r}")
    return f"&H{alpha}{rgb[5:7]}{rgb[3:5]}{rgb[1:3]}".upper()


def marked(text, rgb, enlarged=False):
    rgb_value = ass_color(rgb)[4:]
    color = r"\c&H" + rgb_value + "&"
    if enlarged:
        return "{" + color + r"\b1\fscx125\fscy125}" + ass_text(text) + r"{\r}"
    return "{" + color + "}" + ass_text(text) + r"{\c}"


def read_cues(path):
    cues = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(cues, list) or not cues:
        raise ValueError("expected a nonempty JSON array of cues")
    previous_end = 0
    for number, cue in enumerate(cues, 1):
        try:
            start, end = seconds(cue["start"]), seconds(cue["end"])
            text = cue["text"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError("text must be nonempty")
            if start < previous_end or ass_time(start) == ass_time(end) or start >= end:
                raise ValueError("cue times must be increasing, non-overlapping, and renderable")
            for field in ("speaker", "translation"):
                if not isinstance(cue.get(field, ""), str):
                    raise ValueError(f"{field} must be text")
            keywords = cue.get("keywords", [])
            if not isinstance(keywords, list) or not all(
                    isinstance(word, str) and word.strip() for word in keywords):
                raise ValueError("keywords must be an array of nonempty strings")
            words = cue.get("words", [])
            if not isinstance(words, list):
                raise ValueError("words must be an array")
            spans, cursor, last = [], 0, start
            for unit in words:
                first, final = seconds(unit["start"]), seconds(unit["end"])
                token = unit["text"]
                if not isinstance(token, str) or not token.strip():
                    raise ValueError("timed units must have nonempty text")
                offset = text.find(token, cursor)
                if offset < 0 or not last <= first < final <= end:
                    raise ValueError("timed units must follow the cue text and fit its time window")
                cursor = offset + len(token)
                spans.append((first, final, offset, cursor))
                last = final
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"cue {number}: {exc}") from exc
        previous_end = end
        yield cue, spans


def keyword_text(text, keywords, color, enlarged=False):
    if not keywords:
        return ass_text(text)
    lookup = "|".join(re.escape(key) for key in sorted(set(keywords), key=len, reverse=True))
    parts, cursor = [], 0
    for match in re.finditer(lookup, text, flags=re.IGNORECASE):
        parts.extend((ass_text(text[cursor:match.start()]), marked(match.group(), color, enlarged)))
        cursor = match.end()
    return "".join(parts) + ass_text(text[cursor:])


def follow_events(cue, spans):
    text, cursor = cue["text"], cue["start"]
    base = ass_text(text)
    for start, end, left, right in spans:
        yield cursor, start, base
        yield start, end, ass_text(text[:left]) + marked(text[left:right], "#70F0C4") + ass_text(text[right:])
        cursor = end
    yield cursor, cue["end"], base


def karaoke_events(cue, spans):
    text, cursor, offset = cue["text"], cue["start"], 0
    completed = ""
    for start, _, left, right in spans:
        yield cursor, start, completed + ass_text(text[offset:])
        completed += ass_text(text[offset:left]) + marked(text[left:right], "#FFB665")
        cursor, offset = start, right
    yield cursor, cue["end"], completed + ass_text(text[offset:])


def subtitle_style(name, layout, args):
    width, height = LAYOUTS[layout]
    size = {"minimal": 46, "keyword": 60, "follow": 54,
            "bilingual": 43, "speakers": 47, "brand": 50,
            "pop": 64, "karaoke": 56, "lower-third": 43, "high-contrast": 58,
            "word-spotlight": 52}[name]
    margin_x = round(width * 0.075)
    margin_y = round(height * (0.14 if layout == "portrait" else 0.08))
    ink, fill, font = "#FFFFFF", "#111722", args.font
    opaque_box = name in ("keyword", "brand", "lower-third", "high-contrast")
    alignment = 2
    if name == "brand":
        ink, fill, font = args.brand_color, args.brand_background, args.brand_font or font
        alignment = 8 if args.brand_position == "upper" else 2
    elif name == "lower-third":
        fill = "#12344B"
        alignment = 1
        margin_y = round(height * (0.19 if layout == "portrait" else 0.13))
    elif name == "high-contrast":
        fill = "#000000"
    border = 3 if opaque_box else 1
    outline = ass_color(fill, "38" if opaque_box and name != "high-contrast" else "00")
    bold = -1 if name in ("keyword", "follow", "brand", "pop", "karaoke", "high-contrast") else 0
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font},{size},{ass_color(ink)},{ass_color(ink)},{outline},&H80000000,{bold},0,0,0,100,100,0,0,{border},3,0,{alignment},{margin_x},{margin_x},{margin_y},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def style_events(name, cues, brand_accent):
    speakers = {}
    for cue, spans in cues:
        start, end, text = cue["start"], cue["end"], cue["text"]
        if name == "follow":
            yield from follow_events(cue, spans)
            continue
        if name == "karaoke":
            yield from karaoke_events(cue, spans)
            continue
        display = ass_text(text)
        if name == "keyword":
            display = keyword_text(text, cue.get("keywords", []), "#FFD75A")
        elif name == "word-spotlight":
            display = keyword_text(text, cue.get("keywords", []), "#FFB865", enlarged=True)
        elif name == "bilingual" and cue.get("translation", "").strip():
            display += r"\N{\fs34\c&HEAECBC&}" + ass_text(cue["translation"])
        elif name == "speakers" and cue.get("speaker", "").strip():
            speaker = cue["speaker"].strip()
            index = speakers.setdefault(speaker, len(speakers))
            display = marked(f"{speaker}  ", SPEAKER_COLORS[index % len(SPEAKER_COLORS)]) + display
        elif name == "brand":
            display = keyword_text(text, cue.get("keywords", []), brand_accent)
        elif name == "pop":
            # Scale only at entry; short cues settle before disappearing.
            animation_ms = min(140, round((end - start) * 500))
            display = (r"{\fscx90\fscy90\t(0," + str(animation_ms)
                       + r",\fscx100\fscy100)}" + display)
        yield start, end, display


def render(args, cues, encoder):
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".subtitle-render-", dir=output.parent) as work:
        batch = Path(work) / "deliverables"
        batch.mkdir()
        (batch / "transcript.json").write_text(
            json.dumps([cue for cue, _ in cues], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (batch / "transcript.srt").write_text("\n".join(
            f"{index}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['text']}\n"
            for index, (cue, _) in enumerate(cues, 1)
        ), encoding="utf-8")
        for style in args.styles:
            header = subtitle_style(style, args.layout, args)
            events = (
                f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Main,,0,0,0,,{text}\n"
                for start, end, text in style_events(style, cues, args.brand_accent)
                if ass_time(start) != ass_time(end)
            )
            (batch / f"{style}.ass").write_text(header + "".join(events), encoding="utf-8")
            command = [encoder, "-hide_banner", "-loglevel", "error", "-nostdin",
                       "-protocol_whitelist", "file", "-format_whitelist", LOCAL_VIDEO_FORMATS,
                       "-i", str(args.source.resolve())]
            if args.preview_duration is not None:
                command.extend(["-ss", str(args.preview_start), "-t", str(args.preview_duration)])
            command.extend(["-map", "0:v:0", "-map", "0:a:0?", "-vf",
                            f"pad=ceil(iw/2)*2:ceil(ih/2)*2,ass={style}.ass",
                            "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                            f"{style}.mp4"])
            subprocess.run(command, cwd=batch, check=True, shell=False)
        batch.rename(output)
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("cues", type=Path)
    parser.add_argument("output", type=Path, help="new output directory")
    styles = parser.add_mutually_exclusive_group()
    styles.add_argument("--styles", nargs="+", choices=STYLES, default=DEFAULT_STYLES)
    styles.add_argument("--all-styles", action="store_true", help="render all available presets")
    parser.add_argument("--layout", choices=LAYOUTS, default="landscape")
    parser.add_argument("--preview-start", type=float, default=0)
    parser.add_argument("--preview-duration", type=float)
    parser.add_argument("--font", default="Arial")
    parser.add_argument("--brand-font")
    parser.add_argument("--brand-color", default="#FFF8E7")
    parser.add_argument("--brand-accent", default="#FFB86B")
    parser.add_argument("--brand-background", default="#172E4B")
    parser.add_argument("--brand-position", choices=("upper", "lower"), default="lower")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="trusted PATH or desktop FFmpeg only")
    args = parser.parse_args()
    if args.all_styles:
        args.styles = STYLES
    try:
        encoder = trusted_ffmpeg(args.ffmpeg)
        if (args.output.exists() or args.output.is_symlink() or
                not args.source.is_file() or not args.cues.is_file()):
            raise ValueError("expected local video and cue files and a new output directory")
        if len(set(args.styles)) != len(args.styles):
            raise ValueError("select each style once")
        seconds(args.preview_start)
        if args.preview_duration is None and args.preview_start:
            raise ValueError("--preview-start requires --preview-duration")
        if args.preview_duration is not None and not seconds(args.preview_duration):
            raise ValueError("preview duration must be positive")
        for font in (args.font, args.brand_font):
            if font is not None and (not font.strip() or any(c in font for c in ",\r\n")):
                raise ValueError("invalid font family")
        for color in (args.brand_color, args.brand_accent, args.brand_background):
            ass_color(color)
        cues = list(read_cues(args.cues))
        if args.preview_duration is not None:
            end = args.preview_start + args.preview_duration
            if not any(cue["start"] < end and cue["end"] > args.preview_start for cue, _ in cues):
                raise ValueError("preview window contains no subtitle cues")
        render(args, cues, encoder)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Subtitle render failed: {exc}\n")


if __name__ == "__main__":
    main()
