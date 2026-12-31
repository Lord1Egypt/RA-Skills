#!/usr/bin/env python3
"""Сборка вертикального ролика из кадров по ТЗ (ffmpeg, локально, без API).

Использование:
  python3 make_reel.py --tz tz.json --frames ./frames --out reel.mp4 [--music music.mp3] [--voice voice.wav]
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from video_core import run, dumps, parse_format  # noqa: E402

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
MEDIA_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".mp4", ".mov")


def font_path() -> str:
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return f
    return ""


def list_frames(folder: str) -> list:
    if not os.path.isdir(folder):
        return []
    files = [f for f in os.listdir(folder) if f.lower().endswith(MEDIA_EXT)]
    return [os.path.join(folder, f) for f in sorted(files)]


def esc(text: str) -> str:
    """Экранирование текста для drawtext (для ffmpeg filter)."""
    out = (text or "").replace("\\", "\\\\").replace(":", "\\:").replace("'", "").replace('"', "")
    out = out.replace("%", "\\%").replace(",", "\\,").replace("[", "\\[").replace("]", "\\]")
    return out


def make_badge(path: str, text: str = "S.T.", color=(245, 197, 24)) -> str:
    """Жёлтый круглый бейдж S.T. (PIL, если доступен; иначе — пустая строка)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return ""
    size = 220
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((6, 6, size - 6, size - 6), fill=color + (255,), outline=(0, 0, 0, 255), width=6)
    f = None
    for cand in FONT_CANDIDATES:
        if os.path.exists(cand):
            f = ImageFont.truetype(cand, 96)
            break
    if f is None:
        f = ImageFont.load_default()
    bbox = d.textbbox((0, 0), text, font=f)
    d.text(((size - (bbox[2] - bbox[0])) / 2 - bbox[0], (size - (bbox[3] - bbox[1])) / 2 - bbox[1]),
           text, font=f, fill=(0, 0, 0, 255))
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    img.save(path)
    return path


def plan_transitions(tz: dict, trans: float) -> list:
    """Длительность перехода между каждой парой клипов (по сценам ТЗ).

    Нужна, чтобы xfade не съедал хвост ролика: каждый переход накладывается
    на предыдущий клип, и без компенсации итог короче суммы сцен.
    """
    durs = [max(0.6, float(sc["t_end"]) - float(sc["t_start"])) for sc in tz["scenes"]]
    out = [0.0]
    for i in range(1, len(durs)):
        out.append(min(trans, durs[i - 1] * 0.4, durs[i] * 0.4))
    return out


def build_clips(tz: dict, frames: list, workdir: str, w: int, h: int, fps: int,
                trans: float = 0.5) -> list:
    """Каждый план → клип с движением (zoom/панорама), 30 fps, вертикаль."""
    clips = []
    os.makedirs(workdir, exist_ok=True)
    if not frames:
        raise SystemExit("Нет кадров: папка пуста")
    n = len(tz["scenes"])
    plan = plan_transitions(tz, trans)
    for i, sc in enumerate(tz["scenes"]):
        src = frames[min(i, len(frames) - 1)]
        dur = max(0.6, float(sc["t_end"]) - float(sc["t_start"])) + plan[i]
        out = os.path.join(workdir, f"clip{i:02d}.mp4")
        # Плавное движение: осциллирующий зум + панорама (сдвиг по X внутри кадра).
        # Движение не насыщается (как при линейном зуме), поэтому в кадре нет
        # «замерших» участков, которые ловит freezedetect в QC.
        zoom_in = (i % 2 == 0)
        phase = 0.0 if zoom_in else 3.14159
        zexpr = f"1.075+0.045*sin(on*0.085+{phase:.4f})"
        xexpr = f"iw/2-(iw/zoom/2)+sin(on*0.11+{phase:.4f})*iw*0.03"
        vf = (f"scale={int(w*1.25)}:{int(h*1.25)},"
              f"zoompan=z='{zexpr}':x='{xexpr}':"
              f"y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={fps},"
              f"trim=duration={dur},setpts=PTS-STARTPTS,format=yuv420p")
        code, out_txt = run(["ffmpeg", "-y", "-loop", "1", "-i", src, "-vf", vf, "-t", str(dur),
                             "-r", str(fps), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
                             "-threads", "2", "-filter_threads", "1", "-x264-params", "threads=2", out],
                            timeout=600)
        if code != 0:
            tail = out_txt[-2500:]
            raise SystemExit(f"ffmpeg не собрал клип {i} (код {code}): {tail}")
        clips.append({"path": out, "dur": dur})
    return clips


def xfade_chain(clips: list, out: str, trans: float = 0.5, fps: int = 30, crf: int = 20,
                plan: list | None = None) -> str:
    """Склейка клипов xfade-цепочкой с прогрессией длины.

    Длительность результата = сумма длин клипов − сумма переходов.
    Клипы уже удлинены на величину перехода (см. plan_transitions),
    поэтому итог совпадает с суммой сцен ТЗ, а не теряет хвост.
    """
    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", c["path"]]
    n = len(clips)
    if n == 1:
        cmd += ["-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", "-threads", "2", out]
    else:
        parts, prev, offset = [], "0:v", 0.0
        for i in range(1, n):
            dur = min(trans, clips[i - 1]["dur"] * 0.4, clips[i]["dur"] * 0.4)
            if plan is not None and i < len(plan):
                dur = min(dur, plan[i])
            offset += clips[i - 1]["dur"] - dur
            label = f"v{i}"
            parts.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={dur:.2f}:offset={offset:.2f}[{label}]")
            prev = label
        filt = ";".join(parts)
        cmd += ["-filter_complex", filt, "-map", f"[{prev}]", "-r", str(fps),
                "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", "-threads", "2", out]
    code, txt = run(cmd, timeout=1200)
    if code != 0:
        raise SystemExit(f"xfade не собрался (код {code}): {txt[-3000:]}")
    return out


