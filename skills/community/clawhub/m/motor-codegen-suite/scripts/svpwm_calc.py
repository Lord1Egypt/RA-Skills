#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SVPWM 数值计算（2026-12-09 补）：此前 svpwm 模式只出代码，没有
"给 αβ 电压 → 扇区 / 有效矢量时间 / 三相占空比 / 调制比"的数值入口。纯标准库。

算法：零序注入（min-max）法——与七段式 SVPWM 在线性区数学等价，便于手算核对。
  反 Clarke（等幅值）  va = vα；vb = −vα/2 + (√3/2)·vβ；vc = −vα/2 − (√3/2)·vβ
  零序注入            voff = −(max + min)/2；vx' = vx + voff
  占空比              dx = 1/2 + vx'/Vbus
  线性区上限          |v| ≤ Vbus/√3（调制比 m = |v|·√3/Vbus ≤ 1）
  有效矢量时间        扇区内角 θ'：T1/Ts = (√3·|v|/Vbus)·sin(60° − θ')，T2/Ts = (√3·|v|/Vbus)·sin(θ')
死区寄存器编码见 core.stm32_dtg（platform 模式使用）。
扇区号：扇区 k = floor(θ/60°) + 1（θ 为 αβ 平面电角度，逆时针）。
同时给出 TI SVGEN 的 N = sign(A) + 2·sign(B) + 4·sign(C) 便于与 TI 口径的代码对照
（映射：扇区 1..6 ↔ N = 3,1,5,4,6,2）。

过调制（m > 1）：本工具不冒充过调制策略。输出 reachable=false 与按比例缩放到
线性边界的参考占空比（saturated_duties）：d' = 0.5 + (d - 0.5) / m，即把电压幅值
整体缩到 Vbus/√3，保持电压矢量方向不变（不是逐相截断）。真实过调制需要
六阶梯/非线性压缩，另行设计。
"""

import math

_TI_N = (3, 1, 5, 4, 6, 2)


def svpwm_duties(valpha, vbeta, vbus):
    if vbus <= 0:
        raise ValueError("vbus 必须为正")
    va = valpha
    vb = -valpha / 2.0 + math.sqrt(3.0) / 2.0 * vbeta
    vc = -valpha / 2.0 - math.sqrt(3.0) / 2.0 * vbeta
    vmax, vmin = max(va, vb, vc), min(va, vb, vc)
    voff = -(vmax + vmin) / 2.0
    duty = [0.5 + (v + voff) / vbus for v in (va, vb, vc)]
    amp = math.hypot(valpha, vbeta)
    v_linear = vbus / math.sqrt(3.0)
    m = amp / v_linear if v_linear > 0 else float("inf")
    theta = math.degrees(math.atan2(vbeta, valpha)) % 360.0
    sector = int(theta // 60.0) + 1
    theta_in = math.radians(theta - 60.0 * (sector - 1))
    scale = math.sqrt(3.0) * amp / vbus if vbus > 0 else 0.0
    t1 = scale * math.sin(math.radians(60.0) - theta_in)
    t2 = scale * math.sin(theta_in)
    # TI SVGEN 的 N 值
    A = 1 if vbeta > 0 else 0
    B = 1 if (-vbeta + math.sqrt(3.0) * valpha) / 2.0 > 0 else 0
    C = 1 if (-vbeta - math.sqrt(3.0) * valpha) / 2.0 > 0 else 0
    n_ti = A + 2 * B + 4 * C

    out = {
        "vbus": vbus,
        "v_alpha": valpha,
        "v_beta": vbeta,
        "V_amplitude": round(amp, 6),
        "theta_deg": round(theta, 4),
        "sector": sector,
        "ti_svgen_N": n_ti,
        "duties_abc": [round(d, 6) for d in duty],
        "T1_over_Ts": round(t1, 6),
        "T2_over_Ts": round(t2, 6),
        "T0_over_Ts": round(1.0 - t1 - t2, 6),
        "modulation_index": round(m, 6),
        "V_linear_limit": round(v_linear, 6),
        "reachable_linear_region": bool(m <= 1.0 + 1e-12),
        "source": ("零序注入法（与七段式 SVPWM 线性区等价）；T1/T2 几何式；"
                   "扇区号 TI SVGEN_DQ 映射 1..6↔N=3,1,5,4,6,2"),
    }
    if m > 1.0 + 1e-12:
        out["overmodulation"] = {
            "status": "UNVERIFIED",
            "reason": "调制比 %.4f > 1，超出线性区；本工具不给过调制占空比（需六阶梯/非线性压缩策略）" % m,
            # 2026-12-22 fix：按比例缩放到线性边界（保持矢量方向）——
            # 旧实现逐相 clip 到 [0,1]，既扭曲方向，对超圆形极限的输入也压不下来。
            "saturated_duties_abc": [round(0.5 + (d - 0.5) / m, 6) for d in duty],
        }
    return out
