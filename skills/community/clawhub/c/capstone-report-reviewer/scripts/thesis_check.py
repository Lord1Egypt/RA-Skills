#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毕业论文结构与一致性离线核查器（纯标准库，无需联网、不改动原文件）。

功能（可单独勾选）：
  spec      指标多处一致性：同一指标在不同章节（摘要/指标方案/测试）数值冲突报 FAIL
  xref      图表交叉引用：引用了不存在的图/表编号、图表编号重复、图表未被引用
  refs      参考文献机检：占位符未填、GB/T 7714 / IEEE / APA / Harvard 基本要素缺失、重复文献；支持 LaTeX .tex 配套 .bib 交叉核对
  structure 章节结构：列出章节骨架；指定 --template 时核对学校模板必需一级章节是否缺失
  layout    （可选，默认不勾选）版面与图表对象：仅对 .docx 生效（.md/.txt 给 INFO 跳过说明）。
            读取页面 XML 检查 A4 纸型/页边距过窄（传 --template 且模板为 .docx 时另对比页边距差）、
            正文显式字号是否混杂、图题是否在图下方且附近有图对象、表题是否在表上方且附近有表格对象。
  参考文献增强：自动合并文后条目折行续行；支持参考文献区内「1. 」编号与 Word 自动编号（numPr）还原为 [n]；
            xref 检查附带「引用首现顺序」WARN（仅针对顺序编码制，著者-出版年制可忽略）。

退出码约定（与文档一致）：
  0  运行完成且无 FAIL（默认模式下 WARN 不导致退出 1）
  1  运行完成但存在 FAIL（或指定 --strict 且存在 WARN）
  2  输入/用法错误（文件不存在、格式不支持、文件损坏或为空）；不抛 traceback

示例：
  python scripts/thesis_check.py --demo
  python scripts/thesis_check.py 论文初稿.docx --template 学校模板.docx
  python scripts/thesis_check.py 初稿.md --checks spec,xref --format json --out report.json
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
DEMO_FILE = os.path.join(SCRIPT_DIR, "..", "examples", "demo_thesis.md")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

MSG = {
    "zh": {
        "title": "毕业论文离线核查报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "file": "文件",
        "summary": "汇总：FAIL {fail} / WARN {warn} / INFO {info}",
        "sec": {
            "spec": "[1] 指标多处一致性",
            "xref": "[2] 图表与文献编号交叉引用",
            "refs": "[3] 参考文献格式与真实性底线（不代查真伪）",
            "structure": "[4] 章节结构骨架",
            "layout": "[5] 版面与图表对象（docx XML）",
            "baseline": "[6] 追溯基线指标接力核对（--baseline）",
        },
        "code": {
            "SPEC_CONFLICT": "同一指标在不同章节数值不一致",
            "BASELINE_MISSING": "Must 基线指标未在{scope}中找到对应数值：{id}（关键词：{kws}）",
            "BASELINE_NO_VALUE": "基线关键词已出现但邻近未匹配到同单位数值：{id}（关键词 {kws}）",
            "BASELINE_NO_KEYWORD": "基线条目缺少可用关键词（Requirement 较长时请在矩阵 Keywords/关键词 列填写），已跳过文本定位：{id}",
            "BASELINE_TARGET_MISS": "论文结果数值未达到追溯基线目标：{id}（目标 {target}，文中数值 {vals}）",
            "BASELINE_DRIFT": "论文结果数值与追溯矩阵实测值不一致：{id}（追溯实测 {mval}，文中数值 {vals}；若属不同测试工况请注明条件）",
            "BASELINE_SUMMARY": "基线接力核查完成：共 {total} 项可量化指标，定位到结果数值 {checked} 项，Must 漏项 {missing} 项（数值吻合容差约 1% 吸收四舍五入）",
            "SPEC_INFO": "指标分布（INFO 供人工核对，不判错）",
            "FIG_DUP": "图编号重复出现多次题注",
            "TAB_DUP": "表编号重复出现多次题注",
            "FIG_MISSING": "正文引用了不存在的图编号",
            "TAB_MISSING": "正文引用了不存在的表编号",
            "FIG_UNCITED": "图有题注但正文未引用",
            "TAB_UNCITED": "表有题注但正文未引用",
            "XREF_INFO": "图表编号检测概况",
            "REF_PLACEHOLDER": "参考文献含未替换占位符",
            "REF_FORMAT": "参考文献缺基本格式要素",
            "REF_DUPLICATE": "参考文献条目重复",
            "REF_NUM_DUP": "参考文献序号重复",
            "REF_CITE_MISSING": "正文引用编号在文后列表中不存在",
            "REF_UNCITED": "文后条目未在正文引用",
            "REF_NUM_GAP": "参考文献序号不连续",
            "REF_STYLE_WARN": "参考文献格式细节待核",
            "REF_INFO": "参考文献概况",
            "TPL_MISSING": "缺学校模板要求的一级章节",
            "TPL_INFO": "章节核对概况",
            "CHAIN_INFO": "工程证据链覆盖情况",
            "REF_CITE_ORDER": "引用编号未按正文首现顺序递增",
            "LAYOUT_SKIP": "版面 XML 检查仅适用于 .docx（当前输入为文本格式，跳过，不判错）",
            "REF_APA_CITE_MISSING": "In-text author-year citation not found in bibliography (author-year check)",
            "BIB_CITE_MISSING": "LaTeX \\cite key is not defined in the .bib file",
            "BIB_UNCITED": "BibTeX entry is never cited in the LaTeX source",
            "BIB_ENTRY_FORMAT": "BibTeX entry lacks basic fields (author/title/year)",
            "TEX_REF_MISSING": "LaTeX \\ref refers to an undefined \\label",
            "TEX_LABEL_DUP": "Duplicate LaTeX \\label name",
            "BIB_INFO": "LaTeX / BibTeX cross-check overview",
            "LAYOUT_INFO": "版面与图表对象概况",
            "PAGE_SIZE_WARN": "纸张尺寸不是标准 A4",
            "PAGE_MARGIN_TIGHT": "页边距过窄（小于 1.5cm，装订可能受影响）",
            "PAGE_MARGIN_DIFF": "页边距与学校模板不一致（偏差 >0.5cm）",
            "BODY_FONT_MIX": "正文段落显式字号与基准字号混杂",
            "FIG_CAP_ABOVE": "图题疑似位于图片上方（规范通常要求图题在图下方）",
            "FIG_NO_IMG": "图题附近未找到图片对象（可能漏插图或锚点跨段）",
            "TAB_CAP_BELOW": "表题疑似位于表格下方（规范通常要求表题在表上方）",
            "TAB_NO_TBL": "表题附近未找到表格对象",
        },
        "err_missing": "找不到文件：{p}",
        "err_ext": "不支持的文件格式：{p}（支持 .docx / .md / .txt / .tex）",
        "err_pdf_hint": "提示：.pdf 请先在 Word/WPS 中另存为 .docx，或复制正文保存为 .md/.txt 后再运行。",
        "err_broken_docx": "无法解析 docx（不是有效的 Word 文档或缺少正文）：{p}",
        "err_encoding": "文本编码无法识别（请另存为 UTF-8）：{p}",
        "err_empty": "文件内容为空或没有可解析文字：{p}",
        "err_bad_check": "未知检查项：{c}（可选 spec,xref,refs,structure,layout,baseline）",
        "err_generic": "处理失败：{e}",
        "fix_example": "修正示例：python scripts/thesis_check.py --demo",
        "tpl_ok": "学校模板要求的一级章节均已覆盖。",
        "no_refs": "未解析到 [序号] 开头的参考文献条目（如学校用尾注自动编号请导出纯文本后再试）。",
        "chain_found": "已识别环节：{found}",
        "chain_missing": "本次文本未识别到环节：{missing}（只贴部分章节时属正常，仅供参考）",
        "line_pos": "段{pos}",
    },
    "en": {
        "title": "Capstone Report Offline Check Report",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "file": "File",
        "summary": "Summary: FAIL {fail} / WARN {warn} / INFO {info}",
        "sec": {
            "spec": "[1] Cross-section specification consistency",
            "xref": "[2] Figure/table and citation numbering",
            "refs": "[3] Reference format & placeholders (authenticity still yours to verify)",
            "structure": "[4] Chapter structure outline",
            "layout": "[5] Page layout & figure/table objects (docx XML)",
            "baseline": "[6] Traceability baseline metric cross-check (--baseline)",
        },
        "code": {
            "SPEC_CONFLICT": "Same metric has conflicting values across sections",
            "BASELINE_MISSING": "Must baseline metric not found with a numeric value in {scope}: {id} (keywords: {kws})",
            "BASELINE_NO_VALUE": "Baseline keyword mentioned but no matching-unit number found nearby: {id} (keywords {kws})",
            "BASELINE_NO_KEYWORD": "Baseline item has no usable keyword (fill Keywords column for long requirements); skipped text lookup: {id}",
            "BASELINE_TARGET_MISS": "Thesis result value misses traceability baseline target: {id} (target {target}, found {vals})",
            "BASELINE_DRIFT": "Thesis result values differ from trace matrix measured value: {id} (trace measured {mval}, found {vals}; state test conditions if intentional)",
            "BASELINE_SUMMARY": "Baseline cross-check done: {total} numeric baseline items, {checked} matched with values, {missing} Must missing (1% tolerance absorbs rounding)",
            "SPEC_INFO": "Metric distribution (INFO for manual review, not an error)",
            "FIG_DUP": "Duplicate figure caption number",
            "TAB_DUP": "Duplicate table caption number",
            "FIG_MISSING": "Referenced figure number has no caption",
            "TAB_MISSING": "Referenced table number has no caption",
            "FIG_UNCITED": "Figure caption never cited in body text",
            "TAB_UNCITED": "Table caption never cited in body text",
            "XREF_INFO": "Figure/table numbering overview",
            "REF_PLACEHOLDER": "Reference entry contains an unfilled placeholder",
            "REF_FORMAT": "Reference entry missing required format elements",
            "REF_DUPLICATE": "Duplicate reference title",
            "REF_NUM_DUP": "Duplicate reference entry number",
            "REF_CITE_MISSING": "In-text citation number missing from bibliography",
            "REF_UNCITED": "Bibliography entry never cited in text",
            "REF_NUM_GAP": "Reference numbering is not contiguous",
            "REF_STYLE_WARN": "Reference style detail to double-check",
            "REF_INFO": "Reference overview",
            "TPL_MISSING": "Missing level-1 chapter required by template",
            "TPL_INFO": "Template comparison overview",
            "CHAIN_INFO": "Evidence-chain coverage",
            "REF_CITE_ORDER": "Citation numbers are not in first-appearance order",
            "LAYOUT_SKIP": "Page-layout XML checks apply to .docx only (text input skipped, not an error)",
            "REF_APA_CITE_MISSING": "In-text author-year citation not found in bibliography (author-year check)",
            "BIB_CITE_MISSING": "LaTeX \\cite key is not defined in the .bib file",
            "BIB_UNCITED": "BibTeX entry is never cited in the LaTeX source",
            "BIB_ENTRY_FORMAT": "BibTeX entry lacks basic fields (author/title/year)",
            "TEX_REF_MISSING": "LaTeX \\ref refers to an undefined \\label",
            "TEX_LABEL_DUP": "Duplicate LaTeX \\label name",
            "BIB_INFO": "LaTeX / BibTeX cross-check overview",
            "LAYOUT_INFO": "Page layout & object pairing overview",
            "PAGE_SIZE_WARN": "Page size is not standard A4",
            "PAGE_MARGIN_TIGHT": "Page margin narrower than 1.5cm (may affect binding)",
            "PAGE_MARGIN_DIFF": "Page margins differ from the template by more than 0.5cm",
            "BODY_FONT_MIX": "Body paragraph font size differs from base style size",
            "FIG_CAP_ABOVE": "Figure caption appears above the image (convention is below)",
            "FIG_NO_IMG": "No image object found near the figure caption",
            "TAB_CAP_BELOW": "Table caption appears below the table (convention is above)",
            "TAB_NO_TBL": "No table object found near the table caption",
        },
        "err_missing": "File not found: {p}",
        "err_ext": "Unsupported file extension: {p} (supports .docx / .md / .txt / .tex)",
        "err_pdf_hint": "Hint: save .pdf as .docx in Word/WPS, or paste text into a .md/.txt file and retry.",
        "err_broken_docx": "Cannot parse docx (invalid Word archive or missing document.xml): {p}",
        "err_encoding": "Unrecognized text encoding (please save as UTF-8): {p}",
        "err_empty": "File is empty or has no readable text: {p}",
        "err_bad_check": "Unknown check name: {c} (choose from spec,xref,refs,structure,layout,baseline)",
        "err_generic": "Processing failed: {e}",
        "fix_example": "Try: python scripts/thesis_check.py --demo --lang en",
        "tpl_ok": "All level-1 chapters required by the template are present.",
        "no_refs": "No bibliography entries starting with [n] found.",
        "chain_found": "Stages detected: {found}",
        "chain_missing": "Stages not seen in this text: {missing} (expected when checking only one chapter)",
        "line_pos": "para {pos}",
    },
}

