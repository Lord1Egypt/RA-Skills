"""edge-tts 分场景配音 + 测时长 + 输出累加时间轴（复用初三高一管线）。"""
import asyncio, os, subprocess, json
from pathlib import Path
import yaml

ROOT = Path(r"C:/D/compet/intel/ming-doc-intel/examples/video")
YAML = ROOT / "voiceover.yaml"
OUT = ROOT / "audio"
OUT.mkdir(exist_ok=True)
VOICE = "zh-CN-XiaoxiaoNeural"


async def gen_one(text, out):
    cmd = ["edge-tts", "--voice", VOICE, "--text", text, "--write-media", out]
    p = await asyncio.create_subprocess_exec(*cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rc = await p.wait()
    return rc == 0


def dur(mp3):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(mp3)],
        capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


async def main():
    data = yaml.safe_load(YAML.read_text(encoding="utf-8"))
    scenes = data["scenes"]
    timeline = []
    cursor = 0.0
    for i, s in enumerate(scenes):
        mp3 = OUT / f"scene_{i:02d}.mp3"
        ok = await gen_one(s["text"], str(mp3))
        if not ok:
            print(f"FAILED {s['id']}")
            continue
        d = dur(mp3)
        timeline.append({"id": s["id"], "file": f"scene_{i:02d}.mp3", "text": s["text"],
                        "start": round(cursor, 2), "end": round(cursor + d, 2), "dur": round(d, 2)})
        cursor += d
        print(f"  {s['id']}: {d:.2f}s  (cumulative {cursor:.2f}s)")

    (OUT / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n总时长 {cursor:.2f}s  →  {OUT / 'timeline.json'}")


if __name__ == "__main__":
    asyncio.run(main())
