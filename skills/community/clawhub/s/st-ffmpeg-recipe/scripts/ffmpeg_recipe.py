#!/usr/bin/env python3
"""ffmpeg-recipe — сборка готовых команд ffmpeg под типовые задачи (без запуска).

Задачи: scale, crop, concat, audio, thumbnail, watermark, subtitles, web-ready mp4, gif.

Использование:
    python3 ffmpeg_recipe.py --task scale --input in.mp4 --output out.mp4 --width 1080
    python3 ffmpeg_recipe.py --task web --input in.mp4 --output out.mp4
    python3 ffmpeg_recipe.py --list
    python3 ffmpeg_recipe.py --demo
    python3 ffmpeg_recipe.py --self-test
"""
from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

TASKS = {
    "scale": "Масштабировать по ширине (с сохранением пропорций)",
    "crop": "Обрезать по центру под заданный размер",
    "concat": "Склеить видео из папки (единый формат)",
    "audio": "Извлечь аудио в mp3",
    "thumbnail": "Снять кадр на указанной секунде",
    "watermark": "Наложить прозрачный логотип в угол",
    "subtitles": "Поджечь субтитры из SRT",
    "web": "Сжать под веб: H.264 + AAC, faststart",
    "reels": "Вертикальный ролик 1080x1920 из горизонтального",
    "gif": "Сделать GIF из короткого фрагмента",
    "trim": "Вырезать фрагмент по времени",
}


