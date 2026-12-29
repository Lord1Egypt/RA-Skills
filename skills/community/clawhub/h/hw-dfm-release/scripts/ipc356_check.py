#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IPC-D-356A 测试网表与期望引脚网表 / Gerber 铜层闪光点坐标一致性比对（纯标准库，离线只读）。

子命令：
  nets   --ipc <file.d356> --pins <expected_pins.json>   引脚网络归属与测试点坐标距离短路疑点核对
  gerber --ipc <file.d356> --gerber <dir_or_zip>         IPC 测试点是否落在 Gerber 铜层 D03 闪光点邻域内核对

IPC-D-356A 列格式依据公开规格（IPC-D-356A 80 列 ASCII）：
  列 1-3 记录码（317/327/307/017/027/367 等）；列 4-17 网络名（14 字符）；其后到 X 坐标前为参考位号/脚号与访问码；
  坐标字段形如 X+009750Y+062880（或 X 032500Y 025400），默认按 4 位小数英寸换算毫米（--units MM 或 INCH、--dec-places 可改）；
  P NNAME 记录解析短网名到长网名映射。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gerber_probe as GP  # noqa: E402

TEST_RECORD_CODES = {"317", "327", "307", "017", "027", "367", "337", "037"}

LIMITS = [
    "本工具只做坐标/网络归属一致性事实核对，不做 CAM 光栅化开短路模拟，也不替代板厂电测与 DRC 签核。",
    "Gerber 铜层闪光点不含网络名：gerber 子命令核对的是『IPC 测试点有没有落在 Gerber 闪光点邻域内』，发现越界只报 IPC 与 Gerber 不一致疑点，不断言哪一方有错（异形焊盘/原点偏移均可能）。",
    "IPC-D-356A 坐标精度、单位与小数位数依导出设置而异；未显式给 --units 时按默认 INCH 4 位小数换算并列入 unverified 提示人工核对。",
]


def _finding(fid, sev, detail, action="", target=""):
    return {"id": fid, "severity": sev, "target": target, "detail": detail, "action": action}


def parse_ipc_d356(path: str, default_units: str = "INCH", dec_places: int = 4,
                   explicit_units: bool = True) -> dict:
    raw = io.open(path, encoding="utf-8-sig", errors="replace").read()
    lines = raw.splitlines()
    aliases = {}
    headers = []
    points = []
    units = default_units
    decimals = dec_places
    unit_declared_in_file = False
    import re
    for lineno, line in enumerate(lines, 1):
        s = line.rstrip("\r\n")
        st = s.strip()
        if not st:
            continue
        if st.startswith("P ") or st.startswith("P\t"):
            headers.append(st)
            up = st.upper()
            if up.startswith("P  UNITS") or up.startswith("P UNITS") or up.startswith("P  UNITS"):
                if "MM" in up or "MILLIM" in up or "METRIC" in up:
                    units = "MM"
                    unit_declared_in_file = True
                elif "INCH" in up or "IMPERIAL" in up:
                    units = "INCH"
                    unit_declared_in_file = True
            m_nn = re.match(r"P\s+NNAME\s+(\S+)\s+(.+)$", st, re.I)
            if m_nn:
                aliases[m_nn.group(1)] = m_nn.group(2).strip()
            continue
        if st.startswith("C ") or st.startswith("C\t"):
            continue
        code = s[0:3] if len(s) >= 3 else ""
        if code not in TEST_RECORD_CODES or len(s) < 20:
            continue
        net_raw = s[3:17].strip()
        net = aliases.get(net_raw, net_raw)
        # locate X coordinate field
        mx = re.search(r"X\s*([+-]?\d+(?:\.\d+)?)", s)
        my = re.search(r"Y\s*([+-]?\d+(?:\.\d+)?)", s)
        if not mx or not my or not net_raw:
            continue
        middle = s[17:mx.start()]
        refdes, pin, drill_code = "", "", None
        if "VIA" in middle.upper():
            refdes = "VIA"
        else:
            mr = re.search(r"([A-Z]{1,4}\d+[A-Z0-9]*)", middle)
            if mr:
                refdes = mr.group(1)
                after = middle[mr.end():]
                mp = re.match(r"\s*-?\s*([A-Z0-9]+)", after)
                if mp and mp.group(1) not in ("A01",) and not mp.group(1).startswith("A") and not mp.group(1).startswith("D"):
                    pin = mp.group(1)
                elif mp and re.match(r"^\d", mp.group(1)):
                    pin = mp.group(1)
            md = re.search(r"D(\d{3,5})P", middle)
            if md:
                drill_code = "D" + md.group(1)
        def to_mm(num_s):
            num_s = num_s.replace(" ", "")
            if "." in num_s:
                val = float(num_s)
            else:
                val = int(num_s) / (10.0 ** decimals)
            return val * (25.4 if units.upper() in ("IN", "INCH") else 1.0)
        try:
            x_mm = round(to_mm(mx.group(1)), 5)
            y_mm = round(to_mm(my.group(1)), 5)
        except ValueError:
            continue
        side_m = re.search(r"A(\d{2})", middle)
        access_side = ("top" if side_m and side_m.group(1) == "01" else
                       ("bottom" if side_m and side_m.group(1) not in ("00", "01") else "both_or_other"))
        pid = f"{refdes}.{pin}" if refdes and refdes != "VIA" and pin else f"{refdes or 'PT'}@{x_mm:.3f},{y_mm:.3f}"
        points.append({
            "code": code, "line": lineno, "net": net, "netRaw": net_raw,
            "refdes": refdes, "pin": pin, "drillCode": drill_code,
            "xMm": x_mm, "yMm": y_mm, "accessSide": access_side,
        })
    scale_status = "EXPLICIT_CLI_UNITS" if explicit_units else (
        "DECLARED_IN_FILE_P_UNITS" if unit_declared_in_file else "ASSUMED_DEFAULT_CONFIRM_REQUIRED")
    unverified = []
    if scale_status == "ASSUMED_DEFAULT_CONFIRM_REQUIRED":
        unverified.append(f"未在文件 P UNITS 中识别到明确单位且未用 --units 显式指定：本次按 {units} / {decimals} 位小数换算毫米，结果须人工核对坐标尺度")
    if not points:
        unverified.append("未解析到任何 317/327 等标准测试记录：检查是否为 IPC-D-356B 复杂记录或编码格式不符")
    return {
        "units": units, "decPlaces": decimals, "unitScaleStatus": scale_status,
        "headerCount": len(headers), "pointCount": len(points), "points": points,
        "unverified": unverified, "riskLabel": "Read-Only / Headless",
    }


