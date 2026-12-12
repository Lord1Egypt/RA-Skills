#!/usr/bin/env python3
"""深知公文写作 - 国标格式硬校验（GB/T 9704-2012）。

只做可自动判定的国标项，不评价写作质量：
  F1 层级序数与本层字体（7.3.3）：一、/（一）/1./（1） 及 黑体/楷体/仿宋
  F2 成文日期（7.3.5.4）：阿拉伯数字、年份全称、月日不编虚位
  F3 附注（7.3.6）：成文日期下一行、左空二字、全角圆括号
  F4 标题回行（7.3.1）：一行或多行、词意完整、梯形/菱形（不设行数阈值）
  F5 落款（7.3.5.2）：无章件正文下空一行、署名右空二字；有章件（7.3.5.1）由印章位置
     约束，无法从 docx 自动计算，不做硬校验
  F6 关键位置占位（落款单位/成文日期/标题/联系人含 ×× 等）→ 错误，阻断
  F7 正文其它占位 → 仅提示，不阻断

用法：
  python3 scripts/format_check.py <正文.md|正文.txt|正文.docx> [--seal auto|yes|no]
  python3 scripts/format_check.py <file> --json

输出：问题清单；有错误时打印 [FORMAT-FAIL] 并 exit 1，否则 [FORMAT-PASS] exit 0。
本脚本属产品侧校验，不修改内核脚本，不自动改写正文。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------- 条款 ----------
RULE_NAMES = {
    "7.3.1": "标题回行",
    "7.3.3": "层级序数与层级字体",
    "7.3.5.2": "无章件落款",
    "7.3.5.4": "成文日期数字",
    "7.3.6": "附注编排",
    "placeholder": "关键位置占位",
}

LEVEL1 = re.compile(r"^([一二三四五六七八九十]+)、")
LEVEL2 = re.compile(r"^（([一二三四五六七八九十]+)）")
LEVEL3 = re.compile(r"^(\d+)\.")
LEVEL4 = re.compile(r"^（(\d+)）")
BAD_ORDER_FORM = re.compile(r"^\d+、")            # 应用 1. 而非 1、
BAD_HALF_PAREN = re.compile(r"^\(([一二三四五六七八九十]+|\d+)\)")  # 半角括号
# 宽匹配：形如「××××年××月××日」「2026年12月××日」「XXXX年XX月XX日」「〔待补充〕年…」的日期行。
# 用于"日期行识别失败"时判定是否占位——不能因为 DATE_RE 不匹配就静默跳过（审核条件 1）。
DATE_LOOSE_RE = re.compile(r"^\s*.{0,8}?年.{0,6}?月.{0,6}?日\s*$")
DATE_ALT_RE = re.compile(
    r"^\s*[0-9×Xx〇零一二三四五六七八九十]{1,4}\s*[-/．.年]\s*"
    r"[0-9×Xx〇零一二三四五六七八九十]{1,2}\s*[-/．.月]\s*"
    r"[0-9×Xx〇零一二三四五六七八九十]{1,2}\s*[日号]?\s*$")
DATE_RE = re.compile(r"^\s*(\d{0,4}|[〇零一二三四五六七八九]{2,4})\s*年\s*([\d〇零一二三四五六七八九十]{1,2})\s*月\s*([\d〇零一二三四五六七八九十]{1,2})\s*日\s*$")
CONTACT_NOTE_RE = re.compile(r"^[（(]?\s*联系人\s*[:：]")
PLACEHOLDER_RE = re.compile(r"×{2,}|X{2,}|x{2,}|〔待[^〕]*〕|【待[^】]*】|\bTODO\b")
SIGN_ORG_TAIL = ("政府", "办公室", "办公厅", "委员会", "局", "街道", "办事处", "公司", "中心", "学校", "医院", "处", "科", "部", "厅", "院", "所", "站", "队", "社", "会")
CN_NUM = "一二三四五六七八九十"
# 15 种法定公文（含复函/提醒函）关键字：只有法定公文才硬性要求成文日期与发文机关署名；
# 发言/总结/方案等事务文书缺落款不判 error（GB/T 9704-2012 适用范围为党政机关公文）。
LEGAL_DOCTYPES = ("决议", "决定", "命令", "公报", "公告", "通告", "意见", "通知", "通报",
                  "报告", "请示", "批复", "议案", "复函", "提醒函", "函", "纪要")
# 事务文书排除词（复审观察 1）：这些标题虽含「报告/函」，但属事务类而非 15 种法定公文，
# 命中即按事务文书处理（缺落款不判 error），避免"升格"误判。
# 注意：同时含「通知/请示/批复…」等强法定词时仍按法定公文（如"关于印发《方案》的通知"）。
TRANSACTION_TAIL = ("调研报告", "工作总结报告", "述职报告", "工作总结", "工作总结",
                    "邀请函", "实施方案", "方案", "总结", "发言", "讲话")
STRONG_LEGAL = ("通知", "请示", "批复", "通报", "通告", "公告", "决定", "决议", "命令", "公报", "议案", "纪要")


@dataclass
class Finding:
    level: str          # error / warn / info
    rule: str           # 条款号或 placeholder
    line: int           # 1-based 行号（docx 为段序号）
    message: str
    advice: str
    sample: str = ""


@dataclass
class Structure:
    lines: list = field(default_factory=list)
    title_lines: list = field(default_factory=list)
    title_start: int = -1
    recipient_idx: int = -1
    signature_idx: int = -1
    date_idx: int = -1
    note_idx: int = -1
    body_start: int = -1
    body_end: int = -1
    is_legal: bool = False


# ---------- 读取 ----------
def read_plain(path: Path) -> list:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(enc).splitlines()
        except UnicodeDecodeError:
            continue
    return raw.decode("gb18030", errors="replace").splitlines()


def read_docx(path: Path):
    """返回 (段落文本列表, 段落格式列表, 是否含图片)。缺 python-docx 时抛 RuntimeError。"""
    try:
        from docx import Document  # type: ignore
        from docx.oxml.ns import qn  # type: ignore
    except ImportError as exc:  # pragma: no cover - 环境缺库时降级
        raise RuntimeError("未安装 python-docx，无法校验 .docx 字体与缩进（可先转 .md/.txt）") from exc
    doc = Document(str(path))
    texts, metas = [], []
    for para in doc.paragraphs:
        texts.append(para.text)
        fonts = []
        for run in para.runs:
            name = run.font.name
            ea = None
            try:
                rpr = run._element.rPr
                if rpr is not None and rpr.rFonts is not None:
                    ea = rpr.rFonts.get(qn("w:eastAsia"))
            except Exception:  # noqa: BLE001 - 字体属性缺失按未标注处理
                ea = None
            # 中文字体优先取 eastAsia 标注；仅有西文字体名时保留原名供诊断
            fonts.append((ea or name or "").strip())
        pf = para.paragraph_format
        indent_chars = None
        try:
            ppr = para._p.pPr
            if ppr is not None and ppr.ind is not None:
                raw = ppr.ind.get(qn("w:firstLineChars"))
                if raw:
                    indent_chars = int(raw) / 100.0
        except Exception:  # noqa: BLE001 - 缩进属性缺失按未设置处理
            indent_chars = None
        metas.append({
            "fonts": [f for f in fonts if f],
            "alignment": str(pf.alignment) if pf.alignment is not None else "",
            "right_indent_pt": pf.right_indent.pt if pf.right_indent is not None else None,
            "first_line_indent_pt": pf.first_line_indent.pt if pf.first_line_indent is not None else None,
            "first_line_indent_chars": indent_chars,
        })
    has_image = bool(getattr(doc, "inline_shapes", []))
    return texts, metas, has_image


# ---------- 结构识别 ----------
def _is_blank(s: str) -> bool:
    return not s.strip()


def _looks_org(s: str) -> bool:
    t = s.strip()
    if not (2 <= len(t) <= 40):
        return False
    if t.endswith(("。", "；", "，", "：", ":", "、", "）", ")")):
        return False
    if "：" in t or ":" in t:
        return False
    return t.endswith(SIGN_ORG_TAIL)


def detect_structure(lines: list) -> Structure:
    st = Structure(lines=lines)
    n = len(lines)

    # 成文日期：取最后一个匹配行
    for i in range(n - 1, -1, -1):
        if DATE_RE.match(lines[i]):
            st.date_idx = i
            break

    # 附注：成文日期之后（或文末）的联系人行
    if st.date_idx >= 0:
        for j in range(st.date_idx + 1, min(n, st.date_idx + 4)):
            if CONTACT_NOTE_RE.match(lines[j].strip()):
                st.note_idx = j
                break

    # 日期行兜底（审核条件 1/2）：DATE_RE 不匹配但形似日期行的行（多为整行占位）记为 date_idx，
    # 避免"日期行不进关键位 → 占位不报错 → 署名识别整段跳过"的静默漏检。
    if st.date_idx < 0:
        checked = 0
        for i in range(n - 1, -1, -1):
            line = lines[i]
            if _is_blank(line):
                continue
            checked += 1
            if checked > 4:
                break
            compact = line.strip()
            dateish_placeholder = (
                PLACEHOLDER_RE.search(compact) is not None
                and len(compact) <= 20
                and re.search(r"年.{0,8}月.{0,8}日", compact) is not None
            )
            if DATE_LOOSE_RE.match(line) or DATE_ALT_RE.match(line) or dateish_placeholder:
                st.date_idx = i
                break
            if CONTACT_NOTE_RE.match(line.strip()) or _looks_org(line):
                continue  # 跳过尾部附注/署名，继续向上找日期行
            break

    # 署名：成文日期之前最近的非空、像机关名的行
    if st.date_idx >= 0:
        for i in range(st.date_idx - 1, max(-1, st.date_idx - 6), -1):
            if _is_blank(lines[i]):
                continue
            if CONTACT_NOTE_RE.match(lines[i].strip()):
                continue
            if _looks_org(lines[i]):
                st.signature_idx = i
            break

    # 主送机关：标题区之后、行尾为全角冒号的短行
    body_anchor = st.signature_idx if st.signature_idx >= 0 else (st.date_idx if st.date_idx >= 0 else n)
    for i in range(0, body_anchor):
        s = lines[i].strip()
        if not s:
            continue
        if s.endswith("：") and 2 <= len(s) <= 60 and not LEVEL1.match(s) and not LEVEL2.match(s):
            st.recipient_idx = i
            break

    # 标题区：首个非空行 ~ 主送机关前（无主送时为署名/日期前）
    first = 0
    while first < n and _is_blank(lines[first]):
        first += 1
    st.title_start = first
    if st.recipient_idx >= 0:
        title_end = st.recipient_idx
    else:
        # 无主送机关（如总结/发言）时，标题=首个非空段：连续非空行，最多 4 行
        title_end = first
        while title_end < min(n, first + 4) and not _is_blank(lines[title_end]):
            title_end += 1
    st.title_lines = [lines[i].strip() for i in range(first, title_end) if not _is_blank(lines[i])]

    st.body_start = (st.recipient_idx + 1) if st.recipient_idx >= 0 else title_end
    st.body_end = st.signature_idx if st.signature_idx >= 0 else (st.date_idx if st.date_idx >= 0 else n)
    title_text = "".join(st.title_lines).replace(" ", "").replace("　", "")
    # 先判事务类排除词（优先），再判法定公文关键字（复审观察 1：防止"调研报告/邀请函"等升格）
    transaction_hit = any(k in title_text for k in TRANSACTION_TAIL)
    strong_legal_hit = any(k in title_text for k in STRONG_LEGAL)
    st.is_legal = (not (transaction_hit and not strong_legal_hit)) and any(k in title_text for k in LEGAL_DOCTYPES)
    return st


# ---------- F6 / F7 占位 ----------
def check_placeholders(st: Structure) -> list:
    out = []
    key_idx = set()
    key_idx.update(range(0, st.title_start + len(st.title_lines)))
    if st.signature_idx >= 0:
        key_idx.add(st.signature_idx)
    if st.date_idx >= 0:
        key_idx.add(st.date_idx)
    for j in range(st.date_idx + 1, min(len(st.lines), (st.note_idx if st.note_idx >= 0 else st.date_idx) + 2)):
        if CONTACT_NOTE_RE.match(st.lines[j].strip()):
            key_idx.add(j)
    for i, line in enumerate(st.lines):
        hits = PLACEHOLDER_RE.findall(line)
        if not hits:
            continue
        if i in key_idx:
            out.append(Finding("error", "placeholder", i + 1,
                               f"关键位置出现占位：{'/'.join(hits[:3])}",
                               "标题、发文机关署名、成文日期、联系人不得留 ×× 占位，必须补实或改写措辞。",
                               line.strip()[:40]))
        else:
            out.append(Finding("info", "placeholder", i + 1,
                               f"正文占位（仅提示，不阻断）：{'/'.join(hits[:3])}",
                               "确认是否需回填；复盘类量化占位可保留，但须在交付说明列待填清单。",
                               line.strip()[:40]))
    return out


# ---------- F1 层级序数 ----------
def _seq(s: str) -> int:
    try:
        return int(s)
    except ValueError:
        pass
    total = 0
    for ch in s:
        total = total * 10 + (CN_NUM.index(ch) + 1)
    return total


def check_numbering(st: Structure, metas=None) -> list:
    out = []
    stack = []          # [(level, seq)] 当前祖先链
    last_seq = {}       # (level, parent_chain) -> 上一个同级序号
    for i, line in enumerate(st.lines):
        s = line.strip()
        if not s:
            continue
        level = seq = None
        if LEVEL1.match(s):
            level, seq = 1, _seq(LEVEL1.match(s).group(1))
        elif LEVEL2.match(s):
            level, seq = 2, _seq(LEVEL2.match(s).group(1))
        elif LEVEL3.match(s):
            level, seq = 3, int(LEVEL3.match(s).group(1))
        elif LEVEL4.match(s):
            level, seq = 4, int(LEVEL4.match(s).group(1))
        elif BAD_ORDER_FORM.match(s):
            out.append(Finding("warn", "7.3.3", i + 1, "层级序数形式不符：使用「1、」",
                               "GB/T 9704-2012 7.3.3 第三层为「1.」（阿拉伯数字加点）。", s[:30]))
            continue
        elif BAD_HALF_PAREN.match(s):
            out.append(Finding("warn", "7.3.3", i + 1, "层级序数使用半角括号",
                               "第二/四层应为全角「（一）」「（1）」。", s[:30]))
            continue
        if level is None:
            continue

        # 同级/跳级检查：先把不在祖先链上的旧层级弹出
        while stack and stack[-1][0] >= level:
            stack.pop()
        if level >= 2 and (not stack or stack[-1][0] != level - 1):
            out.append(Finding("warn", "7.3.3", i + 1,
                               f"层级跳级：直接出现第 {level} 层序数，未见上层序数",
                               "按「一、→（一）→1.→（1）」逐层展开。", s[:30]))

        parent = tuple(sq for _, sq in stack)
        key = (level, parent)
        last = last_seq.get(key)
        if last is not None:
            if seq == last:
                out.append(Finding("warn", "7.3.3", i + 1, f"同级序号重复：{seq}",
                                   "同级编号应逐项递增。", s[:30]))
            elif seq < last:
                out.append(Finding("warn", "7.3.3", i + 1, f"同级序号回退：{last}→{seq}",
                                   "同级编号应逐项递增。", s[:30]))
        last_seq[key] = seq
        stack.append((level, seq))

        # F1b 字体（仅 docx）
        if metas is not None and i < len(metas):
            fonts = metas[i].get("fonts") or []
            want = {1: ("黑体",), 2: ("楷体",), 3: ("仿宋",), 4: ("仿宋",)}[level]
            cjk = [f for f in fonts if re.search(r"[\u4e00-\u9fff]", f)]
            if fonts and not cjk:
                out.append(Finding("info", "7.3.3", i + 1,
                                   "段落未在运行属性中标注中文字体（可能由样式继承），跳过该行字体校验",
                                   "如需硬校验字体，请确认 Word 中标题段落已显式设置黑体/楷体/仿宋。", s[:24]))
            elif cjk:
                fonts = cjk
                norm = [f.replace("_GB2312", "").replace("GB2312", "") for f in fonts]
                matched = any(any(w in f for w in want) for f in norm)
                # 序数与标题并入正文同段（标题后紧跟句号/分号）时，只做提示：
                # 国标约束的是"层次标题"字体，实务常见"标题句+内容同段"写法。
                pure_heading = not re.search(r"[。；;]", s)
                if not matched:
                    if pure_heading:
                        out.append(Finding("error", "7.3.3", i + 1,
                                           f"第 {level} 层标题字体为「{fonts[0]}」，应为「{want[0]}」",
                                           "7.3.3：第一层黑体、第二层楷体、第三/四层仿宋。", s[:30]))
                    else:
                        out.append(Finding("warn", "7.3.3", i + 1,
                                           f"第 {level} 层序数+标题并入正文段，整段未见「{want[0]}」",
                                           "建议把序号+标题部分用楷体（三/四层用仿宋）、正文用仿宋。", s[:30]))
    return out


# ---------- F2 成文日期 ----------
def check_date(st: Structure) -> list:
    out = []
    if st.date_idx < 0:
        if st.is_legal:
            out.append(Finding("error", "7.3.5.4", 0, "未识别到成文日期（文末缺少年/月/日行）",
                               "7.3.5.4：法定公文应有成文日期「2026年12月3日」（阿拉伯数字、年份全称）；缺日期不视为通过。"))
        else:
            out.append(Finding("info", "7.3.5.4", 0, "未识别到成文日期（事务文书类可无成文日期）",
                               "如属需落款的文稿，补「2026年12月3日」形式成文日期。"))
        return out
    line = st.lines[st.date_idx]
    row = st.date_idx + 1
    m = DATE_RE.match(line)
    if m is None:
        digits = re.sub(r"[\s　年月日号:：]", "", line)
        if PLACEHOLDER_RE.search(line):
            return out  # 占位由 F6「关键位置占位」统一报 error（date_idx 已被识别，不会漏）
        if not re.search(r"[0-9〇零一二三四五六七八九十]", digits):
            out.append(Finding("error", "placeholder", row, "成文日期留空（年月日为空白/占位）",
                               "成文日期必须写实为「2026年12月3日」，不得留空占位。", line.strip()[:40]))
            return out
        if DATE_LOOSE_RE.match(line) or DATE_ALT_RE.match(line):
            out.append(Finding("error", "7.3.5.4", row, "成文日期格式无法识别",
                               "应为「2026年12月3日」（阿拉伯数字、年份全称、月日不编虚位）。", line.strip()[:40]))
        return out
    if not m:
        out.append(Finding("error", "7.3.5.4", row, "成文日期格式无法识别",
                           "应为「2026年12月3日」形式（阿拉伯数字、年份全称）。", line.strip()[:40]))
        return out
    y, mo, d = m.groups()
    if not re.fullmatch(r"\d{4}", y):
        out.append(Finding("error", "7.3.5.4", row, f"年份非四位阿拉伯数字：{y}",
                           "7.3.5.4：用阿拉伯数字将年月日标全，年份应标全称。", line.strip()[:40]))
    if not re.fullmatch(r"\d{1,2}", mo) or not re.fullmatch(r"\d{1,2}", d):
        out.append(Finding("error", "7.3.5.4", row, "月/日未用阿拉伯数字",
                           "7.3.5.4：月、日用阿拉伯数字，不编虚位。", line.strip()[:40]))
        return out
    if len(mo) == 2 and mo.startswith("0"):
        out.append(Finding("error", "7.3.5.4", row, f"月份编了虚位：{mo}月",
                           "月、日不编虚位（1 不编为 01）。", line.strip()[:40]))
    if len(d) == 2 and d.startswith("0"):
        out.append(Finding("error", "7.3.5.4", row, f"日期编了虚位：{d}日",
                           "月、日不编虚位（1 不编为 01）。", line.strip()[:40]))
    return out


# ---------- F3 附注 ----------
def check_note(st: Structure, metas=None) -> list:
    out = []
    # 正文中间的独立联系人段（允许写进事项段，但独立成段属排版问题，仅提示）
    for i, line in enumerate(st.lines):
        if CONTACT_NOTE_RE.match(line.strip()) and i not in (st.note_idx,):
            out.append(Finding("warn", "7.3.6", i + 1, "正文中间出现独立联系人段",
                               "联系人宜写入相关事项段；如需附注，置于成文日期下一行。", line.strip()[:36]))
    if st.note_idx < 0:
        return out
    row = st.note_idx + 1
    if st.date_idx < 0:
        out.append(Finding("error", "7.3.6", row, "附注缺少成文日期参照",
                           "附注应编排在成文日期下一行。", st.lines[st.note_idx].strip()[:36]))
        return out
    between = [k for k in range(st.date_idx + 1, st.note_idx) if _is_blank(st.lines[k])]
    if between:
        out.append(Finding("error", "7.3.6", row, "附注与成文日期之间有空行",
                           "7.3.6：附注编排在成文日期「下一行」，中间不空行。", st.lines[st.note_idx].strip()[:36]))
    if st.note_idx != st.date_idx + 1 and not between:
        out.append(Finding("error", "7.3.6", row, "附注不在成文日期下一行",
                           "7.3.6：附注居左空二字、加圆括号，编排在成文日期下一行。", st.lines[st.note_idx].strip()[:36]))
    text = st.lines[st.note_idx]
    stripped = text.strip()
    # 观察 2：联系人附注整行留空（如「（联系人：　　　　）」）判占位 error，与日期留空对称
    content = re.sub(r"[（()）\s　:：,，;；、。]", "", stripped)
    for kw in ("联系人", "联系电话", "联系方式", "电话", "姓名", "手机"):
        content = content.replace(kw, "")
    if not re.search(r"[0-9A-Za-z\u4e00-\u9fff]", content):
        out.append(Finding("error", "placeholder", row, "联系人附注整行留空（无姓名、无电话）",
                           "附注联系人须写实：姓名＋联系电话（真实信息缺失用 ×× 并列入待填清单，但不得整行空白）。",
                           stripped[:40]))
    if metas is not None and st.note_idx < len(metas):
        meta = metas[st.note_idx]
        chars = meta.get("first_line_indent_chars")
        pt = meta.get("first_line_indent_pt") or 0.0
        font_pt = _font_pt(metas, st.note_idx)
        ok_indent = (chars is not None and chars >= 1.9) or pt >= 1.5 * font_pt
    else:
        indent = len(text) - len(text.lstrip("　 "))
        ok_indent = indent >= 2
    if not ok_indent:
        out.append(Finding("error", "7.3.6", row, "附注未左空二字",
                           "7.3.6：附注居左空二字。", stripped[:36]))
    if stripped.startswith("(") or "：" in stripped[:4]:
        out.append(Finding("warn", "7.3.6", row, "附注疑似使用半角括号",
                           "7.3.6：加圆括号（全角）。", stripped[:36]))
    return out


# ---------- F4 标题回行 ----------
def check_title(st: Structure) -> list:
    out = []
    tl = [t for t in st.title_lines if t]
    if not tl:
        out.append(Finding("info", "7.3.1", 0, "未识别标题区，跳过标题回行校验", "确认首行为公文标题。"))
        return out
    out.append(Finding("info", "7.3.1", st.title_start + 1,
                       f"标题 {len(tl)} 行（7.3.1 不设行数阈值，只要求梯形/菱形）",
                       "回行应词意完整、排列对称、长短适宜、间距恰当。"))
    if len(tl) == 1:
        return out
    lens = [len(t) for t in tl]
    inc = all(b > a for a, b in zip(lens, lens[1:]))
    dec = all(b < a for a, b in zip(lens, lens[1:]))
    peak = max(range(len(lens)), key=lambda i: lens[i])
    unimodal = all(lens[i] < lens[i + 1] for i in range(peak)) and all(lens[i] > lens[i + 1] for i in range(peak, len(lens) - 1))
    valley = min(range(len(lens)), key=lambda i: lens[i])
    bimodal = (0 < valley < len(lens) - 1
               and all(lens[i] > lens[i + 1] for i in range(valley))
               and all(lens[i] < lens[i + 1] for i in range(valley, len(lens) - 1)))
    if len(set(lens)) == 1:
        out.append(Finding("warn", "7.3.1", st.title_start + 1, f"标题各行等长（长方形）：{lens}",
                           "标题排列应使用梯形或菱形，避免上下等长的长方形。", " / ".join(tl)[:40]))
    elif bimodal or (not inc and not dec and not unimodal):
        out.append(Finding("warn", "7.3.1", st.title_start + 1, f"标题行长不规整（可能呈沙漏形）：{lens}",
                           "标题排列应使用梯形或菱形。", " / ".join(tl)[:40]))
    for k, t in enumerate(tl):
        head = t[:2]
        if t.startswith(("的", "和", "与", "及", "中", "上", "下")):
            out.append(Finding("warn", "7.3.1", st.title_start + 1 + k, f"标题第 {k + 1} 行以虚词/连词「{head[0]}」开头",
                               "回行应词意完整，避免把「的/和/与/及」等置于行首。", t[:40]))
        if t.endswith(("的", "和", "与", "及")):
            out.append(Finding("warn", "7.3.1", st.title_start + 1 + k, f"标题第 {k + 1} 行以虚词「{t[-1]}」结尾",
                               "回行应词意完整。", t[:40]))
    return out


# ---------- F5 落款 ----------
def _font_pt(metas, idx, default=16.0):
    meta = metas[idx] if metas and idx < len(metas) else {}
    pt = meta.get("size_pt")
    return float(pt) if pt else default


def check_signature(st: Structure, metas=None, seal: str = "auto", has_image: bool = False) -> list:
    out = []
    if st.signature_idx < 0:
        # 审核条件 2：无法定位署名时不得整段跳过，至少对"署名与日期之间空行"单独判定。
        sev = "error" if st.is_legal else "warn"
        if st.date_idx >= 0:
            sep = 0
            k = st.date_idx - 1
            while k >= 0 and _is_blank(st.lines[k]):
                sep += 1
                k -= 1
            if sep == 0:
                out.append(Finding(sev, "7.3.5.2", st.date_idx + 1,
                                   "成文日期上方未见发文机关署名，也未留署名与日期之间的分隔",
                                   "7.3.5.2：发文机关署名在成文日期上一行；署名缺失或紧贴正文均不合格。",
                                   st.lines[st.date_idx].strip()[:40]))
            elif sep > 3:
                out.append(Finding("error", "7.3.5.2", st.date_idx + 1,
                                   f"成文日期上方空 {sep} 行才见到上一行，落款位置不当",
                                   "落款不应留过多空行；有章件以印章位置为准。"))
            else:
                out.append(Finding("warn", "7.3.5.2", st.date_idx + 1,
                                   "成文日期上方未识别到发文机关署名（可能仅为正文末行）",
                                   "确认文末是否遗漏发文机关署名。"))
        elif st.is_legal:
            out.append(Finding("error", "7.3.5.2", 0, "未识别发文机关署名与成文日期",
                               "7.3.5.2：法定公文文末应有发文机关署名与成文日期，缺失不视为通过。"))
        else:
            out.append(Finding("info", "7.3.5.2", 0, "未识别发文机关署名（事务文书类可无落款）",
                               "如属需落款的文稿，补发文机关署名与成文日期。"))
        return out
    mode = seal
    if mode == "auto":
        # auto：docx 含图片按有章件；不含图片无法断定（多为留位待盖），按"未知"宽松处理；
        # 只有显式 --seal no 才按 7.3.5.2 严格校验空一行。
        mode = "yes" if has_image else "unknown"
    row = st.signature_idx + 1
    # 空行数
    blanks = 0
    k = st.signature_idx - 1
    while k >= 0 and _is_blank(st.lines[k]):
        blanks += 1
        k -= 1
    if mode == "no":
        if blanks != 1:
            out.append(Finding("error", "7.3.5.2", row, f"无章件署名行前空 {blanks} 行，应为 1 行",
                               "7.3.5.2：在正文（或附件说明）下空一行、右空二字编排发文机关署名。",
                               st.lines[st.signature_idx].strip()[:40]))
    else:
        if blanks == 0:
            sev = "error" if st.is_legal else "warn"
            out.append(Finding(sev, "7.3.5.2", row, "署名行前未空一行",
                               "7.3.5.2：正文（或附件说明）下空一行编排发文机关署名（有章件亦不应紧贴正文）。",
                               st.lines[st.signature_idx].strip()[:40]))
        elif blanks > 3:
            out.append(Finding("error", "7.3.5.2", row, f"署名行前空 {blanks} 行，超过 3 行",
                               "落款不应留过多空行；有章件以印章位置为准。", st.lines[st.signature_idx].strip()[:40]))
    # 右空二字（docx）
    if metas is not None:
        meta = metas[st.signature_idx]
        ri = meta.get("right_indent_pt")
        pt = _font_pt(metas, st.signature_idx)
        if ri is None or ri <= 0:
            out.append(Finding("error", "7.3.5.2", row, "发文机关署名未右空二字",
                               "7.3.5.2：署名右对齐并右空二字。", st.lines[st.signature_idx].strip()[:40]))
        elif abs(ri - 2 * pt) > 2 * pt:
            out.append(Finding("warn", "7.3.5.2", row, f"署名右缩进 {ri:.1f}pt，与右空二字（约 {2 * pt:.0f}pt）差异较大",
                               "核对右空二字设置。", ""))
    # 日期右移关系（docx，提示级）
    if metas is not None and st.date_idx >= 0:
        dmeta = metas[st.date_idx]
        dri = dmeta.get("right_indent_pt")
        sri = metas[st.signature_idx].get("right_indent_pt")
        pt = _font_pt(metas, st.date_idx)
        if dri is not None and sri is not None and pt:
            sign_len = len(st.lines[st.signature_idx].strip())
            date_len = len(st.lines[st.date_idx].strip())
            expect = sri + (sign_len - date_len) * pt
            if date_len > sign_len:
                expect = 2 * pt
            if abs(dri - expect) > 1.5 * pt:
                out.append(Finding("warn", "7.3.5.2", st.date_idx + 1,
                                   f"成文日期右缩进 {dri:.1f}pt，按首字右移二字推算约 {expect:.0f}pt",
                                   "7.3.5.2：成文日期首字比署名首字右移二字；日期更长时日期右空二字、署名右空相应增加。", ""))
    return out


# ---------- 主流程 ----------
def check_file(path: str, seal: str = "auto") -> list:
    p = Path(path)
    metas = None
    has_image = False
    if p.suffix.lower() == ".docx":
        try:
            lines, metas, has_image = read_docx(p)
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            lines, metas, has_image = read_plain(p), None, False
    else:
        lines = read_plain(p)
    st = detect_structure(lines)
    findings = []
    findings += check_placeholders(st)
    findings += check_numbering(st, metas)
    findings += check_date(st)
    findings += check_note(st, metas)
    findings += check_title(st)
    findings += check_signature(st, metas, seal, has_image)
    return findings


def render(findings: list, path: str) -> str:
    errors = [f for f in findings if f.level == "error"]
    warns = [f for f in findings if f.level == "warn"]
    infos = [f for f in findings if f.level == "info"]
    out = [f"格式校验：{path}",
           f"规则：GB/T 9704-2012 7.3.1 / 7.3.3 / 7.3.5.2 / 7.3.5.4 / 7.3.6 ＋ 关键位置占位",
           f"结果：错误 {len(errors)} 项，提示 {len(warns)} 项，说明 {len(infos)} 项"]
    for f in errors + warns + infos:
        tag = {"error": "[ERROR]", "warn": "[WARN ]", "info": "[INFO ]"}[f.level]
        clause = RULE_NAMES.get(f.rule, f.rule)
        loc = f"L{f.line}" if f.line else "-"
        out.append(f"{tag} {f.rule} {clause} {loc} {f.message}")
        if f.advice:
            out.append(f"        → {f.advice}")
    out.append("[FORMAT-FAIL]" if errors else "[FORMAT-PASS]")
    return "\n".join(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="深知公文写作 - 国标格式硬校验（GB/T 9704-2012）")
    parser.add_argument("file", help="要校验的正文（.md/.txt/.docx）")
    parser.add_argument("--seal", choices=["auto", "yes", "no"], default="auto",
                        help="是否有印章：auto 按 docx 是否含图片判断，缺省按无章件严格校验")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    findings = check_file(args.file, seal=args.seal)
    errors = [f for f in findings if f.level == "error"]
    if args.json:
        print(json.dumps({"file": args.file, "pass": not errors,
                          "errors": len(errors),
                          "findings": [f.__dict__ for f in findings]}, ensure_ascii=False, indent=2))
    else:
        print(render(findings, args.file))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())