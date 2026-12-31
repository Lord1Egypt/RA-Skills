#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_raster_draw.py — 位图图纸几何+文字候选薄层（numpy+PIL，禁依赖 cv2）。

输入边界：PNG/JPG 位图，以及扫描 PDF 经 cad_pdf_ocr 渲染出的页面位图。
能力边界（0.76.0）：输出「几何候选（line/circle/arc，含规则版构件语义 category）+
行级文字候选（含工程标注归类、逐字符定位 chars）+ 邻近文字关联」；
文字通道含自适应选参、文字块定位+局部放大 OCR 补漏、行级去重 v2、
OCR 噪声过滤（conf/截断长行/空格拼接三规则与门）、行级重读
（旋转行墨迹 PCA 判向摆平重读 + 低置信行放大重读）；
0.76.0 新增（免安装认字增强）：CAD_OCR_CHAR_WHITELIST 字符白名单、
构件标注文本规范化（全角→半角、数字间 ×/X 统一小写 x、代号内 O→0、
括号贴紧，只动格式不改内容）；CAD_OCR_TESSDATA=best 预留（带包装器
能力探测；tessdata_best 已实测 tesseract.js 不支持——wasm 缺 float SIMD，
仅原生 tesseract 可用）；
坐标单位=像素，全部进 review_required，final_quantity=false，不参与测量。

做法（全部 numpy+PIL 手写，2026-12-28 本机无 cv2/scipy）：
  1. 灰度 + OTSU 二值化（自动判墨色极性，蓝图白线也能处理）；
  2. 横/竖线：行列投影找条带（最短长度、条带厚度随图像尺寸自适应，可参数化；
     不再做旧 graphic 模式的 ≤2400 降采样与 200 条硬上限）；
  3. 已检出条带的像素从掩膜剔除后做行行程(run)并查集连通域标记；
  4. 连通域分类：细长域 → 主轴最小二乘方向拟合出斜线/正交线候选；
     环状域 → Kasa 圆拟合 + 内点率 + 角覆盖判定 circle / arc（弧带起止角）；
  5. 文字：调本机 ocr_image --json（行级框+conf），复用 cad_pdf_annotations
     的工程标注规则归类；几何候选挂邻近文字关联（中心距参数化）；
     0.73.0 新增：文字块定位→裁切放大→逐块 OCR 补漏；行级去重 v2（含包含框规则）；
     0.74.0 新增：OCR 噪声过滤（008 实测：低 conf/截断长行/高空格拼接垃圾，
     真匹配零损失）；逐字符定位 chars 升级为墨迹列投影实测（段数=字符数时
     墨量加权质心为字符中心，回退类别宽度均分估计）；
  6. 0.73.0 语义（规则版候选）：文字前缀（KZ/KL/门窗/楼梯编号）、轴号关联、
     几何形态（门弧/小圆/长直线/平行墙对）→ 候选 category 字段，全部 review_required；
  7. 全部候选按 cad-file-reader/v0 契约写出，可用 scripts/cad_validate.sh 校验。

用法：
    python3 scripts/run_cad.py cad_raster_draw 图.png --out-dir 目录
    python3 scripts/cad_raster_draw.py 图.png --out-dir 目录 --max-side 2400
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import numpy as np
except ImportError:  # vendor ABI 不匹配等场景回退（见 cad_common.import_numpy_pil）
    from cad_common import _retry_import_without_vendor
    np = _retry_import_without_vendor("numpy")
try:
    from PIL import Image, ImageOps
except ImportError:
    from cad_common import _retry_import_without_vendor as _rv
    Image = _rv("PIL")
    ImageOps = _rv("PIL.ImageOps")

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent

_home_default = Path.home() / ".codex"
OCR_IMAGE = Path(
    os.environ.get("OCR_IMAGE")
    or os.environ.get("CAD_RASTER_OCR")
    or str(_home_default / "bin" / "ocr_image")
)
OCR_LANG = os.environ.get("CAD_OCR_LANG", "chi_sim").strip() or "chi_sim"
OCR_FORCE_LANG = os.environ.get("CAD_OCR_FORCE_LANG", "1") not in ("0", "false", "no")
OCR_TESSDATA = os.environ.get("CAD_OCR_TESSDATA", "fast").strip().lower() or "fast"  # 0.76.0: fast|best（best 仅限原生 tesseract，tesseract.js 不支持）
OCR_CHAR_WHITELIST = os.environ.get("CAD_OCR_CHAR_WHITELIST", "").strip()  # 0.76.0: 仅识别白名单字符
OCR_TILE_AUTO_SIDE = 2000  # 最长边超过此值且 --ocr-tile auto 时启用分块 OCR

SOURCE_SCHEMA = "cad-file-reader/v0"
PAYLOAD_SCHEMA = "cad-file-reader/raster-draw/v1"
SOURCE_FORMAT = "raster"
# 与 cad_pdf_ocr 对齐：缺关键字段的候选必须进 review_candidates
BASE_REVIEW_REASONS = ["missing_layer", "missing_unit", "missing_scale"]

# 复用 PDF 标注语义层的规则表（同口径，避免两套正则漂移）
sys.path.insert(0, str(SCRIPT_DIR))
from cad_pdf_annotations import ANNOTATION_RULES, AXIS_LINE_RE  # noqa: E402


def _stable_id(*parts: object) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# 候选构造（字段口径与 cad_pdf_ocr.make_candidate 一致，保证 cad_validate 通过）
# ---------------------------------------------------------------------------

def make_row(kind: str, text: str, bbox: list[float] | None, evidence: list[dict],
             method: str, source: str, confidence: float,
             extra_reasons: list[str] | None = None, note: str = "",
             extra: dict | None = None) -> dict:
    reasons = list(BASE_REVIEW_REASONS)
    for r in (extra_reasons or []):
        if r not in reasons:
            reasons.append(r)
    conf = round(max(0.0, min(1.0, float(confidence))), 4)
    row = {
        "id": _stable_id(source, kind, text, bbox, method),
        "kind": kind,
        "value": None,
        "unit": None,
        "layer": None,
        "block_name": None,
        "text": str(text)[:240],
        "bbox": bbox,
        "page_index": 1,
        "page_bbox": bbox,
        "evidence": evidence,
        "source_format": SOURCE_FORMAT,
        "method": method,
        "confidence": conf,
        "confidence_tier": "review_required",
        "review_reasons": reasons,
        "review_notes": note or (
            "位图几何/文字候选，坐标单位=像素，无比例/单位/图层，不参与测量，需人工核对。"
        ),
        "source_schema": SOURCE_SCHEMA,
        "source_id": source,
        "final_quantity": False,
        "rotation": None,
        "confidence_scores": {"raster_confidence": conf},
    }
    if extra:
        row.update(extra)
    return row


def _px_box(bbox: list[float] | None) -> list[float] | None:
    if not bbox or len(bbox) < 4:
        return None
    x0, y0, x1, y1 = (float(v) for v in bbox[:4])
    return [round(min(x0, x1), 2), round(min(y0, y1), 2),
            round(max(x0, x1), 2), round(max(y0, y1), 2)]


# ---------------------------------------------------------------------------
# 二值化
# ---------------------------------------------------------------------------

def otsu_threshold(gray: np.ndarray) -> int:
    hist = np.bincount(gray.ravel(), minlength=256).astype(np.float64)
    total = float(gray.size)
    sum_all = float(np.dot(np.arange(256, dtype=np.float64), hist))
    sum_b = 0.0
    w_b = 0.0
    best_t, best_var = 127, -1.0
    for t in range(256):
        w_b += hist[t]
        if w_b <= 0:
            continue
        w_f = total - w_b
        if w_f <= 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_all - sum_b) / w_f
        var = w_b * w_f * (m_b - m_f) ** 2
        if var > best_var:
            best_var, best_t = var, t
    return best_t


def binarize(gray: np.ndarray) -> tuple[np.ndarray, int, str]:
    """返回 (前景掩膜, 阈值, 极性说明)。前景=墨迹。"""
    t = otsu_threshold(gray)
    dark = gray < t
    if dark.mean() > 0.5:
        # 深底浅线（晒蓝图）：把亮线当地前景
        return ~dark, t, "inverted(亮线为前景)"
    return dark, t, "normal(墨线为前景)"


# ---------------------------------------------------------------------------
# 正交笔画分解（2026-12-28 四轮新增，替换旧行列投影）
#
# 背景：001 样题参考把墙线按 CAD 惯例分段（759 条 line 中位长度仅 31px、
# 353 条 <16px），旧「行/列投影条带」口径（min_len≈120px 一条长线）命中率
# 只有 34.7%。整图行/列游程按「双向半宽重叠」聚类成笔画段，再按同轴小间隙
# 回拼碎片（间隙≤bridge 回拼、虚线大间隙不拼），h/v 召回 84%~86%、精度 78%+。
# 文字笔画用 OCR 文字框过滤（只滤短段，长线穿文字区仍保留）。
# ---------------------------------------------------------------------------

def decompose_strokes(mask: np.ndarray, axis: str, *,
                      min_stroke: int, max_thick: int, min_aspect: float,
                      min_fill: float, bridge: int) -> list[dict]:
    """整图正交笔画分解。axis='h' 横笔画 / 'v' 竖笔画。

    返回 [{"x0","x1","y0","y1","area"}]（原图坐标口径：h 的 x=主轴、
    v 的 y=主轴）。游程与簇的匹配规则：与簇末行游程重叠 ≥ 双方宽度中
    较小者的 50% 且较大者的 30%——保证横线聚类不吸收交叉的竖笔画
    （2026-12-28 四轮调试结论：按总跨度判重叠会把 2px 竖段吸进长墙簇，
    厚度爆炸全被闸门滤掉）。"""
    work = mask.T if axis == "v" else mask
    done: list[dict] = []
    active: dict[int, dict] = {}
    next_id = 0
    n_rows = work.shape[0]
    for y in range(n_rows):
        claimed: dict[int, dict] = {}
        for x0, x1 in _row_runs(work[y]):
            w_new = x1 - x0
            best: tuple[int, dict] | None = None
            best_key = -1
            for cid, cl in active.items():
                if y - cl["last_y"] > 1:
                    continue
                for lx0, lx1 in cl["last_runs"]:
                    ov = min(x1, lx1) - max(x0, lx0)
                    if ov <= 0:
                        continue
                    w_old = lx1 - lx0
                    if ov >= 0.5 * min(w_new, w_old) and ov >= 0.3 * max(w_new, w_old):
                        if best is None or ov > best[0]:
                            best = (ov, cl)
                            best_key = cid
                        break
            if best is not None:
                cl = best[1]
                cl["x0"] = min(cl["x0"], x0)
                cl["x1"] = max(cl["x1"], x1)
                cl["y1"] = y
                cl["area"] += w_new
                cl["last_y"] = y
                cl["last_runs"] = [(x0, x1)]
                cl["runs"].append((y, x0, x1))
                claimed[best_key] = cl
            else:
                active[next_id] = {"x0": x0, "x1": x1, "y0": y, "y1": y,
                                   "area": w_new, "last_y": y,
                                   "last_runs": [(x0, x1)],
                                   "runs": [(y, x0, x1)]}
                claimed[next_id] = active[next_id]
                next_id += 1
        for cid in [c for c in active if c not in claimed]:
            done.append(active.pop(cid))
    done.extend(active.values())

    def gate(cl: dict) -> bool:
        L = cl["x1"] - cl["x0"]
        T = cl["y1"] - cl["y0"] + 1
        if L < min_stroke or T > max_thick or L / max(T, 1) < min_aspect:
            return False
        # 实心闸门对所有 L≥12 的笔画生效：弧链/斜线链的 bbox 实心率低
        # （001 实测门弧 r=31 的浅弧段链 fill≈0.2，直虚线 fill≈1.0），
        # 否则弧像素会被误收为短笔画并被矩形清除，圆弧拟合失效。
        if L >= 12 and cl["area"] / max(L * T, 1) < min_fill:
            return False
        return True

    gated = [cl for cl in done if gate(cl)]
    # 同轴碎片回拼：主轴间隙 ≤ bridge 的相邻段并回一条（交叉墙厚度 2~6px；
    # 虚线间隙通常 ≥15px 不会误拼）。转置空间里横/竖逻辑同构。
    gated.sort(key=lambda c: (c["y0"], c["x0"]))
    merged: list[dict] = []
    merge_count = 0
    for cl in gated:
        placed = False
        if merged:
            prev = merged[-1]
            same_axis = abs((prev["y0"] + prev["y1"]) / 2.0
                            - (cl["y0"] + cl["y1"]) / 2.0) <= 2
            gap = cl["x0"] - prev["x1"]
            if same_axis and 0 <= gap <= bridge:
                prev["x1"] = max(prev["x1"], cl["x1"])
                prev["area"] += cl["area"]
                prev["runs"].extend(cl["runs"])
                prev["frags"] = prev.get("frags", 1) + 1
                merge_count += 1
                placed = True
        if not placed:
            merged.append(dict(cl))
    out = []
    for cl in merged:
        if not gate(cl):
            continue
        # 曲度拒绝：游程中心序列拟合直线，最大垂距偏差超限 → 曲线（弧/弧链），
        # 不作为笔画输出，像素留给组件级圆弧拟合（2026-12-28 四轮）。
        # 001 实测：门弧 r=31 与墙端相接，弧的局部水平段会链式爬入墙簇，
        # 不拒绝会把弧像素整体吃掉，arc 命中率 82%→15%。
        L = cl["x1"] - cl["x0"]
        cpts = np.array([[(rx0 + rx1) / 2.0, float(ry)] for ry, rx0, rx1 in cl["runs"]])
        if len(cpts) >= 6:
            cc = cpts.mean(axis=0)
            dd = cpts - cc
            _, _, vt = np.linalg.svd(dd, full_matrices=False)
            dev = np.abs(dd @ vt[1])
            # 阈值 1.2px：直线条目（厚度抖动 ≤1px）不误伤；r=31 弧竖直段
            # 20 行矢高 1.6px、30 行 3.6px，2.0 阈值拦不住（001 实测）。
            if float(dev.max()) > 1.2:
                continue
        out.append({"x0": cl["x0"], "x1": cl["x1"],
                    "y0": cl["y0"], "y1": cl["y1"] + 1,
                    "area": cl["area"], "frags": cl.get("frags", 1),
                    "runs": cl["runs"]})
    return out, merge_count


