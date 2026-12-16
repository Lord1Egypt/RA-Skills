#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""开关节点振铃量化与 RC 缓冲设计（L1/L6），纯标准库。

公式与判据来自 TI SLPA010（Ringing Reduction Techniques for NexFET）原厂应用报告：
  - 80% 电压裕度：Vds 峰值不应超过击穿电压的 80%（25V 管 ≤20V）
  - 寄生电感 L_P = 1/(2π·F_P·√C_P)
  - 最优阻尼 R_snub = 1/(4π·F_P·C_P)（= ½√(L_P/C_P)）
  - C_snub 取 0.5~2×C_P
  - 缓冲损耗 P_snub = ½·C_snub·V²·F_SW
  - 自举/栅极电阻降低振铃峰值但不改变振荡频率，代价是开关损耗增加
  - 测量：短地线差分探头尽量靠近器件；3 英寸地线会人为抬高振铃读数

TI SLVA714 实测（Smart Gate Driver IDRIVE 与 EMI）：
  IDRIVE 10/20mA → 35/65/160MHz 峰值 <0 dBμV/m
  IDRIVE 200/400mA → 28/12 dBμV/m（35/65MHz）
  → 降低驱动电流可显著抑制振铃/EMI，但过慢增加损耗

URL:
  http://www.ti.com/lit/an/slpa010/slpa010.pdf
  https://www.ti.com.cn/cn/lit/an/zhca637/zhca637.pdf
  https://ti.com/lit/SLVA714
