#!/usr/bin/env python3
"""CLI «Видео-студия»: разбор просьбы в ТЗ, сборка ролика, QC, самопроверка.

  video-studio tz     --request "сделай хорошее видео про ЖК" [--out tz.json]
  video-studio build  --tz tz.json --frames ./frames --out reel.mp4 [--music m.mp3]
  video-studio qc     --file reel.mp4 [--tz tz.json]
  video-studio check            # реальная сборка короткого тестового ролика + ffprobe-метрики
  video-studio demo             # показать пример: размытая просьба → ТЗ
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
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from video_core import dumps, probe_metrics, qc_verdict  # noqa: E402

VAGUE = "сделай хорошее видео, аккуратное и красивое, про наш ЖК у моря, цена от 5,9 млн ₽, 2-комнатная 54 м², 7 этаж"


def cmd_tz(args) -> int:
    import build_video_tz as bvt
    req = args.request
    if args.file:
        req = open(args.file, encoding="utf-8").read()
    if not req.strip():
        raise SystemExit("Пустой запрос")
    squeeze = bvt.try_squeeze(req)
    facts = bvt.extract_facts(squeeze["squeezed"])
    if not facts.get("numbers") and not facts.get("prices"):
        extra = bvt.extract_facts(req)
        for k, v in extra.items():
            if v and not facts.get(k):
                facts[k] = v
    from video_core import build_tz, estimate_savings, missing_info
    questions = missing_info(req, facts)
    tz = build_tz(req, facts=facts, duration=args.duration, fmt=args.format, cta=args.cta)
    tz["squeeze"] = {"source": squeeze["source"], **estimate_savings(req, squeeze["squeezed"])}
    tz["needs_questions"] = questions
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        open(args.out, "w", encoding="utf-8").write(dumps(tz))
    if args.markdown:
        from video_core import tz_to_markdown
        print(tz_to_markdown(tz))
    else:
        print(dumps(tz))
    return 0


def cmd_build(args) -> int:
    import make_reel
    tz = json.load(open(args.tz, encoding="utf-8"))
    work = os.path.join(os.path.dirname(os.path.abspath(args.out)) or ".", "_vs_work")
    badge = make_reel.make_badge(os.path.join(work, "badge.png"), args.badge_text)
    frames = make_reel.list_frames(args.frames)
    if not frames:
        raise SystemExit(f"В папке {args.frames} нет кадров")
    from video_core import parse_format
    w, h = parse_format(tz.get("format", "1080x1920"))
    fps = int(tz.get("fps", 30))
    clips = make_reel.build_clips(tz, frames, work, w, h, fps)
    merged = os.path.join(work, "merged.mp4")
    make_reel.xfade_chain(clips, merged, args.transition, fps)
    with_text = os.path.join(work, "with_text.mp4")
    make_reel.overlay_text_and_badge(merged, tz, with_text, badge, w, h)
    make_reel.add_audio(with_text, args.out, tz, args.music, args.voice)
    print(dumps({"ok": True, "output": os.path.abspath(args.out)}))
    return 0


def cmd_cover(args) -> int:
    """Превью-картинка (обложка) из готового ролика."""
    cmd = ["ffmpeg", "-y", "-ss", str(args.at), "-i", args.file, "-frames:v", "1",
           "-vf", "scale=1080:1920", args.out]
    from video_core import run
    code, txt = run(cmd, timeout=300)
    if code != 0:
        raise SystemExit("Не удалось сделать превью: " + txt[-300:])
    print(dumps({"ok": True, "cover": os.path.abspath(args.out), "at_sec": args.at}))
    return 0


def cmd_qc(args) -> int:
    tz = json.load(open(args.tz, encoding="utf-8")) if args.tz else None
    metrics = probe_metrics(args.file)
    report = qc_verdict(metrics, tz)
    print(dumps(report))
    return 0 if report["failed"] == 0 else 1


def _make_test_frames(folder: str, count: int = 4) -> None:
    """Сгенерировать тестовые кадры (цветной фон + шум + номер) без внешних сервисов.

    Шум нужен, чтобы кадры не считались статичными (freezedetect) при медленном зуме.
    """
    os.makedirs(folder, exist_ok=True)
    for i in range(count):
        color = ["0x14304a", "0x2a4a6b", "0x3d2f1e", "0x1f3a2e"][i % 4]
        out = os.path.join(folder, f"frame{i + 1:02d}.png")
        vf = (f"drawtext=text='{i + 1}':fontcolor=white:fontsize=180:x=(w-text_w)/2:y=(h-text_h)/2,"
              f"noise=alls=24:allf=t+u")
        proc = subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={color}:s=1080x1920:d=1",
             "-vf", vf, "-frames:v", "1", out], capture_output=True, text=True)
        if proc.returncode != 0:
            raise SystemExit("Не удалось сгенерировать тестовый кадр: " + (proc.stderr or "")[-300:])


def cmd_check(args) -> int:
    """Настоящая самопроверка: собрать короткий ролик (3–5 с) и проверить ffprobe-метрики."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("Нужны ffmpeg и ffprobe в PATH")
    tmp = tempfile.mkdtemp(prefix="video-studio-check-")
    try:
        frames = os.path.join(tmp, "frames")
        _make_test_frames(frames, 4)
        import make_reel
        tz = {
            "format": "1080x1920", "fps": 30, "duration_sec": 4,
            "scenes": [
                {"n": 1, "t_start": 0.0, "t_end": 1.5, "shot": "drone", "text_on_screen": "Хук: 5,9 млн ₽"},
                {"n": 2, "t_start": 1.5, "t_end": 2.6, "shot": "interior", "text_on_screen": ""},
                {"n": 3, "t_start": 2.6, "t_end": 3.4, "shot": "slide", "text_on_screen": "54 м²"},
                {"n": 4, "t_start": 3.4, "t_end": 4.0, "shot": "cta", "text_on_screen": "Напиши КУПИТЬ"},
            ],
            "music": {"lufs": -18}, "badge": {"style": "жёлтый круг S.T."},
            "cta": "Напиши КУПИТЬ",
            "qc": {"yavg_min": 20, "yavg_max": 235},
        }
        out = os.path.join(tmp, "check.mp4")
        badge = make_reel.make_badge(os.path.join(tmp, "badge.png"), "S.T.")
        clips = make_reel.build_clips(tz, make_reel.list_frames(frames), os.path.join(tmp, "work"),
                                      1080, 1920, 30)
        merged = os.path.join(tmp, "work", "merged.mp4")
        make_reel.xfade_chain(clips, merged, 0.4, 30)
        wt = os.path.join(tmp, "work", "with_text.mp4")
        make_reel.overlay_text_and_badge(merged, tz, wt, badge, 1080, 1920)
        make_reel.add_audio(wt, out, tz, None, None)

        metrics = probe_metrics(out)
        report = qc_verdict(metrics, tz)
        ok = (report["failed"] == 0 and 2.0 <= metrics["duration_sec"] <= 6.0
              and metrics["width"] == 1080 and metrics["height"] == 1920
              and metrics["has_audio"])
        # размытая просьба → ТЗ (показываем, что компрессор отрабатывает)
        import build_video_tz as bvt
        from video_core import build_tz, estimate_savings, missing_info
        sq = bvt.try_squeeze(VAGUE)
        facts = bvt.extract_facts(sq["squeezed"])
        for k, v in bvt.extract_facts(VAGUE).items():
            if v and not facts.get(k):
                facts[k] = v
        tz_vague = build_tz(VAGUE, facts=facts)
        tz_vague["squeeze"] = {"source": sq["source"], **estimate_savings(VAGUE, sq["squeezed"])}
        tz_vague["needs_questions"] = missing_info(VAGUE, facts)
        print(dumps({
            "check": "video-studio --check",
            "vague_request": VAGUE,
            "tz_from_vague": tz_vague,
            "built": {"output": out, "duration_sec": metrics["duration_sec"]},
            "ffprobe": {k: metrics[k] for k in ("width", "height", "fps", "codec", "duration_sec",
                                                "size_bytes", "has_audio", "yavg_mean", "frames_measured",
                                                "freeze_segments")},
            "qc": report,
            "result": "OK" if ok else "FAIL",
        }))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cmd_demo(args) -> int:
    print("=== Пример: размытая просьба → ТЗ ===")
    print(f"Просьба: «{VAGUE}»\n")
    import build_video_tz as bvt
    from video_core import build_tz, estimate_savings, missing_info, tz_to_markdown
    squeeze = bvt.try_squeeze(VAGUE)
    facts = bvt.extract_facts(squeeze["squeezed"])
    for k, v in bvt.extract_facts(VAGUE).items():
        if v and not facts.get(k):
            facts[k] = v
    tz = build_tz(VAGUE, facts=facts)
    tz["squeeze"] = {"source": squeeze["source"], **estimate_savings(VAGUE, squeeze["squeezed"])}
    tz["needs_questions"] = missing_info(VAGUE, facts)
    print(tz_to_markdown(tz))
    print("\nСжатие:", dumps(tz["squeeze"]))
    print("Уточнения:", dumps(tz["needs_questions"]))
    return 0