# 指标识别：键名 -> (中文名, 英文名, 修饰语正则)；只在数值前 18 字符窗口内匹配，避免不同对象串味
SPEC_KEYS = [
    ("temp_range", "温度范围", "temperature range", r"温度.{0,5}(?:测量|检测)?范围|测温范围|temperature\s+range"),
    ("hum_range", "湿度范围", "humidity range", r"湿度.{0,5}(?:测量|检测)?范围|humidity\s+range"),
    ("temp_acc", "温度精度/误差", "temperature accuracy/error", r"温度.{0,4}(?:精度|误差|偏差)|temperature\s+(?:accuracy|error)"),
    ("hum_acc", "湿度精度/误差", "humidity accuracy/error", r"湿度.{0,4}(?:精度|误差|偏差)|humidity\s+(?:accuracy|error)"),
    ("recog_acc", "识别准确率", "recognition accuracy", r"识别准确率|识别率|recognition\s+(?:accuracy|rate)"),
    ("response_time", "响应时间", "response time", r"响应时间|response\s+time"),
    ("comm_range", "通信距离", "communication range", r"(?:通信|通讯|传输)距离|communication\s+range|transmission\s+range"),
    ("battery_life", "续航时间", "battery life", r"续航(?:时间)?|battery\s+life"),
    ("sample_rate", "采样率", "sampling rate", r"采样率|采样频率|sampling\s+rate"),
    ("alarm_thresh", "报警阈值", "alarm threshold", r"(?:报警|告警)阈值|alarm\s+threshold|threshold"),
    ("supply_volt", "供电/工作电压", "supply voltage", r"(?:供电|工作)电压|supply\s+voltage|operating\s+voltage"),
    ("output_volt", "输出电压", "output voltage", r"输出电压|output\s+voltage"),
    ("accuracy", "精度/误差", "accuracy/error", r"(?:精度|误差|偏差|accuracy|error)"),
]

UNIT_MAP = {
    "°c": "℃", "℃": "℃", "%": "%", "ms": "ms", "s": "s", "sec": "s", "sec.": "s",
    "min": "min", "h": "h", "hr": "h", "mv": "mV", "v": "V", "ma": "mA", "a": "A",
    "ua": "uA", "\u03bca": "uA", "hz": "Hz", "khz": "kHz", "mhz": "MHz",
    "cm": "cm", "mm": "mm", "m": "m", "mw": "mW", "w": "W",
    "秒": "s", "分钟": "min", "小时": "h",
}
UNIT_RX = (
    r"(?:分钟|小时|℃|°C|°c|mW|mA|mV|ms|mm|cm|uA|\u03bcA|min|kHz|MHz|khz|mhz|hz|Hz|sec)(?![A-Za-z])"
    r"|(?:[sShHVvAWwMm%])(?![A-Za-z])|(?:秒)(?![A-Za-z])"
)
NUM_RX = r"(?:±\s*)?\d+(?:\.\d+)?(?:\s*(?:[-–~—至]|to)\s*\d+(?:\.\d+)?)?"
VAL_UNIT_RX = re.compile(r"(" + NUM_RX + r")\s*(" + UNIT_RX + r")")

SEC_PATTERNS = [
    ("abstract", re.compile(r"^#*\s*(摘\s*要|abstract)\s*$", re.I)),
    ("refs", re.compile(r"^#*\s*(参考文献|references|bibliography)\s*$", re.I)),
    ("spec", re.compile(r"(技术指标|需求分析|总体方案|方案设计|指标要求|specifications?|requirements?|overall\s+design|system\s+design)", re.I)),
    ("test", re.compile(r"(系统测试|测试与分析|测试结果|实验结果|测试与实验|testing|tests?|experimental\s+results|results\s+and\s+analysis)", re.I)),
]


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


class DocError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


@dataclass
class Line:
    pos: int
    text: str
    level: int = 0
    sec: str = "body"


@dataclass
class Issue:
    level: str  # FAIL / WARN / INFO
    code: str
    msg: str
    detail: list = field(default_factory=list)


def classify_section(title):
    for sec, rx in SEC_PATTERNS:
        if rx.search(title.strip()):
            return sec
    return None


def _style_levels(zf):
    mapping = {}
    if "word/styles.xml" not in zf.namelist():
        return mapping
    try:
        root = ET.fromstring(zf.read("word/styles.xml"))
    except ET.ParseError:
        return mapping
    for st in root.iter(W + "style"):
        sid = st.get(W + "styleId") or ""
        name_el = st.find(W + "name")
        name = (name_el.get(W + "val") if name_el is not None else "") or ""
        ol = st.find(".//" + W + "outlineLvl")
        lvl = None
        m = re.search(r"(?:heading|标题)\s*([1-6])", name, re.I) or re.search(r"heading([1-6])", sid, re.I)
        if m:
            lvl = int(m.group(1))
        elif ol is not None:
            try:
                lvl = int(ol.get(W + "val")) + 1
            except (TypeError, ValueError):
                pass
        if lvl and 1 <= lvl <= 6:
            mapping[sid] = lvl
    return mapping


def _numbering_map(zf):
    """解析 word/numbering.xml，返回 {numId_str: (numFmt, lvlText, start)}（ilvl=0）。"""
    if "word/numbering.xml" not in zf.namelist():
        return {}
    try:
        root = ET.fromstring(zf.read("word/numbering.xml"))
    except ET.ParseError:
        return {}
    abs_lvls = {}
    for ab in root.findall(W + "abstractNum"):
        aid = ab.get(W + "abstractNumId") or ""
        for lv in ab.findall(W + "lvl"):
            ilvl = lv.get(W + "ilvl") or "0"
            if ilvl != "0":
                continue
            fmt_el = lv.find(W + "numFmt")
            txt_el = lv.find(W + "lvlText")
            st_el = lv.find(W + "start")
            fmt = (fmt_el.get(W + "val") if fmt_el is not None else "decimal") or "decimal"
            ltxt = (txt_el.get(W + "val") if txt_el is not None else "%1.") or "%1."
            try:
                start = int(st_el.get(W + "val")) if st_el is not None else 1
            except (TypeError, ValueError):
                start = 1
            abs_lvls[aid] = (fmt, ltxt, start)
    out = {}
    for num in root.findall(W + "num"):
        nid = num.get(W + "numId") or ""
        aid_el = num.find(W + "abstractNumId")
        aid = (aid_el.get(W + "val") if aid_el is not None else "") or ""
        if aid in abs_lvls:
            fmt, ltxt, start = abs_lvls[aid]
            ov = num.find(W + "lvlOverride/" + W + "startOverride")
            if ov is not None and ov.get(W + "val"):
                try:
                    start = int(ov.get(W + "val"))
                except ValueError:
                    pass
            out[nid] = (fmt, ltxt, start)
    return out


