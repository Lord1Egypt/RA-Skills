#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_triage.py — 图纸目录体检：一条命令回答「这堆图哪些能用、哪些要去要 T3」。

为什么需要它
------------
真实工作流不是「打开一张图读一读」，而是「拿到一整个目录，先判断哪几张有用」。
而天正图有一个反直觉的事实：**它可能是个空壳**。天正保存时若没勾「保存代理图形」，
墙、门窗、房间在 DWG 里只有一个几十字节的壳，几何与参数都不在文件里——任何非天正
软件（含各类看图工具）都画不出来，转格式、换 CAD、自研解释器一律无解。

所以体检的价值不在「读出内容」，而在**尽早分流**：
  · 这张是普通图 → 直接 `read_cad` 读，别浪费时间
  · 这张是天正空壳 → 现在就去找出图方要「图形导出」T3，不要试图解析
  · 这张天正图带显示缓存 → 几何可重放，值得深读
  · 这张读不动 → 加密/损坏/超大，单独处理

判定依据（都能落到具体数字，不靠猜）
------------------------------------
1. **天正对象**：DWG 走 ezdwg 对象表的 ``type_name``（``TCH_*``，实体表里看不到，
   必须看对象表）；DXF 走 CLASSES 段 + ``ACAD_PROXY_ENTITY`` 计数。
2. **显示缓存**：
   · DXF 侧**实测**——代理对象的图形长度字段（R2010+ 组码 ``160``，早期 ``92``）
     为 8 时只有空头 ``08 00 00 00 00 00 00 00``，等于没存。
   · DWG 侧**推定**——对象表里每个天正对象有 ``data_size``，几百字节装不下一条
     墙的显示指令流。经验阈值：全部 < 900B 判空、出现 > 3000B 判有；中间地带
     标「未确认」，加 ``--deep`` 转换后实测。
3. **普通文字**：TEXT/MTEXT/ATTRIB 条数。天正空壳图里这部分照常可读，是「现在
   就能拿到什么」的真实答案。

CLI
---
  python3 run_cad.py cad_triage 图纸目录                  # 体检（快，DWG 不转换）
  python3 run_cad.py cad_triage 图纸目录 --deep            # 天正图额外转 DXF 实测缓存
  python3 run_cad.py cad_triage 图纸目录 --out out/triage   # 写 md/csv/json
  python3 run_cad.py cad_triage 图纸目录 --jobs 4 --limit 50
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

# vendor 里是 ezdxf/ezdwg 等随包依赖；子进程（spawn）重新导入本模块时也要能找到
_VENDOR = Path(__file__).resolve().parent.parent / "vendor"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import cad_tch as TCH  # noqa: E402

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")


# ------------------------------------------------------------------ 结论字典
# key -> (短名, 一句话含义, 建议动作模板)
VERDICTS: dict[str, tuple[str, str, str]] = {
    "plain": ("可直读",
              "普通 CAD 图，没有天正对象：文字、图层、几何都能直读",
              "直接读：`read_cad <文件>`；要结构化证据加 `--json`"),
    "tch_cached": ("天正·有显示缓存",
                   "天正对象带屏幕缓存，几何可以重放成真实图元",
                   "深读：`cad_tch <文件>`；几何可重放，构件参数仍需图形导出"),
    "tch_shell": ("天正空壳·要 T3",
                  "天正对象没存显示缓存：几何与参数都不在文件里，解析无解",
                  "向出图方要天正「图形导出」T3（或勾选「保存代理图形」另存）；"
                  "现在只能读普通文字"),
    "tch_unknown": ("天正·缓存未确认",
                    "有大量天正对象，但是否存了显示缓存还没实测",
                    "加 `--deep` 转一次 DXF 实测；或直接按空壳处理去要 T3"),
    "broken": ("读不动", "文件损坏、加密、版本过旧或超出体积上限", "单独检查该文件"),
}

GFX_ZH = {"present": "有", "empty": "空", "unknown": "未确认", "none": "—"}

DEFAULT_PATTERNS = ("*.dwg", "*.dxf")
# 超过这个体积不做对象表透视（read_graph 要全量解码，大图会吃内存）
DEFAULT_MAX_MB = 120.0


