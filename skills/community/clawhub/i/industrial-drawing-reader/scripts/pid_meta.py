#!/usr/bin/env python3
"""图纸元数据/位号/管道三段式解析（阶段 6）。

本模块不修改主干 `pid_v0.schema.json` 的既有字段，只在 `metadata` 内追加
新键（title_block 扩充 / tags / tag_conflicts / pipe_segments / bom /
export_files）。新增字段与 schema 兼容：`metadata` 是 object，校验器允许新增键。

功能：
- `extract_pid_meta()`：标题栏（图号/图名/版本/比例/日期/设计/校对/审核/材料）、
  位号 tag 冲突核查、管道三段式（介质-线号-管径/规格）解析、轻量 BOM 候选。
- 全部基于已去重、已绑定的 `texts[]` 与本机规则 `tag_patterns`，不调用云端。
"""
from __future__ import annotations
import json
import os
import re
from collections import defaultdict

META_VERSION = "0.2.0"

# 英文/中文标题栏字段正则。label 必须与值在同一 DXF text/OCR 行内。
TITLE_PATTERNS = {
    "drawing_no": [
        r"(?:图\s*号|图纸编号|DRAWING\s*(?:NO\.?|NUMBER)|DWG\s*(?:NO\.?|NUMBER)|SHEET\s*NO)\s*[:：]?\s*([A-Za-z0-9][A-Za-z0-9\-_./]{1,40})",
    ],
    "drawing_name": [
        r"(?:图\s*名|图纸名称|TITLE|DRAWING TITLE)\s*[:：]?\s*([^\n;]+)",
    ],
    "revision": [
        r"(?:版本|版次|REV(?:ISION)?\.?)\s*[:：]?\s*([A-Za-z0-9]{1,8})",
    ],
    "version": [
        r"(?:版本|版次|VERSION)\s*[:：]?\s*([A-Za-z0-9]{1,8})",
    ],
    "scale": [
        r"(?:比例|SCALE)\s*[:：]?\s*([0-9][0-9:：./\\-]*)",
    ],
    "date": [
        r"(?:日期|图期|DATE|DATE\s*[:：])\s*[:：]?\s*([0-9]{2,4}[-/.]?[0-9]{1,2}[-/.]?[0-9]{1,4})",
    ],
    "designer": [
        r"(?:设计(?:人|单位)?|DESIGNED\s*BY|DRAWN\s*BY|DRAWN)\s*[:：]?\s*([^\n;]{1,40})",
    ],
    "checker": [
        r"(?:校对(?:人|单位)?|CHECKED\s*BY|CHECKED)\s*[:：]?\s*([^\n;]{1,40})",
    ],
    "approver": [
        r"(?:审核(?:人|单位)?|批准(?:人|单位)?|APPROVED\s*BY|APPROVED)\s*[:：]?\s*([^\n;]{1,40})",
    ],
    "material": [
        r"(?:材料|材质|MATERIAL)\s*[:：]?\s*([^\n;]{1,40})",
    ],
    "sheet_no": [
        r"(?:张次|页次|SHEET\s*(?:NO|OF)?)\s*[:：]?\s*([0-9]{1,3}(?:\s*/\s*[0-9]{1,3})?)",
    ],
}

_MEDIUM_MAP = {
    "CHW": "chilled_water", "CWS": "cooling_water_supply", "CWR": "cooling_water_return",
    "CW": "cooling_water", "SW": "soft_water", "STEAM": "steam", "AIR": "compressed_air",
    "N2": "nitrogen", "O2": "oxygen", "NG": "natural_gas", "FG": "fuel_gas",
    "TW": "tap_water", "PW": "potable_water", "RW": "raw_water", "WR": "water_return",
    "WW": "wash_water", "HW": "hot_water", "CD": "condensate", "PA": "process_air",
    "IA": "instrument_air", "MG": "methane", "H2": "hydrogen", "CTG": "condensate",
    "WASTEWATER": "wastewater", "WASTE WATER": "wastewater", "UTILITY WATER": "utility_water",
    "WATER SUPPLY": "water_supply", "WATER RETURN": "water_return", "POTABLE WATER": "potable_water",
    "RAW WATER": "raw_water", "CHILLED WATER": "chilled_water", "COOLING WATER": "cooling_water",
    "PROCESS WATER": "process_water", "DRAIN": "drain", "DRAINAGE": "drain",
}

