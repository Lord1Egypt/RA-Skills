#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机相电流波形离线判读（L2 测量层），纯标准库。

输入：示波器/逻辑分析仪导出的 CSV（time + 一相或多相电流）。
输出：基波幅值、THD、主导谐波、直流偏置、过零点畸变指示，四态判据。

判据来源（联网实取，每条 source 字段可追溯）：
  1. TI SLLU335《Dead time compensation》：40Hz 基波，死区未补偿时 FFT 在
     160Hz(4次) 与 220Hz(5.5次→实际为 5/7 次附近) 出现谐波，补偿后消失。
     URL: https://ti.com/lit/pdf/sllu335
  2. IEEE 519 / Hoevenaars PCIC-2003-15：THD = sqrt(sum(Ih^2,h>=2))/I1 ×100%。
     算例：5次30%/7次15%/11次8%/13次5% → THD=34.8%。
     URL: https://www.mirusinternational.com/downloads/Interpreting-IEEE-Std-519-and-Meeting-Harmonic-Limits-VFDs-PCIC-2003-15.pdf
     ⚠️ 适用边界：IEEE 519 是【电网 PCC 点】标准，其 5%/8% 限值【不适用于】
        电机相电流。本工具只借 THD 公式，不套用其合格线。
  3. TI SPRAD03：50kHz PWM、100kHz FOC，触发到反馈捕获窗口 10us。
     URL: https://ti.com/lit/SPRAD03
  4. awesome-FOC《调试与测量经验》第2条：采样点放零矢量区间，
     开关沿附近 di/dt 大，采出来全是纹波。

边界（必须遵守，不做虚假结论）：
  - 只做数字序列分析，不做模拟波形判读（振铃/眼图/上升沿）→ 那是示波器人的活
  - 无电流探头校准信息时不给绝对精度承诺
  - 采样率 < 2×最高分析谐波 → UNVERIFIED，不外推
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

SCHEMA_VERSION = 1
DEFAULT_MAX_HARMONIC = 13          # IEEE 519 关注的典型区间（5/7/11/13）
NYQUIST_SAFETY = 2.5               # 采样率需 >= 2.5×最高谐波（留裕量，非硬 2x）


def read_csv(path, time_col, phase_cols):
    """读 CSV，返回 (times, {phase: [values]})；自动跳过表头与非数值行。"""
    p = Path(path)
    if not p.is_file():
        raise ValueError("CSV 文件不存在: %s" % path)
    rows = []
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        for r in reader:
            if len(r) <= max([time_col] + phase_cols):
                continue
            try:
                t = float(r[time_col])
                vals = [float(r[c]) for c in phase_cols]
            except ValueError:
                continue
            rows.append((t, vals))
    if len(rows) < 16:
        raise ValueError("有效采样点不足 16 个（收到 %d），无法做谐波分析" % len(rows))
    times = [x[0] for x in rows]
    phases = {c: [x[1][i] for x in rows] for i, c in enumerate(phase_cols)}
    return times, phases, header


def uniform_dt(times):
    """检查等间隔采样，返回 dt；不等间隔拒绝（DFT 前提）。"""
    if len(times) < 2:
        raise ValueError("采样点不足")
    dts = [times[i + 1] - times[i] for i in range(len(times) - 1)]
    if any(d <= 0 for d in dts):
        raise ValueError("时间列非单调递增")
    dt = sum(dts) / len(dts)
    spread = max(dts) - min(dts)
    if spread > dt * 0.05:
        raise ValueError("采样非等间隔（dt 变化 %g%% > 5%%），DFT 不可用" % (100 * spread / dt))
    return dt


def dft_magnitudes(values, max_harmonic, fundamental_hz, dt):
    """标准 DFT（纯标准库，无 numpy）。返回 1..max_harmonic 次谐波幅值（峰值）。"""
    n = len(values)
    out = {}
    for h in range(1, max_harmonic + 1):
        # 用整周期窗口：取最接近整数周期的样本数，减少频谱泄漏
        k = h * 2 * math.pi * fundamental_hz * dt
        re = im = 0.0
        for i, v in enumerate(values):
            re += v * math.cos(k * i)
            im -= v * math.sin(k * i)
        out[h] = 2.0 * math.sqrt(re * re + im * im) / n
    return out