# ------------------------------------------------------------------ 文件枚举
def iter_files(roots: list[Path], patterns: tuple[str, ...], recursive: bool,
               skip: tuple[str, ...] = ()) -> list[Path]:
    out: list[Path] = []
    skip_set = {s.lower() for s in skip}
    for root in roots:
        if root.is_file():
            out.append(root)
            continue
        if not root.is_dir():
            print(f"⚠️ 跳过不存在的路径：{root}", file=sys.stderr)
            continue
        walker = root.rglob("*") if recursive else root.glob("*")
        for p in walker:
            if not p.is_file():
                continue
            low = p.name.lower()
            if low.startswith("~$") or low.startswith("."):
                continue
            if any(s and s in str(p).lower() for s in skip_set):
                continue
            if not any(p.match(pat) or p.suffix.lower() == pat[1:] for pat in patterns):
                continue
            out.append(p)
    # 去重（同一个文件被多个 --glob 命中）+ 稳定排序（目录、文件名）
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in sorted(out, key=lambda x: (str(x.parent), x.name.lower())):
        key = str(p.resolve())
        if key in seen:
            continue
        seen.add(key)
        uniq.append(p)
    return uniq


# ------------------------------------------------------- DWG：对象表透视 + 缓存推定
def _entity_stats(entities) -> tuple[int, int, dict]:
    types: Counter[str] = Counter()
    for e in entities:
        types[str(getattr(e, "type_name", "") or "?")] += 1
    texts = (types.get("TEXT", 0) + types.get("MTEXT", 0)
             + types.get("ATTRIB", 0) + types.get("ATTDEF", 0))
    return len(entities), texts, dict(types.most_common(12))


