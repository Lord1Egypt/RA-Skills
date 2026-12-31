#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_pdf_ocr_aux.py — image-ocr skill 辅助模式接入（图签栏 / 扫描表格 / 分区识图）。

为什么独立成脚本：
  image-ocr 的 --preset title-block 与 --table 会改变输出格式（table 关闭 --json、
  title-block 自动裁剪图签区），与 cad_pdf_ocr.py 的逐行 --json 主链路互斥。
  为不破坏主链路 v0 逐行候选契约，这里以「附加通道」单独产出候选。

五种模式：
  - title-block：图签栏（--preset title-block）。
  - table：扫描表格（--table，Markdown）。
  - crop：按原图像素坐标分区识图（--crop x,y,w,h），解决同页横排+竖排混排。
    每个区域可独立开关 auto-rotate；横排区不转、竖排区转，分别得到可读文字。
    这是"信息提取候选"，不做版面语义判定、不重排阅读顺序。
  - table-grid：表格网格重建 + 合并单元格候选（本项目自行实现，非 image-ocr 能力）。
    投影法测表格线 → --psm sparse 逐格召回文字 → bbox 落格 → 跨格文字=疑似合并候选。
  - graphic：纯图形标注关联（引出线/图例符号等几何候选 + 邻近 OCR 文字），
    只做几何位置关联，不做图形语义识别。

能力边界（零伪造）：
  - 只输出候选与原始文本，final_quantity=false，不判合规、不出量。
  - 图签字段来自 --preset title-block，标注 method=ocr-title-block-preset，需人工核对。
  - 表格（table）来自 --table（Markdown），无坐标：不冒充 bbox 定位。
  - table-grid 的"合并单元格"是**疑似候选**：跨格文字可能来自真合并格，也可能来自 OCR
    把相邻文字连成一行；输出附 bbox/跨越列行数证据，标 review_reasons=merge_candidate，
    恒需人工核对原图，绝不声称确定性。表格线检测失败时如实报 grid_detection_failed。
  - graphic 只输出图形几何候选（线段/箭头/封闭轮廓的包围盒）与其邻近 OCR 文字，**不识别
    图形含义**（不判别是引出线还是图例符号），标 graphic_semantics=unresolved，需人工核对。
  - crop 模式：图像裁剪后 skill 返回的 box 是"裁剪区局部坐标"，未旋转时按区域偏移
    换算回原图像素坐标并标 bbox_scope=crop_local_to_page；一旦该区域发生旋转
    （stderr「使用了旋转 N°」），旋转图坐标不能当原图定位，bbox 置 null 并标
    ocr_rotation_applied——与 cad_pdf_ocr.py 主链路同一防伪造口径。
  - bbox_authoritative 恒 false：OCR 行级框 / 图形几何框精度有限，需人工核对原图。

来源参数核实：image-ocr 技能 scripts/ocr_image.js --help（2026-12-17）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from platform_paths import find_tool

SCRIPT_DIR = Path(__file__).resolve().parent
AUX_SCHEMA = "cad-file-reader/pdf-ocr-aux/v1"
_home_default = Path.home() / ".codex"

PDETOPPM = find_tool("pdftoppm") or str(
    _home_default / ".." / ".cache" / "codex-runtimes"
    / "codex-primary-runtime" / "dependencies" / "bin" / "override" / "pdftoppm"
)
OCR_IMAGE = Path(
    os.environ.get("OCR_IMAGE") or find_tool("ocr_image") or str(_home_default / "bin" / "ocr_image")
)
OCR_LANG = os.environ.get("CAD_OCR_LANG", "chi_sim").strip() or "chi_sim"
OCR_FORCE_LANG = os.environ.get("CAD_OCR_FORCE_LANG", "1") not in ("0", "false", "no")
_ROTATION_WARN_RE = re.compile(r"使用了旋转\s*(\d+)\s*°")


def _sysrun(args: list[str], timeout: int = 300) -> tuple[int, str, str]:
    proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout, proc.stderr


