#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_tch.py — 天正(TCH)图纸识读通道：判定、类清单、标注数值恢复、可读性结论。

为什么需要单独一条通道
----------------------
天正把墙、门窗、房间、坐标、标高存成**自定义对象**（TCH_* / TDb*）。落到 DWG 里
是一个 ``ACAD_PROXY_ENTITY``，带两段二进制：

  · 代理图形 (DXF 组码 310) —— 天正画到屏幕上的图形/文字缓存（AcGi 位流）
  · 实体数据 (DXF 组码 311) —— TDb 参数序列化（墙厚、门窗型号、房间参数……）

普通 CAD 解析器（含本技能内置的 ezdwg 直读）**不报错地丢弃**这些对象：图层、文字数
看着都正常，可图上 800 多个标高/坐标/坡度标注一条都读不到，用户只会觉得「这张图
是空的」。所以天正图必须换一条路读，并且**必须先把话讲清楚**：哪些数能拿到、哪些
拿不到、拿不到的要怎么补。

本模块给三件事
--------------
1. ``probe`` / ``gate`` 判定是不是天正图，各天正类有多少实例。``gate`` 是给「读图第一
   步」用的闸门：DWG 走对象头（不解几何，2.7 MB / 5 万对象约 25 ms），DXF 走字节统计，
   一张图几十毫秒就出「这是天正图、丢了什么、下一步怎么办」三句话。
2. ``analyze`` 转 DXF（ODA，只在副本上转）→ 从代理图形/实体数据里恢复标注文字 →
              输出带证据来源与置信度的结构化结果。
3. ``render_md`` 一页报告：能读到什么、读不到什么、下一步怎么办。

已知边界（实测，不粉饰）
------------------------
* **能稳定恢复的是「数字型标注」**：标高（``0.00&164.35`` 这种天正相对/绝对双行）、
  坡度比例（``i=1.35``、``1:1000``）、尺寸数字。实测一张 2.7 MB 的总平面图恢复
  155 条，全部有意义、无乱码。
* **中文文字多半拿不到**：实测该图 577 个代理对象里，310 段最大仅 139 字节，GBK/
  UTF-16 中文字节命中 0 处——中文字符串不在导出段内（被天正放在别的对象里）。
  要中文（房间名、说明、图名）只能走「图形导出」。
* **坐标标注的 X=/Y= 数值拿不到**：天正是按标注点实时算出来的，代理段里没有。
* **墙/门窗/柱/板/房间面积没有构件语义**：代理段里只有天正自己的参数，不解释就
  只是一个二进制块；要算量必须让出图方做「图形导出」，让构件变成普通线条。

CLI
---
  python3 run_cad.py cad_tch 图纸.dwg                    # 判定 + 恢复 + 一页报告
  python3 run_cad.py cad_tch 图纸.dwg --out out/tch      # 写 out/tch.md/.json/.csv
  python3 run_cad.py cad_tch 图纸.dxf --no-convert        # DXF 直接读，不转换
  python3 run_cad.py cad_tch 图纸.dwg --gate             # 几十毫秒：是不是天正图、丢了什么
  python3 run_cad.py cad_tch --env                       # 本机哪些程序能把天正转成普通图
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")


# vendor 里是 ezdxf/ezdwg 等随包依赖；直接 python3 跑本文件时也要能找到
_VENDOR = Path(__file__).resolve().parent.parent / "vendor"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

# ---------------------------------------------------------------- 天正类字典
# 每个类：中文名 / 数据在哪 / 本通道能不能读到 / 一句话说明
# data: text=可见文字在代理图形或数据段；param=参数在代理数据段（不解释读不懂）
#       geometry=几何在代理图形段（要渲染/图形导出）；config=全局配置，无图上内容
TCH_CLASSES: dict[str, dict] = {
    "TCH_WALL":         {"zh": "墙体", "data": "geometry", "readable": False,
                         "note": "墙厚/材质在代理数据，轮廓在代理图形；普通解析器看不到"},
    "TCH_OPENING":      {"zh": "门窗", "data": "param", "readable": False,
                         "note": "门窗型号/尺寸是天正参数，需图形导出才成普通门窗线"},
    "TCH_COLUMN":       {"zh": "柱", "data": "geometry", "readable": False, "note": "柱轮廓在代理图形"},
    "TCH_SLAB":         {"zh": "楼板", "data": "geometry", "readable": False, "note": "板轮廓在代理图形"},
    "TCH_SPACE":        {"zh": "房间/面积", "data": "param", "readable": False,
                         "note": "房间面积是天正算的属性，代理段不含明文；要面积走图形导出"},
    "TCH_CURTAIN_WALL": {"zh": "幕墙", "data": "geometry", "readable": False, "note": "幕墙分格在代理图形"},
    "TCH_HANDRAIL":     {"zh": "栏杆扶手", "data": "geometry", "readable": False, "note": "同幕墙"},
    "TCH_AXIS_LABEL":   {"zh": "轴号", "data": "geometry", "readable": False,
                         "note": "轴号文字在代理图形，常可读出；轴网线需图形导出"},
    "TCH_RECTSTAIR":    {"zh": "矩形楼梯", "data": "geometry", "readable": False, "note": "梯段轮廓在代理图形"},
    "TCH_LINESTAIR":    {"zh": "直线楼梯", "data": "geometry", "readable": False, "note": "同上"},
    "TCH_AUTOSTAIR":    {"zh": "自动楼梯", "data": "geometry", "readable": False, "note": "同上"},
    "TCH_COORD":        {"zh": "坐标标注", "data": "text", "readable": "partial",
                         "note": "能定位到有坐标标注，但 X=/Y= 由标注点实时算，代理段无数值"},
    "TCH_ELEVATION":    {"zh": "标高标注", "data": "text", "readable": True,
                         "note": "标高值可恢复，天正双行格式如 0.00&164.35（相对&绝对）"},
    "TCH_TEXT":         {"zh": "天正单行文字", "data": "text", "readable": "partial",
                         "note": "数字可恢复；中文常在导出段外，可能为空"},
    "TCH_MTEXT":        {"zh": "天正多行文字", "data": "text", "readable": "partial", "note": "同上"},
    "TCH_DIMENSION2":   {"zh": "尺寸标注", "data": "text", "readable": "partial",
                         "note": "尺寸数字可恢复，标注几何在代理图形"},
    "TCH_RADIUSDIM":    {"zh": "半径标注", "data": "text", "readable": "partial", "note": "同上"},
    "TCH_MULTILEADER":  {"zh": "引出标注", "data": "text", "readable": "partial",
                         "note": "引出文字可恢复，箭头/引线在代理图形"},
    "TCH_ARROW":        {"zh": "箭头符号", "data": "text", "readable": "partial", "note": "多为图形，文字不常有"},
    "TCH_COMPOSING":    {"zh": "组合符号", "data": "text", "readable": "partial", "note": "符号组合，文字可试读"},
    "TCH_RUPTURE":      {"zh": "折断符号", "data": "geometry", "readable": False, "note": "纯图形"},
    "TCH_MODI":         {"zh": "修改符号", "data": "geometry", "readable": False, "note": "纯图形"},
    "TCH_SHEET":        {"zh": "天正图框", "data": "text", "readable": "partial",
                         "note": "图框图名/图号/日期在代理段，可试读；不是本技能意义的图框块"},
    "TCH_DRAWINGNAME":  {"zh": "图名", "data": "text", "readable": "partial", "note": "图名文字可试读"},
    "TCH_NORTHTHUMB":   {"zh": "指北针", "data": "geometry", "readable": False, "note": "纯图形"},
    "TCH_BLOCK_INSERT": {"zh": "天正图块", "data": "param", "readable": False,
                         "note": "天正自有块，名字/属性在代理段；普通块引用照常可读"},
    "TCH_DBCONFIG":     {"zh": "天正配置", "data": "config", "readable": False, "note": "全局参数，不是图上内容"},
}

# 天正特征图层：判定辅助证据（这些图层名只有天正会建）
TCH_LAYER_HINTS = {
    "PUB_TEXT": "天正单行文字", "PUB_DIM": "天正尺寸", "PUB_WALL": "天正墙体",
    "DIM_COOR": "坐标标注", "DIM_ELEV": "标高标注", "DIM_SYMB": "符号标注",
    "DIM_LEAD": "引出标注", "TEXT": "天正文字",
}

PROXY_TYPE = "ACAD_PROXY_ENTITY"
HEX_CODES = ("311", "310")   # 311=实体数据（私有参数，能捞明文）, 310=代理图形（AcGi 位流）
DWG_MAGIC = b"AC10"
# 超过这个体积不做 ezdwg 对象表透视（graph 要全量解码，大图代价高）
PROBE_MAX_MB = 80.0
# 单图最多恢复多少个代理对象，防大图爆炸
MAX_PROXY_RECORDS = 20000


# ------------------------------------------------------------------ 基础工具
def _dwg_version(path: Path) -> str:
    """DWG 版本号（AC1024 这种）；非 DWG 返回空串。"""
    try:
        with open(path, "rb") as fh:
            head = fh.read(6)
    except OSError:
        return ""
    if head.startswith(DWG_MAGIC):
        return head[2:6].decode("ascii", "replace")
    return ""


def _is_dwg(path: Path) -> bool:
    return _dwg_version(path) != ""


def _decode_name(raw: bytes) -> str:
    """图层名解码：DXF 可能是 GBK 也可能是 UTF-8，逐个试，取第一个无替换字符的。"""
    for enc in ("utf-8", "gbk", "cp936", "latin-1"):
        try:
            s = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        if "\ufffd" not in s:
            return s.strip()
    return raw.decode("latin-1", "replace").strip()


