r"""从 timeline.json 生成 ASS 字幕（逐句出现 + 智能断行 + 关键词着色 + 淡入淡出）。

优化点（相对 srt 整段一屏 3 行）：
1. 每段按句读（。！？；）切成句子，按字符数比例分配该段时长 → 字幕跟随配音逐句跳现
2. 每句内部按标点断成 <=2 行（反斜杠 N 硬换行），不硬切词
3. 关键词着色：latency 段数字/倍数 → 黄；cards 段四色词 → 各自颜色；title/outro 关键词 → 青/绿
4. fad 淡入淡出 + Fontsize 34（原来 20 太小）+ 圆润排版
"""
import json, re
from pathlib import Path

ROOT = Path(r"C:/D/compet/intel/ming-doc-intel/examples/video")
AUDIO = ROOT / "audio"
timeline = json.loads((AUDIO / "timeline.json").read_text(encoding="utf-8"))

# ---------- ASS 颜色（BGR，&HBBGGRR） ----------
CLR_YELLOW = "&H5FD7FF"   # #FFD75F
CLR_CYAN   = "&HFFFF8A"   # #8AFFFF
CLR_GREEN  = "&H2AB400"   # #00B42A
CLR_BLUE   = "&HFF6F1E"   # #1E6FFF
CLR_RED    = "&H3F3FF5"   # #F53F3F
CLR_WHITE  = "&HFFFFFF"

# 每段的着色规则：id -> [(关键词, 颜色)]
HIGHLIGHTS = {
    "latency": [
        ("零点一七五", CLR_YELLOW), ("十四个", CLR_YELLOW), ("三十八倍", CLR_YELLOW),
        ("OpenVINO", CLR_CYAN), ("Qwen 3", CLR_CYAN),
    ],
    "cards": [
        ("蓝色", CLR_BLUE), ("绿色", CLR_GREEN), ("黄色", CLR_YELLOW), ("红色", CLR_RED),
    ],
    "title": [("ming-doc-intel", CLR_CYAN), ("四色", CLR_YELLOW)],
    "outro": [("数据不出机", CLR_GREEN), ("魔搭社区", CLR_CYAN)],
    "usage": [("client.py", CLR_GREEN), ("八个内部模块", CLR_CYAN)],
}

MAX_LINE = 15  # 每行最多汉字数


def smart_split(text: str, max_len: int = 22) -> list[str]:
    """智能断句：先大标点（。！？；），再对长句按小标点（，、：）细分。"""
    # 第一层：大标点切分
    parts = re.split(r"([。！？；])", text)
    sents = []
    for i in range(0, len(parts), 2):
        s = parts[i] + (parts[i + 1] if i + 1 < len(parts) else "")
        if s.strip():
            sents.append(s)
    # 第二层：长句按小标点再切
    out = []
    small = r"([，、：；])"
    for s in sents:
        s = s.strip()
        if len(s) <= max_len:
            out.append(s)
            continue
        sub = re.split(small, s)
        cur = ""
        for j in range(0, len(sub), 2):
            cur += sub[j] + (sub[j + 1] if j + 1 < len(sub) else "")
            if len(cur) >= max_len or j + 2 >= len(sub):
                if cur.strip():
                    out.append(cur.strip())
                cur = ""
    return out or sents


def wrap_line(line: str) -> str:
    """把一句按标点断成 ≤2 行，标点留在行末（中文排版规范），不把标点甩到行首。"""
    if len(line) <= MAX_LINE:
        return line
    # 找逗号/顿号/冒号/空格等可断点（标点之后断行）
    cuts = [m.start() for m in re.finditer(r"[，、：: ]", line)]
    best = None
    for c in cuts:
        if MAX_LINE * 0.4 <= c <= MAX_LINE:
            best = c  # 取最接近 MAX_LINE 的可断点
    if best is None:
        # 没有合适标点，按字硬切（避免无限长行）
        best = MAX_LINE
    else:
        best += 1  # 标点包含在前行末尾，下一行不以标点开头
    if best >= len(line):
        return line
    return line[:best] + r"\N" + line[best:]


def colorize(line: str, rules) -> str:
    """把关键词包上 ASS 行内颜色覆盖标记（花括号包围的 c 命令）。"""
    if not rules:
        return line
    # 先保护 \N
    line = line.replace(r"\N", "\x00")
    for kw, clr in rules:
        line = re.sub(re.escape(kw), rf"{{\\c{clr}}}\g<0>{{\\c{CLR_WHITE}}}", line)
    return line.replace("\x00", r"\N")


def fmt_ts(t: float) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def main():
    events = []
    for sc in timeline:
        start, end = sc["start"], sc["end"]
        dur = end - start
        rules = HIGHLIGHTS.get(sc["id"], [])
        sents = smart_split(sc["text"])
        total_len = sum(len(s) for s in sents)
        t = start
        for s in sents:
            seg = max(dur * len(s) / total_len, 1.2)
            s2 = colorize(wrap_line(s), rules)
            # \fad(140,140) 淡入淡出；逐句显示
            events.append(
                f"Dialogue: 0,{fmt_ts(t)},{fmt_ts(t+seg)},Default,,0,0,0,,"
                f"{{\\fad(140,140)}}{s2}"
            )
            t += seg
        # 对齐尾部（累积误差修正）
        if t < end - 0.1:
            events.append(f"Dialogue: 0,{fmt_ts(t)},{fmt_ts(end)},Default,,0,0,0,,{{\\fad(140,140)}}")
    # 按开始时间排序
    events.sort(key=lambda e: e.split(",")[1])

    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Microsoft YaHei,34,&H00FFFFFF,&H000000FF,&H001A1A1A,&H80000000,-1,0,0,0,100,100,0,0,1,2.5,1.2,2,60,60,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{chr(10).join(events)}
"""
    out = ROOT / "subtitles.ass"
    out.write_text(ass, encoding="utf-8")
    print("ASS 已生成:", out)
    print("字幕事件数:", len(events))
    print("\n--- 预览（前 12 条）---")
    for e in events[:12]:
        print(" ", e.split(",", 9)[-1])


if __name__ == "__main__":
    main()