def _para_level(p_el, smap):
    lvl = 0
    pstyle = p_el.find("./" + W + "pPr/" + W + "pStyle")
    if pstyle is not None:
        sid = pstyle.get(W + "val") or ""
        lvl = smap.get(sid, 0)
        if not lvl:
            m = re.search(r"(?:heading|标题)\s*([1-6])", sid, re.I)
            if m:
                lvl = int(m.group(1))
    if not lvl:
        ol = p_el.find("./" + W + "pPr/" + W + "outlineLvl")
        if ol is not None:
            try:
                lvl = int(ol.get(W + "val")) + 1
            except (TypeError, ValueError):
                pass
    return lvl


def read_docx(path):
    try:
        zf = zipfile.ZipFile(path)
    except Exception:
        raise DocError("bad_docx", path)
    with zf:
        if "word/document.xml" not in zf.namelist():
            raise DocError("bad_docx", path)
        try:
            root = ET.fromstring(zf.read("word/document.xml"))
        except ET.ParseError:
            raise DocError("bad_docx", path)
        smap = _style_levels(zf)
        nmap = _numbering_map(zf)
        out = []
        body = root.find(W + "body")
        if body is None:
            body = root
        in_refs = False
        counters = {}
        for child in list(body):
            if child.tag == W + "p":
                txt = "".join(t.text or "" for t in child.iter(W + "t")).strip()
                if not txt:
                    continue
                lvl = _para_level(child, smap)
                if lvl and lvl <= 2 and classify_section(txt) == "refs":
                    in_refs = True
                elif lvl == 1 and classify_section(txt) != "refs":
                    in_refs = False
                if in_refs and lvl == 0 and not re.match(r"^\[\d+\]", txt):
                    numpr = child.find("./" + W + "pPr/" + W + "numPr")
                    nid_el = numpr.find(W + "numId") if numpr is not None else None
                    nid = (nid_el.get(W + "val") if nid_el is not None else "") or ""
                    if nid and nid != "0" and nid in nmap:
                        fmt, _lt, start = nmap[nid]
                        if fmt == "decimal":
                            counters[nid] = counters.get(nid, start - 1) + 1
                            txt = f"[{counters[nid]}] " + txt
                out.append((txt, lvl))
            elif child.tag == W + "tbl":
                for tr in child.findall(".//" + W + "tr"):
                    cells = []
                    for tc in tr.findall(W + "tc"):
                        ctext = " ".join(
                            "".join(t.text or "" for t in p.iter(W + "t")).strip()
                            for p in tc.findall(".//" + W + "p")
                        ).strip()
                        cells.append(ctext)
                    if any(cells):
                        out.append((" | ".join(cells), 0))
        return out


def _looks_heading(raw, lang):
    s = raw.strip()
    if not s or len(s) > (32 if lang == "zh" else 80):
        return 0
    if s.endswith(("。", "！", "？", ".", "!", "?")) and not re.match(r"^\d+(?:\.\d+)*\s+\S", s):
        # 允许带编号的英文标题句末无点或有缩写点，但普通句号结尾的长句不当标题
        if lang == "zh" or not re.match(r"^(?:chapter|\d+)\b", s, re.I):
            return 0
    m = re.match(r"^(\d+(?:\.\d+){0,3})\s+\S.{0,60}$", s)
    if m and not re.search(r"[。；;，,]\s*", s[-4:]):
        return min(m.group(1).count(".") + 1, 6)
    if re.match(r"^(第[一二三四五六七八九十百0-9]+章|摘\s*要$|Abstract$|绪\s*论$|结\s*论$|参考文献$|致\s*谢$|目\s*录$)", s, re.I):
        return 1
    if lang == "en" and re.match(r"^(Chapter\s+\d+\b.*|References$|Bibliography$|Appendix\b.*|Conclusion$|Introduction$|Abstract$)", s):
        return 1
    return 0


def _strip_tex_comment(line):
    out = []
    for i, ch in enumerate(line):
        if ch == "%" and (i == 0 or line[i - 1] != "\\"):
            break
        out.append(ch)
    return "".join(out)


TEX_SEC_RX = re.compile(r"\\(section|subsection|subsubsection|chapter)\*?\s*\{([^{}]+)\}")


def read_tex_raw(path):
    with open(path, "rb") as f:
        data = f.read()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = data.decode("gb18030")
        except UnicodeDecodeError:
            raise DocError("encoding", path)
    lines = []
    for ln in text.splitlines():
        s = _strip_tex_comment(ln).strip()
        if s:
            lines.append(s)
    return lines