def _wrap(cmd, findings, extra=None, unverified=None):
    errs = sum(1 for x in findings if x["severity"] == "ERROR")
    warns = sum(1 for x in findings if x["severity"] == "WARN")
    out = {
        "command": cmd,
        "summary": {"errors": errs, "warnings": warns},
        "verdict": "issues_found" if errs else ("unverified_or_warn_only" if (warns or (unverified or [])) else "checked_no_issues"),
        "findings": findings,
        "unverified": list(unverified or []),
        "limitations": list(LIMITS),
        "riskLabel": "Read-Only / Headless",
    }
    if extra:
        out.update(extra)
    return out


def check_nets(parsed: dict, expected: dict, short_tol_mm: float = 0.05) -> dict:
    findings, unverified = [], list(parsed.get("unverified") or [])
    pts = parsed["points"]
    exp_pins = expected.get("pins")
    if not isinstance(exp_pins, dict) or not exp_pins:
        findings.append(_finding("IPC-EXPECTED-PINS-MISSING", "ERROR", "expected_pins.json 须含非空 pins 对象（如 {\"R1.1\": \"VCC\"}）", target="expectedPins"))
        return _wrap("nets", findings, unverified=unverified)

    by_pin = {}
    for p in pts:
        if p["refdes"] and p["refdes"] != "VIA" and p["pin"]:
            by_pin.setdefault(f"{p['refdes']}.{p['pin']}", set()).add(p["net"])
    for pin, exp_net in exp_pins.items():
        got_nets = by_pin.get(pin)
        if not got_nets:
            findings.append(_finding("IPC-PIN-MISSING", "WARN",
                                     f"期望引脚 {pin}（网络 {exp_net}）未出现在 IPC 标准测试记录引脚映射中（无 ref-pin 的过孔记录可能不含该信息）",
                                     "确认是否为仅由过孔测试或 017 孔记录导出；不要把未匹配直接当开路", target=pin))
        elif exp_net not in got_nets:
            findings.append(_finding("IPC-PIN-NET-MISMATCH", "ERROR",
                                     f"引脚 {pin} 在 IPC 网表中属于 {sorted(got_nets)}，与期望网络 {exp_net} 不符",
                                     "核对原理图网表、Gerber 铺铜网络归属或是否存在错连/短接到别的网络", target=pin))
    extra_ipc_pins = sorted(set(by_pin) - set(exp_pins))
    if extra_ipc_pins:
        findings.append(_finding("IPC-PIN-NOT-IN-EXPECTED", "WARN",
                                 f"IPC 中有 {len(extra_ipc_pins)} 个引脚不在期望 pins 表里（前 10 个：{extra_ipc_pins[:10]}），期望表可能不完整",
                                 "补全 expected_pins.json 后重跑；否则 nets 短路与归属结论只覆盖已声明引脚", target="expectedPins"))
    # 不同网络名的测试点坐标距离小于 short_tol_mm -> 短路/数据异常候选
    short_pairs = []
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = pts[i], pts[j]
            if a["net"] == b["net"] or a["net"] in ("N/C", "") or b["net"] in ("N/C", ""):
                continue
            d = math.hypot(a["xMm"] - b["xMm"], a["yMm"] - b["yMm"])
            if d <= short_tol_mm + 1e-9:
                short_pairs.append({"netA": a["net"], "netB": b["net"], "distMm": round(d, 5), "points": [a.get("refdes") or "VIA", b.get("refdes") or "VIA"]})
                if len(short_pairs) <= 20:
                    findings.append(_finding("IPC-COORD-PROXIMITY-SHORT-CANDIDATE", "WARN",
                                             f"不同网络 {a['net']} 与 {b['net']} 的测试点相距 {d:.4f} mm（≤ 阈值 {short_tol_mm} mm）",
                                             "可能是相邻细间距焊盘正常接近，也可能是测试点偏位/网络粘连；需对照 Gerber 焊盘边界人工复核", target=f"{a['net']}:{b['net']}"))
    unverified.append("坐标近距阈值只是空间距离筛选，未计算焊盘外形面积重叠，不直接判短路。")
    return _wrap("nets", findings, extra={"pinCountMatched": sum(1 for k in by_pin if k in exp_pins),
                                          "expectedPinCount": len(exp_pins), "proximityPairs": len(short_pairs)},
                 unverified=unverified)


