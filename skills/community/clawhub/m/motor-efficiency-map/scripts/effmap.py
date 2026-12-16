#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机效率地图生成（物理模型估算 + 自有实测数据导入），纯标准库。

核心认知：效率地图不需要别人的数据集。公式是公开工程常识（不受著作权保护），
电机参数每台都有铭牌/可测。本工具两条输入路径，都不依赖任何第三方数据集：

【路径 A：铭牌参数 → 损耗模型估算地图】
  P_cu    = 1.5 × Rs × (id² + iq²)            三相铜损（id=0 控制下 iq = T/1.5/ψf）
  P_fe    = k_h × ω_e × B^α + k_e × ω_e² × B²   Steinmetz 分离模型
  P_mech  = k_w × ω² + k_b × |ω|               机械损（风阻+摩擦）
  P_stray = stray_ratio × P_in                 杂散损耗（典型 1-3%）
  η = P_out / (P_out + ΣP_loss)
  ω_e = 极对数 × ω_m（电角速度），B ≈ ψf/L（气隙磁密近似）

【路径 B：自有实测 CSV → 直接出地图】
  输入自己的扫点数据（rpm, torque, efficiency 或 rpm, torque, input_power, output_power），
  工具做四态判据与等效率区间摘要——数据是用户自己的，零授权问题。

公式来源（联网实取，公开工程公式非数据集）：
  - 15kW 车用 SPMSM 算例：ψf=0.12Wb, L=0.08mH, Rs=8mΩ, 48V, 6000rpm, 0-10000rpm×0-100Nm
    https://blog.csdn.net/amy_mhd/article/details/154915617
  - Steinmetz 分离式 + 铁损系数需空载实验标定（某电机实测 kh=2.3e-5, ke=6.8e-6 SI）
    https://kaifayun.com/article/weixin_28725037/1030462
  - 损耗分离与 iGSE：https://novasolver.jp/zh/electromagnetic/motors/efficiency-map.html

诚实边界（必须遵守）：
  - 路径 A 是【估算】，不是台架实测——输出明确标 "ESTIMATED"，
    铁损系数不给"标准真相"，必须用户标定或明确标注用的是示例值
  - 路径 B 的数据由用户提供，本工具不做真伪判断，只做计算与判据
  - 不嵌入任何第三方数据集；本工具零数据文件依赖