# ---------------------------------------------------------------------------
# 行行程连通域（并查集）
# ---------------------------------------------------------------------------

class _UF:
    def __init__(self) -> None:
        self.parent: list[int] = []

    def add(self) -> int:
        self.parent.append(len(self.parent))
        return len(self.parent) - 1

    def find(self, x: int) -> int:
        p = self.parent
        root = x
        while p[root] != root:
            root = p[root]
        while p[x] != root:
            p[x], x = root, p[x]
        return root

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _row_runs(row: np.ndarray) -> list[tuple[int, int]]:
    """一行前景行程 [(start, end_exclusive), ...]。"""
    padded = np.concatenate(([0], row.astype(np.int8), [0]))
    edges = np.flatnonzero(np.diff(padded))
    return [(int(edges[i]), int(edges[i + 1])) for i in range(0, len(edges), 2)]


def connected_components(mask: np.ndarray) -> list[dict]:
    """行行程+并查集连通域。返回 [{runs:[(y,x0,x1),...], area, bbox}]，按面积降序。"""
    h, w = mask.shape
    uf = _UF()
    runs_meta: list[tuple[int, int, int]] = []  # (y, x0, x1)
    prev: list[tuple[int, int, int]] = []       # (x0, x1, node)
    for y in range(h):
        cur: list[tuple[int, int, int]] = []
        for x0, x1 in _row_runs(mask[y]):
            node = uf.add()
            runs_meta.append((y, x0, x1))
            cur.append((x0, x1, node))
            for px0, px1, pnode in prev:
                if px0 < x1 and x0 < px1:  # 区间重叠 → 相邻行连通（8 邻域近似 4 邻域即可）
                    uf.union(node, pnode)
        prev = cur
    groups: dict[int, list[tuple[int, int, int]]] = {}
    for i, (y, x0, x1) in enumerate(runs_meta):
        groups.setdefault(uf.find(i), []).append((y, x0, x1))
    comps = []
    for runs in groups.values():
        area = sum(x1 - x0 for _, x0, x1 in runs)
        ys = [r[0] for r in runs]
        xs0 = min(r[1] for r in runs)
        xs1 = max(r[2] for r in runs)
        comps.append({
            "runs": runs,
            "area": area,
            "bbox": [float(xs0), float(min(ys)), float(xs1), float(max(ys) + 1)],
        })
    comps.sort(key=lambda c: -c["area"])
    return comps


def _component_points(comp: dict, max_points: int = 20000) -> np.ndarray:
    """从行程抽像素点（步进采样限内存），返回 (N,2) [x, y]。"""
    total = comp["area"]
    step = max(1, total // max_points + 1)
    xs: list[int] = []
    ys: list[int] = []
    for y, x0, x1 in comp["runs"]:
        for x in range(x0, x1, step):
            xs.append(x)
            ys.append(y)
    return np.column_stack([np.asarray(xs, dtype=np.float64),
                            np.asarray(ys, dtype=np.float64)])


# ---------------------------------------------------------------------------
# 几何拟合
# ---------------------------------------------------------------------------

def fit_line_pca(pts: np.ndarray) -> dict | None:
    """主轴最小二乘方向拟合。返回 {p0,p1,length,width,angle_deg}（工作图像素坐标）。"""
    if len(pts) < 8:
        return None
    c = pts.mean(axis=0)
    d = pts - c
    cov = d.T @ d / len(pts)
    evals, evecs = np.linalg.eigh(cov)
    u = evecs[:, -1]  # 最大特征值方向
    t = d @ u
    p0 = c + t.min() * u
    p1 = c + t.max() * u
    length = float(t.max() - t.min())
    lam_min = max(float(evals[0]), 1e-9)
    width = math.sqrt(12.0 * lam_min)  # 均匀分布方差=w²/12
    ang = math.degrees(math.atan2(u[1], u[0])) % 180.0
    return {"p0": p0, "p1": p1, "length": length, "width": width, "angle_deg": ang}


def fit_circle_kasa(pts: np.ndarray) -> dict | None:
    """Kasa 最小二乘圆拟合。返回 {cx,cy,r,inlier_ratio,coverage,start_deg,end_deg}。"""
    if len(pts) < 12:
        return None
    x = pts[:, 0]
    y = pts[:, 1]
    a_mat = np.column_stack([2 * x, 2 * y, np.ones(len(pts))])
    b_vec = x ** 2 + y ** 2
    try:
        sol, *_ = np.linalg.lstsq(a_mat, b_vec, rcond=None)
    except np.linalg.LinAlgError:
        return None
    cx, cy, c0 = (float(v) for v in sol)
    r = math.sqrt(max(c0 + cx * cx + cy * cy, 1e-9))
    dist = np.hypot(x - cx, y - cy)
    resid = np.abs(dist - r)
    tol = max(2.0, 0.15 * r)
    inlier = resid <= tol
    inlier_ratio = float(inlier.mean())
    ang = np.degrees(np.arctan2(y - cy, x - cx)) % 360.0
    ang_sorted = np.sort(ang[inlier]) if inlier.any() else np.sort(ang)
    if len(ang_sorted) < 3:
        return None
    diffs = np.diff(ang_sorted)
    wrap = 360.0 - ang_sorted[-1] + ang_sorted[0]
    max_gap = max(float(diffs.max()) if len(diffs) else 360.0, wrap)
    coverage = (360.0 - max_gap) / 360.0
    # 弧的起止角 = 最大空隙的两端（弧占空隙以外部分）
    gap_end_idx = int(np.argmax(diffs)) if len(diffs) else -1
    if wrap >= max_gap:
        start_deg = float(ang_sorted[-1])
        end_deg = float(ang_sorted[0])
    elif gap_end_idx >= 0:
        start_deg = float(ang_sorted[gap_end_idx + 1]) if gap_end_idx + 1 < len(ang_sorted) else float(ang_sorted[0])
        end_deg = float(ang_sorted[gap_end_idx])
    else:
        start_deg, end_deg = 0.0, 360.0
    return {"cx": cx, "cy": cy, "r": r, "inlier_ratio": inlier_ratio,
            "coverage": coverage, "start_deg": start_deg, "end_deg": end_deg}


def _angular_span(ang_deg: np.ndarray) -> float:
    """内点角度集合的总跨度（度）：360 减去最大空隙。"""
    a = np.sort(ang_deg)
    if len(a) < 2:
        return 0.0
    diffs = np.diff(a)
    wrap = 360.0 - a[-1] + a[0]
    return 360.0 - max(float(diffs.max()) if len(diffs) else 360.0, wrap)


def _circle_from_3(p1, p2, p3):
    """三点定圆。共线返回 None；返回 (cx, cy, r)。"""
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay)
          + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx)
          + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)


def fit_circle_ransac(pts: np.ndarray, iters: int = 400,
                      rng: random.Random | None = None) -> dict | None:
    """精化 RANSAC 圆/弧拟合：用于门弧-墙段连通的污染域。

    2026-12-28 二轮实测（001 样题）：整域 Kasa 被墙点拉偏（arc 命中 0%）；
    三点采样找共识 + 紧公差(0.06r)迭代精化后，内点率 0.41~0.54、跨度 122°~275°
    的真弧可稳定分离。返回口径同 fit_circle_kasa，另含 span_deg/n_inliers。
    """
    n = len(pts)
    if n < 40:
        return None
    rng = rng or random.Random(42)
    span_xy = max(float(pts[:, 0].max() - pts[:, 0].min()),
                  float(pts[:, 1].max() - pts[:, 1].min()))
    best: tuple[int, float, float, float] | None = None
    for _ in range(iters):
        i, j, k = rng.sample(range(n), 3)
        c = _circle_from_3(pts[i], pts[j], pts[k])
        if not c or not (6.0 < c[2] < 0.6 * span_xy + 20.0):
            continue
        ux, uy, r = c
        dist = np.hypot(pts[:, 0] - ux, pts[:, 1] - uy)
        inl = np.abs(dist - r) <= max(2.0, 0.10 * r)
        cnt = int(inl.sum())
        if best is None or cnt > best[0]:
            best = (cnt, ux, uy, r)
    if not best or best[0] < 20:
        return None
    _, ux, uy, r = best
    # 紧公差迭代精化：重选内点 → Kasa 重拟合 ×3
    for _ in range(3):
        dist = np.hypot(pts[:, 0] - ux, pts[:, 1] - uy)
        inl = np.abs(dist - r) <= max(1.8, 0.06 * r)
        if int(inl.sum()) < 15:
            return None
        ref = fit_circle_kasa(pts[inl])
        if not ref:
            return None
        ux, uy, r = ref["cx"], ref["cy"], ref["r"]
    dist = np.hypot(pts[:, 0] - ux, pts[:, 1] - uy)
    inl = np.abs(dist - r) <= max(1.8, 0.06 * r)
    n_inl = int(inl.sum())
    if n_inl < 15:
        return None
    sub = pts[inl]
    ang = np.degrees(np.arctan2(sub[:, 1] - uy, sub[:, 0] - ux)) % 360.0
    span = _angular_span(ang)
    tol = max(1.8, 0.06 * r)
    inlier_ratio = float(inl.mean())
    coverage = span / 360.0

    # 形状鉴别指标（用于过滤 L 形墙角等直线域误报，2026-12-28 三轮新增）：
    # 1) 角度桶占用率 occ：把内点角度按最大空隙旋转到 [0,span) 后分 span/12 度/桶；
    #    真弧沿弧均匀分布 → 占用率高；两端集中的域占用率低。
    # 2) 内点共线度 line_aspect：内点 PCA 长宽比；接近直线的域（伪圆）比值大。
    a_sorted = np.sort(ang)
    diffs_a = np.diff(a_sorted)
    wrap_a = 360.0 - a_sorted[-1] + a_sorted[0]
    if len(diffs_a) and float(diffs_a.max()) >= wrap_a:
        gi = int(np.argmax(diffs_a))
        gap_end = a_sorted[gi + 1] if gi + 1 < len(a_sorted) else a_sorted[0]
    else:
        gap_end = a_sorted[-1]
    rot = (ang - gap_end) % 360.0
    nbins = max(6, int(span / 12.0))
    bins = np.minimum((rot / (span + 1e-9) * nbins).astype(int), nbins - 1)
    occ = len(set(bins.tolist())) / float(nbins)
    c_in = sub.mean(axis=0)
    d_in = sub - c_in
    evals_in, _ = np.linalg.eigh(d_in.T @ d_in / len(sub))
    line_aspect = math.sqrt(max(float(evals_in[1]), 1e-9)) / math.sqrt(max(float(evals_in[0]), 1e-9))

    # 起止角 = 内点角度最大空隙两端
    a = np.sort(ang)
    diffs = np.diff(a)
    wrap = 360.0 - a[-1] + a[0]
    if wrap >= (float(diffs.max()) if len(diffs) else 360.0):
        start_deg, end_deg = float(a[-1]), float(a[0])
    elif len(diffs):
        gi = int(np.argmax(diffs))
        start_deg = float(a[gi + 1]) if gi + 1 < len(a) else float(a[0])
        end_deg = float(a[gi])
    else:
        start_deg, end_deg = 0.0, 360.0
    return {"cx": ux, "cy": uy, "r": r, "inlier_ratio": inlier_ratio,
            "coverage": coverage, "start_deg": start_deg, "end_deg": end_deg,
            "span_deg": span, "n_inliers": n_inl, "tol_px": tol,
            "angular_occupancy": round(occ, 3), "inlier_line_aspect": round(line_aspect, 2)}


# ---------------------------------------------------------------------------
# 文字：本地 OCR + 工程标注规则
# ---------------------------------------------------------------------------

_OCR_SUPPORTS_TESSDATA: bool | None = None


def _ocr_supports_tessdata() -> bool:
    """0.76.0 能力探测：包装器 --help 是否声明 --tessdata（老版 wrapper 静默降级）。"""
    global _OCR_SUPPORTS_TESSDATA
    if _OCR_SUPPORTS_TESSDATA is None:
        try:
            proc = subprocess.run([str(OCR_IMAGE), "--help"], capture_output=True, text=True, timeout=30)
            _OCR_SUPPORTS_TESSDATA = "--tessdata" in (proc.stdout + proc.stderr)
        except Exception:
            _OCR_SUPPORTS_TESSDATA = False
    return _OCR_SUPPORTS_TESSDATA


def ocr_lines(image: Path, psm: str = "auto") -> tuple[list[dict], str]:
    """调本机 ocr_image --json；返回 (行列表, 说明)。行含 x0/y0/x1/y1 像素框。"""
    if not Path(OCR_IMAGE).is_file():
        return [], f"ocr_image 不存在（{OCR_IMAGE}），文字通道跳过"
    args = [str(OCR_IMAGE), "--json"]
    if OCR_FORCE_LANG:
        args += ["--lang", OCR_LANG, "--no-auto-lang"]
    if psm and psm != "auto":
        args += ["--psm", psm]
    if OCR_TESSDATA not in ("", "fast") and _ocr_supports_tessdata():  # 0.76.0: 高精度模型透传（包装器支持才传）
        args += ["--tessdata", OCR_TESSDATA]
    if OCR_CHAR_WHITELIST:  # 0.76.0: 字符白名单透传
        args += ["--whitelist", OCR_CHAR_WHITELIST]
    args.append(str(image))
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return [], "ocr_image 超时（600s），文字通道跳过"
    if proc.returncode != 0:
        return [], f"ocr_image 失败: {(proc.stderr or proc.stdout).strip()[-200:]}"
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return [], f"ocr_image 输出不是 JSON: {exc}"
    lines: list[dict] = []
    if isinstance(data, list):
        lines = data
    elif isinstance(data, dict) and isinstance(data.get("lines"), list):
        lines = data["lines"]
    else:
        return [], "ocr_image 输出结构无法识别"
    for ln in lines:  # 0.76.0: 构件标注规范化（只动格式不改内容）
        if ln.get("text"):
            ln["text"] = normalize_annotation_text(ln["text"])
    return lines, "ok"


