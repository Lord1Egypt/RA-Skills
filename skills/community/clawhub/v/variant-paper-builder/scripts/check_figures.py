# -*- coding: utf-8 -*-
"""
check_figures.py —— 试卷配图像素级几何核验工具（通用）

用途：从成品 docx / PDF 中提取指定配图，自动检测顶点圆点并按拓扑分类，
     重算题干给定的几何约束（点是否在指定线段上、正多边形边长偏差、
     线段比例、角度），输出 PASS/FAIL 报告。

背景：曾出现"变式卷第34题的图中 F 点没有画在 AB 边上"的错误——
     目测摆放的坐标不可靠。本工具是配图交付前的最后一道机械化防线。

依赖：pillow、numpy（pip install pillow numpy）

用法（作为库导入，在每张图的核验脚本中调用）：
    from check_figures import find_dots, line_dist, assert_point_on_segment

    # 1) 从 docx 提取图片字节，或从 PDF 页提取（见 extract_pdf_image）
    # 2) dots = find_dots(pil_gray_image)        -> [(x, y), ...] 顶点圆点
    # 3) 按图的拓扑手工/半自动分类顶点（见 classify_bottom_line 示例）
    # 4) 逐条断言约束，任何一条不过即视为配图不合格

典型约束写法见文末 `_demo_q34()`（正三角形嵌入直角三角形的完整示例）。
"""
import io
import math
from collections import deque

import numpy as np
from PIL import Image, ImageFilter


# ----------------------------------------------------------------------
# 顶点圆点检测：MaxFilter(5) 腐蚀掉细线与文字笔画，只留实心圆点核心
# 注意：腐蚀暗色区域用 MaxFilter（MinFilter 会膨胀暗区，方向别搞反）
# 要求绘图时顶点圆点 marker 直径 ≥ 7px（matplotlib ms≥5，dpi=100），
# 且线宽 ≤ 2.5px，否则要么圆点被腐蚀掉、要么线条残留。
# ----------------------------------------------------------------------
def find_dots(gray_img, merge_radius=16, max_blob=14):
    """gray_img: PIL 'L' 模式图。返回 [(x, y), ...]（合并碎片后的圆点质心）"""
    er = np.array(gray_img.filter(ImageFilter.MaxFilter(5)))
    mask = er < 110
    H, W = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    raw = []
    for y in range(H):
        for x in range(W):
            if mask[y, x] and not seen[y, x]:
                stack = [(y, x)]
                seen[y, x] = True
                comp = []
                while stack:
                    cy, cx = stack.pop()
                    comp.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                stack.append((ny, nx))
                if not comp:
                    continue
                arr = np.array(comp)
                h = float(np.ptp(arr[:, 0])) + 1
                w = float(np.ptp(arr[:, 1])) + 1
                if h <= max_blob and w <= max_blob:
                    raw.append([float(arr[:, 1].mean()), float(arr[:, 0].mean()), len(comp)])
    merged = []
    for p in sorted(raw, key=lambda z: -z[2]):
        hit = None
        for m in merged:
            if math.hypot(p[0] - m[0], p[1] - m[1]) < merge_radius:
                hit = m
                break
        if hit is not None:
            hit[0] = (hit[0] * hit[2] + p[0] * p[2]) / (hit[2] + p[2])
            hit[1] = (hit[1] * hit[2] + p[1] * p[2]) / (hit[2] + p[2])
            hit[2] += p[2]
        else:
            merged.append(p)
    return [(m[0], m[1]) for m in merged]


def line_dist(P, Q, R):
    """点 P 到直线 QR 的距离"""
    return abs((R[1] - Q[1]) * P[0] - (R[0] - Q[0]) * P[1] + R[0] * Q[1] - R[1] * Q[0]) / math.hypot(R[1] - Q[1], R[0] - Q[0])


def param_on_segment(P, A, B):
    """P 在 AB 上的投影参数（0~1 之间才在线段内）"""
    ab = math.hypot(B[0] - A[0], B[1] - A[1])
    return ((P[0] - A[0]) * (B[0] - A[0]) + (P[1] - A[1]) * (B[1] - A[1])) / ab ** 2