# 管道三段式/多段式示例：
#   CHW-1001-100-CS      -> medium=CHW, line_no=1001, size=100, spec=CS
#   STEAM-S-2-DN150-PN16 -> medium=STEAM, line_no=2, size=150, rating=PN16
#   6"-WR-B612           -> size=6", medium=WR, line_no=B612
PIPE_SEG_PATTERNS = [
    re.compile(
        r"^(?P<medium>[A-Za-z0-9]{1,12})\s*[-_/]?\s*(?P<no>[A-Za-z0-9]{2,8})\s*[-_/]?\s*"
        r"(?:(?:DN|PN)\s*)?(?P<size>\d{2,5})"
        r"(?:\s*[-_/]\s*(?P<spec>[A-Za-z0-9+/]{1,12}))?$"
    ),
    re.compile(
        r"^(?P<size>\d{1,3})\"?\s*[-_/]\s*(?P<medium>[A-Za-z0-9]{1,12})\s*[-_/]\s*(?P<no>[A-Za-z0-9]{2,10})$"
    ),
    re.compile(
        r"^(?:(?P<medium>[A-Za-z0-9]{1,12})\s*-\s*)?(?P<no>[A-Za-z]{1,4}[-_/]?\d{2,6})"
        r"(?:\s*[-_/]\s*(?:DN|PN)?\s*(?P<size>\d{2,5}))?(?:\s*[-_/]\s*(?P<spec>[A-Za-z0-9+/]{1,12}))?$"
    ),
    # 例如 STEAM-S-2-DN150-PN16 / AIR-C-5-DN100-PN10
    re.compile(
        r"^(?P<medium>[A-Za-z0-9]{1,12})\s*[-_/]\s*(?P<no>[A-Za-z0-9]{1,8}(?:[-_/][A-Za-z0-9]{1,4})?)"
        r"(?:\s*[-_/]\s*(?:DN|PN)\s*(?P<size>\d{1,5}))?"
        r"(?:\s*[-_/]\s*(?P<spec>[A-Za-z0-9+/]{1,12}))?$"
    ),
]

_PIPE_SPEC_BY_PREFIX = {
    "PN": "PN", "CL": "CLASS", "S": "std", "STD": "std", "XS": "xs",
    "XXS": "xxs", "SS": "stainless_steel", "CS": "carbon_steel",
    "PTFE": "ptfe", "PVC": "pvc", "PE": "pe",
}

# 英寸 -> DN 公称管径归一（规格简写，1" -> DN25）。仅列常见规格，未知英寸按 25.4mm 就近取 5 的倍数。
_INCH_TO_DN = {
    0.125: 6, 0.25: 8, 0.375: 10, 0.5: 15, 0.75: 20, 1: 25,
    1.25: 32, 1.5: 40, 2: 50, 2.5: 65, 3: 80, 3.5: 90, 4: 100,
    5: 125, 6: 150, 7: 175, 8: 200, 10: 250, 12: 300, 14: 350,
    16: 400, 18: 450, 20: 500, 24: 600,
}

# De（外径）→ 公称 DN 近似（待设计复核；仅用于概算/物资草稿）
_DE_TO_DN = {
    20: 15, 25: 20, 32: 25, 40: 32, 50: 40, 63: 50, 75: 65, 90: 80,
    110: 100, 125: 100, 140: 125, 160: 150, 200: 200, 250: 250,
    315: 300, 400: 400, 450: 450, 500: 500, 560: 500, 630: 600,
}
_STD_DN = [6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 90, 100, 125, 150,
           175, 200, 250, 300, 350, 400, 450, 500, 600]