def main() -> int:
    if "--demo" in sys.argv:
        sys.argv = [a for a in sys.argv if a != "--demo"] + ["demo"]
    ap = argparse.ArgumentParser(prog="video-studio", description="Видео-студия: ролики из готовых материалов")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("tz", help="разобрать просьбу в ТЗ")
    p.add_argument("--request", default="")
    p.add_argument("--file", default=None)
    p.add_argument("--out", default=None)
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--duration", type=int, default=None)
    p.add_argument("--format", default=None)
    p.add_argument("--cta", default=None)
    p.set_defaults(func=cmd_tz)

    p = sub.add_parser("build", help="собрать ролик по ТЗ")
    p.add_argument("--tz", required=True)
    p.add_argument("--frames", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--music", default=None)
    p.add_argument("--voice", default=None)
    p.add_argument("--badge-text", default="S.T.")
    p.add_argument("--transition", type=float, default=0.5)
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("cover", help="превью-картинка из ролика")
    p.add_argument("--file", required=True)
    p.add_argument("--out", default="cover.png")
    p.add_argument("--at", type=float, default=1.0, help="секунда в ролике")
    p.set_defaults(func=cmd_cover)

    p = sub.add_parser("qc", help="проверить готовый ролик")
    p.add_argument("--file", required=True)
    p.add_argument("--tz", default=None)
    p.set_defaults(func=cmd_qc)

    p = sub.add_parser("check", help="самопроверка: собрать и измерить тестовый ролик")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("demo", help="пример размытой просьбы → ТЗ")
    p.set_defaults(func=cmd_demo)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