def read_tex_lines(path):
    """将 .tex 转为通用 (text, level) 序列；供 spec / structure 使用（去除 LaTeX 引用与交叉引用命令避免数字干扰）。"""
    raw = []
    for s in read_tex_raw(path):
        m = TEX_SEC_RX.search(s)
        if m:
            lvl = {"section": 1, "subsection": 2, "subsubsection": 3, "chapter": 1}[m.group(1)]
            raw.append((m.group(2).strip(), lvl))
            # 同一行若还有正文（少见），不重复并入标题
            continue
        clean = re.sub(r"\\(?:cite\w*|ref|autoref|cref|Cref|label)\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}", "", s)
        clean = re.sub(r"\\(?:textbf|textit|emph)\s*\{([^{}]*)\}", r"\1", clean)
        clean = re.sub(r"\\[a-zA-Z]+\s*(?:\[[^\]]*\])?", " ", clean)
        clean = re.sub(r"[{}~\\]", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if clean and not clean.startswith(("begin", "end", "usepackage", "documentclass", "bibliography", "input", "include", "caption")):
            raw.append((clean, 0))
    return raw


def load_tex_source(path):
    return "\n".join(read_tex_raw(path))


def load_lines(path, lang):
    if not os.path.isfile(path):
        raise DocError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        raw = read_docx(path)
    elif ext == ".tex":
        raw = read_tex_lines(path)
    elif ext in (".md", ".markdown", ".txt"):
        with open(path, "rb") as f:
            data = f.read()
        text = None
        for enc in ("utf-8-sig", "gb18030"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise DocError("encoding", path)
        raw = []
        for ln in text.splitlines():
            s = ln.strip()
            if not s or s.startswith("|--") or re.match(r"^\|[\s:\-|]+\|$", s):
                continue
            m = re.match(r"^(#{1,6})\s+(.*)$", s)
            if m:
                raw.append((m.group(2).strip(), len(m.group(1))))
            else:
                raw.append((s, _looks_heading(s, lang)))
    else:
        raise DocError("ext", path)
    if not raw:
        raise DocError("empty", path)
    cur_sec = "body"
    out = []
    for i, (txt, lvl) in enumerate(raw, 1):
        new_sec = classify_section(txt) if (lvl and lvl <= 2) else None
        if new_sec:
            cur_sec = new_sec
        elif lvl == 1:
            cur_sec = "body"
        out.append(Line(pos=i, text=txt, level=lvl, sec=cur_sec))
    return out


def _norm_num(s):
    return round(float(s), 4)


def parse_value(raw):
    s = re.sub(r"\s+", "", raw)
    m_range = re.match(r"^(\d+(?:\.\d+)?)(?:[-–~—至]|to)(\d+(?:\.\d+)?)$", s)
    if m_range:
        a, b = _norm_num(m_range.group(1)), _norm_num(m_range.group(2))
        return ("range", min(a, b), max(a, b))
    tol = s.startswith("±")
    num = s.lstrip("±")
    return ("tol" if tol else "val", _norm_num(num))


def _canon_unit(u):
    return UNIT_MAP.get(u.lower(), u)


def extract_metrics(lines):
    found = {}
    for ln in lines:
        if ln.sec not in ("abstract", "spec", "test"):
            continue
        txt = re.sub(r"\*\*", "", ln.text)
        for m in VAL_UNIT_RX.finditer(txt):
            # 子句局部窗口：修饰语与数值之间不得跨逗号/句号/括号/竖线，防止把前一个指标名安到后一个数上
            prefix = txt[:m.start()]
            cut = max(prefix.rfind(sep) for sep in ("，", ",", "。", "；", ";", "|", "：", ":", "（", "(", "）", ")"))
            window = prefix[cut + 1:] if cut >= 0 else prefix
            window = window[-18:]
            best = None
            best_len = -1
            for kid, zh, en, rx in SPEC_KEYS:
                matches = list(re.finditer(rx, window, re.I))
                if matches:
                    last = matches[-1]
                    score = len(last.group(0))
                    if score > best_len:
                        best = (kid, zh, en)
                        best_len = score
            if not best:
                continue
            unit = _canon_unit(m.group(2))
            key = (best[0], unit)
            val = parse_value(m.group(1))
            found.setdefault(key, {}).setdefault(ln.sec, []).append((val, ln.pos, best[1], best[2], txt.strip()))
    return found


def check_spec(lines, lang):
    L = MSG[lang]
    C = L["code"]
    issues = []
    found = extract_metrics(lines)
    if not found:
        issues.append(Issue("INFO", "SPEC_INFO",
            "未在摘要/指标方案/测试章节中识别到带修饰语的量化指标（只贴单章正文或未写数值时属正常）。"
            if lang == "zh" else
            "No labeled metric values found in abstract/spec/test sections (normal when checking a single chapter)."))
        return issues
    sec_names = {"abstract": "摘要", "spec": "指标/方案", "test": "测试"} if lang == "zh" else {
        "abstract": "abstract", "spec": "spec/design", "test": "testing"}
    for (kid, unit), by_sec in sorted(found.items()):
        label = next(iter(by_sec.values()))[0][2] if lang == "zh" else next(iter(by_sec.values()))[0][3]
        ab_vals = {it[0] for it in by_sec.get("abstract", [])}
        te_vals = {it[0] for it in by_sec.get("test", [])}
        all_vals = sorted({it[0] for items in by_sec.values() for it in items}, key=str)

        def _fmt(v):
            s = f"{v[1]}-{v[2]}" if v[0] == "range" else str(v[1])
            return (f"±{v[1]}" if v[0] == "tol" else s) + unit

        # FAIL 判据只卡「摘要（宣称实测结论） vs 测试章（实测记录）」同指标取值不一致。
        # 方案/指标表是设计目标（如实测 2.1s 优于目标 3s），与实测不同属正常，只进 INFO 对照。
        if ab_vals and te_vals and ab_vals != te_vals:
            det = []
            for sec in ("abstract", "spec", "test"):
                for it in by_sec.get(sec, [])[:3]:
                    det.append(f"  - {L['line_pos'].format(pos=it[1])} [{sec_names[sec]}] {label}: {_fmt(it[0])}")
            if lang == "zh":
                cmsg = f"{C['SPEC_CONFLICT']}：{label}（摘要 {', '.join(_fmt(v) for v in sorted(ab_vals, key=str))} vs 测试 {', '.join(_fmt(v) for v in sorted(te_vals, key=str))}）"
            else:
                cmsg = f"{C['SPEC_CONFLICT']}: {label} (abstract {', '.join(_fmt(v) for v in sorted(ab_vals, key=str))} vs testing {', '.join(_fmt(v) for v in sorted(te_vals, key=str))})"
            issues.append(Issue("FAIL", "SPEC_CONFLICT", cmsg, det))
        else:
            secs_hit = "/".join(sorted(by_sec.keys()))
            vals_str = ", ".join(_fmt(v) for v in all_vals[:4])
            imsg = (f"{C['SPEC_INFO']}：{label} = {vals_str}（出现于 {secs_hit}；设计目标与实测差异请按表对照）"
                    if lang == "zh" else
                    f"{C['SPEC_INFO']}: {label} = {vals_str} (found in {secs_hit}; design targets vs measured values shown for comparison)")
            issues.append(Issue("INFO", "SPEC_INFO", imsg))
    return issues


def C_CONFLICT(lang):
    return MSG[lang]["code"]["SPEC_CONFLICT"]


CAP_RX = re.compile(r"^\s*(图|表|Figure|Fig\.|Table)\s*(\d+)[-.．](\d+)(?![-.\d])")
FIG_REF_RX = re.compile(r"(?<![A-Za-z])(?:图|Figure|Fig\.)\s*(\d+)[-.．](\d+)")
TAB_REF_RX = re.compile(r"(?<![A-Za-z])(?:表|Table)\s*(\d+)[-.．](\d+)")


def _fid(m):
    return f"{m.group(1)}-{m.group(2)}"


def is_caption_text(raw):
    """判断一行是否为图/表题注文本；返回 '图'/'表'/'Figure'/'Table' 或 None。"""
    clean = raw.replace("**", "").strip()
    m_cap = CAP_RX.match(clean)
    if not m_cap:
        return None
    if re.match(
        r"^\s*(?:Figure|Fig\.|Table|图|表)\s*\d+[-.．]\d+\s+"
        r"(?:shows?|illustrates?|depicts?|lists?|summarizes?|presents?|compares?|gives?|is|are|was|were)\b",
        clean, re.I,
    ):
        return None
    if re.search(r"(如图|见图|如表|见表|see\s+(?:fig|table)|所示)", clean, re.I):
        return None
    return m_cap.group(1)


def check_xref(lines, lang, style="auto"):
    C = MSG[lang]["code"]
    issues = []
    fig_caps, tab_caps = [], []
    fig_refs, tab_refs = [], []
    for ln in lines:
        if ln.sec == "refs":
            continue
        clean = ln.text.replace("**", "").strip()
        cap_kind = is_caption_text(clean)
        if cap_kind is not None:
            kind = cap_kind
            m = CAP_RX.match(clean)
            fid = f"{m.group(2)}-{m.group(3)}"
            if kind in ("图", "Figure", "Fig."):
                fig_caps.append((fid, ln.pos))
            else:
                tab_caps.append((fid, ln.pos))
        else:
            for m in FIG_REF_RX.finditer(clean):
                fig_refs.append((_fid(m), ln.pos))
            for m in TAB_REF_RX.finditer(clean):
                tab_refs.append((_fid(m), ln.pos))

    def fromset(items):
        return {x[0] for x in items}

    for label, caps, refs, kind in (("图", fig_caps, fig_refs, "FIG"), ("表", tab_caps, tab_refs, "TAB")):
        en_label = "Figure" if label == "图" else "Table"
        cname = label if lang == "zh" else en_label
        pos_map = {}
        for fid, pos in caps:
            pos_map.setdefault(fid, []).append(pos)
        sep = "：" if lang == "zh" else ": "
        for fid, positions in sorted(pos_map.items()):
            if len(positions) > 1:
                tail = f"（位置 {positions}）" if lang == "zh" else f" (at paragraphs {positions})"
                issues.append(Issue("FAIL", kind + "_DUP", f"{C[kind + '_DUP']}{sep}{cname} {fid}{tail}"))
        ref_set = fromset(refs)
        cap_set = set(pos_map.keys())
        ref_pos = {}
        for fid, pos in refs:
            ref_pos.setdefault(fid, []).append(pos)
        for fid in sorted(ref_set - cap_set):
            issues.append(Issue("FAIL", kind + "_MISSING", f"{C[kind + '_MISSING']}{sep}{cname} {fid}", [f"  - {Lpos(fid, ref_pos, lang)}"]))
        for fid in sorted(cap_set - ref_set):
            tail = f"（题注段 {pos_map[fid]}）" if lang == "zh" else f" (caption at para {pos_map[fid]})"
            issues.append(Issue("WARN", kind + "_UNCITED", f"{C[kind + '_UNCITED']}{sep}{cname} {fid}{tail}"))
        ov = (f"{cname} 题注 {len(cap_set)} 个，正文引用 {len(ref_set)} 个不同编号" if lang == "zh"
              else f"{len(cap_set)} {cname.lower()} caption(s), {len(ref_set)} distinct in-text reference(s)")
        issues.append(Issue("INFO", "XREF_INFO", f"{C['XREF_INFO']}{sep}{ov}"))

    if style in ("apa", "harvard"):
        issues.extend(check_author_year_xref(lines, lang))
        return issues

    # 参考文献编号交叉核对
    refs_entries = collect_ref_entries(lines)
    nums = []
    num_pos = {}
    for num, ln, _body in refs_entries:
        nums.append(num)
        num_pos.setdefault(num, []).append(ln.pos)
    for n, ps in sorted(num_pos.items()):
        if len(ps) > 1:
            tail = f"（段 {ps}）" if lang == "zh" else f" (paragraphs {ps})"
            issues.append(Issue("FAIL", "REF_NUM_DUP", f"{C['REF_NUM_DUP']}{'：' if lang == 'zh' else ': '}[{n}]" + tail))
    cites = set()
    entry_line_ids = {id(ln) for _n, ln, _b in refs_entries}
    for ln in lines:
        if id(ln) in entry_line_ids or ln.sec == "refs":
            continue
        for m in re.finditer(r"\[(\d+(?:\s*[,，\-–—]\s*\d+)*)\]", ln.text):
            cites.update(expand_cite(m.group(1)))
    entry_set = set(nums)
    for n in sorted(cites - entry_set):
        issues.append(Issue("FAIL", "REF_CITE_MISSING", f"{C['REF_CITE_MISSING']}{'：' if lang == 'zh' else ': '}[{n}]"))
    for n in sorted(entry_set - cites):
        if cites:  # 纯文献列表文件未带正文时不误报未引用
            issues.append(Issue("WARN", "REF_UNCITED", f"{C['REF_UNCITED']}{'：' if lang == 'zh' else ': '}[{n}]"))
    if entry_set and min(entry_set) >= 1:
        missing_seq = sorted(set(range(min(entry_set), max(entry_set) + 1)) - entry_set)
        if missing_seq:
            issues.append(Issue("WARN", "REF_NUM_GAP", f"{C['REF_NUM_GAP']}{'：' if lang == 'zh' else ': '}{missing_seq}"))
    first_seq = []
    for ln in lines:
        if id(ln) in entry_line_ids or ln.sec == "refs":
            continue
        for m in re.finditer(r"\[(\d+(?:\s*[,，\-–—]\s*\d+)*)\]", ln.text):
            for part in re.split(r"\s*[,，]\s*", m.group(1)):
                for n in sorted(expand_cite(part)):
                    if n not in first_seq:
                        first_seq.append(n)
    if len(first_seq) >= 2 and first_seq != sorted(first_seq):
        seq_s = " → ".join(f"[{n}]" for n in first_seq[:16])
        msg_o = (f"{C['REF_CITE_ORDER']}：{seq_s}（顺序编码制须按首现顺序编号；若学校采用著者-出版年制可忽略）" if lang == "zh"
                 else f"{C['REF_CITE_ORDER']}: {seq_s} (numeric citation style requires first-appearance order; ignore for author-date style)")
        issues.append(Issue("WARN", "REF_CITE_ORDER", msg_o))
    return issues


AUTHOR_YEAR_STOP = {
    "e.g", "i.e", "etc", "fig", "figure", "eq", "table", "et", "al", "cf", "vs",
    "no", "pp", "vol", "p", "in", "see", "ch", "sec", "chapter", "equation", "dr", "prof",
}


def _first_author_surname(body):
    s = body.strip()
    m = re.match(r"^([A-Z][A-Za-z'\-]{1,40})\s*,", s)
    if m:
        return m.group(1).lower()
    m2 = re.match(r"^([A-Za-z][A-Za-z'\-]{1,40}|[\u4e00-\u9fff]{2,4})\s*(?:\(|（|和|与|,|，)", s)
    if m2:
        return m2.group(1).lower()
    return ""


def check_author_year_xref(lines, lang):
    """APA/Harvard 著者-出版年核对：文内 (Author, 2023) / Author (2023) 与文后条目姓氏+年份交叉比对（WARN 级）。"""
    C = MSG[lang]["code"]
    entries = collect_ref_entries(lines)
    bib_pairs = set()
    bib_only_author = set()
    bib_rows = []
    for _num, ln, body in entries:
        sn = _first_author_surname(body)
        ym = re.search(r"((?:19|20)\d{2})|n\.d\.", body, re.I)
        yr = (ym.group(0) if ym and ym.group(0).lower() != "n.d." else "n.d.") if ym else ""
        if sn:
            bib_only_author.add(sn)
            bib_rows.append((sn, yr, ln.pos))
            if yr:
                bib_pairs.add((sn, yr))
    issues = []
    if not bib_rows:
        return issues
    body_text = " ".join(ln.text for ln in lines if ln.sec != "refs" and not is_caption_text(ln.text))
    cited_pairs = set()
    # narrative: Smith (2023), Smith et al. (2023), Smith 等 (2023)
    for m in re.finditer(r"\b([A-Z][A-Za-z'\-]{2,30})(?:\s+(?:and\s+[A-Z][A-Za-z'\-]+|et\s+al\.))?\s*[（(]((?:19|20)\d{2})[a-z]?[）)]", body_text):
        cited_pairs.add((m.group(1).lower(), m.group(2)))
    # parenthetical: (Smith, 2023) or (Smith & Lee, 2023; Jones, 2021) or (Smith 2023)
    for pm in re.finditer(r"[（(]([^()]{2,160}?)[）)]", body_text):
        seg = pm.group(1)
        if year_like_only(seg):
            continue
        for part in re.split(r"[;；]", seg):
            m = re.search(r"([A-Z][A-Za-z'\-]{2,30})(?:\s+(?:and|&)\s+[A-Z][A-Za-z'\-]+|\s+et\s+al\.|等)?\s*[,，]?\s*((?:19|20)\d{2})[a-z]?", part)
            if m and m.group(1).lower() not in AUTHOR_YEAR_STOP:
                cited_pairs.add((m.group(1).lower(), m.group(2)))
    sep = "：" if lang == "zh" else ": "
    missing = sorted(cited_pairs - bib_pairs)
    for sn, yr in missing[:8]:
        msg = (f"{C['REF_APA_CITE_MISSING']}{sep}({sn}, {yr}) — 文后未找到该姓氏与年份的条目（请核对拼写/年份或是否漏列）" if lang == "zh"
               else f"{C['REF_APA_CITE_MISSING']}{sep}({sn}, {yr}) — no matching entry by surname and year in bibliography")
        issues.append(Issue("WARN", "REF_APA_CITE_MISSING", msg))
    # never-cited bibliography entries (only warn when body actually uses author-year citations)
    if cited_pairs:
        uncited = [f"{sn} ({yr or 'n.d.'})" for sn, yr, _pos in bib_rows if sn and all(sn != cs or (cy != yr) for cs, cy in cited_pairs)]
        if uncited:
            msg_u = (f"{C['REF_UNCITED']}{sep}" if lang == "zh" else f"{C['REF_UNCITED']}{sep}") + "、".join(uncited[:8]) + ("（按姓氏+年份粗匹配，含第一作者非单一作者条目时请人工确认）" if lang == "zh" else " (matched by first-author surname + year; please confirm)")
            issues.append(Issue("WARN", "REF_UNCITED", msg_u))
    if not issues:
        ok_txt = f"文内作者-年份引用 {len(cited_pairs)} 处（去重后）均能在文后找到对应条目" if lang == "zh" else f"all {len(cited_pairs)} distinct in-text author-year citation(s) matched in bibliography"
        issues.append(Issue("INFO", "REF_INFO", ok_txt))
    return issues


def year_like_only(seg):
    return bool(re.fullmatch(r"\s*(?:see\s+|e\.g\.,?\s*)?\d{4}\s*", seg))


def _parse_bib(bib_files, lang):
    """解析 .bib 文件的 @type{key, ...} 条目，返回 {key: (has_author, has_title, has_year)} 与文本。"""
    text_all = []
    for bf in bib_files:
        with open(bf, "rb") as f:
            data = f.read()
        try:
            text_all.append(data.decode("utf-8-sig"))
        except UnicodeDecodeError:
            text_all.append(data.decode("gb18030", "replace"))
    full = "\n".join(text_all)
    entries = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s{}]+)\s*,", full):
        etype, key = m.group(1).lower(), m.group(2)
        if etype in ("comment", "preamble", "string"):
            continue
        depth = 1
        i = m.end()
        while i < len(full) and depth > 0:
            if full[i] == "{":
                depth += 1
            elif full[i] == "}":
                depth -= 1
            i += 1
        block = full[m.end():i - 1]
        entries[key] = (
            bool(re.search(r"\bauthor\s*=", block, re.I)),
            bool(re.search(r"\btitle\s*=", block, re.I)),
            bool(re.search(r"\byear\s*=", block, re.I)),
        )
    return entries, len(full)