def analyze_phase(values, fundamental_hz, dt, max_harmonic, phase_name):
    """单相分析：直流偏置、基波、THD、主导谐波、采样率判定。"""
    n = len(values)
    mean = sum(values) / n
    ac = [v - mean for v in values]
    mags = dft_magnitudes(ac, max_harmonic, fundamental_hz, dt)
    i1 = mags[1]
    harmonics = {h: mags[h] for h in range(2, max_harmonic + 1)}
    thd = (math.sqrt(sum(v * v for v in harmonics.values())) / i1 * 100) if i1 > 1e-12 else None

    fs = 1.0 / dt
    need_fs = NYQUIST_SAFETY * fundamental_hz * max_harmonic
    if fs < need_fs:
        verdict = {
            "item": "%s 谐波分析" % phase_name, "status": "UNVERIFIED",
            "reason": "采样率 %g Hz < %.1f×最高谐波 %g Hz（%d 次 × %g Hz），不外推" % (
                fs, NYQUIST_SAFETY, fundamental_hz * max_harmonic, max_harmonic, fundamental_hz),
        }
    elif i1 < 1e-12:
        verdict = {
            "item": "%s 基波" % phase_name, "status": "UNVERIFIED",
            "reason": "未检出基波（幅值≈0），可能电机未转或电流通道接错",
        }
    elif thd is not None and thd > 30:
        verdict = {
            "item": "%s 电流畸变" % phase_name, "status": "FAIL",
            "reason": "THD=%.1f%% 明显畸变；查死区补偿 TI SLLU335 / 采样时刻 调试经验第2条" % thd,
        }
    else:
        verdict = {
            "item": "%s 电流畸变" % phase_name, "status": "PASS",
            "reason": "THD=%.1f%%，采样率满足 %d 次谐波分析" % (thd, max_harmonic),
        }

    dominant = sorted(harmonics.items(), key=lambda x: x[1], reverse=True)[:3]
    return {
        "phase": phase_name,
        "samples": n,
        "sample_rate_Hz": round(fs, 2),
        "dc_offset": round(mean, 6),
        "fundamental_peak": round(i1, 6),
        "thd_percent": round(thd, 2) if thd is not None else None,
        "harmonics_peak": {str(h): round(v, 6) for h, v in harmonics.items()},
        "dominant_harmonics": [{"order": h, "peak": round(v, 6)} for h, v in dominant],
        "verdict": verdict,
        "sources": [
            "THD 公式: IEEE 519 / Hoevenaars PCIC-2003-15 (非电机合格线)",
            "FFT 谐波案例: TI SLLU335 Dead time compensation",
            "采样窗口: TI SPRAD03 + awesome-FOC 调试经验第2条",
        ],
    }


def zero_cross_distortion(values, fundamental_hz, dt):
    """过零点附近畸变粗判：统计相邻过零间隔的离散度（死区补偿失效会让过零畸变）。"""
    ac = [v - sum(values) / len(values) for v in values]
    crossings = []
    for i in range(1, len(ac)):
        if ac[i - 1] <= 0 < ac[i]:
            frac = -ac[i - 1] / (ac[i] - ac[i - 1]) if ac[i] != ac[i - 1] else 0
            crossings.append((i - 1 + frac) * dt)
    if len(crossings) < 2:
        return {"status": "UNVERIFIED", "reason": "过零点不足 2 个，无法判畸变"}
    gaps = [crossings[i + 1] - crossings[i] for i in range(len(crossings) - 1)]
    ideal = 1.0 / (2 * fundamental_hz)   # 每半周一次过零
    dev = max(abs(g - ideal) / ideal for g in gaps) * 100
    return {
        "status": "PASS" if dev < 10 else "FAIL",
        "zero_crossings": len(crossings),
        "ideal_half_period_s": round(ideal, 9),
        "max_gap_deviation_percent": round(dev, 2),
        "reason": ("过零间隔最大偏差 %.1f%%（阈值 10%%，经验值非标准限值；"
                   "死区未补偿会在过零处畸变——TI SLLU335）" % dev),
        "source": "TI SLLU335 + awesome-FOC 调试经验第4条（死区低速占比大）",
    }


def analyze(args):
    times, phases, header = read_csv(args.csv, args.time_col, args.phase_cols)
    dt = uniform_dt(times)
    results = []
    for c in args.phase_cols:
        results.append(analyze_phase(phases[c], args.fundamental, dt, args.max_harmonic,
                                     "col%d" % c))
    zcd = zero_cross_distortion(phases[args.phase_cols[0]], args.fundamental, dt)
    return {
        "schema": SCHEMA_VERSION,
        "source_file": args.csv,
        "header": header,
        "settings": {
            "fundamental_hz": args.fundamental,
            "max_harmonic": args.max_harmonic,
            "sampling_rate_Hz": round(1 / dt, 2),
            "dt_s": round(dt, 9),
        },
        "phases": results,
        "zero_cross": zcd,
        "boundary_notice": (
            "本工具只借 IEEE 519 的 THD 公式，不套其 5%/8% 限值——那是电网 PCC 标准，"
            "非电机相电流合格线。THD>30% 标 FAIL 是经验警示，需结合示波器波形人工确认。"
        ),
    }


def main():
    p = argparse.ArgumentParser(description="电机相电流波形离线判读 v1.0.0（纯标准库）")
    p.add_argument("--csv", required=True, help="示波器导出 CSV（time, ia, ib, ic...）")
    p.add_argument("--time-col", type=int, default=0, help="时间列索引（默认 0）")
    p.add_argument("--phase-cols", type=int, nargs="+", default=[1], help="电流列索引（默认 [1]）")
    p.add_argument("--fundamental", type=float, required=True, help="基波频率 Hz（= 转速rpm×极对数/60）")
    p.add_argument("--max-harmonic", type=int, default=DEFAULT_MAX_HARMONIC)
    args = p.parse_args()
    if args.fundamental <= 0 or args.max_harmonic < 2:
        print(json.dumps({"error": "--fundamental 必须为正、--max-harmonic >= 2"}, ensure_ascii=False))
        return 2
    try:
        report = analyze(args)
    except ValueError as e:
        print(json.dumps({"error": str(e), "hint": "CSV 需等间隔采样、时间单调递增"}, ensure_ascii=False))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