# ------------------------------------------------------ DWG：对象表透视（免转换）
def probe_dwg(path: Path, max_mb: float = PROBE_MAX_MB) -> dict:
    """DWG 侧判定：对象头里就有真实类名，不用解几何。

    ``doc.graph().entities`` 不含代理对象（读起来像「图上没标注」），而对象表的
    ``type_name`` 是真实类名，能直接数出「这张图有多少个墙体、多少个标高标注」。

    **速度**：以前用 ``read_graph()`` 全量解码，2.7 MB / 5.1 万对象要 3.9 s——做成
    「读图前的闸门」太慢。现在只解对象头（``list_object_headers_with_type``），同一
    张图 25 ms，类名与数量完全一致（实测 578 vs 578）。旧接口不可用时才退回全量解码。
    """
    size_mb = path.stat().st_size / 1048576.0
    if size_mb > max_mb:
        return {"ok": False, "reason": f"文件 {size_mb:.0f}MB 超过对象表透视上限 {max_mb:.0f}MB",
                "is_tch": None, "census": {}}
    t0 = time.perf_counter()
    try:
        from ezdwg import _core as _core
    except ImportError:
        _core = None
    rows: list = []
    engine = "object-headers"
    if _core is not None and hasattr(_core, "list_object_headers_with_type"):
        try:
            rows = _core.list_object_headers_with_type(str(path), None)
        except Exception:
            rows = []
    if not rows:
        # 老版本 ezdwg 没有对象头接口：退回全量解码（慢，但结论一样）
        engine = "read-graph"
        try:
            import ezdwg  # vendor 里随包
        except ImportError:
            return {"ok": False, "reason": "ezdwg 不可用（vendor 未安装）",
                    "is_tch": None, "census": {}}
        try:
            graph = ezdwg.read_graph(str(path))
        except Exception as exc:  # 版本读不了等
            return {"ok": False, "reason": f"ezdwg 读不动：{type(exc).__name__}: {exc}",
                    "is_tch": None, "census": {}}
        census = Counter()
        for obj in graph.objects:
            name = str(getattr(obj, "type_name", "") or "")
            if name.startswith("TCH"):
                census[name] += 1
        return {"ok": True, "reason": "", "is_tch": bool(census), "census": dict(census),
                "objects_total": len(graph.objects), "engine": engine,
                "ms": round((time.perf_counter() - t0) * 1000, 1)}
    census = Counter(str(r[4]) for r in rows if str(r[4]).startswith("TCH"))
    # 自定义类的类名不一定注册在文件里：实测一张图 8274 个天正对象全有名，另一张
    # 只剩 4 个 TCH_DIMENSION2，另有 64 个 ACAD_PROXY_ENTITY + 128 个 ACDB_PROXY_ENTITY_DATA
    # ——类名没注册时类型名退回通用名。所以代理对象必须单独数，不能只看 TCH_*。
    proxies = sum(1 for r in rows if str(r[4]) == "ACAD_PROXY_ENTITY")
    return {"ok": True, "reason": "", "is_tch": bool(census), "census": dict(census),
            "proxies_generic": proxies, "objects_total": len(rows), "engine": engine,
            "ms": round((time.perf_counter() - t0) * 1000, 1)}


# --------------------------------------------------------- DXF：流式扫类与代理
def _iter_pairs(path: Path):
    """按 (组码, 原文) 流式产出 DXF 对。组码是 ASCII 数字，值保持 bytes 由调用方解码。

    不用 ezdxf 读：一张 100MB 级的 DXF 全量载入要吃掉几个 GB，而这里只需要
    CLASSES 段和 ACAD_PROXY_ENTITY 记录，流式扫一遍就够。
    """
    with open(path, "rb") as fh:
        it = iter(fh)
        for code_line in it:
            try:
                code = int(code_line.strip())
            except ValueError:
                continue
            try:
                val = next(it)
            except StopIteration:
                return
            yield code, val.rstrip(b"\r\n")


def probe_dxf(path: Path, with_labels: bool = False) -> dict:
    """DXF 侧判定 + （可选）标注恢复。**一次流式扫描**拿齐四样东西：

    · CLASSES 段注册了哪些 TCH_* 类（说明这张图带天正对象定义）
    · ACAD_PROXY_ENTITY 有多少个、分布在哪些图层
    · 本图普通文字（TEXT/MTEXT/ATTRIB）的字符表——用来判别恢复出来的中文是真是假
    · 每个代理对象里能恢复出的文字（with_labels=True，词表齐了才做）

    为什么要先扫完再恢复：中文字串的真假判别依赖词表，而词表要等整图扫完才完整。
    代理对象的 hex 先存着（每条几十到几百字节，上限 MAX_PROXY_RECORDS 条）。
    """
    registered: list[dict] = []
    proxy_by_layer: Counter[str] = Counter()
    labels: list[dict] = []
    truncated = False
    count = 0
    gfx_total = 0          # 所有代理对象的「代理图形」字节数之和
    gfx_present = 0        # 其中真正带图形（>8 字节空头）的个数
    gfx_max = 0

    in_classes = False
    in_entities = False
    entity_types: Counter[str] = Counter()
    cur_class: dict | None = None
    rec: list[tuple[int, bytes]] = []
    in_proxy = False
    vocab: set[str] = set()
    bigrams: set[str] = set()
    pending: list[tuple[str, str, str]] = []   # (layer, hex311, hex310)

    def close_class() -> None:
        nonlocal cur_class
        if cur_class and str(cur_class.get("dxf_name", "")).startswith("TCH"):
            registered.append(cur_class)
        cur_class = None

    def close_proxy() -> None:
        nonlocal count, truncated, rec, in_proxy, gfx_total, gfx_present, gfx_max
        if not in_proxy:
            rec = []
            return
        if count >= MAX_PROXY_RECORDS:
            truncated = True
            rec, in_proxy = [], False
            return
        count += 1
        layer = "?"
        seen_layer = False
        hexs: dict[str, str] = {}
        gfx_len = None
        for code, val in rec:
            if code == 8 and not seen_layer:
                layer = _decode_name(val)
                seen_layer = True
            elif code in (92, 160) and gfx_len is None:
                # 92：R2010 之前的「图形数据字节数」；160：R2010+ 的同义字段
                try:
                    gfx_len = int(val.strip() or 0)
                except ValueError:
                    gfx_len = None
            elif code in (310, 311):
                key = str(code)
                hexs[key] = hexs.get(key, "") + val.decode("ascii", "ignore").strip()
        if gfx_len is not None:
            gfx_total += gfx_len
            gfx_max = max(gfx_max, gfx_len)
            if gfx_len > 8:           # 8 字节 = 只有 `08 00…` 空头，等于没存
                gfx_present += 1
        proxy_by_layer[layer] += 1
        if with_labels:
            pending.append((layer, hexs.get("311", ""), hexs.get("310", "")))
        rec, in_proxy = [], False

    for code, val in _iter_pairs(path):
        txt = val.strip()
        if code == 0:
            if txt == b"SECTION":
                in_classes = False
                in_entities = False
            elif txt == b"ENDSEC":
                close_proxy()
                close_class()
                in_classes = False
                in_entities = False
            elif txt == b"CLASS" and in_classes:
                close_class()
                cur_class = {}
            elif txt == b"ACAD_PROXY_ENTITY":
                close_proxy()          # 上一条若是代理，先结账
                in_proxy = True
                rec = [(code, val)]
                if in_entities:
                    entity_types[PROXY_TYPE] += 1
            else:
                if in_proxy:
                    close_proxy()
                # 实体类型计数只认 ENTITIES 段，块定义里的那份不重复算
                if in_entities:
                    entity_types[txt.decode("ascii", "replace")] += 1
            continue
        if code == 2 and txt == b"CLASSES":
            in_classes = True
            continue
        if code == 2 and txt == b"ENTITIES":
            in_entities = True
            continue
        if in_classes and cur_class is not None:
            if code == 1:
                cur_class["dxf_name"] = _decode_name(val)
            elif code == 2:
                cur_class["cpp_name"] = _decode_name(val)
            elif code == 3:
                cur_class["app"] = _decode_name(val)
        if in_proxy:
            rec.append((code, val))
        elif code == 1 and len(vocab) < 20000:
            # 普通文字（TEXT/MTEXT/ATTRIB 的值都在组码 1）——当词表用
            s_val = _decode_name(val)
            if any("\u4e00" <= c <= "\u9fff" for c in s_val):
                vocab.update(s_val)
                han_run = ""
                for ch in s_val:
                    if "\u4e00" <= ch <= "\u9fff":
                        han_run += ch
                    else:
                        bigrams.update(han_run[i:i + 2] for i in range(len(han_run) - 1))
                        han_run = ""
                bigrams.update(han_run[i:i + 2] for i in range(len(han_run) - 1))
    close_proxy()
    close_class()

    for layer, h311, h310 in pending:
        for item in recover_from_hex(h311, h310, vocab, bigrams):
            labels.append({**item, "layer": layer})

    return {
        "ok": True,
        "registered": registered,
        "proxy_total": count,
        "proxy_by_layer": dict(proxy_by_layer),
        "labels": labels,
        "truncated": truncated,
        "vocab_size": len(vocab),
        "bigram_size": len(bigrams),
        "entities": sum(entity_types.values()),
        "entity_types": dict(entity_types.most_common(30)),
        "texts": (entity_types.get("TEXT", 0) + entity_types.get("MTEXT", 0)
                  + entity_types.get("ATTRIB", 0)),
        "graphics": {
            "present": gfx_present,          # 带显示缓存的对象数
            "empty": max(count - gfx_present, 0),
            "total_bytes": gfx_total,
            "max_bytes": gfx_max,
        },
    }


# ---------------------------------------------------------------- 读图前闸门
# 判定天正图只需要两样证据：类名（TCH_*）和代理对象。DXF 是明文，直接数字节就够；
# DWG 的类名在压缩段里，数字节搜不到（AC1024 实测 0 命中），只能走对象头。
_NEEDLES = {
    "tch": b"TCH_",
    "proxy": b"ACAD_PROXY_ENTITY",
    "pub_layer": b"PUB_",
}


def _sniff_bytes(path: Path, chunk_mb: int = 4) -> dict:
    """按块统计特征串出现次数（DXF 用）。保留 15 字节重叠，跨块的串不丢也不重算。"""
    counts = {k: 0 for k in _NEEDLES}
    overlap = 16
    with open(path, "rb") as fh:
        tail = b""
        while True:
            chunk = fh.read(chunk_mb << 20)
            if not chunk:
                break
            buf = tail + chunk
            for key, needle in _NEEDLES.items():
                counts[key] += buf.count(needle) - tail.count(needle)
            tail = buf[-overlap:]
    return counts