def check_tex_xref(path, bib_path, lang):
    C = MSG[lang]["code"]
    issues = []
    sep = "：" if lang == "zh" else ": "
    src = load_tex_source(path)
    labels = []
    refs = []
    for m in re.finditer(r"\\label\s*\{([^{}]+)\}", src):
        labels.append(m.group(1).strip())
    for m in re.finditer(r"\\(?:ref|autoref|cref|Cref|pageref)\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}", src):
        for k in m.group(1).split(","):
            if k.strip():
                refs.append(k.strip())
    dup_labels = sorted({x for x in labels if labels.count(x) > 1})
    for lb in dup_labels:
        msg = (f"{C['TEX_LABEL_DUP']}{sep}{lb}" if lang == "zh" else f"{C['TEX_LABEL_DUP']}{sep}{lb}")
        issues.append(Issue("WARN", "TEX_LABEL_DUP", msg))
    lab_set, ref_set = set(labels), set(refs)
    for r in sorted(ref_set - lab_set):
        msg = (f"{C['TEX_REF_MISSING']}{sep}\\ref{{{r}}}" if lang == "zh" else f"{C['TEX_REF_MISSING']}{sep}\\ref{{{r}}}")
        issues.append(Issue("WARN", "TEX_REF_MISSING", msg))
    uncited_labels = sorted(lab_set - ref_set)
    if uncited_labels:
        msg_u = ("未在正文 \\ref 的 \\label（备用引用不判错）：" if lang == "zh" else "Labels never referenced via \\ref (informational only): ") + ", ".join(uncited_labels[:10])
        issues.append(Issue("INFO", "BIB_INFO", msg_u))

    # locate .bib files
    bib_files = []
    if bib_path:
        if not os.path.isfile(bib_path):
            raise DocError("missing", bib_path)
        bib_files = [bib_path]
    else:
        d = os.path.dirname(os.path.abspath(path))
        bib_files = sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".bib"))
    cites = set()
    for m in re.finditer(r"\\cite\w*\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}", src):
        for k in m.group(1).split(","):
            if k.strip():
                cites.add(k.strip())
    if not bib_files:
        msg_nb = (f"未在 .tex 同目录找到 .bib 文件（可用 --bib 指定），跳过文献 key 交叉核对；已检查 \\ref/\\label {len(ref_set)}/{len(lab_set)} 处"
                  if lang == "zh" else f"No .bib found next to the .tex file (pass --bib to specify one); BibTeX check skipped. Checked {len(ref_set)} ref(s) / {len(lab_set)} label(s)")
        issues.append(Issue("INFO", "BIB_INFO", msg_nb))
        return issues
    bib_entries, _blen = _parse_bib(bib_files, lang)
    bib_keys = set(bib_entries)
    for ck in sorted(cites - bib_keys):
        msg_c = (f"{C['BIB_CITE_MISSING']}{sep}\\cite{{{ck}}}（编译将显示为 [?]）" if lang == "zh" else f"{C['BIB_CITE_MISSING']}{sep}\\cite{{{ck}}} (compiles as undefined citation)")
        issues.append(Issue("FAIL", "BIB_CITE_MISSING", msg_c))
    for uk in sorted(bib_keys - cites):
        msg_u = (f"{C['BIB_UNCITED']}{sep}{uk}" if lang == "zh" else f"{C['BIB_UNCITED']}{sep}{uk}")
        issues.append(Issue("WARN", "BIB_UNCITED", msg_u))
    for k in sorted(bib_keys):
        ha, ht, hy = bib_entries[k]
        if not (ha and ht and hy):
            miss = []
            if not ha: miss.append("author")
            if not ht: miss.append("title")
            if not hy: miss.append("year")
            msg_f = (f"{C['BIB_ENTRY_FORMAT']}{sep}{k} 缺 {', '.join(miss)}" if lang == "zh" else f"{C['BIB_ENTRY_FORMAT']}{sep}{k} missing {', '.join(miss)}")
            issues.append(Issue("WARN", "BIB_ENTRY_FORMAT", msg_f))
    msg_b = (f".bib 条目 {len(bib_keys)} 条，正文去重引用 key {len(cites)} 个；\\label {len(lab_set)} 个，\\ref {len(ref_set)} 个"
             if lang == "zh" else f"{len(bib_keys)} bib entries, {len(cites)} distinct cited keys; {len(lab_set)} labels, {len(ref_set)} distinct refs")
    issues.append(Issue("INFO", "BIB_INFO", msg_b))
    return issues


def check_bib_refs_section(path, bib_path, lang):
    C = MSG[lang]["code"]
    sep = "：" if lang == "zh" else ": "
    bib_files = [bib_path] if bib_path else sorted(
        os.path.join(os.path.dirname(os.path.abspath(path)), f)
        for f in os.listdir(os.path.dirname(os.path.abspath(path))) if f.lower().endswith(".bib"))
    if not bib_files:
        return [Issue("INFO", "BIB_INFO", ("未检测到 .bib 文献库文件（.tex 的文献通常在 .bib 中维护）" if lang == "zh" else "No .bib bibliography file found next to the .tex file (LaTeX bibliographies are usually kept in .bib)."))]
    bib_entries, _ = _parse_bib(bib_files, lang)
    issues = []
    for k in sorted(bib_entries):
        ha, ht, hy = bib_entries[k]
        if not (ha and ht and hy):
            miss = [n for n, ok in (("author", ha), ("title", ht), ("year", hy)) if not ok]
            msg_f = (f"{C['BIB_ENTRY_FORMAT']}{sep}{k} 缺 {', '.join(miss)}" if lang == "zh" else f"{C['BIB_ENTRY_FORMAT']}{sep}{k} missing {', '.join(miss)}")
            issues.append(Issue("WARN", "BIB_ENTRY_FORMAT", msg_f))
    rinfo = (f".bib 共 {len(bib_entries)} 条（完整基本字段检查：author/title/year）" if lang == "zh" else f"{len(bib_entries)} .bib entries checked for basic fields (author/title/year)")
    issues.append(Issue("INFO", "BIB_INFO", rinfo))
    return issues


