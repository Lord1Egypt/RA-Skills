#!/usr/bin/env python3
"""嵌入式时序计算器：一次算出 + 公式回显 + 合法性判定（带依据）。"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

__version__ = "1.1.4"

HERE = os.path.dirname(os.path.abspath(__file__))
TH = os.path.join(os.path.dirname(HERE), "assets", "thresholds.json")

try:
    import clock_solver
except ImportError:  # 允许从技能根目录以包方式调用
    sys.path.insert(0, HERE)
    import clock_solver

I2C_BUS = {
    # (tr_max ns, Cb_max pF, rate, Rp_max 系数 k, 来源)
    # std/fast/fm+ 都用同一条单调 RC 上升沿公式 Rp(max)=tr/(0.8473×Cb)（UM10204 §7.1，TI SLVA689）
    "std":    (1000, 400, 100e3, 0.8473, "I2C-bus spec UM10204 Rev7.0 标准模式 100kHz：tr<=1000ns、Cb<=400pF，Rp(max)=tr/(0.8473×Cb)（0.8473=ln(0.7/0.3)，TI SLVA689 同式）"),
    "fast":   (300, 400, 400e3, 0.8473, "I2C-bus spec UM10204 Rev7.0 快速模式 400kHz：tr<=300ns、Cb<=400pF，Rp(max)=tr/(0.8473×Cb)；速率上限由 tr 收紧而不是换系数（TI SLVA689）"),
    "fmplus": (120, 550, 1e6, 0.8473, "I2C-bus spec UM10204 Rev7.0 快速+ 1MHz：tr<=120ns、Cb<=550pF，Rp(max)=tr/(0.8473×Cb)；tr/Cb 收紧后自然比 fast 更严（TI SLVA689）"),
    "hs":     (40, 100, 3.4e6, None, "I2C-bus spec UM10204 Rev7.0 高速模式 3.4MHz：上拉为电流源结构，不能用无源 Rp(max)=tr/(0.8473×Cb) 公式，需按 Hs-mode 章节人工核对"),
}


class CalcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def load_th():
    if not os.path.isfile(TH):
        raise CalcError("E_DATA_MISSING", "找不到阈值库 assets/thresholds.json")
    with open(TH, encoding="utf-8") as fh:
        return {t["id"]: t for t in json.load(fh)["thresholds"]}


def verdict(ok, why=""):
    return ("PASS 合法" if ok else "FAIL 不合法") + (("：" + why) if why else "")


def calc_uart(pclk, baud, osr=16):
    """UART 波特率与 BRR。

    2026-12-01 修：原实现把 STM32 的 BRR 当整数分频（round(PCLK/(osr×baud))），
    72MHz/115200 算成 BRR=39、误差 0.16%；而 STM32 的 BRR 是定点寄存器
    （DIV_Mantissa[11:0] + DIV_Fraction[3:0]，OVER8 时 Fraction 为 3 位），
    正确值 BRR=625（USARTDIV=39.0625），误差 0。
    现在两种口径都给：定点寄存器值（误差按它算）与整数分频（AVR UBRR 类设备用）。
    """
    if not math.isfinite(pclk) or not math.isfinite(baud) or pclk <= 0 or baud <= 0:
        raise CalcError("E_ARG", "pclk/baud 必须为有限正数")
    if osr not in (8, 16):
        raise CalcError("E_ARG", "--os 过采样只支持 8 或 16")

    usartdiv = pclk / (osr * baud)
    frac_bits = 4 if osr == 16 else 3
    scale = 1 << frac_bits
    fixed = int(round(usartdiv * scale))       # 定点分频值（×16 或 ×8）
    if fixed == 0:
        raise CalcError("E_RANGE", "分频值为 0：波特率太高或主频太低")
    mant, frac = fixed >> frac_bits, fixed & (scale - 1)

    if osr == 16:
        reg = fixed                            # BRR[15:4]=尾数, BRR[3:0]=小数
        reg_desc = "BRR = %d = 0x%04X（尾数 %d，小数 %d/16）" % (fixed, reg, mant, frac)
    else:
        reg = (mant << 4) | frac               # OVER8：尾数在 [15:4]，小数 3 位在 [2:0]
        reg_desc = ("OVER8：DIV_Mantissa=%d，DIV_Fraction=%d → BRR = 0x%04X"
                    "（尾数在[15:4]，小数 3 位在[2:0]）" % (mant, frac, reg))
    if reg > 0xFFFF:
        raise CalcError("E_RANGE", "BRR=0x%X 超 16 位：波特率太低" % reg)

    div_actual = fixed / scale
    actual = pclk / (osr * div_actual)
    err = abs(actual - baud) / baud * 100

    # 整数分频口径（AVR UBRR / 部分 MCU 的整数分频器），仅作对照，STM32 不适用
    int_div = int(round(usartdiv))
    actual_int = pclk / (osr * int_div) if int_div else 0.0
    err_int = abs(actual_int - baud) / baud * 100 if actual_int else 100.0

    th = load_th()["uart-baud-error"]
    ok = err <= th["value"]
    lines = [
        "USARTDIV = %.4f（PCLK/(%d×Baud)）" % (usartdiv, osr),
        reg_desc,
        "实际波特率 = %.2f（期望 %d），误差 = %.3f%%（上限 %.1f%%）" % (actual, baud, err, th["value"]),
    ]
    if abs(err - err_int) > 1e-9:
        lines.append("对照：整数分频器按 %d 算得 %.2f，误差 %.3f%%（STM32 为定点 BRR，不适用此口径）"
                     % (int_div, actual_int, err_int))
    lines += [
        "公式：USARTDIV = PCLK/(osr×Baud)；BRR = round(USARTDIV×%d)；Actual = PCLK/(osr×(BRR/%d))"
        % (scale, scale),
        "依据：%s（%s）" % (th["label"], th["source"]),
        verdict(ok, "误差 %.3f%% %s %s%%——%s" % (
            err, "<=" if ok else ">", th["value"],
            "可用" if ok else "会误码：换 HSE/晶振、降波特率或选可整除主频")),
    ]
    return ok, lines


def calc_timer(pclk, freq=None, psc=None, arr=None):
    if pclk <= 0:
        raise CalcError("E_ARG", "pclk 必须为正数")
    if freq is not None and psc is None and arr is None:
        if freq <= 0:
            raise CalcError("E_ARG", "freq 必须为正数")
        div_total = pclk / freq
        if div_total < 1:
            raise CalcError("E_RANGE", "目标频率 %gHz 高于时钟 %gHz" % (freq, pclk))
        recs = []
        for psc_c in [0, 1, 7, 15, 31, 63, 71, 99, 127, 255, 719, 999, 1439, 7199, 35999, 65535]:
            arr_c = round(div_total / (psc_c + 1)) - 1
            if 0 <= arr_c <= 65535:
                actual = pclk / ((psc_c + 1) * (arr_c + 1))
                err = abs(actual - freq) / freq * 100
                recs.append((psc_c, arr_c, actual, err))
        if not recs:
            raise CalcError("E_RANGE", "PCLK=%g 无法用 16 位 PSC/ARR 近似 %gHz" % (pclk, freq))
        recs.sort(key=lambda r: (r[3], -r[0]))
        lines = ["推荐组合（误差升序，前 5 组）："]
        for psc_c, arr_c, actual, err in recs[:5]:
            lines.append("  PSC=%-6d ARR=%-6d 实际=%.4f Hz 误差=%.4f%%" % (psc_c, arr_c, actual, err))
        lines += [
            "公式：F = PCLK/((PSC+1)×(ARR+1))",
            "提示：APB 分频>1 时定时器时钟 = PCLK×2（别拿 APB 外设时钟直接算）",
            "提示：改 ARR 后新周期下个更新事件才生效（软触发 EGR 立即同步）",
            "依据：通用定时器时基单元（STM32 RM0090/RM0440）",
        ]
        return True, lines
    if psc is not None and arr is not None:
        if psc < 0 or arr < 0 or psc > 65535 or arr > 65535:
            raise CalcError("E_RANGE", "PSC/ARR 均 0-65535")
        f = pclk / ((psc + 1) * (arr + 1))
        return True, [
            "输出频率 = %.4f Hz，周期 = %.6g s" % (f, 1 / f if f else float("inf")),
            "公式：F = PCLK/((PSC+1)×(ARR+1)) = %g/(%d×%d)" % (pclk, psc + 1, arr + 1),
        ]
    raise CalcError("E_ARG", "反向用 --freq；正向用 --psc --arr")


def calc_i2c_rp(bus, cb, vdd=3.3):
    if bus not in I2C_BUS:
        raise CalcError("E_ARG", "bus 取值：%s" % ", ".join(I2C_BUS))
    tr_max, cb_max, _rate, k, src = I2C_BUS[bus]
    if k is None:
        raise CalcError(
            "E_UNSUPPORTED",
            "Hs-mode（3.4MHz）为电流源上拉，不能用无源上拉公式 Rp(max)=tr/(0.8473×Cb) 判定；"
            "请按 I2C-bus spec UM10204 Hs-mode 章节核对电流源、Rp 与 Cb 要求（本工具不自动计算该模式）")
    if cb <= 0:
        raise CalcError("E_ARG", "cb（总线电容 pF）必须为正数")
    if cb > cb_max:
        return False, [
            "FAIL 总线电容 %gpF 超出上限 %dpF" % (cb, cb_max),
            "依据：%s" % src,
            "对策：缩短走线/减少挂载/降速率——电容超标时任何上拉都救不回来",
        ]
    rp_max = tr_max * 1e-9 / (k * cb * 1e-12)
    rp_min = (vdd - 0.4) / 0.003
    std_vals = [1000, 1500, 2200, 3300, 4700, 6800, 10000]
    recs = [v for v in std_vals if rp_min <= v <= rp_max]
    return bool(recs), [
        "Rp_max = tr/(k×Cb) = %dns/(%.4g×%gpF) = %.2f kΩ" % (tr_max, k, cb, rp_max / 1000),
        "Rp_min = (VDD-0.4V)/3mA = %.0f Ω（VDD=%gV）" % (rp_min, vdd),
        "合法区间：%.0f Ω ~ %.2f kΩ" % (rp_min, rp_max / 1000),
        "推荐标准阻值：%s" % ("、".join("%gk" % (v / 1000) for v in recs) if recs else "无（区间过窄）"),
        "公式：Rp_max = tr_max/(0.8473×Cb)（std/fast/fm+ 同一 RC 上升沿式；hs 为电流源上拉，本工具抛 E_UNSUPPORTED）",
        "依据：%s" % src,
        verdict(bool(recs), "区间%s" % ("存在标准阻值可选" if recs else "过窄")),
    ]


def calc_can(clk, baud, sp=87.5, family="bxcan"):
    if clk <= 0 or baud <= 0:
        raise CalcError("E_ARG", "clk/baud 必须为正数")
    # 家族口径：bxCAN（F1/F4/F0/G0/L 经典）每位最多 25 TQ（TSEG1<=16/TSEG2<=8）；
    # FDCAN（G4/H7 等）宽得多（TSEG1<=256/TSEG2<=128）。
    if family == "fdcan":
        tq_max, seg1_max, seg2_max, warn = 385, 256, 128, None
    else:
        tq_max, seg1_max, seg2_max = 25, 16, 8
        warn = ("提示 按 bxCAN 口径（每位最多 25 TQ，TSEG1<=16/TSEG2<=8）；"
                "G4/H7 等 FDCAN 可到 385 TQ——用 --family fdcan 解锁宽口径")
    tq_total = round(clk / baud)
    if tq_total < 8:
        raise CalcError("E_RANGE", "每位仅 %d TQ（CAN 需 ≥8）" % tq_total)
    if tq_total > 512:
        raise CalcError("E_RANGE", "每位 %d TQ 过大（>512）" % tq_total)
    # 正解：遍历 BRP 找"波特率精确整数解"的 TQ 总数 t，再对每个 t 枚举全部
    # 合法 (seg1, seg2)，优先落在 75-87.5% 窗内且最接近目标，否则取最接近的合法点。
    lo = load_th()["can-sp-low"]["value"]
    hi = load_th()["can-sp-high"]["value"]
    candidates = []  # (窗内?, 与目标偏差, brp, t, seg1, seg2, 实际采样点)
    for brp in range(1, 256):
        tq_f = clk / (brp * baud)
        if abs(tq_f - round(tq_f)) > 1e-9:
            continue
        t = int(round(tq_f))
        if not 8 <= t <= tq_max:
            continue
        for seg1 in range(1, min(seg1_max, t - 2) + 1):
            seg2 = t - 1 - seg1
            if not 1 <= seg2 <= seg2_max:
                continue
            actual_sp = (1 + seg1) / t * 100
            in_window = lo <= actual_sp <= hi
            candidates.append((0 if in_window else 1, abs(actual_sp - sp),
                               brp, t, seg1, seg2, actual_sp))
    if not candidates:
        hint = ("（bxCAN 每位最多 25 TQ——若用 G4/H7 等 FDCAN，加 --family fdcan 重试）"
                if family != "fdcan" else "（FDCAN 口径下仍无解）")
        raise CalcError("E_RANGE",
                        "1-256 分频内找不到波特率整数解且满足 TQ<=%d/seg1<=%d/seg2<=%d 的分配 %s"
                        % (tq_max, seg1_max, seg2_max, hint))
    _, _, brp, t, seg1, seg2, actual_sp = min(candidates, key=lambda c: (c[0], c[1]))
    actual_baud = clk / (brp * t)
    baud_err = abs(actual_baud - baud) / baud * 100
    th = load_th()
    ok_sp = lo <= actual_sp <= hi
    ok_baud = baud_err <= 2.0
    lines = [
        "TQ 总数 = %d（BRP=%d）→ 实际波特率 %.4f（期望 %d，误差 %.4f%%）" % (t, brp, actual_baud, baud, baud_err),
        "段分配：SYNC=1、Prop+Ph1=%d、Ph2=%d（TQ<=%d、TSEG1<=%d、TSEG2<=%d）"
        % (seg1, seg2, tq_max, seg1_max, seg2_max),
        "采样点 = %.1f%%（目标 %.1f%%，合法窗 %.0f-%.1f%%）" % (actual_sp, sp, lo, hi),
        "公式：SamplePoint=(1+TSEG1)/TQ_total×100%；F_baud=CLK/(BRP×TQ_total)",
        "依据：%s" % th["can-sp-low"]["source"],
    ]
    if warn:
        lines.append(warn)
    if not ok_sp:
        lines.append("说明：在 %s 段约束下已取最接近目标的合法点；再提高采样点需换 FDCAN（--family fdcan）或调整主频/波特率"
                     % family)
    lines.append(verdict(ok_sp and ok_baud, "采样点%s、波特率误差%s" % (
        "在窗内" if ok_sp else "出窗", " ≤2%" if ok_baud else " >2%")))
    return ok_sp and ok_baud, lines


def calc_adc_rad(ts, fadc, nbits=12, cs_pf=8.0, radc_ohm=0.0):
    if ts <= 0 or fadc <= 0:
        raise CalcError("E_ARG", "ts/fadc 必须为正数")
    if not 6 <= nbits <= 24:
        raise CalcError("E_ARG", "nbits 6-24")
    if cs_pf <= 0 or radc_ohm < 0:
        raise CalcError("E_ARG", "cs 必须为正、radc 不能为负")
    ts_sec = ts / fadc
    # ST datasheet 口径：Rsrc_max = ts/(Cadc×ln(2^(N+2))) − Radc（整定到 1/4 LSB）
    k = math.log(2 ** (nbits + 2))
    r_no_radc = ts_sec / ((cs_pf * 1e-12) * k)
    r_max = r_no_radc - radc_ohm
    if radc_ohm > 0:
        radc_line = "已扣片内 Radc = %.0f Ω：Rsrc_max = %.1f kΩ − %.1f kΩ = %.1f kΩ（负值按 0 处理）" % (
            radc_ohm, r_no_radc / 1000, radc_ohm / 1000, max(r_max, 0.0) / 1000)
    else:
        radc_line = "未扣 Radc：Rsrc_max = %.1f kΩ（片内 RADC 未计入，用 --radc 可按目标芯片 datasheet 扣减）" % (r_no_radc / 1000)
    return True, [
        "采样时间 = %g cycles / %g Hz = %.1f ns" % (ts, fadc, ts_sec * 1e9),
        "建立系数 k = ln(2^(N+2)) = %.2f（%d 位整定到 1/4 LSB，ST datasheet 口径）" % (k, nbits),
        radc_line,
        "公式：Rsrc_max = ts/(Cs×ln(2^(N+2))) − Radc，Cs 按 %gpF" % cs_pf,
        "依据：%s" % load_th()["adc-fs-clamp"]["source"],
        "提示：源阻抗超限时——加运放缓冲/增大 ts/降 ADC 时钟；具体 Cs 与 Radc 以目标芯片 datasheet 为准",
    ]


def calc_rc(r=None, c=None, fc=None):
    if r is not None and c is not None:
        return True, [
            "截止频率 fc = %.6g Hz" % (1 / (2 * math.pi * r * c)),
            "公式：fc = 1/(2πRC)，R=%g C=%g" % (r, c),
            "依据：一阶 RC 低通 -3dB 定义",
        ]
    if fc is not None and c is not None:
        r = 1 / (2 * math.pi * fc * c)
        return True, [
            "电阻 R = %.6g Ω" % r,
            "公式：R = 1/(2π×fc×C)，fc=%g C=%g" % (fc, c),
            "依据：一阶 RC 低通 -3dB 定义",
            "提示：用 E24 标称值就近取后反算实际 fc",
        ]
    raise CalcError("E_ARG", "用 --r --c 算 fc，或 --fc --c 反推 R")


def calc_spi(fclk, div):
    if div <= 0:
        raise CalcError("E_ARG", "div 必须为正")
    div_i = int(round(div))
    f = fclk / div_i
    lines = ["SCK = %.6g Hz" % f, "公式：SCK = FCLK/%d" % div_i]
    if not (float(div).is_integer() and div_i & (div_i - 1) == 0):
        lines.append("FAIL %g 不是 2 的幂——多数 SPI 只支持 2^n 分频（2/4/.../256）" % div)
        return False, lines
    lines.append("PASS 2^n 分频合法")
    return True, lines


def calc_nyquist(fs, fbw):
    if fs <= 0 or fbw <= 0:
        raise CalcError("E_ARG", "fs/fbw 必须为正数")
    ratio = fs / fbw
    ok = ratio >= 2.0
    return ok, [
        "fs/fbw = %.2f 倍" % ratio,
        "Nyquist 要求：fs ≥ 2×fbw = %g Hz" % (2 * fbw),
        "工程建议 5-10 倍（抗混叠+重建质量）",
        "依据：%s" % load_th()["nyquist-margin"]["source"],
        verdict(ok, "%.2f 倍%s" % (ratio, "，过 Nyquist" if ok else "，必混叠")),
    ]


def calc_i2c_time(bus, nbytes):
    if bus not in I2C_BUS:
        raise CalcError("E_ARG", "bus 取值：%s" % ", ".join(I2C_BUS))
    if nbytes <= 0:
        raise CalcError("E_ARG", "bytes 必须为正数")
    rate = I2C_BUS[bus][2]
    bits = (nbytes + 1) * 9 + 2
    t = bits / rate
    return True, [
        "传输耗时 ≈ %.2f µs（%s，%d 数据字节+地址+启停）" % (t * 1e6, bus, nbytes),
        "公式：t = ((n+1)×9+2)/f_bus，f_bus=%g" % rate,
        "依据：I2C-bus spec Rev7.0 帧结构（每字节 9 位含 ACK）",
        "提示：多从机轮询时用此值估算实时性余量",
    ]


def calc_deadtime(fsw, dt):
    if fsw <= 0 or dt <= 0:
        raise CalcError("E_ARG", "fsw/dt 必须为正数")
    if dt > 1e-3:
        raise CalcError("E_UNIT", "--dt 单位是秒，收到 %g 看起来是 ns/µs；500ns 写 500e-9" % dt)
    period = 1 / fsw
    ratio = dt / period * 100
    th = load_th()["deadtime-ratio"]
    ok = ratio <= th["value"]
    return ok, [
        "开关周期 = %.2f µs，死区占比 = %.2f%%（提示级阈值 %.0f%%）" % (period * 1e6, ratio, th["value"]),
        "有效占空比压缩：每边损失 %.2f%%" % (ratio / 2),
        "公式：ratio = dt/(1/fsw)×100%（--fsw 单位 Hz，--dt 单位 s）",
        "依据：%s" % th["source"],
        verdict(ok, "占比 %.2f%%" % ratio)
        + "；死区与 SVPWM/有效矢量时间的深水区配合 → 转电机控制专家",
    ]


def calc_fpga_uart(clk, baud):
    if clk <= 0 or baud <= 0:
        raise CalcError("E_ARG", "clk/baud 必须为正数")
    div = clk / baud
    n = round(div)
    if n == 0:
        raise CalcError("E_RANGE", "分频值=0：波特率过高")
    actual = clk / n
    err = abs(actual - baud) / baud * 100
    th = load_th()["uart-baud-error"]
    ok = err <= th["value"]
    frac = div - int(div)
    lines = [
        "整数分频 N = %d（理想 %.4f）" % (n, div),
        "实际波特率 = %.2f，误差 = %.3f%%" % (actual, err),
        "公式：N = round(CLK/Baud)；Baud = CLK/N",
    ]
    if abs(frac) > 1e-9:
        lines.append("提示：理想分频 %.4f 非整数，小数部分 %.3f——整数分频有固有误差" % (div, frac))
        if abs(frac) > 0.02:
            lines.append("提示：可考虑分数分频（小数控分频）或换时钟频率让 N 整除")
    lines += [
        "依据：%s" % th["source"],
        verdict(ok, "误差 %.3f%%" % err),
    ]
    return ok, lines


def calc_fpga_slack(tclk, tco, tlogic, troute, tsu):
    period = tclk
    total = tco + tlogic + troute + tsu
    slack = period - total
    th = load_th()
    ok = slack >= th["fpga-slack-ok"]["value"]
    fmax = 1000.0 / total if total > 0 else float("inf")
    lines = [
        "数据路径总延时 = Tco+Tlogic+Troute+Tsu = %.2f ns" % total,
        "Slack = Tclk - 总延时 = %.2f - %.2f = %.2f ns" % (period, total, slack),
        "理论 Fmax = %.1f MHz（1/总延时）" % fmax,
        "公式：slack = Tclk - (Tco+Tlogic+Troute+Tsu)",
        "依据：%s" % th["fpga-slack-ok"]["source"],
    ]
    if ok and slack < th["fpga-slack-warn"]["value"]:
        lines.append("WARN 裕量 <%.1f ns：PVT 跨角漂移风险，建议关键路径加约束/流水" % th["fpga-slack-warn"]["value"])
    lines.append(verdict(ok, "slack %.2f ns" % slack))
    return ok, lines


def calc_fpga_pwm(clk, fpwm):
    if clk <= 0 or fpwm <= 0:
        raise CalcError("E_ARG", "clk/fpwm 必须为正数")
    counts = clk / fpwm
    bits = math.log2(counts) if counts > 0 else 0
    ok = counts >= 256
    lines = [
        "每 PWM 周期计数 = %.1f（CLK/%g）" % (counts, fpwm),
        "理论位深 = %.2f 位（2^%.2f）" % (bits, bits),
        "公式：counts = CLK/fpwm；bits = log2(counts)",
    ]
    if ok:
        lines.append("PASS ≥8 位（256 级）：占空比分辨率可接受")
    else:
        lines.append("FAIL <8 位：占空比只有 %d 级，会出现台阶/啸叫——降 fpwm 或升 clk" % int(counts))
    lines.append("提示：电机用中心对齐（计数上下）时有效位深再除 2，深度配合转电机专家")
    return ok, lines


def calc_wdg(clk, presc, reload):
    """看门狗超时：Tout = (presc × reload) / clk（IWDG 口径）

    2026-12-01 加合法性校验：IWDG 的 PR 只能是 4/8/16/…/256（2 的幂），
    RLR 是 12 位（1–4095）。原实现照单全收，presc=100、reload=8000 都能算出个数，
    但这两个值在 STM32 上根本写不进寄存器。
    """
    if clk <= 0 or presc <= 0 or reload <= 0:
        raise CalcError("E_ARG", "clk/presc/reload 必须为正数")
    if presc not in (4, 8, 16, 32, 64, 128, 256):
        raise CalcError("E_RANGE", "presc=%g 非法：IWDG 预分频只能取 4/8/16/32/64/128/256" % presc)
    if reload > 4095:
        raise CalcError("E_RANGE", "reload=%g 超 12 位（RLR 最大 4095），需加大 presc" % reload)
    tout = presc * reload / clk
    lines = [
        "超时时间 = %.3f s（%.1f ms）" % (tout, tout * 1000),
        "公式：Tout = Presc × Reload / Clk = %g × %d / %g" % (presc, reload, clk),
        "提示：喂狗周期必须 < 超时的 60%%（留双倍裕量防任务抖动）；喂狗点放在主循环，别放定时器中断（中断卡死时看门狗救不了）",
        "提示：窗口看门狗（WWDG）还需计数窗口下限，避开喂太早复位",
        "提示：LSI 实际 30–50kHz（datasheet 给 40kHz 标称），按 ±20%% 留裕量再核一遍",
        "依据：IWDG 通式（STM32 RM0090/RM0440，LSI 40kHz 口径）",
    ]
    return True, lines


def calc_pll(clkin, m, n, p, vcomin=100e6, vcomax=200e6):
    """PLL 输出：f_vco = clkin/m×n；f_out = f_vco/p（STM32 主 PLL 口径）"""
    if clkin <= 0 or m <= 0 or n <= 0 or p <= 0:
        raise CalcError("E_ARG", "参数必须为正数")
    fvco = clkin / m * n
    fout = fvco / p
    ok_vco = vcomin <= fvco <= vcomax
    lines = [
        "VCO = Clkin/M×N = %g/%d×%d = %.3f MHz" % (clkin / 1e6, m, n, fvco / 1e6),
        "输出 = VCO/P = %.3f MHz（P=%d）" % (fout / 1e6, p),
        "VCO 合法窗：%.0f ~ %.0f MHz" % (vcomin / 1e6, vcomax / 1e6),
        "公式：f_VCO = Clkin/M×N；f_out = f_VCO/P",
        "提示：M 取值让 Clkin/M 落在 1~2MHz（spec 推荐输入范围）；P 从 {2,4,6,8} 里选（部分家族支持奇数）",
        "依据：STM32 RM0090（F4）/RM0440（G4）主 PLL 通式，VCO 窗以目标芯片 datasheet 为准",
        verdict(ok_vco, "VCO %.1f MHz %s 窗" % (fvco / 1e6, "在" if ok_vco else "出")),
    ]
    return ok_vco, lines


E24_VALUES = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
              3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]


def e24_nearest(value):
    """任意数量级就近取 E24 标称值。"""
    if value <= 0:
        return value
    mag = 10 ** math.floor(math.log10(value))
    return min(E24_VALUES, key=lambda v: abs(v * mag - value)) * mag


def calc_divider(vin, vout, current_ua=None):
    """分压电阻：无电流时 R2=10k 基准；给电流时 R_total=Vin/I、R1/R2 分别由电流定。"""
    if vin <= 0 or vout <= 0:
        raise CalcError("E_ARG", "vin/vout 必须为正数")
    if vout >= vin:
        raise CalcError("E_ARG", "vout 必须 < vin（分压只会降压）")
    if current_ua is not None and current_ua <= 0:
        raise CalcError("E_ARG", "分压电流必须为正数")
    ratio = vout / vin
    lines = ["分压比 = Vout/Vin = %.4f（%.1f%%）" % (ratio, ratio * 100)]
    if current_ua:
        i_a = current_ua * 1e-6
        r_total = vin / i_a
        r1 = (vin - vout) / i_a
        r2 = vout / i_a
        r1_std = e24_nearest(r1)
        r2_std = e24_nearest(r2)
        vout_std = vin * r2_std / (r1_std + r2_std)
        err = abs(vout_std - vout) / vout * 100
        i_std = vin / (r1_std + r2_std) * 1e6
        lines += [
            "给定电流 %gµA：R_total = Vin/I = %.1f kΩ；R1 = (Vin-Vout)/I = %.1f kΩ；R2 = Vout/I = %.1f kΩ"
            % (current_ua, r_total / 1000, r1 / 1000, r2 / 1000),
            "E24 就近：R1 = %.1f kΩ、R2 = %.1f kΩ（各自取标称后复算）" % (r1_std / 1000, r2_std / 1000),
            "用标称值复算：Vout' = %.4f V（误差 %.2f%%），分压电流 ≈ %.1f µA" % (vout_std, err, i_std),
            "公式：R_total=Vin/I；R2=Vout/I；R1=(Vin-Vout)/I",
        ]
    else:
        # 未给电流：R2=10k 基准，R1=R2×(Vin-Vout)/Vout
        r2 = 10000.0
        r1 = r2 * (vin - vout) / vout
        r1_std = e24_nearest(r1)
        vout_std = vin * r2 / (r1_std + r2)
        err = abs(vout_std - vout) / vout * 100
        lines += [
            "未给分压电流，按 R2=10k 基准：R1 = R2×(Vin-Vout)/Vout = %.1f Ω → E24 就近 %.1f kΩ"
            % (r1, r1_std / 1000),
            "用标称值复算：Vout' = %.4f V（误差 %.2f%%）" % (vout_std, err),
            "公式：Vout = Vin×R2/(R1+R2)；R1 = R2×(Vin-Vout)/Vout",
        ]
    lines += [
        "提示：高阻分压省电但噪声大，ADC 采样口记得核对源阻抗（用 adc-rad）；采样保持电流会让高阻分压读数偏低",
        "依据：电阻分压通式 + E24 标称系列",
    ]
    return True, lines


def calc_ntc(r25, beta, temp_c):
    """NTC 测温：Beta 公式双向。给 temp → 阻值；电阻对温度校准用"""
    if r25 <= 0 or beta <= 0:
        raise CalcError("E_ARG", "r25/beta 必须为正数")
    t0 = 298.15  # 25°C
    t = temp_c + 273.15
    r = r25 * math.exp(beta * (1 / t - 1 / t0))
    lines = [
        "%g°C 时 NTC 阻值 = %.1f Ω（R25=%g，Beta=%g）" % (temp_c, r, r25, beta),
        "公式：R(T) = R25 × exp(Beta×(1/T − 1/T0))，T 开尔文",
        "提示：Beta 公式 ±1°C 量级精度；要 ±0.1°C 用 Steinhart-Hart 三系数",
        "提示：ADC 分压采样建议 NTC 放下臂（R25 与固定电阻分压），高温段分辨率更好；配合 adc-rad 查源阻抗",
        "依据：Beta（两参数）模型， datasheet 通常给 25/50/85°C 两点 Beta",
    ]
    return True, lines


def calc_rc_settle(r, c, nbits=10):
    """RC 建立时间：到 n 位精度需 ~0.693×(n+1)×RC（2^-n 残差口径 0.693×n×RC，取保守）"""
    if r <= 0 or c <= 0:
        raise CalcError("E_ARG", "r/c 必须为正数")
    tau = r * c
    t = math.log(2 ** nbits) * tau  # n bits → ln(2^n) τ
    lines = [
        "τ = RC = %.3g s（%.3g µs）" % (tau, tau * 1e6),
        "到 %d 位精度（残差 2^-%d）需 t ≈ %.2f τ = %.3g s（%.3g µs）" % (nbits, nbits, math.log(2**nbits), t, t * 1e6),
        "公式：t_settle = ln(2^nbits) × RC",
        "提示：采样链路（分压+RC+ADC）要保证采样窗 ≥ 此值的 5 倍；与 adc-rad 联查源阻抗",
        "依据：RC 阶跃响应 e^(-t/RC) 通式",
    ]
    return True, lines


def calc_ppm(base_hz, ppm):
    """晶振频率漂移与波特率影响"""
    if base_hz <= 0:
        raise CalcError("E_ARG", "base_hz 必须为正数")
    drift = base_hz * ppm / 1e6
    lines = [
        "漂移 = ±%g Hz（%g MHz × %g ppm）" % (drift, base_hz / 1e6, ppm),
        "对波特率的影响：同数量级 %g ppm → UART 误差 ±%.4f%%" % (ppm, ppm / 1e4),
        "公式：Δf = f × ppm/1e6",
        "提示：双端通信两端各 ±ppm，最坏叠加 2×ppm——HSI ±1%%=10000ppm 直接爆 UART 2%% 限（呼应 pitfalls rcc-hsi-uart）",
        "提示：常见晶振 ±20ppm，TCXO ±2ppm，HSI/RCO ±0.5%%~1%%",
        "依据：频率漂移通式；UART 2%% 上限见 uart 计算器",
    ]
    return True, lines


def calc_fpga_i2c(clk_mhz, clk_div, i2c_rate=100e3):
    """FPGA 行为级 I2C：CLK(MHz) 与半位分频数 → SCL 频率（每半位计 clk_div 个时钟）"""
    if clk_mhz <= 0 or clk_div <= 0:
        raise CalcError("E_ARG", "clk_mhz/clk_div 必须为正数")
    scl = clk_mhz * 1e6 / (clk_div * 2)
    err = abs(scl - i2c_rate) / i2c_rate * 100
    half_us = clk_div / (clk_mhz * 1e6) * 1e6
    ok = err <= 10.0  # I2C 同步协议时钟容忍度高，10% 提示线
    return ok, [
        "SCL = CLK/(clk_div×2) = %g MHz/(%g×2) = %.4g Hz（目标 %.4g，误差 %.1f%%）"
        % (clk_mhz, clk_div, scl, i2c_rate, err),
        "半位时间 = %.2f µs（高/低各半）" % half_us,
        "公式：SCL = CLK/(clk_div×2)；行为级实现每半位计数 clk_div",
        "提示：行为级仿真够用，上板要顾 SCL 上升沿（开漏+上拉，RC 由 i2c-rp 算）",
        "依据：I2C 协议时钟由主控产生、误差容忍度高于 UART（同步位采样）",
        verdict(ok, "SCL 误差 %.1f%%" % err),
    ]


def calc_fpga_debounce(clk, ms, stages=2):
    """按键/信号消抖：移位寄存器级数与计数器宽度两种实现"""
    if clk <= 0 or ms <= 0:
        raise CalcError("E_ARG", "clk/ms 必须为正数")
    cycles = clk * ms / 1000.0
    cnt_bits = math.ceil(math.log2(cycles + 1)) if cycles > 1 else 1
    lines = [
        "消抖窗口 %g ms = %g 个时钟周期" % (ms, cycles),
        "实现一（计数器）：%d 位计数器 + 采样标志" % cnt_bits,
        "实现二（移位寄存器）：连续 %d 个采样一致才翻转——要覆盖 %g ms 需 %d 级（1 级 1 采样，采样率=CLK）" % (stages, ms, int(cycles)),
        "公式：cycles = CLK × T_debounce",
        "提示：机械按键典型 5-20ms；移位寄存器法面积大但无计数器进位时序压力",
        "依据：同步消抖通式（采样须先过 2 级触发器防亚稳态——这个坑在 pitfalls fpga 类）",
    ]
    return True, lines


def calc_fpga_cdc(toggle_rate_mhz=100):
    """跨时钟域检查单：数据宽度 vs 同步器需求（提示级，配 pitfalls fpga 类）"""
    lines = [
        "CDC（跨时钟域）检查单：",
        "1. 单 bit 控制信号 → 2 级触发器同步器（防亚稳态）；快→慢域用打拍+边沿检测",
        "2. 多 bit 数据总线 → 禁止直接同步！用握手（req/ack）或异步 FIFO（格雷码指针）",
        "3. 计数器跨域 → 格雷码（相邻只变 1 位）",
        "4. 复位：每个时钟域独立异步复位、同步释放（async assert, sync de-assert）",
        "5. 门控时钟/行波计数器 → CDC 工具（如 Vivado report_cdc）必查",
        "公式：无统一公式，纪律清单——MTBF ∝ e^(t_meta/τ)，两级同步器够用绝大多数场景",
        "依据：CDC 设计通则（Cummings 经典论文系列：Clock Domain Crossing）",
    ]
    return True, lines


def calc_fpga_uart_fifo(tx_rate_bps, read_rate_bps, burst_bytes, fifo_depth):
    """FPGA UART 收包 FIFO 溢出检查：突发写入 vs 下游读速"""
    if tx_rate_bps <= 0 or fifo_depth <= 0:
        raise CalcError("E_ARG", "tx_rate_bps/fifo_depth 必须为正数")
    # 下游每秒读走 read_rate_bps/10 字节；突发 burst_bytes 写入需要排空时间
    in_rate = tx_rate_bps / 10.0
    out_rate = read_rate_bps / 10.0
    if out_rate >= in_rate:
        steady_ok = True
        steady = "稳态不积压（读速 ≥ 写速）"
    else:
        steady_ok = False
        steady = "稳态积压 %.0f 字节/秒——FIFO 深度再大也会溢出，必须提读速或流控" % (in_rate - out_rate)
    drain = burst_bytes / out_rate if out_rate else float("inf")
    ok = steady_ok and burst_bytes <= fifo_depth
    return ok, [
        "写入速率 = %.0f 字节/s，读出速率 = %.0f 字节/s" % (in_rate, out_rate),
        "稳态：%s" % steady,
        "突发 %d 字节：排空需 %.2f ms；FIFO 深度 %d %s"
        % (burst_bytes, drain * 1000, fifo_depth, "够" if burst_bytes <= fifo_depth else "不够（突发即溢出）"),
        "公式：稳态条件 out_rate ≥ in_rate；突发条件 burst ≤ depth；排空 t = burst/out_rate",
        "提示：FIFO 读空/写满标志要跨时钟域时用格雷码指针（CDC 纪律，见 fpga-cdc）",
        "依据：异步 FIFO 容量设计通式（Cummings：Simulation and Synthesis Techniques for Asynchronous FIFO）",
        verdict(ok, "FIFO 容量与速率匹配"),
    ]


def calc_esp32_clk(div=None, target=None):
    """ESP32 外设时钟速查：APB 80MHz 起步，分频得目标"""
    apb = 80e6
    th = load_th()["esp32-apb-clk"]
    lines = ["ESP32 经典款 APB 外设时钟 = 80 MHz（SDK 常量，多数外设按此推导）"]
    if target is not None and target > 0:
        div = apb / target
        lines.append("目标 %g Hz → 分频系数 = 80M/target = %.4f" % (target, div))
        if abs(div - round(div)) < 1e-6:
            n = int(round(div))
            lines.append("PASS 整除：分频 %d，实际 %.6g Hz（零误差）" % (n, apb / n))
            return True, lines
        n = round(div)
        actual = apb / n
        err = abs(actual - target) / target * 100
        lines.append("非整除：最近整数分频 %d → 实际 %.6g Hz，误差 %.3f%%" % (n, actual, err))
        lines.append("提示：ESP32 外设时钟多路可选（80/160/240MHz CPU 分频），换时钟源可能整除——此处仅按 80M APB 口径")
        lines.append("依据：%s" % th["source"])
        return True, lines
    if div is not None and div > 0:
        f = apb / div
        lines.append("分频 %g → %.6g Hz" % (div, f))
        return True, lines
    lines.append("速查：80M/1=80M（默认）、/2=40M、/4=20M、/5=16M、/8=10M、/10=8M、/16=5M、/20=4M、/40=2M、/80=1M")
    lines.append("依据：%s" % th["source"])
    return True, lines


def calc_rp2040_uart(clk_peri, baud):
    """RP2040 UART divider：BAUDDIV = clk_peri/(16×baud)，IBRD 16 位整数 + FBRD 6 位小数（1/64 步进）。"""
    if clk_peri <= 0 or baud <= 0:
        raise CalcError("E_ARG", "clk_peri/baud 必须为正数")
    div_ideal = clk_peri / (16 * baud)
    ibrd = int(div_ideal)
    frac = div_ideal - ibrd
    fbrd = int(round(frac * 64))
    carry = fbrd == 64
    if carry:
        # FBRD 只有 6 位（0-63）：四舍五入到 64 时向 IBRD 进位
        ibrd += 1
        fbrd = 0
    if ibrd > 0xFFFF:
        raise CalcError("E_RANGE", "IBRD=%d 超 16 位（clk_peri 过高或 baud 过低）" % ibrd)
    div_used = ibrd + fbrd / 64.0
    if div_used <= 0:
        raise CalcError("E_RANGE", "BAUDDIV=0：波特率过高")
    actual = clk_peri / (16 * div_used)
    err = abs(actual - baud) / baud * 100
    th = load_th()["uart-baud-error"]
    ok = err <= th["value"]
    lines = [
        "BAUDDIV 理想 = %.4f（整数部分 %d，小数 %.4f）" % (div_ideal, int(div_ideal), frac),
        "FBRD = round(小数×64) = %d%s → IBRD=%d、FBRD=%d、实际分频 %.4f"
        % (fbrd, "（四舍五入到 64，已向 IBRD 进位）" if carry else "", ibrd, fbrd, div_used),
        "实际波特率 = %.2f（期望 %g，误差 %.3f%%）" % (actual, baud, err),
        "公式：BAUDDIV = clk_peri/(16×baud) = IBRD + FBRD/64；IBRD 16 位整数、FBRD 6 位小数（0-63）",
        "依据：%s（%s）" % (th["label"], th["source"]),
        verdict(ok, "误差 %.3f%% %s 2%%" % (err, "<=" if ok else ">")),
    ]
    return ok, lines


def calc_pwm_dim(clk, fpwm):
    """PWM 调光分辨率：counts 与位深，<8 位判不合法（可见台阶）"""
    if clk <= 0 or fpwm <= 0:
        raise CalcError("E_ARG", "clk/fpwm 必须为正数")
    counts = clk / fpwm
    bits = math.log2(counts) if counts > 0 else 0
    th = load_th()["pwm-resolution-min"]
    ok = bits >= th["value"]
    return ok, [
        "每周期计数 = %.0f，分辨率 = %.2f 位（%d 级）" % (counts, bits, int(2 ** bits) if bits < 20 else 10 ** 6),
        "公式：bits = log2(CLK/fpwm)",
        "依据：%s（%s）" % (th["label"], th["source"]),
        verdict(ok, "%.2f 位 %s %d 位下限%s" % (
            bits, ">=" if ok else "<", int(th["value"]),
            "，呼吸灯/调光平滑" if ok else "——可见台阶：升 CLK 或降 fpwm")),
    ]


def calc_ws2812(t0h, t1h, t0l=None, t1l=None):
    """WS2812 位时序：高电平必查（T0H≈300ns/T1H≈800ns），低电平给了才查。"""
    th = load_th()["ws2812-timing-tolerance"]
    tol = th["value"]
    ok0 = abs(t0h - 300) <= tol
    ok1 = abs(t1h - 800) <= tol
    ok = ok0 and ok1
    lines = [
        "T0H = %g ns（标称 300 ±%g）→ %s" % (t0h, tol, "PASS" if ok0 else "FAIL"),
        "T1H = %g ns（标称 800 ±%g）→ %s" % (t1h, tol, "PASS" if ok1 else "FAIL"),
    ]
    if t0l is not None:
        ok0l = abs(t0l - 850) <= tol
        ok = ok and ok0l
        lines.append("T0L = %g ns（WS2812B 典型 850 ±%g）→ %s" % (t0l, tol, "PASS" if ok0l else "FAIL"))
    if t1l is not None:
        ok1l = abs(t1l - 450) <= tol
        ok = ok and ok1l
        lines.append("T1L = %g ns（WS2812B 典型 450 ±%g）→ %s" % (t1l, tol, "PASS" if ok1l else "FAIL"))
    lines += [
        "公式：位由高电平宽度区分（T0H≈300ns / T1H≈800ns）；低电平标称随型号变（WS2812B T0L≈850ns / T1L≈450ns）",
        "依据：%s（%s）" % (th["label"], th["source"]),
    ]
    if t0l is None or t1l is None:
        lines.append("未覆盖：低电平脉宽（可选 --t0l/--t1l）、复位低电平 >50µs 与具体型号差异（WS2812B-V5/SK6812 等以各自 datasheet 为准）")
    if not ok0:
        lines.append("对策 T0H：%s——FPGA/PIO 按时钟数核对（如 8MHz 下 300ns≈2.4 拍，取 2-3 拍实测校准）" % ("偏短会判 0 失败" if t0h < 150 else "偏长会被并成 1"))
    if not ok1:
        lines.append("对策 T1H：%s" % ("偏短会判 0" if t1h < 650 else "偏长占带宽且可能触发复位"))
    lines.append(verdict(ok, "WS2812 高/低电平脉宽"))
    return ok, lines


def calc_servo(pulse_us=None, angle=None, range_deg=180.0):
    """舵机：50Hz 标准，0.5-2.5ms ↔ 0-180°"""
    th = load_th()["servo-pwm"]
    if pulse_us is not None:
        if not 500 <= pulse_us <= 2500:
            return False, [
                "脉宽 %g µs 超出舵机标准行程 500-2500 µs" % pulse_us,
                "依据：%s（%s）" % (th["label"], th["source"]),
                "提示：超出范围的脉宽部分舵机不打（机械限位），强行给可能堵转发热",
            ]
        angle = (pulse_us - 500) / 2000.0 * range_deg
        return True, [
            "脉宽 %g µs → 角度 %.1f°（行程 %g°）" % (pulse_us, angle, range_deg),
            "公式：angle = (pulse-500)/2000 × range",
            "依据：%s（%s）" % (th["label"], th["source"]),
        ]
    if angle is not None:
        if not 0 <= angle <= range_deg:
            raise CalcError("E_RANGE", "角度 0-%g°" % range_deg)
        pulse = 500 + angle / range_deg * 2000
        return True, [
            "角度 %.1f° → 脉宽 %.0f µs" % (angle, pulse),
            "公式：pulse = 500 + angle/range × 2000（50Hz，周期 20ms）",
            "依据：%s（%s）" % (th["label"], th["source"]),
            "提示：定时器配 50Hz 用 timer 计算器；分辨率 1µs ≈ 0.09°（180° 行程）",
        ]
    raise CalcError("E_ARG", "用 --pulse-us（正向）或 --angle（反向）")


def calc_stepper(pulse_us=None, step_deg=1.8, microstep=16, rpm=None, pclk=None):
    """步进：STEP 脉宽检查 / 转速↔STEP 频率 / 定时器分频"""
    th = load_th()["stepper-pulse-min"]
    steps_per_rev = 360.0 / step_deg * microstep
    lines = ["每转步数 = 360/%g × %d 细分 = %g 步" % (step_deg, microstep, steps_per_rev)]
    ok = True
    if pulse_us is not None:
        ok_p = pulse_us >= th["value"]
        ok = ok and ok_p
        lines.append("STEP 脉宽 %g µs（最小 %g µs）→ %s" % (pulse_us, th["value"], "PASS" if ok_p else "FAIL 会丢步"))
    if rpm is not None:
        if rpm <= 0:
            raise CalcError("E_ARG", "rpm 必须为正数")
        step_hz = steps_per_rev * rpm / 60.0
        lines.append("%g rpm → STEP 频率 = %.0f Hz（%.1f kHz）" % (rpm, step_hz, step_hz / 1000))
        if pclk:
            div = pclk / step_hz
            lines.append("定时器（%g Hz）分频 = %.1f → PSC/ARR 组合用 timer 计算器反查" % (pclk, div))
    lines += [
        "公式：STEP_freq = (360/step_deg) × microstep × rpm/60",
        "依据：%s（%s）；转速上限还受驱动电流/力矩曲线限制——失步先降速再查脉宽" % (th["label"], th["source"]),
    ]
    return ok, lines


SERIAL_BAUD_DB = {
    "gps":        ("GPS/NMEA（ublox 等）", 9600, "可配至 115200+；NMEA 默认 9600"),
    "bluetooth":  ("蓝牙 AT 模式（HC-05 等）", 9600, "AT 模式 9600，透传模式多跟随配对配置"),
    "esp-at":     ("ESP32 AT 固件", 115200, "AT 口 115200"),
    "debug":      ("调试串口通用", 115200, "事实标准"),
    "esp32-rom":  ("ESP32 ROM loader 打印", 74880, "上电 boot log 专用，易误认为乱码"),
    "stm32-bl":   ("STM32 系统Bootloader", 115200, "AN2606 各系列不同，常用 115200"),
}


def calc_serial_baud(module=None):
    th = load_th()["stepper-serial-baud"]
    lines = ["常用串口默认波特率速查："]
    for key, (name, baud, note) in sorted(SERIAL_BAUD_DB.items()):
        if module and module != key:
            continue
        lines.append("  %-12s %-24s %d bps  —— %s" % (key, name, baud, note))
    if module and module not in SERIAL_BAUD_DB:
        raise CalcError("E_ARG", "module 取值：%s" % ", ".join(SERIAL_BAUD_DB))
    lines.append("提示：'乱码'先查两端波特率与字长/校验（pitfalls uart 类）；loader 打印波特率与工作波特率不同是高频误会")
    lines.append("依据：%s（%s）" % (th["label"], th["source"]))
    return True, lines


def calc_rtc_drift(ppm, days=1.0):
    """32.768kHz 晶振精度 → RTC 日走时误差（ppm 允许负值=走慢）"""
    if days <= 0:
        raise CalcError("E_ARG", "days 必须为正数")
    sec_per_day = 86400.0
    err_per_day = sec_per_day * abs(ppm) / 1e6
    total = err_per_day * days
    sign = "快" if ppm > 0 else ("慢" if ppm < 0 else "不漂")
    lines = [
        "%+g ppm → 每日误差 ±%.2f s（%s）" % (ppm, err_per_day, sign),
        "%g 天累计误差 ±%.2f s（%.1f 分钟）" % (days, total, total / 60),
        "公式：日误差 = 86400 × |ppm|/1e6；符号：正=走快、负=走慢",
        "依据：%s（%s）" % (load_th()["rtc-crystal-ppm"]["label"], load_th()["rtc-crystal-ppm"]["source"]),
        "提示：常年走时的 RTC 要么选 ±5ppm 晶振+定期校准，要么软件补偿（对 32768 计数做加减校准寄存器）",
    ]
    return True, lines


def calc_usb_clk(fclk, divisor_desc):
    """USB 48MHz 推导链检查：fclk 与分频描述→是否精确 48M"""
    th = load_th()["usb-48m"]
    # divisor_desc 例："pllq=/4"（自定义解析）或直接给数值
    # 简化：用户直接传分频后频率用 --fusb；此处用 fclk 与整数分频试探
    found = []
    for d in range(1, 33):
        f = fclk / d
        if abs(f - th["value"]) < 1.0:
            found.append((d, f))
    # 半整数分频（STM32 PLLQ 不支持，但 RCC 有 USBPRE /1.5）
    f15 = fclk / 1.5
    has15 = abs(f15 - th["value"]) < 1.0
    lines = [
        "要求：USB 时钟精确 48 MHz（0% 容差，FS=12M×4 过采样）",
        "依据：%s（%s）" % (th["label"], th["source"]),
    ]
    if found:
        for d, f in found:
            lines.append("PASS %g Hz / %d = %.0f MHz ✓" % (fclk, d, f / 1e6))
    if has15:
        lines.append("PASS %g Hz / 1.5 = 48.0 MHz ✓（RCC USBPRE=1.5 分频口径）" % fclk)
    if not found and not has15:
        near = min(range(1, 33), key=lambda d: abs(fclk / d - th["value"]))
        lines += [
            "FAIL %g Hz 无整数分频可得 48M（最近 /%d = %.2f MHz）" % (fclk, near, fclk / near / 1e6),
            "对策：换 USB 可整除的主频（72/48/96/168 等常见 USB-friendly 频率）或用独立 USB PLL",
        ]
        return False, lines
    lines.append("注意：整数可分 ≠ RCC 实际支持该分频——PLLQ/USBPRE 的可用档位以目标芯片 RCC 章节为准（如 PLLQ 常见 2-15），本检查只验证算术可除性")
    lines.append("提示：USB 时钟错→枚举失败/CRC 错（trees usb 树）；上板前先算这条链")
    return True, lines


def calc_battery(mah, current_ma, derate=True, days_per_charge=None):
    """电池续航：mAh / 平均电流，默认打 8 折"""
    if mah <= 0 or current_ma <= 0:
        raise CalcError("E_ARG", "mah/current_ma 必须为正数")
    th = load_th()["battery-endurance"]
    factor = (th["value"] / 100.0) if derate else 1.0
    hours = mah * factor / current_ma
    lines = [
        "续航 = %g mAh × %s / %g mA = %.1f 小时（%.1f 天）"
        % (mah, ("0.8 折减" if derate else "不打折"), current_ma, hours, hours / 24),
        "公式：hours = mAh × 0.8 / I_avg（折减含低温/老化/放电平台）",
        "依据：%s（%s）" % (th["label"], th["source"]),
    ]
    if days_per_charge:
        need = hours / 24 / days_per_charge
        lines.append("目标 %g 天一充 → 平均电流需 ≤ %.2f mA（当前 %g mA %s）"
                     % (days_per_charge, mah * factor / 24 / days_per_charge,
                        current_ma, "达标" if current_ma <= mah * factor / 24 / days_per_charge else "超标"))
    lines.append("提示：平均电流 = Σ(各状态电流×占空比)——睡眠 µA 级 vs 工作 mA 级的占空比是 IoT 续航第一杠杆（pwr 树）")
    return True, lines


def calc_modbus_silence(baud):
    """Modbus RTU 帧间隔：3.5 字符 = 3.5×11 bit / baud"""
    if baud <= 0:
        raise CalcError("E_ARG", "baud 必须为正数")
    th = load_th()["modbus-silence-35"]
    bits = 11  # 8N1+起停=10，Modbus 常按 11 位（含校验）口径
    silence = th["value"] * bits / baud
    lines = [
        "%d bps 下帧间隔 = 3.5×%d/%d = %.3f ms" % (baud, bits, baud, silence * 1000),
        "公式：silence = 3.5 字符 × 11 bit / baud（RTU）",
        "依据：%s（%s）" % (th["label"], th["source"]),
        "提示：发送方帧内字节间隔必须 < 此值（否则被当帧结束拆包）；帧间必须 ≥ 此值（9600 时 4ms——定时器/RTOS 调度抖动易踩）",
        "提示：>19200 bps 时 spec 建议固定 1.75ms",
    ]
    return True, lines


def calc_flash_wear(page_bytes=None, freq_per_hour=None, capacity_cycles=10000.0,
                    pages=1, record_bytes=None):
    """片内 Flash 擦写寿命：写入频率 → 擦除次数 → 可用年数。

    --record 给定时按页擦除核算：erases/year = writes/year × record_bytes/page_bytes；
    未给 --record 时按"一次写入=一次擦除"的保守口径。
    """
    if freq_per_hour is None or freq_per_hour <= 0 or capacity_cycles <= 0 or pages <= 0:
        raise CalcError("E_ARG", "freq/cycles/pages 必须为正数")
    if page_bytes is not None and page_bytes <= 0:
        raise CalcError("E_ARG", "page 必须为正数")
    if record_bytes is not None:
        if page_bytes is None:
            raise CalcError("E_ARG", "给 --record 时必须同时给 --page（记录字节需按页折算擦除次数）")
        if record_bytes <= 0:
            raise CalcError("E_ARG", "record 必须为正数")
    th = load_th()["flash-endurance"]
    writes_per_year = freq_per_hour * 24 * 365
    if record_bytes is not None:
        erases_per_year = writes_per_year * record_bytes / page_bytes
        basis = ("按页擦除口径：erases/year = writes/year × record/page = %.0f × %g/%g = %.0f 次/年"
                 % (writes_per_year, record_bytes, page_bytes, erases_per_year))
    else:
        erases_per_year = writes_per_year
        basis = ("未给 --record：按一次写入=一次擦除的保守口径（page 不参与计算；"
                 "实际按页擦除寿命通常更长，补 --page 与 --record 可精确核算）")
    # wear-leveling 轮换 pages 页
    cycles_per_page = erases_per_year / pages
    life_years = capacity_cycles / cycles_per_page
    ok = life_years >= 5.0
    return ok, [
        "写入频率 %g 次/小时 × 8760h = %.0f 次/年" % (freq_per_hour, writes_per_year),
        basis,
        "%d 页轮换 → 单页 %.0f 次擦除/年 → 寿命 %.3g 年（寿命阈值 %g cycles，实测以目标芯片 datasheet 为准）"
        % (pages, cycles_per_page, life_years, th["value"]),
        "公式：life = endurance × pages / erases_per_year",
        "依据：%s（%s）" % (th["label"], th["source"]),
        verdict(ok, "寿命 %.3g 年" % life_years)
        + ("" if ok else "——对策：加页轮换/降频/RAM 缓存批量写/外挂 EEPROM 或 FRAM"),
    ]


def calc_spi_time(nbytes, sck_hz):
    """SPI 传输耗时（全双工按同时收发，只算位数）"""
    if nbytes <= 0 or sck_hz <= 0:
        raise CalcError("E_ARG", "nbytes/sck_hz 必须为正数")
    bits = nbytes * 8
    t = bits / sck_hz
    overhead_cs = 2.0  # 片选建立+保持典型 2µs（量级提示）
    return True, [
        "传输 %.1f µs（%d 字节 @ %.4g Hz，纯移位时间）" % (t * 1e6, nbytes, sck_hz),
        "加片选建立/保持 ≈ %.1f µs → 实际 %.1f µs" % (overhead_cs, (t + overhead_cs * 1e-6) * 1e6),
        "公式：t = bytes×8/SCK",
        "提示：与 i2c-time 对比选总线——SPI 相同字节快 8-40 倍（无地址/ACK 开销）；CS 频繁切换时开销不可忽略",
        "依据：SPI 协议位传输通式",
    ]


def calc_sensor_lsb(raw, fsr, nbits=16, unipolar=False):
    """传感器分辨率换算：双极性满量程为 ±FSR（跨度 2×FSR），单极性才按 FSR 跨度。"""
    if fsr <= 0 or nbits <= 0:
        raise CalcError("E_ARG", "fsr/nbits 必须为正数")
    span = fsr if unipolar else 2 * fsr
    mode = "单极性（0~FSR）" if unipolar else "双极性（±FSR，跨度 2×FSR）"
    lsb = span / (2 ** nbits)
    value = raw * lsb
    return True, [
        "量程口径：%s" % mode,
        "LSB = %s/2^nbits = %g / 2^%d = %.6g（每 LSB 对应物理量）"
        % ("FSR" if unipolar else "2×FSR", span, nbits, lsb),
        "raw %g → 物理量 %.6g" % (raw, value),
        "公式：value = raw × span/2^nbits；双极性 span=2×FSR，单极性 span=FSR（accel ±2g 档 = 16384 LSB/g）",
        "依据：%s（%s）" % (load_th()["sensor-lsb-typical"]["label"], load_th()["sensor-lsb-typical"]["source"]),
        "提示：量程档位与分辨率是跷跷板——要小信号分辨率就降 FSR，够不到量程就升；别用错档位系数（高频错误）",
    ]


# ---------------- 2026-12-02 新增 6 个常用计算器 ----------------

# 常见贴片电容标称值（pF），晶振负载电容推荐从这里取
STD_CAP_PF = [1.0, 1.2, 1.5, 1.8, 2.0, 2.2, 2.7, 3.0, 3.3, 3.9, 4.7, 5.1, 5.6,
              6.8, 8.2, 10.0, 12.0, 15.0, 18.0, 22.0, 27.0, 33.0, 39.0, 47.0]


def calc_xtal_load(cl, cstray=5.0):
    """晶振负载电容匹配。

    晶振手册给的 CL 是"晶振看到的等效负载"，由两颗外接电容串联再并杂散电容决定：
        CL = Cstray + CL1*CL2/(CL1+CL2)
    对称设计时 CL1 = CL2 = 2*(CL - Cstray)。
    配小了频率偏快、起振裕度不足；配大了起振慢甚至不振。
    """
    if cl <= 0:
        raise CalcError("E_ARG", "cl（晶振负载电容 pF）必须为正数")
    if cstray < 0:
        raise CalcError("E_ARG", "cstray 不能为负")
    if cl <= cstray:
        raise CalcError("E_ARG",
                        "CL=%gpF 不大于杂散 %gpF，无解——检查是否把 CL 与 CL1 混淆了" % (cl, cstray))
    each = 2 * (cl - cstray)
    near = min(STD_CAP_PF, key=lambda v: abs(v - each))
    actual_cl = cstray + near / 2
    err = (actual_cl - cl) / cl * 100
    ok = abs(err) <= 10
    return ok, [
        "CL1 = CL2 = 2×(CL − Cstray) = 2×(%.1f − %.1f) = %.1f pF" % (cl, cstray, each),
        "最接近的标准值：%.1f pF（两颗都用这个）" % near,
        "代入后实际 CL = Cstray + C/2 = %.2f pF，相对标称偏差 %+.1f%%" % (actual_cl, err),
        "公式：CL = Cstray + CL1×CL2/(CL1+CL2)；对称时 CL1=CL2=2×(CL−Cstray)",
        "依据：晶振厂商负载电容定义（IEC 60122 等效电路），非芯片手册",
        verdict(ok, "偏差 %.1f%% %s 10%% 工程容限" % (err, "在" if ok else "超出")),
        "提示：Cstray 典型 3-5pF（走线+引脚），长走线要按实际估；配不准只能实测频率微调",
    ]


def calc_ldo_thermal(vin, vout, iout, ta=25.0, rthja=70.0):
    """LDO 结温与散热判定。

    P = (Vin − Vout) × Iout
    Tj = Ta + P × θja
    线性稳压的发热只跟压差×电流有关，跟芯片"标多少 A"无关。
    """
    if vin <= vout:
        raise CalcError("E_ARG", "Vin(%gV) 必须大于 Vout(%gV)——LDO 是降压" % (vin, vout))
    if iout <= 0:
        raise CalcError("E_ARG", "iout 单位为 A，必须为正数（300mA 写 0.3）")
    if iout > 5:
        raise CalcError("E_UNIT", "iout=%g 看起来是 mA；单位是 A，300mA 写 0.3" % iout)
    p = (vin - vout) * iout
    dt = p * rthja
    tj = ta + dt
    ok = tj <= 105.0            # 125°C 上限留 20°C 余量
    lines = [
        "P = (%.1f − %.1f)V × %.3fA = %.2f W" % (vin, vout, iout, p),
        "ΔT = P × θja = %.2f × %g = %.0f °C" % (p, rthja, dt),
        "Tj = Ta + ΔT = %.1f + %.0f = %.0f °C" % (ta, dt, tj),
        "公式：P=(Vin−Vout)×Iout；Tj=Ta+P×θja",
        verdict(ok, "Tj=%.0f°C %s 105°C（125°C 上限留 20°C 余量）" % (tj, "<" if ok else "≥")),
    ]
    if not ok:
        lines += [
            "对策：① 前面加一级开关电源降 Vin ② 换 θja 更小的封装 ③ 加铺铜/散热片 ④ 降流",
            "关键：压差×电流 > 1W 时，线性方案基本无解，换拓扑才是正解",
        ]
    return ok, lines


def calc_adc_sample(ts, fadc, rsrc, nbits=12, cs=8.0, radc=0.0):
    """ADC 采样时间是否够（源阻抗匹配）。

    采样电容要在 ts 内充到 ½LSB 以内：
        ts ≥ (Radc + Rsrc) × Cs × ln(2^(n+2))
    n+2 位：n 位分辨率 + 1 位符号余量 + 1 位误差余量（工程常用口径）。
    """
    if ts <= 0 or fadc <= 0:
        raise CalcError("E_ARG", "ts/fadc 必须为正数")
    if rsrc < 0:
        raise CalcError("E_ARG", "rsrc 不能为负")
    import math
    t_sample = ts / fadc
    need = (radc + rsrc) * cs * 1e-12 * math.log(2 ** (nbits + 2))
    ok = t_sample >= need
    margin = (t_sample / need - 1) * 100 if need else float("inf")
    return ok, [
        "可用采样时间 t = ts/fadc = %g/%g = %.3f µs" % (ts, fadc, t_sample * 1e6),
        "建立所需时间 = (Radc+Rsrc)×Cs×ln(2^(n+2)) = (%.0f+%.0f)×%gpF×%.2f = %.3f µs"
        % (radc, rsrc, cs, math.log(2 ** (nbits + 2)), need * 1e6),
        "公式：ts_min = (Radc+Rsrc)×Cs×ln(2^(n+2))，n=%d" % nbits,
        verdict(ok, "余量 %+.0f%%" % margin if ok else "差 %.0f%%（读数会偏低且随通道串扰）" % (-margin)),
        "提示：源阻抗高就加采样周期；加运放跟随器比加采样时间更有效（还能抗串扰）",
    ]


def calc_rs485_term(vcc, nodes=2, rterm=120.0, target_vab=0.2):
    """RS485 终端与失效安全偏置。

    两端各 120Ω → 总线上并联等效 60Ω。
    空闲时靠偏置电阻把 A-B 拉开 ≥200mV，否则接收端输出随机态：
        Vab = Vcc × Rterm_eq / (Rterm_eq + Rb_up + Rb_down)
    反解：Rb_up + Rb_down ≤ Vcc × Rterm_eq / Vab − Rterm_eq
    """
    if vcc <= 0 or rterm <= 0:
        raise CalcError("E_ARG", "vcc/rterm 必须为正数")
    if nodes < 2:
        raise CalcError("E_ARG", "nodes 至少 2（点对点）")
    r_eq = rterm / 2.0
    rb_total_max = vcc * r_eq / target_vab - r_eq
    if rb_total_max <= 0:
        raise CalcError("E_RANGE", "Vcc=%gV 太低，无法用偏置达到 %.2fV 压差" % (vcc, target_vab))
    each_max = rb_total_max / 2.0
    std = [330, 390, 470, 560, 680, 820, 1000, 1200, 1500, 2200]
    pick = max([v for v in std if v <= each_max], default=0)
    lines = [
        "总线节点 %d 个：两端各 %.0fΩ 终端 → 等效 %.0fΩ" % (nodes, rterm, r_eq),
        "偏置上限：Rb_up + Rb_down ≤ Vcc×Req/Vab − Req = %.1fΩ" % rb_total_max,
        "每侧上限：%.0fΩ（上下各一颗）" % each_max,
    ]
    if pick:
        vab = vcc * r_eq / (r_eq + 2 * pick)
        lines.append("推荐标准值：%.0fΩ（A 上拉到 Vcc、B 下拉到 GND），实际 Vab = %.0f mV" % (pick, vab * 1000))
    else:
        lines.append("FAIL 标准阻值里没有合适的——检查终端数量或改用有源失效安全收发器")
    lines += [
        "公式：Vab = Vcc×Req/(Req+Rb_up+Rb_down)，Req = Rterm/2",
        "依据：TIA/EIA-485-A 失效安全偏置（≥200mV 压差）",
        "提示：中间节点不加终端；偏置只需一对，全总线都加会拉低压差",
        "提示：长线/高干扰场景另加共模扼流圈与 TVS，偏置不能替代防护",
    ]
    return bool(pick), lines


def calc_opamp_bw(gbw_mhz, gain):
    """运放闭环带宽（增益带宽积）。

    GBW = A_cl × f_cl  →  f_cl = GBW / A_cl
    A_cl：同相 = 1 + Rf/Rg；反相 = |Rf/Rg|
    """
    if gbw_mhz <= 0:
        raise CalcError("E_ARG", "gbw 单位为 MHz，必须为正数")
    if gain <= 0:
        raise CalcError("E_ARG", "gain 必须为正数（衰减用 0~1 之间，如 0.5）")
    f_cl = gbw_mhz * 1e6 / gain
    lines = [
        "闭环带宽 f_cl = GBW/A_cl = %.1fMHz/%.2f = %.2f kHz" % (gbw_mhz, gain, f_cl / 1000),
        "公式：GBW = A_cl × f_cl（增益带宽积为常数，增益越高带宽越窄）",
        "依据：运放数据手册 GBW 参数定义",
    ]
    if f_cl < 1000:
        lines.append("提示：带宽已低于 1kHz，检查是否把 GBW 与压摆率混淆")
    if gain > 100:
        lines.append("提示：单级增益 >100 建议拆两级，每级 √G——宽带与稳定性都更好")
    return True, lines


def calc_ota_time(size_kb, baud, page_kb=2.0, erase_ms=100.0, write_ms=1.0, chunk=256):
    """OTA 升级耗时估算（传输 + 擦除 + 写入 + 校验）。

    分项相加比"总大小除波特率"靠谱得多——擦除往往才是大头。
    """
    if size_kb <= 0 or baud <= 0 or page_kb <= 0 or chunk <= 0:
        raise CalcError("E_ARG", "size_kb/baud/page_kb/chunk 必须为正数")
    size_b = size_kb * 1024
    t_xfer = size_b * 8 / baud
    pages = size_b / (page_kb * 1024)
    t_erase = pages * erase_ms / 1000.0
    writes = size_b / chunk
    t_write = writes * write_ms / 1000.0
    total = t_xfer + t_erase + t_write
    lines = [
        "镜像 %gKB（%d 字节）" % (size_kb, size_b),
        "  传输：%.1f KB×8/%.0f = %.2f s" % (size_kb, baud, t_xfer),
        "  擦除：%.0f 页 × %gms = %.2f s" % (pages, erase_ms, t_erase),
        "  写入：%.0f 块 × %gms = %.2f s" % (writes, write_ms, t_write),
        "合计 ≈ %.2f s（未含校验与重启时间）" % total,
        "公式：t = size×8/baud + 页数×擦除 + 块数×写入",
    ]
    ok = total <= 30.0
    lines.append(verdict(ok, "总耗时 %.1fs %s 30s（看门狗/超时窗口的常见分界线）" % (total, "≤" if ok else ">")))
    if not ok:
        lines += [
            "对策：① 提高传输波特率（擦写占比高时无效）② 加大擦除/写入块（减少命令开销）"
            " ③ 双区升级 + 后台写入 ④ 升级期间喂狗或延长看门狗窗口",
        ]
    return ok, lines



def _clock_demo(chip, xtal, target, usb=False):
    try:
        r = clock_solver.solve(chip, xtal, target, need_usb=usb)
        return bool(r["solutions"]) and not r.get("warnings"), ["SYSCLK=%.3f MHz" % (r["solutions"][0]["sysclk"] / 1e6)]
    except clock_solver.ClockError:
        return False, []


def _run_clock(args, parser):
    """clock 子命令：求解 / .ioc 校验 / 代码生成。"""
    try:
        if args.ioc:
            ioc = clock_solver.parse_ioc(args.ioc)
            chip_name = args.chip or ioc.get("Mcu.Name") or ""
            if not chip_name and not any(k.startswith("RCC.") for k in ioc):
                msg = ("该文件不是 CubeMX .ioc（没有 Mcu.Name / RCC 段）；"
                       "旧版 ST MCU 配置 XML 不能直接校验，请用 CubeMX 导出的 .ioc")
                if args.json or args.format == "json":
                    print(json.dumps({"tool": "embedded-timing-calc", "version": __version__,
                                      "calc": "clock", "pass": False, "error": msg,
                                      "code": "E_IOC"}, ensure_ascii=False, indent=2))
                else:
                    print("E_IOC：" + msg)
                return 2
            chip = clock_solver.load_chip(chip_name)
            cfg = clock_solver.config_from_ioc(ioc)
            if args.xtal:
                cfg["xtal"] = args.xtal
            ok, lines, data = clock_solver.validate_config(chip, cfg)
            if args.target:
                solved = clock_solver.solve(chip["chip"], cfg.get("xtal"), args.target,
                                            need_usb=bool(args.usb))
                s = solved["solutions"][0]
                lines.append("")
                lines.append("与目标 %.3f MHz 的求解对比：" % (args.target / 1e6))
                if chip["model"] == "f1":
                    same = (s.get("mul") == cfg.get("mul"))
                    lines.append("  .ioc PLLMUL=%s；求解 PLLMUL=%s → %s"
                                 % (cfg.get("mul"), s.get("mul"), "一致" if same else "不一致"))
                else:
                    pairs = [("PLLM", cfg.get("m"), s.get("m")), ("PLLN", cfg.get("n"), s.get("n")),
                             ("PLLP", cfg.get("p"), s.get("p"))]
                    if args.usb:
                        pairs.append(("PLLQ", cfg.get("q"), s.get("q")))
                    same = all(a == b for _, a, b in pairs)
                    for name, a, b in pairs:
                        lines.append("  .ioc %s=%s；求解 %s=%s → %s"
                                     % (name, a, name, b, "一致" if a == b else "不一致"))
                data["compare"] = {"match": same, "solved": s}
            if args.codegen:
                if data.get("ok"):
                    with open(args.codegen, "w", encoding="utf-8") as f:
                        f.write(clock_solver.generate_rcc(chip["chip"], data["solution"]))
                    lines.append("已生成 RCC 代码：%s" % args.codegen)
                else:
                    lines.append("配置未通过校验，未生成代码")
            if args.json or args.format == "json":
                print(json.dumps({"tool": "embedded-timing-calc", "version": __version__,
                                  "calc": "clock", "mode": "ioc", "pass": data["ok"],
                                  **data}, ensure_ascii=False, indent=2, default=str))
            else:
                print("\n".join(lines))
            return 0 if data["ok"] else 1

        if not (args.xtal and args.target):
            print(json.dumps({"error": "clock 需要 --xtal 与 --target，或给 --ioc 做校验",
                              "hint": "例：timing.py clock --chip STM32F407 --xtal 8000000 --target 168000000"},
                             ensure_ascii=False))
            return 2
        r = clock_solver.solve(args.chip, args.xtal, args.target,
                               need_usb=bool(args.usb), top=max(1, args.top),
                               vdd=getattr(args, "vdd", None))
        if args.codegen:
            with open(args.codegen, "w", encoding="utf-8") as f:
                f.write(clock_solver.generate_rcc(args.chip, r["solutions"][0]))
        if args.json or args.format == "json":
            out = {"tool": "embedded-timing-calc", "version": __version__,
                   "calc": "clock", "pass": not r.get("warnings", [])}
            out.update(r)
            if args.codegen:
                out["codegen"] = args.codegen
            print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        else:
            for i, s in enumerate(r["solutions"], 1):
                if i > 1:
                    print("")
                print("方案 %d%s" % (i, "（精确命中）" if abs(s["sysclk"] - args.target) < 1 else
                                     "（偏差 %.3f%%）" % (abs(s["sysclk"] - args.target) / args.target * 100)))
                for line in clock_solver.render_solution(args.chip, s):
                    print("  " + line)
            for n in r.get("notes", []):
                print("\n注：" + n)
            for w in r.get("warnings", []):
                print("\n! " + w)
            if args.codegen:
                print("\n已生成 RCC 代码：%s" % args.codegen)
        return 0 if not r.get("warnings") else 1
    except clock_solver.ClockError as exc:
        code = 3 if exc.code in ("E_CHIP_UNKNOWN", "E_MODEL", "E_SOLVE_UNSUPPORTED") else 1
        if exc.code in ("E_ARG", "E_XTAL", "E_IOC"):
            code = 2
        payload = {"tool": "embedded-timing-calc", "version": __version__,
                   "calc": "clock", "pass": False, "error": str(exc), "code": exc.code}
        if getattr(args, "json", False) or getattr(args, "format", "") == "json":
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print("%s：%s" % (exc.code, exc))
        return code


def _input_spec_bad_const(tok):
    raise ValueError("input-spec 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _obj_has_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_obj_has_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_obj_has_nonfinite(v) for v in obj)
    return False


def _ns_nonfinite_key(ns):
    for _k, _v in vars(ns).items():
        if _k == "top":
            continue
        if isinstance(_v, float) and not math.isfinite(_v):
            return _k
        if isinstance(_v, (list, tuple)) and any(
                isinstance(x, float) and not math.isfinite(x) for x in _v):
            return _k
    return None


def _apply_source_inputs(args, spec_path=None, strict=False, ignore=(), _parser_ref=None, argv_list=None):
    """A7 {value, unit, source} 输入契约（向后兼容：仅显式开启时生效）。"""
    spec = {}
    if spec_path:
        try:
            with open(spec_path, encoding="utf-8") as fh:
                spec = json.load(fh, parse_constant=_input_spec_bad_const)
        except Exception as exc:
            return None, "--input-spec 读取失败：%s" % exc
        if not isinstance(spec, dict):
            return None, "--input-spec 顶层必须是对象（参数名 → value/unit/source）"
    used = {}
    for raw_key, entry in spec.items():
        key = str(raw_key).lstrip("-").replace("-", "_")
        if not isinstance(entry, dict):
            return None, "参数 %s 必须是 {value, unit, source} 对象，收到裸值 %r" % (raw_key, entry)
        val = entry.get("value")
        unit = entry.get("unit")
        src = entry.get("source")
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return None, "参数 %s 的 value 必须是数值" % raw_key
        if not math.isfinite(val):
            return None, "参数 %s 的 value 不能是 NaN/Infinity" % raw_key
        if not isinstance(unit, str) or not unit.strip():
            return None, "参数 %s 缺少非空 unit" % raw_key
        if not isinstance(src, str) or not src.strip():
            return None, "参数 %s 缺少非空 source" % raw_key
        if not hasattr(args, key):
            return None, "未知参数名 %s（对应命令行参数属性 %s 不存在）" % (raw_key, key)
        setattr(args, key, val)
        used[key] = {"value": val, "unit": unit.strip(), "source": src.strip()}
    if strict:
        numeric_flags = {}
        _stack = [_parser_ref] if _parser_ref is not None else []
        while _stack:
            pr = _stack.pop()
            for act in pr._actions:
                if act.type in (int, float):
                    for opt in act.option_strings:
                        numeric_flags[opt] = act.dest
            for act in pr._actions:
                if hasattr(act, "choices") and isinstance(getattr(act, "choices", None), dict):
                    _stack.extend(act.choices.values())
        for tok in (argv_list or []):
            opt = tok.split("=", 1)[0]
            if opt in numeric_flags and numeric_flags[opt] not in ignore:
                return None, "严格模式拒绝裸数字参数 %s：请放进 --input-spec 并给 {value, unit, source}" % opt
    return used, None


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="timing.py", description="嵌入式时序计算器",
        epilog="""示例:
  python timing.py uart --pclk 72000000 --baud 115200     UART 波特率/BRR
  python timing.py timer --pclk 72000000 --freq 1000      反向推荐 PSC/ARR
  python timing.py i2c-rp --bus fast --cb 100             I2C 上拉电阻
  python timing.py can-bit --clk 42000000 --baud 500000   CAN 位时序
  python timing.py fpga-slack --tclk 10 --tco 2.5 --tlogic 3.2 --troute 3.1 --tsu 0.8
  python timing.py demo                                   自检（已知答案回归）
