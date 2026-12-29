#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阻抗交付四件套核对与四行 Fab Readme 生成器（纯标准库离线）。

四件套判据（来源：总纲 P0-2 A11）：
  1. Dk 实测值 + 材料 TDS 编号；
  2. PP 半固化片厚度按公差下限（nominal - tolerance）；
  3. 铜厚按蚀刻后目标值（etched copper，非毛铜箔标称）；
  4. 阻抗 coupon 依 IPC-TM-650 2.5.5.7，且 coupon 距板边 >= 15 mm。
输出四行 Readme 文本与缺口清单，只标疑点不替板厂出叠层阻抗计算结果。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys

COUPON_MIN_EDGE_MM = 15.0
STD_REF = "IPC-TM-650 2.5.5.7"
LIMITS = [
    "本工具只核对四件套资料是否齐整并生成四行 Readme 文本，不做叠层场求解或计算实际阻抗线宽；阻抗仿真须由板厂按板材实测参数完成。",
    "IPC-TM-650 2.5.5.7 条款适用性以最新正式标准文本为准，本工具仅写入引用编号不复制受版权保护的标准原文。",
]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def build_impedance_readme(spec: dict) -> dict:
    findings = []
    unverified = []

    def err(fid, detail):
        findings.append({"id": fid, "severity": "ERROR", "detail": detail})

    imps = spec.get("impedances")
    if not isinstance(imps, list) or not imps:
        err("IMP-REQ-MISSING", "spec.impedances 必须是非空数组（每项含 kind/ohms/tolPct/layer）")
        imp_text = "(缺少阻抗目标)"
    else:
        parts = []
        for idx, im in enumerate(imps):
            if not isinstance(im, dict) or not _num(im.get("ohms")) or im.get("ohms") <= 0 or not im.get("layer"):
                err("IMP-REQ-INVALID", f"impedances[{idx}] 缺有效 layer 或正数 ohms")
                continue
            kind = im.get("kind", "single")
            tol = im.get("tolPct", 10)
            tol_txt = f"±{tol}%" if _num(tol) else "公差未填"
            gap_txt = f"，线距 {im['spacingMm']} mm" if im.get("spacingMm") is not None else ""
            parts.append(f"{kind} {im['ohms']}Ω {tol_txt}（{im['layer']} 层，线宽 {im.get('widthMm', '待板厂反算')} mm{gap_txt}）")
        imp_text = "；".join(parts) if parts else "(无有效阻抗项)"

    mat = spec.get("material") or {}
    dk = mat.get("dkMeasured")
    tds = str(mat.get("tdsNumber") or "").strip()
    if not _num(dk) or dk <= 0:
        err("IMP-DK-MISSING", "缺 material.dkMeasured（材料 Dk 实测值）——只写材料牌号典型 Dk 不够")
    if not tds:
        err("IMP-TDS-MISSING", "缺 material.tdsNumber（板材 TDS 技术数据表编号）")
    dk_text = f"Dk 实测值 {dk}（TDS 编号 {tds or '缺失'}）"

    pp = spec.get("prepreg") or {}
    pp_nom, pp_tol = pp.get("nominalMm"), pp.get("toleranceMm")
    pp_low = None
    if not _num(pp_nom) or pp_nom <= 0 or not _num(pp_tol) or pp_tol < 0 or (isinstance(pp_nom, (int, float)) and isinstance(pp_tol, (int, float)) and pp_nom - pp_tol <= 0):
        err("IMP-PP-TOL-MISSING", "缺有效 prepreg.nominalMm / toleranceMm（或公差下限非正）——无法给出 PP 厚度公差下限")
        pp_text = "PP 公差下限缺失"
    else:
        pp_low = round(pp_nom - pp_tol, 4)
        pp_text = f"PP 厚度按公差下限 {pp_low} mm（标称 {pp_nom} mm，公差 ±{pp_tol} mm）"

    cu = spec.get("copper") or {}
    cu_etch = cu.get("etchedTargetMm")
    if not _num(cu_etch) or cu_etch <= 0:
        err("IMP-CU-ETCH-MISSING", "缺 copper.etchedTargetMm（蚀刻后目标铜厚 mm）——不能用毛铜箔标称厚度冒充")
        cu_text = "蚀刻后目标铜厚缺失"
    else:
        cu_text = f"铜厚按蚀刻后目标值 {cu_etch} mm"

    cdist = spec.get("couponDistanceMm")
    if not _num(cdist):
        err("IMP-COUPON-DIST-MISSING", "缺 couponDistanceMm（阻抗 coupon 距板边距离 mm）")
        coupon_pos = "距板边距离未填"
    elif cdist < COUPON_MIN_EDGE_MM:
        err("IMP-COUPON-DISTANCE", f"coupon 距板边 {cdist} mm 小于 {COUPON_MIN_EDGE_MM} mm 下限")
        coupon_pos = f"coupon 距板边 {cdist} mm（<15 mm 不合规）"
    else:
        coupon_pos = f"coupon 距板边 {cdist} mm（≥{COUPON_MIN_EDGE_MM:g} mm）"

    req_report = spec.get("couponReportRequired", True)
    l1 = f"1. 阻抗目标：{imp_text}（控制方式按板厂叠层阻抗计算回传确认）。"
    l2 = f"2. 介质参数：{dk_text}；{pp_text}。"
    l3 = f"3. 铜厚基准：{cu_text}。"
    l4 = f"4. 测试 coupon：按 {STD_REF} 制作，{coupon_pos}；{'须随板附 coupon 实测报告。' if req_report else '（未勾选强制随附报告——须人工确认是否允许）。'}"
    if not req_report:
        unverified.append("spec.couponReportRequired=False：未强制要求随附 coupon 实测报告，客户/质量方须确认是否接受。")
    unverified.extend([
        "四件套资料齐整不等于板厂阻抗仿真合格；线宽/间距须由板厂按 Dk 实测与 PP 下限做场求解回传。",
    ])
    errs = sum(1 for f in findings if f["severity"] == "ERROR")
    return {
        "passedParameterCheck": errs == 0,
        "summary": {"errors": errs, "warnings": 0},
        "ppLowerBoundMm": pp_low,
        "impedanceLines": [l1, l2, l3, l4],
        "readmeText": "\n".join([l1, l2, l3, l4]),
        "findings": findings,
        "unverified": unverified,
        "limitations": list(LIMITS),
        "riskLabel": "Read-Only / Headless",
    }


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