# 0.76.0 构件标注规范化：全角→半角、数字间 ×/X/ｘ 统一小写 x、
# 构件代号段内 O→0（仅 KL/LL/JL 等字母前缀+数字段）、括号内贴紧。
# 不改写数字与字母本体，零伪造。
_ANN_FW_TRANS = str.maketrans({
    "（": "(", "）": ")", "［": "[", "］": "]",
    "０": "0", "１": "1", "２": "2", "３": "3", "４": "4",
    "５": "5", "６": "6", "７": "7", "８": "8", "９": "9",
})


def normalize_annotation_text(t: str) -> str:
    if not t:
        return t
    s = str(t).translate(_ANN_FW_TRANS)
    s = re.sub(r"(?<=\d)\s*[×xXｘＸ]\s*(?=\d)", "x", s)
    s = re.sub(r"\b(KL|LL|JL|TL|XL|WKL|GBZ|KZ|GZ)([0-9O]+)\b",
               lambda m: m.group(1) + m.group(2).replace("O", "0"), s)
    s = re.sub(r"\(\s*([0-9A-Za-z]{1,3})\s*\)", r"(\1)", s)
    return s


def ocr_lines_tiled(image: Path, tile: int = 1400, overlap: float = 0.2,
                    psm: str = "auto") -> tuple[list[dict], str]:
    """大图分块 OCR：滑窗切块逐块识别，坐标平移回原图后按「中心距<25px 且文本相同」去重。

    2026-12-28 二轮实测（001 样题 4120×1998）：整图 OCR 15 行 → 分块合并 21 行（+40%），
    『设备用房』『配电室』等小字可读出。块内坐标是块局部像素，需加块偏移。
    """
    src = Image.open(image)
    w, h = src.size
    step = max(1, int(tile * (1 - overlap)))
    ys = list(range(0, max(1, h - tile) + 1, step))
    xs = list(range(0, max(1, w - tile) + 1, step))
    if not ys:
        ys = [0]
    if not xs:
        xs = [0]
    if ys[-1] + tile < h:
        ys.append(h - tile)
    if xs[-1] + tile < w:
        xs.append(w - tile)
    merged: list[dict] = []
    n_tiles = 0
    with tempfile.TemporaryDirectory(prefix="cad-raster-tiles-") as tmp:
        for y0 in ys:
            for x0 in xs:
                y1, x1 = min(y0 + tile, h), min(x0 + tile, w)
                tile_path = Path(tmp) / f"tile_{x0}_{y0}.png"
                src.crop((x0, y0, x1, y1)).save(tile_path)
                lines, note = ocr_lines(tile_path, psm=psm)
                if note != "ok":
                    continue
                n_tiles += 1
                for ln in lines:
                    text = str(ln.get("text") or "").strip()
                    if not text:
                        continue
                    gx = (float(ln.get("x0", 0)) + float(ln.get("x1", 0))) / 2.0 + x0
                    gy = (float(ln.get("y0", 0)) + float(ln.get("y1", 0))) / 2.0 + y0
                    try:
                        conf = float(ln.get("conf") or 0.0)
                        if conf > 1.0:
                            conf = conf / 100.0
                    except (TypeError, ValueError):
                        conf = 0.0
                    dup = False
                    for mg in merged:
                        mcx = (mg["x0"] + mg["x1"]) / 2.0
                        mcy = (mg["y0"] + mg["y1"]) / 2.0
                        if mg["text"] == text and (gx - mcx) ** 2 + (gy - mcy) ** 2 < 25.0 ** 2:
                            if conf > mg["conf"]:
                                mg.update(ln, conf=conf)
                            dup = True
                            break
                    if not dup:
                        row = dict(ln)
                        row["conf"] = conf
                        merged.append(row)
    return merged, f"tiled({n_tiles} 块有效/{len(xs) * len(ys)} 块)"