def classify_bottom_line(dots, n_bottom):
    """拓扑分类：最低的 n_bottom 个点按 x 排序视为一条水平/近水平折线上的点，
    其余返回。适用于'底边上取点'类图形（D、E 在 BC 上等）。"""
    by_y = sorted(dots, key=lambda p: p[1])
    bottom = sorted(by_y[-n_bottom:], key=lambda p: p[0])
    rest = sorted(by_y[:-n_bottom], key=lambda p: p[1])
    return bottom, rest


def assert_point_on_segment(checks, name, P, A, B, tol=0.025):
    """断言 P 在线段 AB 上（距线 < tol*|AB| 且参数在 (0,1)）"""
    d = line_dist(P, A, B) / math.hypot(B[0] - A[0], B[1] - A[1])
    t = param_on_segment(P, A, B)
    checks.append((f"{name}: {P} 在 {A}-{B} 上", d < tol and 0.0 < t < 1.0, f"偏离{d:.2%} 参数{t:.2f}"))
    return d < tol and 0.0 < t < 1.0


def assert_equilateral(checks, name, P, Q, R, tol=0.08):
    s = sorted([math.hypot(Q[0] - P[0], Q[1] - P[1]),
                math.hypot(R[0] - Q[0], R[1] - Q[1]),
                math.hypot(R[0] - P[0], R[1] - P[1])])
    dev = (s[2] - s[0]) / s[0]
    checks.append((f"{name}: 正三角形边长偏差", dev < tol, f"{dev:.1%}"))
    return dev < tol


def assert_ratio(checks, name, a, b, target, tol=0.25):
    r = a / b if b else 9e9
    checks.append((f"{name}: 比例≈{target}", abs(r - target) / target < tol, f"实际{r:.2f}"))
    return abs(r - target) / target < tol


# ----------------------------------------------------------------------
# 从成品提取图片的辅助函数
# ----------------------------------------------------------------------
def extract_pdf_image(pdf_path, page_no, min_w=200):
    """提取 PDF 第 page_no 页（1-based）上的第一张大图，返回 PNG 字节或 None"""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    infos = doc[page_no - 1].get_image_info()
    if not infos:
        doc.close()
        return None
    bbox = max(infos, key=lambda i: (i["bbox"][2] - i["bbox"][0]))["bbox"]
    pix = doc[page_no - 1].get_pixmap(dpi=200, clip=pymupdf.Rect(*bbox))
    b = pix.tobytes("png")
    doc.close()
    return b


def extract_docx_image(docx_path, part_name):
    """按部件名提取 docx 内嵌图片，返回 PNG 字节或 None"""
    from docx import Document
    doc = Document(docx_path)
    for part in doc.part.related_parts.values():
        if part.partname.split("/")[-1] == part_name:
            return part.blob
    return None


# ----------------------------------------------------------------------
# 完整示例：直角三角形内嵌正三角形（信心跃升卷第5套 T15 的第34题图）
# 拓扑：底边 CB 上有 C、D、B 三点；上方 A（最高）、E（左）、F（右，应在 AB 上）
# ----------------------------------------------------------------------
def _demo_q34(png_bytes):
    im = Image.open(io.BytesIO(png_bytes)).convert("L")
    checks = []
    dots = find_dots(im)
    checks.append(("顶点圆点数=6", len(dots) == 6, f"实际{len(dots)}"))
    if len(dots) != 6:
        return checks
    by_y = sorted(dots, key=lambda p: p[1])
    bottom = sorted(by_y[3:], key=lambda p: p[0])
    C, D, B = bottom
    top = sorted(by_y[:3], key=lambda p: p[1])
    A = top[0]
    rest = sorted(top[1:], key=lambda p: p[0])
    E, F = rest
    assert_point_on_segment(checks, "F", F, A, B)   # ← 曾出错的约束：F 必须在 AB 上
    assert_point_on_segment(checks, "D", D, C, B)
    assert_point_on_segment(checks, "E", E, C, A)
    assert_equilateral(checks, "DEF", D, E, F)
    return checks


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: python check_figures.py <图片路径> [q34|q6]")
        raise SystemExit(1)
    b = open(sys.argv[1], "rb").read()
    kind = sys.argv[2] if len(sys.argv) > 2 else "q34"
    checks = _demo_q34(b) if kind == "q34" else []
    n_ok = sum(1 for _, ok, _ in checks if ok)
    for name, ok, det in checks:
        print(("PASS " if ok else "FAIL ") + name + ("  " + det if det else ""))
    print(f"TOTAL {n_ok}/{len(checks)}")