def gfx_hint(sizes: list[int]) -> tuple[str, str]:
    """从 DWG 侧天正对象的 data_size 推显示缓存有没有存。

    只做「明显空 / 明显有」两头的判断，中间地带老实说未确认——这是推定，不是实测。
    依据：一条墙的 AcGi 显示指令流至少几百字节，而空壳对象整体只有几十到几百字节。
    """
    if not sizes:
        return "none", ""
    n = len(sizes)
    mx = sizes[-1]
    big = sum(1 for s in sizes if s > 1200)
    if mx > 3000 or big >= max(3, n // 200):
        return "present", f"对象数据最大 {mx} B"
    if mx < 900:
        return "empty", f"对象数据最大仅 {mx} B（装不下一条墙的显示指令流）"
    return "unknown", f"对象数据最大 {mx} B，落在灰区"


def inspect_dwg(path: Path, max_mb: float) -> dict:
    row: dict = {"format": "dwg"}
    size_mb = path.stat().st_size / 1048576.0
    row["version"] = TCH._dwg_version(path)
    if not row["version"]:
        row["error"] = "文件头不是 AC10xx，可能不是 DWG（扩展名不符或文件损坏）"
        return row
    if size_mb > max_mb:
        row["skipped"] = f"{size_mb:.0f} MB 超过体检上限 {max_mb:.0f} MB"
        return row
    try:
        import ezdwg
    except ImportError:
        row["error"] = "ezdwg 不可用（vendor 未安装）"
        return row
    try:
        graph = ezdwg.read_graph(str(path))
    except Exception as exc:
        row["error"] = f"ezdwg 读不动：{type(exc).__name__}: {exc}"
        return row

    ents, texts, types = _entity_stats(graph.entities)
    row.update({"entities": ents, "texts": texts, "entity_types": types,
                "layers": len(graph.layers), "blocks": len(graph.block_headers)})

    tch_objs = [o for o in graph.objects
                if str(getattr(o, "type_name", "") or "").startswith("TCH")]
    row["tch_total"] = len(tch_objs)
    if tch_objs:
        census = Counter(str(o.type_name) for o in tch_objs)
        row["tch_classes"] = dict(census.most_common())
        sizes = sorted(int(getattr(o, "data_size", 0) or 0) for o in tch_objs)
        gfx, why = gfx_hint(sizes)
        row.update({"gfx": gfx, "gfx_basis": "推定（DWG 对象数据量）", "gfx_note": why,
                    "data_median": sizes[len(sizes) // 2], "data_max": sizes[-1]})
    return row


# --------------------------------------------------------- DXF：流式扫（实测缓存）
def inspect_dxf(path: Path) -> dict:
    row: dict = {"format": "dxf", "version": ""}
    try:
        deep_rep = TCH.probe_dxf(path, with_labels=False)
    except Exception as exc:
        row["error"] = f"DXF 扫描失败：{type(exc).__name__}: {exc}"
        return row
    if not deep_rep.get("ok"):
        row["error"] = str(deep_rep.get("reason") or "DXF 无法流式解析")
        return row

    gfx = deep_rep.get("graphics") or {}
    proxy_total = deep_rep.get("proxy_total") or 0
    row.update({
        "entities": deep_rep.get("entities"),
        "texts": deep_rep.get("texts"),
        "entity_types": deep_rep.get("entity_types") or {},
        "layers": None,
        "tch_total": proxy_total,
        "gfx_basis": "实测（代理对象图形长度字段）",
        "gfx_note": (f"{gfx.get('present', 0)}/{proxy_total} 个对象带图形数据"
                     if proxy_total else ""),
        "gfx": ("present" if (gfx.get("present") or 0) > 0
                else ("empty" if proxy_total else "none")),
    })
    if proxy_total:
        layers = deep_rep.get("proxy_by_layer") or {}
        row["tch_classes"] = {str(k): v for k, v in
                              sorted(layers.items(), key=lambda kv: -kv[1])[:12]}
        row["tch_layers"] = dict(sorted(layers.items(), key=lambda kv: -kv[1])[:12])
        row["gfx_bytes"] = gfx.get("total_bytes")
    return row


# ------------------------------------------------------------ 深检：转 DXF 再实测
def deep_probe(row: dict, max_labels: int = 20) -> None:
    """对天正图做一次 ODA 转换，把「推定」变「实测」，并顺手捞标注条数。

    只在 ``--deep`` 下走：每张图多一次转换（几秒到几十秒）。转换产物是临时副本，
    读完立刻删，不在用户目录里留垃圾。
    """
    src = Path(row["path"])
    dxf, note = TCH.convert_to_dxf(src, out_version="ACAD2018")
    row["deep_note"] = note
    if not dxf:
        row["deep_error"] = note or "转换失败"
        return
    try:
        rep = TCH.probe_dxf(dxf, with_labels=True)
        gfx = rep.get("graphics") or {}
        proxy_total = rep.get("proxy_total") or 0
        labels = rep.get("labels") or []
        row.update({
            "gfx": ("present" if (gfx.get("present") or 0) > 0
                    else ("empty" if proxy_total else "none")),
            "gfx_basis": "实测（转换后读代理对象图形字段）",
            "gfx_note": f"{gfx.get('present', 0)}/{proxy_total} 个对象带图形数据",
            "gfx_bytes": gfx.get("total_bytes"),
            # 不覆盖 DWG 侧的实体/文字数：DXF 的 ENTITIES 段不含块内文字，两者口径不同，
            # 混用会让同一张图在 --deep 前后给出不同的「文字数」。分开记，报告用 DWG 侧。
            "texts_dxf": rep.get("texts"),
            "entities_dxf": rep.get("entities"),
            "texts": row.get("texts") if row.get("texts") is not None else rep.get("texts"),
            "entities": row.get("entities") if row.get("entities") is not None
                        else rep.get("entities"),
            "labels": len(labels),
            "label_samples": [str(x.get("text")) for x in labels[:6]],
            "proxy_total_dxf": proxy_total,
        })
        if (gfx.get("present") or 0) > 0:
            row["replay"] = replay_probe(dxf)
    except Exception as exc:
        row["deep_error"] = f"{type(exc).__name__}: {exc}"
    finally:
        # convert_dwg_to_dxf 把 DXF 放在独立临时目录里，读完整目录删掉
        import shutil
        shutil.rmtree(dxf.parent, ignore_errors=True)


def replay_probe(dxf_path: Path, limit: int = 200) -> dict:
    """用 ezdxf 的 ProxyGraphic 重放代理图形，数一数能还原多少图元。

    只有「真的存了显示缓存」的图才有东西可放（本技能抽样 26 张真实图纸，缓存全为
    空，所以这条分支在现有样本上跑不到）。失败不抛错，只记原因——体检不该因为
    一张怪图整体崩掉。
    """
    try:
        import ezdxf
        from ezdxf.proxygraphic import ProxyGraphic
    except Exception as exc:
        return {"ok": False, "reason": f"ezdxf 不可用：{exc}"}
    try:
        doc = ezdxf.readfile(str(dxf_path))
    except Exception as exc:
        return {"ok": False, "reason": f"DXF 读不动：{type(exc).__name__}: {exc}"}
    types: Counter[str] = Counter()
    ok = 0
    total = 0
    for ent in doc.modelspace():
        if ent.dxftype() != TCH.PROXY_TYPE:
            continue
        if ok >= limit:
            break
        data = getattr(ent, "proxy_graphic", None)
        if not data:
            continue
        try:
            items = list(ProxyGraphic(data, doc=doc).virtual_entities())
        except Exception:
            continue
        ok += 1
        total += len(items)
        for it in items:
            types[it.dxftype()] += 1
    return {"ok": True, "objects": ok, "entities": total,
            "by_type": dict(types.most_common(8))}


# ------------------------------------------------------------------ 单图体检
def inspect_one(path_str: str, deep: bool = False,
                max_mb: float = DEFAULT_MAX_MB) -> dict:
    """体检一张图。返回的行结构就是报告/CSV/JSON 的同一份数据。"""
    path = Path(path_str)
    t0 = time.time()
    row: dict = {
        "path": str(path),
        "name": path.name,
        "dir": str(path.parent),
        "format": path.suffix.lower().lstrip("."),
        "size_mb": round(path.stat().st_size / 1048576.0, 2) if path.exists() else 0,
        "version": "",
        "entities": None, "texts": None, "layers": None, "blocks": None,
        "tch_total": 0, "tch_classes": {}, "gfx": "none", "gfx_basis": "",
        "gfx_note": "", "labels": None, "label_samples": [], "replay": None,
        "error": "", "skipped": "", "verdict": "", "seconds": 0.0,
    }
    try:
        if not path.is_file():
            row["error"] = "文件不存在"
        elif path.stat().st_size < 64:
            row["error"] = "文件过小，疑似空文件"
        elif row["format"] == "dwg":
            row.update(inspect_dwg(path, max_mb))
        elif row["format"] == "dxf":
            row.update(inspect_dxf(path))
        else:
            row["error"] = f"不支持的格式 .{row['format']}"
    except Exception as exc:  # 单图异常不能拖垮整批
        row["error"] = f"{type(exc).__name__}: {exc}"

    if not row["error"] and not row["skipped"] and deep and row.get("tch_total"):
        try:
            deep_probe(row)
        except Exception as exc:
            row["deep_error"] = f"{type(exc).__name__}: {exc}"

    row["verdict"] = decide(row)
    row["seconds"] = round(time.time() - t0, 2)
    return row


def decide(row: dict) -> str:
    if row.get("error") or row.get("skipped"):
        return "broken"
    if not row.get("tch_total"):
        return "plain"
    gfx = row.get("gfx") or "unknown"
    if gfx == "present":
        return "tch_cached"
    if gfx == "empty":
        return "tch_shell"
    return "tch_unknown"


# ---------------------------------------------------------------------- 报告
def _main_class(row: dict) -> str:
    classes = row.get("tch_classes") or {}
    if not classes:
        return ""
    parts = []
    for name, cnt in list(classes.items())[:3]:
        zh = TCH.TCH_CLASSES.get(name, {}).get("zh", "")
        parts.append(f"{name}{f'({zh})' if zh else ''}×{cnt}")
    return "、".join(parts)


def _md_table(rows: list[dict], cols: list[tuple[str, str]]) -> list[str]:
    out = ["| " + " | ".join(h for h, _ in cols) + " |",
           "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(k, "") if r.get(k) is not None else "—")
                                    for _, k in cols) + " |")
    return out


def render_md(rep: dict) -> str:
    rows = rep["files"]
    for r in rows:  # 计算字段摊平，表格按 key 直取
        r["_main_class"] = _main_class(r)
        r["_gfx_zh"] = GFX_ZH.get(r.get("gfx") or "none", "—")
        r["_replay_note"] = ""
        if r.get("replay") and r["replay"].get("ok"):
            r["_replay_note"] = (f"{r['replay'].get('entities')} 个图元"
                                 f"（{r['replay'].get('objects')} 个对象）")
    L: list[str] = []
    L.append("# 图纸目录体检")
    L.append("")
    L.append(f"- 目录：`{rep['roots']}`")
    L.append(f"- 共 **{rep['total']}** 张图纸（{rep['by_ext']}），"
             f"其中 {rep['skipped']} 张损坏/超大读不动")
    L.append(f"- 用时：{rep['seconds']:.1f} s"
             + ("（含 --deep 转换）" if rep.get("deep") else "（快速模式，未转换 DWG）"))
    L.append("")
    L.append("> 判定口径：天正对象看对象表里的 `TCH_*` 类；显示缓存 DXF 侧为实测，"
             "DWG 侧为**推定**（依据对象数据量，加 `--deep` 可实测）。"
             "「天正空壳」意味着几何与参数都不在文件里，转格式、换软件、写解释器都无解，"
             "只能让出图方「图形导出」T3。")
    L.append("")

    L.append("## 结论分布")
    L.append("")
    L.append("| 结论 | 张数 | 含义 |")
    L.append("|---|---|---|")
    for key, (zh, meaning, _) in VERDICTS.items():
        n = rep["counts"].get(key, 0)
        if n:
            L.append(f"| {zh} | {n} | {meaning} |")
    L.append("")

    deep = bool(rep.get("deep"))
    shell_cols = [("文件", "name"), ("大小 MB", "size_mb"), ("天正对象", "tch_total"),
                  ("主要类型", "_main_class"), ("可读文字", "texts"), ("缓存依据", "gfx_note")]
    if deep:
        shell_cols.append(("可恢复标注", "labels"))
    groups = [("tch_shell", "要 T3 的图（天正空壳）",
               "这些图的墙、门窗、房间在文件里只有空壳，几何和参数都不在。"
               "不要试图解析，直接找出图方要「图形导出」T3。",
               shell_cols),
              ("tch_unknown", "天正图·缓存未确认",
               "有天正对象，但快速模式只能推定缓存状态。加 `--deep` 转一次 DXF 实测。",
               shell_cols),
              ("tch_cached", "天正图·有显示缓存（几何可重放）",
               "这类图能重放出真实几何，值得深读。",
               [("文件", "name"), ("大小 MB", "size_mb"), ("天正对象", "tch_total"),
                ("带缓存对象", "gfx_note"), ("可重放图元", "_replay_note")]),
              ("plain", "现在就能直接读的图",
               "没有天正对象，现有能力直接读文字、图层、几何。",
               [("文件", "name"), ("大小 MB", "size_mb"), ("实体", "entities"),
                ("文字", "texts"), ("图层", "layers")]),
              ("broken", "读不动的图", "", [("文件", "name"), ("大小 MB", "size_mb"),
                                          ("原因", "error")])]
    for key, title, intro, cols in groups:
        sub = [r for r in rows if r["verdict"] == key]
        if not sub:
            continue
        L.append(f"## {title}（{len(sub)} 张）")
        L.append("")
        if intro:
            L.append(intro)
            L.append("")
        sub = sorted(sub, key=lambda r: -r.get("size_mb", 0))
        shown = sub[:rep.get("max_rows", 80)]
        L += _md_table(shown, cols)
        if len(sub) > len(shown):
            L.append("")
            L.append(f"*另有 {len(sub) - len(shown)} 张未列出，见 CSV。*")
        L.append("")

    L.append("## 下一步怎么用")
    L.append("")
    L.append("- **能直读的**：`read_cad <文件> --json`，或整批 `cad_scan <目录>`")
    L.append("- **天正空壳**：把清单发给设计院，要「图形导出」T3；T3 到手后按普通图读，"
             "面积、门窗、墙长都能算")
    L.append("- **带显示缓存的**：`cad_tch <文件>` 深读，几何走代理图形重放")
    L.append("- **单张可疑图**：`cad_tch <文件>` 出单图报告，写清能读到什么、读不到什么")
    L.append("")
    return "\n".join(L)


def render_console(rep: dict) -> str:
    L: list[str] = []
    L.append(f"图纸目录体检 · {rep['roots']}")
    L.append(f"共 {rep['total']} 张（{rep['by_ext']}），读不动 {rep['skipped']} 张，"
             f"用时 {rep['seconds']:.1f}s" + ("（deep）" if rep.get("deep") else ""))
    L.append("")
    L.append("结论分布：")
    for key, (zh, _, _) in VERDICTS.items():
        n = rep["counts"].get(key, 0)
        if n:
            L.append(f"  {zh:14s} {n:4d} 张")
    L.append("")
    for key in ("tch_shell", "tch_unknown", "tch_cached"):
        sub = [r for r in rep["files"] if r["verdict"] == key]
        if not sub:
            continue
        zh = VERDICTS[key][0]
        L.append(f"【{zh}】{len(sub)} 张，按体积前 5：")
        for r in sorted(sub, key=lambda x: -x.get("size_mb", 0))[:5]:
            txt = r.get("texts")
            txt_s = "—" if txt is None else str(txt)
            L.append(f"  {r['size_mb']:7.1f}MB  天正 {r.get('tch_total') or 0:5d} 个  "
                     f"文字 {txt_s:>6s}  {str(r.get('name'))[:40]}")
        L.append("")
    plain = [r for r in rep["files"] if r["verdict"] == "plain"]
    if plain:
        L.append(f"【可直读】{len(plain)} 张（例：{plain[0]['name'][:40]}）")
    broken = [r for r in rep["files"] if r["verdict"] == "broken"]
    if broken:
        L.append("")
        L.append(f"【读不动】{len(broken)} 张：")
        for r in broken[:5]:
            L.append(f"  {r['name'][:40]} — {r.get('error') or r.get('skipped')}")
    L.append("")
    L.append("下一步：要 T3 的清单已在 Markdown 报告里；单图深读用 `cad_tch`。")
    return "\n".join(L)


# ---------------------------------------------------------------------- 主流程
def run(roots: list[Path], *, deep: bool = False, jobs: int = 4,
        max_mb: float = DEFAULT_MAX_MB, patterns: tuple[str, ...] = DEFAULT_PATTERNS,
        recursive: bool = True, limit: int | None = None, skip: tuple[str, ...] = (),
        verbose: bool = False) -> dict:
    t0 = time.time()
    files = iter_files(roots, patterns, recursive, skip)
    if limit:
        files = files[:limit]
    total = len(files)
    by_ext = Counter(p.suffix.lower().lstrip(".") for p in files)

    rows: list[dict] = []
    if total:
        if jobs <= 1 or total == 1:
            for i, p in enumerate(files, 1):
                row = inspect_one(str(p), deep=deep, max_mb=max_mb)
                rows.append(row)
                if verbose or i % 20 == 0 or i == total:
                    print(f"  [{i}/{total}] {row['verdict']:12s} {p.name[:48]}",
                          file=sys.stderr)
        else:
            with ProcessPoolExecutor(max_workers=min(jobs, total)) as pool:
                futs = {pool.submit(inspect_one, str(p), deep, max_mb): p for p in files}
                done = 0
                for fut in as_completed(futs):
                    done += 1
                    try:
                        row = fut.result()
                    except Exception as exc:  # 子进程崩了也要留下痕迹
                        p = futs[fut]
                        row = {"path": str(p), "name": p.name, "dir": str(p.parent),
                               "format": p.suffix.lower().lstrip("."),
                               "size_mb": round(p.stat().st_size / 1048576, 2),
                               "verdict": "broken",
                               "error": f"子进程失败：{type(exc).__name__}: {exc}",
                               "tch_total": 0}
                    rows.append(row)
                    if verbose or done % 20 == 0 or done == total:
                        print(f"  [{done}/{total}] {row.get('verdict'):12s} "
                              f"{row.get('name', '')[:48]}", file=sys.stderr)

    rows.sort(key=lambda r: (r.get("verdict") != "tch_shell", r.get("verdict") != "tch_unknown",
                             r.get("verdict") != "tch_cached", r.get("verdict") != "broken",
                             -float(r.get("size_mb") or 0)))
    counts = Counter(r["verdict"] for r in rows)
    roots_txt = "、".join(str(r) for r in roots)
    return {
        "roots": roots_txt,
        "total": total,
        "by_ext": "、".join(f"{k.upper()} {v}" for k, v in by_ext.items()),
        "skipped": sum(1 for r in rows if r.get("skipped") or r.get("error")),
        "deep": deep,
        "seconds": round(time.time() - t0, 1),
        "counts": dict(counts),
        "files": rows,
    }


def write_outputs(rep: dict, out: Path) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    md = out / "图纸体检.md"
    md.write_text(render_md(rep), encoding="utf-8")
    written.append(str(md))
    js = out / "图纸体检.json"
    js.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    written.append(str(js))
    cv = out / "图纸体检清单.csv"
    with open(cv, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["结论", "文件名", "目录", "格式", "大小MB", "DWG版本", "实体数",
                    "文字数", "图层数", "天正对象数", "天正主类型", "显示缓存",
                    "缓存判定依据", "可恢复标注", "标注样本", "说明"])
        for r in rep["files"]:
            zh = VERDICTS.get(r["verdict"], ("?",))[0]
            w.writerow([zh, r["name"], r["dir"], r["format"], r["size_mb"], r["version"],
                        r.get("entities"), r.get("texts"), r.get("layers"),
                        r.get("tch_total"), _main_class(r),
                        GFX_ZH.get(r.get("gfx") or "none", ""), r.get("gfx_basis") or "",
                        r.get("labels"), " / ".join(r.get("label_samples") or [])[:80],
                        r.get("error") or r.get("skipped") or r.get("gfx_note") or ""])
    written.append(str(cv))
    return written


def main() -> int:
    try:
        import pyboot
        pyboot.ensure_utf8_io()
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("main", exc)
    ap = argparse.ArgumentParser(
        description="图纸目录体检：一张表看清哪些图能直读、哪些是天正空壳要 T3")
    ap.add_argument("paths", nargs="+", help="目录或图纸文件（可多个）")
    ap.add_argument("--deep", action="store_true",
                    help="对天正图额外转一次 DXF，实测显示缓存并恢复标注条数"
                         "（每图多几秒到几十秒）")
    ap.add_argument("--jobs", type=int, default=4, help="并行进程数，默认 4（1=串行）")
    ap.add_argument("--max-mb", type=float, default=DEFAULT_MAX_MB,
                    help=f"单图体积上限，超过则跳过，默认 {DEFAULT_MAX_MB:.0f}MB")
    ap.add_argument("--glob", default="*.dwg,*.dxf",
                    help="文件匹配，逗号分隔，默认 *.dwg,*.dxf")
    ap.add_argument("--no-recursive", action="store_true", help="只扫当前层，不进子目录")
    ap.add_argument("--skip", default="", help="路径里含这些字样就跳过（逗号分隔）")
    ap.add_argument("--limit", type=int, help="只体检前 N 个文件（试跑用）")
    ap.add_argument("--max-rows", type=int, default=80, help="Markdown 每组最多列几行")
    ap.add_argument("--out", help="输出目录（写 图纸体检.md/.json/清单.csv）")
    ap.add_argument("--json", dest="json_path", help="只写 JSON 到指定路径")
    ap.add_argument("--quiet", action="store_true", help="不打印摘要，只写文件")
    ap.add_argument("-v", "--verbose", action="store_true", help="逐文件打印进度")
    args = ap.parse_args()

    patterns = tuple(p.strip() for p in args.glob.split(",") if p.strip())
    roots = [Path(p) for p in args.paths]
    rep = run(roots, deep=args.deep, jobs=args.jobs, max_mb=args.max_mb,
              patterns=patterns, recursive=not args.no_recursive,
              limit=args.limit, skip=tuple(s.strip() for s in args.skip.split(",") if s.strip()),
              verbose=args.verbose)
    rep["max_rows"] = args.max_rows

    written: list[str] = []
    if args.out:
        written = write_outputs(rep, Path(args.out))
    if args.json_path:
        p = Path(args.json_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(str(p))

    if not args.quiet or not written:
        print(render_console(rep))
    if written:
        print("已写出 " + "、".join(written), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())