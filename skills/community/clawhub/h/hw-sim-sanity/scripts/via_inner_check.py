#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""过孔内层接入专项核查（纯标准库离线）——只查「设计明确期望连接的内层」，绝不把跨层不连误判成开路。

背景教训（总纲 E2 实测）：既有测试 28/28 全过却漏判「过孔内层接入」；事后粗暴补规则把内层跨层未连全判断开，
导致两版板 10/14、9/14 出现误判断开——原因是高速/信号过孔穿过无关内层平面或做非功能内层焊盘移除（NFP）本是正常设计。
本脚本要求输入显式声明 expectedInnerLayers（期望接入内层）与 connectedInnerLayers（独立几何/网表证据读出的实际内层连接），
只判期望未兑现/超出孔桶跨度/网络冲突，非期望内层未连接明确归为正常事实不误报。
"""
from __future__ import annotations

import argparse
import io
import json
import sys

LIMITS = [
    "本脚本只消费调用方提供的内层连接事实字段（connectedInnerLayers / innerEvidenceSource），不直接解析 Gerber 铜皮多边形；输入事实错误会传导到输出。",
    "未给 innerEvidenceSource 的过孔标记 UNVERIFIED（A5 读不到/无独立证据来源不宣称已验证），不会用 DRC 0 违规替代内层连接证据。",
    "跨层经过但不在 expectedInnerLayers 的内层不判开路（吸收非功能焊盘移除被误判 10/14 的实测教训）；connected 但未声明期望的内层仅在存在网络冲突时判 ERROR。",
]


def _wrap(errors, warnings, unverified, extra):
    return {
        "command": "via-inner-check",
        "summary": {"errors": len(errors), "warnings": len(warnings), "unverifiedItems": len(unverified)},
        "verdict": "issues_found" if errors else ("unverified_or_warn_only" if (warnings or unverified) else "checked_no_issues"),
        "errors": errors, "warnings": warnings, "unverified": unverified,
        "limitations": list(LIMITS),
        "riskLabel": "Read-Only / Headless",
        **(extra or {}),
    }


def check_vias(spec: dict, strict: bool = False) -> dict:
    errors, warnings, unverified = [], [], []
    stackup = spec.get("stackup")
    vias = spec.get("vias")
    if not isinstance(stackup, list) or len(stackup) < 2 or not isinstance(vias, list) or not vias:
        errors.append({"code": "VIA-INPUT-INVALID", "detail": "spec 须含非空 stackup（≥2 层）与 vias 数组"})
        return _wrap(errors, warnings, unverified)

    layer_idx = {}
    layer_net = {}
    for i, l in enumerate(stackup):
        if not isinstance(l, dict) or not str(l.get("name") or "").strip():
            errors.append({"code": "VIA-STACKUP-INVALID", "detail": f"stackup[{i}] 缺层名 name"})
            continue
        layer_idx[l["name"]] = i
        layer_net[l["name"]] = l.get("net")

    ok_expected_count = 0
    non_expected_unconnected_ok = 0
    for i, v in enumerate(vias):
        vid = str(v.get("id") or f"vias[{i}]")
        s_l, e_l = v.get("startLayer"), v.get("endLayer")
        if s_l not in layer_idx or e_l not in layer_idx or layer_idx[s_l] > layer_idx[e_l]:
            errors.append({"code": "VIA-SPAN-INVALID", "detail": f"{vid}: startLayer/endLayer 不在 stackup 中层序倒置（{s_l}→{e_l}）"})
            continue
        i_s, i_e = layer_idx[s_l], layer_idx[e_l]
        exp = v.get("expectedInnerLayers")
        conn = v.get("connectedInnerLayers")
        if not isinstance(exp, list) or not isinstance(conn, list):
            unverified.append(f"{vid}: 缺 expectedInnerLayers 或 connectedInnerLayers 数组，内层连接未判定")
            continue
        exp_set, conn_set = set(exp), set(conn)
        for L in sorted(exp_set | conn_set):
            if L not in layer_idx:
                errors.append({"code": "VIA-LAYER-UNKNOWN", "detail": f"{vid}: 引用了 stackup 不存在的内层 {L}"})
        ev_src = str(v.get("innerEvidenceSource") or "").strip()
        if not ev_src:
            unverified.append(f"{vid}: 未提供 innerEvidenceSource（内层连接证据来源，如 Gerber 内层铺铜连接回读），本次不作已验证通过")

        for L in sorted(exp_set):
            if L not in layer_idx:
                continue
            idx = layer_idx[L]
            if idx < i_s or idx > i_e:
                errors.append({"code": "VIA-EXPECTED-OUTSIDE-BARREL-SPAN",
                               "detail": f"{vid}({v.get('net')}): 期望接入内层 {L}，但孔桶跨度 {s_l}(idx {i_s})→{e_l}(idx {i_e}) 不覆盖该层，物理上不可能连接"})
                continue
            if L not in conn_set:
                errors.append({"code": "VIA-INNER-INTENDED-CONNECTION-MISSING",
                               "detail": f"{vid}({v.get('net')}): 期望接入内层 {L}（在孔桶跨度内），但独立连接事实未报告连接——疑似内层未接入",
                               "evidenceSource": ev_src or None})
            else:
                ok_expected_count += 1
                # net consistency check on connected inner layer: if layer has declared net and differs from via net -> potential short
                lnet = layer_net.get(L)
                vnet = v.get("net")
                if lnet and vnet and str(lnet) != str(vnet):
                    errors.append({"code": "VIA-INNER-NET-MISMATCH",
                                   "detail": f"{vid}: 声称已连接内层 {L}（stackup 标注该层网络 {lnet}），但过孔网络为 {vnet}——疑似跨网短接或层定义错误"})

        # 非期望层：只有「报了连接但连接到了别的网络平面」才有网络冲突风险；未连接的跨层过孔一律不误判开路
        for L in sorted(conn_set - exp_set):
            if L not in layer_idx:
                continue
            idx = layer_idx[L]
            if idx < i_s or idx > i_e:
                warnings.append({"code": "VIA-CONN-OUTSIDE-SPAN-REPORTED",
                                 "detail": f"{vid}: 报告在孔桶跨度外连接了 {L}，输入连接事实自相矛盾"})
            else:
                lnet = layer_net.get(L)
                vnet = v.get("net")
                if lnet and vnet and str(lnet) != str(vnet):
                    errors.append({"code": "VIA-UNEXPECTED-NET-CONNECTION",
                                   "detail": f"{vid}(net={vnet}): 报告连接了未声明期望的内层 {L}（该层网络 {lnet}）——跨网连接短路疑点"})
                else:
                    warnings.append({"code": "VIA-EXTRA-INNER-CONNECTION",
                                     "detail": f"{vid}: 连接了未列入 expectedInnerLayers 的内层 {L}（同网或层未标 net），请确认是否为设计允许的连接"})

    return _wrap(errors, warnings, unverified, {
        "verifiedExpectedConnectionCount": ok_expected_count,
        "strict": strict,
        "note": "非期望内层未连接不计入错误（防把非功能内层焊盘移除误判为开路）；只有未声明期望却报告已连接时给 VIA-EXTRA-INNER-CONNECTION 提示。",
    })


def main(argv=None):
    ap = argparse.ArgumentParser(description="过孔内层期望接入专项核查（只查期望连接，不误判跨层不连）")
    ap.add_argument("--spec", help="过孔内层连接 JSON")
    ap.add_argument("--out", default=None, help="可选：输出 JSON 文件（写后回读核对）")
    ap.add_argument("--strict", action="store_true", help="WARN 也返回退出码 1（non-fatal unverified 仍为 0）")
    ap.add_argument("--selftest", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    if args.selftest:
        r = check_vias({"stackup": [{"name": "L1"}, {"name": "L2", "net": "GND"}, {"name": "L4"}],
                        "vias": [{"id": "V1", "net": "SIG", "startLayer": "L1", "endLayer": "L4",
                                  "expectedInnerLayers": [], "connectedInnerLayers": []}]})
        assert r["summary"]["errors"] == 0
        print("selftest OK (via_inner_check)")
        return 0
    if not args.spec:
        ap.print_help()
        return 2
    try:
        spec = json.load(io.open(args.spec, encoding="utf-8-sig"))
        out = check_vias(spec, strict=args.strict)
        if args.out:
            io.open(args.out, "w", encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
            rb = json.load(io.open(args.out, encoding="utf-8"))
            assert rb["summary"]["errors"] == out["summary"]["errors"], "A1 回读 errors 不一致"
            out["writtenFile"] = args.out
            out["readBackVerified"] = True
            out["riskLabel"] = "Local-File-Write"
        print(json.dumps(out, ensure_ascii=False, indent=2))
        if out["summary"]["errors"] or (args.strict and out["summary"]["warnings"]):
            return 1
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e), "riskLabel": "Read-Only / Headless"}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