def _aux_for_page(pdf: Path, page: int, mode: str, dpi: int, deskew: bool,
                  binarize: bool, workdir: Path) -> dict:
    """对单页运行一种辅助模式，返回结果 dict（含原始输出与边界标注）。"""
    prefix = workdir / f"p{page}"
    rc, _, err = _sysrun(
        [PDETOPPM, "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), str(pdf), str(prefix)],
        timeout=180,
    )
    if rc != 0:
        raise RuntimeError(f"pdftoppm 渲染第 {page} 页失败: {err.strip()[:200]}")
    pngs = sorted(workdir.glob(f"p{page}-*.png"))
    if not pngs:
        raise RuntimeError(f"pdftoppm 第 {page} 页未产出 PNG")

    cmd = [str(OCR_IMAGE), "--json"]
    if OCR_FORCE_LANG:
        cmd += ["--lang", OCR_LANG, "--no-auto-lang"]
    if mode == "title-block":
        cmd += ["--preset", "title-block"]
    # table 模式：--table 会覆盖 --json（skill 内部 opts.table -> opts.json=false）
    if mode == "table":
        cmd += ["--table"]
    if deskew:
        cmd.append("--deskew")
    if binarize:
        cmd.append("--binarize")
    cmd.append(str(pngs[0]))

    rc2, out, err2 = _sysrun(cmd, timeout=300)
    if rc2 != 0:
        raise RuntimeError(f"image-ocr 辅助模式 {mode} 失败: {(err2 or out).strip()[:200]}")
    rotations = [int(x) for x in _ROTATION_WARN_RE.findall(err2 or "")]
    return {
        "schema": AUX_SCHEMA,
        "page": page,
        "mode": mode,
        "output_kind": "json-lines" if mode == "title-block" else "markdown-table",
        "raw_output": out.strip(),
        "rotation_applied": bool(rotations),
        "rotation_degrees": rotations,
        "bbox_authoritative": False,
        "final_quantity": False,
        "note": ("图签候选来自 --preset title-block 自动裁剪，需人工核对；"
                 if mode == "title-block" else
                 "表格来自 --table（Markdown），无坐标、不重建合并单元格语义，需人工核对原图。"),
    }


def _parse_crop_regions(raw: str) -> tuple[list[dict], str | None]:
    """解析分区定义：'name:x,y,w,h[,r1]' 用 ';' 分隔。

    r1=该区域开启 auto-rotate（竖排区用）；缺省关闭。返回 (regions, error)。
    坐标为渲染 PNG 的原图像素（左上角原点），由调用方按 dpi 下的像素给出。
    """
    regions: list[dict] = []
    for seg in raw.split(";"):
        seg = seg.strip()
        if not seg:
            continue
        if ":" in seg:
            name, spec = seg.split(":", 1)
            name = name.strip()
        else:
            name, spec = f"region-{len(regions)+1}", seg
        parts = [p.strip() for p in spec.split(",")]
        if len(parts) not in (4, 5) or not name:
            return [], f"分区格式错误（需 name:x,y,w,h[,r1]）: {seg}"
        try:
            x, y, w, h = (int(float(p)) for p in parts[:4])
        except ValueError:
            return [], f"分区坐标非整数: {seg}"
        if w <= 0 or h <= 0 or x < 0 or y < 0:
            return [], f"分区坐标非法（x,y≥0 且 w,h>0）: {seg}"
        auto_rotate = len(parts) == 5 and parts[4].strip().lower() in ("r1", "1", "true", "yes")
        regions.append({"name": name, "x": x, "y": y, "w": w, "h": h, "auto_rotate": auto_rotate})
    if not regions:
        return [], "未提供任何有效分区"
    return regions, None


def _ocr_crop_region(png: Path, region: dict, deskew: bool, binarize: bool) -> dict:
    """对单个分区做 OCR，返回结构化候选行 + 坐标基准/旋转元信息（零伪造）。"""
    x, y, w, h = region["x"], region["y"], region["w"], region["h"]
    cmd = [str(OCR_IMAGE), "--json"]
    if OCR_FORCE_LANG:
        cmd += ["--lang", OCR_LANG, "--no-auto-lang"]
    if deskew:
        cmd.append("--deskew")
    if binarize:
        cmd.append("--binarize")
    if region["auto_rotate"]:
        cmd.append("--auto-rotate")
    cmd += ["--crop", f"{x},{y},{w},{h}", str(png)]

    rc, out, err = _sysrun(cmd, timeout=300)
    if rc != 0:
        raise RuntimeError(f"分区 {region['name']} 的 image-ocr 失败: {(err or out).strip()[:200]}")
    rotations = [int(v) for v in _ROTATION_WARN_RE.findall(err or "")]
    rotated = bool(rotations)
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"分区 {region['name']} 输出不是 JSON: {exc}") from exc
    lines_in: list[dict] = []
    if isinstance(data, list):
        lines_in = data
    elif isinstance(data, dict) and isinstance(data.get("lines"), list):
        lines_in = data["lines"]
    elif isinstance(data, dict) and isinstance(data.get("pages"), list):
        for page in data["pages"]:
            lines_in.extend(page.get("lines") or [])

    candidates: list[dict] = []
    for ln in lines_in:
        text = str(ln.get("text", "")).strip()
        if not text:
            continue
        conf = ln.get("conf")
        try:
            conf = round(float(conf), 1) if conf is not None else None
        except (ValueError, TypeError):
            conf = None
        box = ln.get("box") or {}
        reasons: list[str] = []
        if rotated:
            # 旋转图坐标不能当原图定位：置空 bbox，标旋转（与主链路同口径）
            bbox = None
            scope = "rotated_not_mappable"
            reasons.append("ocr_rotation_applied")
        elif all(k in box for k in ("x0", "y0", "x1", "y1")):
            # 裁剪区局部坐标 → 加区域偏移换算回原图像素坐标
            bbox = {
                "x0": int(box["x0"]) + x, "y0": int(box["y0"]) + y,
                "x1": int(box["x1"]) + x, "y1": int(box["y1"]) + y,
            }
            scope = "crop_local_to_page"
        else:
            bbox = None
            scope = "no_box"
        if conf is not None and conf < 40:
            reasons.append("ocr_uncertain")
        candidates.append({
            "text": text, "confidence": conf, "bbox": bbox,
            "bbox_scope": scope, "review_reasons": reasons,
        })

    return {
        "schema": AUX_SCHEMA,
        "mode": "crop",
        "region": {k: region[k] for k in ("name", "x", "y", "w", "h", "auto_rotate")},
        "bbox_coordinate_space": "render_png_pixel@dpi",
        "bbox_authoritative": False,
        "rotation_applied": rotated,
        "rotation_degrees": rotations,
        "candidates": candidates,
        "raw_line_count": len(lines_in),
        "final_quantity": False,
        "note": ("分区识图候选：横排区不转、竖排区 r1 旋转；未旋转时 bbox 由裁剪区局部坐标"
                 "+区域偏移换算回原图像素（bbox_scope=crop_local_to_page），发生旋转时 bbox"
                 "置空（rotated_not_mappable）；均为 OCR 行级框，需人工核对原图。"),
    }


