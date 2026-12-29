#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""答辩 PPT 大纲预算与一致性离线核查器（纯标准库，无需联网、不生成 PPT 文件）。

输入：Markdown 幻灯片大纲（支持「每页一行表格」或「## 第 N 页 / ## Slide N」分节块两种写法）。
检查项：
  1. 时间预算：每页时长是否齐全、总时长是否超过答辩时限（--minutes）、是否预留缓冲（--buffer-seconds）
  2. 测试与演示占比：测试/演示页时间合计占总分配时间的比例是否达到下限（--min-demo-share，默认 35%）
  3. 页面密度：每页要点条数（--max-bullets）与字数/词数（--max-chars / --max-words）超限提示
  4. 论文指标对照（可选 --thesis）：幻灯片上的物理量数值与单位在论文中是否出现（未出现给 WARN 提示人工核对）

退出码约定（与文档一致）：
  0  运行完成且无 FAIL（默认模式下 WARN 不导致退出 1）
  1  运行完成但存在 FAIL（或指定 --strict 且存在 WARN）
  2  输入/用法错误（文件不存在、编码错误、解析不到幻灯片页）；不抛 traceback
"""
import argparse
import io
import csv
import json
import os
import re
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

DEFAULT_LANG = "en"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEMO_FILE = os.path.join(SCRIPT_DIR, "..", "examples", "demo_deck_outline.md")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

MSG = {
    "zh": {
        "title": "答辩 PPT 大纲离线核查报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "file": "大纲文件",
        "slides": "识别页数",
        "alloc": "分配总时长",
        "limit": "答辩时限",
        "share": "测试+演示占比",
        "time_sum": "时间分配",
        "density": "单页密度与论文指标",
        "code": {
            "SLIDE_NO_TIME": "存在未标注时长的页面，无法核算总时长",
            "TIME_OVERFLOW": "总分配时间超出答辩时限",
            "TIME_TIGHT": "时间余量不足设定缓冲",
            "TIME_OK": "总时长合规且缓冲充足",
            "SHARE_LOW": "测试+演示时间占比低于下限",
            "SHARE_SKIP": "已指定 --no-demo（纯讲解无现场演示），跳过现场演示占比硬判",
            "SHARE_OK": "测试+演示占比达标",
            "SLIDE_BULLETS": "单页要点数超上限",
            "SLIDE_TEXT": "单页字数偏多（少字多图参考线）",
            "SLIDE_WORDS": "单页词数偏多",
            "THESIS_NUM_DIFF": "幻灯片上的物理量数值在论文中未出现相同值",
            "DENSITY_OK": "各页要点与字数均在设定阈值内",
            "BASELINE_MISSING": "Must 基线指标未在{scope}中出现对应数值：{id}（建议放入测试页或 Backup 参数页，关键词：{kws}）",
            "BASELINE_NO_VALUE": "基线关键词已出现但邻近未匹配到同单位数值：{id}（关键词 {kws}）",
            "BASELINE_NO_KEYWORD": "基线条目缺少可用关键词（Requirement 较长时请在矩阵 Keywords/关键词 列填写）：{id}",
            "BASELINE_TARGET_MISS": "幻灯片指标数值未达到追溯基线目标：{id}（目标 {target}，页上数值 {vals}）",
            "BASELINE_DRIFT": "幻灯片数值与追溯矩阵实测值不一致：{id}（追溯实测 {mval}，页上数值 {vals}）",
            "BASELINE_SUMMARY": "基线接力核查完成：共 {total} 项可量化指标，幻灯片定位到数值 {checked} 项，Must 漏项 {missing} 项",
            "THESIS_INFO": "论文数值对照概况",
            "DECK_SPEC_CONFLICT": "跨页同一指标数值不一致",
            "SLIDE_LONG_LINE": "单行要点过长（建议拆行）",
            "BACKUP_SLIDES": "已识别备查页（未标时长时不误报缺时长，豁免正文密度判；已显式标时长的页仍计入总时长，数值一致性仍核对）",
        },
        "err_missing": "找不到文件：{p}",
        "err_ext": "不支持的格式：{p}（大纲支持 .md/.txt，--thesis 额外支持 .docx）",
        "err_pdf_hint": "提示：.pdf 请先另存为 .docx 或导出为 .md/.txt 再运行。",
        "err_docx": "无法解析 docx 文件：{p}",
        "err_encoding": "文本编码无法识别（请另存为 UTF-8）：{p}",
        "err_no_slides": "未从文件中解析到任何幻灯片页（表格需首列为页码且含时长列，或用「## Slide 1: 标题」分节）：{p}",
        "err_generic": "处理失败：{e}",
        "fix_example": "修正示例：python scripts/deck_check.py --demo",
        "sec_unit": "秒",
    },
    "en": {
        "title": "Defense Deck Outline Offline Check Report",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "file": "Outline file",
        "slides": "Slides parsed",
        "alloc": "Allocated total",
        "limit": "Time limit",
        "share": "Testing + demo share",
        "time_sum": "Time budget",
        "density": "Per-slide density and thesis figures",
        "code": {
            "SLIDE_NO_TIME": "Slide(s) missing a time allocation",
            "TIME_OVERFLOW": "Allocated total exceeds the defense time limit",
            "TIME_TIGHT": "Remaining buffer is below the required margin",
            "TIME_OK": "Total time fits the limit with sufficient buffer",
            "SHARE_LOW": "Testing + demo share is below the minimum",
            "SHARE_SKIP": "--no-demo specified (talk-only defense); live-demo share rule skipped",
            "SHARE_OK": "Testing + demo share meets the minimum",
            "SLIDE_BULLETS": "Slide bullet count exceeds the maximum",
            "SLIDE_TEXT": "Slide text exceeds the character guideline",
            "SLIDE_WORDS": "Slide word count exceeds the guideline",
            "THESIS_NUM_DIFF": "Physical quantity value on slides was not found in the thesis",
            "DENSITY_OK": "All slides are within bullet and text thresholds",
            "BASELINE_MISSING": "Must baseline metric missing numeric value in {scope}: {id} (add to a test or Backup slide; keywords: {kws})",
            "BASELINE_NO_VALUE": "Baseline keyword found on slides but no matching-unit number nearby: {id} (keywords {kws})",
            "BASELINE_NO_KEYWORD": "Baseline item has no usable keyword (fill Keywords column for long requirements): {id}",
            "BASELINE_TARGET_MISS": "Slide value misses traceability baseline target: {id} (target {target}, slide value(s) {vals})",
            "BASELINE_DRIFT": "Slide value differs from trace matrix measured value: {id} (trace measured {mval}, slide value(s) {vals})",
            "BASELINE_SUMMARY": "Baseline cross-check done: {total} numeric baseline items, {checked} found on slides, {missing} Must missing",
            "THESIS_INFO": "Thesis figure cross-check summary",
            "DECK_SPEC_CONFLICT": "Same metric has different values across slides",
            "SLIDE_LONG_LINE": "Single bullet line too long (split into shorter lines)",
            "BACKUP_SLIDES": "Backup slides detected (no missing-time FAIL when untimed, talk density skipped; slides with explicit time still count toward total time, numeric consistency still checked)",
        },
        "err_missing": "File not found: {p}",
        "err_ext": "Unsupported format: {p} (outline: .md/.txt; --thesis also accepts .docx)",
        "err_pdf_hint": "Hint: save .pdf as .docx or export to .md/.txt and retry.",
        "err_docx": "Cannot parse docx file: {p}",
        "err_encoding": "Unrecognized text encoding (please save as UTF-8): {p}",
        "err_no_slides": "No slides parsed (use a table with slide number + time columns, or '## Slide 1: Title' sections): {p}",
        "err_generic": "Processing failed: {e}",
        "fix_example": "Try: python scripts/deck_check.py --demo --lang en",
        "sec_unit": "s",
    },
}


def disp_path(p):
    """显示用路径：包内文件显示相对路径，避免输出本机绝对路径。"""
    ap = os.path.abspath(p)
    try:
        rel = os.path.relpath(ap)
        if not rel.startswith(".."):
            return rel.replace("\\", "/")
    except ValueError:
        pass
    return os.path.basename(p)


class DeckError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


@dataclass
class Slide:
    no: int
    title: str
    seconds: object  # int/float or None
    time_raw: str
    body: str
    bullets: int
    is_test_demo: bool = False
    raw_items: list = field(default_factory=list)
    untimed: bool = False


TIME_TOKEN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(min|分钟|分)(?:\s*(\d+)\s*(s|秒))?|(\d+(?:\.\d+)?)\s*(s|秒)|(\d{1,2}):(\d{2})",
    re.I,
)


def parse_seconds(text):
    """从时间字符串解析秒数；不支持「2026」这类无单位年份。返回 float 或 None。"""
    if not text:
        return None
    s = str(text).strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:min|分钟|分)(?:\s*(\d+)\s*(?:s|秒))?", s, re.I)
    if m:
        return float(m.group(1)) * 60 + (float(m.group(2)) if m.group(2) else 0.0)
    m = re.search(r"\b(\d{1,2}):(\d{2})\b", s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:s\b|秒)", s, re.I)
    if m:
        return float(m.group(1))
    # 无单位纯数字不当作时长（避免把年份 2026 或页码当秒数）
    return None


DUR_ONLY_RX = re.compile(
    r"^\s*(?:\d+(?:\.\d+)?\s*(?:min|分钟|分)(?:\s*\d+\s*(?:s|秒))?|\d+(?:\.\d+)?\s*(?:s|秒)|\d{1,2}:\d{2})\s*$",
    re.I,
)


def parse_seconds_strict(text):
    """只解析「纯时长」字符串（如 45s、2min、1:30）；正文句里夹带 2s 不当时长。"""
    if text is None:
        return None
    s = str(text).strip().strip("*").strip()
    if not DUR_ONLY_RX.match(s):
        return None
    return parse_seconds(s)


def fmt_dur(sec, lang):
    sec = int(round(sec))
    if lang == "zh":
        return f"{sec // 60}分{sec % 60:02d}秒（{sec}s）" if sec >= 60 else f"{sec}s"
    return f"{sec // 60}m{sec % 60:02d}s" if sec >= 60 else f"{sec}s"


def _read_docx_paras(path):
    try:
        zf = zipfile.ZipFile(path)
    except Exception:
        raise DeckError("docx", path)
    with zf:
        if "word/document.xml" not in zf.namelist():
            raise DeckError("docx", path)
        try:
            root = ET.fromstring(zf.read("word/document.xml"))
        except ET.ParseError:
            raise DeckError("docx", path)
    paras = []
    for p in root.iter(W + "p"):
        txt = "".join(t.text or "" for t in p.iter(W + "t")).strip()
        if txt:
            paras.append(txt)
    return paras


def read_lines(path, allow_docx=False):
    if not os.path.isfile(path):
        raise DeckError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx" and allow_docx:
        return _read_docx_paras(path)
    if ext not in (".md", ".markdown", ".txt"):
        raise DeckError("ext", path)
    with open(path, "rb") as f:
        data = f.read()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(enc).splitlines()
        except UnicodeDecodeError:
            continue
    raise DeckError("encoding", path)


SLIDE_HEAD_RX = re.compile(
    r"^#{1,4}\s*(?:(?:第\s*(\d{1,2})\s*[页张])|(?:Slide\s+(\d{1,2})\b)|(?:\b(\d{1,2})[.、\s]\s*\S.*))\s*[:：\-—]?\s*(.*)$",
    re.I,
)
BULLET_RX = re.compile(r"^\s*(?:[-*+]|\d+[.、)])\s+(\S.*)$")


TIME_LABEL_RX = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:\*\*)?(?:时间|时长|分配时间|Time|Duration)(?:\*\*)?\s*[:：]\s*(.+)$",
    re.I,
)


def parse_slides(lines, lang):
    slides = []
    # 1) 表格模式（表头定位时长列；无表头时长列时只认纯时长单元格，绝不从长正文里抢时长）
    pipe_rows = []
    for ln in lines:
        s = ln.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        if re.match(r"^\|[\s:\-|]+\|$", s):
            continue
        pipe_rows.append([c.strip() for c in s.strip("|").split("|")])
    data_rows = [c for c in pipe_rows if c and re.match(r"^\d{1,2}$", c[0])]
    if data_rows:
        time_idx = None
        title_idx = None
        if pipe_rows and pipe_rows[0] is not data_rows[0]:
            headers = pipe_rows[0]
            for i, h in enumerate(headers):
                if time_idx is None and re.search(r"(时长|分配时间|时间|duration|\btime\b)", h, re.I):
                    time_idx = i
                if title_idx is None and re.search(r"(标题|题目|title)", h, re.I):
                    title_idx = i
        for cells in data_rows:
            no = int(cells[0])
            sec = None
            time_raw = ""
            if time_idx is not None and time_idx != 0:
                tcell = cells[time_idx] if time_idx < len(cells) else ""
                time_raw = tcell
                sec = parse_seconds_strict(tcell)
                rest = [c for j, c in enumerate(cells[1:], 1) if j != time_idx]
            else:
                rest = []
                for c in cells[1:]:
                    ts = parse_seconds_strict(c)
                    if ts is not None and sec is None:
                        sec, time_raw = ts, c
                    else:
                        rest.append(c)
            if title_idx is not None and title_idx > 0 and title_idx != time_idx and title_idx - 1 < len(rest):
                # 显式标题列提到首位，其余非时长列按原顺序保留
                ti_in_rest = 0
                cnt = -1
                for j in range(1, len(cells)):
                    if j == time_idx:
                        continue
                    cnt += 1
                    if j == title_idx:
                        ti_in_rest = cnt
                        break
                if 0 <= ti_in_rest < len(rest):
                    rest = [rest[ti_in_rest]] + [c for k, c in enumerate(rest) if k != ti_in_rest]
            longest = max(rest, key=len) if rest else ""
            if "<br>" in longest:
                raw_items = [x.strip() for x in longest.split("<br>") if x.strip()]
                bullets = len(raw_items)
            else:
                raw_items = [c for c in rest[1:] if c] or ([longest] if longest else [])
                bullets = 0
            slides.append(Slide(no, rest[0] if rest else "", sec, time_raw, " ".join(rest), bullets, False, raw_items))
        return _mark_td(slides, lang)

    # 2) 分节块模式（忽略非 Slide 的普通二级标题；只有带时间标签或整行纯时长才记为时长）
    cur = None
    for ln in lines:
        s = ln.rstrip()
        m = SLIDE_HEAD_RX.match(s.strip()) if s.strip().startswith("#") else None
        is_major_other = bool(re.match(r"^##\s+(?!#)", s.strip())) and not m
        if m:
            no = int(m.group(1) or m.group(2) or m.group(3))
            title = m.group(4).strip() if m.lastindex >= 4 else ""
            if not title:
                title = re.sub(r"^#+\s*", "", s.strip())
            cur = Slide(no, title, None, "", "", 0)
            slides.append(cur)
            continue
        if is_major_other:
            cur = None
            continue
        if cur is not None:
            tsec = None
            ml = TIME_LABEL_RX.match(s)
            if ml:
                tsec = parse_seconds(ml.group(1))
            else:
                tsec = parse_seconds_strict(s)
            if tsec is not None and cur.seconds is None:
                cur.seconds = tsec
                cur.time_raw = s.strip()
                continue
            b = BULLET_RX.match(s)
            if b:
                cur.bullets += 1
                item_txt = b.group(1).strip()
                cur.body += (" " if cur.body else "") + item_txt
                cur.raw_items.append(item_txt)
            elif s.strip() and not s.strip().startswith("#") and not s.strip().startswith("|"):
                clean = s.strip()
                if not re.match(r"^(配图|建议配图|图片|Visual|Figure)\s*[:：]", clean, re.I):
                    cur.body += (" " if cur.body else "") + clean
                    cur.raw_items.append(clean)
    return _mark_td(slides, lang)


BACKUP_TITLE_RX = re.compile(
    r"^\s*(?:\d+[.、]\s*)?(?:致谢|谢谢|感谢聆听|感谢观看|感谢各位|恳请批评|备用页|备查页|备查|附录|q\s*&\s*a\b|questions?\b|thank\s+you\b|thanks\b|backup\b|appendix\b)",
    re.I,
)


def _mark_td(slides, lang):
    td_rx = re.compile(r"(测试|演示|实测|试验|实验数据|test|demo|experiment|verification|results)", re.I)
    toc_rx = re.compile(r"^(目录|大纲|contents?|agenda|outline)\s*$", re.I)
    for s in slides:
        # 目录页虽列出「测试与演示」字样，本身不计入测试/演示时长
        s.is_test_demo = (not toc_rx.match(s.title.strip())) and bool(td_rx.search(s.title + " " + s.body[:40]))
        s.untimed = bool(BACKUP_TITLE_RX.search(s.title.strip()))
    return slides


THESIS_VAL_RX = re.compile(
    r"(±\s*)?(\d+(?:\.\d+)?)\s*(℃|°C|mV|mA|kHz|MHz|Hz|cm|mm|mW|%|V|A|W)"
)
SLIDE_VAL_RX = THESIS_VAL_RX


def _norm_unit(u):
    return "℃" if u in ("°C", "℃") else u


DECK_METRICS = [
    ("accuracy", "准确率/精度", "accuracy", re.compile(r"识别准确率|准确率|精度|accuracy", re.I)),
    ("error", "误差", "error", re.compile(r"误差|error", re.I)),
    ("response", "响应时间", "response time", re.compile(r"响应时间|response\s+time", re.I)),
    ("sample", "采样率", "sampling rate", re.compile(r"采样率|采样频率|sampling\s+rate", re.I)),
    ("comm", "通信距离", "communication range", re.compile(r"(?:通信|传输)距离|communication\s+range", re.I)),
]
DECK_VAL_RX = re.compile(r"(±\s*)?(\d+(?:\.\d+)?)\s*(℃|°C|mV|mA|kHz|MHz|Hz|cm|mm|mW|%|V|A|W|ms|min|s|h)(?![A-Za-z])")


def check_slides(slides, args, lang, thesis_values=None):
    C = MSG[lang]["code"]
    iss = []

    def add(level, code, msg):
        iss.append({"level": level, "code": code, "msg": msg})

    # 测试+演示显式指定优先
    explicit = set()
    if args.test_demo_slides.strip():
        try:
            explicit = {int(x) for x in args.test_demo_slides.split(",") if x.strip()}
        except ValueError:
            raise DeckError("bad_td", args.test_demo_slides)
        for s in slides:
            s.is_test_demo = s.no in explicit

    backup_explicit = set()
    if getattr(args, "backup_slides", "").strip():
        try:
            backup_explicit = {int(x) for x in args.backup_slides.split(",") if x.strip()}
        except ValueError:
            raise DeckError("generic", "backup-slides must be integers: " + args.backup_slides)
        if any(n <= 0 for n in backup_explicit):
            raise DeckError("generic", "backup-slides must be positive page numbers: " + args.backup_slides)
    for s in slides:
        if s.no in backup_explicit:
            s.untimed = True

    # 1) 时间预算
    no_time = [s.no for s in slides if s.seconds is None and not s.untimed]
    total_alloc = sum(s.seconds for s in slides if s.seconds is not None)
    untimed_nos = [s.no for s in slides if s.untimed]
    if untimed_nos:
        add("INFO", "BACKUP_SLIDES", C["BACKUP_SLIDES"] + ("：" if lang == "zh" else ": ") + str(untimed_nos))
    limit_sec = args.minutes * 60.0
    if no_time:
        add("FAIL", "SLIDE_NO_TIME", f"{C['SLIDE_NO_TIME']}：{no_time}")
    if total_alloc > limit_sec:
        over = total_alloc - limit_sec
        tail = f"（超出 {int(round(over))}s）" if lang == "zh" else f" (over by {int(round(over))}s)"
        add("FAIL", "TIME_OVERFLOW", f"{C['TIME_OVERFLOW']}{'：' if lang == 'zh' else ': '}{fmt_dur(total_alloc, lang)} > {fmt_dur(limit_sec, lang)}{tail}")
    elif total_alloc > limit_sec - args.buffer_seconds:
        msg_t = (f"{C['TIME_TIGHT']}：{fmt_dur(total_alloc, lang)}，距上限仅余 {int(round(limit_sec - total_alloc))}s（要求 ≥{args.buffer_seconds}s）" if lang == "zh"
                 else f"{C['TIME_TIGHT']}: {fmt_dur(total_alloc, lang)} leaves only {int(round(limit_sec - total_alloc))}s (required >= {args.buffer_seconds}s)")
        add("WARN", "TIME_TIGHT", msg_t)
    elif not no_time:
        tail = f"（余量 {int(round(limit_sec - total_alloc))}s）" if lang == "zh" else f" ({int(round(limit_sec - total_alloc))}s buffer)"
        add("INFO", "TIME_OK", f"{C['TIME_OK']}{'：' if lang == 'zh' else ': '}{fmt_dur(total_alloc, lang)} / {fmt_dur(limit_sec, lang)}{tail}")

    # 2) 测试+演示占比
    td_sec = sum(s.seconds for s in slides if s.is_test_demo and s.seconds is not None and not s.untimed)
    share = (td_sec / total_alloc * 100.0) if total_alloc > 0 else 0.0
    if args.no_demo:
        tail = f"（当前测试+演示分配 {fmt_dur(td_sec, lang)}）" if lang == "zh" else f" (current testing+demo allocation {fmt_dur(td_sec, lang)})"
        add("INFO", "SHARE_SKIP", f"{C['SHARE_SKIP']}{tail}")
    elif share < args.min_demo_share:
        tail = f"（测试+演示 {fmt_dur(td_sec, lang)} / 总分配 {fmt_dur(total_alloc, lang)}）" if lang == "zh" else f" (testing+demo {fmt_dur(td_sec, lang)} / total {fmt_dur(total_alloc, lang)})"
        add("FAIL", "SHARE_LOW", f"{C['SHARE_LOW']}{'：' if lang == 'zh' else ': '}{share:.1f}% < {args.min_demo_share:.0f}%{tail}")
    else:
        tail = f"（{fmt_dur(td_sec, lang)}，下限 {args.min_demo_share:.0f}%）" if lang == "zh" else f" ({fmt_dur(td_sec, lang)}, minimum {args.min_demo_share:.0f}%)"
        add("INFO", "SHARE_OK", f"{C['SHARE_OK']}{'：' if lang == 'zh' else ': '}{share:.1f}%{tail}")

    # 3) 页面密度（默认 WARN，可配置阈值）
    density_bad = False
    for s in slides:
        if s.untimed:
            continue
        chars = len(re.sub(r"\s+", "", s.body))
        words = len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", s.body))
        if s.bullets > args.max_bullets:
            density_bad = True
            msg_b = (f"{C['SLIDE_BULLETS']}：第 {s.no} 页 {s.bullets} 条 > {args.max_bullets} 条" if lang == "zh"
                     else f"{C['SLIDE_BULLETS']}: slide {s.no} has {s.bullets} bullets > max {args.max_bullets}")
            add("WARN", "SLIDE_BULLETS", msg_b)
        if chars > args.max_chars:
            density_bad = True
            msg_c = (f"{C['SLIDE_TEXT']}：第 {s.no} 页 {chars} 字符 > {args.max_chars}" if lang == "zh"
                     else f"{C['SLIDE_TEXT']}: slide {s.no} has {chars} characters > {args.max_chars}")
            add("WARN", "SLIDE_TEXT", msg_c)
        if args.max_words > 0 and words > args.max_words:
            density_bad = True
            msg_w = (f"{C['SLIDE_WORDS']}：第 {s.no} 页 {words} 词 > {args.max_words}" if lang == "zh"
                     else f"{C['SLIDE_WORDS']}: slide {s.no} has {words} words > {args.max_words}")
            add("WARN", "SLIDE_WORDS", msg_w)
    if not density_bad:
        add("INFO", "DENSITY_OK", C["DENSITY_OK"])

    # 4) 论文数值对照（WARN 级提示人工核对）
    if thesis_values is not None:
        diffs = []
        for s in slides:
            body_wo_time = s.body
            for m in SLIDE_VAL_RX.finditer(body_wo_time):
                u = _norm_unit(m.group(3))
                v = float(m.group(2))
                # 若该数值（同单位）在论文中出现过则放过
                if round(v, 3) not in thesis_values.get(u, set()):
                    diffs.append((s.no, f"{m.group(1) or ''}{m.group(2)}{u}"))
        for sno, val in diffs:
            w = (f"{C['THESIS_NUM_DIFF']}：第 {sno} 页 `{val}`" if lang == "zh"
                 else f"{C['THESIS_NUM_DIFF']}: slide {sno} value `{val}`")
            add("WARN", "THESIS_NUM_DIFF", w)
        tsum = (f"幻灯片物理量核对 {len(diffs)} 处待人工确认" if lang == "zh"
                else f"{len(diffs)} slide figure(s) need manual confirmation against the thesis")
        add("INFO", "THESIS_INFO", f"{C['THESIS_INFO']}{'：' if lang == 'zh' else ': '}{tsum}")

    # 5) 跨页同一指标数值冲突（WARN 提示，允许用户按设计目标/实测差异核对）
    by_metric = {}
    for s in slides:
        txt = re.sub(r"\*\*", "", s.body)
        for kid, zl, en, rx in DECK_METRICS:
            for m in rx.finditer(txt):
                tail = txt[m.end():m.end() + 26]
                cut = min([x for x in (tail.find("，"), tail.find(","), tail.find("。"), tail.find(";"), tail.find("；")) if x >= 0] or [len(tail)])
                seg = tail[:cut]
                vm = DECK_VAL_RX.search(seg)
                if vm:
                    u = _norm_unit(vm.group(3))
                    by_metric.setdefault((kid, u), {}).setdefault(round(float(vm.group(2)), 3), set()).add(s.no)
    for (kid, u), vmap in sorted(by_metric.items()):
        if len(vmap) >= 2:
            zl = next(z for k, z, _e, _r in DECK_METRICS if k == kid)
            en = next(e for k, _z, e, _r in DECK_METRICS if k == kid)
            label = zl if lang == "zh" else en
            detail = "、".join(f"{v:g}{u}（第 {sorted(ps)} 页）" if lang == "zh" else f"{v:g}{u} (slides {sorted(ps)})"
                             for v, ps in sorted(vmap.items()))
            tail_c = ("；若一处为设计目标、另一处为实测结果可忽略" if lang == "zh" else "; ignore if one is a design target and the other a measured result")
            add("WARN", "DECK_SPEC_CONFLICT", f"{C['DECK_SPEC_CONFLICT']}{'：' if lang == 'zh' else ': '}{label} {detail}{tail_c}")

    # 6) 单行要点过长（默认 0=不启用）
    if args.max_line_chars > 0:
        for s in slides:
            if s.untimed:
                continue
            items = s.raw_items or ([s.body] if s.body else [])
            flagged = 0
            for it in items:
                n = len(re.sub(r"\s+", "", it))
                if n > args.max_line_chars and flagged < 2:
                    flagged += 1
                    msg_l = (f"{C['SLIDE_LONG_LINE']}：第 {s.no} 页单条 {n} 字 > {args.max_line_chars}" if lang == "zh"
                             else f"{C['SLIDE_LONG_LINE']}: slide {s.no} item has {n} non-space chars > {args.max_line_chars}")
                    add("WARN", "SLIDE_LONG_LINE", msg_l)
    return iss


def thesis_value_map(path, lang):
    lines = read_lines(path, allow_docx=True)
    vals = {}
    for ln in lines:
        for m in THESIS_VAL_RX.finditer(ln):
            u = _norm_unit(m.group(3))
            vals.setdefault(u, set()).add(round(float(m.group(2)), 3))
    return vals



BL_SCHEMA = "capstone-metric-baseline/v1"
BL_UNIT_SCALE = {
    "ms": ("s", 0.001), "s": ("s", 1.0), "sec": ("s", 1.0), "秒": ("s", 1.0),
    "min": ("min", 1.0), "h": ("min", 60.0), "小时": ("min", 60.0), "分钟": ("min", 1.0),
    "%": ("%", 1.0), "％": ("%", 1.0),
    "℃": ("℃", 1.0), "°c": ("℃", 1.0),
    "mv": ("V", 0.001), "v": ("V", 1.0),
    "ma": ("A", 0.001), "a": ("A", 1.0),
    "mw": ("W", 0.001), "w": ("W", 1.0),
    "hz": ("Hz", 1.0), "khz": ("Hz", 1000.0), "mhz": ("Hz", 1000000.0),
}
BL_VAL_RX = re.compile(r"(?<![\d.])([+-]?\d+(?:\.\d+)?)\s*(kHz|MHz|ms|min|mV|mA|mW|Hz|℃|°C|°c|%|％|sec|s|S|V|v|A|W|h|H)(?![A-Za-z])")
BL_KW_SPLIT_RX = re.compile(r"[,，、;；|/]+")
BL_COL_ALIASES = {
    "id": ["需求编号", "编号", "id", "req"],
    "prio": ["优先级", "priority", "级别", "prio"],
    "req": ["需求描述", "需求内容", "需求", "requirement", "description", "feature"],
    "target": ["目标指标", "目标值", "目标", "target", "spec"],
    "measured": ["实测值", "实测结果", "实测", "measured", "actual", "result"],
    "keywords": ["关键词", "别名", "keywords", "aliases", "keyword"],
}
BL_STOP_KW = {"系统", "设计", "实现", "指标", "要求", "功能", "性能", "模块", "project", "system"}


def _bl_norm_unit(u):
    return (u or "").strip().lower().replace("％", "%")


def _bl_to_base(val, unit):
    u = _bl_norm_unit(unit)
    if u not in BL_UNIT_SCALE:
        return None, ""
    bu, sc = BL_UNIT_SCALE[u]
    return round(val * sc, 9), bu


def _bl_parse_target(s):
    s = (s or "").strip()
    if not s:
        return None
    op = ">="
    if s.startswith("<=") or s.startswith("≤"):
        op, s = "<=", (s[2:] if s.startswith("<=") else s[1:])
    elif s.startswith(">=") or s.startswith("≥"):
        op, s = ">=", (s[2:] if s.startswith(">=") else s[1:])
    elif s.startswith("<"):
        op, s = "<=", s[1:]
    elif s.startswith(">"):
        op, s = ">=", s[1:]
    elif s.startswith("="):
        op, s = "==", s.lstrip("=")
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*([a-zA-Z%％℃°/]+)?", s)
    if not m:
        return None
    return op, float(m.group(1)), (m.group(2) or "").strip()


def _bl_prio(raw):
    s = (raw or "").strip().lower()
    if "won" in s or "不做" in (raw or "") or "排除" in (raw or ""):
        return "wont"
    if s in ("must", "m", "p0") or "必须" in (raw or "") or s in ("必须", "核心", "高"):
        return "must"
    return "should"


def _bl_item_from_fields(rid, prio_raw, req, kw_raw, target_raw, measured_raw):
    p = _bl_prio(prio_raw)
    if p == "wont":
        return None
    tp = _bl_parse_target(target_raw)
    if tp is None:
        return None
    op, tv, tu = tp
    mv, mu = None, ""
    ms = (measured_raw or "").strip()
    mm = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*([a-zA-Z%％℃°/]+)?", ms)
    if mm:
        mv = float(mm.group(1))
        mu = (mm.group(2) or "").strip()
    kws = [k.strip() for k in BL_KW_SPLIT_RX.split(kw_raw or "") if k.strip()]
    if not kws:
        r = (req or "").strip()
        if 0 < len(r) <= 16 and r.lower() not in BL_STOP_KW:
            kws = [r]
    return {
        "id": str(rid or "").strip(), "priority": p, "requirement": (req or "").strip(),
        "keywords": kws, "targetRaw": (target_raw or "").strip(), "op": op, "target": tv, "unit": tu,
        "measuredRaw": ms, "measured": mv, "measuredUnit": mu,
    }


def _bl_norm_h(s):
    return re.sub(r"\s+", "", (s or "").strip().lower())


def _bl_items_from_table(table):
    if not table:
        raise ValueError("baseline table is empty")
    headers = [_bl_norm_h(h) for h in table[0]]
    colmap = {}
    for key, aliases in BL_COL_ALIASES.items():
        for al in aliases:
            na = _bl_norm_h(al)
            hit = next((i for i, h in enumerate(headers) if h == na), None)
            if hit is None:
                hit = next((i for i, h in enumerate(headers) if na and na in h), None)
            if hit is not None:
                colmap[key] = hit
                break
    if "prio" not in colmap or ("target" not in colmap and "measured" not in colmap):
        raise ValueError("baseline matrix table needs Priority and Target (or Measured) columns")
    items = []
    for row in table[1:]:
        if not row or not any(c.strip() for c in row):
            continue
        def c(k):
            i = colmap.get(k)
            return row[i].strip() if i is not None and i < len(row) else ""
        it = _bl_item_from_fields(c("id"), c("prio"), c("req"), c("keywords"), c("target"), c("measured"))
        if it is not None:
            items.append(it)
    if not items:
        raise ValueError("baseline matrix has no numeric-target Must/Should rows")
    return items


def bl_load(path):
    if not path or not os.path.isfile(path):
        raise ValueError("baseline file not found: " + str(path))
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        try:
            with open(path, encoding="utf-8-sig") as f:
                d = json.load(f)
        except Exception as e:
            raise ValueError("invalid baseline JSON: " + str(e))
        if isinstance(d, dict) and isinstance(d.get("baseline"), dict) and "items" in d["baseline"]:
            d = d["baseline"]
        if not isinstance(d, dict) or not isinstance(d.get("items"), list):
            raise ValueError("baseline JSON must contain an items list")
        sch = d.get("schema")
        if sch is not None and sch != BL_SCHEMA:
            raise ValueError("unsupported baseline schema: " + str(sch))
        items = []
        for raw in d["items"]:
            if not isinstance(raw, dict):
                continue
            kwr = raw.get("keywords")
            kws = kwr if isinstance(kwr, str) else ",".join(str(k) for k in (kwr or []))
            t_raw = raw.get("targetRaw") or (str(raw.get("op", ">=")) + str(raw.get("target", "")) + str(raw.get("unit", "")))
            m_raw = raw.get("measuredRaw")
            if m_raw is None:
                m_raw = (str(raw.get("measured")) + str(raw.get("measuredUnit") or raw.get("unit") or "")) if raw.get("measured") is not None else ""
            it = _bl_item_from_fields(raw.get("id"), raw.get("priority"), raw.get("requirement"), kws, t_raw, m_raw)
            if it is not None:
                if raw.get("op") in (">=", "<=", "==") and isinstance(raw.get("target"), (int, float)):
                    it["op"] = raw["op"]
                    it["target"] = float(raw["target"])
                    if raw.get("unit") is not None:
                        it["unit"] = str(raw["unit"])
                items.append(it)
        return items
    if ext == ".csv":
        with open(path, "rb") as f:
            raw = f.read()
        text = None
        for enc in ("utf-8-sig", "gb18030"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ValueError("baseline CSV encoding not utf-8/gb18030")
        table = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
        return _bl_items_from_table(table)
    if ext in (".md", ".markdown", ".txt"):
        with open(path, "rb") as f:
            raw = f.read()
        text = raw.decode("utf-8-sig", errors="replace")
        table = []
        for ln in text.splitlines():
            s = ln.strip()
            if s.startswith("|") and s.endswith("|"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
                    continue
                table.append(cells)
        return _bl_items_from_table(table)
    raise ValueError("unsupported baseline extension (expect .json/.csv/.md): " + ext)


def _bl_op_ok(v, op, t):
    if op == ">=":
        return v >= t - 1e-9
    if op == "<=":
        return v <= t + 1e-9
    return abs(v - t) <= 1e-9


def _bl_extract_near(text, item, all_keywords):
    kws = item["keywords"]
    _, bu = _bl_to_base(item["target"], item["unit"])
    found = {}
    kw_hits = 0
    for kw in kws:
        if not kw:
            continue
        flags = re.I if kw.isascii() else 0
        for m in re.finditer(re.escape(kw), text, flags):
            kw_hits += 1
            tail = text[m.end():m.end() + 48]
            cut = len(tail)
            for sep in ("。", "；", ";", "\n"):
                p = tail.find(sep)
                if p >= 0:
                    cut = min(cut, p)
            for ok in all_keywords:
                if ok.lower() == kw.lower():
                    continue
                m2 = re.search(re.escape(ok), tail[:cut], re.I if ok.isascii() else 0)
                if m2 and m2.start() > 0:
                    cut = min(cut, m2.start())
            seg = tail[:cut]
            for vm in BL_VAL_RX.finditer(seg):
                before_ns = seg[:vm.start()].rstrip()
                if before_ns and (before_ns[-1] in "<>≤≥" or before_ns[-2:] in ("<=", ">=")):
                    continue  # comparator-prefixed numbers are stated thresholds, not measured results
                bv, u2 = _bl_to_base(float(vm.group(1)), vm.group(2))
                if bv is not None and u2 == bu:
                    found[round(bv, 6)] = (bv, vm.group(1) + vm.group(2))
    return list(found.values()), kw_hits


def _bl_close(a, b, bu):
    extra = 0.02 if bu == "%" else (0.0005 if bu == "s" else 0.0)
    tol = max(abs(b) * 0.01 + extra, 1e-6)
    return abs(a - b) <= tol


def bl_evaluate(items, records, res_secs, scope_label, lang, C):
    """records: [(sec_tag, pos_label, text)]；res_secs: 判定结果数值的 sec_tag 集合。返回 [(lv, code, msg, detail_lines)]"""
    out = []
    all_kws = sorted({k for it in items for k in it["keywords"] if k}, key=len, reverse=True)
    n_checked = n_must_missing = 0
    for it in items:
        rid = it["id"] or it["requirement"]
        t_base, bu = _bl_to_base(it["target"], it["unit"])
        if t_base is None:
            continue
        kws_s = ", ".join(it["keywords"][:4])
        vals = {}
        kw_any = False
        for sec, pos, txt in records:
            vlist, hits = _bl_extract_near(txt, it, all_kws)
            if hits:
                kw_any = True
            if sec in res_secs:
                for bv, disp in vlist:
                    vals.setdefault(round(bv, 6), (bv, disp, pos))
        if not vals:
            if not it["keywords"]:
                out.append(("INFO", "BASELINE_NO_KEYWORD", C["BASELINE_NO_KEYWORD"].format(id=rid), []))
            elif kw_any:
                out.append(("INFO", "BASELINE_NO_VALUE", C["BASELINE_NO_VALUE"].format(id=rid, kws=kws_s), []))
            elif it["priority"] == "must":
                n_must_missing += 1
                out.append(("WARN", "BASELINE_MISSING", C["BASELINE_MISSING"].format(id=rid, scope=scope_label, kws=kws_s), []))
            continue
        n_checked += 1
        vlist = list(vals.values())
        disp_vals = ", ".join(f"{d} ({p})" for _b, d, p in vlist[:5])
        ok_vals = [v for v in vlist if _bl_op_ok(v[0], it["op"], t_base)]
        if not ok_vals:
            lv = "FAIL" if it["priority"] == "must" else "WARN"
            out.append((lv, "BASELINE_TARGET_MISS",
                        C["BASELINE_TARGET_MISS"].format(id=rid, target=it["targetRaw"], vals=disp_vals),
                        [] if lv == "FAIL" else []))
        mb, mbu = _bl_to_base(it["measured"], it["measuredUnit"]) if it.get("measured") is not None else (None, "")
        if mb is not None and mbu == bu:
            if not any(_bl_close(v[0], mb, bu) for v in vlist):
                out.append(("WARN", "BASELINE_DRIFT",
                            C["BASELINE_DRIFT"].format(id=rid, mval=it.get("measuredRaw") or str(it["measured"]), vals=disp_vals),
                            []))
    out.append(("INFO", "BASELINE_SUMMARY",
                C["BASELINE_SUMMARY"].format(total=len(items), checked=n_checked, missing=n_must_missing), []))
    return out
# END_BL_COMMON


def run(paths, args):
    thesis_vals = thesis_value_map(args.thesis, args.lang) if args.thesis else None
    baseline_items = None
    if getattr(args, "baseline", ""):
        try:
            baseline_items = bl_load(args.baseline)
        except ValueError as e:
            raise DeckError("generic", "baseline: " + str(e))
    file_items = []
    tot_fail = tot_warn = tot_info = 0
    for p in paths:
        lines = read_lines(p, allow_docx=False)
        slides = parse_slides(lines, args.lang)
        if not slides:
            raise DeckError("no_slides", p)
        iss = check_slides(slides, args, args.lang, thesis_vals)
        if baseline_items is not None:
            records = []
            for s in slides:
                lbl = (f"第{s.no}页" if args.lang == "zh" else f"slide {s.no}")
                records.append(("slide", lbl, s.title + "\n" + s.body))
            scope_lbl = "幻灯片（含备查页）" if args.lang == "zh" else "slides (including backup slides)"
            for lv, c, m, det in bl_evaluate(baseline_items, records, {"slide"}, scope_lbl, args.lang, MSG[args.lang]["code"]):
                iss.append({"level": lv, "code": c, "msg": m + (("；" if args.lang == "zh" else "; ") + "; ".join(d.strip(" -") for d in det) if det else "")})
        c = {"FAIL": 0, "WARN": 0, "INFO": 0}
        for i in iss:
            c[i["level"]] += 1
        tot_fail += c["FAIL"]
        tot_warn += c["WARN"]
        tot_info += c["INFO"]
        file_items.append({"file": disp_path(p), "slideCount": len(slides), "untimedSlides": [s.no for s in slides if s.untimed], "counts": c, "issues": iss})
    summ = {"fail": tot_fail, "warn": tot_warn, "info": tot_info}
    return {"summary": summ, "files": file_items}, summ


def format_text(rep, lang):
    L = MSG[lang]
    out = [f"# {L['title']}", ""]
    for fr in rep["files"]:
        out.append(f"## {L['file']}: {fr['file']} ({L['slides']}: {fr['slideCount']})")
        out.append(f"### {L['time_sum']}")
        for i in fr["issues"]:
            out.append(f"- [{i['level']}][{i['code']}] {i['msg']}")
        out.append("")
    s = rep["summary"]
    out.append(f"Summary: FAIL {s['fail']} / WARN {s['warn']} / INFO {s['info']}")
    return "\n".join(out) + "\n"


def _canon_path(p):
    return os.path.normcase(os.path.normpath(os.path.realpath(os.path.abspath(p))))


def _same_path(a, b):
    if not a or not b:
        return False
    if _canon_path(a) == _canon_path(b):
        return True
    try:
        return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)
    except OSError:
        return False


def _guard_out(out_path, inputs=(), force=False, protected_dirs=(), err_cls=ValueError):
    if not out_path:
        return
    for src in inputs:
        if src and _same_path(out_path, src):
            raise err_cls("out_source", out_path)
    for d in protected_dirs:
        if d:
            cp, cd = _canon_path(out_path), _canon_path(d)
            if cp == cd or cp.startswith(cd + os.sep):
                raise err_cls("out_source", out_path)
    if os.path.exists(out_path) and not force:
        raise err_cls("out_exists", out_path)


def atomic_write(path, content):
    ap = os.path.abspath(path)
    d = os.path.dirname(ap)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".out-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp, ap)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description="答辩 PPT 大纲时长/占比/密度离线核查 / Deck outline budget checker (stdlib only)")
    ap.add_argument("files", nargs="*", help="Markdown 幻灯片大纲文件（.md/.txt）")
    ap.add_argument("--demo", action="store_true", help="对随包示例 examples/demo_deck_outline.md 跑一遍")
    ap.add_argument("--minutes", type=float, default=10.0, help="答辩陈述总时限（分钟，默认 10）")
    ap.add_argument("--buffer-seconds", type=int, default=30, help="最少预留缓冲秒数（默认 30）")
    ap.add_argument("--min-demo-share", type=float, default=35.0, help="测试+演示占总分配时间的最小百分比（默认 35）")
    ap.add_argument("--test-demo-slides", default="", help="显式指定测试/演示页页码（逗号分隔，如 7,8；留空自动按标题识别）")
    ap.add_argument("--backup-slides", default="", help="额外指定备查/不计时页页码（逗号分隔，如 11,12；致谢/Q&A/Backup/附录标题页自动识别）")
    ap.add_argument("--no-demo", action="store_true", help="纯讲解无现场演示：跳过现场演示占比硬判")
    ap.add_argument("--max-bullets", type=int, default=5, help="单页要点条数参考上限（默认 5，超限报 WARN）")
    ap.add_argument("--max-chars", type=int, default=120, help="单页正文字符数参考上限（默认 120，超限报 WARN）")
    ap.add_argument("--max-words", type=int, default=0, help="单页英文词数上限（默认 0=不检查；英文大纲建议设 90）")
    ap.add_argument("--max-line-chars", type=int, default=0, help="单条要点去空格字符上限（默认 0=不检查，超限时给 WARN）")
    ap.add_argument("--thesis", default="", help="可选论文文件（.docx/.md/.txt），用于提示幻灯片物理量数值是否与论文对得上")
    ap.add_argument("--baseline", default="", help="追溯指标基线（trace_check --export-baseline 的 .json，或追溯矩阵 .csv/.md 直接传入）：核查 Must 指标漏讲、未达目标与实测值漂移")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="开启后 WARN 也计入退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="异常时输出完整堆栈（调试用）")
    args = ap.parse_args(argv)
    L = MSG[args.lang]
    try:
        if args.minutes <= 0 or args.min_demo_share < 0 or args.max_bullets < 1 or args.max_chars < 1 or args.max_line_chars < 0:
            raise DeckError("generic", "参数范围不合法（minutes/max-bullets/max-chars 须为正数，min-demo-share/max-line-chars 不为负）")
        paths = list(args.files)
        demo_src = DEMO_FILE
        if args.lang == "en":
            alt = os.path.join(os.path.dirname(DEMO_FILE), "demo_deck_outline_en.md")
            if os.path.isfile(alt):
                demo_src = alt
        demo_src = os.path.normpath(demo_src)
        if args.demo or not paths:
            paths = [demo_src] + [p for p in paths if os.path.normpath(p) != demo_src]
        _guard_out(args.out, list(paths) + [args.thesis, args.baseline], args.force, err_cls=DeckError)
        rep, summ = run(paths, args)
        rc = 1 if (summ["fail"] > 0 or (args.strict and summ["warn"] > 0)) else 0
        text = json.dumps(rep, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else format_text(rep, args.lang)
        if args.out:
            atomic_write(args.out, text)
        sys.stdout.write(text)
        return rc
    except DeckError as e:
        if getattr(e, 'kind', '') in ('out_source', 'out_exists') and not getattr(args, 'debug', False):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + L[e.kind].format(p=e.detail) + '\n')
            return 2
        if args.debug:
            raise
        if e.kind == "missing":
            msg = L["err_missing"].format(p=e.detail)
        elif e.kind == "ext":
            msg = L["err_ext"].format(p=e.detail)
            if e.detail.lower().endswith(".pdf"):
                msg += "\n" + L["err_pdf_hint"]
        elif e.kind == "docx":
            msg = L["err_docx"].format(p=e.detail)
        elif e.kind == "encoding":
            msg = L["err_encoding"].format(p=e.detail)
        elif e.kind == "no_slides":
            msg = L["err_no_slides"].format(p=e.detail)
        else:
            msg = L["err_generic"].format(e=e.detail or e.kind)
        sys.stderr.write("[ERROR] " + msg + "\n" + L["fix_example"] + "\n")
        return 2
    except Exception as e:
        if args.debug:
            raise
        sys.stderr.write("[ERROR] " + L["err_generic"].format(e=f"{type(e).__name__}: {e}") + "\n" + L["fix_example"] + "\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