"""
import argparse
import json
import math
import sys

SCHEMA_VERSION = 1
VOLTAGE_MARGIN = 0.8   # TI SLPA010：客户通常用 80% 电压裕度


def voltage_margin(v_peak, v_breakdown, margin=VOLTAGE_MARGIN):
    """振铃峰值电压裕度判据：Vpeak <= 0.8 × Vbreakdown。"""
    if v_peak <= 0 or v_breakdown <= 0:
        raise ValueError("峰值电压与击穿电压必须为正")
    allowed = v_breakdown * margin
    ok = v_peak <= allowed
    return {
        "V_peak_V": v_peak,
        "V_breakdown_V": v_breakdown,
        "allowed_V": round(allowed, 3),
        "headroom_V": round(allowed - v_peak, 3),
        "utilization_percent": round(100 * v_peak / v_breakdown, 2),
        "verdict": {
            "item": "开关节点电压裕度",
            "status": "PASS" if ok else "FAIL",
            "reason": ("Vpeak=%.1fV vs 允许 %.1fV（%.0f%%×%.0fV）；%s" % (
                v_peak, allowed, margin * 100, v_breakdown,
                "裕度足够" if ok else "超 80% 裕度——振铃尖峰可能击穿，需优化布局/加缓冲")),
        },
        "source": "TI SLPA010 §1（客户通常用 80% 电压裕度；25V 管不应超过 20V）",
        "caveat": "Vpeak 必须用短地线的差分探头靠近器件测量——3 英寸地线会人为抬高读数（SLPA010 §2）",
    }


def parasitic_inductance(fp_hz, cp_f):
    """L_P = 1/(2π·F_P·√C_P)。F_P=实测振铃频率，C_P=寄生电容（从 CoSS 估）。"""
    if fp_hz <= 0 or cp_f <= 0:
        raise ValueError("振铃频率与寄生电容必须为正")
    # LC 谐振 f = 1/(2π√(LC)) → L = 1/((2πf)²·C)
    # 注：SLPA010 原文在 PDF→文本转换时该分式丢了平方，按物理定义复原；
    #     复原后与原文 step 5 的 R_snub=1/(4πF_P·C_P) 自洽（见 snubber_design 测试）。
    lp = 1.0 / ((2 * math.pi * fp_hz) ** 2 * cp_f)
    return {
        "L_parasitic_H": lp,
        "L_parasitic_nH": round(lp * 1e9, 4),
        "formula": "L_P = 1/((2π·F_P)²·C_P) = 1/((2π×%g)²×%g)" % (fp_hz, cp_f),
        "source": "TI SLPA010 §Optimized Switch-Node Snubber step 2/3（LC 谐振物理定义复原）",
        "caveat": "C_P 取同步管在 VDS=VIN 时的 CoSS（数据手册值随 VDS 变化）",
    }


def snubber_design(fp_hz, cp_f):
    """RC 缓冲：R_snub=1/(4π·F_P·C_P)，C_snub 取 0.5~2×C_P。"""
    if fp_hz <= 0 or cp_f <= 0:
        raise ValueError("振铃频率与寄生电容必须为正")
    r = 1.0 / (4 * math.pi * fp_hz * cp_f)
    lp = parasitic_inductance(fp_hz, cp_f)["L_parasitic_H"]
    r_alt = 0.5 * math.sqrt(lp / cp_f)
    return {
        "R_snub_ohm": round(r, 4),
        "R_snub_alt_ohm": round(r_alt, 4),
        "C_snub_range_F": [round(0.5 * cp_f, 12), round(2 * cp_f, 12)],
        "formula": "R_snub = 1/(4π·F_P·C_P) = ½√(L_P/C_P)",
        "source": "TI SLPA010 §Optimized Switch-Node Snubber step 5",
        "caveat": "板间/负载/输入变化会让最优设计点漂移；留 snubber 焊盘但不贴片可保持成本灵活",
    }


def snubber_loss(c_snub_f, v_swing, f_sw_hz):
    """P_snub = ½·C_snub·V²·F_SW。"""
    if c_snub_f <= 0 or v_swing <= 0 or f_sw_hz <= 0:
        raise ValueError("电容/电压摆幅/开关频率必须为正")
    p = 0.5 * c_snub_f * v_swing ** 2 * f_sw_hz
    return {
        "P_snub_W": round(p, 6),
        "formula": "P_snub = ½·C_snub·V²·F_SW = ½×%g×%g²×%g" % (c_snub_f, v_swing, f_sw_hz),
        "source": "TI SLPA010 §Optimized Switch-Node Snubber (energy loss)",
        "caveat": "缓冲损耗换来的振铃抑制——需在效率与 EMI 间权衡",
    }


def idrive_emi_reference(idrive_ma):
    """TI SLVA714 实测 IDRIVE 与 EMI 峰值参考（35/65/160MHz）。"""
    table = {
        (10, 20): {"MHz35_dBuVm": "<0", "MHz65_dBuVm": "<0", "MHz160_dBuVm": "<0"},
        (20, 40): {"MHz35_dBuVm": 12, "MHz65_dBuVm": "<0", "MHz160_dBuVm": "<0"},
        (50, 100): {"MHz35_dBuVm": 12, "MHz65_dBuVm": "<0", "MHz160_dBuVm": "<0"},
        (200, 400): {"MHz35_dBuVm": 28, "MHz65_dBuVm": 12, "MHz160_dBuVm": "<0"},
        (250, 500): {"MHz35_dBuVm": 30, "MHz65_dBuVm": 15, "MHz160_dBuVm": 5},
    }
    key = (idrive_ma, idrive_ma * 2)
    if key in table:
        row = table[key]
    else:
        # 就近取相邻档，不线性外推（EMI 与布局强相关，外推无意义）
        nearest = min(table, key=lambda k: abs(k[0] - idrive_ma))
        row = table[nearest]
        return {
            "requested": idrive_ma,
            "nearest_measured_tier": list(nearest),
            "data": row,
            "verdict": {"item": "IDRIVE-EMI 参考", "status": "UNVERIFIED",
                        "reason": "非实测档位，只给最近实测档参考，不外推"},
            "source": "TI SLVA714 Table 2-2 (CISPR 25 30-200MHz 实测)",
        }
    return {
        "requested": idrive_ma,
        "measured_tier": list(key),
        "data": row,
        "verdict": {"item": "IDRIVE-EMI 参考", "status": "PASS" if row["MHz35_dBuVm"] == "<0" else "INFO",
                    "reason": "实测档位；降低 IDRIVE 可减小振铃但会增加开关损耗"},
        "source": "TI SLVA714 Table 2-2 (CISPR 25 30-200MHz 实测)",
    }


def main():
    p = argparse.ArgumentParser(description="开关节点振铃量化与缓冲设计 v1.0.0")
    p.add_argument("--calc", required=True,
                   choices=["voltage-margin", "parasitic-L", "snubber-RC", "snubber-loss", "idrive-emi"])
    p.add_argument("--v-peak", type=float); p.add_argument("--v-breakdown", type=float)
    p.add_argument("--fp", type=float, help="实测振铃频率 Hz")
    p.add_argument("--cp", type=float, help="寄生电容 F（同步管 CoSS @ VDS=VIN）")
    p.add_argument("--c-snub", type=float); p.add_argument("--v-swing", type=float)
    p.add_argument("--f-sw", type=float, help="开关频率 Hz")
    p.add_argument("--idrive", type=float, help="驱动电流 mA（源/灌对称档）")
    args = p.parse_args()
    try:
        if args.calc == "voltage-margin":
            if args.v_peak is None or args.v_breakdown is None:
                return _err("voltage-margin 需要 --v-peak --v-breakdown")
            r = voltage_margin(args.v_peak, args.v_breakdown)
        elif args.calc == "parasitic-L":
            if args.fp is None or args.cp is None:
                return _err("parasitic-L 需要 --fp --cp")
            r = parasitic_inductance(args.fp, args.cp)
        elif args.calc == "snubber-RC":
            if args.fp is None or args.cp is None:
                return _err("snubber-RC 需要 --fp --cp")
            r = snubber_design(args.fp, args.cp)
        elif args.calc == "snubber-loss":
            if args.c_snub is None or args.v_swing is None or args.f_sw is None:
                return _err("snubber-loss 需要 --c-snub --v-swing --f-sw")
            r = snubber_loss(args.c_snub, args.v_swing, args.f_sw)
        else:
            if args.idrive is None:
                return _err("idrive-emi 需要 --idrive")
            r = idrive_emi_reference(args.idrive)
    except ValueError as e:
        return _err(str(e))
    r["schema"] = SCHEMA_VERSION
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python ringing.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