def _from_inch_value(val):
    """英寸值（decimal 或 fraction，可含 `"`/`'`/INCHES 词尾）转公称 DN mm。"""
    s = str(val).strip()
    s = s.rstrip('\"').rstrip("'")
    s = re.sub(r"\s*(INCHES|INCH|IN\.?)\s*$", "", s, flags=re.I).strip()
    try:
        v = float(s)
    except ValueError:
        if "/" in s:
            a, b = s.split("/", 1)
            v = float(a) / float(b)
        else:
            return None
    key = round(v * 2) / 2.0 if (v * 2) % 1 == 0 else v
    if key in _INCH_TO_DN:
        return _INCH_TO_DN[key]
    return max(1, int(round(v * 25.4 / 5)) * 5)


def _nearest_std_dn(n):
    return min(_STD_DN, key=lambda x: (abs(x - n), x))


def _normalize_size(size, txt):
    """规格简写归一（中文/外径/英寸加固）：
    - DN/PN 保留数字；
    - De110/外径110 → 按外径表近似 DN；
    - 中103/公称直径150/管径80 → 标称数字（非标准值就近取档）；
    - 1' / 1" / 3/4" / 2 INCHES / 6"-WR-B612 → 英寸转公称 DN mm。
    保留明确标号形式，尺寸口径不丢；De/中 属概算辅助值，均标 review_required。
    """
    if size is None:
        return None
    if isinstance(size, (int, float)):
        return int(size)
    s = str(size).strip()
    t = str(txt or "")
    # 中文/外径前缀
    if re.match(r"^(?:De|外径)\s*", t, re.I):
        n = int(re.search(r"\d+", t).group())
        return _DE_TO_DN.get(n, _nearest_std_dn(n))
    if re.match(r"^(?:中|公称直径|公称管径|管径)\s*", t):
        n = int(re.search(r"\d+", t).group())
        return _nearest_std_dn(n)
    # 英寸：分数/小数/整数 + 引号或 INCHES 词
    if "/" in s or '"' in t or "'" in t or re.search(r"INCH(?:ES)?\b", t, re.I):
        if "/" in s:
            n = _from_inch_value(s)
        else:
            n = _from_inch_value(s)
        if n:
            return n
    if s.isdigit():
        n = int(s)
        if '"' in t or "'" in t or re.search(r"INCH(?:ES)?\b", t, re.I):
            return _from_inch_value(n)
        return n
    return s or None

# BOM 行启发式：序号/代号/名称/数量/材料/备注（token 扁平化，松散匹配）。
_CJK = re.compile(r"[\u4e00-\u9fa5]")


def _asan(text: str) -> str:
    return (text or "").strip()


def _label_value(text: str):
    """从同一 DXF 文本行抽取 (value, matched_field)。失败返回 (None,None)。"""
    txt = _asan(text)
    for field, patterns in TITLE_PATTERNS.items():
        for p in patterns:
            m = re.search(p, txt, flags=re.IGNORECASE)
            if m:
                raw = m.group(1) or (txt[m.end():].strip())
                if raw:
                    return raw.strip(), field
    return None, None


def extract_title_block(texts, entities=None, rules=None):
    """从 text 列表抽标题栏字段（与 engineering-drawing-parser 思路对照）。"""
    tb = {}
    # 1) 已有 role 字段：text role=title_* 时直接在元数据里复用
    # 2) 通用 label:value 行
    for t in texts or []:
        txt = _asan(t.get("text"))
        if not txt:
            continue
        role = t.get("role") or ""
        if role == "title_drawing_no":
            tb.setdefault("drawing_no", re.sub(r"^[^:：]*[:：]?\s*", "", txt).strip())
        elif role == "title_revision":
            tb.setdefault("revision", re.sub(r"^[^:：]*[:：]?\s*", "", txt).strip())
        elif role == "title_scale":
            tb.setdefault("scale", re.sub(r"^[^:：]*[:：]?\s*", "", txt).strip())
        elif role == "title_designer":
            tb.setdefault("designer", re.sub(r"^[^:：]*[:：]?\s*", "", txt).strip())

        val, field = _label_value(txt)
        if val:
            tb.setdefault(field, val)

    # drawing_no 兜底：无 label 但形如 DWG-.../PID-.../xxx-000 的整行
    if not tb.get("drawing_no"):
        fallback = None
        for t in texts or []:
            txt = _asan(t.get("text"))
            if re.match(r"^(?:DWG|PID|PID|P&ID|SK|图)\s*[-_/:]?\s*[A-Z0-9][A-Z0-9\-_./]*$", txt, flags=re.IGNORECASE) and len(txt) <= 40:
                fallback = txt
                break
        if fallback:
            tb["drawing_no"] = fallback
    if not tb.get("revision") and tb.get("version"):
        tb.setdefault("revision", tb["version"])
    return tb