def check_gerber(parsed: dict, gerber_path: str, match_tol_mm: float = 0.6) -> dict:
    findings, unverified = [], list(parsed.get("unverified") or [])
    paths, ctx = GP.collect_inputs(gerber_path)
    flashes = []
    copper_files = 0
    try:
        for fp in paths:
            content = GP.read_text_safe(fp)
            fn = os.path.basename(fp)
            if not GP.is_gerber_name(fn, content):
                continue
            role = GP.detect_role(fn, content)
            if str(role).startswith("copper_"):
                info = GP.parse_gerber(fn, content)
                copper_files += 1
                flashes.extend(info["flashPts"])
    finally:
        if ctx is not None:
            ctx.cleanup()
    if copper_files == 0 or not flashes:
        findings.append(_finding("IPC-GERBER-COPPER-FLASH-EMPTY", "ERROR",
                                 f"在 {gerber_path} 未提取到铜层（.gtl/.gbl/.g1 等）D03 闪光点，无法核对测试点落点",
                                 "确认铜层文件扩展名与 Gerber 是否用 D03 闪光点导焊盘", target=gerber_path))
        return _wrap("gerber", findings, unverified=unverified)

    matched_count = 0
    for p in parsed["points"]:
        best_d = None
        for fx, fy in flashes:
            d = math.hypot(p["xMm"] - fx, p["yMm"] - fy)
            if best_d is None or d < best_d:
                best_d = d
        if best_d is not None and best_d <= match_tol_mm + 1e-9:
            matched_count += 1
        else:
            findings.append(_finding("IPC-POINT-OFF-GERBER-FLASH", "WARN",
                                     f"IPC 测试点（{p['xMm']}, {p['yMm']} mm，网络 {p['net']}，位号 {p['refdes'] or '-'}）距最近 Gerber D03 闪光点 {best_d:.3f} mm（> 容差 {match_tol_mm} mm）",
                                     "这可能是异形焊盘取测试点、原点平移或坐标单位不一致；先核对两侧原点与单位，不要据此直接判 Gerber 开路",
                                     target=f"{p['xMm']},{p['yMm']}"))
    unverified.append("Gerber D03 闪光点位置只是焊盘代表点，异形焊盘的真实测试点可能偏离闪光点中心；容差需结合焊盘尺寸人工设定。")
    return _wrap("gerber", findings, extra={"copperFlashCount": len(flashes), "ipcPointCount": len(parsed["points"]),
                                            "ipcPointsWithinTolerance": matched_count, "matchTolMm": match_tol_mm},
                 unverified=unverified)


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
    ap = argparse.ArgumentParser(description="IPC-D-356A 测试网表与期望引脚/Gerber 坐标一致性核对（纯标准库离线）")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    n = sub.add_parser("nets", help="IPC 引脚网络归属与坐标近距疑点核对")
    n.add_argument("--ipc", required=True)
    n.add_argument("--pins", required=True, help="期望引脚网络 JSON：{\"pins\": {\"R1.1\": \"VCC\"}}")
    n.add_argument("--short-tol-mm", type=float, default=0.05)
    g = sub.add_parser("gerber", help="IPC 测试点与 Gerber 铜层 D03 闪光点邻域核对")
    g.add_argument("--ipc", required=True)
    g.add_argument("--gerber", required=True, help="Gerber 目录或 zip")
    g.add_argument("--match-tol-mm", type=float, default=0.6)
    for p in (n, g):
        p.add_argument("--units", default=None, choices=["INCH", "IN", "MM"], help="坐标单位（不给则从 P UNITS 读，读不到默认 INCH 并列 unverified）")
        p.add_argument("--dec-places", type=int, default=4, help="整数坐标小数位数（默认 4）")
        p.add_argument("--out", default=None, help="可选：写出报告 JSON（写后自动回读核对 errors 数）")
        p.add_argument("--strict", action="store_true", help="WARN 也使退出码为 1")
    return ap


