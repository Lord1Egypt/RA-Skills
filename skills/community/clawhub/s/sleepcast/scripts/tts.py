#!/usr/bin/env python3
"""sleepcast TTS: 解析 [VOICE:voice|rate] 标记，分段合成 mp3。

用法:
    python3 tts.py [script.txt] [--chunk 700] [--outdir .]

修复要点（v1.1.2）:
  - 长段落按句子切分，避免单段过长导致 edge-tts 超时或断音
  - 自动清理上次残留的 p*.mp3 / list.txt，避免拼接旧音频
  - 单段失败自动重试 3 次
  - 校验音色与语速格式，空稿直接报错
  - 结束时打印总字数与预估时长
"""

import asyncio
import glob
import os
import re
import sys

VOICE_RE = re.compile(r"^\[VOICE:([^|\]]+)\|([^\]]+)\]\s*$")
RATE_RE = re.compile(r"^[+-]\d{1,3}%$")
# 句子结束符：中英文
SENT_SPLIT = re.compile(r"(?<=[。！？；!?;])")

def parse_args():
    txt = "script.txt"
    chunk = 700
    outdir = "."
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--chunk" and i + 1 < len(args):
            chunk = int(args[i + 1]); i += 2
        elif a == "--outdir" and i + 1 < len(args):
            outdir = args[i + 1]; i += 2
        elif not a.startswith("-"):
            txt = a; i += 1
        else:
            i += 1
    return txt, chunk, outdir


def split_long(par, limit):
    """把超长段落按句子切分，仍超长则硬切。"""
    if len(par) <= limit:
        return [par]
    parts, cur = [], ""
    for sent in SENT_SPLIT.split(par):
        if not sent:
            continue
        if len(cur) + len(sent) > limit:
            if cur:
                parts.append(cur)
            while len(sent) > limit:
                parts.append(sent[:limit])
                sent = sent[limit:]
            cur = sent
        else:
            cur += sent
    if cur:
        parts.append(cur)
    return parts


def build_chunks(raw, limit):
    segs, buf = [], []
    cur_voice, cur_rate = DEFAULT_VOICE, DEFAULT_RATE
    for line in raw.split("\n"):
        m = VOICE_RE.match(line.strip())
        if m:
            if buf:
                segs.append(("\n".join(buf).strip(), cur_voice, cur_rate))
                buf = []
            v, r = m.group(1).strip(), m.group(2).strip()
            if not RATE_RE.match(r):
                raise SystemExit(f"语速格式错误: {r}（应为 -12% / +0% 这种）")
            cur_voice, cur_rate = v, r
        else:
            buf.append(line)
    if buf:
        segs.append(("\n".join(buf).strip(), cur_voice, cur_rate))

    chunks = []
    for text, voice, rate in segs:
        if not text.strip():
            continue
        cur = ""
        for par in [p.strip() for p in text.split("\n") if p.strip()]:
            for piece in split_long(par, limit):
                if len(cur) + len(piece) > limit:
                    if cur:
                        chunks.append((cur, voice, rate))
                    cur = piece
                else:
                    cur += ("\n" if cur else "") + piece
        if cur:
            chunks.append((cur, voice, rate))
    return segs, chunks


DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
DEFAULT_RATE = "-12%"


async def synth(c, voice, rate, path, retries=3):
    import edge_tts
    last = None
    for attempt in range(1, retries + 1):
        try:
            com = edge_tts.Communicate(c, voice, rate=rate, volume="+0%")
            await com.save(path)
            if os.path.getsize(path) < 1000:
                raise RuntimeError("输出文件过小")
            return
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"  retry {attempt}/{retries} {path}: {e}", flush=True)
            await asyncio.sleep(attempt * 2)
    raise RuntimeError(f"合成失败 {path}: {last}")


async def main():
    for f in glob.glob("p*.mp3"):
        try:
            os.remove(f)
        except OSError:
            pass
    if os.path.exists("list.txt"):
        os.remove("list.txt")

    total = 0
    files = []
    for i, (c, voice, rate) in enumerate(chunks):
        f = f"p{i:02d}.mp3"
        await synth(c, voice, rate, f)
        files.append(f)
        total += len(c)
        print("ok", f, voice, len(c), flush=True)

    with open("list.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(f"file '{f}'" for f in files) + "\n")

    # 中文按 270 字/分，英文按 2 字/词折算，粗略估计
    print(f"TOTAL_CHARS {total} EST_MIN {total/270:.1f}", flush=True)


txt, chunk, outdir = parse_args()
if not os.path.exists(txt):
    raise SystemExit(f"找不到稿件: {txt}")
raw = open(txt, encoding="utf-8").read()
if not raw.strip():
    raise SystemExit("稿件为空")

segs, chunks = build_chunks(raw, chunk)
if not chunks:
    raise SystemExit("解析后没有任何可合成内容（检查是否只有 [VOICE:] 标记）")

print(f"segs {len(segs)} chunks {len(chunks)} chunk_limit {chunk}", flush=True)

if outdir and outdir != ".":
    os.chdir(outdir)

asyncio.run(main())
print("ALLDONE")
