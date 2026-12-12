"""镜头化视频合成 v2：
- cards 段：4 张 section 图（蓝/绿/黄/红特写）+ xfade 0.4s 串联 + 单段配音
- 其他段：zoompan 升级为「推近 + 平移」镜头运动
- 烧录 ASS 字幕
"""
import json, subprocess, shutil
from pathlib import Path

ROOT = Path(r"C:/D/compet/intel/ming-doc-intel/examples/video")
AUDIO = ROOT / "audio"
SEG = ROOT / "segments"
SEG.mkdir(exist_ok=True)
# 注：跳过清理旧段，ffmpeg -y 会覆盖输出（沙箱安全策略）

timeline = json.loads((AUDIO / "timeline.json").read_text(encoding="utf-8"))

FFMPEG = shutil.which("ffmpeg")
if not FFMPEG:
    raise RuntimeError("ffmpeg not found")

# ============== 各段 zoompan 镜头运动方案 ==============
# z 推近 + 单一方向 pan，使画面有"镜头位移"感
SHOT_PAN = {
    # name: (zoom_expr, x_expr, y_expr)
    "title":   ("1+0.04*on/(N-1)", "0", "0"),                    # 纯推近
    "usage":   ("1.0+0.04*on/(N-1)", "iw*0.04*on/(N-1)", "0"),  # 推近 + 左→右
    "latency": ("1.0+0.04*on/(N-1)", "0", "ih*0.05*on/(N-1)"),  # 推近 + 上→下
    "outro":   ("1.0+0.04*on/(N-1)", "iw*0.04*(1-on/(N-1))", "0"),  # 推近 + 右→左
}


def build_pan_vf(name: str, nframes: int) -> str:
    """生成各段的 zoompan + drawtext 水印/段标 filter 字符串。"""
    z, x, y = SHOT_PAN[name]
    z = z.replace("N-1)", f"{nframes}-1)")
    x = x.replace("N-1)", f"{nframes}-1)") if "N-1)" in x else x
    y = y.replace("N-1)", f"{nframes}-1)") if "N-1)" in y else y
    # d=1 fps=30 = 每输入帧 1 输出帧，on 0..nframes-1 覆盖整段；-frames:v 精确截断
    return (f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s=1280x720:fps=30,"
            f"format=yuv420p,"
            f"drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':"
            f"text='ming-doc-intel':fontcolor=white@0.6:fontsize=22:x=40:y=40,"
            f"drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':"
            f"text='{{n}}':fontcolor=white@0.4:fontsize=22:x=1240:y=40")


def render_simple(name: str, frame: Path, audio: Path, out: Path, idx: int, dur: float):
    """渲染 title/usage/latency/outro 段（单图 + 配音 + zoompan 推近平移）。"""
    nframes = max(2, int(round(dur * 30)))
    vf = build_pan_vf(name, nframes)
    vf = vf.replace("{n}", str(idx + 1))
    cmd = [FFMPEG, "-y", "-loglevel", "error",
           "-framerate", "30", "-loop", "1", "-i", str(frame),
           "-i", str(audio),
           "-filter_complex", f"[0:v]{vf}[v]",
           "-map", "[v]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast",
           "-c:a", "aac", "-b:a", "128k",
           "-frames:v", str(nframes),
           str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  [{name}] FAIL"); print(r.stderr[:600]); raise SystemExit(1)
    return out.stat().st_size // 1024


def render_cards() -> list[Path]:
    """渲染 cards 段：4 张 section 图各自独立 ffmpeg 调用（每图 + 切分音频）。
    返回 4 个 mp4 路径，让 main loop 用 concat demuxer 拼成单文件。
    """
    cards = next(sc for sc in timeline if sc["id"] == "cards")
    audio = AUDIO / cards["file"]
    parts = [
        ("shot_blue.png",   4.83),
        ("shot_green.png",  3.21),
        ("shot_yellow.png", 2.99),
        ("shot_red.png",    4.60),
    ]
    out_paths = []
    cursor = 0.0
    for i, (fn, dur) in enumerate(parts):
        nframes = max(2, int(round(dur * 30)))
        zf = (f"zoompan=z='1.04':x='iw*0.05*on/{nframes-1}':y='0':"
              f"d=1:s=1280x720:fps=30,format=yuv420p")
        cmd = [FFMPEG, "-y", "-loglevel", "error",
               "-framerate", "30", "-loop", "1", "-i", str(ROOT / fn),
               "-i", str(audio), "-ss", f"{cursor:.3f}", "-t", f"{dur}",
               "-filter_complex", f"[0:v]{zf}[v]",
               "-map", "[v]", "-map", "1:a",
               "-c:v", "libx264", "-preset", "veryfast",
               "-c:a", "aac", "-b:a", "128k",
               "-frames:v", str(nframes),
               str(SEG / f"seg_03_{i}.mp4")]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"  [cards.{i}] FAIL"); print(r.stderr[:600]); raise SystemExit(1)
        kb = (SEG / f"seg_03_{i}.mp4").stat().st_size // 1024
        print(f"    子段{i} ({fn} {dur}s) -> {kb}KB")
        out_paths.append(SEG / f"seg_03_{i}.mp4")
        cursor += dur
    return out_paths


# ============== 主流程 ==============
print("=== 渲染各段 ===")
name_map = {"title": "01_title", "usage": "02_usage", "latency": "03_latency",
            "cards": "04_cards", "outro": "05_outro"}
simple_ids = ["title", "usage", "latency", "outro"]
out_files = []
for i, sc in enumerate(timeline):
    if sc["id"] in simple_ids:
        frame = ROOT / f"{name_map[sc['id']]}.png"
        audio = AUDIO / sc["file"]
        out = SEG / f"seg_{i:02d}.mp4"
        kb = render_simple(sc["id"], frame, audio, out, i, sc["dur"])
        print(f"  段{i+1} ({sc['id']}, {sc['dur']:.2f}s, 推近+平移) -> {kb}KB")
        out_files.append(out)
    else:
        # cards 段拆成 4 子段独立 ffmpeg 渲染，main loop 用 concat demuxer 拼
        cards_outs = render_cards()
        for p in cards_outs:
            out_files.append(p)
        print(f"  段4 (cards, 4图独立渲染+concat) -> {sum(p.stat().st_size for p in cards_outs)//1024}KB")

# concat
concat_list = ROOT / "concat_list.txt"
concat_list.write_text("\n".join(f"file '{p}'" for p in out_files), encoding="utf-8")
no_sub = ROOT / "ming-doc-intel_demo_no_sub.mp4"
print("\n=== concat ===")
subprocess.run([FFMPEG, "-y", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-c", "copy", str(no_sub)], check=True)
print("OK", no_sub.stat().st_size // 1024, "KB")

# 烧录 ASS
final = ROOT / "ming-doc-intel_demo.mp4"
ass = ROOT / "subtitles.ass"
srt_arg = str(ass).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
print("=== 烧录字幕 ===")
burn = [FFMPEG, "-y", "-loglevel", "error",
        "-i", str(no_sub),
        "-vf", f"subtitles='{srt_arg}'",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-c:a", "copy", str(final)]
r = subprocess.run(burn, capture_output=True, text=True)
if r.returncode != 0:
    print("FAIL"); print(r.stderr[:600]); raise SystemExit(1)
print(f"=== 成品 ===\n{final}  {final.stat().st_size//1024} KB  时长 {sum(s['dur'] for s in timeline):.2f}s")