def Lpos(fid, ref_pos, lang):
    poss = ref_pos.get(fid, [])[:5]
    return f"引用位置 {poss}" if lang == "zh" else f"cited at paragraph(s) {poss}"


def expand_cite(s):
    out = set()
    parts = re.split(r"\s*[,，]\s*", s)
    for p in parts:
        m = re.match(r"^(\d+)\s*[-–—]\s*(\d+)$", p)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < a <= b and b - a <= 200:
                out.update(range(a, b + 1))
        elif p.isdigit():
            out.add(int(p))
    return out


def collect_ref_entries(lines):
    """提取文后条目并合并折行续行；兼容 [n]、文献区内「1. 」与已还原的 Word 自动编号。"""
    out = []  # [[num, first_ln, body], ...]
    in_refs = False
    has_refs_heading = any(l.level == 1 and classify_section(l.text) == "refs" for l in lines)
    last_idx = None
    for ln in lines:
        if ln.level and ln.level <= 2 and classify_section(ln.text) == "refs":
            in_refs = True
            last_idx = None
            continue
        if in_refs and ln.level == 1 and classify_section(ln.text) != "refs":
            in_refs = False
            last_idx = None
        m = re.match(r"^\s*\[(\d+)\]\s*(\S.*)$", ln.text)
        if m and (in_refs or not has_refs_heading):
            out.append([int(m.group(1)), ln, m.group(2)])
            last_idx = len(out) - 1
            continue
        m2 = re.match(r"^\s*(\d+)[.、)]\s+(\S.*)$", ln.text)
        if m2 and in_refs and ln.level == 0:
            out.append([int(m2.group(1)), ln, m2.group(2)])
            last_idx = len(out) - 1
            continue
        # APA / Harvard 等著者-出版年制无编号条目：含 (2023) 或 (n.d.) 即视为新条目起点
        if in_refs and ln.level == 0 and re.search(r"[（(](?:19|20)\d{2}[a-z]?[）)]|[（(]n\.d\.[）)]", ln.text):
            next_seq = (out[-1][0] + 1) if out else 1
            out.append([next_seq, ln, ln.text.strip()])
            last_idx = len(out) - 1
            continue
        if in_refs and last_idx is not None and ln.level == 0 and ln.sec == "refs":
            prev = out[last_idx]
            prev[2] = prev[2] + " " + ln.text
    return [(n, l, b) for n, l, b in out]


def _entry_title(body):
    # APA / Harvard: Author (2023). Article title. Journal... -> take text after "(year). " up to next period
    apa_m = re.search(r"[（(](?:19|20)\d{2}[a-z]?[）)]\.?\s+([^.]{4,200})", body)
    if apa_m:
        return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", apa_m.group(1).lower())
    q = re.search(r"[“\"]([^”\"]{4,})[”\"]", body)
    if q:
        t = q.group(1)
    else:
        mtype = re.search(r"\[(?:[A-Z]{1,2})(?:/[A-Z]{2})?\]", body)
        pre = body[:mtype.start()] if mtype else body
        t = pre.rsplit(". ", 1)[-1] if ". " in pre else pre
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", t.lower())


def check_refs(lines, lang, style):
    C = MSG[lang]["code"]
    issues = []
    entries = collect_ref_entries(lines)
    if not entries:
        issues.append(Issue("WARN", "REF_INFO", MSG[lang]["no_refs"]))
        return issues
    eff_style = style
    if eff_style == "auto":
        eff_style = "gb7714" if lang == "zh" else "ieee"
    seen_titles = {}
    type_rx = re.compile(r"\[(?:[A-Z]{1,2})(?:/[A-Z]{2})?\]")
    year_rx = re.compile(r"(?:19|20)\d{2}")
    ph_rx = re.compile(r"待补|待定|待核实|TODO|TBD|x{3,}|【需", re.I)
    for num, ln, body in entries:
        if ph_rx.search(body):
            pos_txt = f"段 {ln.pos}" if lang == "zh" else f"at para {ln.pos}"
            issues.append(Issue("FAIL", "REF_PLACEHOLDER", f"{C['REF_PLACEHOLDER']}{'：' if lang == 'zh' else ': '}[{num}] {pos_txt}", [f"  {body[:80]}"]))
        if eff_style == "gb7714":
            miss = []
            if not type_rx.search(body):
                miss.append("文献类型标识 [J]/[D]/[M]/[EB/OL] 等")
            if not year_rx.search(body):
                miss.append("出版年份")
            if miss:
                issues.append(Issue("FAIL", "REF_FORMAT", f"{C['REF_FORMAT']}：[{num}] 缺 {'、'.join(miss)}", [f"  {body[:80]}"]))
        elif eff_style in ("apa", "harvard"):
            has_year = bool(year_rx.search(body)) or bool(re.search(r"n\.d\.", body, re.I))
            if not has_year:
                msg_m = (f"{C['REF_FORMAT']}：第 {num} 条缺出版年份（未出版可标注 n.d.）" if lang == "zh"
                         else f"{C['REF_FORMAT']}: entry {num} missing year (use n.d. if undated)")
                issues.append(Issue("FAIL", "REF_FORMAT", msg_m, [f"  {body[:80]}"]))
            if len(body.strip()) < 15:
                msg_s = (f"{C['REF_FORMAT']}：第 {num} 条内容过短，疑似不完整条目" if lang == "zh"
                         else f"{C['REF_FORMAT']}: entry {num} is too short to be a complete reference")
                issues.append(Issue("WARN", "REF_STYLE_WARN", msg_s, [f"  {body[:80]}"]))
        else:
            if not year_rx.search(body):
                issues.append(Issue("FAIL", "REF_FORMAT", f"{C['REF_FORMAT']}{'：' if lang == 'zh' else ': '}[{num}] missing year", [f"  {body[:80]}"]))
            if not re.search(r'["“][^"”]{4,}["”]', body):
                issues.append(Issue("WARN", "REF_STYLE_WARN", f"{C['REF_STYLE_WARN']}：[{num}] quoted article title not found", [f"  {body[:80]}"]))
        nt = _entry_title(body)
        if len(nt) >= 6:
            if nt in seen_titles:
                andor = "与" if lang == "zh" else "and"
                issues.append(Issue("FAIL", "REF_DUPLICATE", f"{C['REF_DUPLICATE']}{'：' if lang == 'zh' else ': '}[{seen_titles[nt]}] {andor} [{num}]"))
            else:
                seen_titles[nt] = num
    rinfo = (f"共 {len(entries)} 条（格式规则 {eff_style}）" if lang == "zh" else f"{len(entries)} entries (style rule: {eff_style})")
    issues.append(Issue("INFO", "REF_INFO", f"{C['REF_INFO']}{'：' if lang == 'zh' else ': '}{rinfo}"))
    return issues


def _norm_h(s):
    s = re.sub(r"^(第[一二三四五六七八九十百0-9]+章\s*|\d+(?:\.\d+)*\s*)", "", s.strip())
    s = re.sub(r"[\s\u3000:：,，、·\-—（）()\[\]]+", "", s.lower())
    return s


CHAIN_STAGES = [
    ("绪论/背景", "Introduction", re.compile(r"(绪论|引言|研究背景|introduction|background)", re.I)),
    ("总体方案", "System Design", re.compile(r"(总体方案|方案设计|系统方案|overall|system\s+design|system\s+architecture)", re.I)),
    ("硬件设计", "Hardware Design", re.compile(r"(硬件设计|电路设计|hardware)", re.I)),
    ("软件设计", "Software Design", re.compile(r"(软件设计|程序设计|算法设计|software|firmware)", re.I)),
    ("系统测试", "Testing", re.compile(r"(系统测试|测试与分析|试验与测试|testing|tests?|experiments?)", re.I)),
    ("总结结论", "Conclusion", re.compile(r"(总结与展望|结论|总结|conclusion)", re.I)),
]


def check_structure(lines, lang, template_lines):
    C = MSG[lang]["code"]
    issues = []
    h1 = [(ln.text, ln.pos) for ln in lines if ln.level == 1 and classify_section(ln.text) not in ("abstract", "refs")]
    # 若用户只贴了一段无标题正文，h1 为空也如实输出 INFO
    outline_str = " / ".join(t for t, _ in h1) or (lang == "zh" and "（未识别到一级标题）" or "(no level-1 headings detected)")
    sep = "：" if lang == "zh" else ": "
    issues.append(Issue("INFO", "TPL_INFO", f"{C['TPL_INFO']}{sep}{outline_str}"))
    found = [(z if lang == "zh" else en) for z, en, rx in CHAIN_STAGES if any(rx.search(t) for t, _ in h1)]
    missing = [(z if lang == "zh" else en) for z, en, _rx in CHAIN_STAGES if (z if lang == "zh" else en) not in found]
    jsep = "、" if lang == "zh" else ", "
    lsep = "；" if lang == "zh" else "; "
    issues.append(Issue("INFO", "CHAIN_INFO", MSG[lang]["chain_found"].format(found=jsep.join(found) or "-") + lsep +
                        MSG[lang]["chain_missing"].format(missing=jsep.join(missing) or "-")))
    if template_lines is not None:
        th1 = [ln.text for ln in template_lines if ln.level == 1 and classify_section(ln.text) not in ("abstract", "refs")]
        draft_norms = [_norm_h(t) for t, _ in h1]
        miss_tpl = []
        for t in th1:
            nt = _norm_h(t)
            if nt and not any(nt in d or d in nt for d in draft_norms if d):
                miss_tpl.append(t)
        if miss_tpl:
            issues.append(Issue("FAIL", "TPL_MISSING", f"{C['TPL_MISSING']}{sep}" + ("、" if lang == "zh" else ", ").join(miss_tpl)))
        else:
            issues.append(Issue("INFO", "TPL_INFO", MSG[lang]["tpl_ok"]))
    return issues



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


