#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_preflight.py — CAD 输入快速失败预检（第 3 步可靠性加固）。

目标：在入口层（读取前 4KB，不做任何解析/渲染）识别明显不是
DWG/DXF/PDF 的输入（<1KB、魔数错误、空文件）并快速失败（要求 <5 秒），
不假装转换成功；把坏图/加密图/不支持版本交给批量层记录原因后跳过。

只做轻量只读检查，不启动解析器、不写文件、不加载 CAD 库。
"""
from __future__ import annotations

import re
from pathlib import Path

TINY_MIN_BYTES = 1024  # <1KB 视为缺输入（快速失败）

# 常见 DWG 版本魔数（AC1009 ~ AC1032）。
# 未列入本集合的 AC#### 直接判不支持，避免让解析器空跑几十秒。
KNOWN_DWG_VERSIONS = {
    "1009", "1012", "1014", "1015", "1018", "1021", "1024", "1027", "1032",
    # 少数老/实验版本，宁可明确列为不支持也不要硬啃
    "1013", "1016", "1019", "1020", "1022", "1023", "1025", "1026", "1028",
    "1029", "1030", "1031",
}
# ezdwg 实际稳定支持的 DWG 版本（其余算“不支持版本”快速失败）
SUPPORTED_DWG_VERSIONS = {
    "1009", "1012", "1014", "1015", "1018", "1021", "1024", "1027",
}
# 版本号 → 对应的 AutoCAD 年份。换算年份是为了让用户一眼知道该另存为哪一版，
# 光说「AC1032 不支持」等于让人去查表。
DWG_VERSION_YEARS = {
    "1009": "R12", "1012": "R13", "1014": "R14", "1015": "AutoCAD 2000",
    "1018": "AutoCAD 2004", "1021": "AutoCAD 2007", "1024": "AutoCAD 2010",
    "1027": "AutoCAD 2013", "1032": "AutoCAD 2018",
}
_DWG_VER_RE = re.compile(rb"\AAC(\d{4,5})")

_ODA_CACHE: list = []


def _oda_present() -> bool:
    """本机有没有 ODA File Converter。有它就能读新版本 DWG，预检不必拦。"""
    if _ODA_CACHE:
        return _ODA_CACHE[0]
    found = False
    try:
        import sys as _sys
        _here = str(Path(__file__).resolve().parent)
        if _here not in _sys.path:
            _sys.path.insert(0, _here)
        from platform_paths import find_tool
        found = bool(find_tool("ODAFileConverter"))
    except Exception:
        found = False
    _ODA_CACHE.append(found)
    return found


def preflight_file(path, oda_available=None) -> dict:
    """对单个文件做快速预检。

    返回：
      {"ok": True, "format": "DWG"|"DXF"|"PDF", "head": bytes, "size": int} 或
      {"ok": False, "kind": str, "reason": str, ...}
    kind ∈ not_found | not_file | not_readable | empty | tiny
           | bad_magic | unsupported_version

    本机装了 ODA File Converter 时，新版本 DWG（AC1028 以上，如 AC1032/2018）
    不再判不支持，而是放行并置 ``needs_convert=True``：解析器读不了，但能先转
    DXF 再读。预检的职责是「别让解析器空跑」，不是「永远拒绝新版本」。
    """
    p = Path(path)
    if not p.exists():
        return {"ok": False, "kind": "not_found", "reason": "文件不存在"}
    if not p.is_file():
        return {"ok": False, "kind": "not_file", "reason": "不是普通文件"}
    try:
        size = p.stat().st_size
    except OSError as exc:
        return {"ok": False, "kind": "not_readable", "reason": f"读取文件大小失败：{exc}"}
    if size == 0:
        return {"ok": False, "kind": "empty", "size": size, "reason": "空文件（0 字节）"}
    if size < TINY_MIN_BYTES:
        return {"ok": False, "kind": "tiny", "size": size,
                "reason": f"输入过小（{size} 字节 < 1KB），视为缺输入"}
    try:
        with p.open("rb") as fh:
            head = fh.read(4096)
    except OSError as exc:
        return {"ok": False, "kind": "not_readable", "reason": f"读取文件头失败：{exc}"}
    if not head:
        return {"ok": False, "kind": "empty", "size": size, "reason": "空文件（读取无内容）"}
    if head.startswith(b"%PDF-"):
        return {"ok": True, "format": "PDF", "head": head, "size": size}
    m = _DWG_VER_RE.match(head)
    if m:
        ver = m.group(1).decode("ascii", "replace")
        if ver not in KNOWN_DWG_VERSIONS:
            return {"ok": False, "kind": "unsupported_version", "format": "DWG", "version": ver,
                    "reason": f"DWG 版本 AC{ver} 无法识别（不支持的 DWG 版本）",
                    "head": head, "size": size}
        if ver not in SUPPORTED_DWG_VERSIONS:
            years = DWG_VERSION_YEARS.get(ver, "")
            have_oda = _oda_present() if oda_available is None else bool(oda_available)
            if have_oda:
                return {"ok": True, "format": "DWG", "version": ver, "head": head, "size": size,
                        "needs_convert": True,
                        "convert_reason": (f"DWG 版本 AC{ver}（{years or '较新版本'}）本机解析器"
                                           f"读不了，已自动用 ODA 转 DXF 再读")}
            # 说清楚「怎么办」：实测一批 2554 张图里 AC1032 占 4.7%（120 张），
            # 全是近年新出的图；不给出降存版本，用户只能反复换文件试。
            return {"ok": False, "kind": "unsupported_version", "format": "DWG", "version": ver,
                    "reason": (f"DWG 版本 AC{ver}（{years or '较新版本'} 格式）本机解析器读不了；"
                               f"在 CAD 里「另存为」AutoCAD 2013 或更早版本（AC1027 及以下）后可读，"
                               f"或安装 ODA File Converter 后本技能会自动转换"),
                    "head": head, "size": size}
        return {"ok": True, "format": "DWG", "version": ver, "head": head, "size": size}
    lhead = head.lstrip()
    suffix = p.suffix.lower()
    # 沿用 cad_scan.detect_format 的 DXF 判定：首行 0 + SECTION，或 .dxf/.dwt 后缀带头部 SECTION
    if lhead.startswith(b"0") and b"SECTION" in head:
        return {"ok": True, "format": "DXF", "head": head, "size": size}
    if suffix in (".dxf", ".dwt") and b"SECTION" in head:
        return {"ok": True, "format": "DXF", "head": head, "size": size}
    return {"ok": False, "kind": "bad_magic", "reason": "魔数/头部不是标准 DWG、DXF 或 PDF（可能是其它文件或已损坏）",
            "head": head, "size": size}


def input_fail_reason(path) -> str:
    r = preflight_file(path)
    return "" if r.get("ok") else r.get("reason", "")