零依赖、离线；每个结果带公式、合法性判定与依据。--format json 需放子命令前。""",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="输出格式（放在子命令前，如 timing.py --format json uart ...）")
    parser.add_argument("--input-spec", default=None, metavar="FILE",
                        help="带来源参数 JSON（{\"参数名\": {\"value\": 数, \"unit\": \"单位\", \"source\": \"来源\"}}），放在子命令前")
    parser.add_argument("--strict-input", action="store_true",
                        help="严格 A7 模式：所有数值参数必须经 --input-spec 以 value/unit/source 三元组给出，拒绝裸数字（放在子命令前）")
    parser.add_argument("--risk-label", action="store_true",
                        help="在 JSON 输出中附加风险标签 riskLabel（opt-in，默认输出不变）")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("uart", help="UART 波特率/BRR")
    p.add_argument("--pclk", type=float, required=True, help="外设时钟，单位 Hz（72MHz 写 72000000）")
    p.add_argument("--baud", type=float, required=True, help="波特率，单位 bit/s（115200 直接写）")
    p.add_argument("--os", type=int, default=16, choices=(8, 16), help="过采样倍数（单位 无量纲，8 或 16）")

    p = sub.add_parser("timer", help="定时器 PWM")
    p.add_argument("--pclk", type=float, required=True, help="外设时钟，单位 Hz（72MHz 写 72000000）")
    p.add_argument("--freq", type=float, help="频率，单位 Hz")
    p.add_argument("--psc", type=int, help="预分频系数（单位 无量纲整数）")
    p.add_argument("--arr", type=int, help="自动重装值（单位 计数（无量纲整数））")

    p = sub.add_parser("i2c-rp", help="I2C 上拉电阻")
    p.add_argument("--bus", required=True, choices=tuple(I2C_BUS))
    p.add_argument("--cb", type=float, required=True, help="总线电容 pF")
    p.add_argument("--vdd", type=float, default=3.3, help="电源电压（单位 V）")

    p = sub.add_parser("i2c-time", help="I2C 传输耗时")
    p.add_argument("--bus", required=True, choices=tuple(I2C_BUS))
    p.add_argument("--bytes", type=int, required=True, dest="nbytes", help="数据字节数（单位 字节）")

    p = sub.add_parser("can-bit", help="CAN 位时序")
    p.add_argument("--clk", type=float, required=True, help="时钟频率，单位 Hz")
    p.add_argument("--baud", type=float, required=True, help="波特率，单位 bit/s（115200 直接写）")
    p.add_argument("--sp", type=float, default=87.5, help="采样点位置，单位 %%（如 87.5 表示 87.5%%）")
    p.add_argument("--family", choices=("bxcan", "fdcan"), default="bxcan",
                   help="芯片族：bxCAN（F1/F4 经典，25TQ 上限）或 FDCAN（G4/H7，385TQ）")

    p = sub.add_parser("adc-rad", help="ADC 最大源阻抗")
    p.add_argument("--ts", type=float, required=True, help="采样周期数 cycles（单位 cycles（无量纲））")
    p.add_argument("--fadc", type=float, required=True, help="ADC 时钟频率（单位 Hz）")
    p.add_argument("--nbits", type=int, default=12, help="位数（单位 bit（无量纲））")
    p.add_argument("--cs", type=float, default=8.0, help="采样电容 pF")
    p.add_argument("--radc", type=float, default=0.0, help="片内 ADC 采样开关电阻 Ω（可选，从结果中扣减）")

    p = sub.add_parser("rc", help="RC 截止频率")
    p.add_argument("--r", type=float, help="电阻（单位 Ω）")
    p.add_argument("--c", type=float, help="电容（单位 F（10µF 写 10e-6））")
    p.add_argument("--fc", type=float, help="截止频率（单位 Hz）")

    p = sub.add_parser("spi", help="SPI 分频")
    p.add_argument("--fclk", type=float, required=True, help="时钟频率，单位 Hz")
    p.add_argument("--div", type=float, required=True, help="分频系数（单位 无量纲整数）")

    p = sub.add_parser("nyquist", help="采样定理检查")
    p.add_argument("--fs", type=float, required=True, help="采样频率（单位 Hz）")
    p.add_argument("--fbw", type=float, required=True, help="目标带宽（单位 Hz）")

    p = sub.add_parser("deadtime", help="死区占比")
    p.add_argument("--fsw", type=float, required=True, help="开关频率，单位 Hz")
    p.add_argument("--dt", type=float, required=True, help="死区时间（单位 秒（500ns 写 500e-9））")

    p = sub.add_parser("fpga-uart", help="FPGA UART 整数分频")
    p.add_argument("--clk", type=float, required=True, help="时钟频率，单位 Hz")
    p.add_argument("--baud", type=float, required=True, help="波特率，单位 bit/s（115200 直接写）")

    p = sub.add_parser("fpga-slack", help="FPGA 静态时序 slack")
    p.add_argument("--tclk", type=float, required=True, help="时钟周期 ns")
    p.add_argument("--tco", type=float, required=True, help="时钟到输出延迟（单位 ns）")
    p.add_argument("--tlogic", type=float, required=True, help="组合逻辑延迟（单位 ns）")
    p.add_argument("--troute", type=float, required=True, help="布线延迟（单位 ns）")
    p.add_argument("--tsu", type=float, required=True, help="建立时间（单位 ns）")

    p = sub.add_parser("fpga-pwm", help="FPGA PWM 位深")
    p.add_argument("--clk", type=float, required=True, help="时钟频率，单位 Hz")
    p.add_argument("--fpwm", type=float, required=True, help="PWM 频率（单位 Hz）")

    p = sub.add_parser("wdg", help="看门狗超时")
    p.add_argument("--clk", type=float, required=True, help="看门狗时钟（如 LSI 40000）（单位 Hz）")
    p.add_argument("--presc", type=float, required=True, help="预分频（4/8/16/.../256）（单位 无量纲，4/8/16/…/256）")
    p.add_argument("--reload", type=float, required=True, help="重装值（单位 计数（无量纲整数））")

    p = sub.add_parser("pll", help="PLL 输出与 VCO 窗（单点验算；整链配置用 clock）")
    p.add_argument("--clkin", type=float, required=True, help="PLL 输入时钟（单位 Hz）")
    p.add_argument("--m", type=int, required=True, help="PLL 预分频 M（单位 无量纲整数）")
    p.add_argument("--n", type=int, required=True, help="PLL 倍频 N（单位 无量纲整数）")
    p.add_argument("--p", type=int, required=True, help="PLL 分频 P（单位 无量纲整数）")
    p.add_argument("--vcomin", type=float, default=100e6, help="VCO 最低频率（单位 Hz）")
    p.add_argument("--vcomax", type=float, default=200e6, help="VCO 最高频率（单位 Hz）")

    p = sub.add_parser("divider", help="分压电阻")
    p.add_argument("--vin", type=float, required=True, help="输入电压（单位 V）")
    p.add_argument("--vout", type=float, required=True, help="输出电压（单位 V）")
    p.add_argument("--iua", type=float, dest="current_ua", help="分压电流 µA（可选；给定后 R_total/R1/R2 全由电流定）")

    p = sub.add_parser("ntc", help="NTC 阻值（Beta 公式）")
    p.add_argument("--r25", type=float, required=True, help="25℃ 标称阻值（单位 Ω）")
    p.add_argument("--beta", type=float, required=True, help="NTC B 常数（单位 K）")
    p.add_argument("--temp", type=float, required=True, help="目标温度 °C")

    p = sub.add_parser("rc-settle", help="RC 建立时间")
    p.add_argument("--r", type=float, required=True, help="电阻（单位 Ω）")
    p.add_argument("--c", type=float, required=True, help="电容（单位 F（10µF 写 10e-6））")
    p.add_argument("--nbits", type=int, default=10, help="位数（单位 bit（无量纲））")

    p = sub.add_parser("ppm", help="晶振 ppm 漂移")
    p.add_argument("--base", type=float, required=True, help="标称频率 Hz")
    p.add_argument("--ppm", type=float, required=True, help="频偏（单位 ppm）")

    p = sub.add_parser("esp32-clk", help="ESP32 外设时钟速查与分频")
    p.add_argument("--div", type=float, help="APB 80MHz 的分频（可选）")
    p.add_argument("--target", type=float, help="目标频率 Hz（可选）")

    p = sub.add_parser("rp2040-uart", help="RP2040 UART divider（IBRD 16 位 + FBRD 6 位）")
    p.add_argument("--clk-peri", type=float, required=True, help="clk_peri Hz")
    p.add_argument("--baud", type=float, required=True, help="波特率，单位 bit/s（115200 直接写）")

    p = sub.add_parser("pwm-dim", help="PWM 调光分辨率检查")
    p.add_argument("--clk", type=float, required=True, help="时钟频率，单位 Hz")
    p.add_argument("--fpwm", type=float, required=True, help="PWM 频率（单位 Hz）")

    p = sub.add_parser("ws2812", help="WS2812 高/低电平脉宽检查")
    p.add_argument("--t0h", type=float, required=True, help="T0H 实测 ns")
    p.add_argument("--t1h", type=float, required=True, help="T1H 实测 ns")
    p.add_argument("--t0l", type=float, help="T0L 实测 ns（可选，给了才判）")
    p.add_argument("--t1l", type=float, help="T1L 实测 ns（可选，给了才判）")

    p = sub.add_parser("servo", help="舵机脉宽↔角度")
    p.add_argument("--pulse-us", type=float, help="脉宽 µs（正向求角度）")
    p.add_argument("--angle", type=float, help="角度（反向求脉宽）")
    p.add_argument("--range", type=float, default=180.0, help="行程角（默认 180）（单位 度）")

    p = sub.add_parser("stepper", help="步进电机参数")
    p.add_argument("--pulse-us", type=float, help="STEP 脉宽 µs（检查）")
    p.add_argument("--step-deg", type=float, default=1.8, help="步距角（单位 度/步）")
    p.add_argument("--microstep", type=int, default=16, help="细分倍数（单位 无量纲整数）")
    p.add_argument("--rpm", type=float, help="目标转速（单位 rpm（转/分））")
    p.add_argument("--pclk", type=float, help="定时器时钟（算 STEP 频率分频）（单位 Hz，如 72MHz 写 72000000）")

    p = sub.add_parser("serial-baud", help="常用模块默认波特率速查")
    p.add_argument("--module", help="gps/bluetooth/esp-at/debug（可省略=全表）")

    p = sub.add_parser("rtc-drift", help="RTC 晶振误差→日走时")
    p.add_argument("--ppm", type=float, required=True, help="晶振精度（带符号）")
    p.add_argument("--days", type=float, default=1.0, help="时长（单位 天）")

    p = sub.add_parser("usb-clk", help="USB 48MHz 推导链检查")
    p.add_argument("--fclk", type=float, required=True, help="待分频时钟 Hz")

    p = sub.add_parser("battery", help="电池续航估算")
    p.add_argument("--mah", type=float, required=True, help="电池容量（单位 mAh）")
    p.add_argument("--i", type=float, required=True, dest="current_ma", help="平均电流 mA")
    p.add_argument("--no-derate", action="store_true", help="不打 8 折")
    p.add_argument("--days", type=float, dest="days_per_charge", help="目标续航天数（校核），单位 天")

    p = sub.add_parser("modbus-silence", help="Modbus RTU 帧间隔")
    p.add_argument("--baud", type=float, required=True, help="波特率，单位 bit/s（115200 直接写）")

    p = sub.add_parser("flash-wear", help="Flash 擦写寿命")
    p.add_argument("--page", type=float, help="页字节（可选；与 --record 同给时按页擦除核算）")
    p.add_argument("--record", type=float, dest="record_bytes", help="单条记录字节（可选；缺省按一次写入=一次擦除）")
    p.add_argument("--freq", type=float, required=True, help="写入频率 次/小时（单位 Hz）")
    p.add_argument("--cycles", type=float, default=10000.0, help="擦写寿命，单位 次")
    p.add_argument("--pages", type=int, default=1, help="轮换页数（单位 页）")

    p = sub.add_parser("spi-time", help="SPI 传输耗时")
    p.add_argument("--bytes", type=int, required=True, dest="nbytes", help="数据字节数（单位 字节）")
    p.add_argument("--sck", type=float, required=True, help="SPI 时钟频率，单位 Hz")

    p = sub.add_parser("sensor-lsb", help="传感器分辨率换算")
    p.add_argument("--raw", type=float, required=True, help="传感器原始码值，单位 LSB（无量纲整数）")
    p.add_argument("--fsr", type=float, required=True, help="满量程（如 accel ±2g 档=2）")
    p.add_argument("--nbits", type=int, default=16, help="位数（单位 bit（无量纲））")
    p.add_argument("--unipolar", action="store_true", help="单极性 0~FSR（默认双极性 ±FSR，跨度 2×FSR）")

    p = sub.add_parser("fpga-i2c", help="FPGA 行为级 I2C 分频")
    p.add_argument("--clk", type=float, required=True, help="FPGA 时钟 MHz")
    p.add_argument("--clk-div", type=float, required=True, help="半位分频数，无量纲整数（SCL 半周期 = clk-div 个时钟）")
    p.add_argument("--rate", type=float, default=100e3, help="目标 SCL Hz")

    p = sub.add_parser("fpga-debounce", help="FPGA 消抖窗口")
    p.add_argument("--clk", type=float, required=True, help="采样时钟 Hz")
    p.add_argument("--ms", type=float, required=True, help="消抖窗口 ms")
    p.add_argument("--stages", type=int, default=2, help="移位寄存器已用级数")

    sub.add_parser("fpga-cdc", help="跨时钟域（CDC）检查单")

    p = sub.add_parser("fpga-fifo", help="FPGA 异步 FIFO 溢出检查")
    p.add_argument("--tx-bps", type=float, required=True, help="写入侧波特率（单位 bit/s，UART 口径）")
    p.add_argument("--read-bps", type=float, required=True, help="读出侧波特率（单位 bit/s）")
    p.add_argument("--burst", type=int, required=True, help="突发字节数")
    p.add_argument("--depth", type=int, required=True, help="FIFO 深度")

    p = sub.add_parser("xtal-load", help="晶振负载电容匹配")
    p.add_argument("--cl", type=float, required=True, help="晶振标称负载电容 pF（手册 CL，常见 8/10/12/18/20）")
    p.add_argument("--cstray", type=float, default=5.0, help="杂散电容 pF（走线+引脚，典型 3-5）")

    p = sub.add_parser("ldo-thermal", help="LDO 结温与散热")
    p.add_argument("--vin", type=float, required=True, help="输入电压 V")
    p.add_argument("--vout", type=float, required=True, help="输出电压 V")
    p.add_argument("--iout", type=float, required=True, help="负载电流 A（300mA 写 0.3）")
    p.add_argument("--ta", type=float, default=25.0, help="环境温度 °C")
    p.add_argument("--rthja", type=float, default=70.0, help="结到环境热阻 °C/W（SOT-223 约 60-80）")

    p = sub.add_parser("adc-sample", help="ADC 采样时间与源阻抗")
    p.add_argument("--ts", type=float, required=True, help="采样周期数 cycles")
    p.add_argument("--fadc", type=float, required=True, help="ADC 时钟 Hz")
    p.add_argument("--rsrc", type=float, required=True, help="信号源阻抗 Ω（分压电阻/传感器输出阻抗）")
    p.add_argument("--nbits", type=int, default=12, help="分辨率 bit")
    p.add_argument("--cs", type=float, default=8.0, help="采样保持电容 pF")
    p.add_argument("--radc", type=float, default=0.0, help="片内采样开关电阻 Ω")

    p = sub.add_parser("rs485-term", help="RS485 终端与失效安全偏置")
    p.add_argument("--vcc", type=float, required=True, help="收发器供电 V（5 或 3.3）")
    p.add_argument("--nodes", type=int, default=2, help="总线节点数")
    p.add_argument("--rterm", type=float, default=120.0, help="终端电阻 Ω（默认 120）")
    p.add_argument("--target-vab", type=float, default=0.2, help="失效安全压差目标 V（标准 ≥0.2）")

    p = sub.add_parser("opamp-bw", help="运放闭环带宽（增益带宽积）")
    p.add_argument("--gbw", type=float, required=True, dest="gbw_mhz", help="增益带宽积 MHz")
    p.add_argument("--gain", type=float, required=True, help="闭环增益 A_cl（同相 1+Rf/Rg；反相 |Rf/Rg|）")

    p = sub.add_parser("ota-time", help="OTA 升级耗时估算")
    p.add_argument("--size", type=float, required=True, dest="size_kb", help="镜像大小 KB")
    p.add_argument("--baud", type=float, required=True, help="传输波特率 bit/s")
    p.add_argument("--page", type=float, default=2.0, dest="page_kb", help="Flash 页大小 KB")
    p.add_argument("--erase-ms", type=float, default=100.0, help="单页擦除耗时 ms")
    p.add_argument("--write-ms", type=float, default=1.0, help="单块写入耗时 ms")
    p.add_argument("--chunk", type=int, default=256, help="写入块大小 字节")

    sub.add_parser("list", help="列出全部计算器")
    sub.add_parser("demo", help="自检：已知答案回归")

    p = sub.add_parser("clock", help="时钟树整链：晶振+目标主频 → PLL/总线/Flash 等待")
    p.add_argument("--chip", help="芯片型号（当前收录 STM32F103/F407/G431；给 --ioc 时可从 Mcu.Name 推断）")
    p.add_argument("--xtal", type=float, help="HSE 晶振频率，单位 Hz（8MHz 写 8000000）")
    p.add_argument("--target", type=float, help="目标 SYSCLK，单位 Hz（168MHz 写 168000000）")
    p.add_argument("--usb", nargs="?", const=48000000.0, type=float,
                   help="需要 USB 48MHz（可省略数值，默认 48e6）")
    p.add_argument("--ioc", help="CubeMX .ioc 路径：校验现有配置（可与 --target 同用做对比）")
    p.add_argument("--codegen", help="把 RCC 初始化代码写入该文件")
    p.add_argument("--top", type=int, default=3, help="输出前 N 个方案（默认 3）")
    p.add_argument("--vdd", type=float, help="内核供电 VDD，单位 V（用于选 Flash 等待电压档；省略则默认 2.7-3.6 V 并告警）")
    p.add_argument("--json", action="store_true", help="输出 JSON（等价于顶层 --format json）")

    # 若 --input-spec 已提供某必填数值参数，预先放宽 argparse 的 required 检查，
    # 真正的 value/unit/source 校验与裸数字拒绝统一在 parse_args 后由 _apply_source_inputs 处理。
    _raw_argv = list(argv) if argv is not None else sys.argv[1:]
    if "--input-spec" in _raw_argv or "--strict-input" in _raw_argv:
        _pre_spec = {}
        if "--input-spec" in _raw_argv:
            _i = _raw_argv.index("--input-spec")
            if _i + 1 < len(_raw_argv):
                try:
                    with open(_raw_argv[_i + 1], encoding="utf-8") as _fh:
                        _loaded = json.load(_fh)
                    if isinstance(_loaded, dict):
                        _pre_spec = {str(k).lstrip("-").replace("-", "_"): v for k, v in _loaded.items()}
                except Exception:
                    pass  # 读取异常留给下方统一报错
        for _sub_name, _sp in sub.choices.items():
            if _sub_name in _raw_argv:
                for _act in _sp._actions:
                    if _act.required and _act.type in (int, float) and _act.dest in _pre_spec:
                        _act.required = False

    args = parser.parse_args(argv)
    if args.cmd is None:
        parser.print_help()
        return 0

    inputs_echo = {}
    if args.strict_input or args.input_spec:
        inputs_echo, _spec_err = _apply_source_inputs(
            args, spec_path=args.input_spec, strict=args.strict_input, ignore=("top",),
            _parser_ref=parser, argv_list=(list(argv) if argv is not None else sys.argv[1:]))
        if _spec_err:
            payload = {"error": "E_INPUT_SOURCE：%s" % _spec_err, "code": "E_INPUT_SOURCE"}
            if args.format == "json":
                print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(payload["error"])
            return 2

    # 单位护栏（2026-12-01 加）：频率类参数一律按 Hz 解释。按 kHz/MHz 习惯传
    # （如 pclk=72 表示 72MHz）会让分频/波特率差 1e3~1e6 倍，且原实现不报错。
    _nf_key = _ns_nonfinite_key(args)
    if _nf_key is not None:
        _msg = "--%s 含非有限数值（NaN/Infinity），请输入有限实数" % _nf_key.replace("_", "-")
        if getattr(args, "format", "") == "json" or getattr(args, "json", False):
            print(json.dumps({"tool": "embedded-timing-calc", "version": __version__,
                              "calc": args.cmd, "pass": False, "error": _msg, "code": "E_ARG"},
                             ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(_msg)
        return 2

    for _name in ("pclk", "fclk", "freq", "fsw", "clk", "hse", "xtal", "target"):
        if _name == "clk" and args.cmd == "fpga-i2c":
            continue  # fpga-i2c 的 --clk 单位为 MHz（其余子命令 --clk 均为 Hz）
        _v = getattr(args, _name, None)
        if isinstance(_v, (int, float)) and 0 < _v < 1000:
            print(json.dumps({
                "error": "--%s 单位是 Hz，收到 %g 看起来是 kHz/MHz" % (_name, _v),
                "hint": "72MHz 写 --%s 72000000，不要写 72 或 72000" % _name,
            }, ensure_ascii=False))
            return 2
    if args.cmd == "fpga-i2c" and isinstance(getattr(args, "clk", None), (int, float)) and args.clk > 100000:
        print(json.dumps({
            "error": "fpga-i2c 的 --clk 单位是 MHz，收到 %g 过大（50 MHz 写 --clk 50）" % args.clk,
        }, ensure_ascii=False, allow_nan=False))
        return 2
    _b = getattr(args, "baud", None)
    if isinstance(_b, (int, float)) and _b and not (50 <= _b <= 20000000):
        print(json.dumps({
            "error": "--baud 单位是 bit/s，收到 %g 不在 50~20M 的合理范围" % _b,
            "hint": "115200 直接写 115200",
        }, ensure_ascii=False))
        return 2

    try:
        if args.cmd == "list":
            names = ["uart", "timer", "i2c-rp", "i2c-time", "can-bit", "adc-rad", "rc",
                     "spi", "spi-time", "nyquist", "deadtime", "fpga-uart", "fpga-slack", "fpga-pwm",
                     "wdg", "pll", "divider", "ntc", "rc-settle", "ppm",
                     "fpga-i2c", "fpga-debounce", "fpga-cdc", "fpga-fifo",
                     "esp32-clk", "rp2040-uart", "pwm-dim", "ws2812", "servo", "stepper", "serial-baud",
                     "rtc-drift", "usb-clk", "battery", "modbus-silence", "flash-wear", "sensor-lsb",
                     "xtal-load", "ldo-thermal", "adc-sample", "rs485-term", "opamp-bw", "ota-time",
                     "clock"]
            print("共 %d 个计算器：\n" % len(names))
            print("\n".join("- " + n for n in names))
            return 0
        if args.cmd == "demo":
            cases = [
                ("uart 72M@115200", lambda: calc_uart(72e6, 115200), True),
                ("uart 8M@921600", lambda: calc_uart(8e6, 921600), False),
                ("timer 72M@1k", lambda: calc_timer(72e6, freq=1000), True),
                ("i2c-rp fast 100pF", lambda: calc_i2c_rp("fast", 100), True),
                ("i2c-rp fast 500pF", lambda: calc_i2c_rp("fast", 500), False),
                ("can 42M@500k@87.5", lambda: calc_can(42e6, 500e3, 87.5), True),
                ("nyquist 1k/100", lambda: calc_nyquist(1000, 100), True),
                ("nyquist 150/100", lambda: calc_nyquist(150, 100), False),
                ("fpga-uart 50M@115200", lambda: calc_fpga_uart(50e6, 115200), True),
                ("fpga-slack 10/2.5/3.2/3.1/0.8", lambda: calc_fpga_slack(10, 2.5, 3.2, 3.1, 0.8), True),
                ("fpga-slack 9/2.5/3.2/3.1/0.8", lambda: calc_fpga_slack(9, 2.5, 3.2, 3.1, 0.8), False),
                ("fpga-pwm 50M@20k", lambda: calc_fpga_pwm(50e6, 20e3), True),
                ("wdg 40k/256/625 ≈4s", lambda: calc_wdg(40000, 256, 625), True),
                ("pll 8M/4/80/2=80M", lambda: calc_pll(8e6, 4, 80, 2), True),
                ("pll 8M/1/168/2 VCO 超窗", lambda: calc_pll(8e6, 1, 168, 2), False),
                ("divider 12V→3.3V", lambda: calc_divider(12.0, 3.3), True),
                ("ntc 10k B3950@50°C", lambda: calc_ntc(10000, 3950, 50), True),
                ("rc-settle 10k/100n/10bit", lambda: calc_rc_settle(10000, 100e-9, 10), True),
                ("ppm 8M ±20", lambda: calc_ppm(8e6, 20), True),
                ("fpga-i2c 50M/250@100k", lambda: calc_fpga_i2c(50, 250), True),
                ("fpga-i2c 50M/250@400k", lambda: calc_fpga_i2c(50, 250, 400e3), False),
                ("fpga-fifo 稳态不积压", lambda: calc_fpga_uart_fifo(115200, 230400, 64, 128), True),
                ("fpga-fifo 稳态积压", lambda: calc_fpga_uart_fifo(230400, 115200, 64, 128), False),
                ("rp2040-uart 125M@115200", lambda: calc_rp2040_uart(125e6, 115200), True),
                ("pwm-dim 72M@1k 16位", lambda: calc_pwm_dim(72e6, 1000), True),
                ("pwm-dim 8M@40k 不足8位", lambda: calc_pwm_dim(8e6, 40e3), False),
                ("ws2812 标称", lambda: calc_ws2812(300, 800), True),
                ("ws2812 T1H 偏短", lambda: calc_ws2812(300, 400), False),
                ("servo 1500µs", lambda: calc_servo(pulse_us=1500), True),
                ("servo 超程", lambda: calc_servo(pulse_us=3000), False),
                ("stepper 脉宽合规", lambda: calc_stepper(pulse_us=5), True),
                ("stepper 脉宽丢步", lambda: calc_stepper(pulse_us=1), False),
                ("rtc-drift 20ppm", lambda: calc_rtc_drift(20, 30), True),
                ("usb-clk 72M", lambda: calc_usb_clk(72e6, ""), True),
                ("usb-clk 66M", lambda: calc_usb_clk(66e6, ""), False),
                ("modbus 9600", lambda: calc_modbus_silence(9600), True),
                ("flash-wear 5年", lambda: calc_flash_wear(64, 2, 10000, 16), True),
                ("flash-wear 不足", lambda: calc_flash_wear(64, 1000, 10000, 1), False),
                ("sensor-lsb accel 2g", lambda: calc_sensor_lsb(8192, 2.0, 16), True),
                ("xtal-load 12p/5p", lambda: calc_xtal_load(12, 5), True),
                ("ldo 12→3.3 300mA SOT223", lambda: calc_ldo_thermal(12, 3.3, 0.3), False),
                ("adc 12cyc@30M Rsrc10k", lambda: calc_adc_sample(12, 30e6, 10000), False),
                ("rs485 5V 2node", lambda: calc_rs485_term(5, 2), True),
                ("opamp 1M GBW gain10", lambda: calc_opamp_bw(1, 10), True),
                ("ota 256K@115200", lambda: calc_ota_time(256, 115200), False),
                ("clock F407 8M@168M", lambda: _clock_demo("STM32F407", 8e6, 168e6), True),
                ("clock F407 目标 200M 超上限", lambda: _clock_demo("STM32F407", 8e6, 200e6), False),
                ("clock F103 8M@72M", lambda: _clock_demo("STM32F103", 8e6, 72e6), True),
                ("clock G431 16M@170M", lambda: _clock_demo("STM32G431", 16e6, 170e6), True),
            ]
            failed = []
            for name, fn, expect in cases:
                ok, _ = fn()
                status = "PASS" if ok == expect else "FAIL"
                if ok != expect:
                    failed.append(name)
                print("%-32s expect=%-5s got=%-5s %s" % (name, expect, ok, status))
            if failed:
                print("\n回归失败：%s" % ", ".join(failed))
                return 1
            print("\n自检通过：%d 个已知答案全部命中。" % len(cases))
            return 0

        if args.cmd == "clock":
            return _run_clock(args, parser)

        funcs = {
            "uart": lambda: calc_uart(args.pclk, args.baud, args.os),
            "timer": lambda: calc_timer(args.pclk, getattr(args, "freq", None),
                                        getattr(args, "psc", None), getattr(args, "arr", None)),
            "i2c-rp": lambda: calc_i2c_rp(args.bus, args.cb, args.vdd),
            "i2c-time": lambda: calc_i2c_time(args.bus, args.nbytes),
            "can-bit": lambda: calc_can(args.clk, args.baud, args.sp, args.family),
            "adc-rad": lambda: calc_adc_rad(args.ts, args.fadc,
                                            getattr(args, "nbits", 12), getattr(args, "cs", 8.0),
                                            getattr(args, "radc", 0.0)),
            "rc": lambda: calc_rc(getattr(args, "r", None), getattr(args, "c", None),
                                  getattr(args, "fc", None)),
            "spi": lambda: calc_spi(args.fclk, args.div),
            "nyquist": lambda: calc_nyquist(args.fs, args.fbw),
            "deadtime": lambda: calc_deadtime(args.fsw, args.dt),
            "fpga-uart": lambda: calc_fpga_uart(args.clk, args.baud),
            "fpga-slack": lambda: calc_fpga_slack(args.tclk, args.tco, args.tlogic, args.troute, args.tsu),
            "fpga-pwm": lambda: calc_fpga_pwm(args.clk, args.fpwm),
            "wdg": lambda: calc_wdg(args.clk, args.presc, args.reload),
            "pll": lambda: calc_pll(args.clkin, args.m, args.n, args.p,
                                    getattr(args, "vcomin", 100e6), getattr(args, "vcomax", 200e6)),
            "divider": lambda: calc_divider(args.vin, args.vout,
                                            getattr(args, "current_ua", None)),
            "ntc": lambda: calc_ntc(args.r25, args.beta, args.temp),
            "rc-settle": lambda: calc_rc_settle(args.r, args.c,
                                                getattr(args, "nbits", 10)),
            "ppm": lambda: calc_ppm(args.base, args.ppm),
            "fpga-i2c": lambda: calc_fpga_i2c(args.clk, args.clk_div,
                                              getattr(args, "rate", 100e3)),
            "fpga-debounce": lambda: calc_fpga_debounce(args.clk, args.ms,
                                                        getattr(args, "stages", 2)),
            "fpga-cdc": lambda: calc_fpga_cdc(),
            "fpga-fifo": lambda: calc_fpga_uart_fifo(getattr(args, "tx_bps", 0),
                                                     getattr(args, "read_bps", 1),
                                                     getattr(args, "burst", 0),
                                                     getattr(args, "depth", 0)),
            "esp32-clk": lambda: calc_esp32_clk(getattr(args, "div", None),
                                                getattr(args, "target", None)),
            "rp2040-uart": lambda: calc_rp2040_uart(args.clk_peri, args.baud),
            "pwm-dim": lambda: calc_pwm_dim(args.clk, args.fpwm),
            "ws2812": lambda: calc_ws2812(args.t0h, args.t1h,
                                          getattr(args, "t0l", None), getattr(args, "t1l", None)),
            "servo": lambda: calc_servo(getattr(args, "pulse_us", None),
                                        getattr(args, "angle", None),
                                        getattr(args, "range", 180.0)),
            "stepper": lambda: calc_stepper(getattr(args, "pulse_us", None),
                                            getattr(args, "step_deg", 1.8),
                                            getattr(args, "microstep", 16),
                                            getattr(args, "rpm", None),
                                            getattr(args, "pclk", None)),
            "serial-baud": lambda: calc_serial_baud(getattr(args, "module", None)),
            "rtc-drift": lambda: calc_rtc_drift(args.ppm, getattr(args, "days", 1.0)),
            "usb-clk": lambda: calc_usb_clk(args.fclk, ""),
            "battery": lambda: calc_battery(args.mah, args.current_ma,
                                            not getattr(args, "no_derate", False),
                                            getattr(args, "days_per_charge", None)),
            "modbus-silence": lambda: calc_modbus_silence(args.baud),
            "flash-wear": lambda: calc_flash_wear(getattr(args, "page", None), args.freq,
                                                  getattr(args, "cycles", 10000.0),
                                                  getattr(args, "pages", 1),
                                                  getattr(args, "record_bytes", None)),
            "spi-time": lambda: calc_spi_time(args.nbytes, args.sck),
            "sensor-lsb": lambda: calc_sensor_lsb(args.raw, args.fsr,
                                                  getattr(args, "nbits", 16),
                                                  getattr(args, "unipolar", False)),
            "xtal-load": lambda: calc_xtal_load(args.cl, args.cstray),
            "ldo-thermal": lambda: calc_ldo_thermal(args.vin, args.vout, args.iout, args.ta, args.rthja),
            "adc-sample": lambda: calc_adc_sample(args.ts, args.fadc, args.rsrc,
                                                  getattr(args, "nbits", 12), getattr(args, "cs", 8.0),
                                                  getattr(args, "radc", 0.0)),
            "rs485-term": lambda: calc_rs485_term(args.vcc, args.nodes, args.rterm,
                                                  getattr(args, "target_vab", 0.2)),
            "opamp-bw": lambda: calc_opamp_bw(args.gbw_mhz, args.gain),
            "ota-time": lambda: calc_ota_time(args.size_kb, args.baud, args.page_kb,
                                              args.erase_ms, args.write_ms, args.chunk),
        }
        if args.cmd not in funcs:
            parser.print_help()
            return 2
        ok, lines = funcs[args.cmd]()
        if inputs_echo:
            lines = lines + ["输入三元组（value/unit/source）：" + json.dumps(inputs_echo, ensure_ascii=False)]
        if args.format == "json":
            payload = {"tool": "embedded-timing-calc", "version": __version__,
                       "calc": args.cmd, "pass": ok, "lines": lines}
            if inputs_echo:
                payload["inputsWithSource"] = inputs_echo
            if getattr(args, "risk_label", False):
                payload["riskLabel"] = "Read-Only / Headless"
            if _obj_has_nonfinite(payload):
                print(json.dumps({"tool": "embedded-timing-calc", "version": __version__,
                                  "pass": False, "error": "计算结果含非有限数值", "code": "E_RANGE"},
                                 ensure_ascii=False, indent=2, allow_nan=False))
                return 2
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print("\n".join(lines))
        return 0 if ok else 1
    except CalcError as exc:
        msg = "%s：%s" % (exc.code, exc)
        if args.format == "json":
            print(json.dumps({"tool": "embedded-timing-calc", "version": __version__,
                              "calc": getattr(args, "cmd", "?"), "pass": False,
                              "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(msg)
        return 2


if __name__ == "__main__":
    sys.exit(main())