def check_baseline(lines, baseline_items, lang):
    records = []
    for ln in lines:
        pos = (f"行 {ln.pos}" if lang == "zh" else f"line {ln.pos}")
        records.append((ln.sec, pos, re.sub(r"\*\*", "", ln.text)))
    scope = "摘要/测试章节" if lang == "zh" else "abstract/testing sections"
    C = MSG[lang]["code"]
    raw = bl_evaluate(baseline_items, records, {"abstract", "test"}, scope, lang, C)
    out = []
    for lv, c, m, det in raw:
        out.append(Issue(lv, c, m, det))
    return out


SEC_TITLES_KEYS = ("spec", "xref", "refs", "structure", "layout", "baseline")


def _twips_cm(v):
    try:
        return round(int(v) / 566.929, 2)
    except (TypeError, ValueError):
        return None


def _docx_sect_info(zf):
    try:
        root = ET.fromstring(zf.read("word/document.xml"))
    except ET.ParseError:
        raise DocError("bad_docx", "document.xml")
    sects = root.findall(".//" + W + "sectPr")
    info = {"pgSz": None, "mar": {}}
    for s in sects:
        m = s.find(W + "pgMar")
        if m is not None:
            info["mar"] = {k: _twips_cm(m.get(W + k)) for k in ("top", "right", "bottom", "left")}
    if sects:
        sz = sects[-1].find(W + "pgSz")
        if sz is not None:
            info["pgSz"] = (_twips_cm(sz.get(W + "w")), _twips_cm(sz.get(W + "h")))
    return info


def _base_font_size_halfpt(zf):
    if "word/styles.xml" not in zf.namelist():
        return None
    try:
        root = ET.fromstring(zf.read("word/styles.xml"))
    except ET.ParseError:
        return None
    for st in root.findall(W + "style"):
        sid = st.get(W + "styleId") or ""
        nm = st.find(W + "name")
        nv = (nm.get(W + "val") if nm is not None else "") or ""
        if sid == "Normal" or nv in ("Normal", "正文", "Body Text"):
            sz = st.find("./" + W + "rPr/" + W + "sz")
            if sz is not None:
                try:
                    return int(sz.get(W + "val"))
                except (TypeError, ValueError):
                    pass
    dd = root.find("./" + W + "docDefaults/" + W + "rPrDefault/" + W + "rPr/" + W + "sz")
    if dd is not None:
        try:
            return int(dd.get(W + "val"))
        except (TypeError, ValueError):
            return None
    return None


def check_layout(path, lines, template=None, lang=DEFAULT_LANG):
    """可选版面与图/表对象配对检查（仅 INFO/WARN；学校规范不同，不硬判 FAIL）。"""
    C = MSG[lang]["code"]
    sep = "：" if lang == "zh" else ": "
    if not path.lower().endswith(".docx"):
        msg_sk = (C["LAYOUT_SKIP"] + "：传入 .md/.txt 时请只对版面项做人工 Word 核对"
                  if lang == "zh" else C["LAYOUT_SKIP"] + ": run this check on the exported .docx file")
        return [Issue("INFO", "LAYOUT_SKIP", msg_sk)]
    issues = []
    try:
        zf = zipfile.ZipFile(path)
    except Exception:
        raise DocError("bad_docx", path)
    with zf:
        if "word/document.xml" not in zf.namelist():
            raise DocError("bad_docx", path)
        try:
            root = ET.fromstring(zf.read("word/document.xml"))
        except ET.ParseError:
            raise DocError("bad_docx", path)
        sect_info = _docx_sect_info(zf)
        base_sz = _base_font_size_halfpt(zf)
        smap = _style_levels(zf)

    sz_v = sect_info["pgSz"]
    pg_txt = f"{sz_v[0]:.1f}x{sz_v[1]:.1f}cm" if sz_v and sz_v[0] and sz_v[1] else "n/a"
    if sz_v and sz_v[0] and sz_v[1]:
        a4 = (abs(sz_v[0] - 21.0) <= 0.4 and abs(sz_v[1] - 29.7) <= 0.4) or (abs(sz_v[0] - 29.7) <= 0.4 and abs(sz_v[1] - 21.0) <= 0.4)
        if not a4:
            issues.append(Issue("WARN", "PAGE_SIZE_WARN", f"{C['PAGE_SIZE_WARN']}{sep}{pg_txt}（标准 A4 约 21.0×29.7cm）" if lang == "zh" else f"{C['PAGE_SIZE_WARN']}{sep}{pg_txt} (A4 is about 21.0x29.7cm)"))
    mar = sect_info["mar"]
    tight = {k: v for k, v in mar.items() if v is not None and v < 1.5}
    if tight:
        vals = ", ".join(f"{k}={v}cm" for k, v in tight.items())
        issues.append(Issue("WARN", "PAGE_MARGIN_TIGHT", f"{C['PAGE_MARGIN_TIGHT']}{sep}{vals}"))

    # 模板页边距对照（仅当模板也是可解析页边距的 .docx）
    tpl_cmp_note = ""
    if template:
        if template.lower().endswith(".docx") and os.path.isfile(template):
            try:
                with zipfile.ZipFile(template) as tzf:
                    tmar = _docx_sect_info(tzf)["mar"] if "word/document.xml" in tzf.namelist() else {}
                diffs = []
                for k in ("top", "right", "bottom", "left"):
                    a, b = mar.get(k), tmar.get(k)
                    if a is not None and b is not None and abs(a - b) > 0.5:
                        diffs.append(f"{k}: {a}cm vs 模板 {b}cm" if lang == "zh" else f"{k}: {a}cm vs template {b}cm")
                if diffs:
                    issues.append(Issue("WARN", "PAGE_MARGIN_DIFF", f"{C['PAGE_MARGIN_DIFF']}{sep}" + ("；".join(diffs) if lang == "zh" else "; ".join(diffs))))
            except Exception:  # noqa: BLE001 模板损坏不应让主稿版面检查崩溃为未捕获异常
                tpl_cmp_note = ("（模板页边距读取失败，未做模板对比）" if lang == "zh" else " (template margins unreadable; skipped comparison)")
        else:
            tpl_cmp_note = ("（模板非 .docx 或不存在，未做页边距对比）" if lang == "zh" else " (template is not .docx or missing; skipped margin comparison)")

    body = root.find(W + "body")
    if body is None:
        body = root
    blocks = []
    p_idx = 0
    cur_sec = "body"
    for child in list(body):
        if child.tag == W + "p":
            txt = "".join(t.text or "" for t in child.iter(W + "t")).strip()
            lvl = _para_level(child, smap) if txt else 0
            if txt:
                p_idx += 1
                if lvl and lvl <= 2:
                    new_s = classify_section(txt)
                    cur_sec = new_s if new_s else ("body" if lvl == 1 else cur_sec)
            szs = {}
            for r in child.findall(W + "r"):
                rt = "".join(t.text or "" for t in r.iter(W + "t"))
                if not rt:
                    continue
                sz_el = r.find("./" + W + "rPr/" + W + "sz")
                if sz_el is not None:
                    try:
                        szv = int(sz_el.get(W + "val"))
                    except (TypeError, ValueError):
                        szv = base_sz
                else:
                    szv = base_sz
                if szv is not None:
                    szs[szv] = szs.get(szv, 0) + len(rt)
            dom_sz = max(szs.items(), key=lambda kv: kv[1])[0] if szs else base_sz
            has_img = bool(child.findall(".//" + W + "drawing") or child.findall(".//" + W + "pict"))
            blocks.append({"kind": "p", "txt": txt, "lvl": lvl, "has_img": has_img,
                           "sz": dom_sz, "pos": p_idx, "sec": cur_sec})
        elif child.tag == W + "tbl":
            ttxt = " ".join("".join(t.text or "" for t in tr.iter(W + "t")).strip() for tr in child.findall(".//" + W + "tr"))
            blocks.append({"kind": "tbl", "txt": ttxt.strip(), "lvl": 0, "has_img": False,
                           "sz": None, "pos": p_idx, "sec": cur_sec})

    # 正文显式字号混杂（要求样本足够，避免单章零星符号误报）
    if base_sz is not None:
        elig, mism = 0, []
        for b in blocks:
            if b["kind"] != "p" or b["lvl"] != 0 or b["sec"] == "refs" or len(b["txt"]) < 15:
                continue
            if is_caption_text(b["txt"]) is not None or re.match(r"^\[\d+\]", b["txt"]):
                continue
            elig += 1
            if b["sz"] is not None and b["sz"] != base_sz:
                mism.append(b["pos"])
        if elig >= 5 and len(mism) >= 3 and len(mism) / elig >= 0.2:
            issues.append(Issue("WARN", "BODY_FONT_MIX",
                (f"{C['BODY_FONT_MIX']}{sep}{len(mism)}/{elig} 个正文段落在基准 {base_sz/2:g}pt 之外（示例段 {mism[:8]}）" if lang == "zh"
                 else f"{C['BODY_FONT_MIX']}{sep}{len(mism)}/{elig} body paragraphs differ from base {base_sz/2:g}pt (e.g. paras {mism[:8]})")))

    # 图题/表题位置与附近对象配对（非空块序列上窗口匹配）
    seq = [i for i, b in enumerate(blocks) if b["kind"] == "tbl" or b["txt"] or b["has_img"]]
    pos_in_seq = {bi: k for k, bi in enumerate(seq)}
    ok_fig = ok_tab = n_fig = n_tab = 0
    for bi in seq:
        b = blocks[bi]
        if b["kind"] != "p" or b["sec"] == "refs":
            continue
        kind = is_caption_text(b["txt"])
        if kind is None:
            continue
        k = pos_in_seq[bi]
        prevs = [blocks[x] for x in reversed(seq[:k]) if blocks[x]["kind"] == "p" or blocks[x]["kind"] == "tbl"][:3]
        afters = [blocks[x] for x in seq[k + 1:]][:3]
        is_fig = kind in ("图", "Figure", "Fig.")
        if is_fig:
            n_fig += 1
            if any(pb["has_img"] for pb in prevs[:3]):
                ok_fig += 1
            elif any(nb["has_img"] for nb in afters[:2]):
                tail = f"（题注段 {b['pos']}）" if lang == "zh" else f" (caption para {b['pos']})"
                issues.append(Issue("WARN", "FIG_CAP_ABOVE", f"{C['FIG_CAP_ABOVE']}{sep}{b['txt'][:30]}{tail}"))
            else:
                tail = f"（题注段 {b['pos']}，若图在浮动文本框且锚点较远请人工核对）" if lang == "zh" else f" (caption para {b['pos']}; check manual anchor placement)"
                issues.append(Issue("WARN", "FIG_NO_IMG", f"{C['FIG_NO_IMG']}{sep}{b['txt'][:30]}{tail}"))
        else:
            n_tab += 1
            if any(nb["kind"] == "tbl" for nb in afters[:3]):
                ok_tab += 1
            elif any(pb["kind"] == "tbl" for pb in prevs[:2]):
                tail = f"（题注段 {b['pos']}）" if lang == "zh" else f" (caption para {b['pos']})"
                issues.append(Issue("WARN", "TAB_CAP_BELOW", f"{C['TAB_CAP_BELOW']}{sep}{b['txt'][:30]}{tail}"))
            else:
                tail = f"（题注段 {b['pos']}）" if lang == "zh" else f" (caption para {b['pos']})"
                issues.append(Issue("WARN", "TAB_NO_TBL", f"{C['TAB_NO_TBL']}{sep}{b['txt'][:30]}{tail}"))

    mstr = ", ".join(f"{k}={mar.get(k)}cm" for k in ("top", "right", "bottom", "left") if mar.get(k) is not None)
    if lang == "zh":
        summary = f"纸型 {pg_txt}；页边距 {mstr or '未读取'}；图题配对 {ok_fig}/{n_fig}，表题配对 {ok_tab}/{n_tab}{tpl_cmp_note}"
    else:
        summary = f"Page {pg_txt}; margins {mstr or 'n/a'}; figure pairing {ok_fig}/{n_fig}, table pairing {ok_tab}/{n_tab}{tpl_cmp_note}"
    issues.append(Issue("INFO", "LAYOUT_INFO", f"{C['LAYOUT_INFO']}{sep}{summary}"))
    return issues


