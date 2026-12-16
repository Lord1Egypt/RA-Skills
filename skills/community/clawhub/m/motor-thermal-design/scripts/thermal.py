#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机驱动热设计与损耗计算（L6 工程交付），纯标准库。

公式与算例来自 TI 原厂手册，每条输出带 source：
  1. TI DRV8962 数据手册 §8.1.1.2（Power Dissipation / Junction Temperature）
     P_HB = Rds(on)×IL² + [(2×Vd×tD) + (VM×tRF)]×IL×fPWM
     P_TOT = n×P_HB + P_Q
     Tj = Ta + P_TOT×θJA
     算例：VM=24V, IL=3A, Rds=53mΩ, Vd=1V, tD=300ns, tRF=70ns, f=20kHz,
           n=4, PQ=0.096W, θJA=22.2°C/W, Ta=25°C
           → P_HB=0.614W, P_TOT=2.552W, Tj=81.7°C
     URL: https://ti.com/document-viewer/DRV8962/datasheet
  2. TI SLVA505（Thermal Estimations）：瞬态热阻 RθJA 表、结温估算、
     热管理技术（连续顶层铺铜、1.5–2oz 铜、直接连接热过孔）。
     URL: https://ti.com/lit/SLVA505
  3. TI SLYY193：E_RR = (VIN×IL×tRR) + (VIN×QRR)，反向恢复损耗；
     RθJA 随裸片面积缩小指数恶化。
     URL: https://ti.com/lit/SLYY193

边界：
  - θJA 强依赖 PCB/散热/气流，本工具用用户给的值，不给"标准 θJA"默认真相
  - 结温超限判 FAIL 只是数值判据，不等于热设计通过——还需实测热像/热电偶
  - 效率地图需真实转速-转矩-电流数据，本工具不凭空生成