def main(argv=None):
    ap = argparse.ArgumentParser(description="阻抗四件套核对与四行 Readme 生成")
    ap.add_argument("--spec", help="阻抗参数 JSON 路径")
    ap.add_argument("--out", default=None, help="可选：把 readmeText 写入文本文件（写后自动回读核对 4 行）")
    ap.add_argument("--selftest", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2
    if args.selftest:
        r = build_impedance_readme({"impedances": [{"ohms": 50, "layer": "L1"}], "material": {"dkMeasured": 4.2, "tdsNumber": "T1"},
                                    "prepreg": {"nominalMm": 0.2, "toleranceMm": 0.02},
                                    "copper": {"etchedTargetMm": 0.03}, "couponDistanceMm": 15})
        assert r["passedParameterCheck"] and abs(r["ppLowerBoundMm"] - 0.18) < 1e-9 and len(r["impedanceLines"]) == 4
        print("selftest OK")
        return 0
    if not args.spec:
        ap.print_help()
        return 2
    try:
        spec = json.load(io.open(args.spec, encoding="utf-8-sig"), parse_constant=_a7_bad_const)
        _a7_guard_input(spec, "阻抗参数 JSON ")
        out = build_impedance_readme(spec)
        if args.out:
            io.open(args.out, "w", encoding="utf-8", newline="\n").write(out["readmeText"] + "\n")
            rb = io.open(args.out, encoding="utf-8").read().splitlines()
            assert len(rb) == 4, f"A1 回读行数异常：{len(rb)}"
            out["writtenFile"] = args.out
            out["readBackLineCount"] = len(rb)
            out["riskLabel"] = "Local-File-Write"
        if not _a7_emit(out):
            return 2
        return 0 if out["passedParameterCheck"] else 1
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e), "riskLabel": "Read-Only / Headless"},
                         ensure_ascii=False, allow_nan=False))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