def _ocr_sparse_lines(png: Path, deskew: bool, binarize: bool) -> list[dict]:
    """用 --psm sparse 逐行召回密集表格文字（默认 psm 对整表只回 1 行）。"""
    cmd = [str(OCR_IMAGE), "--json", "--psm", "sparse"]
    if OCR_FORCE_LANG:
        cmd += ["--lang", OCR_LANG, "--no-auto-lang"]
    if deskew:
        cmd.append("--deskew")
    if binarize:
        cmd.append("--binarize")
    cmd.append(str(png))
    rc, out, err = _sysrun(cmd, timeout=300)
    if rc != 0:
        raise RuntimeError(f"image-ocr sparse 模式失败: {(err or out).strip()[:200]}")
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"sparse 输出不是 JSON: {exc}") from exc
    return data if isinstance(data, list) else []


def _detect_grid(png: Path) -> dict:
    """投影法检测表格线，返回列边界 xs、行边界 ys（渲染 PNG 像素坐标）。

    用 PIL+numpy（不依赖 cv2）：深色像素行列投影，超过阈值的位置聚成一条线。
    """
    try:
        from cad_common import import_numpy_pil
        np, Image = import_numpy_pil()
    except ImportError as exc:  # pragma: no cover - 环境缺依赖时如实报错
        raise RuntimeError(f"table-grid 需要 numpy/PIL: {exc}") from exc
    gray = np.asarray(Image.open(png).convert("L"))
    if gray.size == 0:
        raise RuntimeError("图像为空，无法检测表格线")
    dark = gray < 180
    col_proj = dark.mean(axis=0)
    row_proj = dark.mean(axis=1)

    def to_lines(proj, thr: float, min_len: int) -> list[int]:
        idx = np.where(proj > thr)[0]
        if len(idx) < min_len:
            return []
        runs: list[list[int]] = []
        start = prev = int(idx[0])
        for v in idx[1:]:
            v = int(v)
            if v == prev + 1:
                prev = v
            else:
                runs.append([start, prev]); start = prev = v
        runs.append([start, prev])
        return [int((s + e) // 2) for s, e in runs]

    # 竖线：覆盖整列高度过半；横线：覆盖整行宽度过半。阈值按真表实测 0.5。
    xs = to_lines(col_proj, 0.5, 2)
    ys = to_lines(row_proj, 0.5, 2)
    return {
        "xs": xs, "ys": ys,
        "col_count": max(0, len(xs) - 1), "row_count": max(0, len(ys) - 1),
        "grid_detected": len(xs) >= 2 and len(ys) >= 2,
        "image_size": {"w": int(gray.shape[1]), "h": int(gray.shape[0])},
    }


def _cell_index(box: dict, xs: list[int], ys: list[int]) -> tuple[int, int] | None:
    cx = (float(box["x0"]) + float(box["x1"])) / 2
    cy = (float(box["y0"]) + float(box["y1"])) / 2
    ci = next((i for i in range(len(xs) - 1) if xs[i] <= cx < xs[i + 1]), None)
    ri = next((i for i in range(len(ys) - 1) if ys[i] <= cy < ys[i + 1]), None)
    return (ri, ci) if ri is not None and ci is not None else None


def _table_grid_result(png: Path, page: int, deskew: bool, binarize: bool) -> dict:
    """表格网格重建：测线 + sparse OCR + 落格 + 跨格疑似合并候选。"""
    grid = _detect_grid(png)
    if not grid["grid_detected"]:
        return {
            "schema": AUX_SCHEMA, "mode": "table-grid", "page": page,
            "grid_detected": False, "grid": grid, "candidates": [],
            "bbox_authoritative": False, "final_quantity": False,
            "review_reasons": ["grid_detection_failed"],
            "note": "未检测到≥2列×≥2行的表格线，无法重建网格；不臆造合并单元格，需人工核对原图。",
        }
    lines_in = _ocr_sparse_lines(png, deskew, binarize)
    xs, ys = grid["xs"], grid["ys"]
    cells: dict[str, list[dict]] = {}
    merge_candidates: list[dict] = []
    low_confidence_lines: list[dict] = []
    for ln in lines_in:
        box = ln.get("box") or {}
        if not all(k in box for k in ("x0", "y0", "x1", "y1")):
            continue
        text = str(ln.get("text", "")).strip()
        if not text:
            continue
        conf = ln.get("conf")
        try:
            conf = round(float(conf), 1) if conf is not None else None
        except (ValueError, TypeError):
            conf = None
        span_cols = sum(1 for i in range(len(xs) - 1)
                        if float(box["x0"]) < xs[i + 1] and float(box["x1"]) > xs[i])
        span_rows = sum(1 for i in range(len(ys) - 1)
                        if float(box["y0"]) < ys[i + 1] and float(box["y1"]) > ys[i])
        idx = _cell_index(box, xs, ys)
        cell_key = f"r{idx[0]}c{idx[1]}" if idx else "outside"
        if idx:
            cells.setdefault(cell_key, []).append({"text": text, "conf": conf})
        # 合并候选只收真正跨≥2格的行；低置信独立统计，不混入合并候选
        if span_cols >= 2 or span_rows >= 2:
            reasons = ["merge_candidate"]
            if conf is not None and conf < 40:
                reasons.append("ocr_uncertain")
            merge_candidates.append({
                "text": text, "confidence": conf, "bbox": box,
                "cell": cell_key, "span_cols": span_cols, "span_rows": span_rows,
                "review_reasons": reasons,
            })
        elif conf is not None and conf < 40:
            low_confidence_lines.append({"text": text, "confidence": conf, "bbox": box,
                                         "cell": cell_key})
    return {
        "schema": AUX_SCHEMA, "mode": "table-grid", "page": page,
        "grid_detected": True, "grid": grid,
        "ocr_line_count": len(lines_in),
        "filled_cells": len(cells),
        "total_cells": grid["row_count"] * grid["col_count"],
        "cells": cells,
        "merge_candidates": merge_candidates,
        "low_confidence_line_count": len(low_confidence_lines),
        "low_confidence_lines": low_confidence_lines[:50],
        "bbox_coordinate_space": "render_png_pixel@dpi",
        "bbox_authoritative": False, "final_quantity": False,
        "note": ("合并单元格为疑似候选（仅跨≥2格的行）：可能来自真合并格，也可能来自 OCR 把"
                 "相邻文字连成一行；附 span_cols/span_rows 证据，需人工核对原图。表格线由"
                 "投影法检测，密集小字 OCR 用 --psm sparse 召回；低置信行独立统计不混入合并候选。"),
    }


def _long_runs(arr, min_len: int) -> list[tuple[int, int]]:
    """1D bool 数组里找长度≥min_len 的连续 True 游程，返回 [(起,止)]。"""
    from cad_common import import_numpy_pil
    np, _ = import_numpy_pil()
    idx = np.where(arr)[0]
    if idx.size == 0:
        return []
    cuts = np.where(np.diff(idx) > 1)[0]
    starts = np.r_[idx[0], idx[cuts + 1]]
    ends = np.r_[idx[cuts], idx[-1]]
    return [(int(s), int(e)) for s, e in zip(starts, ends) if e - s + 1 >= min_len]


def _graphic_result(png: Path, page: int, deskew: bool, binarize: bool,
                    proximity_px: int = 120, max_shapes: int = 200) -> dict:
    """纯图形标注关联：检测长直线/箭头几何候选 + 邻近 OCR 文字关联。

    诚实边界：只输出"这里有一条线/一个图形轮廓 + 附近有什么文字"，**不识别图形语义**
    （不判别是不是引出线、指北针、图例符号），标 graphic_semantics=unresolved。
    坐标均为渲染 PNG 像素，bbox_authoritative=false。
    """
    try:
        from cad_common import import_numpy_pil
        np, Image = import_numpy_pil()
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(f"graphic 需要 numpy/PIL: {exc}") from exc
    im = Image.open(png).convert("L")
    orig_w, orig_h = im.size
    # 下采样控制性能：最长边 ≤2400，几何坐标按比例映射回原图像素
    scale = min(1.0, 2400.0 / max(orig_w, orig_h))
    if scale < 1.0:
        im = im.resize((int(orig_w * scale), int(orig_h * scale)))
    gray = np.asarray(im)
    dark = gray < 160
    h, w = dark.shape
    min_len = max(24, int(min(h, w) * 0.06))  # 线段最小长度（像素，下采样后）
    shapes: list[dict] = []
    # 水平长线
    for yy in range(h):
        for s, e in _long_runs(dark[yy], min_len):
            shapes.append({"kind": "hline", "x0": s, "y0": yy, "x1": e, "y1": yy})
    # 垂直长线
    for xx in range(w):
        for s, e in _long_runs(dark[:, xx], min_len):
            shapes.append({"kind": "vline", "x0": xx, "y0": s, "x1": xx, "y1": e})
    # 映射回原图像素并限量（按长度降序，保留最长的 max_shapes 条）
    for sh in shapes:
        sh["x0"] = round(sh["x0"] / scale, 1); sh["x1"] = round(sh["x1"] / scale, 1)
        sh["y0"] = round(sh["y0"] / scale, 1); sh["y1"] = round(sh["y1"] / scale, 1)
        sh["length_px"] = round(abs(sh["x1"] - sh["x0"]) + abs(sh["y1"] - sh["y0"]), 1)
    shapes.sort(key=lambda s: s["length_px"], reverse=True)
    shapes = shapes[:max_shapes]

    # 邻近 OCR 文字关联（sparse 召回）
    lines_in = _ocr_sparse_lines(png, deskew, binarize)
    texts: list[dict] = []
    for ln in lines_in:
        box = ln.get("box") or {}
        if not all(k in box for k in ("x0", "y0", "x1", "y1")):
            continue
        t = str(ln.get("text", "")).strip()
        if t:
            texts.append({"text": t, "bbox": box,
                          "cx": (float(box["x0"]) + float(box["x1"])) / 2,
                          "cy": (float(box["y0"]) + float(box["y1"])) / 2})
    # 合并相邻重复线（抗锯齿/线宽会产生 2~3 条平行线）：同类 + 位置≤3px 视为同一条
    def dedup(items: list[dict]) -> list[dict]:
        out: list[dict] = []
        for sh in sorted(items, key=lambda s: (s["kind"], s["y0"], s["x0"])):
            dup = next((o for o in out if o["kind"] == sh["kind"]
                        and abs(o["y0"] - sh["y0"]) <= 3 and abs(o["x0"] - sh["x0"]) <= 3
                        and abs(o["y1"] - sh["y1"]) <= 3 and abs(o["x1"] - sh["x1"]) <= 3), None)
            if dup is None:
                out.append(sh)
        return out

    associated: list[dict] = []
    for sh in dedup(shapes):
        # 引出线关联文字常在端点：同时取中心、起点、终点三个锚点
        anchors = [
            ((sh["x0"] + sh["x1"]) / 2, (sh["y0"] + sh["y1"]) / 2),
            (sh["x0"], sh["y0"]), (sh["x1"], sh["y1"]),
        ]
        near: list[dict] = []
        for t in texts:
            if any(abs(t["cx"] - ax) <= proximity_px and abs(t["cy"] - ay) <= proximity_px
                   for ax, ay in anchors):
                near.append(t)
        associated.append({
            **sh,
            "nearby_texts": [{"text": t["text"], "bbox": t["bbox"]} for t in near[:6]],
            "review_reasons": ["graphic_semantics_unresolved"],
        })
    return {
        "schema": AUX_SCHEMA, "mode": "graphic", "page": page,
        "image_size": {"w": orig_w, "h": orig_h},
        "detection": "row_column_projection@dPI; downsample_scale=" + f"{scale:.3f}",
        "shape_count": len(associated),
        "shapes": associated,
        "bbox_coordinate_space": "render_png_pixel@dpi",
        "bbox_authoritative": False, "final_quantity": False,
        "graphic_semantics": "unresolved",
        "note": ("只输出图形几何候选（长直线段）与邻近 OCR 文字，不识别图形含义"
                 "（不判别引出线/图例符号/指北针）。密集网格页会同时检出表格线，属正常，"
                 "需人工筛选。坐标均为渲染图像素，精度有限，需人工核对原图。"),
    }


def _parse_pages(val: str | None) -> set[int] | None:
    if not val:
        return None
    pages: set[int] = set()
    for seg in val.split(","):
        seg = seg.strip()
        if "-" in seg:
            a, b = seg.split("-", 1)
            try:
                pages.update(range(int(a), int(b) + 1))
            except ValueError:
                pass
        else:
            try:
                pages.add(int(seg))
            except ValueError:
                pass
    return pages or None


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    parser = argparse.ArgumentParser(description="辅助模式：图签栏/表格/分区识图/表格网格重建/图形标注关联")
    parser.add_argument("inputs", nargs="+", help="PDF 文件或目录")
    parser.add_argument("--mode", choices=["title-block", "table", "both", "crop", "table-grid", "graphic"], default="both")
    parser.add_argument("--pages", default=None, metavar="1,3-5", help="1-based 页码；默认全部页")
    parser.add_argument("--dpi", type=int, default=200, help="渲染 DPI（默认200；也是 --crops 坐标的像素基准）")
    parser.add_argument("--deskew", action="store_true", help="倾斜校正")
    parser.add_argument("--binarize", action="store_true", help="Otsu 二值化")
    parser.add_argument("--crops", default=None, metavar="name:x,y,w,h[,r1];...",
                        help="crop 模式必填：分号分隔的分区，坐标为 --dpi 下渲染 PNG 像素。"
                             "r1=该区开 auto-rotate（竖排区用）。例：'横排:0,0,900,800;竖排:950,60,160,420,r1'")
    parser.add_argument("--out-dir", default="pdf识图", help="输出目录")
    args = parser.parse_args()

    if args.mode == "crop" and not args.crops:
        parser.error("crop 模式必须用 --crops 提供分区定义")
    regions: list[dict] = []
    if args.crops:
        regions, crop_err = _parse_crop_regions(args.crops)
        if crop_err:
            parser.error(f"--crops 参数错误: {crop_err}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dpi = max(100, min(400, args.dpi))
    modes = ["title-block", "table"] if args.mode == "both" else [args.mode]
    selected = _parse_pages(args.pages)

    report = {
        "tool": "cad-file-reader-pdf-ocr-aux",
        "schema": AUX_SCHEMA,
        "final_quantity": False,
        "boundary": ("辅助通道只输出图签/表格/文字/图形几何候选与原始文本，不输出工程量、不判合规；"
                     "table 模式表格无坐标，table-grid 疑似合并与 graphic 图形语义均需人工核对原图。"),
        "ocr_options": {"dpi": dpi, "deskew": args.deskew, "binarize": args.binarize},
        "crop_regions": regions if args.mode == "crop" else [],
        "crop_coordinate_space": "render_png_pixel@dpi" if args.mode == "crop" else None,
        "results": [],
    }

    pdfs: list[Path] = []
    for raw in args.inputs:
        p = Path(raw)
        if p.is_dir():
            pdfs.extend(sorted(x for x in p.rglob("*") if x.suffix.lower() == ".pdf"))
        elif p.is_file():
            pdfs.append(p)

    for pdf in pdfs:
        if selected:
            pages = sorted(selected)
        else:
            companion = out_dir / f"{pdf.stem}.pdf识图.json"
            pages = []
            if companion.exists():
                try:
                    meta = json.loads(companion.read_text(encoding="utf-8")).get("pdf_meta", {})
                    pages = [int(x) for x in (meta.get("ocr_pages") or [])]
                except (json.JSONDecodeError, ValueError, TypeError):
                    pages = []
            if not pages:
                pages = [1]
        with tempfile.TemporaryDirectory(prefix="cad-pdf-aux-") as tmp:
            for page in pages:
                png_modes = ("crop", "table-grid", "graphic")
                if args.mode in png_modes:
                    # 渲染一次该页 PNG，供该模式复用
                    prefix = Path(tmp) / f"c{page}"
                    rc, _, err = _sysrun(
                        [PDETOPPM, "-png", "-r", str(dpi), "-f", str(page), "-l", str(page),
                         str(pdf), str(prefix)], timeout=180)
                    if rc != 0:
                        report["results"].append({
                            "file": str(pdf), "page": page, "mode": args.mode, "status": "error",
                            "error": f"pdftoppm 渲染失败: {err.strip()[:200]}",
                        })
                        continue
                    pngs = sorted(Path(tmp).glob(f"c{page}-*.png"))
                    if not pngs:
                        report["results"].append({
                            "file": str(pdf), "page": page, "mode": args.mode, "status": "error",
                            "error": "pdftoppm 未产出 PNG",
                        })
                        continue
                    if args.mode == "crop":
                        for region in regions:
                            try:
                                res = _ocr_crop_region(pngs[0], region, args.deskew, args.binarize)
                                safe = re.sub(r"[^A-Za-z0-9_\u4e00-\u9fff-]+", "_", region["name"]).strip("_. ") or "region"
                                dest = out_dir / f"{pdf.stem}-p{page}-crop-{safe}.aux.json"
                                dest.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
                                report["results"].append({
                                    "file": str(pdf), "page": page, "mode": "crop",
                                    "region": region["name"], "status": "ok",
                                    "candidate_count": len(res["candidates"]),
                                    "rotation_applied": res["rotation_applied"],
                                    "output": str(dest),
                                })
                            except (RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                                report["results"].append({
                                    "file": str(pdf), "page": page, "mode": "crop",
                                    "region": region["name"], "status": "error", "error": str(exc)[:200],
                                })
                    else:
                        try:
                            if args.mode == "table-grid":
                                res = _table_grid_result(pngs[0], page, args.deskew, args.binarize)
                                summary = {"merge_candidate_count": len(res.get("merge_candidates", [])),
                                           "grid_detected": res.get("grid_detected")}
                            else:
                                res = _graphic_result(pngs[0], page, args.deskew, args.binarize)
                                summary = {"shape_count": res.get("shape_count")}
                            dest = out_dir / f"{pdf.stem}-p{page}-{args.mode}.aux.json"
                            dest.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
                            report["results"].append({
                                "file": str(pdf), "page": page, "mode": args.mode,
                                "status": "ok", **summary, "output": str(dest),
                            })
                        except (RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                            report["results"].append({
                                "file": str(pdf), "page": page, "mode": args.mode,
                                "status": "error", "error": str(exc)[:200],
                            })
                    continue
                for mode in modes:
                    try:
                        res = _aux_for_page(pdf, page, mode, dpi, args.deskew, args.binarize, Path(tmp))
                        dest = out_dir / f"{pdf.stem}-p{page}-{mode}.aux.json"
                        dest.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
                        report["results"].append({
                            "file": str(pdf), "page": page, "mode": mode, "status": "ok",
                            "rotation_applied": res["rotation_applied"], "output": str(dest),
                        })
                    except (RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                        report["results"].append({
                            "file": str(pdf), "page": page, "mode": mode, "status": "error",
                            "error": str(exc)[:200],
                        })
        report.setdefault("page_policy", {})[str(pdf)] = {
            "pages": pages, "source": "selected" if selected else "companion-json-or-page1",
        }

    (out_dir / "pdf-ocr-aux-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