def normalize_tag(text):
    s = (text or "").upper()
    return re.sub(r"[\s\-_/:.]+", "", s)


def collect_tags(texts, rules=None):
    patterns = (rules or {}).get("tag_patterns", [])
    tags = []
    for t in texts or []:
        txt = _asan(t.get("text"))
        if not txt:
            continue
        if t.get("role") in ("pipe_size", "medium") or re.match(r"^(DN|PN)\s?\d+", txt, flags=re.IGNORECASE):
            continue
        is_tag = t.get("role") == "tag"
        if not is_tag and patterns:
            is_tag = any(re.search(p.get("regex", ""), txt) for p in patterns
                         if p.get("role") == "tag")
        if not is_tag:
            continue
        tags.append({
            "text": txt,
            "normalized": normalize_tag(txt),
            "symbol_id": t.get("linked_symbol_id"),
            "bbox": t.get("bbox"),
            "text_id": t.get("id"),
        })
    return tags


def check_tag_conflicts(texts, rules=None):
    """位号冲突：同一个规范化位号出现多次，或两个不同字符串归一化后相同。"""
    tags = collect_tags(texts, rules)
    by_norm = defaultdict(list)
    for tg in tags:
        by_norm[tg["normalized"]].append(tg)
    conflicts = []
    for norm, group in by_norm.items():
        instances = [{"text": g["text"], "text_id": g["text_id"], "symbol_id": g["symbol_id"]}
                     for g in group]
        if len(group) <= 1:
            continue
        reasons = []
        if len({g["text"].upper() for g in group}) > 1:
            reasons.append("normalized_match")
        reasons.append("duplicate_on_drawing")
        conflicts.append({
            "tag": group[0]["text"],
            "normalized": norm,
            "count": len(group),
            "instances": instances,
            "reasons": reasons,
            "review_required": True,
        })
    return conflicts


def parse_pipe_segments(texts, rules=None):
    """管道号三段式解析：返回 [{id, source_text, medium, line_no, size, spec, rating, confidence}]。"""
    out = []
    i = 0
    tag_pats = (rules or {}).get("tag_patterns", [])
    for t in texts or []:
        txt = _asan(t.get("text"))
        if not txt or re.match(r"^(DN|PN)\s?\d+$", txt, flags=re.IGNORECASE):
            continue
        # 位号（tag）不是管道号，跳过
        if t.get("role") == "tag":
            continue
        if tag_pats and any(re.search(p.get("regex", ""), txt) for p in tag_pats
                            if p.get("role") == "tag"):
            continue
        parsed = None
        pattern = None
        for idx, pat in enumerate(PIPE_SEG_PATTERNS):
            m = pat.match(txt)
            if not m:
                continue
            d = m.groupdict()
            medium = (d.get("medium") or "").upper()
            line_no = d.get("no")
            size = d.get("size")
            spec = d.get("spec")
            rating = None
            if size and (spec or "").upper().startswith(("PN", "CL", "CLASS")):
                rating = spec
                spec = None
            if not medium and not size:
                continue
            parsed = {
                "medium": _MEDIUM_MAP.get(medium, medium.lower() or None),
                "line_no": line_no,
                "size": _normalize_size(size, txt) if size else None,
                "spec": spec or None,
                "rating": rating or None,
            }
            # 三段式必须有线号或尺寸；否则 V-101 / FT-101 这类设备/仪表位号、
            # 以及孤立的介质标签（如单独的 CHW）不会被误当成管道号。
            if not (parsed["line_no"] or parsed["size"]):
                parsed = None
                continue
            # 保守门槛：必须有「已知介质」或「显式 DN/PN」或「规格/等级」之一，
            # 否则像 KL-52315 / ST-39774 这类资产号会被误判为管道号。
            medium_up = (medium or "").upper()
            known_medium = medium_up in _MEDIUM_MAP
            explicit_dn = bool(re.search(r"(?:DN|PN)\s*\d", txt, flags=re.IGNORECASE))
            has_spec = bool(parsed.get("spec") or parsed.get("rating"))
            if not (known_medium or explicit_dn or has_spec):
                parsed = None
                continue
            pattern = idx
            break
        if not parsed:
            continue
        i += 1
        extra = t.get("spec") or None
        if not parsed["spec"] and extra:
            parsed["spec"] = extra
        out.append({
            "id": "pipe_%03d" % i,
            "source_text": txt,
            "medium": parsed["medium"],
            "line_no": parsed["line_no"],
            "size": parsed["size"],
            "spec": parsed["spec"],
            "rating": parsed["rating"],
            "pattern": "seg_%d" % (pattern + 1),
            "confidence": 0.7,
        })
    return out