"""
import argparse
import json
import sys

SCHEMA_VERSION = 1


def half_bridge_loss(il, rds_on, vd, td_ns, vm, trf_ns, fpwm_khz, duty=None):
    """半桥总损耗。TI DRV8962 §8.1.1.2.1 原式，导通按 IL² 不是 IL²×D（手册口径）。"""
    if min(il, rds_on, vd, vm, fpwm_khz) <= 0 or td_ns < 0 or trf_ns < 0:
        raise ValueError("电流/电阻/电压/频率必须为正，时间不可为负")
    p_cond = rds_on * il * il
    p_sw = ((2 * vd * td_ns * 1e-9) + (vm * trf_ns * 1e-9)) * il * (fpwm_khz * 1000)
    return {
        "P_cond_W": round(p_cond, 6),
        "P_switch_W": round(p_sw, 6),
        "P_HB_W": round(p_cond + p_sw, 6),
        "formula": "P_HB = Rds(on)×IL² + [(2×Vd×tD)+(VM×tRF)]×IL×fPWM",
        "source": "TI DRV8962 datasheet §8.1.1.2.1",
        "note": "tD=死区、tRF=输出上升/下降时间；按手册口径未乘占空比 D",
    }


def junction_temp(p_tot, ta, theta_ja, limit_c=150):
    """结温估算 Tj = Ta + P_TOT×θJA。判据：结温 < limit（默认 150°C）。"""
    if p_tot < 0 or theta_ja <= 0:
        raise ValueError("功耗非负、θJA 必须为正")
    tj = ta + p_tot * theta_ja
    return {
        "Tj_C": round(tj, 3),
        "Ta_C": ta,
        "theta_JA_C_per_W": theta_ja,
        "P_TOT_W": round(p_tot, 6),
        "limit_C": limit_c,
        "margin_C": round(limit_c - tj, 3),
        "formula": "Tj = Ta + P_TOT × θJA = %g + %g × %g" % (ta, p_tot, theta_ja),
        "verdict": {
            "item": "结温",
            "status": "PASS" if tj < limit_c else "FAIL",
            "reason": "Tj=%.2f°C vs 上限 %g°C（余量 %.2f°C）；θJA 强依赖 PCB/散热/气流，需实测复核" % (
                tj, limit_c, limit_c - tj),
        },
        "source": "TI DRV8962 datasheet §8.1.1.2.2 + TI SLVA505",
        "caveats": [
            "θJA 强依赖 PCB 铺铜/铜厚/热过孔/气流——不给默认'标准值'，必须用户给实测或手册值",
            "DRV8962 DDW 包在 JEDEC 标准 PCB 上 θJA=22.2°C/W；带合适散热器 DDV 包接近 5°C/W",
            "瞬态工况用瞬态热阻表（SLVA505 §1.5），稳态 θJA 不能套瞬时脉冲",
        ],
    }


def total_loss(n_hb, p_hb, p_quiescent_w):
    """总损耗 P_TOT = n×P_HB + P_Q。"""
    if n_hb < 1 or p_hb < 0 or p_quiescent_w < 0:
        raise ValueError("半桥数 >=1，损耗非负")
    return {
        "P_TOT_W": round(n_hb * p_hb + p_quiescent_w, 6),
        "n_half_bridges": n_hb,
        "P_HB_W": p_hb,
        "P_quiescent_W": p_quiescent_w,
        "formula": "P_TOT = n × P_HB + P_Q",
        "source": "TI DRV8962 datasheet §8.1.1.2.1",
    }


def reverse_recovery_loss(vin, il, trr_ns, qrr_c):
    """反向恢复损耗 E_RR = VIN×IL×tRR + VIN×QRR（TI SLYY193 Eq.4）。"""
    if min(vin, il) <= 0 or trr_ns < 0 or qrr_c < 0:
        raise ValueError("电压电流为正、时间与电荷非负")
    e = vin * il * trr_ns * 1e-9 + vin * qrr_c
    return {
        "E_RR_J": round(e, 9),
        "P_RR_W_at_20kHz": round(e * 20000, 6),
        "formula": "E_RR = (VIN×IL×tRR) + (VIN×QRR)",
        "source": "TI SLYY193 Eq.4",
        "caveat": "降低开通死区可大幅缓解；但死区过小有直通风险（Q15）",
    }


def main():
    p = argparse.ArgumentParser(description="电机驱动热设计与损耗计算 v1.0.0")
    p.add_argument("--calc", required=True,
                   choices=["half-bridge-loss", "junction-temp", "total-loss", "reverse-recovery"])
    p.add_argument("--il", type=float, help="负载电流 A")
    p.add_argument("--rds", type=float, help="导通电阻 Ω")
    p.add_argument("--vd", type=float, default=1.0, help="体二极管压降 V（默认 1V，DRV8962 口径）")
    p.add_argument("--td", type=float, default=300, help="死区 ns（默认 300ns，DRV8962 口径）")
    p.add_argument("--vm", type=float, help="母线电压 V")
    p.add_argument("--trf", type=float, default=70, help="上升/下降时间 ns（默认 70ns）")
    p.add_argument("--fpwm", type=float, help="PWM 频率 kHz")
    p.add_argument("--n-hb", type=int, help="同时开关的半桥数")
    p.add_argument("--p-hb", type=float, help="单个半桥损耗 W（total-loss 用）")
    p.add_argument("--pq", type=float, default=0, help="静态功耗 W")
    p.add_argument("--p-tot", type=float, help="总功耗 W（junction-temp 用）")
    p.add_argument("--ta", type=float, default=25, help="环境温度 °C")
    p.add_argument("--theta-ja", type=float, help="结到环境热阻 °C/W")
    p.add_argument("--limit", type=float, default=150, help="结温上限 °C（默认 150）")
    p.add_argument("--trr", type=float, default=0, help="反向恢复时间 ns")
    p.add_argument("--qrr", type=float, default=0, help="反向恢复电荷 C")
    args = p.parse_args()

    try:
        if args.calc == "half-bridge-loss":
            need = ("il", "rds", "vm", "fpwm")
            if any(getattr(args, k) is None for k in need):
                return _err("half-bridge-loss 需要 --il --rds --vm --fpwm")
            r = half_bridge_loss(args.il, args.rds, args.vd, args.td, args.vm, args.trf, args.fpwm)
        elif args.calc == "junction-temp":
            if args.p_tot is None or args.theta_ja is None:
                return _err("junction-temp 需要 --p-tot --theta-ja")
            r = junction_temp(args.p_tot, args.ta, args.theta_ja, args.limit)
        elif args.calc == "total-loss":
            if args.n_hb is None or args.p_hb is None:
                return _err("total-loss 需要 --n-hb --p-hb")
            r = total_loss(args.n_hb, args.p_hb, args.pq)
        else:
            if args.vm is None or args.il is None:
                return _err("reverse-recovery 需要 --vm --il（可选 --trr --qrr）")
            r = reverse_recovery_loss(args.vm, args.il, args.trr, args.qrr)
    except ValueError as e:
        return _err(str(e))

    r["schema"] = SCHEMA_VERSION
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python thermal.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
