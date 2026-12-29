#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""轻量 Gerber (RS-274X) 与 NC Drill (Excellon) 事实提取（纯标准库，不做光栅化）。

只提取可用于一致性核对的事实：单位、坐标格式、铜层 D03 焊盘闪光点、钻孔孔位、
刀径、层角色、文件包围盒。不替代 CAM 软件的光栅化成像与开短路分析。
"""
from __future__ import annotations

import math
import os
import re
import zipfile

FS_RX = re.compile(r"%FSL([AX])(\d)(\d)Y\d\d\*%")
MO_RX = re.compile(r"%MO(MM|IN)\*%")
XY_RX = re.compile(r"X(-?\d+)(?:Y(-?\d+))?D0?([123])\*")
D03_RX = re.compile(r"(?:X-?\d+(?:Y-?\d+)?)?D03\*")
D_CODE_RX = re.compile(r"^D(\d+)\*$", re.M)

GERBER_EXT = {
    ".gtl": "copper_top", ".gbl": "copper_bottom",
    ".g1": "copper_inner", ".g2": "copper_inner", ".g3": "copper_inner",
    ".g4": "copper_inner", ".gp1": "copper_inner", ".gp2": "copper_inner",
    ".gts": "mask_top", ".gbs": "mask_bottom",
    ".gto": "silk_top", ".gbo": "silk_bottom",
    ".gm1": "mechanical", ".gko": "outline", ".gm": "mechanical",
    ".gm2": "mechanical", ".gm3": "mechanical",
    ".gpt": "paste_top", ".gpb": "paste_bottom", ".gtp": "paste_top",
}
DRILL_EXT = {".drl", ".xln", ".nc"}


def read_text_safe(path: str) -> str:
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "gbk", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def is_gerber_name(fn: str, content: str) -> bool:
    ext = os.path.splitext(fn)[1].lower()
    if ext in (".gbr", ".ger", ".pho"):
        return True
    if ext in GERBER_EXT or ext in DRILL_EXT:
        return ext not in DRILL_EXT and not content.lstrip().startswith("M48")
    return "%FSL" in content and "%MO" in content


def is_drill_name(fn: str, content: str) -> bool:
    ext = os.path.splitext(fn)[1].lower()
    if ext in DRILL_EXT and (content.lstrip().startswith("M48") or "T" in content[:400]):
        return True
    if ext == ".txt" and ("M48" in content[:200] or "METRIC" in content[:300] or "INCH" in content[:300]):
        return True
    return content.lstrip().startswith("M48")


def detect_role(fn: str, content: str) -> str:
    low = fn.lower()
    ext = os.path.splitext(fn)[1].lower()
    # 文件名关键词优先于通用扩展（如 -outline.gm1 或 outline.gbr）
    if ("outline" in low or "boardoutline" in low or "board_outline" in low
            or "edge_cuts" in low or "edge-cuts" in low or "edge cuts" in low):
        return "outline"
    if "mechanical" in low and "outline" not in low:
        return "mechanical"
    if "soldermask_top" in low or "topmask" in low or "top_mask" in low:
        return "mask_top"
    if "soldermask_bottom" in low or "bottommask" in low or "bot_mask" in low:
        return "mask_bottom"
    if "silkscreen_top" in low or "top_silk" in low:
        return "silk_top"
    if "silkscreen_bottom" in low or "bottom_silk" in low:
        return "silk_bottom"
    if "slot" in low:
        return "slot"
    if ext in GERBER_EXT:
        return GERBER_EXT[ext]
    if "gbrjob" in low:
        return "job"
    return "other"


def parse_gerber(fn: str, content: str) -> dict:
    unit_m = MO_RX.search(content)
    unit = unit_m.group(1) if unit_m else "MM"  # 未声明 MO 时按 mm 计，并在 limitations 标未判定
    fs_m = FS_RX.search(content)
    fmt = (int(fs_m.group(2)), int(fs_m.group(3))) if fs_m else (2, 4)
    int_d, dec_d = fmt
    scale = (25.4 if unit == "IN" else 1.0) / (10.0 ** dec_d)

    pts = []
    for m in XY_RX.finditer(content):
        x = int(m.group(1)) * scale
        y = int(m.group(2)) * scale if m.group(2) is not None else None
        d = m.group(3)
        pts.append((x, y, d))

    # D03 闪光坐标（含无 X/Y 重复的 D03*）
    flash_pts = []
    cur_x = cur_y = None
    for stmt in content.replace("\r", "").split("\n"):
        for tok in stmt.split("*"):
            tok = tok.strip()
            if not tok:
                continue
            mx = re.search(r"X(-?\d+)", tok)
            my = re.search(r"Y(-?\d+)", tok)
            if mx:
                cur_x = int(mx.group(1)) * scale
            if my:
                cur_y = int(my.group(1)) * scale
            md = re.search(r"D0?([123])$", tok)
            if md and cur_x is not None and cur_y is not None:
                if md.group(1) == "3":
                    flash_pts.append((cur_x, cur_y))

    all_xy = [(x, y) for x, y, _d in pts if y is not None]
    bbox = None
    if all_xy:
        xs, ys = [p[0] for p in all_xy], [p[1] for p in all_xy]
        bbox = (min(xs), min(ys), max(xs), max(ys))

    return {
        "file": fn, "unit": unit, "format": [int_d, dec_d], "hasMo": bool(unit_m),
        "flashPts": flash_pts, "pointCount": len(all_xy), "bbox": bbox,
    }


def parse_drill(fn: str, content: str) -> dict:
    """解析 Excellon 孔位（mm），支持小数/整数格式与公制/英制。"""
    head = content[:1500].upper()
    unit = "IN" if "INCH" in head and "METRIC" not in head else "MM"
    # METRIC,TZ,000.000 或 METRIC,LZ,00.000 形式；无显式小数点时按 3.3（metric）/ 2.4（inch）常见默认
    dec_d = None
    mfmt = re.search(r"(?:METRIC|INCH)[^\n%]*?(\d+\.\d+)", content[:600], re.I)
    if mfmt:
        dec_d = len(mfmt.group(1).split(".")[1])
    if dec_d is None:
        m2 = re.search(r"(?:METRIC|INCH),[A-Z]+,(\d)(\d)", content[:600].upper())
        if m2:
            dec_d = int(m2.group(2))
    if dec_d is None:
        dec_d = 3 if unit == "MM" else 4
    scale = (25.4 if unit == "IN" else 1.0) / (10.0 ** dec_d)

    tools = {}
    for tm in re.finditer(r"^T(\d+)C([\d.]+)", content, re.M):
        td = float(tm.group(2)) * (25.4 if unit == "IN" else 1.0)
        tools[tm.group(1)] = round(td, 4)

    holes = []
    cur_t = None
    in_body = False
    for ln in content.splitlines():
        s = ln.strip()
        if s == "%":
            in_body = True
            continue
        tm = re.match(r"^T(\d+)$", s)
        if tm:
            cur_t = tm.group(1)
            continue
        if not in_body and s.startswith("%") is False and not s.startswith("X"):
            continue
        xm = re.search(r"X(-?\d+(?:\.\d+)?)", s)
        ym = re.search(r"Y(-?\d+(?:\.\d+)?)", s)
        if xm or ym:
            # 带小数点直接解析，不带小数点按格式缩放
            def _cv(m, cur):
                if not m:
                    return cur
                v = m.group(1)
                return float(v) * (25.4 if unit == "IN" else 1.0) if "." in v else int(v) * scale
            hx = _cv(xm, None)
            hy = _cv(ym, None)
            if hx is not None and hy is not None:
                holes.append((round(hx, 4), round(hy, 4), cur_t))
    low = (fn + "\n" + head).lower()
    plated = None
    if "nonplated" in low or "non-plated" in low or "npth" in low or "non plated" in low:
        plated = False
    elif "plated" in low or "pth" in low or "metallized" in low:
        plated = True
    return {
        "file": fn, "unit": unit, "decDigits": dec_d,
        "holes": holes, "holeCount": len(holes), "toolsMm": tools, "platedHint": plated,
    }


def collect_inputs(path: str) -> tuple[list[str], object]:
    """返回 (文件路径列表, 需关闭的上下文或 None)。支持目录或 zip。"""
    if os.path.isdir(path):
        out = []
        for r, dirs, fs in os.walk(path):
            dirs[:] = [d for d in sorted(dirs) if d not in ("__pycache__", ".git")]
            for f in sorted(fs):
                out.append(os.path.join(r, f))
        return out, None
    if zipfile.is_zipfile(path):
        import tempfile
        td = tempfile.TemporaryDirectory(prefix="dfm_zip_")
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                # 防 zip slip
                dest = os.path.normpath(os.path.join(td.name, info.filename))
                if not dest.startswith(os.path.normpath(td.name) + os.sep) and dest != os.path.normpath(td.name):
                    raise ValueError("zip 内包含越界路径: " + info.filename)
            z.extractall(td.name)
        out = []
        for r, _dirs, fs in os.walk(td.name):
            for f in sorted(fs):
                out.append(os.path.join(r, f))
        return out, td
    raise ValueError("路径既不是目录也不是有效 zip: " + path)


def median(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def span_of(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 2:
        return 0.0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return math.hypot(max(xs) - min(xs), max(ys) - min(ys))