def build_report(paths, checks, template=None, lang=DEFAULT_LANG, style="auto", bib_path="", baseline_path=""):
    baseline_items = None
    if baseline_path:
        try:
            baseline_items = bl_load(baseline_path)
        except ValueError as e:
            raise DocError("generic", "baseline: " + str(e))
    tpl_lines = load_lines(template, lang) if template and not template.lower().endswith(".tex") else (
        load_lines(template, lang) if template else None)
    file_reports = []
    total_fail = total_warn = total_info = 0
    for path in paths:
        lines = load_lines(path, lang)
        secs = {}
        counts = {"FAIL": 0, "WARN": 0, "INFO": 0}
        is_tex = path.lower().endswith(".tex")
        eff_style = style
        if is_tex and eff_style == "auto":
            eff_style = "bibtex"
        for key in SEC_TITLES_KEYS:
            if key not in checks:
                continue
            if key == "baseline":
                if baseline_items is None:
                    continue
                iss = check_baseline(lines, baseline_items, lang)
            elif key == "spec":
                iss = check_spec(lines, lang)
            elif key == "xref":
                if is_tex:
                    iss = check_tex_xref(path, bib_path, lang)
                else:
                    iss = check_xref(lines, lang, style=style)
            elif key == "refs":
                if is_tex:
                    iss = check_bib_refs_section(path, bib_path, lang)
                else:
                    iss = check_refs(lines, lang, style)
            elif key == "structure":
                iss = check_structure(lines, lang, tpl_lines)
            else:
                iss = check_layout(path, lines, template, lang)
            for i in iss:
                counts[i.level] += 1
            secs[key] = [{"level": i.level, "code": i.code, "msg": i.msg, "detail": i.detail} for i in iss]
        total_fail += counts["FAIL"]
        total_warn += counts["WARN"]
        total_info += counts["INFO"]
        file_reports.append({"file": disp_path(path), "counts": counts, "sections": secs})
    summary = {"fail": total_fail, "warn": total_warn, "info": total_info}
    return {"summary": summary, "files": file_reports}, summary


def format_text(rep, lang):
    L = MSG[lang]
    lines = [f"# {L['title']}", ""]
    for fr in rep["files"]:
        lines.append(f"## {L['file']}: {fr['file']}")
        for sec, items in fr["sections"].items():
            lines.append(f"### {L['sec'][sec]}")
            for it in items:
                lines.append(f"- [{it['level']}][{it['code']}] {it['msg']}")
                for d in it["detail"]:
                    lines.append(d)
        lines.append("")
    s = rep["summary"]
    lines.append(L["summary"].format(fail=s["fail"], warn=s["warn"], info=s["info"]))
    return "\n".join(lines) + "\n"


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
    ap = argparse.ArgumentParser(description="毕业论文离线一致性核查 / Offline thesis consistency checker (stdlib only)")
    ap.add_argument("files", nargs="*", help=".docx/.md/.txt/.tex 论文或章节文件路径")
    ap.add_argument("--demo", action="store_true", help="对随包合成演示样例 examples/demo_thesis.md 跑一遍（退出码 0）")
    ap.add_argument("--template", default="", help="学校模板 .docx/.md/.txt（核对一级必需章节）")
    ap.add_argument("--baseline", default="", help="追溯指标基线（trace_check --export-baseline 导出的 .json，或追溯矩阵 .csv/.md 路径，或 trace_check JSON 报告）；自动并入 baseline 检查项")
    ap.add_argument("--checks", default="spec,xref,refs,structure", help="逗号分隔检查项：spec,xref,refs,structure,layout,baseline（传 --baseline 时自动加入 baseline）")
    ap.add_argument("--style", default="auto", choices=["auto", "gb7714", "ieee", "apa", "harvard"], help="参考文献格式规则（著者-出版年制选 apa 或 harvard；.tex 自动按 .bib 核对）")
    ap.add_argument("--bib", default="", help="可选 .bib 文件路径（用于 .tex 文献交叉核对；留空自动查找 .tex 同目录 .bib）")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="开启后 WARN 也计入退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="输入异常时打印完整异常堆栈（调试用）")
    args = ap.parse_args(argv)
    lang = args.lang
    L = MSG[lang]
    try:
        checks = [c.strip() for c in args.checks.split(",") if c.strip()]
        bad = [c for c in checks if c not in SEC_TITLES_KEYS]
        if bad:
            raise DocError("bad_check", ",".join(bad))
        if not checks:
            raise DocError("bad_check", "empty")
        if args.baseline and "baseline" not in checks:
            checks.append("baseline")
        paths = list(args.files)
        if args.demo:
            demo_src = DEMO_FILE
            if args.lang == "en":
                alt = os.path.join(os.path.dirname(DEMO_FILE), "demo_thesis_en.md")
                if os.path.isfile(alt):
                    demo_src = alt
            demo_abs = os.path.normpath(demo_src)
            paths.insert(0, demo_abs)
        if not paths:
            # 无参调用等同于 --demo，保证装完即可零自备文件首跑
            paths = [os.path.normpath(DEMO_FILE)]
        bib_inputs = []
        if not args.bib:
            for _p in paths:
                _d = os.path.dirname(os.path.abspath(_p))
                if os.path.isdir(_d):
                    bib_inputs.extend(os.path.join(_d, _f) for _f in os.listdir(_d) if _f.lower().endswith('.bib'))
        _guard_out(args.out, list(paths) + [args.template, args.baseline, args.bib] + bib_inputs, args.force, err_cls=DocError)
        rep, summ = build_report(paths, checks, template=args.template or None, lang=lang, style=args.style, bib_path=args.bib, baseline_path=args.baseline)
        rc = 1 if (summ["fail"] > 0 or (args.strict and summ["warn"] > 0)) else 0
        text = json.dumps(rep, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else format_text(rep, lang)
        if args.out:
            atomic_write(args.out, text)
            if args.format != "json":
                text += f"\n[OUT] {os.path.abspath(args.out)}\n"
        sys.stdout.write(text)
        return rc
    except DocError as e:
        if getattr(e, 'kind', '') in ('out_source', 'out_exists') and not getattr(args, 'debug', False):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + L[e.kind].format(p=e.detail) + '\n')
            return 2
        code = e.kind
        if code == "missing":
            msg = L["err_missing"].format(p=e.detail)
        elif code == "ext":
            msg = L["err_ext"].format(p=e.detail)
            if e.detail.lower().endswith(".pdf"):
                msg += "\n" + L["err_pdf_hint"]
        elif code == "bad_docx":
            msg = L["err_broken_docx"].format(p=e.detail)
        elif code == "encoding":
            msg = L["err_encoding"].format(p=e.detail)
        elif code == "empty":
            msg = L["err_empty"].format(p=e.detail)
        elif code == "bad_check":
            msg = L["err_bad_check"].format(c=e.detail)
        else:
            msg = L["err_generic"].format(e=e.detail)
        if args.debug:
            raise
        sys.stderr.write("[ERROR] " + msg + "\n" + L["fix_example"] + "\n")
        return 2
    except Exception as e:  # 兜底：用户友好退出而非裸 traceback
        if args.debug:
            raise
        sys.stderr.write("[ERROR] " + L["err_generic"].format(e=f"{type(e).__name__}: {e}") + "\n" + L["fix_example"] + "\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