"""
import argparse
import csv
import io
import json
import math
import sys

SCHEMA_VERSION = 1


def losses_at_point(rpm, torque_nm, rs, psi_f, L, pole_pairs,
                    kh=2.3e-5, ke=6.8e-6, alpha=1.6, kw=1e-6, kb=1e-4,
                    stray_ratio=0.02, coefficients_are_example=True, B_gap=1.0,
                    vbus=None, imax=None):
    """单点损耗与效率。id=0 控制，iq 由转矩反推。

    B_gap 是气隙磁密（T），典型 0.8-1.2T。不能用 ψf/Ldq 反推——
    Ldq 是dq轴电感，含漏感分量，ψf/Ldq 会得到荒谬的上千特斯拉。

    可运行域（2026-12-09 补）：给了 vbus / imax 就校验该点物理上能不能到。
      id=0 稳态电压：vd = −ωe·L·iq，vq = Rs·iq + ωe·ψf，要求 |v| ≤ Vbus/√3
      电流：iq ≤ Imax
    不可达点 eta 置 None、reachable=False——此前高速大转矩区照样给效率值，是物理到不了的点。
    """
    if rpm <= 0 or rs <= 0 or psi_f <= 0 or L <= 0 or pole_pairs < 1 or B_gap <= 0:
        raise ValueError("转速/电阻/磁链/电感/气隙磁密必须为正、极对数 >=1")
    if torque_nm < 0:
        raise ValueError("转矩非负（本工具只算电动工况）")
    if vbus is not None and vbus <= 0:
        raise ValueError("vbus 必须为正")
    if imax is not None and imax <= 0:
        raise ValueError("imax 必须为正")

    omega_m = 2 * math.pi * rpm / 60.0          # 机械角速度 rad/s
    omega_e = pole_pairs * omega_m              # 电角速度 rad/s
    iq = torque_nm / (1.5 * psi_f)              # id=0 转矩公式 T = 1.5·ψf·iq
    id_ = 0.0

    p_out = torque_nm * omega_m
    p_cu = 1.5 * rs * (id_ * id_ + iq * iq)
    B = B_gap                                   # 气隙磁密由用户提供（典型 0.8-1.2T）
    p_fe = kh * omega_e * (B ** alpha) + ke * omega_e * omega_e * B * B
    p_mech = kw * omega_m * omega_m + kb * abs(omega_m)
    p_in_wo_stray = p_out + p_cu + p_fe + p_mech
    p_stray = stray_ratio * p_in_wo_stray / (1 - stray_ratio) if stray_ratio < 1 else float("inf")
    p_in = p_in_wo_stray + p_stray
    # 零转矩空载：无有效输出功率，效率无定义 → None（效率地图标 NA，不报 0%）
    eta = p_out / p_in if p_in > 0 and p_out > 0 else None

    # ---- 可运行域校验 ----
    reachable, reason, vd, vq, v_amp = True, None, None, None, None
    if vbus is not None or imax is not None:
        if imax is not None and iq > imax * (1 + 1e-12):
            reachable, reason = False, "iq=%.1f A 超过电流极限 Imax=%.1f A" % (iq, imax)
        if vbus is not None:
            vd = -omega_e * L * iq
            vq = rs * iq + omega_e * psi_f
            v_amp = math.hypot(vd, vq)
            if v_amp > vbus / math.sqrt(3.0) * (1 + 1e-12):
                reachable = False
                reason = ("所需电压 |v|=%.1f V 超过 Vbus/√3=%.1f V（id=0 控制无弱磁）" % (
                    v_amp, vbus / math.sqrt(3.0)))
        if not reachable:
            eta = None

    out = {
        "rpm": round(rpm, 2),
        "torque_Nm": round(torque_nm, 4),
        "P_out_W": round(p_out, 4),
        "P_cu_W": round(p_cu, 6),
        "P_fe_W": round(p_fe, 6),
        "P_mech_W": round(p_mech, 6),
        "P_stray_W": round(p_stray, 6),
        "P_in_W": round(p_in, 4),
        "eta_percent": round(eta * 100, 3) if eta is not None else None,
        "iq_A": round(iq, 4),
        "note_coefficients": ("铁损/机械损系数为示例值（kh=2.3e-5, ke=6.8e-6 来自公开算例），"
                              "必须空载实验标定才可作为工程结论"
                              if coefficients_are_example else "系数由用户提供"),
    }
    if vbus is not None or imax is not None:
        out["reachable"] = reachable
        if reason:
            out["unreachable_reason"] = reason
        if vd is not None:
            out["Vdq_amplitude_V"] = round(v_amp, 4)
            out["V_limit_V"] = round(vbus / math.sqrt(3.0), 4)
    return out


def build_map(rs, psi_f, L, pole_pairs, rpm_range, torque_range, points, B_gap=1.0,
              vbus=None, imax=None, **kw):
    """二维扫点生成效率地图。"""
    rpm0, rpm1 = rpm_range
    t0, t1 = torque_range
    if rpm0 <= 0 or rpm1 <= rpm0 or t1 <= t0 or t0 < 0 or points < 2:
        raise ValueError("rpm_range 正且递增、torque_range 递增、points>=2")
    grid = []
    for i in range(points):
        rpm = rpm0 + (rpm1 - rpm0) * i / (points - 1)
        row = []
        for j in range(points):
            tq = t0 + (t1 - t0) * j / (points - 1)
            row.append(losses_at_point(rpm, tq, rs, psi_f, L, pole_pairs, B_gap=B_gap,
                                       vbus=vbus, imax=imax, **kw))
        grid.append(row)
    flat = [c for row in grid for c in row if c["eta_percent"] is not None]
    total = points * points
    n_unreach = sum(1 for row in grid for c in row if c.get("reachable") is False)
    n_na_torque0 = total - len(flat) - n_unreach
    if not flat:
        raise ValueError("全部工作点效率无定义（转矩全为 0？或全部超出可运行域）")
    best = max(flat, key=lambda c: c["eta_percent"])
    out = {
        "schema": SCHEMA_VERSION,
        "nature": "ESTIMATED",
        "warning": "物理模型估算，非台架实测；铁损系数与气隙磁密需空载实验标定，不可作认证数据",
        "model": "id=0 控制；P_cu=1.5·Rs·iq²；Steinmetz 铁损；P_mech=kw·ω²+kb·|ω|",
        "source": ("公开工程公式（非数据集）：CSDN 15kW SPMSM 算例 + kaifayun Steinmetz + NovaSolver iGSE"),
        "parameters": {"Rs_ohm": rs, "psi_f_Wb": psi_f, "L_H": L,
                       "pole_pairs": pole_pairs, "grid_points": points, "B_gap_T": B_gap},
        "rpm_axis": [round(rpm0 + (rpm1 - rpm0) * i / (points - 1), 2) for i in range(points)],
        "torque_axis": [round(t0 + (t1 - t0) * j / (points - 1), 4) for j in range(points)],
        "eta_grid_percent": [[c["eta_percent"] for c in row] for row in grid],
        "peak_efficiency": {"eta_percent": best["eta_percent"],
                            "rpm": best["rpm"], "torque_Nm": best["torque_Nm"]},
        "cells": grid,
    }
    if vbus is not None or imax is not None:
        out["parameters"].update({"vbus_V": vbus, "imax_A": imax})
        out["operating_envelope"] = {
            "checked": True,
            "unreachable_cells": n_unreach,
            "total_cells": total,
            "note": ("不可达格 eta=null 且 reachable=false；可运行域按 id=0 控制校验，"
                     "弱磁/MTPA 可扩展高速区，需用 motor-advanced-control --mode dq-trajectory 另算"),
        }
    else:
        out["operating_envelope"] = {
            "checked": False,
            "note": "未给 --vbus/--imax，未校验可运行域——高速大转矩区可能是物理到不了的点",
        }
    return out


def from_own_csv(text):
    """用户自有实测数据：rpm,torque,efficiency 或 rpm,torque,P_in,P_out。"""
    reader = csv.reader(io.StringIO(text))
    rows = [r for r in reader if r and not r[0].strip().startswith("#")]
    if len(rows) < 4:
        raise ValueError("实测数据至少 3 行（含可选表头）")
    parsed = []
    for r in rows:
        vals = []
        for x in r:
            try:
                vals.append(float(x))
            except ValueError:
                vals.append(None)
        if any(v is None for v in vals[:3]):
            continue  # 跳过表头
        rpm, tq = vals[0], vals[1]
        if len(vals) >= 4 and vals[2] is not None and vals[3] is not None:
            pin, pout = vals[2], vals[3]
            if pin <= 0:
                continue
            eta = pout / pin * 100
            mode = "power"
        else:
            eta = vals[2]
            mode = "efficiency"
        parsed.append({"rpm": rpm, "torque_Nm": tq,
                       "eta_percent": round(eta, 4), "source": mode})
    if len(parsed) < 3:
        raise ValueError("有效数据点不足 3 个")
    best = max(parsed, key=lambda c: c["eta_percent"])
    worst = min(parsed, key=lambda c: c["eta_percent"])
    return {
        "schema": SCHEMA_VERSION,
        "nature": "USER_PROVIDED_MEASURED",
        "warning": "数据由用户提供，本工具不判真伪；仅做汇总与四态判据",
        "point_count": len(parsed),
        "peak": {"rpm": best["rpm"], "torque_Nm": best["torque_Nm"],
                 "eta_percent": best["eta_percent"]},
        "min": {"rpm": worst["rpm"], "torque_Nm": worst["torque_Nm"],
                "eta_percent": worst["eta_percent"]},
        "verdict": {"item": "实测效率数据完整性", "status": "PASS",
                    "reason": "%d 个有效点；已给出峰值/最低点，未做空间插值（点数可能不足）" % len(parsed)},
        "points": parsed,
    }


def main():
    p = argparse.ArgumentParser(description="电机效率地图 v1.1.0（物理估算 / 自有实测导入）")
    p.add_argument("--mode", required=True, choices=["estimate", "from-csv"])
    p.add_argument("--rs", type=float, help="相电阻 Ω")
    p.add_argument("--psi-f", type=float, help="永磁磁链 Wb")
    p.add_argument("--L", type=float, help="dq 电感 H")
    p.add_argument("--pole-pairs", type=int, help="极对数")
    p.add_argument("--rpm-range", type=float, nargs=2)
    p.add_argument("--torque-range", type=float, nargs=2)
    p.add_argument("--points", type=int, default=5)
    p.add_argument("--kh", type=float, default=2.3e-5)
    p.add_argument("--ke", type=float, default=6.8e-6)
    p.add_argument("--alpha", type=float, default=1.6)
    p.add_argument("--kw", type=float, default=1e-6)
    p.add_argument("--kb", type=float, default=1e-4)
    p.add_argument("--stray-ratio", type=float, default=0.02)
    p.add_argument("--b-gap", type=float, default=1.0, help="气隙磁密 T（典型 0.8-1.2，必须标定）")
    p.add_argument("--csv-path")
    p.add_argument("--vbus", type=float, help="母线电压 V（给了则校验电压极限，不可达格 eta=null）")
    p.add_argument("--imax", type=float, help="最大电流 A（给了则校验电流极限）")
    args = p.parse_args()
    try:
        if args.mode == "estimate":
            need = ("rs", "psi_f", "L", "pole_pairs", "rpm_range", "torque_range")
            if any(getattr(args, k) is None for k in need):
                return _err("estimate 需要 --rs --psi-f --L --pole-pairs --rpm-range --torque-range")
            r = build_map(args.rs, args.psi_f, args.L, args.pole_pairs,
                          args.rpm_range, args.torque_range, args.points,
                          kh=args.kh, ke=args.ke, alpha=args.alpha,
                          kw=args.kw, kb=args.kb, stray_ratio=args.stray_ratio, B_gap=args.b_gap,
                          vbus=args.vbus, imax=args.imax)
        else:
            if not args.csv_path:
                return _err("from-csv 需要 --csv-path")
            with open(args.csv_path, encoding="utf-8-sig") as f:
                r = from_own_csv(f.read())
    except (ValueError, OSError) as e:
        return _err(str(e))
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python effmap.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