def build_command(task: str, args: dict) -> str:
    inp = args.get("input") or "input.mp4"
    out = args.get("output") or "output.mp4"
    cmd = ["ffmpeg", "-y"]
    if task == "concat":
        cmd += ["-f", "concat", "-safe", "0", "-i", args.get("list") or "list.txt",
                "-c", "copy", out]
    elif task == "audio":
        cmd += ["-i", inp, "-vn", "-acodec", "libmp3lame", "-b:a", args.get("bitrate", "192k"),
                out if out.endswith(".mp3") else out + ".mp3"]
    elif task == "thumbnail":
        cmd += ["-ss", str(args.get("at", "1")), "-i", inp, "-frames:v", "1",
                "-q:v", "2", out if out.endswith(".jpg") else out + ".jpg"]
    elif task == "watermark":
        cmd += ["-i", inp, "-i", args.get("logo", "logo.png"),
                "-filter_complex", "[0:v][1:v]overlay=W-w-20:H-h-20[out]",
                "-map", "[out]", "-c:a", "copy", out]
    elif task == "subtitles":
        cmd += ["-i", inp, "-vf", f"subtitles='{args.get('srt', 'subs.srt')}'",
                "-c:a", "copy", out]
    elif task == "web":
        cmd += ["-i", inp, "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                "-c:v", "libx264", "-preset", args.get("preset", "medium"), "-crf", "23",
                "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out]
    elif task == "reels":
        vf = ("scale=1080:1920:force_original_aspect_ratio=decrease,"
              "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black")
        cmd += ["-i", inp, "-vf", vf, "-c:v", "libx264", "-crf", "20",
                "-c:a", "aac", "-b:a", "128k", "-r", "30", out]
    elif task == "gif":
        cmd += ["-i", inp, "-t", str(args.get("seconds", "5")), "-vf",
                f"fps={args.get('fps', '12')},scale={args.get('width', '480')}:-1:flags=lanczos",
                "-loop", "0", out if out.endswith(".gif") else out + ".gif"]
    elif task == "trim":
        cmd += ["-ss", str(args.get("start", "0")), "-to", str(args.get("end", "10")),
                "-i", inp, "-c", "copy", out]
    elif task == "crop":
        cmd += ["-i", inp, "-vf", f"crop={args.get('width', '1080')}:"
                f"{args.get('height', '1920')}", "-c:a", "copy", out]
    else:  # scale
        cmd += ["-i", inp, "-vf", f"scale={args.get('width', '1080')}:-2",
                "-c:a", "copy", out]
    return " ".join(shlex.quote(part) for part in cmd)


def render(task: str, command: str, args: dict) -> str:
    return (f"Задача: {task} — {TASKS.get(task, '')}\n"
            f"Команда:\n{command}\n"
            f"Подсказка: запустите в папке с исходником; пути в команде — относительные.\n")


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    args = {"input": "in.mp4", "output": "out.mp4"}
    cmd = build_command("scale", {**args, "width": "1080"})
    check("scale содержит scale=", "scale=1080:-2" in cmd)
    check("scale начинается с ffmpeg", cmd.startswith("ffmpeg"))
    check("scale с -y", " -y" in cmd)

    web = build_command("web", args)
    check("web libx264", "libx264" in web)
    check("web faststart", "+faststart" in web)
    check("web crf", "-crf 23" in web)

    reels = build_command("reels", args)
    check("reels 1080x1920", "scale=1080:1920" in reels)
    check("reels pad", "pad=1080:1920" in reels)

    aud = build_command("audio", {"input": "in.mp4"})
    check("audio без видео", "-vn" in aud)
    check("audio mp3", ".mp3" in aud)

    thumb = build_command("thumbnail", {"input": "in.mp4", "at": "3"})
    check("thumbnail ss", "-ss 3" in thumb)
    check("thumbnail jpg", ".jpg" in thumb)

    wm = build_command("watermark", {"input": "in.mp4", "logo": "logo.png"})
    check("watermark overlay", "overlay=" in wm)
    check("watermark logo", "logo.png" in wm)

    subs = build_command("subtitles", {"input": "in.mp4", "srt": "s.srt"})
    check("subtitles filter", "subtitles=" in subs)

    cc = build_command("concat", {"list": "l.txt"})
    check("concat demuxer", "-f concat" in cc)
    check("concat safe 0", "-safe 0" in cc)

    gif = build_command("gif", {"input": "in.mp4"})
    check("gif fps", "fps=12" in gif)
    check("gif extension", gif.endswith(".gif"))

    trim = build_command("trim", {"input": "in.mp4", "start": "2", "end": "8"})
    check("trim to", "-to 8" in trim)

    crop = build_command("crop", {"input": "in.mp4", "width": "1080", "height": "1920"})
    check("crop filter", "crop=1080:1920" in crop)

    check("задачи описаны", len(TASKS) == 11)
    check("рендер", "Команда" in render("web", web, args))
    check("json сериализуется", json.dumps({"cmd": web}, ensure_ascii=False) is not None)
    check("путь с пробелом экранируется", "'" in build_command("scale",
          {"input": "my clip.mp4", "output": "out.mp4"}))

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="ffmpeg-recipe — готовые команды ffmpeg")
    ap.add_argument("--task", "-t", choices=sorted(TASKS), help="задача")
    ap.add_argument("--input", "-i", help="входной файл")
    ap.add_argument("--output", "-o", help="выходной файл")
    ap.add_argument("--width", help="ширина")
    ap.add_argument("--height", help="высота")
    ap.add_argument("--at", help="секунда для кадра")
    ap.add_argument("--start", help="начало фрагмента")
    ap.add_argument("--end", help="конец фрагмента")
    ap.add_argument("--logo", help="файл логотипа (png с прозрачностью)")
    ap.add_argument("--srt", help="файл субтитров")
    ap.add_argument("--list", help="файл со списком файлов для склейки")
    ap.add_argument("--seconds", help="длительность GIF")
    ap.add_argument("--fps", help="fps GIF")
    ap.add_argument("--preset", help="пресет x264")
    ap.add_argument("--bitrate", help="битрейт аудио")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        print(render("web", build_command("web", {"input": "clip.mp4", "output": "clip.web.mp4"}),
                    {"input": "clip.mp4"}))
        print()
        print(render("reels", build_command("reels", {"input": "clip.mp4",
                                                     "output": "clip.reels.mp4"}), {}))
        return 0

    if not args.task:
        print("Доступные задачи: " + ", ".join(sorted(TASKS)), file=sys.stderr)
        print("Укажите --task (см. --help)", file=sys.stderr)
        return 1
    payload = {k: v for k, v in vars(args).items() if v and k not in ("task", "json")}
    command = build_command(args.task, payload)
    if args.json:
        print(json.dumps({"task": args.task, "command": command}, ensure_ascii=False, indent=2))
    else:
        print(render(args.task, command, payload))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
