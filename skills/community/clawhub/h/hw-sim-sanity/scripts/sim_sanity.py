#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仿真结果四级验收自检（hw-sim-sanity，纯标准库）。

四级验收链：
  L1 求解器与覆盖状态：退出码/收敛标志；被剔除信号（dropped_signals）单列不混入成功统计。
  L2 数据完整性：NaN/Inf 直接判失败（绝不剔除 NaN 后平均判成功）；时间戳严格递增。
  L3 物理量级核对：信号实测周期对期望频率（抓 PULSE 520ns 不随标称变）、
     走线传播延迟量级核对（c/sqrt(er_eff) 对实测延迟，抓 296122.79ns 百万倍单位错误）、
     LDO 配对压差核对（输入 1.816V 输出 3.23V 抓理想源建模错误）。
  L4 工程判据窗口：指定稳态窗口内 min/max 限值判定，窗口无样本记未判定不判过。

输出纪律：仿真达标不等于实测达标；未覆盖项、未判定项与 solver 元信息缺失全部显式列出。
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import sys

C_M_S = 299792458.0

LIMITATIONS = [
    "仿真达标不等于实测达标：模型寄生、ESR、温度漂移、工艺偏差、负载瞬态与探头测量误差未被精确建模时，仿真通过不能替代硬件实测验收。",
    "本工具只做给定 CSV 数值序列的统计/沿检测与一阶物理量级核对，不重算电路方程、不验证原理图连接正确性。",
]


def read_wave_csv(path):
    with io.open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows or len(rows[0]) < 2:
        raise ValueError("CSV 至少需要表头与一个信号列")
    header = [h.strip() for h in rows[0]]
    data = {h: [] for h in header}
    raw_rows = []
    for ri, r in enumerate(rows[1:], 2):
        if not r or all(not c.strip() for c in r):
            continue
        vals = []
        for ci in range(len(header)):
            cell = r[ci] if ci < len(r) else ""
            try:
                v = float(cell)
            except ValueError:
                # 空串/文本/未输出值一律视为非有限异常，交给 NaN 规则阻断
                v = float("nan")
            vals.append(v)
            data[header[ci]].append(v)
        raw_rows.append((ri, vals))
    return header, data, raw_rows


def _in_window(t, win):
    if not win:
        return True
    return win[0] <= t <= win[1]


def _median(vals):
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def detect_rising_edges(times, values, threshold):
    edges = []
    prev_above = None
    prev_t = None
    prev_v = None
    for t, v in zip(times, values):
        if not (math.isfinite(t) and math.isfinite(v)):
            prev_above = None
            continue
        above = v >= threshold
        if prev_above is False and above and prev_t is not None and prev_t < t:
            # 线性插值提高周期测量精度
            frac = (threshold - prev_v) / (v - prev_v) if v != prev_v else 0.0
            edges.append(prev_t + frac * (t - prev_t))
        prev_above = above
        prev_t = t
        prev_v = v
    return edges