def run_selftest():
    import tempfile
    line = "317" + "NET_A".ljust(14) + "  R1    -1     A01X+100000Y+100000\n"
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR") or None) as td:
        p = os.path.join(td, "s.d356")
        io.open(p, "w", encoding="utf-8", newline="\n").write(line)
        pr = parse_ipc_d356(p, default_units="MM", dec_places=4, explicit_units=True)
        assert pr["pointCount"] == 1 and abs(pr["points"][0]["xMm"] - 10.0) < 1e-9, pr
        assert pr["points"][0]["refdes"] == "R1" and pr["points"][0]["pin"] == "1", pr
        out = check_nets(pr, {"pins": {"R1.1": "NET_A"}})
        assert out["summary"]["errors"] == 0 and out["summary"]["warnings"] == 0, out
    print("selftest OK (ipc356_check real parse + clean nets check)")
    return 0


def main(argv=None):
    argv_l = list(sys.argv[1:] if argv is None else argv)
    try:
        args = build_parser().parse_args(argv_l)
    except SystemExit as e:
        return int(e.code or 0)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2
    if args.selftest:
        return run_selftest()
    try:
        units_arg = args.units or "INCH"
        parsed = parse_ipc_d356(args.ipc, default_units=units_arg, dec_places=args.dec_places,
                                explicit_units=(args.units is not None))
        if args.cmd == "nets":
            exp = json.load(io.open(args.pins, encoding="utf-8-sig"), parse_constant=_a7_bad_const)
            _a7_guard_input(exp, "期望引脚网络 JSON ")
            out = check_nets(parsed, exp, args.short_tol_mm)
        elif args.cmd == "gerber":
            out = check_gerber(parsed, args.gerber, args.match_tol_mm)
        else:
            build_parser().print_help()
            return 2
        out["units"] = parsed["units"]
        out["unitScaleStatus"] = parsed["unitScaleStatus"]
        if args.out:
            io.open(args.out, "w", encoding="utf-8", newline="\n").write(
                json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
            rb = json.load(io.open(args.out, encoding="utf-8"))
            assert rb["summary"]["errors"] == out["summary"]["errors"], "A1 回读 errors 数不一致"
            out["writtenFile"] = args.out
            out["riskLabel"] = "Local-File-Write"
        if not _a7_emit(out):
            return 2
        if out["summary"]["errors"] > 0 or (args.strict and out["summary"]["warnings"] > 0):
            return 1
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e), "riskLabel": "Read-Only / Headless"},
                         ensure_ascii=False, allow_nan=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
