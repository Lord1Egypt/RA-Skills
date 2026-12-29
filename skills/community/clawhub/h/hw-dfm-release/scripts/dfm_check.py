#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""制板文件与打样贴片交付检查器（hw-dfm-release，纯标准库，离线运行）。

子命令：
  gerber   核对 Gerber/钻孔/外形层/IPC 网表（目录或 zip）
  bom-cpl  核对 BOM 与贴片坐标 CPL（位号、层、旋转角、单位、双向差集）
  stencil  钢网开口核算（IPC-7525 面积比 与 焊盘开口覆盖率，两者严格分开）
  panel    拼板与工艺边/锣边/V-CUT/铣刀尺寸硬判据核对
  --selftest 离线全链路自测

退出码：0 = 已执行检查无阻断 ERROR（WARN 仅提示；--strict 时 WARN 也返回 1）；
       1 = 检出阻断 ERROR（或 --strict 下 WARN）；2 = 用法或输入文件错误。
输出纪律：只给分项事实、疑点、证据与还缺的资料，不给「整板可以打」的笼统结论。
"""
from __future__ import annotations

import argparse
import csv
import glob
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gerber_probe as GP  # noqa: E402

LIMITATIONS_COMMON = [
    "本工具只给疑点、证据与待核项，不给出「整板合格可投产」的最终结论；投产签核须由设计/工艺负责人完成。",
    "DFM 结论必须绑定具体板厂工艺能力文件；未提供板厂工艺参数时，相关项保持 UNVERIFIED 而非默认通过。",
    "高速/射频/阻抗/热仿真不在本工具能力内，不可由本工具的 0 ERROR 替代签核。",
]


def _f(id_, sev, rule, target, detail, action=""):
    return {"id": id_, "severity": sev, "rule": rule, "target": target, "detail": detail, "action": action}


def _wrap(cmd, findings, extra=None, unverified=None):
    errs = sum(1 for x in findings if x["severity"] == "ERROR")
    warns = sum(1 for x in findings if x["severity"] == "WARN")
    out = {
        "command": cmd,
        "summary": {"errors": errs, "warnings": warns},
        "verdict": "issues_found" if errs else ("unverified_or_warn_only" if warns or (unverified or []) else "checked_no_issues"),
        "findings": findings,
        "unverified": unverified or [],
        "limitations": list(LIMITATIONS_COMMON),
    }
    if extra:
        out.update(extra)
    return out


# ---------------------------------------------------------------- gerber

def _grid_index(pts, cell=5.0):
    g = {}
    for p in pts:
        k = (int(p[0] // cell), int(p[1] // cell))
        g.setdefault(k, []).append(p)
    return g, cell


def _nearest(pt, grid, cell, max_r=100.0):
    best = None
    best_d = None
    gx, gy = int(pt[0] // cell), int(pt[1] // cell)
    max_cells = min(40, max(1, int(max_r // cell)) + 1)
    for r in range(0, max_cells + 1):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if r > 0 and abs(dx) < r and abs(dy) < r:
                    continue  # 内部格已在更小半径搜过
                for q in grid.get((gx + dx, gy + dy), ()):
                    d = math.hypot(pt[0] - q[0], pt[1] - q[1])
                    if best_d is None or d < best_d:
                        best_d, best = d, q
        if best is not None and best_d is not None and best_d <= max(0.0, (r - 1) * cell):
            return best, best_d
    return best, best_d


def _match_rate(holes_xy, pads_xy, tol):
    if not holes_xy or not pads_xy:
        return 0.0, []
    grid, cell = _grid_index(pads_xy, max(tol * 4, 1.0))
    offs = []
    ok = 0
    for h in holes_xy:
        q, d = _nearest(h, grid, cell)
        if q is None or d is None:
            offs.append((0.0, 0.0))
            continue
        offs.append((q[0] - h[0], q[1] - h[1]))
        if d <= tol:
            ok += 1
    return ok / len(holes_xy), offs


def check_gerber_dir(path, order_layers=None, origin_tol_mm=0.15):
    findings, unverified = [], []
    try:
        files, td = GP.collect_inputs(path)
    except ValueError as e:
        return _wrap("gerber", [_f("D000", "ERROR", "输入不可读", path, str(e), "确认路径为 Gerber 目录或 zip")])
    try:
        base_root = td.name if td else path
        rel = {p: os.path.relpath(p, base_root).replace("\\", "/") for p in files}
        gerbers, drills, others = [], [], []
        for p in files:
            b = os.path.basename(p)
            if b.lower().endswith((".gbrjob", ".pdf", ".html", ".csv", ".json", ".ipc", ".356a")) or b.lower().endswith(".txt") and False:
                pass
            content = GP.read_text_safe(p)
            if GP.is_drill_name(b, content):
                d = GP.parse_drill(rel[p], content)
                drills.append((p, d, content))
            elif GP.is_gerber_name(b, content):
                g = GP.parse_gerber(rel[p], content)
                g["role"] = GP.detect_role(rel[p], content)
                gerbers.append((p, g))
            else:
                others.append((rel[p], content))

        # IPC-D-356A 探测
        has_ipc = any(("ipc" in r.lower() and not r.lower().endswith(".gbr")) for r, _c in others) or any(
            "ipc-d-356" in c[:300].lower() or "IPC-D-356" in c[:300] for _r, c in others)
        if not has_ipc:
            findings.append(_f("D-IPC-MISSING", "WARN", "IPC-D-356A 网表比对",
                               path, "包内未发现 IPC-D-356A 网表文件，相切假连（Gerber 精度舍入后焊盘与过孔分离）无法排除",
                               "导出 IPC-D-356A 并与 Gerber 做开短路比对；IPC 报开短路而 Gerber 正常时先查 IPC 导出与异形焊盘一致性"))

        copper = [g for _p, g in gerbers if g["role"].startswith("copper_")]
        outlines = [g for _p, g in gerbers if g["role"] == "outline"]
        mech = [g for _p, g in gerbers if g["role"] == "mechanical"]
        masks = [g for _p, g in gerbers if g["role"].startswith("mask_")]

        if not copper:
            findings.append(_f("D-CU-MISSING", "ERROR", "线路层存在性", path, "未识别到任何线路铜层 Gerber", "核对导出层选择，勿只导出空板框"))
        if order_layers is not None and len(copper) != order_layers:
            findings.append(_f("D-LAYER-MISMATCH", "ERROR", "下单层数对账", str(order_layers),
                               f"下单 {order_layers} 层，文件内识别到 {len(copper)} 个铜层（{[g['file'] for g in copper]}）",
                               "核对 Gerber 导出内层设置与下单层数一致"))
        if not outlines:
            findings.append(_f("D-OUTLINE-MISSING", "ERROR", "板框外形层", path, "未找到 .gko / outline 板框层", "单独勾选板框/Outline 输出层"))
        if outlines and mech:
            findings.append(_f("D-GM13-GKO", "WARN", "外形层唯一性", ", ".join(g["file"] for g in outlines + mech),
                               "GKO 外形层与 GM1 机械层并存，板厂 DFM 可能优先取机械层当外形，导致板内元件误报与板框相交",
                               "板框/工艺边/V 割/非金属孔槽统一放同一板框层，避免两套外形并存"))

        # D002 Gerber 之间单位/坐标格式一致性
        fmt_set = {(g["unit"], tuple(g["format"])) for _p, g in gerbers}
        if len(fmt_set) > 1:
            findings.append(_f("D-GERBER-FMT-MIX", "ERROR", "Gerber 格式一致性", path,
                               "不同 Gerber 文件的单位/小数格式不一致：" + ", ".join(sorted({f"{u} {f[0]}:{f[1]}" for u, f in fmt_set})),
                               "统一输出单位与坐标格式（如全 MM 2:5），勿混用 2:4 与 2:5"))

        # 钻孔检查
        if copper and not drills:
            findings.append(_f("D-DRILL-MISSING", "ERROR", "NC Drill 存在性", path,
                               "有线路铜层但没有任何 NC Drill 钻孔文件（只有 Gerber 无法钻孔）",
                               "单独导出 NC Drill 并确认已列入 Output Job"))
        if drills:
            pth_flags = {d["platedHint"] for _p, d, _c in drills}
            if pth_flags == {None} and len(drills) == 1:
                findings.append(_f("D-PTH-NPTH-MIX", "WARN", "镀孔/非镀孔分离", drills[0][1]["file"],
                                   "只有一个钻孔文件且未标明 Plated/NonPlated 区分，存在镀铜孔与非镀铜孔混出风险",
                                   "在导出设置中分开输出 Plated 与 NonPlated 钻孔文件并核对孔径属性"))
            if len(pth_flags - {None}) >= 1 and True in pth_flags and False in pth_flags:
                unverified.append("镀孔/非镀孔已分文件输出，但仍需在 CAM 中回读各刀具孔径与属性，本工具不替代孔径表逐项核对")

            # 孔位 vs 铜层焊盘点（原点平移与缩放格式）
            pads = []
            for g in copper:
                pads.extend(g["flashPts"])
            holes = []
            for _p, d, _c in drills:
                for hx, hy, _t in d["holes"]:
                    holes.append((hx, hy))
            if len(pads) >= 10 and len(holes) >= 10:
                tol = origin_tol_mm
                r0, offs = _match_rate(holes, pads, tol)
                if r0 < 0.60:
                    # 测平移补偿（原点不一致）：同时用最近邻偏移中位数与包围盒左下角差做候选，
                    # 避免规则网格半周期混叠把 7.5mm 平移误判为 2.5mm。
                    valid_offs = [(dx, dy) for dx, dy in offs if math.hypot(dx, dy) < 100]
                    candidates = []
                    if valid_offs:
                        candidates.append((GP.median([o[0] for o in valid_offs]),
                                           GP.median([o[1] for o in valid_offs])))
                    candidates.append((min(p[0] for p in pads) - min(p[0] for p in holes),
                                       min(p[1] for p in pads) - min(p[1] for p in holes)))
                    best_cand = None
                    for mx, my in candidates:
                        if math.hypot(mx, my) <= tol:
                            continue
                        sc_pts = [(x + mx, y + my) for x, y in holes]
                        rr, _ = _match_rate(sc_pts, pads, tol)
                        if best_cand is None or rr > best_cand[2] + 1e-9:
                            best_cand = (mx, my, rr)
                    mx, my, r1 = best_cand if best_cand else (0.0, 0.0, 0.0)
                    if r1 >= 0.85 and math.hypot(mx, my) > tol:
                        findings.append(_f("D-ORIGIN-SHIFT", "ERROR", "Gerber/钻孔原点一致性", path,
                                           f"钻孔相对铜层焊盘整体偏移 (dx={-mx:.3f}, dy={-my:.3f}) mm（补偿量 ({mx:.3f}, {my:.3f})）：补偿前匹配率 {r0*100:.1f}%，"
                                           f"补偿后升至 {r1*100:.1f}%。典型原因为 Gerber 与 NC Drill 导出原点不同（DRC 查不出）",
                                           "统一 Gerber 与 NC Drill 输出原点（同选绝对零点或同一参考原点）后重导出"))
                    else:
                        # 测缩放系数（单位/坐标格式不一致）
                        found_scale = None
                        for s in (0.1, 10.0, 25.4, 1.0 / 25.4):
                            sc = [(x * s, y * s) for x, y in holes]
                            rs, _ = _match_rate(sc, pads, tol)
                            if rs >= 0.85:
                                found_scale = (s, rs)
                                break
                        if found_scale:
                            s, rs = found_scale
                            findings.append(_f("D-SCALE-FMT", "ERROR", "钻孔单位/坐标格式", path,
                                               f"钻孔孔距按系数 {s:.4g} 缩放后与铜层焊盘匹配率由 {r0*100:.1f}% 升至 {rs*100:.1f}%，"
                                               "疑似公英制弄反（25.4 倍）或坐标整数/小数位格式（如 2:4 与 2:5 差 10 倍）不一致",
                                               "统一公制 mm 与小数位格式，重新导出钻孔文件"))
                        else:
                            findings.append(_f("D-HOLE-PAD-MISMATCH", "WARN", "孔位与焊盘匹配", path,
                                               f"钻孔与铜层闪光焊盘直接匹配率仅 {r0*100:.1f}%，平移与常规缩放补偿均未对齐（可能为局部孔群或焊盘模型差异）",
                                               "在 CAM 中叠图确认孔位是否对准焊盘中心"))
                else:
                    unverified.append(f"钻孔与铜层焊盘直接匹配率 {r0*100:.1f}%（阈值容差 {tol} mm），未匹配部分可能为安装孔/非金属化孔，须叠图人工确认")
            else:
                unverified.append(f"孔位自动匹配需铜层闪光焊盘点 ≥10 且钻孔数 ≥10（当前焊盘闪光点 {len(pads)}、孔 {len(holes)}），未做自动对齐判定")

        unverified.extend([
            "槽孔是否已完整包含在输出层（含 SlotHoles-Plated）须人工确认；",
            "底层丝印是否被 Mirror（Gerber 统一按从顶层往下看，底层文字镜像应为反字显示而非正字）须在 CAM 中核对；",
            "内层层序与正片/负片标注、导出前是否已重铺铜（旧铺铜/旧钻孔混入）须核对工程版本；",
            "过孔开窗工艺（盖油 vs 开窗）：导出 Gerber 时过孔开窗模板默认状态常为「开窗」，工艺单写盖油而文件全开窗会导致爬锡连锡（如有 POFV 仍须阻焊覆盖，测试点须独立焊盘不复用过孔）。",
        ])
        return _wrap("gerber", findings, extra={"files": {"gerber": len(gerbers), "drill": len(drills), "other": len(others)}}, unverified=unverified)
    finally:
        if td:
            td.cleanup()


def _common_root(paths):
    return os.path.commonpath(paths)


# ---------------------------------------------------------------- bom-cpl

def _norm_col(s):
    return "".join(ch for ch in s.lower() if ch.isalnum() or "一" <= ch <= "鿿")


def _read_table(fp):
    raw = open(fp, "rb").read()
    txt = None
    for enc in ("utf-8-sig", "gbk"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if txt is None:
        raise ValueError("文件编码无法识别（非 UTF-8/GBK）: " + fp)
    dialect = csv.excel
    if txt.strip():
        try:
            dialect = csv.Sniffer().sniff(txt[:2048], delimiters=",;\t")
        except csv.Error:
            # 不规则长行（如单行 200+ 位号逗号分隔）会让 Sniffer 失败，退回表头分隔符计数
            first_line = txt.splitlines()[0]
            counts = {d: first_line.count(d) for d in (",", ";", "\t")}
            best_d = max(counts, key=counts.get)
            if counts[best_d] > 0:
                dialect = type("DelimDialect", (csv.excel,), {"delimiter": best_d})
    rows = list(csv.reader(io.StringIO(txt), dialect))
    if not rows:
        return [], []
    header = rows[0]
    return header, [r for r in rows[1:] if any(c.strip() for c in r)]


def _find_col(header, candidates):
    nh = {_norm_col(h): i for i, h in enumerate(header)}
    for c in candidates:
        nc = _norm_col(c)
        if nc in nh:
            return nh[nc], nh  # 第二个返回值供单位检查用
    # 模糊匹配（含单位括号的 X (mm) 等）
    for i, h in enumerate(header):
        nh0 = _norm_col(h)
        for c in candidates:
            nc = _norm_col(c)
            if len(nc) >= 2 and nc in nh0:
                return i, nh
            if nc in ("x", "y") and nh0.startswith(nc) and any(nh0.startswith(nc + u) for u in ("mm", "mil", "inch", "in", "cm")):
                return i, nh
    return None, {}


def _split_refs(s):
    import re as _re
    return [x.strip() for x in _re.split(r"[,;\s]+", s or "") if x.strip()]


def check_bom_cpl(bom_path, cpl_path=None):
    findings, unverified = [], []
    try:
        bhead, brows = _read_table(bom_path)
    except (ValueError, IndexError, csv.Error) as e:
        return _wrap("bom-cpl", [_f("B-FILE-ERR", "ERROR", "BOM 读取", bom_path, str(e), "确认 BOM 为 UTF-8/GBK 编码的 CSV")])

    b_ref_i, _ = _find_col(bhead, ["designator", "refdes", "ref des", "ref", "位号"])
    if b_ref_i is None:
        findings.append(_f("B-REF-COL", "ERROR", "BOM 位号列", bom_path, f"BOM 表头找不到位号列（{bhead[:12]}）", "包含 Designator/位号 列"))
        return _wrap("bom-cpl", findings)
    b_pkg_i, _ = _find_col(bhead, ["footprint", "package", "封装"])

    all_b_refs = []          # (原样位号, 行号)
    for ri, row in enumerate(brows, 2):
        if b_ref_i >= len(row):
            continue
        refs = _split_refs(row[b_ref_i])
        if len(refs) > 200:
            findings.append(_f("B-REF-OVER200", "ERROR", "每行位号上限", f"{bom_path}:{ri}",
                               f"第 {ri} 行单行位号数 {len(refs)} > 200，板厂/贴片软件可能截断",
                               "拆分为每行 ≤200 位号"))
        for r in refs:
            all_b_refs.append((r, ri))
        if b_pkg_i is not None and b_pkg_i < len(row) and not row[b_pkg_i].strip():
            findings.append(_f("B-PKG-EMPTY", "WARN", "BOM 封装字段", f"{bom_path}:{ri}",
                               f"第 {ri} 行位号 {row[b_ref_i][:30]} 封装字段为空", "补全封装字段避免错料"))

    seen_lower, exact_set = {}, set()
    for r, ri in all_b_refs:
        low = r.lower()
        if r in exact_set:
            findings.append(_f("B-REF-DUP", "ERROR", "位号重复", r, f"位号 {r} 在 BOM 多行重复出现（含第 {ri} 行），导致漏贴/错贴", "合并同型号位号或修正重复行"))
        exact_set.add(r)
        if low in seen_lower and seen_lower[low] != r:
            findings.append(_f("B-REF-CASE", "WARN", "位号大小写一致性", r,
                               f"位号 {r} 与 {seen_lower[low]} 仅大小写不同（第 {ri} 行），易致系统漏配", "统一 BOM 与原理图位号大小写"))
        seen_lower.setdefault(low, r)

    bom_set_upper = {r.upper() for r, _ in all_b_refs}
    bom_count = len(all_b_refs)
    if b_pkg_i is None:
        unverified.append("BOM 未识别到封装列，未核对封装一致性")

    if cpl_path is None:
        unverified.append("未提供 CPL 坐标文件，无法核对漏贴/错贴与 Layer/Rotation 完整性")
        return _wrap("bom-cpl", findings, extra={"bomRows": len(brows), "bomDesignators": bom_count}, unverified=unverified)

    try:
        cheader, crows = _read_table(cpl_path)
    except (ValueError, IndexError, csv.Error) as e:
        return _wrap("bom-cpl", findings + [_f("C-FILE-ERR", "ERROR", "CPL 读取", cpl_path, str(e), "确认 CPL 为 CSV")])
    c_ref_i, _ = _find_col(cheader, ["designator", "refdes", "ref des", "ref", "位号"])
    c_layer_i, _ = _find_col(cheader, ["layer", "层面", "board side", "side"])
    c_rot_i, _ = _find_col(cheader, ["rotation", "rot", "旋转角度", "旋转角", "angle"])
    c_x_i, xh = _find_col(cheader, ["posx", "mid x", "x"])
    c_y_i, yh = _find_col(cheader, ["posy", "mid y", "y"])

    if c_layer_i is None or c_rot_i is None:
        missing = [n for n, idx in (("Layer", c_layer_i), ("Rotation", c_rot_i)) if idx is None]
        findings.append(_f("C-MISSING-LAYER-ROT", "ERROR", "CPL 必要列", cpl_path,
                           f"CPL 缺少 {', '.join(missing)} 列：缺 Layer/Rotation 无法分配取件头与确认贴装方向",
                           "导出包含 Layer 与 Rotation 的标准 CPL"))
    if c_ref_i is None or c_x_i is None or c_y_i is None:
        findings.append(_f("C-REF-XY-MISSING", "ERROR", "CPL 位号与坐标列", cpl_path,
                           f"CPL 缺少必要列：位号={c_ref_i is not None}, X={c_x_i is not None}, Y={c_y_i is not None}",
                           "补齐 Designator、X、Y 坐标列"))

    # 单位检查：表头带 mil/inch 直接报错（坐标必须 mm）
    for label, idx in (("X", c_x_i), ("Y", c_y_i)):
        if idx is not None:
            hname = cheader[idx].lower()
            if "mil" in hname or "inch" in hname or "(in)" in hname:
                findings.append(_f("C-UNIT-NOT-MM", "ERROR", "CPL 坐标单位", cheader[idx],
                                   f"坐标列表头 {cheader[idx]} 非 mm 单位", "CPL 坐标单位必须统一换算为 mm"))

    c_refs = []
    xs, ys = [], []
    layer_vals = set()
    if c_ref_i is not None:
        for ri, row in enumerate(crows, 2):
            if c_ref_i >= len(row):
                continue
            r = row[c_ref_i].strip()
            if not r:
                continue
            c_refs.append(r)
            if c_x_i is not None and c_x_i < len(row) and c_y_i is not None and c_y_i < len(row):
                try:
                    xs.append(float(row[c_x_i]))
                    ys.append(float(row[c_y_i]))
                except ValueError:
                    findings.append(_f("C-XY-NAN", "ERROR", "CPL 坐标数值", f"{cpl_path}:{ri}",
                                       f"第 {ri} 行坐标非数值：({row[c_x_i]}, {row[c_y_i]})", "坐标列填纯数值 mm"))
            if c_layer_i is not None and c_layer_i < len(row):
                lv = row[c_layer_i].strip()
                layer_vals.add(lv)
                lv_low = lv.lower()
                if not (lv_low in ("t", "top", "toplayer", "top layer", "b", "bottom", "bottomlayer", "bottom layer", "顶层", "底层", "1", "2")):
                    findings.append(_f("C-LAYER-VALUE", "ERROR", "CPL 层别取值", f"{cpl_path}:{ri}",
                                       f"未知 Layer 值：{lv!r}", "Layer 归一使用 Top/Bottom（或 T/B）"))
            if c_rot_i is not None and c_rot_i < len(row):
                rv = row[c_rot_i].strip()
                try:
                    float(rv)
                except ValueError:
                    findings.append(_f("C-ROT-NAN", "ERROR", "CPL Rotation 数值", f"{cpl_path}:{ri}",
                                       f"第 {ri} 行 Rotation={rv!r} 非数值", "Rotation 填角度数值"))

    if xs and len(xs) >= 5 and max(abs(x) for x in xs) < 1.0 and max(abs(y) for y in ys) < 1.0:
        findings.append(_f("C-UNIT-SUSPECT", "WARN", "CPL 坐标单位粗检", cpl_path,
                           f"所有坐标绝对值均 <1.0（max|X|={max(abs(x) for x in xs):.4f}），请确认单位是 mm 而非 inch",
                           "核对导出单位设置，坐标必须为 mm"))

    c_set_upper = {r.upper() for r in c_refs}
    bom_exact_set = {r for r, _ in all_b_refs}
    case_mismatch = sorted(u for u in (bom_set_upper & c_set_upper)
                           if {r for r in bom_exact_set if r.upper() == u}
                           != {r for r in c_refs if r.upper() == u})
    if case_mismatch:
        findings.append(_f("B-REF-CASE", "WARN", "BOM/CPL 位号大小写差异", cpl_path,
                           f"BOM 与 CPL 存在仅大小写不同的同名位号（忽略大小写匹配、精确字符串不等）：{', '.join(case_mismatch[:20])}；大小写敏感的贴片系统会拆成漏贴+多贴两条",
                           "统一 BOM 与 CPL 的位号大小写"))
    only_bom = sorted(bom_set_upper - c_set_upper)
    only_cpl = sorted(c_set_upper - bom_set_upper)
    if only_bom:
        findings.append(_f("C-BOM-NOT-IN-CPL", "ERROR", "BOM/CPL 对账（漏贴）", cpl_path,
                           f"BOM 中有 {len(only_bom)} 个位号不在 CPL 中：{', '.join(only_bom[:20])}{'...' if len(only_bom) > 20 else ''}",
                           "核对是否漏导贴片坐标或该位号被设为不贴装（DNP）"))
    if only_cpl:
        findings.append(_f("C-CPL-NOT-IN-BOM", "ERROR", "BOM/CPL 对账（多贴/错贴）", bom_path,
                           f"CPL 中有 {len(only_cpl)} 个位号不在 BOM 中：{', '.join(only_cpl[:20])}{'...' if len(only_cpl) > 20 else ''}",
                           "核对 BOM 版本与 CPL 版本是否同一次导出"))

    unverified.extend([
        "方向三约定（原点、视角、旋转角基准）必须写进交付说明：贴片机读的是封装原点不是外形中心，改库后旧坐标文件不能沿用；",
        "方向核对最低成本动作：把 CPL 叠到丝印层，顶面位号可读且方向与丝印一致，切到底视图仍应正读；整体平移=原点差，左右对称=镜像差，固定 90/180°=角度基准差；",
        "Rotation 角度与元件实际极性/1脚 的对应关系须首件 AOI 核对（如 0402 平均偏 3.2° 可致 AOI 78% 超差、QFN 0.4mm pitch >0.8° 虚焊率显著上升）；",
        "Excel 导入系统常只读第一个工作表、前 12 列：CSV 转换时确认位号/坐标列在前 12 列且只有一个有效工作表。",
    ])
    return _wrap("bom-cpl", findings, extra={
        "bomDesignators": bom_count, "cplDesignators": len(c_refs),
        "bomOnlyCount": len(only_bom), "cplOnlyCount": len(only_cpl),
        "layerValuesSeen": sorted(layer_vals),
    }, unverified=unverified)


# ---------------------------------------------------------------- stencil

def calc_area_ratio(l, w, t):
    if l <= 0 or w <= 0 or t <= 0:
        raise ValueError("焊盘长宽与钢网厚度必须为正数")
    return (l * w) / (2.0 * (l + w) * t)


def calc_coverage(opening_area, pad_area):
    if pad_area <= 0 or opening_area <= 0:
        raise ValueError("开口面积与焊盘面积必须为正数")
    return opening_area / pad_area


def check_stencil(mode, pad_l=None, pad_w=None, stencil_t=None, copper_w=None, copper_h=None,
                  aperture_area=None, new_copper_w=None, new_copper_h=None, target_coverage=None,
                  stencil_source="paste"):
    findings, unverified = [], []
    if stencil_source.lower() not in ("paste", "锡膏层"):
        findings.append(_f("S-FROM-MASK", "ERROR", "钢网开口来源层", stencil_source,
                           f"钢网开口取自 {stencil_source!r}：开口必须取自锡膏层（paste）而非阻焊层（mask），且密脚焊盘开口要收缩",
                           "从锡膏层/paste 层生成钢网开口"))
    try:
        if mode == "area-ratio":
            ar = calc_area_ratio(float(pad_l), float(pad_w), float(stencil_t))
            ok = ar >= 0.66
            if not ok:
                findings.append(_f("S-AREA-RATIO-LOW", "WARN", "IPC-7525 面积比", "stencil",
                                   f"开口面积比 Area Ratio = {ar:.3f} < 0.66（焊盘 {pad_l}×{pad_w} mm，钢网厚 {stencil_t} mm），脱模稳定性明显变差",
                                   "增大开口尺寸（减量外扩或调整长宽比）、减薄钢网或做激光电抛光钢网"))
            return _wrap("stencil", findings, extra={
                "metric": "IPC-7525 area ratio (L*W / (2*(L+W)*t))",
                "areaRatio": round(ar, 4), "threshold": 0.66, "passedThreshold": ok,
            }, unverified=unverified + ["面积比达标不保证细间距短路可控：密引脚开口尺寸偏差 >10% 时短路风险大幅上升，须同时核对钢网加工公差"])
        elif mode == "coverage":
            pw, ph = float(copper_w), float(copper_h)
            pa = pw * ph
            cov = calc_coverage(float(aperture_area), pa)
            extra = {"padAreaMm2": round(pa, 4), "apertureAreaMm2": float(aperture_area), "coveragePct": round(cov * 100, 2)}
            if new_copper_w is not None and new_copper_h is not None:
                npw, nph = float(new_copper_w), float(new_copper_h)
                npa = npw * nph
                ncov = calc_coverage(float(aperture_area), npa)
                extra.update({"newPadAreaMm2": round(npa, 4), "newCoveragePct": round(ncov * 100, 2)})
                drop_pp = (cov - ncov) * 100
                if drop_pp > 3.0:
                    target = float(target_coverage) if target_coverage is not None else cov
                    need_area = target * npa
                    extra["restoredApertureAreaMm2"] = round(need_area, 4)
                    findings.append(_f("S-PAD-GROW-APERTURE-STALE", "ERROR", "铜盘变更重算钢网开口", "stencil",
                                       f"焊盘铜盘由 {pw}×{ph} mm 改为 {npw}×{nph} mm，而开口总面积未变（{aperture_area} mm²），"
                                       f"焊盘开口覆盖率由 {cov*100:.2f}% 跌至 {ncov*100:.2f}%（下降 {drop_pp:.2f} 个百分点）",
                                       f"重算钢网开口总面积至约 {need_area:.4f} mm²（恢复原 {target*100:.2f}% 覆盖率），并与原厂确认焊盘外扩后的开孔图形"))
            return _wrap("stencil", findings, extra=extra, unverified=unverified + ["开口面积与开孔图形（九宫格/阶梯/收缩比例）须与原厂图纸核对；本工具只做面积算术"])
    except (TypeError, ValueError) as e:
        return _wrap("stencil", [_f("S-PARAM-ERR", "ERROR", "参数错误", "stencil", str(e), "检查数值参数为正数且齐全")])
    return _wrap("stencil", [_f("S-MODE-ERR", "ERROR", "mode 参数", mode, "mode 必须为 area-ratio 或 coverage", "--mode area-ratio 或 --mode coverage")])


# ---------------------------------------------------------------- panel

PANEL_DEFAULTS = {
    "railWidthMm": 5.0, "needRail": True, "railPosition": "long_edges",
    "railWidthOfMachineMm": 460.0, "boardLengthMm": 100.0, "boardWidthMm": 100.0,
    "vcutEdgeDistMm": 1.0, "cncEdgeDistMm": 1.0, "innerSlotTraceDistMm": 1.0,
    "cutterDiaMm": 0.8, "minGrooveMm": 2.0, "panelGapMm": 1.0,
    "hasCastellated": False, "vcutAtCastellated": False, "hasProtrudingParts": False,
}


def check_panel(spec: dict):
    findings, unverified = [], []
    missing_keys = [k for k in ("railWidthMm", "vcutEdgeDistMm", "cncEdgeDistMm", "minGrooveMm", "panelGapMm") if k not in spec]
    for k in missing_keys:
        unverified.append(f"拼板参数缺 {k}，该项未判定")

    def g(k):
        return float(spec.get(k, PANEL_DEFAULTS[k]))

    need_rail = bool(spec.get("needRail", True))
    rw = g("railWidthMm")
    if need_rail and 0 < rw < 5.0:
        findings.append(_f("P-RAIL-WIDTH", "WARN", "工艺边宽度", "railWidthMm",
                           f"工艺边宽 {rw} mm < 5 mm；无 5 mm 工艺边时板厂常自行添加且不通知客户",
                           "工艺边宽度按 ≥5 mm 设计并在拼板图上明示"))
    if need_rail and rw <= 0:
        findings.append(_f("P-RAIL-MISSING", "WARN", "工艺边配置", "railWidthMm",
                           "声明需要工艺边但宽度为 0，Mark 点与定位孔可能无处布置", "补 ≥5 mm 工艺边及 Mark/定位孔"))
    if g("vcutEdgeDistMm") < 0.4:
        findings.append(_f("P-VCUT-EDGE", "ERROR", "V-CUT 离板边距离", "vcutEdgeDistMm",
                           f"V-CUT 离板边 {g('vcutEdgeDistMm')} mm < 0.4 mm", "V-CUT 离板边保持 ≥0.4 mm"))
    if g("cncEdgeDistMm") < 0.3:
        findings.append(_f("P-CNC-EDGE", "ERROR", "CNC 锣边距离", "cncEdgeDistMm",
                           f"CNC 锣边距 {g('cncEdgeDistMm')} mm < 0.3 mm", "CNC 锣边距离保持 ≥0.3 mm"))
    if g("innerSlotTraceDistMm") < 0.3:
        findings.append(_f("P-SLOT-TRACE", "WARN", "内槽离走线距离", "innerSlotTraceDistMm",
                           f"内槽离走线 {g('innerSlotTraceDistMm')} mm < 0.3 mm", "内槽边缘离走线保持 ≥0.3 mm"))
    cut_d = g("cutterDiaMm")
    if g("minGrooveMm") < max(0.8, cut_d):
        findings.append(_f("P-GROOVE-CUTTER", "ERROR", "非直角凹槽可铣性", "minGrooveMm",
                           f"非直角外形凹槽宽 {g('minGrooveMm')} mm 小于铣刀直径（max(0.8, {cut_d}) mm），铣刀进不去、铣不出来",
                           "加大凹槽内圆角/宽度至 ≥ 铣刀直径，或改为 V-CUT/分板后二次加工"))
    if bool(spec.get("hasCastellated", False)) and bool(spec.get("vcutAtCastellated", False)):
        findings.append(_f("P-VCUT-CASTELLATED", "ERROR", "半孔处禁 V-CUT", "vcutAtCastellated",
                           "半孔（邮票孔/半镀孔）位置安排了 V-CUT，分板会破坏半孔结构", "半孔位置改用铣板分板"))
    if 0 < g("panelGapMm") < 0.8:
        findings.append(_f("P-PANEL-GAP", "WARN", "拼板间距", "panelGapMm",
                           f"拼板间距 {g('panelGapMm')} mm < 0.8 mm，连接强度与拼板方式不明确，易掰板伤板",
                           "明确采用邮票孔连接并保证连接桥强度与间距"))
    bl = g("boardLengthMm")
    rw_machine = g("railWidthOfMachineMm")
    if bl > rw_machine and str(spec.get("railPosition", "long_edges")).lower() in ("short_ends", "short", "ends", "两头", "短边"):
        findings.append(_f("P-LONG-BOARD-TRACK-DROP", "ERROR", "长板工艺边方向", "railPosition",
                           f"拼板长 {bl} mm 已超过贴片机轨道参考宽 {rw_machine} mm，工艺边若加在两端短边会导致贴片机轨道下沉/进板异常",
                           "工艺边改加在长边方向，或与客户板厂确认设备进板尺寸"))
    if bool(spec.get("hasProtrudingParts", False)):
        unverified.append("存在超出板外器件/连接器：须核对拼板间距是否互相阻挡、工艺边是否妨碍装配（如 USB 外壳插不进）及金手指倒扣朝向")
    unverified.extend(["L 形板 V-CUT 是否贯穿到板外、四周突出器件导致拼板失稳、Mark 点与定位孔齐全性须拼板图人工确认"])
    return _wrap("panel", findings, unverified=unverified)


# ---------------------------------------------------------------- selftest

def run_offline_selftest() -> int:
    import tempfile
    checks = 0
    with tempfile.TemporaryDirectory(prefix="hdk_dfm_selftest_") as td:
        # 造 12 个焊盘 + 12 个钻孔（原点一致）
        pts = [(10.0 + (i % 4) * 5.0, 10.0 + (i // 4) * 5.0) for i in range(12)]
        def write_gerber_set(sub, shift=(0.0, 0.0)):
            d = os.path.join(td, sub)
            os.makedirs(d)
            def mm(v): return str(int(round(v * 10000)))
            gtl = "%FSLAX24Y24*%MOMM*%\nADD10C,1.0*%\nD10*\n" + "".join(f"X{mm(x)}Y{mm(y)}D03*\n" for x, y in pts) + "M02*\n"
            gko = "%FSLAX24Y24*%MOMM*%\nG01*\nX0Y0D02*\nX300000Y0D01*\nX300000Y300000D01*\nX0Y300000D01*\nX0Y0D01*\nM02*\n"
            open(os.path.join(d, "board-F_Cu.gtl"), "w").write(gtl)
            open(os.path.join(d, "board-Edge_Cuts.gko"), "w").write(gko)
            drl = "M48\nMETRIC,TZ,00.000\nT1C0.300\n%\nT1\n" + "".join(f"X{x+shift[0]:.3f}Y{y+shift[1]:.3f}\n" for x, y in pts) + "M30\n"
            open(os.path.join(d, "board-PTH.drl"), "w").write(drl)
            return d
        # 1. 干净组无 ERROR（mechanical 单独存在不算并存）
        r1 = check_gerber_dir(write_gerber_set("ok"))
        assert r1["summary"]["errors"] == 0, r1
        checks += 1
        # 2. 平移 6 mm 抓原点偏移
        r2 = check_gerber_dir(write_gerber_set("shift", (6.0, -4.0)))
        assert any(x["id"] == "D-ORIGIN-SHIFT" for x in r2["findings"]), r2
        checks += 1
        # 3. 钢网 3.8→4.2 案例：7.6176/3.8²=52.75%，4.2² 后 43.18%，需约 9.3025 mm² 恢复
        rs = check_stencil("coverage", copper_w=3.8, copper_h=3.8, aperture_area=7.6176, new_copper_w=4.2, new_copper_h=4.2)
        assert rs["verdict"] == "issues_found" and abs(rs["coveragePct"] - 52.75) < 0.01 and abs(rs["newCoveragePct"] - 43.19) < 0.02, rs
        need = rs.get("restoredApertureAreaMm2", 0.0)
        assert abs(need - (7.6176 / 14.44) * 17.64) < 1e-3 and abs(need - 9.3051) < 1e-3, need
        checks += 1
        # 4. BOM/CPL 缺 Rotation 报错
        bp = os.path.join(td, "bom.csv")
        cp = os.path.join(td, "cpl.csv")
        open(bp, "w").write("Designator,Footprint\nR1,R0603\nR2,R0603\n")
        open(cp, "w").write("Designator,PosX,PosY,Layer\nR1,10.0,10.0,Top\n")
        rc = check_bom_cpl(bp, cp)
        assert any(x["id"] == "C-MISSING-LAYER-ROT" for x in rc["findings"]), rc
        checks += 1
        # 5. 拼板：半孔 V-CUT + 480 长板两端工艺边
        rp = check_panel({"boardLengthMm": 480, "railWidthOfMachineMm": 460, "railPosition": "short_ends",
                          "hasCastellated": True, "vcutAtCastellated": True})
        ids = {x["id"] for x in rp["findings"]}
        assert "P-LONG-BOARD-TRACK-DROP" in ids and "P-VCUT-CASTELLATED" in ids, ids
        checks += 1
    print(f"selftest OK ({checks} checks passed)")
    return 0


# --- A7 非有限值纵深防御（2026-12-29，与 H1 同标准）---
# 拒裸 NaN/Infinity 常量、拦 1e999 指数溢出、结果不吐非标准 JSON；触发时退出码 2。
class _A7NonFinite(ValueError):
    """输入或结果含非有限数值。"""


def _a7_bad_const(tok):
    raise _A7NonFinite("[E_NONFINITE_INPUT] 输入 JSON 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _a7_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_a7_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_a7_nonfinite(v) for v in obj)
    return False


def _a7_ns_nonfinite(ns):
    for _k, _v in vars(ns).items():
        if isinstance(_v, float) and not math.isfinite(_v):
            return _k
    return None


def _a7_guard_input(data, label="输入"):
    if _a7_nonfinite(data):
        raise _A7NonFinite(
            "[E_NONFINITE_INPUT] %s含非有限数值（NaN/Infinity/1e999 溢出），请改为有限实数" % label)
    return data


def _a7_ns_guard(ns):
    """CLI 数值参数非有限检查；返回错误 dict 或 None。"""
    _k = _a7_ns_nonfinite(ns)
    if _k is None:
        return None
    return {"error": "[E_NONFINITE_INPUT] 参数 %s 含非有限数值（NaN/Infinity），请输入有限实数" % _k,
            "code": "E_NONFINITE_INPUT", "riskLabel": "Read-Only / Headless"}


def _a7_emit(obj, indent=2):
    """输出前扫描；含非有限数值时改吐错误 JSON 并返回 False。"""
    if _a7_nonfinite(obj):
        print(json.dumps({"error": "[E_NONFINITE_RESULT] 计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT", "riskLabel": "Read-Only / Headless"},
                         ensure_ascii=False, allow_nan=False))
        return False
    print(json.dumps(obj, ensure_ascii=False, indent=indent, allow_nan=False))
    return True


def build_parser():
    ap = argparse.ArgumentParser(description="制板文件与打样贴片交付检查（Gerber/钻孔/BOM/CPL/钢网/拼板）")
    ap.add_argument("--selftest", action="store_true", help="离线自测，通过后退出码 0")
    sub = ap.add_subparsers(dest="cmd")

    g = sub.add_parser("gerber", help="Gerber/钻孔包一致性检查（目录或 zip）")
    g.add_argument("input", help="Gerber 目录或 zip 路径")
    g.add_argument("--order-layers", type=int, default=None, help="下单层数（如 4），用于铜层数对账")
    g.add_argument("--origin-tol-mm", type=float, default=0.15, help="孔位与焊盘中心匹配容差 mm（默认 0.15）")

    b = sub.add_parser("bom-cpl", help="BOM 与 CPL 一致性与贴片字段检查")
    b.add_argument("bom", help="BOM CSV 路径")
    b.add_argument("--cpl", default=None, help="CPL 坐标 CSV 路径（不给则只查 BOM）")

    s = sub.add_parser("stencil", help="钢网开口面积比 / 覆盖率计算与校核")
    s.add_argument("--mode", choices=["area-ratio", "coverage"], default="coverage", help="计算模式")
    s.add_argument("--pad-l", type=float, default=None, help="area-ratio 模式：焊盘长 mm")
    s.add_argument("--pad-w", type=float, default=None, help="area-ratio 模式：焊盘宽 mm")
    s.add_argument("--stencil-t", type=float, default=None, help="area-ratio 模式：钢网厚度 mm")
    s.add_argument("--copper-w", type=float, default=None, help="coverage 模式：原焊盘宽 mm")
    s.add_argument("--copper-h", type=float, default=None, help="coverage 模式：原焊盘高 mm")
    s.add_argument("--aperture-area", type=float, default=None, help="coverage 模式：开口总面积 mm²")
    s.add_argument("--new-copper-w", type=float, default=None, help="coverage 模式：新焊盘宽 mm（可选，核对改盘未重算开口）")
    s.add_argument("--new-copper-h", type=float, default=None, help="coverage 模式：新焊盘高 mm")
    s.add_argument("--target-coverage", type=float, default=None, help="目标覆盖率（小数，默认保持原覆盖率）")
    s.add_argument("--stencil-source", default="paste", help="开口来源层（必须为 paste 锡膏层）")

    p = sub.add_parser("panel", help="拼板与工艺边尺寸核对")
    p.add_argument("spec", help="拼板参数 JSON 文件路径")

    ap.add_argument("--strict", action="store_true", help="严格模式：WARN 也使退出码为 1（可放在子命令前后）")
    return ap


def main(argv=None):
    # --strict 兼容放在子命令前后
    argv_list = list(sys.argv[1:] if argv is None else argv)
    strict = "--strict" in argv_list
    if strict:
        argv_list.remove("--strict")
    try:
        args = build_parser().parse_args(argv_list)
    except SystemExit as e:
        return int(e.code or 0)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2
    if args.selftest:
        return run_offline_selftest()
    if args.cmd == "gerber":
        out = check_gerber_dir(args.input, args.order_layers, args.origin_tol_mm)
    elif args.cmd == "bom-cpl":
        if not os.path.isfile(args.bom):
            out = _wrap("bom-cpl", [_f("B-FILE-ERR", "ERROR", "BOM 存在性", args.bom, "文件不存在", "核对路径")])
        else:
            out = check_bom_cpl(args.bom, args.cpl)
    elif args.cmd == "stencil":
        out = check_stencil(args.mode, args.pad_l, args.pad_w, args.stencil_t, args.copper_w, args.copper_h,
                            args.aperture_area, args.new_copper_w, args.new_copper_h, args.target_coverage, args.stencil_source)
    elif args.cmd == "panel":
        try:
            spec = json.load(io.open(args.spec, encoding="utf-8-sig"), parse_constant=_a7_bad_const)
            _a7_guard_input(spec, "拼板参数 JSON ")
            out = check_panel(spec)
        except _A7NonFinite as e:
            print(json.dumps({"error": str(e), "code": "E_NONFINITE_INPUT",
                              "riskLabel": "Read-Only / Headless"}, ensure_ascii=False, allow_nan=False))
            return 2
        except Exception as e:
            out = _wrap("panel", [_f("P-SPEC-ERR", "ERROR", "拼板参数文件", args.spec, str(e), "检查 JSON 语法与路径")])
    else:
        build_parser().print_help()
        return 2
    out["strict"] = strict
    if not _a7_emit(out):
        return 2
    if out["summary"]["errors"] > 0:
        return 1
    if strict and out["summary"]["warnings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