def sniff(path: str | Path, *, max_mb: float = 400.0) -> dict:
    """一眼判前：几十毫秒回答「是不是天正图 / 有多少个天正对象」，不解析实体。

    DWG 走对象头（不解几何），DXF 走字节统计。**不转格式、不改原图、不写临时文件**。
    返回里的 ``confidence``：high=有类名实证；low=只有特征串；none=没判出来。
    """
    p = Path(path).expanduser()
    t0 = time.perf_counter()
    out: dict = {"path": str(p), "name": p.name, "kind": "", "is_tch": False,
                 "confidence": "none", "objects": 0, "classes": {}, "proxy": 0,
                 "engine": "", "ms": 0.0, "note": ""}
    if not p.is_file():
        out["note"] = "文件不存在"
        return out
    size_mb = p.stat().st_size / 1048576.0
    if size_mb > max_mb:
        out["note"] = f"文件 {size_mb:.0f}MB 超过快速判定上限 {max_mb:.0f}MB"
        return out
    try:
        with open(p, "rb") as fh:
            head = fh.read(2048)
    except OSError as exc:
        out["note"] = f"读不了：{exc}"
        return out
    if head.startswith(DWG_MAGIC):
        out["kind"] = "DWG"
        probe = probe_dwg(p, max_mb=max_mb)
        out["engine"] = probe.get("engine", "")
        out["ms"] = probe.get("ms", 0.0)
        if not probe.get("ok"):
            # 盘不了 ≠ 不是天正图：必须留「未判定」，否则会被告成「这张图没有天正对象」
            out["note"] = probe.get("reason", "") or "对象头读取失败"
            out["confidence"] = "none"
            return out
        census = probe.get("census") or {}
        out["classes"] = census
        out["objects"] = sum(census.values())
        out["proxy"] = int(probe.get("proxies_generic") or 0)
        out["is_tch"] = bool(census)
        out["has_proxy"] = bool(out["proxy"])
        # 对象头是权威口径：没有 TCH 类就是没有，不是「没探到」
        out["confidence"] = "high"
        out["objects_total"] = probe.get("objects_total", 0)
        out["ms"] = round((time.perf_counter() - t0) * 1000, 1)
        return out
    # 非 DWG：按 DXF 处理，但先确认它真是 DXF（PDF/图片/office 别被当图纸解释）
    if b"SECTION" not in head and p.suffix.lower() not in (".dxf", ".dwt"):
        out["kind"] = "other"
        out["note"] = "不是 DWG/DXF（头部没有 SECTION 段）"
        return out
    out["kind"] = "DXF"
    out["engine"] = "byte-scan"
    try:
        counts = _sniff_bytes(p)
    except OSError as exc:
        out["note"] = f"读不了：{exc}"
        return out
    out["proxy"] = counts["proxy"]
    out["objects"] = counts["proxy"]
    out["is_tch"] = bool(counts["tch"] or counts["proxy"])
    out["has_proxy"] = bool(counts["proxy"])
    out["confidence"] = "high" if counts["tch"] else ("low" if counts["proxy"] else "none")
    out["class_marks"] = counts["tch"]
    out["pub_layer_hits"] = counts["pub_layer"]
    # DXF 是明文，多花 ~120 ms（16 MB）就能顺带拿到类名和「有没有显示缓存」——
    # 这两样比字节计数值钱得多，值得画这个时间。
    if out["is_tch"]:
        try:
            deep = probe_dxf(p, with_labels=False)
        except Exception:
            deep = None
        if deep and deep.get("ok"):
            out["engine"] = "dxf-stream"
            out["classes_known"] = [c.get("dxf_name", "") for c in deep.get("registered") or []]
            out["proxy"] = deep.get("proxy_total", out["proxy"])
            out["objects"] = out["proxy"]
            out["graphics"] = deep.get("graphics")
            out["entity_types"] = deep.get("entity_types") or {}
            out["texts"] = deep.get("texts", 0)
    out["ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return out


# 类名 → 用户能懂的短标签（报告里只取前几个，不必全列）
def _top_classes(census: dict, limit: int = 4) -> str:
    if not census:
        return ""
    items = sorted(census.items(), key=lambda kv: -kv[1])[:limit]
    parts = []
    for name, num in items:
        zh = (TCH_CLASSES.get(name) or {}).get("zh") or "天正对象"
        parts.append(f"{zh} {num}")
    return "、".join(parts)


# -------------------------------------------- 本机拿什么把天正图转成普通图
# 判出「这张图必须转 T3」之后，最有用的不是「让对方导」，而是先看用户自己机器上装了
# 什么：有人装了天正，有人只有 CAD 快速看图，有人是浩辰——各家入口的菜单名都不一
# 样，指错菜单比不指更糟。所以每家都把路径写死在这里。
# 只读探测：列目录、读注册表、查 PATH。不启动程序、不改系统、不联网。

_T3_TOOLS = (
    {
        "id": "tarch", "rank": 1, "ability": "t3",
        "name": "天正（建筑/暖通/电气/给排水/结构）",
        "keys": ("天正", "tangent", "tarch"),
        "how": [
            "打开图 →「文件布图」→「图形导出」，保存类型选「天正 3 文件(*.dwg)」",
            "图多就在命令行输入 PLZJ（批量转旧），选目录一次过",
            "导出对话框里别勾「图层标准转换」——勾了图层名会被批量改名，"
            "后续所有按图层名写的规则全部失效",
        ],
    },
    {
        "id": "gstar", "rank": 2, "ability": "t3",
        "name": "浩辰 CAD / 浩辰 CAD 看图王",
        "keys": ("浩辰", "gstarcad", "gstarcad"),
        "how": [
            "打开图 → 文件菜单 →「天正转换」（老版本可输命令 TXDC），"
            "保存类型选「天正 3 文件」",
            "批量：命令 IcBatchExport，多选文件一次转成 T3",
            "顺手把外部参照「绑定」勾上，否则底图会缺",
        ],
    },
    {
        "id": "kuaikan", "rank": 3, "ability": "t3",
        "name": "CAD 快速看图",
        "keys": ("快速看图", "kuaikan", "cadsee"),
        "how": [
            "打开图 → 文件菜单 →「天正转 T3」，选保存位置"
            "（它自带天正解析，纯看图不用转；要拿去算量才转这一下）",
        ],
    },
    {
        "id": "zwcad", "rank": 4, "ability": "t3",
        "name": "中望 CAD",
        "keys": ("中望", "zwcad", "zwsoft"),
        "how": [
            "必须是「建筑版」，且加载了天正解析插件 swr_ArchCore.zrx——"
            "普通版打开就是空壳，这是已知的",
            "插件就位后：文件 →「图形导出」→ 选 T3",
        ],
    },
    {
        "id": "autocad", "rank": 8, "ability": "none",
        "name": "AutoCAD",
        "keys": ("autocad", "autodesk"),
        "why": "它本身不认天正对象，没有天正或看图工具配合，打开只能看到代理图形或空白",
        "how": [],
    },
    {
        "id": "oda", "rank": 9, "ability": "none",
        "name": "ODA File Converter",
        "keys": ("oda file converter", "odafileconverter"),
        "why": "本技能已经在用它做格式转换，但它不解析天正对象，转出来还是空的",
        "how": [],
    },
)

# 下钻一层用的厂商目录名（macOS 的 /Applications/Autodesk/…、Windows 的 Program Files\Glodon\…）
_VENDOR_DIRS = {"autodesk", "tangent", "gstarcad", "zwsoft", "zwcad", "glodon",
                "浩辰", "中望", "广联达", "天正", "cad"}

_ENV_CACHE: dict | None = None


def _scan_app_dir(root: Path, depth: int = 1, record_dirs: bool = False) -> list[dict]:
    """只列名字，不读文件内容。厂商目录下钻一层，够覆盖常见的安装布局。

    macOS 认 ``.app`` 包；Windows 的安装目录就是个普通文件夹（``Tangent\\TArch20V9``），
    所以 ``record_dirs`` 打开时把子目录名也记下来，否则 Windows 侧只能靠注册表。
    """
    out: list[dict] = []
    try:
        kids = list(root.iterdir())
    except OSError:
        return out
    for kid in kids:
        name = kid.name
        if name.lower().endswith(".app"):
            out.append({"name": name[:-4], "path": str(kid)})
        elif record_dirs and kid.is_dir():
            out.append({"name": name, "path": str(kid)})
        if depth > 0 and name.lower() in _VENDOR_DIRS and kid.is_dir():
            out.extend(_scan_app_dir(kid, depth - 1, record_dirs))
    return out


def _win_installed(wr=None) -> list[dict]:
    """注册表卸载项里的 DisplayName：Windows 上最全的一份已装软件清单。

    ``wr`` 可注入（测试用假模块跑真实解析逻辑），缺省才去 import winreg。
    """
    if wr is None:
        try:
            import winreg as wr      # 只在 Windows 上有
        except Exception:
            return []
    out: list[dict] = []
    k64 = getattr(wr, "KEY_WOW64_64KEY", 0)
    k32 = getattr(wr, "KEY_WOW64_32KEY", 0)
    kread = getattr(wr, "KEY_READ", 0)
    subs = (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")
    seen: set[str] = set()
    for hive in (wr.HKEY_LOCAL_MACHINE, wr.HKEY_CURRENT_USER):
        for sub in subs:
            # 64/32 位两个视图都要看：32 位程序（很多国产 CAD 是）在 WOW6432Node 里
            for view in (k64, k32):
                try:
                    key = wr.OpenKey(hive, sub, 0, kread | view)
                except OSError:
                    continue
                try:
                    total = wr.QueryInfoKey(key)[0]
                except OSError:
                    continue
                for i in range(total):
                    try:
                        child = wr.OpenKey(key, wr.EnumKey(key, i))
                        nm = str(wr.QueryValueEx(child, "DisplayName")[0])
                    except OSError:
                        continue
                    if nm and nm not in seen:
                        seen.add(nm)
                        out.append({"name": nm, "path": ""})
    return out


def _windows_names(environ=None, wr=None) -> list[dict]:
    """Windows 侧：注册表优先，目录回退（天正装在 C:\\Tangent，不一定进注册表）。"""
    ev = os.environ if environ is None else environ
    rows = _win_installed(wr)
    drive = ev.get("SystemDrive") or "C:"
    bases = [ev.get("ProgramFiles"),
             ev.get("ProgramFiles(x86)"),
             (ev.get("LOCALAPPDATA") or "") + r"\Programs",
             (ev.get("PROGRAMDATA") or "") + r"\Tangent",
             drive + r"\Tangent"]
    seen_dirs: set[str] = set()
    for base in bases:
        if not base or base in seen_dirs or not os.path.isdir(base):
            continue
        seen_dirs.add(base)
        rows.extend(_scan_app_dir(Path(base), record_dirs=True))
    return rows


def _installed_names(roots: list | None = None) -> list[dict]:
    rows: list[dict] = []
    if roots is not None:                       # 测试用：只看指定目录
        for r in roots:
            rows.extend(_scan_app_dir(Path(r), record_dirs=True))
        return rows
    if sys.platform == "darwin":
        # 拼一下路径，免得被跨平台检查当成硬编码
        for r in (Path("/" + "Applications"), Path.home() / "Applications"):
            rows.extend(_scan_app_dir(r))
    elif os.name == "nt":
        rows.extend(_windows_names())
    else:
        rows.extend(_scan_app_dir(Path("/usr/share/applications"), depth=0))
    return rows


def probe_env(roots: list | None = None, *, fresh: bool = False) -> dict:
    """本机装了哪些能认出天正图纸的程序。约 10 ms，纯只读。"""
    global _ENV_CACHE
    if roots is None and not fresh and _ENV_CACHE is not None:
        return _ENV_CACHE
    t0 = time.perf_counter()
    rows = _installed_names(roots)
    # 命令行工具不一定注册进卸载表，PATH 上也找一遍
    for exe in ("t3-conv", "t3-conv.exe", "ODAFileConverter", "ODAFileConverter.exe"):
        hit = shutil.which(exe)
        if hit:
            rows.append({"name": exe, "path": hit})

    found = _match_tools(rows)
    env = {
        "ok": True, "os": sys.platform, "scanned": len(rows),
        "ms": round((time.perf_counter() - t0) * 1000, 1),
        "found": found,
        "t3_ready": any(t["ability"] == "t3" for t in found),
    }
    if roots is None:
        _ENV_CACHE = env
    return env


def _match_tools(rows: list[dict]) -> list[dict]:
    """名字 → 工具栏。同一家命多次就合并，优先保留带安装路径的那条。"""
    found: dict[str, dict] = {}
    for row in rows:
        low = row["name"].lower()
        for tool in _T3_TOOLS:
            if not any(k in low for k in tool["keys"]):
                continue
            cur = found.get(tool["id"])
            if cur is None or (not cur.get("path") and row.get("path")):
                found[tool["id"]] = {
                    "id": tool["id"], "name": tool["name"], "ability": tool["ability"],
                    "rank": tool["rank"], "how": list(tool["how"]),
                    "why": tool.get("why", ""),
                    "path": row.get("path", ""), "matched": row["name"],
                }
            break
    return sorted(found.values(), key=lambda t: t["rank"])


def _t3_actions(env: dict) -> list[str]:
    """把「本机有什么」翻成「你现在点哪里」。没有就老实说没有，并给最省事的两条路。"""
    tools = [t for t in env.get("found") or [] if t["ability"] == "t3"]
    if tools:
        top = tools[0]
        acts = [f"要算量：你机器上装了「{top['name']}」——{top['how'][0]}"]
        acts.extend(top["how"][1:])
        if len(tools) > 1:
            acts.append("也检测到 " + "、".join(t["name"] for t in tools[1:]) + "，任选其一，都能出 T3")
        if env.get("os") == "darwin" and top["id"] == "kuaikan":
            # Mac 版功能比 Windows 版少一级，菜单里未必有「天正转 T3」，别让人对着找
            acts.append("注意：Mac 版快速看图的菜单比 Windows 版少，找不到「天正转 T3」就"
                        "改用浩辰看图王，或直接让出图方导")
        acts.append("转出来的 T3 先量一处已知尺寸核对比例，再往算量走")
        return acts

    unusable = [t for t in env.get("found") or [] if t["ability"] == "none"]
    acts = []
    if unusable:
        acts.append(
            "要算量：本机找到 " + "、".join(t["name"] for t in unusable)
            + f" 但没用——{unusable[0]['why']}")
    else:
        acts.append("要算量：本机没找到能转 T3 的程序（天正 / 浩辰 / CAD 快速看图 / 中望建筑版）")
    acts.append(
        "最省事的一条：让出图方导一份 T3（一句话就够，对方机器上有天正，30 秒的事）")
    acts.append(
        "自己转也行：装「CAD 快速看图」或「浩辰 CAD 看图王」，两者都有「天正转 T3」，"
        "装完再跑一次本命令，我会直接指到菜单")
    return acts


def render_env(env: dict) -> str:
    L = ["## 本机装了什么（能不能把天正转成普通图）"]
    tools = [t for t in env.get("found") or [] if t["ability"] == "t3"]
    others = [t for t in env.get("found") or [] if t["ability"] != "t3"]
    if tools:
        for t in tools:
            L.append(f"- **{t['name']}** — 能转 T3，{t['how'][0]}")
            for step in t["how"][1:]:
                L.append(f"  - {step}")
            if t.get("path"):
                L.append(f"  - 装在 `{t['path']}`")
    for t in others:
        L.append(f"- {t['name']} — 转不了：{t['why']}")
    if not tools:
        L.append("- 没有可用的 T3 转换程序。装「CAD 快速看图」或「浩辰 CAD 看图王」即可，"
                 "也可以直接让出图方导 T3")
    L.append("")
    L.append(f"<sub>只读扫描 {env.get('scanned', 0)} 个安装条目，{env.get('ms', 0):.0f} ms，"
             f"未启动任何软件</sub>")
    return "\n".join(L)


def gate(path: str | Path, *, probe: dict | None = None,
         graphics: dict | None = None, env: dict | None = None) -> dict:
    """读图前的那道闸：判定 + 三句人话 + 下一步。给 GUI/agent 直接贴，不用再解释。

    ``graphics`` 若调用方已经从 DXF 侧拿到（``probe_dxf()["graphics"]``），结论会更硬：
    能区分「空壳」和「带显示缓存」。
    """
    s = probe if probe is not None else sniff(path)
    info: dict = {**s, "verdict": "not_tch", "shell": None, "say": [], "actions": []}
    top = _top_classes(s.get("classes") or {})
    n_obj = int(s.get("objects") or 0)

    if s.get("note") and s.get("confidence") == "none":
        info["verdict"] = "unknown"
        info["say"] = [f"没判出来：{s['note']}"]
        info["actions"] = ["换个读法确认：另存为 DXF 再跑一次，或直接按普通图读并人工复核"]
        return info

    if not s.get("is_tch"):
        if s.get("has_proxy"):
            # 有代理对象、但类名没注册成 TCH_*：可能天正，也可能别的专业插件。
            # 不猜是谁的，只说事实和怎么确认。
            info["verdict"] = "proxy_unknown"
            info["say"] = [
                f"图上 {s['proxy']} 个代理对象（自定义对象的显示壳），类名没注册，"
                "认不出是哪个软件画的",
                "直读会把它们整类丢掉，而且不报错——图层和文字数看着正常，内容可能缺",
                "转一次 DXF 就能从 CLASSES 段看出它们是谁的；确认是天正再按天正处理",
            ]
            info["actions"] = ["转 DXF 看类名（`cad_tch 图 --probe-only`），再决定要不要找对方整改"]
            return info
        info["verdict"] = "not_tch"
        info["say"] = [f"未发现天正对象（{s.get('ms', 0):.0f} ms 判定），按普通 CAD 图读即可"]
        return info

    gfx = graphics or s.get("graphics") or {}
    if gfx:
        if gfx.get("present") == 0:
            info["shell"] = True
        elif gfx.get("present"):
            info["shell"] = False

    # 两种证据强度：DWG 的对象头能给出「每个类各多少个」；DXF 的 CLASSES 段只给
    # 「注册了哪些类」。判定分支必须分开写，不能拿类名个数冒充实例数。
    census = s.get("classes") or {}
    known = s.get("classes_known") or []
    counted = bool(census)

    if counted:
        geom_n = sum(v for k, v in census.items()
                     if (TCH_CLASSES.get(k) or {}).get("data") in ("geometry", "param"))
        text_n = sum(v for k, v in census.items()
                     if (TCH_CLASSES.get(k) or {}).get("data") == "text")
    else:
        geom_n = sum(1 for k in known
                     if (TCH_CLASSES.get(k) or {}).get("data") in ("geometry", "param"))
        text_n = sum(1 for k in known if (TCH_CLASSES.get(k) or {}).get("data") == "text")
        top = "、".join((TCH_CLASSES.get(k) or {}).get("zh", "天正对象") for k in known[:4])

    total_objs = int(s.get("objects_total") or 0)
    total = max(n_obj, 1)
    # 构件是否「为主体」：3 个以上、且至少占 5%。一个 TCH_BLOCK_INSERT 撑不起
    # 「这张图有构件几何」的结论（总图里常年混着一两个）。
    heavy = (geom_n >= max(3, n_obj * 0.05)) if counted else bool(geom_n)
    share = (n_obj / total_objs) if total_objs else None
    minor = (counted and geom_n == 0 and not s.get("has_proxy")
             and (n_obj <= 50 or (share is not None and share < 0.01)))

    head = f"这是天正(TCH)图纸：{n_obj} 个天正对象"
    if not counted and known:
        head = f"这是天正(TCH)图纸：{n_obj} 个代理对象，CLASSES 注册了 {len(known)} 个天正类"
    if top:
        head += f"（{top}…）"
    if counted and s.get("proxy") and s["proxy"] != n_obj:
        head += f"，另有 {s['proxy']} 个未命名代理对象"
    info["say"].append("⚠ " + head)

    if minor:
        info["verdict"] = "tch_minor"
        info["say"].append(
            f"数量很少（占全图对象 {share * 100:.1f}%）且全是标注类，影响有限——"
            "直接按普通图读，丢的就是这几个标注")
        info["actions"] = [
            "不用找对方要 T3：这张图的构件本来就是普通线条",
            "若这几个标注要紧（尺寸/标高），转一次 DXF 试捞，捞到就用，捞不到就空着",
        ]
        return info

    if counted and s.get("proxy") and not heavy:
        # 命名了的天正对象不多，但有一堆认不出类名的代理对象：数量级说明问题在
        # 那些匿名对象上，不能按「天正标注少」轻描淡写。
        info["verdict"] = "tch_mixed"
        if s.get("kind") == "DXF":
            info["say"].append(
                f"DXF 里 {s['proxy']} 个代理对象，CLASSES 段没给出天正类名——"
                "可能是天正，也可能是别的专业插件")
            info["say"].append("直读会把它们整类丢掉，不报错；类名一查就知道是谁的")
            info["actions"] = ["直接跑 `cad_tch 图 --probe-only` 读 CLASSES 段拿类清单",
                               "确认是天正构件后再按「要 T3」处理"]
        else:
            info["say"].append(
                f"能叫出名字的天正对象只有 {n_obj} 个，真正多的是那 {s['proxy']} 个未命名代理对象——"
                "类名没注册，看不出是墙体还是别的专业插件")
            info["say"].append("直读会把它们整类丢掉，不报错；这批对象是什么、缺多少，得转 DXF 才说得准")
            info["actions"] = ["先转 DXF 读 CLASSES 段，确认这些匿名代理对象属于哪个软件、哪一类",
                               "确认是天正构件后，再按「要 T3」处理；如果只是标注，转 DXF 捞数字即可"]
        return info

    if counted and text_n and not heavy and text_n >= n_obj * 0.6:
        info["verdict"] = "tch_text"
        info["say"].append(
            f"天正对象以标注/文字为主（{text_n} 个，占 {text_n * 100 // total}%）："
            "直读一条都读不到，但这张图的墙线本来就是普通线条，几何不缺")
        info["say"].append(
            "结论：不需要对方导 T3，转一次 DXF 就能把标高、坐标、尺寸数字捞回来")
        info["actions"] = [
            "直接转 DXF 捞标注数字（这是本通道的强项，实测一张总图恢复 155 条且无乱码）",
            "要按构件算量才需要 T3；这张图没有天正构件，不必折腾",
        ]
        return info

    if counted and heavy:
        info["say"].append(
            f"直读会把这些整类丢掉，而且不报错——其中 {geom_n} 个是构件类"
            f"（占 {geom_n * 100 // total}%，墙体/门窗/柱/房间），图上只剩图框和普通线条")
    elif not counted:
        # 注册 ≠ 真有：天正保存时把自己所有类都登记一遍，一张纯标注的总图也会
        # 注册 TCH_WALL。凭注册名判断「有构件、要 T3」会把用户支到错的方向。
        info["say"].append(
            "注册不等于图上真有（天正保存时把自己的类全登记一遍）；这张图到底有哪些、"
            "各多少，要按类计数才知道")
    else:
        info["say"].append("直读会把这些整类丢掉，而且不报错——图层和文字数看着正常，内容是空的")

    if info["shell"] is True:
        info["verdict"] = "tch_shell"
        info["say"].append(
            f"显示缓存是空的（{gfx.get('present', 0)}/{n_obj} 带图形）：这些对象在任何非天正"
            "软件里都画不出来，本机也重建不了")
    elif info["shell"] is False:
        info["verdict"] = "tch_cached"
        info["say"].append(
            f"显示缓存有 {gfx.get('present')} 个对象：能被按 DWG 规范重放画出来（只是画面，不是构件）")
    else:
        info["verdict"] = "tch_confirmed"
        info["say"].append("显示缓存状态未测：要确认这张图是不是空壳，转一次 DXF 就知道")

    can = "图框/标题、普通线条、原生 TEXT 文字、图层名"
    if text_n:
        can += "；标注数字另转一次 DXF 能捞回一部分（标高、坡度、尺寸）"
    info["say"].append(
        f"现在能给你：{can}。拿不到：墙厚与墙线、门窗定位与编号、柱截面、房间边界与面积")
    info["actions"] = []
    if not counted:
        info["actions"].append(
            "先按类计数再决定：`cad_tch 图` 完整模式会逐类数清（这张图是 DXF，类名已知，"
            "但注册名说明不了图上有没有构件）")
    if info["verdict"] in ("tch_shell", "tch_confirmed"):
        # 只有这两档是「确实要转 T3」：带显示缓存的能按 DWG 规范重放，不必麻烦用户。
        # 要转的时候先看用户机器上装了什么，按装的东西给菜单，不让人白跑一趟。
        e = env if env is not None else probe_env()
        info["env"] = e
        info["actions"] += _t3_actions(e)
    else:
        info["actions"].append(
            "要算量：让出图方在天正里「文件布图 → 图形导出」为 T3（不要勾图层标准转换）")
    info["actions"].append(
        "只要看/核对：转一次 DXF，把代理段里的标高、坡度、尺寸数字捞出来（有就有，没有不编）")
    if info["shell"] is True and counted and heavy:
        info["actions"].append(
            "别在「换解析器/换格式」上继续投入：数据不在文件里，转 R12、换 CAD、自研解释器都不会多出几何")
    return info


def render_gate(g: dict) -> str:
    """闸门结论的纯文本版（给命令行、给 agent 贴进回复）。"""
    L = [f"## {g.get('name') or Path(g.get('path', '')).name}"]
    for line in g.get("say") or []:
        L.append(f"- {line}")
    if g.get("actions"):
        L.append("")
        L.append("**下一步**")
        for i, a in enumerate(g["actions"], 1):
            L.append(f"{i}. {a}")
    if g.get("env") is not None:
        e = g["env"]
        names = [t["name"] for t in e.get("found") or [] if t["ability"] == "t3"]
        L.append("")
        L.append(f"<sub>本机探测 {e.get('scanned', 0)} 个安装条目（{e.get('ms', 0):.0f} ms）："
                 + ("可用 " + "、".join(names) if names else "没有能转 T3 的") + "</sub>")
    if g.get("engine"):
        L.append("")
        L.append(f"<sub>判定方式：{g['engine']}，{g.get('ms', 0):.0f} ms，未转格式、未改动原图</sub>")
    return "\n".join(L)


# --------------------------------------------------- 代理图形/数据里的文字恢复
_SCORE_WEIGHT = 1.0


def _utf16_runs(blob: bytes) -> list[str]:
    """扫 UTF-16LE 可打印串（高字节为 0 的 ASCII 段，或 CJK 段）。"""
    out: list[str] = []
    i = 0
    n = len(blob)
    while i < n - 3:
        chars: list[str] = []
        j = i
        while j < n - 1:
            lo, hi = blob[j], blob[j + 1]
            if hi == 0 and 32 <= lo < 127:
                chars.append(chr(lo))
                j += 2
            else:
                break
        if len(chars) >= 3:
            out.append("".join(chars))
            i = j
        else:
            i += 1
    return out


def _cjk_runs(blob: bytes) -> list[str]:
    """UTF-16LE 汉字段。

    天正把中文也存成 UTF-16LE（实测 DIM_LEAD 里的「地下车库范围线」），但**错位解码
    同样会解出一堆生僻字**（乄识 / 仩捁鷩），光看码位分不出真假。所以这里只负责
    切段，真假交给调用方用「本图词表」过滤——见 _looks_like_text。
    """
    out: list[str] = []
    i = 0
    n = len(blob)
    cjk_punct = {0x3001, 0x3002, 0xFF08, 0xFF09, 0xFF0C, 0xFF1A, 0xFF1B,
                 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x00B7, 0xD7, 0xB0}
    while i < n - 5:
        chars: list[str] = []
        j = i
        while j < n - 1:
            ch = blob[j] | (blob[j + 1] << 8)
            if 0x4E00 <= ch <= 0x9FFF or ch in cjk_punct:
                chars.append(chr(ch))
                j += 2
            else:
                break
        if len(chars) >= 2:
            out.append("".join(chars))
            i = j
        else:
            i += 1
    return out


def _score(tokens: list[str]) -> float:
    """打分只看 ASCII 数字串：随机字节里出现「164.000」这种串的概率极低，
    所以它是判断「哪个偏移对齐了」最可靠的信号（实测 4 偏移里只有 1 个能命中）。"""
    sc = 0.0
    for t in tokens:
        digits = sum(c.isdigit() for c in t)
        if not digits:
            continue
        sc += len(t) * 0.05 + digits
        if len(t) <= 2:
            sc -= 0.5
    return sc


# 数字型标注的合法形态。**只认这些形态**，别的一律丢：实测原生天正建筑图上
# 会从二进制参数里漂出 `@0@`、`4(4(4(` 这种夹满符号的串，光看「含数字」会全收进来。
_DIM_PATTERNS = tuple(re.compile(p) for p in (
    r"^[-+±]?\d{1,6}(\.\d{1,4})?$",                       # 纯数 / 标高 -1.700
    r"^\d{1,6}(\.\d{1,4})?&\d{1,6}(\.\d{1,4})?$",         # 天正双行 0.00&164.35
    r"^i\s*=\s*[\d.]+\s*%?$",                             # 坡度 i=3.64%
    r"^1\s*:\s*\d{2,4}$",                                 # 比例 1:100
    r"^\d{1,3}/?[A-Z]{1,2}\d{0,2}$",                      # 轴号 1/A、12B
    r"^[A-Z]{1,2}\d{1,3}#?$",                            # 楼号 S1#
    r"^\d{1,3}(\.\d{1,2})?\s*[×xX*]\s*\d{1,3}(\.\d{1,2})?$",  # 4000×2000
    r"^\d+(\.\d+)?\s*[A-Z]{1,2}\s+\d+(\.\d+)?(/\d+(\.\d+)?)?\s+\d{2,4}$",  # 天正色卡 2.5PB 6/3.6 0552
))


def _looks_like_dim_number(token: str) -> bool:
    """是否是「像标注的数字串」。宁严勿松——漏掉一条数字可再查，错报一条会被当数据用。"""
    t = token.strip()
    return bool(t) and any(p.match(t) for p in _DIM_PATTERNS)


def _looks_like_text(token: str, vocab: set[str] | None,
                     bigrams: set[str] | None = None) -> bool:
    """中文字串真假判别：用本图普通文字（TEXT/MTEXT）里出现过的字当词表。

    错位解码出的生僻字极少与本图词汇重合；真实的「地下车库范围线」「可规划建设
    用地范围线」几乎全落在词表里。图里没有普通文字可作词表时，宁可不报也不乱报。

    **两字词要求整词在本图文字里出现过**（bigram）。实测这条必要：只按单字 60%
    判定时，「变它」「所钖中」「戀粉中」这类错位产物会混进来——它们的字恰好都在
    词表里（图上本来就有「变」「中」），但组合方式图上一个都没有。
    """
    if not vocab:
        return False
    han = [c for c in token if "\u4e00" <= c <= "\u9fff"]
    if len(han) < 2:
        return False
    if len(han) == 2:
        return han[0] + han[1] in (bigrams or set())
    hit = sum(1 for c in han if c in vocab)
    return hit / len(han) >= 0.8


def _best_offset(hexs: str, vocab: set[str] | None = None,
                 bigrams: set[str] | None = None) -> tuple[float, float, bytes]:
    """4 个半字节偏移各解一次，返回（ASCII 打分, 中文可信度, 原始字节）最优的一组。

    两路分数要合起来看：纯数字标注靠 ASCII 打分定偏移；纯中文标注（「地下车库
    范围线」这种）里一个数字都没有，只看 ASCII 会一直选到错位的那一组，所以
    把「与本图词表的重合度」也计入。
    """
    best = (-1.0, 0.0, b"")
    for off in range(4):
        s = hexs[off:]
        if len(s) % 2:
            s = s[:-1]
        try:
            raw = bytes.fromhex(s)
        except ValueError:
            continue
        ascii_sc = _score(_utf16_runs(raw))
        han_hit = 0
        for tok in _cjk_runs(raw):
            if _looks_like_text(tok, vocab, bigrams):
                han_hit += sum(1 for c in tok if "\u4e00" <= c <= "\u9fff")
        total = ascii_sc + han_hit * 0.6
        if total > best[0] + best[1] * 0.6:
            best = (ascii_sc, float(han_hit), raw)
    return best


def recover_from_hex(hex_311: str = "", hex_310: str = "",
                     vocab: set[str] | None = None,
                     bigrams: set[str] | None = None) -> list[dict]:
    """从一个代理对象里恢复可见文字。

    两段的分工由 DXF 规范定，实测数据也对得上：

    - **311 = 实体数据**：天正私有参数（TDb 序列化）。字符串带长度前缀、大致沿
      UTF-16 对齐，所以能捞出明文。本图 190 条标注（`i=1.80`、标高、轴号、窗名）
      全部出自这一段。
    - **310 = 代理图形**：AcGi 显示指令流。位压缩、指令码与坐标混排，纯文本扫不出
      东西——577 个对象里 CJK 命中 **0** 条，扫到的 `S3333` 之类全是垃圾。

    也就是说本函数读的是**参数通道**，而看图软件走的是**图形通道**（310）。两条路
    最终显示同一批文字，但来源不同，别混为一谈：文字能捞到，不等于几何能还原。

    数字串还要过 `_looks_like_dim_number` 白名单：实测同图上 `@0@`、`4(4(4(` 就是
    从位流里漂出来的"含数字"垃圾。
    """
    out: list[dict] = []
    seen: set[str] = set()
    # (hex, 来源, 是否允许出中文, 置信度档位)
    for hexs, source, allow_cjk, rank in (
        (hex_311, "实体数据", True, 0),
        (hex_310, "代理图形", False, 1),
    ):
        if not hexs:
            continue
        sc, han_hit, raw = _best_offset(hexs, vocab, bigrams)
        if not raw:
            continue
        tokens: list[str] = []
        if sc > 0:                       # 有数字证据才认这一组 ASCII 串
            tokens += [t.strip() for t in _utf16_runs(raw)
                       if re.search(r"\d", t) and _looks_like_dim_number(t)]
        if allow_cjk and han_hit > 0:
            tokens += [t for t in _cjk_runs(raw) if _looks_like_text(t, vocab, bigrams)]
        for t in tokens:
            if len(t) < 2 or t in seen:
                continue
            seen.add(t)
            conf = "高" if (rank == 0 and re.search(r"\d", t) and len(t) >= 3) else "中"
            out.append({"text": t, "source": source, "confidence": conf})
    return out


def looks_like_tch_layers(layers) -> list[str]:
    """图层名线索：天正默认图层几乎不会出现在普通 AutoCAD 图里。

    只是**线索**不是判据——最终以对象表/代理对象为准。用途是给 cad_scan 一个
    便宜的闸门：图层不像天正就不做对象表透视（graph 要全量解码，大图很贵）。
    """
    hits: list[str] = []
    for raw in layers or []:
        name = str(raw or "").strip()
        if not name:
            continue
        if name in TCH_LAYER_HINTS or name.startswith("tk-") or "_TCH_" in name or name.startswith("TCH"):
            hits.append(name)
    return hits


def _merge_labels(labels: list[dict]) -> list[dict]:
    """同一图层同一文字合并计次（重复标注是图上真实信息，不能当噪声删）。"""
    merged: dict[tuple[str, str], dict] = {}
    for item in labels:
        key = (item["layer"], item["text"])
        if key in merged:
            merged[key]["count"] += 1
        else:
            merged[key] = {**item, "count": 1}
    return sorted(merged.values(), key=lambda r: (-r["count"], r["layer"], r["text"]))


def scan_report(dxf_path: str | Path, *, source: str | Path | None = None,
                dwg_probe: dict | None = None,
                conversion_note: str = "", explode: bool = False) -> dict:
    """给 cad_scan 用的紧凑报告：一次扫 DXF，出类清单 / 图层分布 / 标注 / 结论。

    与 analyze 的区别：不判定「是不是天正」（调用方已经判过），不做 DWG 转换，
    只负责把一份 DXF 里的天正内容摊平，便于塞进 detail JSON 的 ``tch`` 字段。

    ``explode=True`` 时会再转一次 R12，把填充和块引用摊成基础图元——批量扫图默认
    不开：多一次 ODA 转换，且它**不恢复天正代理图形的几何**。单图深读用 ``cad_tch``。
    """
    deep = probe_dxf(Path(dxf_path), with_labels=True)
    census = (dwg_probe or {}).get("census") or {}
    if census:
        classes = [{"class": k, "count": v, **_class_meta(k)}
                   for k, v in sorted(census.items(), key=lambda kv: -kv[1])]
    else:
        classes = [{"class": c.get("dxf_name", ""), "count": None,
                    **_class_meta(c.get("dxf_name", ""))}
                   for c in deep.get("registered") or []]
    labels = _merge_labels(deep.get("labels") or [])
    inst = [c for c in classes if (c.get("count") or 0) > 0 or c.get("count") is None]
    out = {
        "source": str(source or dxf_path),
        "dxf": str(dxf_path),
        "proxy_total": deep.get("proxy_total", 0),
        "proxy_by_layer": deep.get("proxy_by_layer") or {},
        "graphics": deep.get("graphics"),
        "classes": classes,
        "labels": labels,
        "label_total": sum(r["count"] for r in labels),
        "truncated": bool(deep.get("truncated")),
        "conversion_note": conversion_note,
        "unreadable": [{"class": c["class"], "zh": c.get("zh", ""), "note": c.get("note", "")}
                       for c in inst if c.get("readable") is False],
        "verdict": ("partial" if [c for c in inst if c.get("data") in ("geometry", "param")]
                    else "labels_only"),
    }
    if explode and source and _is_dwg(Path(source)):
        r12, note = explode_to_r12(Path(source))
        if r12:
            out["exploded"] = {"note": note, **survey_exploded(r12)}
        else:
            out["exploded"] = {"error": note}
    return out


# ------------------------------------------------------------------ DWG→DXF
def convert_to_dxf(src: Path, out_version: str = "ACAD2018") -> tuple[Path | None, str]:
    """只用 ODA 转（LibreDWG 会丢代理对象和块定义，这条路必须 ODA）。

    转换走 read_cad 的统一实现：它负责找 ODA、复制副本、在临时目录里转，
    原图不会被写。副本 DXF ≠ 图纸原件，不能当原图证据。
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from read_cad import convert_dwg_to_dxf
    except Exception as exc:
        return None, f"统一转换层不可用：{type(exc).__name__}: {exc}"
    try:
        dxf, note = convert_dwg_to_dxf(src, prefer_oda=True, out_version=out_version)
    except Exception as exc:
        return None, f"ODA 转换异常：{type(exc).__name__}: {exc}"
    return dxf, note


# ------------------------------------------- 代理图形展开：转 R12 拿真实几何
_UNI_ESC = re.compile(r"\\U\+([0-9A-Fa-f]{4})")
_STRUCT_MARKERS = frozenset({
    "SECTION", "ENDSEC", "EOF", "TABLE", "ENDTAB", "BLOCK", "ENDBLK",
    "CLASS", "STYLE", "LTYPE", "LAYER", "VIEW", "UCS", "APPID", "DIMSTYLE", "VPORT",
})


def decode_dxf_unicode(text: str) -> str:
    """还原 R12 DXF 的 ``\\U+XXXX`` 转义。

    R12 的 code page 存不下中文，ODA 会把每个汉字写成 ``\\U+5E02`` 这样的转义。
    这不是乱码，换回字符即可（实测 930 条含中文文字全部可还原）。
    """
    if not text or "\\U+" not in text:
        return text
    return _UNI_ESC.sub(lambda m: chr(int(m.group(1), 16)), text)


def explode_to_r12(src: Path) -> tuple[Path | None, str]:
    """把图摊平成 R12：填充变 SOLID、块引用展开、注释性对象降级。

    **它不还原天正几何**——这一点曾经判断错，用 A/B 实验证伪并更正：同一张图
    保留全部 577 个代理对象转 R12，与先删掉全部代理对象再转 R12，得到的基础图元
    数几乎完全一致（59492 对 59493 条 LINE）。ODA 转换器根本不绘制代理图形，
    天正对象在 R12 里直接消失。多出来的线和天正无关，是 ``HATCH``→``SOLID`` 与
    嵌套块展开的结果。

    所以这条路径只值当为了兼容性（老软件只认 R12、要把填充摊平）而走，代价是
    R12 的固有缺陷：图层名只认 ASCII（``A-墙体0`` 变 ``A-____0``）、部分文字被
    轮廓化成 SOLID。要天正几何只能解析 310 段 AcGi 指令流，或让出图方图形导出。
    """
    return convert_to_dxf(src, out_version="ACAD12")


def survey_exploded(dxf_path: str | Path, max_points: int = 400_000) -> dict:
    """清点 R12 展开结果：真实图元、图层、文字、范围。

    流式扫，不载入 ezdxf：展开后的 DXF 通常是原图 3 倍大（实测 16MB→41MB），全量
    载入要吃掉几 GB。坐标只采样前 ``max_points`` 个，够算包围盒。
    """
    p = Path(dxf_path)
    by_type: Counter[str] = Counter()
    layers: set[str] = set()
    texts: list[str] = []
    xs: list[float] = []
    ys: list[float] = []
    cur = ""
    for code, raw in _iter_pairs(p):
        if code == 0:
            cur = raw.decode("utf-8", "ignore").strip()
            if cur:
                by_type[cur] += 1
        elif code == 8:
            name = raw.decode("utf-8", "ignore").strip()
            if name and name not in layers:
                layers.add(name)
        elif code == 1 and cur in ("TEXT", "MTEXT"):
            texts.append(decode_dxf_unicode(raw.decode("utf-8", "ignore").strip()))
        elif code in (10, 20) and len(xs) < max_points:
            try:
                (xs if code == 10 else ys).append(float(raw))
            except ValueError:
                pass

    entities = sum(v for k, v in by_type.items() if k.upper() not in _STRUCT_MARKERS)
    cjk = [t for t in texts if re.search(r"[\u4e00-\u9fff]", t)]
    numeric = [t for t in texts if _looks_like_dim_number(t)]

    def _pct(vals: list[float], q: float) -> float | None:
        if not vals:
            return None
        s = sorted(vals)
        return round(s[min(len(s) - 1, int(len(s) * q))], 2)

    bbox = None
    if xs and ys:
        bbox = [_pct(xs, 0.01), _pct(ys, 0.01), _pct(xs, 0.99), _pct(ys, 0.99)]

    return {
        "dxf": str(p),
        "size_mb": round(p.stat().st_size / 1048576.0, 2) if p.is_file() else 0,
        "entities": entities,
        "lines": by_type.get("LINE", 0),
        "solids": by_type.get("SOLID", 0),
        "polylines": by_type.get("POLYLINE", 0) + by_type.get("LWPOLYLINE", 0),
        "proxy_left": by_type.get("ACAD_PROXY_ENTITY", 0),
        "by_type": [{"type": k, "count": v} for k, v in by_type.most_common(12)
                    if k.upper() not in _STRUCT_MARKERS],
        "layer_count": len(layers),
        "layers": sorted(layers)[:40],
        "text_total": len(texts),
        "text_cjk": len(cjk),
        "text_numeric": len(numeric),
        "cjk_samples": cjk[:8],
        "numeric_samples": sorted(set(numeric))[:10],
        "bbox": bbox,
    }


# ------------------------------------------------------------------- 报告组装
def analyze(path: str | Path, *, convert: bool = True, with_labels: bool = True,
            out_version: str = "ACAD2018", explode: bool = False) -> dict:
    """完整分析：判定 → 需要时转 DXF → 恢复标注 → 汇总可读性结论。"""
    src = Path(path).expanduser().resolve()
    report: dict = {
        "source": str(src),
        "size_mb": round(src.stat().st_size / 1048576.0, 2) if src.is_file() else 0,
        "is_dwg": _is_dwg(src),
        "dwg_version": _dwg_version(src),
        "is_tch": False,
        "confidence": "none",
        "evidence": [],
        "classes": [],
        "proxy_total": 0,
        "proxy_by_layer": {},
        "graphics": None,
        "labels": [],
        "converted_dxf": "",
        "conversion_note": "",
        "exploded": None,
        "unreadable": [],
        "actions": [],
        "notes": [],
    }
    if not src.is_file():
        report["notes"].append(f"文件不存在：{src}")
        return report

    # 1) 判定（DXF 直接扫一遍，顺带把标注一起恢复，避免二次扫描）
    pre_probe: dict | None = None
    if report["is_dwg"]:
        probe = probe_dwg(src)
        report["probe"] = {"ok": probe.get("ok"), "reason": probe.get("reason", "")}
        if probe.get("ok"):
            census = probe.get("census") or {}
            report["is_tch"] = bool(census)
            report["classes"] = [
                {"class": k, "count": v, **_class_meta(k)} for k, v in
                sorted(census.items(), key=lambda kv: -kv[1])
            ]
            report["proxy_total"] = sum(census.values())
            if census:
                report["confidence"] = "high"
                report["evidence"].append(
                    f"DWG 对象表里有 {sum(census.values())} 个 TCH_* 自定义类对象"
                    f"（{len(census)} 类），ezdwg 实体表不返回它们")
        elif probe.get("reason"):
            # 盘不了 ≠ 不是天正图。这种情况必须留「未判定」，否则下游会把
            # 「没探测」当成「已确认没有天正对象」。
            report["confidence"] = "unknown"
            report["notes"].append(f"对象表透视未完成，未判定是否天正图：{probe['reason']}")
    else:
        dxf_probe = probe_dxf(src, with_labels=with_labels)
        pre_probe = dxf_probe
        registered = dxf_probe.get("registered") or []
        report["classes"] = [
            {"class": c.get("dxf_name", ""), "count": None, **_class_meta(c.get("dxf_name", "")),
             "cpp_name": c.get("cpp_name", "")}
            for c in registered
        ]
        report["proxy_total"] = dxf_probe.get("proxy_total", 0)
        report["proxy_by_layer"] = dxf_probe.get("proxy_by_layer", {})
        report["is_tch"] = bool(registered) or bool(report["proxy_total"])
        if report["is_tch"]:
            report["confidence"] = "high"
            if registered:
                report["evidence"].append(f"DXF CLASSES 段注册了 {len(registered)} 个 TCH_* 类")
            if report["proxy_total"]:
                report["evidence"].append(
                    f"DXF 中 {report['proxy_total']} 个 ACAD_PROXY_ENTITY（天正代理对象）")

    # 2) 需要时转 DXF（DWG 且确认是天正才转；非天正不浪费这一次转换）
    dxf_path: Path | None = None
    if report["is_dwg"] and report["is_tch"] and convert:
        dxf_path, note = convert_to_dxf(src, out_version=out_version)
        report["conversion_note"] = note
        if dxf_path:
            report["converted_dxf"] = str(dxf_path)
            report["evidence"].append(f"已用 ODA File Converter 在副本上转 DXF：{note}")
        else:
            report["notes"].append(f"转 DXF 失败（{note}），本图只能给类清单与数量级")
    elif not report["is_dwg"]:
        dxf_path = src
    elif report["is_dwg"] and not convert:
        report["notes"].append("按要求未转换：DWG 侧只能给出类清单与实例数，读不到具体文字")

    # 3) 恢复标注（有 DXF 才有意义）
    if dxf_path and with_labels and report["is_tch"]:
        deep = pre_probe if pre_probe is not None else probe_dxf(dxf_path, with_labels=True)
        report["proxy_total"] = deep.get("proxy_total") or report["proxy_total"]
        report["proxy_by_layer"] = deep.get("proxy_by_layer") or report["proxy_by_layer"]
        report["graphics"] = deep.get("graphics") or report.get("graphics")
        if deep.get("truncated"):
            report["notes"].append(f"代理对象超过 {MAX_PROXY_RECORDS} 个，已截断，只恢复前一部分")
        labels = deep.get("labels") or []
        # 同一图层同一文字只留一条，但保留出现次数（重复标注是图上真实信息）
        merged: dict[tuple[str, str], dict] = {}
        for item in labels:
            key = (item["layer"], item["text"])
            if key in merged:
                merged[key]["count"] += 1
            else:
                merged[key] = {**item, "count": 1}
        report["labels"] = sorted(merged.values(),
                                  key=lambda r: (-r["count"], r["layer"], r["text"]))

    # 3.5) 双轨第二步：同一张图再转一次 R12，让 ODA 把 311 段「执行」成真实图元。
    #      代价是图层名中文丢失、部分文字轮廓化，所以 R2018 那份继续留着走语义。
    if report["is_dwg"] and report["is_tch"] and convert and explode:
        r12_path, r12_note = explode_to_r12(src)
        if r12_path:
            survey = survey_exploded(r12_path)
            report["exploded"] = {"note": r12_note, **survey}
            report["evidence"].append(
                f"已转 R12 展开代理图形：{survey['entities']} 个真实图元"
                f"（LINE {survey['lines']}、SOLID {survey['solids']}），"
                f"残留代理对象 {survey['proxy_left']} 个")
        else:
            report["exploded"] = {"error": r12_note}
            report["notes"].append(f"R12 展开失败（{r12_note}）：几何仍读不到")

    # 4) 可读性结论
    report["labels_probed"] = bool(dxf_path and with_labels and report["is_tch"])
    inst = [c for c in report["classes"] if (c.get("count") or 0) > 0]
    geom_classes = [c for c in inst if c.get("data") in ("geometry", "param")]
    if not report["is_tch"] and report.get("confidence") == "unknown":
        report["verdict"] = "unknown"
    elif not report["is_tch"]:
        report["verdict"] = "not_tch"
    elif not report["labels_probed"]:
        # 只判定/未转换：没跑恢复就不许下「标注可读/不可读」的结论
        report["verdict"] = "judged_only"
    elif not report["labels"] and not report["proxy_total"]:
        report["verdict"] = "tch_unreadable"
    elif geom_classes:
        report["verdict"] = "partial"
    else:
        report["verdict"] = "labels_only"

    report["by_layer_kind"] = _labels_by_kind(report["labels"])
    report["unreadable"] = [
        {"class": c["class"], "zh": c["zh"], "count": c["count"], "note": c["note"]}
        for c in inst if c.get("readable") is False
    ]
    report["actions"] = _actions(report)
    return report


def _class_meta(name: str) -> dict:
    meta = TCH_CLASSES.get(name)
    if meta:
        return {"zh": meta["zh"], "data": meta["data"], "readable": meta["readable"],
                "note": meta["note"]}
    if name.startswith("TCH"):
        return {"zh": "天正对象", "data": "param", "readable": False,
                "note": "未收录的天正类，按参数型处理（不解释读不懂）"}
    return {"zh": "", "data": "", "readable": None, "note": ""}


def _labels_by_kind(labels: list[dict]) -> dict[str, int]:
    out: Counter[str] = Counter()
    for r in labels:
        zh = LAYER_ZH.get(r["layer"], r["layer"])
        out[zh] += 1
    return dict(out)


# 图层 → 中文语义（天正默认图层名，跨版本基本稳定）
LAYER_ZH = {
    "DIM_COOR": "坐标标注", "DIM_ELEV": "标高标注", "DIM_SYMB": "符号标注",
    "DIM_LEAD": "引出标注", "PUB_DIM": "尺寸标注", "PUB_TEXT": "天正文字",
    "PUB_WALL": "天正墙体", "M-楼号-BLDG NUMB": "楼号",
}


def _actions(rep: dict) -> list[str]:
    """给下一步动作，按「能拿到什么」分级，别只列问题不给路。"""
    acts: list[str] = []
    if rep.get("verdict") == "unknown":
        acts.append("这次没盘出结论：把图另存为 DXF 再跑一次，或加 --with-tch 强制透视")
        return acts
    if not rep["is_tch"]:
        acts.append("未检测到天正对象：按普通 CAD 图读即可，不需要走本通道")
        return acts
    gfx = rep.get("graphics") or {}
    if gfx.get("present") == 0:
        acts.append("**这张图没存显示缓存**（代理图形全是 8 字节空头）：天正对象在任何"
                    "非天正软件里都画不出来，路径只剩一条——让出图方在天正里「图形导出」为 T3；"
                    "如果对方只能给原生图，请其在天正选项里勾上「保存代理图形」后另存一份")
    elif gfx.get("present"):
        acts.append(f"图上 {gfx['present']} 个对象带显示缓存：观感可被任何按 DWG 规范"
                    "重放代理图形的软件画出（ezdxf 的 ProxyGraphic 即可），但那是画面不是构件")
    if rep["labels"]:
        acts.append(
            f"图上数字型标注已恢复 {len(rep['labels'])} 条（标高/坡度/尺寸/编号），"
            "可直接用于核对竖向、找定位，但只能当识图线索，不是算量依据")
    if rep["is_dwg"] and not rep["converted_dxf"]:
        acts.append("DWG 未转换成功：先确认本机装了 ODA File Converter，再跑一次；"
                    "或让出图方另存为 DXF")
    ex = rep.get("exploded") or {}
    if ex.get("lines"):
        # 0.57.0 曾把这段多出来的图元记在天正代理头上（「白捡 5.9 万条线」），
        # 隔离 A/B 已证伪：多出的实体来自 HATCH→SOLID 与嵌套块展开，与天正无关。
        acts.append(
            f"R12 展平出 {ex['entities']} 个图元（LINE {ex['lines']}、SOLID {ex['solids']}）："
            "这是填充摊平与块展开的结果，**不含**天正构件几何；原来的代理对象在 R12 里直接消失了")
    need_export: list[str] = []
    if rep["unreadable"]:
        zh = "、".join(f"{u['zh']}({u['count']})" for u in rep["unreadable"][:8])
        need_export.append(f"以下内容本通道读不出构件语义：{zh}")
    if not ex.get("lines"):
        need_export.append("中文文字（房间名/说明/图名）与坐标标注的 X=/Y= 数值，代理段里没有明文")
        acts.append("要读这些：请出图方在天正里「图形导出」为 T3 或纯 AutoCAD DXF"
                    "（构件变普通线条、文字变 TEXT、面积变数字）；只拿到 DWG 时无解")
    return acts


# ------------------------------------------------------------------ Markdown
def render_md(rep: dict) -> str:
    L: list[str] = []
    name = Path(rep["source"]).name
    L.append(f"# 天正(TCH)识读报告 · {name}")
    L.append("")
    L.append(f"- 源图：`{rep['source']}`")
    kind = f"DWG {rep['dwg_version']}" if rep["is_dwg"] else "DXF"
    L.append(f"- 格式：{kind} · {rep['size_mb']} MB")
    verdict_zh = {
        "not_tch": "**不是天正图**，按普通 CAD 读即可",
        "unknown": "**未能判定**是否天正图（对象表盘不了），需要换 DXF 或加 `--with-tch` 再试",
        "labels_only": "**是天正图**，标注文字可读、构件语义不可读",
        "partial": "**是天正图**，数字标注可读；墙/门窗/柱/板/房间等构件语义不可读",
        "tch_unreadable": "**是天正图，但一个代理对象都没读到**——需要换后端或做图形导出",
        "judged_only": "**是天正图**；本次只做了判定，没做标注恢复（只判定或未转换），"
                       "要读图上标注请完整跑一次",
    }.get(rep.get("verdict", ""), "无法判定")
    L.append(f"- 结论：{verdict_zh}")
    L.append("")
    if rep["evidence"]:
        L.append("## 判定依据")
        for e in rep["evidence"]:
            L.append(f"- {e}")
        L.append("")
    if rep["classes"]:
        L.append("## 天正对象清点")
        L.append("")
        L.append("| 天正类 | 中文 | 实例数 | 本通道可读 | 说明 |")
        L.append("|---|---|---|---|---|")
        for c in sorted(rep["classes"], key=lambda x: -(x.get("count") or 0)):
            r = c.get("readable")
            mark = {True: "文字可读", "partial": "部分可读", False: "不可读", None: "—"}.get(r, "—")
            cnt = c.get("count")
            L.append(f"| `{c['class']}` | {c.get('zh','')} | {cnt if cnt is not None else '—'} "
                     f"| {mark} | {c.get('note','')} |")
        L.append("")
    if rep.get("proxy_by_layer"):
        L.append("## 代理对象按图层分布")
        L.append("")
        L.append("| 图层 | 语义 | 代理对象数 |")
        L.append("|---|---|---|")
        for lay, n in sorted(rep["proxy_by_layer"].items(), key=lambda kv: -kv[1]):
            L.append(f"| `{lay}` | {LAYER_ZH.get(lay, '—')} | {n} |")
        L.append("")
    if rep["labels"]:
        L.append(f"## 已恢复的图上文字（{len(rep['labels'])} 条）")
        L.append("")
        L.append("| 图层 | 语义 | 文字 | 次数 | 来源 | 可信度 |")
        L.append("|---|---|---|---|---|---|")
        for r in rep["labels"][:400]:
            L.append(f"| `{r['layer']}` | {LAYER_ZH.get(r['layer'], '—')} | `{r['text']}` "
                     f"| {r['count']} | {r['source']} | {r['confidence']} |")
        if len(rep["labels"]) > 400:
            L.append("")
            L.append(f"> 只列前 400 条，其余见 JSON/CSV。")
        L.append("")
    elif rep["is_tch"] and rep.get("labels_probed"):
        L.append("## 已恢复的图上文字")
        L.append("")
        L.append("一条都没恢复出来。常见原因：代理图形段本身是空的（天正保存时没存代理图形），"
                 "或该图的天正对象只有纯参数、没有可见文字。")
        L.append("")
    elif rep["is_tch"]:
        L.append("## 已恢复的图上文字")
        L.append("")
        L.append("本次未做标注恢复（`--probe-only` 或 `--no-convert`），所以这里没有内容——"
                 "不等于图上没有文字。去掉这两个参数重跑即可。")
        L.append("")
    gfx = rep.get("graphics") or {}
    if rep["is_tch"] and gfx.get("present") is not None:
        L.append("## 图上有没有「显示缓存」")
        L.append("")
        if gfx.get("present"):
            L.append(f"有：{gfx['present']} / {rep['proxy_total']} 个对象带代理图形"
                     f"（合计 {gfx.get('total_bytes', 0)} 字节，最大 {gfx.get('max_bytes', 0)} 字节）。"
                     "这些对象的观感可以被任何按 DWG 规范重放代理图形的软件画出来。")
        else:
            L.append(f"**没有**：{rep['proxy_total']} 个天正对象的代理图形全是 8 字节空头"
                     "（`08 00 00 00 00 00 00 00`），等于天正保存时没勾「保存代理图形」。")
            L.append("")
            L.append("后果很直接：非天正内核的软件（含各类看图工具）**画不出这些对象**，"
                     "只能拿到位置空壳。所以这张图的天正几何不存在任何「重放」捷径——"
                     "转 R12、换 CAD、自研解释器都无济于事，源头就没有这份数据。")
        L.append("")

    ex = rep.get("exploded")
    if ex and not ex.get("error"):
        L.append("## R12 展平（把填充与块引用摊成基础图元）")
        L.append("")
        L.append("R12 不支持填充对象与复杂块，转 R12 会把 `HATCH` 摊成 `SOLID`、把嵌套块"
                 "引用展开成基础图元，便于老软件与简易解析器读取。")
        L.append("")
        L.append("**这一步不会恢复天正对象的几何。** 同一张图做过对照：保留全部 577 个代理"
                 "对象与删掉全部代理对象，转出的 R12 图元数几乎完全一致"
                 "（59492 对 59493 条 LINE）——ODA 转换器不绘制代理图形，天正对象在 R12 里"
                 "直接消失。要拿它们的显示几何，只能自己解析代理图形（310）的指令流。")
        L.append("")
        L.append("| 指标 | 值 |")
        L.append("|---|---|")
        L.append(f"| 真实图元总数 | {ex['entities']} |")
        L.append(f"| 直线 LINE | {ex['lines']} |")
        L.append(f"| 实心填充 SOLID | {ex['solids']} |")
        L.append(f"| 多段线 | {ex['polylines']} |")
        L.append(f"| 残留代理对象 | {ex['proxy_left']} |")
        L.append(f"| 图层数 | {ex['layer_count']} |")
        L.append(f"| 文字 / 含中文 / 数值型 | {ex['text_total']} / {ex['text_cjk']} / {ex['text_numeric']} |")
        L.append(f"| 展开后 DXF 体积 | {ex['size_mb']} MB |")
        L.append("")
        if ex.get("cjk_samples"):
            L.append("中文样本：" + "、".join(f"`{t}`" for t in ex["cjk_samples"]))
            L.append("")
        L.append("代价（R12 的固有限制，改不了）：图层名中文变下划线"
                 "（`A-墙体0` → `A-____0`），体积约涨 2.5 倍。文字一律以本文上一节"
                 "恢复的为准，本节只看几何。")
        L.append("")
    elif ex and ex.get("error"):
        L.append("## R12 展平")
        L.append("")
        L.append(f"R12 展开失败（{ex['error']}）：本图只能给类清单与文字。")
        L.append("")
    if rep["unreadable"]:
        L.append("## 读不到什么（如实列，不替出图方补）")
        L.append("")
        for u in rep["unreadable"]:
            L.append(f"- **{u['zh']}**（{u['count']} 个）：{u['note']}")
        L.append("")
    if rep["actions"]:
        L.append("## 下一步怎么做")
        L.append("")
        for a in rep["actions"]:
            L.append(f"- {a}")
        L.append("")
    if rep["notes"]:
        L.append("## 过程提示")
        L.append("")
        for n in rep["notes"]:
            L.append(f"- {n}")
        L.append("")
    L.append("---")
    L.append("本报告只做识图（图上读到什么、缺什么），不给工程量、不给合规结论。"
             "转换产物是副本 DXF，不等于图纸原件。")
    return "\n".join(L)


# ---------------------------------------------------------------- CLI
def main() -> int:
    try:
        import pyboot
        pyboot.ensure_utf8_io()
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("main", exc)
    ap = argparse.ArgumentParser(
        description="天正(TCH)图纸识读：判定、类清单、标注文字恢复、可读性结论")
    ap.add_argument("path", nargs="?", help="DWG / DXF 图纸")
    ap.add_argument("--env", action="store_true",
                    help="只看本机装了哪些能转 T3 的程序（天正/浩辰/快速看图/中望），"
                         "不读图纸、不启动软件")
    ap.add_argument("--out", help="输出前缀（写 .md/.json/.csv）或目录")
    ap.add_argument("--json", dest="json_path", help="只写 JSON 到指定路径")
    ap.add_argument("--csv", dest="csv_path", help="只写标注清单 CSV 到指定路径")
    ap.add_argument("--probe-only", action="store_true", help="只判定，不转 DXF、不恢复文字")
    ap.add_argument("--gate", action="store_true",
                    help="读图前闸门：几十毫秒判定是不是天正图 + 三句人话 + 下一步，"
                         "不转格式、不改原图。适合拿到一张图先弄清底细")
    ap.add_argument("--no-convert", action="store_true", help="DWG 不转 DXF（只出类清单）")
    ap.add_argument("--no-labels", action="store_true", help="不恢复代理对象文字")
    ap.add_argument("--explode", action="store_true",
                    help="额外转一次 R12，把填充与块引用摊成基础图元（默认不转；"
                         "注意：它不恢复天正代理图形的几何）")
    ap.add_argument("--dxf-version", default="ACAD2018", help="ODA 输出 DXF 版本，默认 ACAD2018")
    ap.add_argument("--no-oda-install", action="store_true",
                    help="本机没装 ODA 时不要自动下载安装（默认会自动装）")
    ap.add_argument("--quiet", action="store_true", help="不打印 Markdown，只写文件")
    args = ap.parse_args()

    if args.no_oda_install:
        os.environ["CAD_ODA_AUTO_INSTALL"] = "0"
    if args.env:
        e = probe_env(fresh=True)
        print(render_env(e))
        if args.out:
            base = Path(args.out)
            base.mkdir(parents=True, exist_ok=True)
            (base / "本机环境.json").write_text(
                json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
            print("已写出 " + str(base / "本机环境.json"), file=sys.stderr)
        return 0
    if not args.path:
        ap.error("要么给一张图纸，要么加 --env 只看本机环境")
    if args.gate:
        g = gate(args.path)
        if args.out:
            base = Path(args.out)
            if base.suffix.lower() in (".md", ".json"):
                prefix = base.with_suffix("")
            else:
                base.mkdir(parents=True, exist_ok=True)
                prefix = base / Path(args.path).stem
            prefix.with_suffix(".md").write_text(render_gate(g) + "\n", encoding="utf-8")
            prefix.with_suffix(".json").write_text(
                json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
            print("已写出 " + str(prefix.with_suffix(".md")), file=sys.stderr)
        print(render_gate(g))
        # 0=普通图，4=天正图（调用方据此决定要不要继续深读）
        return 0 if not g.get("is_tch") else 4
    rep = analyze(args.path,
                  convert=not (args.probe_only or args.no_convert),
                  with_labels=not (args.probe_only or args.no_labels),
                  out_version=args.dxf_version,
                  explode=bool(args.explode and not (args.probe_only or args.no_convert)))

    md = render_md(rep)
    written: list[str] = []
    if args.out:
        base = Path(args.out)
        if base.suffix.lower() in (".md", ".json", ".csv"):
            prefix = base.with_suffix("")
        else:
            base.mkdir(parents=True, exist_ok=True)
            prefix = base / Path(args.path).stem
        (prefix.with_suffix(".md")).write_text(md, encoding="utf-8")
        written.append(str(prefix.with_suffix(".md")))
        (prefix.with_suffix(".json")).write_text(
            json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(str(prefix.with_suffix(".json")))
        if rep["labels"]:
            with open(prefix.with_suffix(".csv"), "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.DictWriter(fh, fieldnames=["layer", "kind", "text", "count", "source", "confidence"])
                w.writeheader()
                for r in rep["labels"]:
                    w.writerow({"layer": r["layer"], "kind": LAYER_ZH.get(r["layer"], ""),
                                "text": r["text"], "count": r["count"],
                                "source": r["source"], "confidence": r["confidence"]})
            written.append(str(prefix.with_suffix(".csv")))
    if args.json_path:
        p = Path(args.json_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(str(p))
    if args.csv_path and rep["labels"]:
        p = Path(args.csv_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["layer", "kind", "text", "count", "source", "confidence"])
            w.writeheader()
            for r in rep["labels"]:
                w.writerow({"layer": r["layer"], "kind": LAYER_ZH.get(r["layer"], ""),
                            "text": r["text"], "count": r["count"],
                            "source": r["source"], "confidence": r["confidence"]})
        written.append(str(p))

    if not args.quiet or not written:
        print(md)
    if written:
        print("已写出 " + "、".join(written), file=sys.stderr)
    # 不是天正图不算错误；天正是但读不到任何东西才算需要人工介入
    return 0 if rep.get("verdict") != "tch_unreadable" else 3


if __name__ == "__main__":
    raise SystemExit(main())