def overlay_text_and_badge(video: str, tz: dict, out: str, badge_png: str, w: int, h: int) -> str:
    """Текст на экране (drawtext) + бейдж S.T. поверх готовой нарезки."""
    font = font_path()
    filters = []
    chains = []
    if badge_png and os.path.exists(badge_png):
        chains.append(f"[0:v][1:v]overlay=x={w - 200 - 40}:y=40[vb]")
        base = "[vb]"
    else:
        chains.append("[0:v]null[vb]")
        base = "[vb]"
    tparts = []
    if font:
        for i, sc in enumerate(tz["scenes"]):
            txt = (sc.get("text_on_screen") or "").strip()
            if not txt:
                continue
            t0 = float(sc["t_start"])
            t1 = float(sc["t_end"])
            dur = max(0.1, t1 - t0)
            if sc.get("text_scroll"):
                # Бегущая строка: текст едет слева направо со скоростью ~300 px/с, циклично.
                width_guess = max(200, len(txt) * (w // 22) // 2)
                x_expr = f"mod((t-{t0:.2f})*300,{width_guess}+{w})-{width_guess}"
                tparts.append(
                    f"drawtext=fontfile='{font}':text='{esc(txt)}':fontcolor=white:fontsize={max(28, w//22)}:"
                    f"box=1:boxcolor=black@0.55:boxborderw=24:x='{x_expr}':y=h-260:"
                    f"enable='between(t,{t0:.2f},{t1:.2f})'")
            else:
                tparts.append(
                    f"drawtext=fontfile='{font}':text='{esc(txt)}':fontcolor=white:fontsize={max(28, w//22)}:"
                    f"box=1:boxcolor=black@0.55:boxborderw=24:x=(w-text_w)/2:y=h-260:"
                    f"enable='between(t,{t0:.2f},{t1:.2f})'")
    if tparts:
        prev = "vb"
        for i, tp in enumerate(tparts):
            label = "t%d" % i
            chains.append(f"[{prev}]{tp}[{label}]")
            prev = label
        chains.append(f"[{prev}]null[vout]")
    else:
        chains.append(base + "null[vout]")
    chain = ";".join(chains)
    cmd = ["ffmpeg", "-y", "-i", video]
    if badge_png and os.path.exists(badge_png):
        cmd += ["-i", badge_png]
    cmd += ["-filter_complex", chain, "-map", "[vout]", "-c:v", "libx264", "-crf", "20", "-threads", "2",
            "-pix_fmt", "yuv420p", out]
    code, txt = run(cmd, timeout=900)
    if code != 0:
        raise SystemExit(f"Наложение текста/бейджа не удалось: {txt[-500:]}")
    return out


def add_audio(video: str, out: str, tz: dict, music: str | None, voice: str | None) -> str:
    """Музыка + озвучка, нормализация к -18 LUFS."""
    lufs = tz.get("music", {}).get("lufs", -18)
    cmd = ["ffmpeg", "-y", "-i", video]
    streams = []
    if music and os.path.exists(music):
        cmd += ["-i", music]
        streams.append("[1:a]")
    if voice and os.path.exists(voice):
        cmd += ["-i", voice]
        streams.append(f"[{len(streams)+1}:a]")
    if not streams:
        # тишина, чтобы дорожка существовала и ролик был пригоден для монтажа
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        streams.append(f"[{len(streams)+1}:a]")
    if len(streams) == 1:
        mix = f"{streams[0]}anull[aout0]"
    else:
        mix = ("".join(streams)
               + f"amix=inputs={len(streams)}:duration=longest:dropout_transition=0[mix]")
    chain = f"{mix};[aout0]loudnorm=I={lufs}:TP=-1.5:LRA=11[aout]"
    cmd += ["-filter_complex", chain,
            "-map", "[aout]", "-map", "0:v", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-shortest", out]
    code, txt = run(cmd, timeout=900)
    if code != 0:
        raise SystemExit(f"Звук не собран: {txt[-500:]}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Сборка вертикального ролика по ТЗ")
    ap.add_argument("--tz", required=True, help="JSON с ТЗ")
    ap.add_argument("--frames", required=True, help="папка с кадрами")
    ap.add_argument("--out", required=True, help="итоговый mp4")
    ap.add_argument("--music", default=None)
    ap.add_argument("--voice", default=None)
    ap.add_argument("--badge-text", default="S.T.")
    ap.add_argument("--transition", type=float, default=0.5)
    args = ap.parse_args()

    tz = json.load(open(args.tz, encoding="utf-8"))
    w, h = parse_format(tz.get("format", "1080x1920"))
    fps = int(tz.get("fps", 30))
    work = os.path.join(os.path.dirname(os.path.abspath(args.out)) or ".", "_vs_work")
    frames = list_frames(args.frames)
    if not frames:
        raise SystemExit(f"В папке {args.frames} нет кадров")
    badge = make_badge(os.path.join(work, "badge.png"), args.badge_text)
    clips = build_clips(tz, frames, work, w, h, fps, args.transition)
    merged = os.path.join(work, "merged.mp4")
    xfade_chain(clips, merged, args.transition, fps,
                plan=plan_transitions(tz, args.transition))
    with_text = os.path.join(work, "with_text.mp4")
    overlay_text_and_badge(merged, tz, with_text, badge, w, h)
    add_audio(with_text, args.out, tz, args.music, args.voice)
    print(dumps({"ok": True, "output": os.path.abspath(args.out),
                 "scenes": len(tz["scenes"]), "format": tz.get("format"),
                 "duration_sec": tz.get("duration_sec"), "frames_used": len(frames)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