def check_simulation(csv_path, config=None):
    cfg = config or {}
    findings, unverified = [], []
    excluded_from_verdict = []
    header, data, raw_rows = read_wave_csv(csv_path)
    tcol = cfg.get("time_column")
    if tcol is None:
        tcol = "time" if "time" in header else ("t" if "t" in header else header[0])
    if tcol not in data:
        raise ValueError(f"CSV 找不到时间列 {tcol!r}（现有列：{header[:10]}）")
    times = data[tcol]

    # ---------- L1 求解器与覆盖状态 ----------
    solver = cfg.get("solver")
    dropped = list((solver or {}).get("dropped_signals", []) or cfg.get("dropped_signals", []) or [])
    excluded_from_verdict.extend(dropped)
    if solver is None:
        unverified.append("未提供 solver 元信息（exit_code/converged）：仅凭 CSV 文件存在不能证明求解器正常收敛结束")
    else:
        if solver.get("exit_code", 0) != 0 or solver.get("converged") is False:
            findings.append({"id": "SIM-SOLVER-FAIL", "level": "L1", "severity": "ERROR",
                             "detail": f"求解器未正常收敛完成：exit_code={solver.get('exit_code')} converged={solver.get('converged')}，输出波形不可作为合格证据"})
        if not solver.get("converged", False) and solver.get("converged") is None:
            unverified.append("solver 提供了但未写 converged 布尔字段，收敛状态未判定")

    # 收集所有被配置引用的信号名
    sig_specs = cfg.get("signals") or {}
    limits = cfg.get("limits") or []
    ldos = cfg.get("ldos") or []
    referenced = set(sig_specs.keys())
    for l in limits:
        referenced.add(l.get("signal"))
    for d in ldos:
        referenced.add(d.get("vin_signal"))
        referenced.add(d.get("vout_signal"))
    referenced.discard(None)

    missing_sig = sorted(s for s in referenced if s not in data or s in dropped)
    if missing_sig:
        findings.append({"id": "SIM-REQUIRED-SIGNAL-MISSING", "level": "L1", "severity": "ERROR",
                         "detail": f"配置要求判定的信号在 CSV 中缺失或已被求解器剔除：{missing_sig}。剔除未覆盖项后不能判整体通过。"})

    # ---------- L2 数据完整性：NaN/Inf 与时间单调性 ----------
    nan_report = {}
    for col in header:
        bad_idx = [i for i, v in enumerate(data[col]) if not math.isfinite(v)]
        if bad_idx:
            nan_report[col] = {"nonFiniteCount": len(bad_idx), "totalSamples": len(data[col]), "firstBadTime": times[bad_idx[0]] if math.isfinite(times[bad_idx[0]]) else None}
    if nan_report:
        # 明确：含 NaN 的信号若还被配置了 limits，直接标 BLOCKED_BY_NAN，绝不剔除 NaN 后平均判过
        findings.append({"id": "SIM-NAN-OR-INF", "level": "L2", "severity": "ERROR",
                         "detail": "检测到 NaN/Inf 或非数值单元格（未激励端口典型表现）。按验收纪律禁止把 NaN 剔除后做平均判成功。",
                         "columns": nan_report})

    nonmono = sum(1 for i in range(1, len(times)) if math.isfinite(times[i]) and math.isfinite(times[i - 1]) and times[i] <= times[i - 1])
    if nonmono > 0:
        findings.append({"id": "SIM-TIME-NOT-MONOTONIC", "level": "L2", "severity": "ERROR",
                         "detail": f"时间戳非严格递增（非递增步数 {nonmono}），沿检测与周期/延迟计算不可信"})
    if len(times) < 10:
        unverified.append(f"采样点仅 {len(times)} 个，统计与周期判定样本量不足")

    global_win = cfg.get("window_s")

    def window_indices(win):
        w = win or global_win
        return [i for i, t in enumerate(times) if math.isfinite(t) and _in_window(t, w)]

    # ---------- L3a 激励周期/频率核对（抓 SPI 标称 vs PULSE 全 520ns） ----------
    freq_results = {}
    for name, spec in sig_specs.items():
        if name not in data or name in dropped:
            continue  # 缺信号已在 L1 记录
        idx = window_indices(spec.get("window_s"))
        ts = [times[i] for i in idx]
        vs = [data[name][i] for i in idx]
        if any(not math.isfinite(v) for v in vs):
            freq_results[name] = "BLOCKED_BY_NAN"
            continue
        finite_vs = vs
        vmin, vmax = min(finite_vs), max(finite_vs)
        if vmax - vmin < 1e-9:
            unverified.append(f"信号 {name} 在窗口内为恒定值（{vmax:.4g}），未形成有效翻转（未激励端口嫌疑），周期未判定")
            freq_results[name] = "CONSTANT_SIGNAL"
            continue
        threshold = float(spec.get("threshold", vmin + 0.5 * (vmax - vmin)))
        edges = detect_rising_edges(ts, vs, threshold)
        if len(edges) < int(spec.get("min_edges", 3)):
            unverified.append(f"信号 {name} 检测到的上升沿数 {len(edges)} 少于 min_edges（{spec.get('min_edges', 3)}），频率未判定")
            freq_results[name] = "INSUFFICIENT_EDGES"
            continue
        periods = [edges[j + 1] - edges[j] for j in range(len(edges) - 1) if edges[j + 1] > edges[j]]
        t_med = _median(periods)
        f_meas = 1.0 / t_med if t_med and t_med > 0 else 0.0
        f_exp = float(spec["expect_freq_hz"])
        tol = float(spec.get("freq_tolerance_rel", 0.05))
        rel_err = abs(f_meas - f_exp) / f_exp if f_exp > 0 else float("inf")
        ok = rel_err <= tol
        freq_results[name] = {"expectFreqHz": f_exp, "measuredFreqHz": round(f_meas, 3),
                              "measuredPeriodNs": round(t_med * 1e9, 4) if t_med else None,
                              "expectedPeriodNs": round(1e9 / f_exp, 4) if f_exp > 0 else None,
                              "relError": round(rel_err, 4), "passed": ok}
        if not ok:
            findings.append({"id": "SIM-FREQ-MISMATCH", "level": "L3", "severity": "ERROR",
                             "detail": (f"信号 {name} 实测上升沿周期中位数 {t_med*1e9:.3f} ns（{f_meas/1e6:.4f} MHz），"
                                        f"与期望频率 {f_exp/1e6:.4f} MHz（周期 {1e9/f_exp:.2f} ns）偏差 {rel_err*100:.2f}%（容差 {tol*100:.1f}%）。"
                                        "典型根因：激励源 PULSE 周期参数写死/未按参数更新，导致改配置改标称但波形不变"),
                             "signal": name})

    # ---------- L3b 走线传播延迟量级核对 ----------
    delay_results = []
    for dcfg in cfg.get("propagation", []):
        length_mm = float(dcfg["length_mm"])
        meas_ns = float(dcfg["measured_delay_ns"])
        er_rng = dcfg.get("er_eff_range", [3.0, 4.5])
        band_factor = float(dcfg.get("band_factor", 1.5))
        if length_mm <= 0 or meas_ns < 0 or len(er_rng) != 2 or not (er_rng[0] > 0 and er_rng[1] >= er_rng[0]):
            raise ValueError(f"propagation 参数非法: {dcfg}")
        er_min, er_max = float(er_rng[0]), float(er_rng[1])
        # 速度 v = c/sqrt(er)：er 越小速度越快、延迟越短（下限对应 er_min），er 越大延迟越长（上限对应 er_max）
        t_min_ns = (length_mm / 1000.0) / (C_M_S / math.sqrt(er_min)) * 1e9
        t_max_ns = (length_mm / 1000.0) / (C_M_S / math.sqrt(er_max)) * 1e9
        lo, hi = t_min_ns / band_factor, t_max_ns * band_factor
        ok = lo <= meas_ns <= hi
        mid = 0.5 * (t_min_ns + t_max_ns)
        ratio = (meas_ns / mid) if mid > 0 else 0.0
        item = {"name": dcfg.get("name", "line"), "lengthMm": length_mm, "measuredDelayNs": meas_ns,
                "physicalDelayNsRange": [round(t_min_ns, 6), round(t_max_ns, 6)],
                "allowedBandNs": [round(lo, 6), round(hi, 6)], "ratioToPhysicalMid": round(ratio, 2), "passed": ok}
        delay_results.append(item)
        if not ok:
            findings.append({"id": "SIM-DELAY-ORDER-OF-MAG", "level": "L3", "severity": "ERROR",
                             "detail": (f"走线 {item['name']} 长 {length_mm} mm 的实测传播延迟 {meas_ns} ns 超出物理带宽 [{lo:.4f}, {hi:.4f}] ns"
                                        f"（er_eff={er_min}~{er_max} 理论范围 {t_min_ns:.4f}~{t_max_ns:.4f} ns），"
                                        f"与物理中值相差 {ratio:.3g} 倍。典型根因：ps/ns/us 单位换算错误，或模型延迟参数单位填错")})

    # ---------- L3c LDO 压差物理核对（抓理想源建模） ----------
    ldo_results = []
    for lcfg in ldos:
        vn, vout_n = lcfg.get("vin_signal"), lcfg.get("vout_signal")
        if vn not in data or vout_n not in data or vn in dropped or vout_n in dropped:
            continue
        idx = [i for i in window_indices(lcfg.get("window_s"))
               if math.isfinite(data[vn][i]) and math.isfinite(data[vout_n][i])]
        if not idx:
            unverified.append(f"LDO {lcfg.get('name')} 窗口内无有效配对样本，压差未判定")
            continue
        diffs = [data[vout_n][i] - data[vn][i] for i in idx]  # Vout - Vin，正常 LDO 应为负值（至少 -dropout）
        med_diff = _median(diffs)
        med_vin = _median([data[vn][i] for i in idx])
        med_vout = _median([data[vout_n][i] for i in idx])
        min_drop = float(lcfg.get("min_drop_v", 0.0))
        ok = med_diff <= -min_drop
        ldo_results.append({"name": lcfg.get("name"), "medianVinV": round(med_vin, 4), "medianVoutV": round(med_vout, 4),
                            "medianDropVoutMinusVin": round(med_diff, 4), "minRequiredDropV": min_drop, "passed": ok})
        if not ok:
            findings.append({"id": "SIM-LDO-IDEAL-SOURCE", "level": "L3", "severity": "ERROR",
                             "detail": (f"LDO {lcfg.get('name') or ''} 配对压差异常：窗口内中位输入 {med_vin:.3f} V、中位输出 {med_vout:.3f} V"
                                        f"（Vout - Vin = {med_diff:+.4f} V，要求 ≤ -{min_drop} V）。LDO 无升压能力，"
                                        "输出高于或贴平输入说明模型被写成理想电压源、内部补源或电源方向接反")})

    # ---------- L4 工程判据窗口 ----------
    limit_results = []
    checked_cols = set()
    for lcfg in limits:
        name = lcfg.get("signal")
        if name not in data or name in dropped:
            continue  # 已在 L1 判缺失 ERROR
        checked_cols.add(name)
        idx = window_indices(lcfg.get("window_s"))
        vals = [data[name][i] for i in idx]
        has_nan = any(not math.isfinite(v) for v in vals)
        if not vals:
            limit_results.append({"signal": name, "result": "UNVERIFIED_NO_SAMPLES_IN_WINDOW"})
            unverified.append(f"限值项 {name} 在指定窗口内没有任何采样点，未判定")
            continue
        if has_nan:
            limit_results.append({"signal": name, "result": "BLOCKED_BY_NAN"})
            continue
        vmin, vmax = min(vals), max(vals)
        ok = True
        if lcfg.get("min") is not None and vmin < float(lcfg["min"]):
            ok = False
        if lcfg.get("max") is not None and vmax > float(lcfg["max"]):
            ok = False
        limit_results.append({"signal": name, "result": "PASS" if ok else "FAIL",
                              "windowMin": vmin, "windowMax": vmax, "reqMin": lcfg.get("min"), "reqMax": lcfg.get("max")})
        if not ok:
            findings.append({"id": "SIM-LIMIT-FAIL", "level": "L4", "severity": "ERROR",
                             "detail": f"信号 {name} 在测量窗口内实测范围 [{vmin:.6g}, {vmax:.6g}] 超出判据 [{lcfg.get('min')}, {lcfg.get('max')}]"})

    # 未配置任何判据的其余信号列如实标未覆盖（提示人别当已验收）
    unassessed = [c for c in header if c != tcol and c not in checked_cols and c not in sig_specs]
    if unassessed and not sig_specs and not limits and not ldos:
        unverified.append(f"CSV 中信号列 {unassessed[:10]} 未被 config 中任何判据引用，本工具只检查了数据完整性，未判其电性能是否达标")

    level_status = {}
    for lv in ("L1", "L2", "L3", "L4"):
        lv_errs = sum(1 for f in findings if f.get("level") == lv and f["severity"] == "ERROR")
        level_status[lv] = "ERROR" if lv_errs else ("UNVERIFIED" if lv in ("L1", "L4") and not ((lv == "L1" and solver) or (lv == "L4" and limits)) else "PASS_WITHIN_CHECKED_SCOPE")

    errs = sum(1 for f in findings if f["severity"] == "ERROR")
    warns = sum(1 for f in findings if f["severity"] == "WARN")
    return {
        "verdict": "issues_found" if errs else ("unverified_or_warn" if (unverified or warns) else "checks_passed_within_limits"),
        "summary": {"errors": errs, "warnings": warns, "unverifiedItems": len(unverified)},
        "fourLevelStatus": level_status,
        "findings": findings,
        "frequencyChecks": freq_results,
        "propagationChecks": delay_results,
        "ldoChecks": ldo_results,
        "limitChecks": limit_results,
        "excludedFromVerdict": sorted(set(excluded_from_verdict)),
        "nanPolicy": "reject_not_drop_and_average",
        "unverified": unverified,
        "limitations": LIMITATIONS,
    }


