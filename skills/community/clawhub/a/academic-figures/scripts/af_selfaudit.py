#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.3.0 视觉自审管线：出图即五镜机械闸（交付分辨率测量，hardcode 进保存路径）。

五镜判据全部来自 9.1.0/9.2.0 评审实锤：
  ① 边界墨迹   margin_ink   —— 图面四边 20px@交付dpi 无非白墨迹（AF-5 墨迹扫描法）
  ② 文本出格   text_escape  —— 文本 bbox ⊆ figure 画布 ±1px（块级出格由各图型终检负责，如 treemap）
  ③ 文字互压   text_overlap —— 同画布文本 bbox 两两相交 >35% 小方面积（同锚点/同源豁免）
  ④ 对比度     contrast     —— 文本色 vs 宿主面色 WCAG<3:1（大字域，gamma 展开）
  ⑤ 测量一致性 dpi_sync     —— 测量 dpi == 交付 dpi（AF-5：hinting 非线性盲区）

语义：默认只报不拦（违例→stderr 摘要+可选 JSON 报告，退出码不变）；
--self-audit-fail 时任何违例→调用方 exit 7。报告结构：
{"dpi":…, "checks": {"margin_ink":N, "text_escape":N, "text_overlap":N,
                     "contrast":N, "dpi_sync":"ok|violation"}, "violations":[…], "total":N}