def _norm_conf(ln: dict) -> float:
    """ocr_image 的 conf 可能是 0-100 或 0-1，统一到 0-1。"""
    try:
        conf = float(ln.get("conf") or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return conf / 100.0 if conf > 1.0 else conf


def _line_center(ln: dict) -> tuple[float, float]:
    return ((float(ln.get("x0", 0)) + float(ln.get("x1", 0))) / 2.0,
            (float(ln.get("y0", 0)) + float(ln.get("y1", 0))) / 2.0)


def _line_iou(a: dict, b: dict) -> float:
    ax0, ay0, ax1, ay1 = (float(a.get(k, 0)) for k in ("x0", "y0", "x1", "y1"))
    bx0, by0, bx1, by1 = (float(b.get(k, 0)) for k in ("x0", "y0", "x1", "y1"))
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_a = max(1.0, (ax1 - ax0) * (ay1 - ay0))
    area_b = max(1.0, (bx1 - bx0) * (by1 - by0))
    return inter / (area_a + area_b - inter)


def merge_ocr_lines(base: list[dict], extra: list[dict],
                    same_text_dist: float = 30.0) -> tuple[list[dict], int]:
    """行级去重合并 v2（0.73.0）：整图通+分块通+文字块局部放大三路结果统一去重。

    规则（按序判定，命中任一即重复，保 conf 高者）：
    1. 中心距 < same_text_dist 且文本相似度 ≥0.8；
    2. 框 IoU > 0.5（同位置）；
    3. 文本相似度 ≥0.9 且 IoU > 0.2；
    4. 包含框：小框 ≥85% 落在大框内且文本相似度 ≥0.6
       （分块边界截断的行与整图整行，文字近似但框一大一小）。
    返回 (合并列表, 去重数)。"""
    merged: list[dict] = []
    for ln in base:
        row = dict(ln)
        row["conf"] = _norm_conf(ln)
        merged.append(row)
    dedup = 0
    for ln in extra:
        cx, cy = _line_center(ln)
        conf = _norm_conf(ln)
        bx0, by0, bx1, by1 = (float(ln.get(k, 0)) for k in ("x0", "y0", "x1", "y1"))
        barea = max(1.0, (bx1 - bx0) * (by1 - by0))
        dup_idx = -1
        for i, mg in enumerate(merged):
            mcx, mcy = _line_center(mg)
            iou = _line_iou(ln, mg)
            sim = _text_sim(ln.get("text"), mg.get("text"))
            if (math.hypot(cx - mcx, cy - mcy) < same_text_dist and sim >= 0.8) \
                    or iou > 0.5 or (sim >= 0.9 and iou > 0.2):
                dup_idx = i
                break
            mx0, my0, mx1, my1 = (float(mg.get(k, 0)) for k in ("x0", "y0", "x1", "y1"))
            marea = max(1.0, (mx1 - mx0) * (my1 - my0))
            ix0, iy0 = max(bx0, mx0), max(by0, my0)
            ix1, iy1 = min(bx1, mx1), min(by1, my1)
            if ix1 > ix0 and iy1 > iy0:
                inter = (ix1 - ix0) * (iy1 - iy0)
                if inter / min(barea, marea) >= 0.85 and sim >= 0.6:
                    dup_idx = i
                    break
        if dup_idx >= 0:
            dedup += 1
            if conf > merged[dup_idx]["conf"]:
                row = dict(ln)
                row["conf"] = conf
                merged[dup_idx] = row
        else:
            row = dict(ln)
            row["conf"] = conf
            merged.append(row)
    return merged, dedup


def adaptive_ocr_plan(orig_w: int, orig_h: int, args: argparse.Namespace) -> dict:
    """自适应 OCR 选参（0.73.0）：按图幅自动定分块尺寸/局部放大通道，结果记入 params。

    规则（仅当用户未显式覆盖时生效）：
    - 最长边 >3000 且分块仍为默认 1400 → 收小到 1200（小字召回）；
    - 最长边 ≤1500 → auto 模式下不开局部放大通道（整图 OCR 已够）；
    - 其余沿用用户参数。"""
    long_side = max(orig_w, orig_h)
    plan = {
        "tile_size": args.ocr_tile_size,
        "region_ocr": args.region_ocr,
        "region_upscale": args.region_upscale,
        "region_psm": args.region_psm,
    }
    if args.ocr_tile == "auto" and args.ocr_tile_size == 1400 and long_side > 3000:
        plan["tile_size"] = 1200
        plan["adaptive_note"] = "超大图自动收小分块 1400→1200"
    if long_side <= 1500 and args.region_ocr == "auto":
        plan["region_ocr"] = "off"
        plan["adaptive_note"] = "小图自动关闭局部放大通道"
    return plan


def filter_ocr_noise(lines: list[dict], min_conf: float = 0.5,
                     max_norm_len: int = 80, max_space_ratio: float = 0.35) -> tuple[list[dict], int]:
    """OCR 噪声过滤（0.74.0）：008 实测驱动的三规则与门。

    008 诊断证据（2026-12-29）：738 行候选 vs 参考 111 条，18 条规范化完全匹配的
    真匹配行 conf 全部 ≥0.77；误读行集中在——低 conf（<0.5 占 78%）、tile 边界
    截断垃圾长行（规范化 >80 字符，51 条）、高空格占比的拼接垃圾。三规则任一
    命中即过滤；真匹配零损失，误留 677→26。
    返回 (保留行, 过滤数)。conf 兼容 0-1 与 0-100 两种刻度。"""
    keep: list[dict] = []
    dropped = 0
    for ln in lines:
        text = str(ln.get("text") or "")
        norm = re.sub(r"\s+", "", text)
        try:
            conf = float(ln.get("conf") or ln.get("confidence") or 0.0)
            if conf > 1.0:
                conf = conf / 100.0
        except (TypeError, ValueError):
            conf = 0.0
        space_ratio = (len(text) - len(norm)) / max(len(text), 1)
        if (conf < min_conf or not norm
                or len(norm) > max_norm_len or space_ratio > max_space_ratio):
            dropped += 1
            continue
        keep.append(ln)
    return keep, dropped


def estimate_line_angle(ink: np.ndarray, bbox: list[float]) -> float:
    """行框内墨迹主方向角（PCA，度，[-90,90)，0=水平；0.75.0）。

    008 实测驱动：参考 SVG 大量文字带 rotate(270°) 竖排，tesseract 不归一
    直接读出整行乱码（KL42(2)→A8@200(2)）。墨迹像素 <24 视为无法判向返回 0。"""
    x0, y0, x1, y1 = (int(v) for v in bbox)
    sub = ink[max(0, y0):max(y1, y0 + 1), max(0, x0):max(x1, x0 + 1)]
    if sub.size == 0 or int(sub.sum()) < 24:
        return 0.0
    ys, xs = np.nonzero(sub)
    xs = xs - xs.mean()
    ys = ys - ys.mean()
    cxy = float((xs * ys).mean())
    cov = np.array([[float((xs * xs).mean()), cxy],
                    [cxy, float((ys * ys).mean())]])
    evals, evecs = np.linalg.eigh(cov)
    vx, vy = evecs[:, int(np.argmax(evals))]
    ang = math.degrees(math.atan2(vy, vx))
    if ang >= 90.0:
        ang -= 180.0
    if ang < -90.0:
        ang += 180.0
    return ang


def ocr_line_upright(src_im: "Image.Image", bbox: list[float], angle: float,
                     invert: bool = False, upscale: int = 3) -> tuple[str, float] | None:
    """行级重读（0.75.0）：裁切→（旋转行先摆平）→放大→psm7 单行识别。

    返回 (text, conf)（conf 0-1）或 None；坐标不需要映射（bbox 沿用原行框）。
    |angle|<25° 不旋转只放大——给低置信行一次高分辨率机会。"""
    x0, y0, x1, y1 = (float(v) for v in bbox)
    m = max(6.0, 0.6 * max(x1 - x0, y1 - y0))
    W, H = src_im.size
    box = (max(0, int(x0 - m)), max(0, int(y0 - m)),
           min(W, int(x1 + m)), min(H, int(y1 + m)))
    if box[2] - box[0] < 8 or box[3] - box[1] < 8:
        return None
    crop = src_im.crop(box).convert("L")
    if invert:
        crop = ImageOps.invert(crop)
    if abs(angle) >= 25.0:
        crop = crop.rotate(-angle, expand=True, resample=Image.BILINEAR, fillcolor=255)
    cw, ch = crop.size
    up = max(1, int(upscale))
    while up > 1 and max(cw, ch) * up > 3500:
        up -= 1
    if up > 1:
        crop = crop.resize((cw * up, ch * up), Image.LANCZOS)
    with tempfile.TemporaryDirectory(prefix="cad-raster-reread-") as tmp:
        p = Path(tmp) / "line.png"
        crop.save(p)
        lines, _note = ocr_lines(p, psm="7")
    best: tuple[str, float] | None = None
    for ln in lines:
        t = str(ln.get("text") or "").strip()
        if not t:
            continue
        try:
            c = float(ln.get("conf") or 0.0)
            if c > 1.0:
                c = c / 100.0
        except (TypeError, ValueError):
            c = 0.0
        if best is None or c > best[1]:
            best = (t, c)
    return best


def locate_text_regions(mask: np.ndarray, claimed: np.ndarray,
                        text_boxes_work: list[list[float]], min_area: int,
                        region_max: int) -> list[list[float]]:
    """文字块定位（0.73.0）：未被几何闸门与已检出文字框声明的墨迹 → 疑似文字行区域。

    流程：剩余墨迹 9px 膨胀连词 → 连通域 → 文字形态过滤（非细长、非实心大块）
    → 邻近聚簇成行（同簇=一行/一段）。返回工作分辨率 bbox 列表（按墨量降序，
    截断到 region_max 防密集扫描件失控）。坐标=工作分辨率像素。"""
    from numpy.lib.stride_tricks import sliding_window_view
    free = mask & ~claimed
    if text_boxes_work:
        tb = np.zeros_like(mask, dtype=bool)
        for b in text_boxes_work:
            ix0, iy0 = max(0, int(b[0])), max(0, int(b[1]))
            ix1, iy1 = min(mask.shape[1], int(b[2]) + 1), min(mask.shape[0], int(b[3]) + 1)
            if ix1 > ix0 and iy1 > iy0:
                tb[iy0:iy1, ix0:ix1] = True
        free &= ~tb
    if int(free.sum()) < 20:
        return []
    k = 9
    pad = np.pad(free, k // 2, mode="constant")
    dil = sliding_window_view(pad, (k, k)).any(axis=(2, 3))
    dil = np.ascontiguousarray(dil)
    h, w = mask.shape
    blobs: list[dict] = []
    for comp in connected_components(dil):
        bx0, by0, bx1, by1 = comp["bbox"]
        bw, bh = bx1 - bx0, by1 - by0
        if bw < 4 or bh < 6 or bh > 140 or bw > 0.6 * w:
            continue
        if bw > 14 * bh or bh > 14 * bw:      # 细长条 → 线，不是字
            continue
        fill = comp["area"] / max(1.0, bw * bh)
        if fill > 0.85:                        # 实心大块（图例块/涂黑）
            continue
        blobs.append(comp)
    if not blobs:
        return []
    if len(blobs) > 3000:  # 密集扫描件防失控：聚类前按墨量截断
        blobs = sorted(blobs, key=lambda c: -c["area"])[:3000]
    # 邻近聚簇成行：中心距 < 2.0×较高者字高 → 同簇（横排竖排都能聚）
    centers = []
    for comp in blobs:
        bx0, by0, bx1, by1 = comp["bbox"]
        centers.append(((bx0 + bx1) / 2.0, (by0 + by1) / 2.0,
                        max(by1 - by0, bx1 - bx0), comp))
    uf = _UF()
    for i in range(len(centers)):
        uf.add()
    for i in range(len(centers)):
        xi, yi, hi, _ = centers[i]
        for j in range(i + 1, len(centers)):
            xj, yj, hj, _ = centers[j]
            d = math.hypot(xi - xj, yi - yj)
            if d < 2.0 * max(hi, hj):
                uf.union(i, j)
    groups: dict[int, list[int]] = {}
    for i in range(len(centers)):
        groups.setdefault(uf.find(i), []).append(i)
    regions: list[tuple[float, list[float]]] = []
    for members in groups.values():
        X0 = min(centers[i][3]["bbox"][0] for i in members)
        Y0 = min(centers[i][3]["bbox"][1] for i in members)
        X1 = max(centers[i][3]["bbox"][2] for i in members)
        Y1 = max(centers[i][3]["bbox"][3] for i in members)
        ink = sum(centers[i][3]["area"] for i in members)
        if (X1 - X0) < 6 or (Y1 - Y0) < 6:
            continue
        regions.append((float(ink), [X0, Y0, X1, Y1]))
    regions.sort(key=lambda r: -r[0])
    return [r[1] for r in regions[:max(1, int(region_max))]]


def ocr_region_pass(src_im: "Image.Image", regions_work: list[list[float]],
                    scale_back: float, region_upscale: int, region_psm: str,
                    work_h: int, work_w: int) -> tuple[list[dict], int]:
    """文字块局部放大 OCR（0.73.0）：逐区域裁切→放大→psm 单行/小段识别→坐标缩回原图。

    区域是工作分辨率坐标（几何管线的像素系）；裁切在原图上进行（乘 scale_back）。
    返回 (行列表[{text,x0,y0,x1,y1,conf,src:"region"}], 有效区域数)。"""
    from numpy.lib.stride_tricks import sliding_window_view  # noqa: F401  保持依赖说明一致
    out: list[dict] = []
    n_ok = 0
    if not regions_work:
        return out, 0
    orig_w, orig_h = src_im.size
    with tempfile.TemporaryDirectory(prefix="cad-raster-regions-") as tmp:
        for ri, (X0, Y0, X1, Y1) in enumerate(regions_work):
            ox0 = max(0, int(X0 * scale_back) - 10)
            oy0 = max(0, int(Y0 * scale_back) - 10)
            ox1 = min(orig_w, int(X1 * scale_back) + 10)
            oy1 = min(orig_h, int(Y1 * scale_back) + 10)
            if ox1 - ox0 < 8 or oy1 - oy0 < 8:
                continue
            crop = src_im.crop((ox0, oy0, ox1, oy1))
            cw, ch = crop.size
            up = max(1, int(region_upscale))
            while up > 1 and max(cw, ch) * up > 3500:
                up -= 1
            if up > 1:
                crop = crop.resize((cw * up, ch * up), Image.LANCZOS)
            rpath = Path(tmp) / f"region_{ri}.png"
            crop.save(rpath)
            lines, note = ocr_lines(rpath, psm=region_psm)
            if note != "ok":
                continue
            n_ok += 1
            for ln in lines:
                text = str(ln.get("text") or "").strip()
                if not text:
                    continue
                lx0 = ox0 + float(ln.get("x0", 0)) / up
                ly0 = oy0 + float(ln.get("y0", 0)) / up
                lx1 = ox0 + float(ln.get("x1", 0)) / up
                ly1 = oy0 + float(ln.get("y1", 0)) / up
                out.append({"text": text, "x0": lx0, "y0": ly0, "x1": lx1, "y1": ly1,
                            "conf": ln.get("conf", 0), "src": "region"})
    return out, n_ok


# ---------------------------------------------------------------------------
# 0.73.0 工程构件语义（规则版，仅本脚本；候选 category 字段，全部 review_required）
# ---------------------------------------------------------------------------

SEM_TEXT_PREFIX_RULES = [
    (re.compile(r"^(KZ|KZa|KZb|GBZ|GZ|Z[1-9])"), "concrete_column", "柱"),
    (re.compile(r"^(KL|WKL|L[1-9]|JL|B[1-9])"), "beam", "梁"),
    (re.compile(r"^(M[1-9]|C[1-9]|MS|MC)"), "door_window", "门窗"),
    (re.compile(r"^(TL|TB|ST)"), "stair", "楼梯"),
]


def classify_semantic(g: dict, nearby_texts: list[dict],
                      orig_w: int, orig_h: int) -> tuple[str | None, dict | None]:
    """单条几何候选的构件语义规则判定（0.73.0）。

    返回 (category, basis) 或 (None, None)。规则按精度排序：
    文字前缀 > 轴号关联 > 几何形态特征。全部为候选级判定，不升级 confirmed。"""
    kind = g["kind"]
    data = g["data"]
    texts = [str(t.get("text") or "").strip() for t in (nearby_texts or [])]
    for pat, cat, _label in SEM_TEXT_PREFIX_RULES:
        for t in texts:
            if t and pat.match(t):
                return cat, {"rule": f"text_prefix:{pat.pattern}", "evidence": t[:40]}
    if kind == "line":
        length = float(data.get("length_px", 0))
        if length > 0.25 * max(orig_w, orig_h):
            for t in texts:
                if t and AXIS_LINE_RE.match(t):
                    return "axis_grid", {"rule": "long_line+axis_label", "evidence": t[:40]}
            return "long_line", {"rule": "length>25%长边", "evidence": f"L={length:.0f}px"}
    if kind == "arc":
        r = float(data.get("radius_px", 0))
        span = float(data.get("span_deg", 0))
        if r < 0.03 * min(orig_w, orig_h) and 60 <= span <= 130:
            return "door_swing_candidate", {
                "rule": "small_arc_60-130deg", "evidence": f"r={r:.0f}px span={span:.0f}°"}
    if kind == "circle":
        r = float(data.get("radius_px", 0))
        if r <= max(14, 0.006 * min(orig_w, orig_h)):
            for t in texts:
                if t and AXIS_LINE_RE.match(t):
                    return "axis_bubble", {"rule": "small_circle+axis_label", "evidence": t[:40]}
            return "annotation_circle", {"rule": "small_circle", "evidence": f"r={r:.0f}px"}
    return None, None


def wall_pair_pass(geoms: list[dict], orig_w: int, orig_h: int,
                   add_sem: dict) -> int:
    """平行双线 → wall_pair_candidate（0.73.0）：同轴向、间距 ≤2%短边、长度重叠 >60% 的
    长直线对互相标注墙类候选。add_sem: {geoms 列表索引 → (category, basis)}，就地写入。"""
    gap_max = max(30.0, 0.02 * min(orig_w, orig_h))
    min_len = 0.05 * min(orig_w, orig_h)
    axis_lines: dict[str, list[int]] = {"h": [], "v": []}
    for i, g in enumerate(geoms):
        if g["kind"] != "line" or i in add_sem:
            continue
        data = g["data"]
        p0, p1 = data.get("p0"), data.get("p1")
        if not p0 or not p1:
            continue
        length = float(data.get("length_px", 0))
        if length < min_len:
            continue
        ang = abs(float(data.get("angle_deg", 0)))
        if ang < 22.5 or ang > 157.5:
            axis_lines["h"].append(i)
        elif 67.5 <= ang <= 112.5:
            axis_lines["v"].append(i)
    n_pair = 0
    for axis, idxs in axis_lines.items():
        idxs.sort(key=lambda i: (geoms[i]["data"]["p0"][1] if axis == "h"
                                 else geoms[i]["data"]["p0"][0]))
        for a in range(len(idxs)):
            ia = idxs[a]
            da = geoms[ia]["data"]
            ca = (da["p0"][1] if axis == "h" else da["p0"][0])
            la0, la1 = (min(da["p0"][0], da["p1"][0]), max(da["p0"][0], da["p1"][0])) \
                if axis == "h" else (min(da["p0"][1], da["p1"][1]), max(da["p0"][1], da["p1"][1]))
            for b in range(a + 1, len(idxs)):
                ib = idxs[b]
                db = geoms[ib]["data"]
                cb = (db["p0"][1] if axis == "h" else db["p0"][0])
                if abs(cb - ca) > gap_max:
                    break  # 已按坐标排序，后面更远
                lb0, lb1 = (min(db["p0"][0], db["p1"][0]), max(db["p0"][0], db["p1"][0])) \
                    if axis == "h" else (min(db["p0"][1], db["p1"][1]), max(db["p0"][1], db["p1"][1]))
                overlap = min(la1, lb1) - max(la0, lb0)
                if overlap > 0.6 * min(la1 - la0, lb1 - lb0):
                    if ia not in add_sem:
                        add_sem[ia] = ("wall_pair_candidate", {
                            "rule": "parallel_pair", "evidence": f"gap={abs(cb - ca):.0f}px"})
                    if ib not in add_sem:
                        add_sem[ib] = ("wall_pair_candidate", {
                            "rule": "parallel_pair", "evidence": f"gap={abs(cb - ca):.0f}px"})
                    n_pair += 1
    return n_pair


def engineering_annotations(text: str) -> list[dict]:
    """复用 cad_pdf_annotations 规则，返回命中标注 [{kind,label,value}]。"""
    out: list[dict] = []
    stripped = str(text or "").strip()
    if not stripped:
        return out
    if AXIS_LINE_RE.match(stripped):
        out.append({"kind": "axis", "label": "轴号", "value": stripped})
    for kind, label, pattern, _unit, _review, _note in ANNOTATION_RULES:
        for m in re.finditer(pattern, stripped):
            val = m.group(0).strip()
            if val and val not in {a["value"] for a in out}:
                out.append({"kind": kind, "label": label, "value": val})
    return out


# ---------------------------------------------------------------------------
# 0.73.0 文字增强四件套：逐字符定位 / 行级去重 v2 / 自适应选参 / 文字块定位+局部放大 OCR
# （与 image-ocr raster_recognize.py 0.7.0 同源同步；语义分类仅本脚本有）
# ---------------------------------------------------------------------------

def _char_class_w(ch: str) -> float:
    """字符相对宽度（1em 基准）：CJK=1.0，窄标点/小写窄字母≈0.3，字母数字≈0.55。"""
    o = ord(ch)
    if 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF:
        return 1.0
    if ch in "iljI.,:;'`|!()[]{}":
        return 0.30
    if ch.isdigit() or ch.isalpha():
        return 0.55
    return 0.45


def split_line_chars(text: str, bbox: list[float] | None,
                     ink: np.ndarray | None = None, angle: float = 0.0) -> list[dict]:
    """行框逐字符定位：[{ch, cx, cy, h}]，坐标=原图像素（0.75.0 支持旋转行）。

    - |angle|<25°：行框内墨迹列分布零间隙切段，段数=字符数 → 各段墨量加权
      质心为字符中心；段数不符回退类别宽度均分估计；
    - |angle|≥25°（旋转行）：沿墨迹主轴方向一维投影切段（u=主轴坐标，
      v=垂直方向），段中心=段内墨迹二维均值，按 u 排序输出，h=v 向范围——
      免 PIL 旋转的坐标映射，纯 numpy。
    角度未知或无法切段时回退均分估计。需人工核对。"""
    if not bbox:
        return []
    x0, y0, x1, y1 = (float(v) for v in bbox)
    H = max(y1 - y0, 1.0)
    cy = (y0 + y1) / 2.0
    h_out = H
    chars = [c for c in str(text) if c.strip()]
    if not chars:
        return []

    def _uniform() -> list[dict]:
        ws = [_char_class_w(c) for c in chars]
        total = sum(ws)
        adv = (x1 - x0) / total
        out: list[dict] = []
        cx = x0
        for c, wgt in zip(chars, ws):
            out.append({"ch": c, "cx": round(cx + wgt * adv / 2.0, 1),
                        "cy": round(cy, 1), "h": round(h_out, 1)})
            cx += wgt * adv
        return out

    if ink is None or x1 - x0 < 2 or y1 - y0 < 2:
        return _uniform()
    # 裁行框（±2px 边距，防整框贴边越界），行内墨迹行范围给 cy/h
    r0, r1 = max(0, int(y0)), min(ink.shape[0], max(int(y1), int(y0) + 1))
    c0, c1 = max(0, int(x0)), min(ink.shape[1], max(int(x1), int(x0) + 1))
    sub = ink[r0:r1, c0:c1]
    if sub.size == 0 or sub.sum() == 0:
        return _uniform()

    if abs(angle) >= 25.0:
        # 旋转行（0.75.0）：沿墨迹主轴(u)/垂直(v)一维投影切段，免坐标映射
        th = math.radians(angle)
        cos_t, sin_t = math.cos(th), math.sin(th)
        ys_i, xs_i = np.nonzero(sub)
        u = xs_i * cos_t + ys_i * sin_t
        v = -xs_i * sin_t + ys_i * cos_t
        u0, u1 = float(u.min()), float(u.max())
        if u1 - u0 < 2:
            return _uniform()
        bins = np.floor(u - u0).astype(int)
        nb = int(u1 - u0) + 1
        hist = np.bincount(bins, minlength=nb)
        gap_tol_u = max(1, int(round((u1 - u0) * 0.10)))
        segs_uv: list[tuple[int, int]] = []
        ii = 0
        while ii < nb:
            if hist[ii] > 0:
                j, gap = ii, 0
                while j < nb and (hist[j] > 0 or gap < gap_tol_u):
                    gap = gap + 1 if hist[j] == 0 else 0
                    j += 1
                segs_uv.append((ii, max(j - gap, ii + 1)))
                ii = j
            else:
                ii += 1
        if len(segs_uv) != len(chars):
            return _uniform()
        out = []
        for (su, eu), ch in zip(segs_uv, chars):
            m = (bins >= su) & (bins < eu)
            if not m.any():
                return _uniform()
            cx = c0 + float(xs_i[m].mean())
            cy = r0 + float(ys_i[m].mean())
            h_ch = max(float(v[m].max() - v[m].min() + 1.0), 1.0)
            out.append({"ch": ch, "cx": round(cx, 1), "cy": round(cy, 1),
                        "h": round(h_ch, 1)})
        return out

    rows_ink = np.where(sub.sum(axis=1) > 0)[0]
    if rows_ink.size:
        cy = r0 + (rows_ink[0] + rows_ink[-1]) / 2.0
        h_out = max(rows_ink[-1] - rows_ink[0] + 1.0, 1.0)
    colsum = sub.sum(axis=0)
    on = colsum > 0
    # 零间隙切列段（允许 ≤0.1×框宽 的窄间隙，抗字符内断笔）
    gap_tol = max(1, int(round((x1 - x0) * 0.10)))
    segs: list[tuple[int, int]] = []
    i = 0
    n_col = len(on)
    while i < n_col:
        if on[i]:
            j = i
            gap = 0
            while j < n_col and (on[j] or gap < gap_tol):
                gap = gap + 1 if not on[j] else 0
                j += 1
            seg_end = j - gap
            segs.append((i, max(seg_end, i + 1)))
            i = j
        else:
            i += 1
    n = len(chars)
    if len(segs) != n:
        return _uniform()
    out = []
    for (sx, ex), ch in zip(segs, chars):
        w = colsum[sx:ex]
        idx = np.arange(sx, ex)
        cx = c0 + float((idx * w).sum() / max(w.sum(), 1))
        out.append({"ch": ch, "cx": round(cx, 1),
                    "cy": round(cy, 1), "h": round(h_out, 1)})
    return out


def _text_sim(a: object, b: object) -> float:
    """文本相似度（去空白/标点后）：相等=1，包含=0.9，字符集合重合率兜底。"""
    na = re.sub(r"[\s。,，.、:：;；'\"（）()\-—_《》<>]", "", str(a or "")).lower()
    nb = re.sub(r"[\s。,，.、:：;；'\"（）()\-—_《》<>]", "", str(b or "")).lower()
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    if na in nb or nb in na:
        return 0.9
    sa, sb = set(na), set(nb)
    return len(sa & sb) / max(len(sa), len(sb))


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def process_image(path: Path, out_dir: Path, args: argparse.Namespace) -> dict:
    t_start = time.time()
    source = str(path.resolve())
    src_im = Image.open(path)
    orig_w, orig_h = src_im.size

    # 可选降采样（--max-side）；几何坐标最终换算回原图像素
    scale_back = 1.0
    work_im = src_im
    if args.max_side and max(orig_w, orig_h) > args.max_side:
        factor = args.max_side / max(orig_w, orig_h)
        work_im = src_im.resize(
            (max(1, int(orig_w * factor)), max(1, int(orig_h * factor))),
            Image.BILINEAR,
        )
        scale_back = 1.0 / factor

    gray = np.asarray(work_im.convert("L"), dtype=np.uint8)
    h, w = gray.shape[:2]
    mask, thr, polarity = binarize(gray)

    min_len = max(int(args.min_line_abs), int(args.min_line_frac * min(h, w)))
    # 连通域拟合线段的最短长度（默认自适应 0.025*短边，可单独调）
    min_cc_len = (max(int(args.min_line_abs), int(args.min_cc_len)) if args.min_cc_len
                  else max(int(args.min_line_abs), int(0.025 * min(h, w))))
    max_thickness = max(3, int(args.max_band_frac * min(h, w)))
    min_area = int(args.min_area) if args.min_area else max(12, int(0.00002 * w * h))
    min_radius = int(args.min_radius) if args.min_radius else max(8, int(0.008 * min(h, w)))
    near_radius = int(args.near_radius) if args.near_radius else max(80, int(0.05 * min(h, w)))

    consumed = np.zeros_like(mask, dtype=bool)
    stats = {
        "h_lines": 0, "v_lines": 0, "cc_lines": 0, "dash_lines": 0,
        "circles": 0, "arcs": 0, "ransac_arcs": 0, "ransac_circles": 0,
        "text_lines": 0, "engineering_annotations": 0,
        "denoised_components": 0, "skipped_thick_bands": 0,
        "unclassified_components": 0, "skipped_background_mesh": 0,
        "dash_groups": 0, "rescued_lines": 0,
        "text_regions": 0, "region_ocr_lines": 0, "region_ocr_dedup": 0,
        "reread_rotated": 0, "reread_lowconf": 0,
        "semantic_labeled": 0, "semantic_wall_pairs": 0,
    }
    sem_counts: dict[str, int] = {}
    geoms: list[dict] = []  # {kind, bbox(work px), data, method, conf}

    def add_geom(kind: str, bbox, data: dict, method: str, conf: float) -> None:
        geoms.append({"kind": kind, "bbox": bbox, "data": data, "method": method, "conf": conf})

    # ---- 文字前置（OCR 文字框供笔画分解滤字用；2026-12-28 四轮调整顺序） ----
    # 0.73.0：自适应选参 + 行级去重 v2 + 逐字符定位；文字块局部放大在几何闸门收口后补跑
    ocr_note = "skipped(--no-text)"
    ocr_items: list[tuple[float, float, str]] = []  # (cx, cy, text)，与行顺序无关
    text_rows: list[dict] = []
    text_boxes: list[list[float]] = []       # 全部 OCR 框（含噪声）→ 笔画滤除
    text_boxes_out: list[list[float]] = []   # 保留行框 → 文字块定位排除区
    ann_count = 0
    ocr_plan: dict = {}
    lines_all: list[dict] = []
    if not args.no_text:
        ocr_plan = adaptive_ocr_plan(orig_w, orig_h, args)
        use_tiles = args.ocr_tile == "on" or (
            args.ocr_tile == "auto" and max(orig_w, orig_h) > OCR_TILE_AUTO_SIDE)
        if use_tiles:
            # 双通合并：分块通优先（小字召回好），整图通补大字上下文（三轮新增）
            tiled_lines, tiled_note = ocr_lines_tiled(path, tile=ocr_plan["tile_size"],
                                                      psm=args.ocr_psm)
            full_lines, _ = ocr_lines(path, psm=args.ocr_psm)
            lines, dedup = merge_ocr_lines(tiled_lines, full_lines)
            ocr_note = f"double-pass(分块{tiled_note} + 整图, 去重 {dedup})"
        else:
            lines, ocr_note = ocr_lines(path, psm=args.ocr_psm)
        # OCR 框先全部收集（0.74.0 修正）：噪声框也进几何笔画滤除/文字块定位
        # 排除区——008 v3 实测教训：过滤后再收集使字形笔画漏进 h/v 检测
        # （h 304→1916 回退）；框用于掩膜，行只用于文字候选。
        for ln in lines:
            _b = _px_box([ln.get("x0", 0), ln.get("y0", 0), ln.get("x1", 0), ln.get("y1", 0)])
            if _b:
                text_boxes.append(_b)
        lines, n_noise = filter_ocr_noise(lines, min_conf=args.ocr_min_conf)
        stats["ocr_noise_filtered"] = n_noise
        ocr_note += f" + 噪声过滤 {n_noise}"
        lines_all = [dict(ln) for ln in lines]
        # 墨迹矩阵（原图像素）供逐字符列投影实测；仅文字开启时计算一次
        ink_mask: np.ndarray | None = None
        reread_invert = False
        if lines:
            _m, _t, _pol = binarize(np.asarray(src_im.convert("L"), dtype=np.uint8))
            ink_mask = _m if isinstance(_m, np.ndarray) else np.asarray(_m)
            reread_invert = "inverted" in str(_pol)
        n_reread = 0
        for ln in lines:
            text = str(ln.get("text") or "").strip()
            if not text:
                continue
            try:
                conf = float(ln.get("conf") or 0.0)
                if conf > 1.0:
                    conf = conf / 100.0
            except (TypeError, ValueError):
                conf = 0.0
            bbox = _px_box([ln.get("x0", 0), ln.get("y0", 0), ln.get("x1", 0), ln.get("y1", 0)])
            if bbox:
                text_boxes_out.append(bbox)
            # 行级重读（0.75.0）：旋转行摆平重读 / 低置信行放大重读，conf 更高才采纳
            ang = 0.0
            if ink_mask is not None and bbox and n_reread < args.reread_max:
                ang = estimate_line_angle(ink_mask, bbox)
                if abs(ang) >= 25.0 or conf < 0.7:
                    n_reread += 1
                    res = ocr_line_upright(src_im, bbox, ang, invert=reread_invert)
                    if res and res[1] > conf:
                        if abs(ang) >= 25.0:
                            stats["reread_rotated"] += 1
                        else:
                            stats["reread_lowconf"] += 1
                        text = res[0]
                        conf = res[1]
            anns = engineering_annotations(text)
            ann_count += len(anns)
            reasons = []
            if conf < 0.40:
                reasons.append("low_confidence_inference")
            if ln.get("uncertain"):
                reasons.append("ocr_uncertain")
            cx = (bbox[0] + bbox[2]) / 2.0 if bbox else None
            cy = (bbox[1] + bbox[3]) / 2.0 if bbox else None
            if cx is not None and cy is not None:
                ocr_items.append((cx, cy, text))
            extra: dict = {"chars": split_line_chars(text, bbox, ink_mask, ang)}
            if anns:
                extra["engineering_annotations"] = anns
            text_rows.append(make_row(
                "text", text, bbox,
                [{"source": "local-ocr", "file": source, "page": 1, "method": "local-ocr",
                  "source_bbox_px": bbox, "lang": OCR_LANG}],
                "local-ocr-pixel", source, conf, reasons,
                "位图 OCR 行级文字候选，坐标=原图像素；已过噪声过滤（低conf/截断长行/高空格拼接）；"
                "chars 为逐字符定位（墨迹列投影实测，回退均分估计，无旋转信息）；"
                "工程标注为规则归类候选，需人工核对。",
                extra,
            ))
            stats["text_lines"] += 1
    stats["engineering_annotations"] = ann_count

    def _in_text_box(x0: float, x1: float, y0: float, y1: float) -> bool:
        """笔画长度 80% 以上落在任一 OCR 文字框内 → 文字笔画滤除。
        （2026-12-28 四轮修正：原「中心在框内即滤」把穿过房间名标签附近的
        虚线也滤掉了——001 实测 90 条未命中横段中 44 条因此丢失。
        中心改为与框相交占比：笔画在框内的长度占比 ≥0.8 才滤，
        长线穿文字区保留，字符笔画（几乎全在框内）仍被滤除。）"""
        if not text_boxes:
            return False
        L = max(x1 - x0, y1 - y0)
        if L >= args.stroke_text_guard:
            return False
        for b in text_boxes:
            ix0, ix1 = max(x0, b[0]), min(x1, b[2])
            iy0, iy1 = max(y0, b[1]), min(y1, b[3])
            if ix1 <= ix0 or iy1 <= iy0:
                continue
            if abs(y1 - y0) <= 3:      # 横段：按 x 重叠占比
                if (ix1 - ix0) >= 0.8 * max(x1 - x0, 1):
                    return True
            elif abs(x1 - x0) <= 3:    # 竖段：按 y 重叠占比
                if (iy1 - iy0) >= 0.8 * max(y1 - y0, 1):
                    return True
            else:                       # 斜向组件：按中心判定
                cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                if b[0] < cx < b[2] and b[1] < cy < b[3]:
                    return True
        return False

    # ---- 一级：长线投影条带（≥min_len；先于笔画分解，矩形清涂。
    #      弧/斜线与长墙连通时若无此级，会被笔画聚类链式吸收导致圆弧拟合失效） ----
    proj_cover = np.zeros_like(mask, dtype=bool)
    row_counts = mask.sum(axis=1)
    rows_ok = row_counts >= min_len
    idx = np.flatnonzero(rows_ok)
    if len(idx):
        split = np.flatnonzero(np.diff(idx) > 1)
        for group in np.split(idx, split + 1):
            y0, y1 = int(group[0]), int(group[-1])
            thick = y1 - y0 + 1
            if thick > max_thickness:
                stats["skipped_thick_bands"] += 1
                continue
            colprof = mask[y0:y1 + 1, :].sum(axis=0)
            cols_ok = colprof >= max(1, math.ceil(0.5 * thick))
            cidx = np.flatnonzero(cols_ok)
            if not len(cidx):
                continue
            csplit = np.flatnonzero(np.diff(cidx) > 1)
            for cgroup in np.split(cidx, csplit + 1):
                x0, x1 = int(cgroup[0]), int(cgroup[-1])
                if x1 - x0 + 1 < min_len:
                    continue
                proj_cover[y0:y1 + 1, x0:x1 + 1] = True
                yc = (y0 + y1) / 2.0
                add_geom("line", [x0, y0, x1, y1 + 1],
                         {"p0": [x0, yc], "p1": [x1, yc], "length_px": float(x1 - x0 + 1),
                          "thickness_px": thick, "angle_deg": 0.0},
                         "projection-hline", 0.5)
                stats["h_lines"] += 1
    col_counts = mask.sum(axis=0)
    cols_ok = col_counts >= min_len
    cidx = np.flatnonzero(cols_ok)
    if len(cidx):
        csplit = np.flatnonzero(np.diff(cidx) > 1)
        for group in np.split(cidx, csplit + 1):
            x0, x1 = int(group[0]), int(group[-1])
            thick = x1 - x0 + 1
            if thick > max_thickness:
                stats["skipped_thick_bands"] += 1
                continue
            rowprof = mask[:, x0:x1 + 1].sum(axis=1)
            rows_o = rowprof >= max(1, math.ceil(0.5 * thick))
            ridx = np.flatnonzero(rows_o)
            if not len(ridx):
                continue
            rsplit = np.flatnonzero(np.diff(ridx) > 1)
            for rgroup in np.split(ridx, rsplit + 1):
                y0, y1 = int(rgroup[0]), int(rgroup[-1])
                if y1 - y0 + 1 < min_len:
                    continue
                proj_cover[y0:y1 + 1, x0:x1 + 1] = True
                xc = (x0 + x1) / 2.0
                add_geom("line", [x0, y0, x1 + 1, y1],
                         {"p0": [xc, y0], "p1": [xc, y1], "length_px": float(y1 - y0 + 1),
                          "thickness_px": thick, "angle_deg": 90.0},
                         "projection-vline", 0.5)
                stats["v_lines"] += 1

    # ---- 组件级分类（斜线/圆/弧/短段兜底；先于笔画分解，2026-12-28 四轮调整顺序：
    #      弧与墙端相接、弧像素会被笔画聚类链式吸收（arc 82%→15% 的根因），
    #      故组件级圆弧拟合必须在笔画清涂前完成，命中组件的像素声明占用） ----
    rem1 = mask & ~proj_cover
    claimed_cover = np.zeros_like(mask, dtype=bool)

    def _claim(comp: dict) -> None:
        """命中组件的像素声明占用，笔画分解不再重复处理。"""
        for ry, rx0, rx1 in comp["runs"]:
            claimed_cover[ry, rx0:rx1] = True

    remaining = rem1
    comps = connected_components(remaining)
    for comp in comps:
        if comp["area"] < min_area:
            # 虚线小段抢救：面积不足但细长的小连通域按线段输出
            # （2026-12-28 二轮实测 001：356 个被去噪域中 61 个为细长虚线段）
            bw = comp["bbox"][2] - comp["bbox"][0]
            bh = comp["bbox"][3] - comp["bbox"][1]
            if max(bw, bh) >= args.min_dash_len and \
                    max(bw, bh) / max(min(bw, bh), 1.0) >= args.min_dash_aspect:
                dpts = _component_points(comp)
                dline = fit_line_pca(dpts)
                if dline and dline["length"] >= 0.8 * max(bw, bh) and \
                        dline["length"] / max(dline["width"], 1.0) >= args.min_dash_aspect:
                    add_geom("line", [comp["bbox"][0], comp["bbox"][1],
                                      comp["bbox"][2], comp["bbox"][3]],
                             {"p0": [round(dline["p0"][0], 1), round(dline["p0"][1], 1)],
                              "p1": [round(dline["p1"][0], 1), round(dline["p1"][1], 1)],
                              "length_px": round(dline["length"], 1),
                              "thickness_px": round(dline["width"], 1),
                              "angle_deg": round(dline["angle_deg"], 2),
                              "dash": True},
                             "cc-dash-fit", 0.35)
                    stats["dash_lines"] += 1
                    continue
            stats["denoised_components"] += 1
            continue
        bx0, by0, bx1, by1 = comp["bbox"]
        if (bx1 - bx0) * (by1 - by0) > 0.5 * w * h:
            stats["skipped_background_mesh"] += 1
            continue
        pts = _component_points(comp)
        line = fit_line_pca(pts)
        if line and line["length"] >= min_cc_len and line["width"] > 0 and \
                line["length"] / max(line["width"], 1.0) >= args.aspect:
            ang = line["angle_deg"]
            dev = min(ang % 90.0, 90.0 - ang % 90.0)  # 距 0/90 的偏差
            conf = 0.5 if dev > 3.0 else 0.45
            add_geom("line", [bx0, by0, bx1, by1],
                     {"p0": [round(line["p0"][0], 1), round(line["p0"][1], 1)],
                      "p1": [round(line["p1"][0], 1), round(line["p1"][1], 1)],
                      "length_px": round(line["length"], 1),
                      "thickness_px": round(line["width"], 1),
                      "angle_deg": round(ang, 2)},
                     "cc-line-fit", conf)
            stats["cc_lines"] += 1
            continue
        circ = fit_circle_kasa(pts)
        emitted = False
        if circ and circ["inlier_ratio"] >= args.circle_inlier and \
                min_radius <= circ["r"] <= 0.75 * max(w, h):
            if circ["coverage"] >= args.min_coverage:
                add_geom("circle",
                         [circ["cx"] - circ["r"], circ["cy"] - circ["r"],
                          circ["cx"] + circ["r"], circ["cy"] + circ["r"]],
                         {"center": [round(circ["cx"], 1), round(circ["cy"], 1)],
                          "radius_px": round(circ["r"], 1),
                          "coverage": round(circ["coverage"], 3)},
                         "cc-circle-fit", 0.4 + 0.3 * circ["inlier_ratio"])
                stats["circles"] += 1
                emitted = True
                _claim(comp)
            elif circ["coverage"] >= 0.3:
                add_geom("arc",
                         [circ["cx"] - circ["r"], circ["cy"] - circ["r"],
                          circ["cx"] + circ["r"], circ["cy"] + circ["r"]],
                         {"center": [round(circ["cx"], 1), round(circ["cy"], 1)],
                          "radius_px": round(circ["r"], 1),
                          "coverage": round(circ["coverage"], 3),
                          "start_deg": round(circ["start_deg"], 1),
                          "end_deg": round(circ["end_deg"], 1)},
                         "cc-arc-fit", 0.35 + 0.3 * circ["inlier_ratio"])
                stats["arcs"] += 1
                emitted = True
                _claim(comp)
        if not emitted:
            # 门弧-墙段连通的污染域：RANSAC 分离（2026-12-28 二轮新增）
            rc = None
            if (bx1 - bx0) * (by1 - by0) <= 0.4 * w * h:
                rc = fit_circle_ransac(pts, iters=args.ransac_iters)
            if rc and rc["span_deg"] >= args.ransac_min_span and \
                    rc["inlier_ratio"] >= args.ransac_min_ratio and \
                    rc["n_inliers"] >= args.ransac_min_pts and \
                    args.ransac_aspect_min <= (rc.get("inlier_line_aspect") or 0.0) <= args.ransac_aspect_max and \
                    min_radius <= rc["r"] <= 0.75 * max(w, h):
                if rc["coverage"] >= args.min_coverage and \
                        rc["inlier_ratio"] >= args.circle_inlier:
                    add_geom("circle",
                             [rc["cx"] - rc["r"], rc["cy"] - rc["r"],
                              rc["cx"] + rc["r"], rc["cy"] + rc["r"]],
                             {"center": [round(rc["cx"], 1), round(rc["cy"], 1)],
                              "radius_px": round(rc["r"], 1),
                              "coverage": round(rc["coverage"], 3),
                              "ransac": True},
                             "cc-circle-ransac", 0.3 + 0.3 * rc["inlier_ratio"])
                    stats["circles"] += 1
                    stats["ransac_circles"] += 1
                    _claim(comp)
                else:
                    add_geom("arc",
                             [rc["cx"] - rc["r"], rc["cy"] - rc["r"],
                              rc["cx"] + rc["r"], rc["cy"] + rc["r"]],
                             {"center": [round(rc["cx"], 1), round(rc["cy"], 1)],
                              "radius_px": round(rc["r"], 1),
                              "coverage": round(rc["coverage"], 3),
                              "span_deg": round(rc["span_deg"], 1),
                              "start_deg": round(rc["start_deg"], 1),
                              "end_deg": round(rc["end_deg"], 1),
                              "angular_occupancy": rc.get("angular_occupancy"),
                              "inlier_line_aspect": rc.get("inlier_line_aspect"),
                              "ransac": True},
                             "cc-arc-ransac", 0.30 + 0.3 * rc["inlier_ratio"])
                    stats["arcs"] += 1
                    stats["ransac_arcs"] += 1
                    _claim(comp)
            else:
                # 短段兜底（2026-12-28 四轮）：正交笔画分解把长线检走后，
                # 剩余组件里被墙带切断的斜线/弧碎片不再受 min_area 限制——
                # 只要 PCA 拟合出细长段就输出，避免碎片全部漏检。
                fpts = _component_points(comp)
                fline = fit_line_pca(fpts)
                if fline and fline["length"] >= args.min_dash_len and \
                        fline["length"] / max(fline["width"], 1.0) >= args.min_dash_aspect:
                    add_geom("line", [bx0, by0, bx1, by1],
                             {"p0": [round(fline["p0"][0], 1), round(fline["p0"][1], 1)],
                              "p1": [round(fline["p1"][0], 1), round(fline["p1"][1], 1)],
                              "length_px": round(fline["length"], 1),
                              "thickness_px": round(fline["width"], 1),
                              "angle_deg": round(fline["angle_deg"], 2),
                              "dash": True},
                             "cc-frag-fit", 0.35)
                    stats["dash_lines"] += 1
                else:
                    stats["unclassified_components"] += 1

    # ---- 二级：正交笔画分解（在长线投影+组件命中像素声明后的剩余掩膜上跑，
    #      专收 <min_len 的短段/虚线段；2026-12-28 四轮新增） ----
    rem2 = rem1 & ~claimed_cover
    stroke_h, merge_h = decompose_strokes(
        rem2, "h", min_stroke=args.stroke_min_len,
        max_thick=args.stroke_max_thick, min_aspect=args.stroke_min_aspect,
        min_fill=args.stroke_min_fill, bridge=args.stroke_bridge)
    stroke_v, merge_v = decompose_strokes(
        rem2, "v", min_stroke=args.stroke_min_len,
        max_thick=args.stroke_max_thick, min_aspect=args.stroke_min_aspect,
        min_fill=args.stroke_min_fill, bridge=args.stroke_bridge)
    stats["stroke_merged_fragments"] = merge_h + merge_v
    # 已过闸门笔画的像素占用（无论是否被重复/文字框闸门拦下，都视为已处理）——
    # 残墨回收级只处理这些占用之外的墨迹（2026-12-28 五轮）。
    stroke_seen = np.zeros_like(mask, dtype=bool)
    for st in stroke_h:      # runs 为原图坐标 (ry, rx0, rx1)
        for ry, rx0, rx1 in st["runs"]:
            stroke_seen[ry, rx0:rx1] = True
    for st in stroke_v:      # 转置空间：runs 的 y=原图 x、x0:x1=原图 y
        for ry, rx0, rx1 in st["runs"]:
            stroke_seen[rx0:rx1, ry] = True

    def _dup_of_prior(X0: float, Y0: float, X1: float, Y1: float, ang: float,
                      include_strokes: bool = False) -> bool:
        """笔画段与先前的投影/组件线重复判定：同向类 + 中心垂距 ≤6px + 主轴重叠
        ≥60% 短者 → 重复（组件级已输出过，笔画不再重复发）。
        include_strokes=True 时连同已发笔画段一起判（残墨回收级用）。"""
        Ls, Le = (X0, X1) if abs(ang) < 45 else (Y0, Y1)
        cx, cy = (X0 + X1) / 2.0, (Y0 + Y1) / 2.0
        for g in geoms:
            if g["kind"] != "line" or \
                    (not include_strokes and g["method"].startswith("stroke-")):
                continue
            d = g["data"]
            pa0, pa1 = d["p0"], d["p1"]
            gang = float(d.get("angle_deg") or 0.0)
            if abs(gang - ang) % 180.0 > 5.0 and abs(gang - ang) % 180.0 < 175.0:
                continue
            gx, gy = (pa0[0] + pa1[0]) / 2.0, (pa0[1] + pa1[1]) / 2.0
            if abs(gang % 90.0) < 45:
                if abs(gy - cy) > 6:
                    continue
                ov = min(max(pa0[0], pa1[0]), Le) - max(min(pa0[0], pa1[0]), Ls)
            else:
                if abs(gx - cx) > 6:
                    continue
                ov = min(max(pa0[1], pa1[1]), Le) - max(min(pa0[1], pa1[1]), Ls)
            slen = max(Le - Ls, 1.0)
            glen = math.hypot(pa1[0] - pa0[0], pa1[1] - pa0[1])
            if ov >= 0.6 * min(slen, glen):
                return True
        return False

    for st in stroke_h:
        X0, X1 = st["x0"], st["x1"]
        Y0, Y1 = st["y0"], st["y1"]
        if _in_text_box(X0, X1, Y0, Y1) or _dup_of_prior(X0, Y0, X1, Y1, 0.0):
            continue
        yc = (Y0 + Y1) / 2.0
        add_geom("line", [X0, Y0, X1, Y1],
                 {"p0": [X0, yc], "p1": [X1, yc], "length_px": float(X1 - X0),
                  "thickness_px": float(Y1 - Y0), "angle_deg": 0.0,
                  "frags": st["frags"],
                  "dash": st["frags"] >= 2 or (X1 - X0) < args.stroke_dash_max},
                 "stroke-hline", 0.5)
        stats["h_lines"] += 1
    for st in stroke_v:
        Y0, Y1 = st["x0"], st["x1"]   # 转置空间 x = 原图 y（主轴）
        X0, X1 = st["y0"], st["y1"]   # 转置空间 y = 原图 x（横向）
        if _in_text_box(X0, X1, Y0, Y1) or _dup_of_prior(X0, Y0, X1, Y1, 90.0):
            continue
        xc = (X0 + X1) / 2.0
        add_geom("line", [X0, Y0, X1, Y1],
                 {"p0": [xc, Y0], "p1": [xc, Y1], "length_px": float(Y1 - Y0),
                  "thickness_px": float(X1 - X0), "angle_deg": 90.0,
                  "frags": st["frags"],
                  "dash": st["frags"] >= 2 or (Y1 - Y0) < args.stroke_dash_max},
                 "stroke-vline", 0.5)
        stats["v_lines"] += 1

    # ---- 五级：残墨回收（2026-12-28 五轮新增）----
    # 前四级各自的闸门（最短长度/实心率/曲度/重复/文字框）拒收的像素仍是图上
    # 真实墨迹。001 实测：参考 127 条斜线中 117 条为 9px 45° 短划（bbox≈7×7，
    # 过不了 cc-dash-fit 的 bbox 下限），另有大量 <16px 短刻被笔画闸门拒收。
    # 对"已闸门笔画占用之外"的残墨做一轮连通域 PCA 直线拟合：细长
    # （aspect≥rescue_min_aspect）+ 直（中心线垂距偏差 ≤1.2px，弧链拦住）
    # + 非文字（80% 口径）+ 非重复才输出；交叉碎片/字符笔画/弧链被拦。
    if args.rescue == "on":
        rem3 = rem2 & ~stroke_seen
        if os.environ.get("CAD_RASTER_DEBUG_REM"):
            Image.fromarray((~rem3 * 255).astype(np.uint8)).save(
                os.environ["CAD_RASTER_DEBUG_REM"])
        # Hough 直线提取（2026-12-28 五轮）：残墨里是被闸门拒收的短刻/45° 短划/
        # 引线。连通域方案失败——抗锯齿把细斜线拆成 <8 点碎片（PCA 拒收），
        # 膨胀预连接又把短划链成大 blob 触发曲度拒绝。Hough 不依赖连通性：
        # 对残墨点云逐角度（1° 步进）做 ρ 直方图取峰，峰内按线向间隙切 run，
        # run 精拟合后过「长度/长宽比/曲度/文字框/重复」闸门才输出。
        rys0, rxs0 = np.nonzero(rem3)
        if len(rxs0):
            _P = np.column_stack([rxs0, rys0]).astype(np.float64)
            _angles = np.arange(0.0, 180.0, 1.0)
            _nvec = np.column_stack([np.cos(np.radians(_angles)),
                                     np.sin(np.radians(_angles))])
            _seen_peaks: set[tuple[int, int]] = set()
            for _ in range(args.rescue_max_lines * 2):
                _n = len(_P)
                if _n < args.rescue_min_pts or \
                        stats["rescued_lines"] >= args.rescue_max_lines:
                    break
                _best: tuple[int, int, int] | None = None  # (count, ai, bin)
                for _ai in range(len(_angles)):
                    _rho = _P @ _nvec[_ai]
                    _qb = np.floor(_rho / 1.5).astype(np.int64)
                    _cnts = np.bincount(_qb - _qb.min())
                    _k = int(_cnts.argmax())
                    if _best is None or _cnts[_k] > _best[0]:
                        _best = (int(_cnts[_k]), _ai, int(_k + _qb.min()))
                _cnt, _ai, _bin = _best
                if _cnt < args.rescue_min_pts:
                    break
                _nx, _ny = _nvec[_ai]
                _rho = _P @ _nvec[_ai]
                _t = _P @ np.array([-_ny, _nx])
                _inl = np.abs(_rho - (_bin + 0.5) * 1.5) <= 1.2
                _key = (_ai, _bin)
                _ts_sorted = np.sort(_t[_inl])
                _gaps = np.flatnonzero(np.diff(_ts_sorted) > args.rescue_gap)
                _runs = np.split(_ts_sorted, _gaps + 1)
                _emitted_pts = np.zeros(len(_P), dtype=bool)
                _did_emit = False
                for _r in _runs:
                    if len(_r) < args.rescue_min_pts or \
                            _r[-1] - _r[0] + 1.0 < args.rescue_min_len:
                        continue
                    _sel = _inl & (_t >= _r[0] - 1e-6) & (_t <= _r[-1] + 1e-6)
                    _rp = _P[_sel]
                    _c = _rp.mean(axis=0)
                    _d = _rp - _c
                    _cov = _d.T @ _d / len(_rp)
                    _ev, _evec = np.linalg.eigh(_cov)
                    _u = _evec[:, -1]
                    _tt = _d @ _u
                    _ln = float(_tt.max() - _tt.min())
                    _wd = math.sqrt(12.0 * max(float(_ev[0]), 1e-9))
                    _ang = math.degrees(math.atan2(_u[1], _u[0])) % 180.0
                    if _ln < args.rescue_min_len or \
                            _ln / max(_wd, 1.0) < args.rescue_min_aspect:
                        _emitted_pts |= _sel   # 闸门终拒，移除防死循环
                        continue
                    if float(np.abs(_d @ _evec[:, 0]).max()) > 1.2:
                        _emitted_pts |= _sel
                        continue
                    _px0, _py0 = float(_rp[:, 0].min()), float(_rp[:, 1].min())
                    _px1, _py1 = float(_rp[:, 0].max()) + 1.0, float(_rp[:, 1].max()) + 1.0
                    if _in_text_box(_px0, _px1, _py0, _py1):
                        _emitted_pts |= _sel
                        continue
                    if _dup_of_prior(_px0, _py0, _px1, _py1, _ang, include_strokes=True):
                        _emitted_pts |= _sel
                        continue
                    _p0 = _c + _tt.min() * _u
                    _p1 = _c + _tt.max() * _u
                    add_geom("line", [_px0, _py0, _px1, _py1],
                             {"p0": [round(_p0[0], 1), round(_p0[1], 1)],
                              "p1": [round(_p1[0], 1), round(_p1[1], 1)],
                              "length_px": round(_ln, 1),
                              "thickness_px": round(_wd, 1),
                              "angle_deg": round(_ang, 2),
                              "dash": True},
                             "residual-fit", 0.30)
                    stats["rescued_lines"] += 1
                    _emitted_pts |= _sel
                    _did_emit = True
                if _key in _seen_peaks:
                    # 同峰复现：内点已处理过仍未耗尽（交叉残点）→ 连内点一并移除
                    _P = _P[~(_emitted_pts | _inl)]
                elif _did_emit:
                    _P = _P[~_emitted_pts]
                else:
                    # 首访且全部 run 被闸门拒收：移除该峰全部内点，防死循环
                    _seen_peaks.add(_key)
                    _P = _P[~_inl]

    # ---- 虚线共线聚合（三轮新增）：≥3 段同轴（角度差 ≤4°、垂距 ≤10px）虚线段
    #      互相标注 dashed_line_group，下游可据此识别"这是一条虚线"而不只是散段 ----
    dashes = [g for g in geoms if g["kind"] == "line" and g["data"].get("dash")]
    if len(dashes) >= 3:
        assigned: list[int | None] = [None] * len(dashes)
        n_groups = 0
        for i, gi in enumerate(dashes):
            if assigned[i] is not None:
                continue
            ang = float(gi["data"]["angle_deg"])
            u = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
            nrm = (-u[1], u[0])
            mx = (gi["data"]["p0"][0] + gi["data"]["p1"][0]) / 2.0
            my = (gi["data"]["p0"][1] + gi["data"]["p1"][1]) / 2.0
            c0 = mx * nrm[0] + my * nrm[1]
            members = [i]
            assigned[i] = 0
            for j in range(i + 1, len(dashes)):
                if assigned[j] is not None:
                    continue
                gj = dashes[j]
                ang_j = float(gj["data"]["angle_deg"])
                if abs((ang_j - ang + 90.0) % 180.0 - 90.0) > 4.0:
                    continue
                mjx = (gj["data"]["p0"][0] + gj["data"]["p1"][0]) / 2.0
                mjy = (gj["data"]["p0"][1] + gj["data"]["p1"][1]) / 2.0
                if abs((mjx * nrm[0] + mjy * nrm[1]) - c0) > 10.0:
                    continue
                assigned[j] = 0
                members.append(j)
            if len(members) < 3:
                continue
            n_groups += 1
            ts = []
            for idx in members:
                dd = dashes[idx]["data"]
                tm = ((dd["p0"][0] + dd["p1"][0]) / 2.0 * u[0]
                      + (dd["p0"][1] + dd["p1"][1]) / 2.0 * u[1])
                ts.append((tm, dd))
            ts.sort(key=lambda p: p[0])
            span = ts[-1][0] - ts[0][0] + float(ts[0][1]["length_px"])
            for idx in members:
                dashes[idx]["data"]["dashed_line_group"] = {
                    "members": len(members),
                    "axis_angle_deg": round(ang, 1),
                    "span_px": round(span, 1),
                }
        stats["dash_groups"] = n_groups

    # ---- 0.73.0 文字块定位 + 局部放大 OCR 补漏（几何闸门收口后，未被声明的墨迹） ----
    if not args.no_text and (args.region_ocr == "on" or
                             (args.region_ocr == "auto" and
                              (not ocr_plan or ocr_plan.get("region_ocr", "auto") != "off"))):
        text_boxes_work = [[v / scale_back for v in b] for b in text_boxes_out] if scale_back != 1.0 \
            else [list(b) for b in text_boxes_out]
        regions = locate_text_regions(mask, consumed, text_boxes_work, min_area,
                                      args.region_max)
        stats["text_regions"] = len(regions)
        if regions:
            region_psm = args.region_psm
            if region_psm == "auto":
                # 区域普遍矮（<80 原图像素）→ 单行模式 psm 7，否则小段模式 psm 6
                med_h = sorted((r[3] - r[1]) * scale_back for r in regions)[len(regions) // 2]
                region_psm = "7" if med_h < 80 else "6"
            region_lines, n_region = ocr_region_pass(src_im, regions, scale_back,
                                                     args.region_upscale, region_psm,
                                                     h, w)
            region_lines, n_noise2 = filter_ocr_noise(region_lines,
                                                      min_conf=args.ocr_min_conf)
            stats["region_noise_filtered"] = n_noise2
            new_lines, dedup2 = merge_ocr_lines(lines_all, region_lines)
            stats["region_ocr_lines"] = sum(1 for ln in new_lines if ln.get("src") == "region")
            stats["region_ocr_dedup"] = dedup2
            added = 0
            for ln in new_lines:
                if ln.get("src") != "region" or ln.get("_row_done"):
                    continue
                ln["_row_done"] = True
                text = str(ln.get("text") or "").strip()
                if not text:
                    continue
                conf = _norm_conf(ln)
                bbox = _px_box([ln.get("x0", 0), ln.get("y0", 0),
                                ln.get("x1", 0), ln.get("y1", 0)])
                if not bbox:
                    continue
                text_boxes.append(bbox)
                anns = engineering_annotations(text)
                ann_count += len(anns)
                reasons = []
                if conf < 0.40:
                    reasons.append("low_confidence_inference")
                cx = (bbox[0] + bbox[2]) / 2.0
                cy = (bbox[1] + bbox[3]) / 2.0
                ocr_items.append((cx, cy, text))
                extra = {"chars": split_line_chars(text, bbox),
                         "ocr_source": "region-crop-upscale"}
                if anns:
                    extra["engineering_annotations"] = anns
                text_rows.append(make_row(
                    "text", text, bbox,
                    [{"source": "local-ocr-region", "file": source, "page": 1,
                      "method": "region-crop-upscale", "source_bbox_px": bbox,
                      "lang": OCR_LANG}],
                    "region-ocr-pixel", source, conf, reasons,
                    "文字块局部放大 OCR 候选（几何定位裁切+放大后行级识别），坐标=原图像素；"
                    "小字召回优于整图识别，但误读率偏高，需人工核对。",
                    extra,
                ))
                stats["text_lines"] += 1
                added += 1
            ocr_note += f" + region({n_region} 块有效/{len(regions)} 块, 新增 {added} 行, 去重 {dedup2})"
        stats["engineering_annotations"] = ann_count

    # ---- 文字候选已在几何前生成（OCR 前置供笔画滤字），此处仅占位 ----

    # ---- 几何候选 + 邻近文字关联 ----
    geom_rows: list[dict] = []
    for g in geoms:
        bx0, by0, bx1, by1 = (float(v) * scale_back for v in g["bbox"])
        bbox = _px_box([bx0, by0, bx1, by1])
        data = g["data"]
        if scale_back != 1.0:
            scaled = dict(data)
            for key in ("p0", "p1", "center"):
                if key in scaled:
                    scaled[key] = [round(v * scale_back, 1) for v in scaled[key]]
            for key in ("length_px", "thickness_px", "radius_px"):
                if key in scaled:
                    scaled[key] = round(scaled[key] * scale_back, 1)
            data = scaled
            data["downscale_note"] = f"工作分辨率 {scale_back:.4f}x，已换算回原图像素"
        nearby = []
        if ocr_items and bbox:
            gcx = (bbox[0] + bbox[2]) / 2.0
            gcy = (bbox[1] + bbox[3]) / 2.0
            dists = sorted(
                (math.hypot(px - gcx, py - gcy), txt)
                for px, py, txt in ocr_items
            )
            for dist, txt in dists[:5]:
                if dist > near_radius:
                    break
                nearby.append({
                    "text": txt[:80],
                    "distance_px": round(dist, 1),
                })
        extra = {"geometry": data}
        if nearby:
            extra["nearby_texts"] = nearby
        note = "位图几何候选（numpy+PIL 投影/最小二乘拟合），坐标=原图像素，无比例/单位/图层，不参与测量；" \
               "semantic.category 为规则版构件类别候选（文字前缀/轴号关联/几何形态），需人工核对。"
        geom_rows.append(make_row(
            g["kind"], f"{g['kind']} {json.dumps(data, ensure_ascii=False)[:180]}",
            bbox, [{"source": "raster-geometry", "file": source, "page": 1,
                    "method": g["method"], "geometry": data}],
            g["method"], source, g["conf"], None, note, extra,
        ))

    # ---- 0.73.0 工程构件语义（规则版）：候选级 category，全部保持 review_required ----
    if args.semantic == "on":
        add_sem: dict[int, tuple[str, dict]] = {}
        for i, g in enumerate(geoms):
            row = geom_rows[i] if i < len(geom_rows) else None
            nearby = row.get("nearby_texts") if row else None
            cat, basis = classify_semantic(g, nearby, orig_w, orig_h)
            if cat:
                add_sem[i] = (cat, basis)
        n_pair = wall_pair_pass(geoms, orig_w, orig_h, add_sem)
        stats["semantic_wall_pairs"] = n_pair
        for i, (cat, basis) in add_sem.items():
            if i >= len(geom_rows):
                continue
            geom_rows[i]["semantic"] = {"category": cat, "basis": basis}
            sem_counts[cat] = sem_counts.get(cat, 0) + 1
        stats["semantic_labeled"] = sum(sem_counts.values())
        stats["semantic_counts"] = dict(sem_counts)

    # ---- 条数上限（可选，默认不限制） ----
    if args.max_lines > 0:
        lines_all = [r for r in geom_rows if r["kind"] == "line"]
        others = [r for r in geom_rows if r["kind"] != "line"]
        lines_all.sort(key=lambda r: -(r["geometry"]["length_px"]))
        dropped = len(lines_all) - args.max_lines
        if dropped > 0:
            lines_all = lines_all[:args.max_lines]
        stats["lines_dropped_by_cap"] = dropped
        geom_rows = lines_all + others

    review = geom_rows + text_rows
    contract = {
        "schema": SOURCE_SCHEMA,
        "source": source,
        "origin_schema": "cad-file-reader/raster-draw/v1",
        "summary": {
            "total": len(review),
            "candidate_count": 0,
            "review_required": len(review),
            "confirmed_evidence": 0,
            "inferred_candidate": 0,
        },
        "candidates": [],
        "review_candidates": review,
        "boundary": "位图识图只输出几何/文字候选与证据（final_quantity=false）；坐标单位=像素，"
                    "无比例与真实单位，不得用于测量；semantic 为规则版候选级构件类别（0.73.0），"
                    "全部候选保持 review_required 需人工核对。",
    }
    payload = {
        "schema": PAYLOAD_SCHEMA,
        "source": source,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "image": {"width": orig_w, "height": orig_h, "mode": src_im.mode,
                  "work_width": w, "work_height": h,
                  "downscale_scale_back": scale_back},
        "params": {
            "min_line_frac": args.min_line_frac, "min_line_abs": args.min_line_abs,
            "max_band_frac": args.max_band_frac, "min_area": min_area,
            "min_radius": min_radius, "aspect": args.aspect,
            "circle_inlier": args.circle_inlier, "min_coverage": args.min_coverage,
            "near_radius": near_radius, "max_side": args.max_side,
            "max_lines": args.max_lines, "no_text": args.no_text,
            "ocr_psm": args.ocr_psm, "min_cc_len": args.min_cc_len,
            "min_dash_len": args.min_dash_len, "min_dash_aspect": args.min_dash_aspect,
            "ransac_iters": args.ransac_iters, "ransac_min_span": args.ransac_min_span,
            "ransac_min_ratio": args.ransac_min_ratio, "ransac_min_pts": args.ransac_min_pts,
            "ransac_aspect_min": args.ransac_aspect_min, "ransac_aspect_max": args.ransac_aspect_max,
            "ocr_tile": args.ocr_tile, "ocr_tile_size": args.ocr_tile_size,
            "stroke_min_len": args.stroke_min_len, "stroke_max_thick": args.stroke_max_thick,
            "stroke_min_aspect": args.stroke_min_aspect, "stroke_min_fill": args.stroke_min_fill,
            "stroke_bridge": args.stroke_bridge, "stroke_text_guard": args.stroke_text_guard,
            "stroke_dash_max": args.stroke_dash_max,
            "rescue": args.rescue, "rescue_min_len": args.rescue_min_len,
            "rescue_min_aspect": args.rescue_min_aspect,
            "rescue_min_pts": args.rescue_min_pts, "rescue_gap": args.rescue_gap,
            "rescue_max_lines": args.rescue_max_lines,
            "region_ocr": args.region_ocr, "region_upscale": args.region_upscale,
            "region_max": args.region_max, "region_psm": args.region_psm,
            "semantic": args.semantic,
            "adaptive_plan": ocr_plan,
        },
        "binarize": {"otsu_threshold": int(thr), "polarity": polarity},
        "ocr": {"tool": str(OCR_IMAGE), "lang": OCR_LANG if OCR_FORCE_LANG else "auto",
                "tessdata": OCR_TESSDATA, "whitelist": bool(OCR_CHAR_WHITELIST),
                "note": ocr_note},
        "stats": stats,
        "elapsed_s": round(time.time() - t_start, 2),
        "contract": contract,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"{path.stem}.raster识图.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        f"# 位图识图候选：{path.name}",
        f"- 尺寸：{orig_w}×{orig_h}；OTSU 阈值 {int(thr)}（{polarity}）",
        f"- 几何：line {stats['h_lines'] + stats['v_lines'] + stats['cc_lines'] + stats['dash_lines'] + stats['rescued_lines']}"
        f"（横 {stats['h_lines']} / 竖 {stats['v_lines']} / 连通域拟合 {stats['cc_lines']}"
        f" / 虚线抢救 {stats['dash_lines']} / 残墨回收 {stats['rescued_lines']}）"
        f"、circle {stats['circles']}（RANSAC {stats['ransac_circles']}）"
        f"、arc {stats['arcs']}（RANSAC {stats['ransac_arcs']}）",
        f"- 文字：{stats['text_lines']} 行（标注归类 {ann_count} 条；文字块 {stats['text_regions']} 块"
        f"→局部放大新增 {stats['region_ocr_lines']} 行；重读改善 旋转{stats['reread_rotated']}/低置信{stats['reread_lowconf']}）；OCR：{ocr_note}",
        f"- 逐字符定位：chars 中心按墨迹投影实测（水平=列投影，旋转≥25°=主轴投影；无法切段回退均分估计）",
        f"- 语义（规则版候选）：标注 {stats['semantic_labeled']} 条"
        f"（{json.dumps(stats.get('semantic_counts', {}), ensure_ascii=False)}；墙对候选 {stats['semantic_wall_pairs']} 对）",
        f"- 虚线共线组：{stats['dash_groups']} 组；去噪连通域 {stats['denoised_components']}；未分类 {stats['unclassified_components']}",
        f"- 全部候选进 review_required，坐标=像素，final_quantity=false，不参与测量",
        "",
        "## 文字候选（前 50 行）",
    ]
    for r in text_rows[:50]:
        ann = "；".join(f"[{a['label']}]{a['value']}" for a in r.get("engineering_annotations", []))
        md.append(f"- {r['text']}（conf={r['confidence']}{('；' + ann) if ann else ''}）")
    md += ["", "## 几何候选（前 50 条）"]
    for r in geom_rows[:50]:
        nb = "；邻近文字：" + ",".join(t["text"][:16] for t in r.get("nearby_texts", [])) if r.get("nearby_texts") else ""
        md.append(f"- [{r['kind']}] {r['geometry']} @ {r['bbox']}{nb}")
    (out_dir / f"{path.stem}.raster识图.md").write_text("\n".join(md), encoding="utf-8")

    return {
        "file": source,
        "output": str(out_json),
        "markdown": str(out_dir / f"{path.stem}.raster识图.md"),
        "image": {"width": orig_w, "height": orig_h},
        "stats": stats,
        "review_candidates": len(review),
        "elapsed_s": payload["elapsed_s"],
        "error": None,
    }


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    parser = argparse.ArgumentParser(description="位图图纸几何+文字候选薄层（numpy+PIL）")
    parser.add_argument("inputs", nargs="+", help="PNG/JPG 文件或目录")
    parser.add_argument("--out-dir", default="raster识图", help="输出目录")
    parser.add_argument("--max-side", type=int, default=0,
                        help="工作分辨率最长边上限（0=原分辨率）；坐标自动换算回原图像素")
    parser.add_argument("--min-line-frac", type=float, default=0.06,
                        help="直线最短长度=短边占比（默认 0.06，随图像尺寸自适应）")
    parser.add_argument("--min-line-abs", type=int, default=24, help="直线最短长度绝对下限（像素）")
    parser.add_argument("--min-cc-len", type=int, default=0,
                        help="连通域拟合线段最短长度（像素，0=跟随 --min-line-frac 口径；"
                             "调低可召回短墙线/分段线，代价是虚线小段增多）")
    parser.add_argument("--max-band-frac", type=float, default=0.01,
                        help="投影条带最大厚度=短边占比（默认 0.01）")
    parser.add_argument("--min-area", type=int, default=0,
                        help="连通域最小面积（像素，0=随尺寸自适应）")
    parser.add_argument("--min-radius", type=int, default=0, help="圆/弧最小半径（像素，0=自适应）")
    parser.add_argument("--aspect", type=float, default=3.0, help="判定细长线段的长宽比下限")
    parser.add_argument("--circle-inlier", type=float, default=0.75, help="圆拟合内点率下限")
    parser.add_argument("--min-coverage", type=float, default=0.85,
                        help="角覆盖 ≥ 此值判整圆，0.3~此值判弧")
    parser.add_argument("--near-radius", type=int, default=0,
                        help="邻近文字关联半径（像素，0=自适应，默认短边 5%%）")
    parser.add_argument("--max-lines", type=int, default=0,
                        help="直线候选上限（0=不限制；默认已取消旧 200 条硬上限）")
    parser.add_argument("--no-text", action="store_true", help="跳过 OCR 文字通道，只出几何")
    parser.add_argument("--stroke-min-len", type=int, default=8,
                        help="正交笔画最短长度（像素，默认 8）")
    parser.add_argument("--stroke-max-thick", type=int, default=6,
                        help="正交笔画最大厚度（像素，默认 6；厚于此按非笔画处理）")
    parser.add_argument("--stroke-min-aspect", type=float, default=3.0,
                        help="正交笔画最小长宽比（默认 3.0）")
    parser.add_argument("--stroke-min-fill", type=float, default=0.55,
                        help="长≥30px 笔画的最小实心率（默认 0.55，滤斜线/弧链）")
    parser.add_argument("--stroke-bridge", type=int, default=12,
                        help="同轴碎片回拼的最大主轴间隙（像素，默认 12；交叉墙厚 2~6px）")
    parser.add_argument("--stroke-text-guard", type=int, default=40,
                        help="OCR 文字框内滤除短笔画的长度上限（像素，默认 40；长线穿文字区保留）")
    parser.add_argument("--stroke-dash-max", type=int, default=80,
                        help="短于此的笔画标记为 dash 候选参与虚线共线分组（像素，默认 80）")
    parser.add_argument("--min-dash-len", type=int, default=10,
                        help="虚线小段抢救的最小长边（像素，默认 10）")
    parser.add_argument("--min-dash-aspect", type=float, default=2.5,
                        help="虚线小段抢救的最小长宽比（默认 2.5）")
    parser.add_argument("--ransac-iters", type=int, default=400,
                        help="RANSAC 弧分离采样迭代数（默认 400）")
    parser.add_argument("--ransac-min-span", type=float, default=60.0,
                        help="RANSAC 弧最小角跨度（度，默认 60）")
    parser.add_argument("--ransac-min-ratio", type=float, default=0.25,
                        help="RANSAC 弧最小内点率（默认 0.25；0.30 更严、误报更少）")
    parser.add_argument("--ransac-min-pts", type=int, default=60,
                        help="RANSAC 弧最小内点数（默认 60）")
    parser.add_argument("--ransac-aspect-min", type=float, default=3.0,
                        help="RANSAC 弧内点 PCA 长宽比下限（默认 3.0；低于此为团块伪圆，001 实测真弧全在 3.16~4.9）")
    parser.add_argument("--ransac-aspect-max", type=float, default=5.0,
                        help="RANSAC 弧内点 PCA 长宽比上限（默认 5.0；高于此近似直线伪圆）")
    parser.add_argument("--rescue", choices=["on", "off"], default="on",
                        help="残墨回收级（默认 on）：对前四级闸门拒收后的剩余墨迹做连通域 PCA 直线拟合，收短刻/45° 短划/引线")
    parser.add_argument("--rescue-min-len", type=float, default=6.0,
                        help="残墨回收最小 PCA 长度（像素，默认 6）")
    parser.add_argument("--rescue-min-aspect", type=float, default=2.0,
                        help="残墨回收最小长宽比（默认 2.0）")
    parser.add_argument("--rescue-min-pts", type=int, default=3,
                        help="残墨回收 Hough 峰/run 最少墨迹点数（默认 3；抗锯齿短划常仅 4~7 点）")
    parser.add_argument("--rescue-gap", type=float, default=4.0,
                        help="残墨回收线向最大间隙（像素，默认 4；虚线间隙 >此值拆为多段）")
    parser.add_argument("--rescue-max-lines", type=int, default=600,
                        help="残墨回收最多提取条数（默认 600；按 Hough 峰内点数贪心序先收大结构，防密集扫描件失控）")
    parser.add_argument("--ocr-tile", choices=["auto", "on", "off"], default="auto",
                        help="大图分块 OCR（auto=最长边>2000 时启用；on=强制；off=整图单次）")
    parser.add_argument("--ocr-tile-size", type=int, default=1400,
                        help="分块 OCR 块尺寸（像素，默认 1400，20%% 重叠）")
    parser.add_argument("--ocr-psm", choices=["auto", "sparse", "block", "line"], default="auto",
                        help="ocr_image 页面分割模式（默认 auto；sparse 召回高但单字误读多，实测工程图不推荐）")
    parser.add_argument("--region-ocr", choices=["auto", "on", "off"], default="auto",
                        help="文字块局部放大 OCR（0.73.0；auto=按图幅自适应，>1500px 图开启；on=强制；off=关闭）")
    parser.add_argument("--region-upscale", type=int, default=3,
                        help="文字块局部放大倍率（默认 3，上限自动回退到最长边 3500px）")
    parser.add_argument("--region-max", type=int, default=400,
                        help="文字块局部放大最多处理的区域数（按墨量降序，默认 400）")
    parser.add_argument("--region-psm", choices=["auto", "6", "7"], default="auto",
                        help="局部放大区域的 psm（auto=矮区域用 7 单行，其余 6）")
    parser.add_argument("--ocr-min-conf", type=float, default=0.5,
                        help="OCR 噪声过滤的 conf 下限（0-1；008 实测真匹配全部 ≥0.77，默认 0.5）")
    parser.add_argument("--reread-max", type=int, default=200,
                        help="行级重读（旋转摆平/低置信放大）最多处理行数，默认 200")
    parser.add_argument("--semantic", choices=["on", "off"], default="on",
                        help="工程构件语义规则版（0.73.0；候选级 category 字段，默认 on）")
    args = parser.parse_args()

    files: list[Path] = []
    for raw in args.inputs:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(q for q in p.rglob("*")
                                if q.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")))
        elif p.is_file():
            files.append(p)
    if not files:
        print(json.dumps({"error": "no raster image found"}, ensure_ascii=False, indent=2))
        return 1

    out_dir = Path(args.out_dir)
    results = [process_image(f, out_dir, args) for f in files]
    report = {
        "tool": "cad-file-reader-raster-draw",
        "version": "v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "out_dir": str(out_dir),
        "boundary": "几何+文字候选，坐标=像素，final_quantity=false，不参与测量；semantic 为规则版候选级构件类别",
        "results": results,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