def run_offline_selftest():
    import tempfile
    checks = 0
    with tempfile.TemporaryDirectory(prefix="sim_sanity_st_") as td:
        def write_wave(fn, period_ns=200.0, ldo_bad=False, nan_col=False, delay_ns=None):
            # 生成 0~40us、步长 2ns 的正弦方波（周期 period_ns）与 LDO 信号
            lines = ["time,sclk,ldo_vin,ldo_vout,idle_port"]
            n = 20000
            for k in range(n):
                t_ns = k * 2.0
                t_s = t_ns * 1e-9
                # 方波：period_ns 周期
                phase = (t_ns % period_ns) / period_ns
                sclk = 3.3 if phase < 0.5 else 0.0
                vin = 1.816 if ldo_bad else 3.8
                vout = 3.23 if ldo_bad else 3.3
                idle = "nan" if nan_col else 0.0
                lines.append(f"{t_s:.11f},{sclk:.3f},{vin:.3f},{vout:.3f},{idle}")
            p = os.path.join(td, fn)
            io.open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
            return p

        base_cfg = {
            "solver": {"exit_code": 0, "converged": True, "dropped_signals": []},
            "signals": {"sclk": {"expect_freq_hz": 5e6, "freq_tolerance_rel": 0.05}},
            "ldos": [{"name": "u1", "vin_signal": "ldo_vin", "vout_signal": "ldo_vout", "min_drop_v": 0.1}],
            "limits": [{"signal": "ldo_vout", "min": 3.2, "max": 3.4}],
        }
        # 1. 干净波形全过
        r1 = check_simulation(write_wave("ok.csv", 200.0), base_cfg)
        assert r1["summary"]["errors"] == 0, r1
        checks += 1
        # 2. 标称 5MHz 但 PULSE 周期全是 520ns（=1.923MHz）被抓
        r2 = check_simulation(write_wave("pulse520.csv", 520.0), base_cfg)
        assert any(f["id"] == "SIM-FREQ-MISMATCH" for f in r2["findings"]), r2
        assert abs(r2["frequencyChecks"]["sclk"]["measuredPeriodNs"] - 520.0) < 0.01
        checks += 1
        # 3. NaN 未激励端口直接阻断，不剔除平均判过
        r3 = check_simulation(write_wave("nan.csv", 200.0, nan_col=True), base_cfg)
        assert any(f["id"] == "SIM-NAN-OR-INF" for f in r3["findings"]) and r3["nanPolicy"] == "reject_not_drop_and_average"
        checks += 1
        # 4. LDO 输入 1.816V 输出 3.23V 抓理想源；50mm 延迟 296122.79ns 抓百万倍量级错误
        r4 = check_simulation(write_wave("ldo_bad.csv", 200.0, ldo_bad=True),
                              dict(base_cfg, propagation=[{"name": "l50mm", "length_mm": 50, "measured_delay_ns": 296122.79}]))
        ids4 = {f["id"] for f in r4["findings"]}
        assert "SIM-LDO-IDEAL-SOURCE" in ids4 and "SIM-DELAY-ORDER-OF-MAG" in ids4, r4
        pr = r4["propagationChecks"][0]
        assert 0.28 < pr["physicalDelayNsRange"][0] < 0.30 and pr["ratioToPhysicalMid"] > 8e5
        checks += 1
    print(f"selftest OK ({checks} checks passed)")
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="仿真波形四级验收自检：求解状态/NaN拒绝/频率周期/走线延迟量级/LDO压差/窗口限值")
    ap.add_argument("--selftest", action="store_true", help="离线自测并返回退出码 0")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check", help="对波形 CSV 按配置 JSON 执行四级验收自检")
    c.add_argument("--csv", required=True, help="波形 CSV 路径（含时间列与信号列）")
    c.add_argument("--config", default=None, help="验收配置 JSON 路径（不给则只做 L2 数据完整性与时间单调性检查）")
    c.add_argument("--strict", action="store_true", help="严格门禁模式（P0-1）：除 ERROR 外，WARN 或 unverifiedItems>0 也返回退出码 1")
    return ap


def main(argv=None):
    try:
        args = build_parser().parse_args(sys.argv[1:] if argv is None else list(argv))
    except SystemExit as e:
        return int(e.code or 0)
    if args.selftest:
        return run_offline_selftest()
    if args.cmd != "check":
        build_parser().print_help()
        return 2
    try:
        cfg = json.load(io.open(args.config, encoding="utf-8-sig")) if args.config else None
        out = check_simulation(args.csv, cfg)
        print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
        if out["summary"]["errors"] > 0:
            return 1
        if getattr(args, "strict", False) and (
                out["summary"]["warnings"] > 0 or out["summary"]["unverifiedItems"] > 0):
            return 1
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