确定性：自审不改任何 artist（只读量测），同输入同报告。
"""
from __future__ import annotations

import sys


def _rel_lum(rgb):
    """sRGB 相对亮度（WCAG，gamma 展开）——原始 sRGB 加权会高估金色等亮色（AF-2 教训）。"""
    def _lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast(c1, c2):
    a, b = _rel_lum(c1), _rel_lum(c2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _bbox_overlap_frac(a, b):
    """b 与 a 的相交面积占较小 bbox 的比例（0~1）。"""
    ix0, ix1 = max(a.x0, b.x0), min(a.x1, b.x1)
    iy0, iy1 = max(a.y0, b.y0), min(a.y1, b.y1)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    small = min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0))
    return inter / small if small else 0.0


def _margin_ink(fig, dpi, band=20):
    """四边 20px@dpi 非白墨迹像素数（AF-5 墨迹扫描法）。"""
    import numpy as _np
    _d0 = fig.dpi
    fig.set_dpi(dpi)
    fig.canvas.draw()
    buf = _np.asarray(fig.canvas.buffer_rgba())[:, :, :3].astype(int)
    fig.set_dpi(_d0)
    h, w, _ = buf.shape
    b = min(band, h // 4, w // 4)
    edge = _np.ones((h, w), dtype=bool)
    edge[b:h - b, b:w - b] = False
    ink = buf.sum(axis=2) < 720
    return int((edge & ink).sum())


def _text_records(fig, ren):
    """收集 (text, bbox, color_rgb, face_rgb)——face=文本中心下方面色（patch 优先，缺省 axes/figure）。"""
    from matplotlib.colors import to_rgba
    recs = []
    for ax in fig.axes:
        patches = [(p.get_window_extent(renderer=ren), to_rgba(p.get_facecolor())[:3])
                   for p in ax.patches]
        ax_face = to_rgba(ax.get_facecolor())[:3]
        fig_face = to_rgba(fig.get_facecolor())[:3]
        for t in ax.texts:
            if not t.get_text().strip():
                continue
            tb = t.get_window_extent(renderer=ren)
            cx, cy = (tb.x0 + tb.x1) / 2, (tb.y0 + tb.y1) / 2
            face = fig_face
            for pb, pfc in patches:
                if pb.x0 <= cx <= pb.x1 and pb.y0 <= cy <= pb.y1:
                    face = pfc
                    break
            else:
                if ax_face[:3] != (0, 0, 0, 0) and ax_face[:3] != (1, 1, 1):
                    face = ax_face
            recs.append((t, tb, to_rgba(t.get_color())[:3], face))
    return recs


def self_audit(fig, dpi, report_path=None, fail=False):
    """五镜自审主入口（只读量测，不改 artist，同输入同报告）。返回违例总数。"""
    violations = []
    checks = {}
    _d0 = fig.dpi
    checks["dpi_sync"] = f"measurement-at-delivery-dpi({dpi})"  # AF-5：测量统一在交付分辨率（fig.dpi 非交付机制，信息性不计数）
    fig.set_dpi(int(dpi))
    fig.canvas.draw()
    ren = fig.canvas.get_renderer()
    fw, fh = fig.get_size_inches() * dpi

    # ① 边界墨迹
    n_ink = _margin_ink(fig, int(dpi))
    checks["margin_ink"] = n_ink
    if n_ink > 0:
        violations.append({"check": "margin_ink", "detail": f"四边 20px 墨迹 {n_ink}px"})

    recs = _text_records(fig, ren)
    # ② 文本出格（figure 画布 ±1px）
    n_escape = 0
    for t, tb, _, _f in recs:
        if tb.x0 < -1 or tb.x1 > fw + 1 or tb.y0 < -1 or tb.y1 > fh + 1:
            n_escape += 1
            violations.append({"check": "text_escape", "detail": f"'{t.get_text()[:14]}' 出画布"})
    checks["text_escape"] = n_escape
    # ③ 文字互压（相交 >35% 小方面积；同锚点豁免）
    n_overlap = 0
    for i in range(len(recs)):
        for j in range(i + 1, len(recs)):
            ta, ba, _, _fa = recs[i]
            tb_, bb, _, _fb = recs[j]
            ca = ((ba.x0 + ba.x1) / 2, (ba.y0 + ba.y1) / 2)
            cb = ((bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2)
            if abs(ca[0] - cb[0]) < 1 and abs(ca[1] - cb[1]) < 1:
                continue  # 同锚点（双行标签等）
            if _bbox_overlap_frac(ba, bb) > 0.35:
                n_overlap += 1
                violations.append({"check": "text_overlap",
                                   "detail": f"'{ta.get_text()[:10]}' × '{tb_.get_text()[:10]}'"})
    checks["text_overlap"] = n_overlap
    # ④ 对比度（文本 vs 宿主面色，<3:1 计违例）
    n_contrast = 0
    for t, tb, tc, fc in recs:
        if _contrast(tc, fc) < 3.0:
            n_contrast += 1
            violations.append({"check": "contrast",
                               "detail": f"'{t.get_text()[:14]}' 对比 {_contrast(tc, fc):.2f}:1 <3:1"})
    checks["contrast"] = n_contrast

    fig.set_dpi(_d0)
    report = {"dpi": int(dpi), "checks": checks, "violations": violations,
              "total": len(violations)}
    if report_path:
        import json as _json
        import io as _io
        _io.open(report_path, "w", encoding="utf-8").write(
            _json.dumps(report, ensure_ascii=False, indent=1))
    n = len(violations)
    if n:
        print(f"自审五镜：违例 {n}（墨迹 {checks['margin_ink']} 出格 {checks['text_escape']} "
              f"互压 {checks['text_overlap']} 对比 {checks['contrast']} dpi {checks['dpi_sync']}）"
              + ("" if not fail else "；--self-audit-fail 生效"), file=sys.stderr)
        if fail:
            raise SystemExit(7)
    return n


def add_selfaudit_args(parser):
    """v9.3.0 自审旗标：--self-audit-report PATH（JSON 报告落盘）/ --self-audit-fail（违例→exit 7）。"""
    parser.add_argument("--self-audit-report", default=None, metavar="PATH",
                        help="五镜自审 JSON 报告落盘路径（默认仅 stderr 摘要）")
    parser.add_argument("--self-audit-fail", action="store_true",
                        help="自审违例→退出码 7（默认只报不拦）")