def extract_bom(texts, entities=None):
    """轻量 BOM 候选：序号/代号/名称/数量/材料/备注（token 启发式，保守）。

    合成样例与大部分矢量 P&ID 的明细表是独立文本行，本函数只做保守候选，
    无法保证的单元格（合并单元格、跨页续表）会漏，需人工核对后使用。
    """
    rows = []
    for t in texts or []:
        txt = _asan(t.get("text"))
        toks = re.split(r"\s+", txt)
        if len(toks) < 5 or not toks[0].isdigit() or int(toks[0]) < 1:
            continue
        no = int(toks[0])
        best = None
        for qi in range(2, len(toks) - 1):
            if not toks[qi].isdigit():
                continue
            if qi + 1 >= len(toks):
                continue
            qty = int(toks[qi])
            material = toks[qi + 1]
            pre = toks[1:qi]
            name_start = None
            for i, tok in enumerate(pre):
                if _CJK.search(tok):
                    name_start = i
                    break
            if name_start is None:
                nidx = [i for i in range(len(pre)) if not pre[i].isdigit()]
                if nidx:
                    name_start = max(nidx)
            if name_start is None:
                continue
            part_no = " ".join(pre[:name_start])
            name = " ".join(pre[name_start:])
            remark = " ".join(toks[qi + 2:]) or None
            best = {
                "no": no,
                "part_no": part_no,
                "name": name,
                "qty": qty,
                "material": material,
                "remark": remark,
                "bbox": t.get("bbox"),
                "confidence": 0.6,
                "review_required": True,
            }
            break
        if best:
            rows.append(best)
    return rows


def extract_pid_meta(texts, entities=None, rules=None):
    """返回追加到 metadata 的元数据块（与主干 schema 兼容）。"""
    rules = rules or {}
    title_block = extract_title_block(texts, entities, rules)
    tags = collect_tags(texts, rules)
    conflicts = check_tag_conflicts(texts, rules)
    segments = parse_pipe_segments(texts, rules)
    bom = extract_bom(texts, entities)
    meta = {
        "meta_version": META_VERSION,
        "title_block": title_block,
        "tags": tags,
        "tag_conflicts": conflicts,
        "pipe_segments": segments,
        "bom": bom,
    }
    return meta


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--texts", help="texts JSON 数组文件")
    ap.add_argument("--rules", default=None, help="pid_symbols.json")
    a = ap.parse_args()
    with open(a.texts, encoding="utf-8") as f:
        texts = json.load(f)
    rules = {}
    if a.rules:
        with open(a.rules, encoding="utf-8") as f:
            rules = json.load(f)
    print(json.dumps(extract_pid_meta(texts, rules=rules), ensure_ascii=False, indent=2))
