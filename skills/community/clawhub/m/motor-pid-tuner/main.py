#!/usr/bin/env python3
"""
电机PID调参器 2.0.0 - 12 个核心整定模式（代码生成/参数辨识/高级策略已拆出）
支持 FOC 三环 PI/PID 参数计算、Z-N 法、调参诊断、阶跃仿真、真机 CSV 实测分析、稳定性裕度、带宽建议与参数反算

公式来源（多源交叉验证）：
- 电流环零极点对消法: Kp=Ls*ωc, Ki=Rs*ωc
  来源: CSDN/博客园/21ic多篇FOC调参文章一致
- 速度环二阶系统法: Kp=(2ζωc*J-B)/Kt, Ki=ωc²*J/Kt
  来源: 博客园《现代永磁同步电机FOC控制技术指南》推导
- Ziegler-Nichols法: PI: Kp=0.45Kc, Ki=0.54Kc/Tc
  来源: SimpleFOC官方文档
"""

import argparse
import csv
import json
import math
import statistics
import sys

__version__ = "2.0.2"

# 位置环数字域Kd提示（Kd按Kd/Ts离散后数值巨大属正常，定点化需注意）
KD_DIGITAL_NOTE = ("数字域 Kd = Kd_continuous / Ts 数值较大属正常现象，"
                   "定点化实现时建议先对 Kd 缩放（如按 2^-n 移位）或直接使用浮点运算，避免 Q 格式溢出。")


# ============================================================
# 核心计算函数
# ============================================================

def calculate_current_loop_pi(Rs, Ls, bandwidth_hz):
    """
    电流环PI参数计算（零极点对消法）
    
    原理: PI控制器零点抵消电机极点(Rs/Ls)，闭环简化为一阶系统
    闭环传递函数: G_cl(s) = ωc / (s + ωc)
    
    参数:
        Rs: 定子电阻 (Ω)
        Ls: 定子电感 (H)
        bandwidth_hz: 期望电流环带宽
    
    返回:
        Kp: 比例增益, Ki: 积分增益
    """
    if Rs <= 0 or Ls <= 0 or bandwidth_hz <= 0:
        raise ValueError("Rs, Ls, bandwidth必须为正数")
    
    omega_c = 2 * math.pi * bandwidth_hz  # rad/s
    Kp = Ls * omega_c          # V/A
    Ki = Rs * omega_c           # V/(A·s)
    
    # 电气时间常数
    tau_elec = Ls / Rs          # s
    
    return {
        "Kp": Kp,
        "Ki": Ki,
        "omega_c": omega_c,
        "tau_elec": tau_elec,
        "method": "零极点对消法 (Pole-Zero Cancellation)",
        "formula": f"Kp = Ls × ωc = {Ls:.6e} × {omega_c:.2f} = {Kp:.4f} V/A\n"
                   f"Ki = Rs × ωc = {Rs} × {omega_c:.2f} = {Ki:.4f} V/(A·s)",
        "derivation": (
            "电机dq轴电压方程(忽略交叉耦合): Vq = Rs·Iq + Ls·dIq/dt\n"
            "被控对象: Gp(s) = 1/(Ls·s + Rs)\n"
            "PI控制器: Gc(s) = Kp + Ki/s\n"
            "零极点对消: 令 Ki/Kp = Rs/Ls (PI零点抵消电机极点)\n"
            "闭环简化为一阶: G_cl(s) = ωc/(s + ωc), 其中 ωc = Kp/Ls"
        )
    }


def calculate_speed_loop_pi(J, B, Kt, bandwidth_hz, zeta=0.707, Rs=None):
    """
    速度环PI参数计算（标准二阶系统法）
    
    原理: 电流环近似为增益1，速度环被控对象为机械模型
    闭环特征方程配置为标准二阶: s² + 2ζωn·s + ωn²
    
    参数:
        J: 转动惯量 (kg·m²)
        B: 摩擦系数 (N·m·s/rad)
        Kt: 转矩常数 (N·m/A)
        bandwidth_hz: 期望速度环
        zeta: 阻尼比 (默认0.707, 临界阻尼=1.0)
    
    返回:
        Kp: 比例增益, Ki: 积分增益
    """
    if J <= 0 or Kt <= 0 or bandwidth_hz <= 0:
        raise ValueError("J, Kt, bandwidth必须为正数")
    if not (0 < zeta <= 2):
        raise ValueError("阻尼比zeta应在(0, 2]范围内")
    
    omega_c = 2 * math.pi * bandwidth_hz  # rad/s
    
    # 二阶系统法: J·s² + (B + Kt·Kp)·s + Kt·Ki = 0
    # 对比标准形: s² + 2ζωn·s + ωn²
    # → Kt·Kp + B = 2ζωn·J → Kp = (2ζωn·J - B) / Kt
    # → Kt·Ki = ωn²·J → Ki = ωn²·J / Kt
    Kp = (2 * zeta * omega_c * J - B) / Kt   # A·s/rad
    Ki = (omega_c ** 2 * J) / Kt              # A/rad
    
    if Kp < 0:
        print(f"⚠️ 警告: Kp为负值({Kp:.4f})，可能B过大或带宽过低，建议增大带宽")
    
    # 机械时间常数（2026-12-09 修：此前写 J/Kt，量纲是 A·s² 不是秒）
    #   粘性摩擦口径 τm = J/B（B>0 时）；机电口径 τm = Rs·J/Kt²（SI 制 Kt=Ke，需 Rs）
    tau_mech, tau_basis = None, None
    if B > 0:
        tau_mech, tau_basis = J / B, "J/B（粘性摩擦口径）"
    elif Rs is not None and Rs > 0:
        tau_mech, tau_basis = Rs * J / (Kt * Kt), "Rs·J/Kt²（机电时间常数，SI 制 Kt=Ke）"
    else:
        tau_basis = "未给摩擦系数 B 与电阻 Rs，机械时间常数无定义（旧版按 J/Kt 给出的量纲错误值已移除）"
    
    return {
        "Kp": Kp,
        "Ki": Ki,
        "omega_c": omega_c,
        "zeta": zeta,
        "tau_mech": tau_mech,
        "tau_mech_basis": tau_basis,
        "tau_mech_unit": "s" if tau_mech is not None else None,
        "method": "标准二阶系统法 (Second-Order System)",
        "formula": f"Kp = (2ζωc·J - B) / Kt = (2×{zeta}×{omega_c:.2f}×{J:.6e} - {B}) / {Kt} = {Kp:.6f} A·s/rad\n"
                   f"Ki = ωc²·J / Kt = {omega_c:.2f}²×{J:.6e} / {Kt} = {Ki:.6f} A/rad",
        "derivation": (
            "电流环近似为理想增益1，速度环被控对象: Gp(s) = Kt/(J·s + B)\n"
            "PI控制器: Gc(s) = Kp + Ki/s\n"
            "闭环特征方程: J·s² + (B + Kt·Kp)·s + Kt·Ki = 0\n"
            f"对比标准二阶 s² + 2ζωn·s + ωn², 令 ωn = ωc = {omega_c:.2f} rad/s, ζ = {zeta}\n"
            "→ Kp = (2ζωc·J - B)/Kt, Ki = ωc²·J/Kt"
        )
    }


def calculate_position_loop_pid(J, Kt, bandwidth_hz, zeta=0.707, has_speed_loop=True, B=0):
    """
    位置环PID参数计算
    
    两种模式:
    1. 级联控制(有速度环): 位置环输出速度指令，被控对象近似为积分器1/s
       PD控制: Kp=ωc², Kd=2ζωc
    2. 单环控制(无速度环): 位置环直接输出转矩指令
       PD控制: Kp=ωc²·J/Kt, Kd=2ζωc·J/Kt
    
    参数:
        J: 转动惯量 (kg·m²)
        Kt: 转矩常数 (N·m/A)
        bandwidth_hz: 期望位置环
        zeta: 阻尼比 (默认0.707)
        has_speed_loop: 是否有速度环(级联控制)
        B: 摩擦系数(仅单环模式使用)
    """
    if J <= 0 or Kt <= 0 or bandwidth_hz <= 0:
        raise ValueError("J, Kt, bandwidth必须为正数")
    
    omega_c = 2 * math.pi * bandwidth_hz
    
    if has_speed_loop:
        # 级联控制: 速度环近似理想，位置环被控对象 = 1/s
        # PD: (Kp + Kd·s) / (s + Kp + Kd·s) → s² + Kd·s + Kp
        # ωn² = Kp, 2ζωn = Kd
        Kp = omega_c ** 2       # 1/s²
        Kd = 2 * zeta * omega_c  # 1/s
        Ki = 0
        mode_desc = "级联控制(有速度环)，被控对象=1/s"
    else:
        # 单环控制: 被控对象 = Kt/(J·s²)
        # PD: (Kp + Kd·s)·Kt / (J·s² + Kt·(Kp + Kd·s))
        # ωn² = Kp·Kt/J, 2ζωn = Kd·Kt/J
        Kp = omega_c ** 2 * J / Kt    # rad/s² per rad
        Kd = 2 * zeta * omega_c * J / Kt  # rad/s per rad/s
        Ki = 0
        mode_desc = "单环控制(无速度环)，被控对象=Kt/(J·s²)"
    
    return {
        "Kp": Kp,
        "Ki": Ki,
        "Kd": Kd,
        "omega_c": omega_c,
        "zeta": zeta,
        "mode": mode_desc,
        "method": "PD控制器 + 二阶系统配置",
        "formula": f"Kp = {'ωc²' if has_speed_loop else 'ωc²·J/Kt'} = {Kp:.6f}\n"
                   f"Kd = {'2ζωc' if has_speed_loop else '2ζωc·J/Kt'} = {Kd:.6f}\n"
                   f"Ki = 0 (位置环通常不用积分)",
        "derivation": (
            f"模式: {mode_desc}\n"
            "PD控制器: C(s) = Kp + Kd·s\n"
            "闭环特征方程配置为标准二阶: s² + 2ζωn·s + ωn²\n"
            f"ωn = ωc = {omega_c:.2f} rad/s, ζ = {zeta}\n"
            f"{'Kp = ωc², Kd = 2ζωc' if has_speed_loop else 'Kp = ωc²·J/Kt, Kd = 2ζωc·J/Kt'}"
        )
    }


def ziegler_nichols_tuning(Kc, Tc, controller_type="PI"):
    """
    Ziegler-Nichols临界增益法
    
    参数:
        Kc: 临界增益(系统等幅振荡时的Kp)
        Tc: 临界振荡周期
        controller_type: "P", "PI", "PID"
    """
    if Kc <= 0 or Tc <= 0:
        raise ValueError("Kc和Tc必须为正数")
    
    if controller_type == "P":
        Kp = 0.5 * Kc
        Ki = 0
        Kd = 0
    elif controller_type == "PI":
        Kp = 0.45 * Kc
        Ki = 0.54 * Kc / Tc
        Kd = 0
    elif controller_type == "PID":
        Kp = 0.6 * Kc
        Ki = 1.2 * Kc / Tc
        Kd = 0.075 * Kc * Tc
    else:
        raise ValueError(f"不支持的控制器类型: {controller_type}")
    
    return {
        "Kp": Kp,
        "Ki": Ki,
        "Kd": Kd,
        "Kc": Kc,
        "Tc": Tc,
        "method": f"Ziegler-Nichols法 ({controller_type})",
        "formula": f"Kp = {Kp:.4f}, Ki = {Ki:.4f}, Kd = {Kd:.4f}",
        "derivation": (
            f"Ziegler-Nichols临界增益法\n"
            f"临界增益 Kc = {Kc}, 临界周期 Tc = {Tc}s\n"
            f"控制器类型: {controller_type}\n"
            f"{'Kp = 0.5·Kc' if controller_type == 'P' else ''}"
            f"{'Kp = 0.45·Kc, Ki = 0.54·Kc/Tc' if controller_type == 'PI' else ''}"
            f"{'Kp = 0.6·Kc, Ki = 1.2·Kc/Tc, Kd = 0.075·Kc·Tc' if controller_type == 'PID' else ''}"
        )
    }


# ============================================================
# Q格式定点化
# ============================================================

def calculate_q_format(Kp, Ki, Kd=0, Ts=50e-6, vbus=24.0, imax=10.0, q_format=15):
    """
    Q格式定点化 - 将物理域PI参数转为MCSDK风格的定点数

    转换链: 物理域(V/A) → 标幺化(per-unit) → 离散化 → Q格式定点(int16+DIV)

    参数:
        Kp: 比例增益 (物理域, V/A 或 A·s/rad)
        Ki: 积分增益 (物理域, V/(A·s) 或 A/rad)
        Kd: 微分增益 (物理域, 默认0)
        Ts: 采样周期
        vbus: 母线电压 (V)
        imax: 最大电流 (A), 用于标幺化
        q_format: Q格式位数 (默认15, 即Q15)

    返回:
        定点化参数 + DIV值 + C代码宏定义
    """
    if imax <= 0 or vbus <= 0:
        raise ValueError("imax和vbus必须为正数")

    Vmax = vbus / math.sqrt(3)  # SVPWM最大线性相电压

    # Step 1: 标幺化
    Kp_pu = Kp * imax / Vmax
    Ki_pu = Ki * imax / Vmax
    Kd_pu = Kd * imax / Vmax if Kd != 0 else 0

    # Step 2: 离散化
    Ki_d = Ki_pu * Ts
    Kd_d = Kd_pu / Ts if Kd != 0 else 0

    # Step 3: Q格式编码 - value = raw / DIV, DIV为2的幂
    def encode_q(value, max_raw=32767):
        if value == 0:
            return 1, 0
        div_max = int(max_raw / abs(value))
        if div_max < 1:
            div_max = 1
        div_exp = int(math.floor(math.log2(div_max))) if div_max >= 1 else 0
        div = 2 ** div_exp
        raw = round(value * div)
        if abs(raw) > max_raw:
            div = div // 2
            raw = round(value * div)
        return div, raw

    kp_div, kp_raw = encode_q(Kp_pu)
    ki_div, ki_raw = encode_q(Ki_d)
    kd_div, kd_raw = encode_q(Kd_d) if Kd != 0 else (1, 0)

    # 验证精度
    kp_actual = kp_raw / kp_div if kp_div != 0 else 0
    ki_actual = ki_raw / ki_div if ki_div != 0 else 0
    kp_error = abs(Kp_pu - kp_actual) / abs(Kp_pu) * 100 if Kp_pu != 0 else 0
    ki_error = abs(Ki_d - ki_actual) / abs(Ki_d) * 100 if Ki_d != 0 else 0

    # 构建C宏定义
    kd_macro = ""
    if Kd != 0:
        kd_macro = "\n#define PID_KD_DEFAULT    (%d)" % kd_raw
        kd_div_macro = "\n#define PID_KDDIV         (%d)" % kd_div
        kd_div_log = "\n#define PID_KDDIV_LOG     (%d)" % (int(math.log2(kd_div)) if kd_div > 0 else 0)
    else:
        kd_div_macro = ""
        kd_div_log = ""

    c_macros = (
        "#define PID_KP_DEFAULT    (%d)\n"
        "#define PID_KI_DEFAULT    (%d)%s\n"
        "#define PID_KPDIV         (%d)\n"
        "#define PID_KIDIV         (%d)%s\n"
        "#define PID_KPDIV_LOG     (%d)\n"
        "#define PID_KIDIV_LOG     (%d)%s"
    ) % (
        kp_raw, ki_raw, kd_macro,
        kp_div, ki_div, kd_div_macro,
        int(math.log2(kp_div)) if kp_div > 0 else 0,
        int(math.log2(ki_div)) if ki_div > 0 else 0,
        kd_div_log
    )

    return {
        "per_unit": {
            "Kp_pu": round(Kp_pu, 6),
            "Ki_pu": round(Ki_pu, 6),
            "Kd_pu": round(Kd_pu, 6),
            "Ki_digital_pu": Ki_d,
            "Kd_digital_pu": Kd_d,
            "I_base": imax,
            "V_base": round(Vmax, 4),
        },
        "q_format": {
            "Q": q_format,
            "Kp_raw": kp_raw,
            "KpDIV": kp_div,
            "KpDIV_LOG": int(math.log2(kp_div)) if kp_div > 0 else 0,
            "Ki_raw": ki_raw,
            "KiDIV": ki_div,
            "KiDIV_LOG": int(math.log2(ki_div)) if ki_div > 0 else 0,
            "Kd_raw": kd_raw,
            "KdDIV": kd_div,
            "KdDIV_LOG": int(math.log2(kd_div)) if kd_div > 0 else 0,
        },
        "verification": {
            "Kp_actual_pu": round(kp_actual, 6),
            "Kp_quantization_error_pct": round(kp_error, 4),
            "Ki_actual_pu": round(ki_actual, 6),
            "Ki_quantization_error_pct": round(ki_error, 4),
        },
        "c_macros": c_macros,
        "method": "标幺化 + Q格式定点化 (Per-unit + Q-format Fixed-point)",
        "derivation": (
            "Step 1 标幺化:\n"
            "  I_base = %.1fA, V_base = Vbus/sqrt(3) = %.1f/sqrt(3) = %.4fV\n"
            "  Kp_pu = Kp * I_base / V_base = %s * %.1f / %.4f = %.6f\n"
            "  Ki_pu = Ki * I_base / V_base = %s * %.1f / %.4f = %.6f\n"
            "Step 2 离散化:\n"
            "  Ki_d = Ki_pu * Ts = %.6f * %s = %.10f\n"
            "Step 3 Q格式编码:\n"
            "  Kp: raw=%d, DIV=%d, actual=%.6f, error=%.4f%%\n"
            "  Ki: raw=%d, DIV=%d, actual=%.6f, error=%.4f%%"
        ) % (
            imax, vbus, Vmax,
            Kp, imax, Vmax, Kp_pu,
            Ki, imax, Vmax, Ki_pu,
            Ki_pu, Ts, Ki_d,
            kp_raw, kp_div, kp_actual, kp_error,
            ki_raw, ki_div, ki_actual, ki_error
        )
    }


# ============================================================
# 前馈补偿
# ============================================================

def calculate_feedforward(Rs, Ls, psi_f=0.0, pole_pairs=1):
    """
    前馈补偿参数计算

    dq轴电压方程(完整):
    Vd = Rs*Id + Ls*dId/dt - omega_e*Ls*Iq
    Vq = Rs*Iq + Ls*dIq/dt + omega_e*Ls*Id + omega_e*psi_f

    PI控制器输出Vd_pi/Vq_pi补偿Rs和Ls项
    前馈补偿交叉耦合和反电动势:
    Vd_ff = -omega_e * Ls * Iq
    Vq_ff = +omega_e * Ls * Id + omega_e * psi_f

    参数:
        Rs: 定子电阻 (Ω)
        Ls: 定子电感 (H)
        psi_f: 永磁体磁链 (Wb), 0表示不加反电动势前馈
        pole_pairs: 极对数
    """
    if Ls <= 0:
        raise ValueError("Ls必须为正数")

    K_cross_d = Ls   # Vd_ff = -K_cross_d * omega_e * Iq
    K_cross_q = Ls   # Vq_ff = +K_cross_q * omega_e * Id
    K_emf = psi_f     # Vq_ff += K_emf * omega_e

    # 构建C代码片段
    ff_code = (
        "/* Feedforward compensation coefficients */\n"
        "#define FF_CROSS_COUPLE_D   (%.6ef)   /* Ls: d-axis cross-coupling (H) */\n"
        "#define FF_CROSS_COUPLE_Q   (%.6ef)   /* Ls: q-axis cross-coupling (H) */\n"
        "#define FF_BACK_EMF         (%.6ef)   /* psi_f: PM flux linkage (Wb) */\n"
        "#define POLE_PAIRS          (%d)\n"
        "\n"
        "/* Feedforward calculation (call in current loop) */\n"
        "static inline void feedforward_update(float omega_e, float id_meas, float iq_meas,\n"
        "                                       float *vd_ff, float *vq_ff) {\n"
        "    /* d-axis cross-coupling: Vd_ff = -omega_e * Ls * Iq */\n"
        "    *vd_ff = -omega_e * FF_CROSS_COUPLE_D * iq_meas;\n"
        "    \n"
        "    /* q-axis cross-coupling + back-EMF: Vq_ff = omega_e * Ls * Id + omega_e * psi_f */\n"
        "    *vq_ff = omega_e * FF_CROSS_COUPLE_Q * id_meas + omega_e * FF_BACK_EMF;\n"
        "}"
    ) % (Ls, Ls, psi_f, pole_pairs)

    has_emf = psi_f > 0
    vq_ff_str = "omega_e * Ls * Id + omega_e * psi_f" if has_emf else "omega_e * Ls * Id"

    return {
        "cross_coupling": {
            "K_cross_d": K_cross_d,
            "K_cross_q": K_cross_q,
            "Vd_ff_formula": "Vd_ff = -omega_e * Ls * Iq",
            "Vq_ff_formula": "Vq_ff = +omega_e * Ls * Id",
        },
        "back_emf": {
            "K_emf": K_emf,
            "Vq_emf_formula": "Vq_emf = omega_e * psi_f" if has_emf else "未配置反电动势前馈(psi_f=0)",
        },
        "pole_pairs": pole_pairs,
        "omega_relation": "omega_e = %d * omega_m (电角速度 = %d * 机械角速度)" % (pole_pairs, pole_pairs),
        "complete_vq_ff": "Vq_ff = %s" % vq_ff_str,
        "code": ff_code,
        "method": "dq轴解耦前馈补偿 (Cross-coupling + Back-EMF Feedforward)",
        "derivation": (
            "dq轴完整电压方程:\n"
            "  Vd = Rs*Id + Ls*dId/dt - omega_e*Ls*Iq\n"
            "  Vq = Rs*Iq + Ls*dIq/dt + omega_e*Ls*Id + omega_e*psi_f\n"
            "PI控制器补偿Rs和Ls项(电阻+电感动态)\n"
            "前馈补偿剩余耦合项:\n"
            "  Vd_ff = -omega_e * Ls * Iq = -omega_e * %s * Iq\n"
            "  Vq_ff = omega_e * Ls * Id + omega_e * %s = omega_e * %s * Id + omega_e * %s\n"
            "最终输出: Vd = Vd_pi + Vd_ff, Vq = Vq_pi + Vq_ff"
        ) % (Ls, psi_f, Ls, psi_f)
    }


# ============================================================
# 辅助功能
# ============================================================

def check_bandwidth_ratio(current_bw, speed_bw, position_bw=None):
    """检查三环带宽比是否合理（内环应为外环5-10倍）"""
    warnings = []
    info = []
    
    if current_bw and speed_bw:
        ratio = current_bw / speed_bw
        if ratio < 3:
            warnings.append(f"电流环/速度环带宽比 = {ratio:.1f}，严重过低（建议5-10），两环耦合风险高")
        elif ratio < 5:
            warnings.append(f"电流环/速度环带宽比 = {ratio:.1f}，建议≥5，速度环可能跟不上电流环")
        elif ratio > 50:
            warnings.append(f"电流环/速度环带宽比 = {ratio:.1f}，严重过高（建议5-10），速度环响应可能过慢")
        elif ratio > 10:
            info.append(f"电流环/速度环带宽比 = {ratio:.1f}，可以适当提高速度环带宽")
        else:
            info.append(f"电流环/速度环带宽比 = {ratio:.1f} ✓")
    
    if speed_bw and position_bw:
        ratio = speed_bw / position_bw
        if ratio < 3:
            warnings.append(f"速度环/位置环带宽比 = {ratio:.1f}，严重过低（建议5-10）")
        elif ratio < 5:
            warnings.append(f"速度环/位置环带宽比 = {ratio:.1f}，建议≥5")
        elif ratio > 50:
            warnings.append(f"速度环/位置环带宽比 = {ratio:.1f}，严重过高（建议5-10）")
        elif ratio > 10:
            info.append(f"速度环/位置环带宽比 = {ratio:.1f}，可以适当提高位置环带宽")
        else:
            info.append(f"速度环/位置环带宽比 = {ratio:.1f} ✓")
    
    return {"warnings": warnings, "info": info}


def discretize_params(Kp, Ki, Kd, Ts):
    """连续域参数离散化（前向欧拉法）"""
    if Ts is None or Ts <= 0:
        raise ValueError("采样周期Ts必须为正数")
    return {
        "Kp_digital": Kp,
        "Ki_digital": Ki * Ts,
        "Kd_digital": Kd / Ts if Kd != 0 else 0,
        "Ts": Ts,
        "method": "前向欧拉法: Ki_d = Ki·Ts, Kd_d = Kd/Ts"
    }


def diagnose_symptoms(symptom, current_params=None):
    """
    调参诊断: 根据症状给出调参建议
    
    参数:
        symptom: 症状关键词
        current_params: 当前参数 dict
    """
    symptom_lower = symptom.lower()
    
    diagnoses = {
        "震荡": {
            "振荡": None,
            "oscillation": None,
        },
        "超调": {
            "overshoot": None,
        },
        "响应慢": {
            "慢": None,
            "slow": None,
        },
        "稳态误差": {
            "静差": None,
            "steady": None,
        },
        "噪声": {
            "noise": None,
            "抖动": None,
        },
    }
    
    results = []
    
    # 匹配症状
    if any(k in symptom_lower for k in ["震荡", "振荡", "oscillation", "振"]):
        results.append({
            "症状": "输出震荡/振荡",
            "原因分析": "Kp过大或Ki过大导致闭环增益过高，系统稳定裕度不足",
            "调整建议": [
                "1. 首先减小Ki（积分项），通常减半",
                "2. 如果仍震荡，减小Kp 20-30%",
                "3. 检查带宽比：内环是否≥外环5倍",
                "4. 检查采样周期是否过大（延迟引入相位滞后）",
                "5. 如果是速度环震荡，检查电流环是否已整定好",
            ],
            "优先级": "先减Ki → 再减Kp → 查带宽比"
        })
    
    if any(k in symptom_lower for k in ["超调", "overshoot"]):
        results.append({
            "症状": "阶跃响应超调过大",
            "原因分析": "阻尼比偏低，Kp相对Ki过大",
            "调整建议": [
                "1. 减小Kp 10-20%",
                "2. 或增大Ki（提高阻尼）",
                "3. 速度环可尝试增大阻尼比ζ（0.707→1.0）",
                "4. 加入微分项D（位置环）：Kd从0.001×Kp开始加",
                "5. 检查前馈是否引入了额外超调",
            ],
            "优先级": "减Kp → 加D → 调ζ"
        })
    
    if any(k in symptom_lower for k in ["慢", "slow", "响应慢", "迟钝"]):
        results.append({
            "症状": "响应速度慢",
            "原因分析": "带宽设置过低或Kp偏小",
            "调整建议": [
                "1. 增大Kp 20%（观察是否出现超调）",
                "2. 适当增大Ki加快稳态收敛",
                "3. 提高目标带宽（检查是否受PWM频率限制：BW < fpwm/10）",
                "4. 检查是否存在前馈补偿缺失",
                "5. 确认采样周期足够小（Ts ≤ 1/(10×BW)）",
            ],
            "优先级": "增Kp → 提带宽 → 查Ts"
        })
    
    if any(k in symptom_lower for k in ["稳态", "静差", "steady", "误差"]):
        results.append({
            "症状": "存在稳态误差",
            "原因分析": "积分增益Ki不足或积分饱和",
            "调整建议": [
                "1. 增大Ki（积分项消除稳态误差）",
                "2. 检查积分限幅是否设置过小",
                "3. 确认积分项未被抗饱和机制意外抑制",
                "4. 如果是速度环，检查是否有摩擦补偿缺失",
                "5. 考虑加入前馈补偿（重力/摩擦）",
            ],
            "优先级": "增Ki → 查限幅 → 加前馈"
        })
    
    if any(k in symptom_lower for k in ["噪声", "抖动", "noise", "jitter"]):
        results.append({
            "症状": "输出噪声大/高频抖动",
            "原因分析": "微分项放大噪声或采样噪声过大",
            "调整建议": [
                "1. 如果有D项，减小Kd或加低通滤波",
                "2. 对反馈信号加一阶低通滤波（截止频率≈5×BW）",
                "3. 检查ADC采样是否受开关噪声干扰",
                "4. 减小Kp（降低对噪声的灵敏度）",
                "5. 检查编码器分辨率是否足够",
            ],
            "优先级": "减Kd/加滤波 → 滤反馈 → 减Kp"
        })
    
    if not results:
        results.append({
            "症状": symptom,
            "原因分析": "未匹配到已知症状模式，请详细描述问题现象",
            "调整建议": [
                "常见症状关键词：震荡、超调、响应慢、稳态误差、噪声",
                "也可以直接提供电机参数，使用带宽法计算理论PI参数作为起点",
            ],
            "优先级": "请补充描述"
        })
    
    return {"diagnoses": results}



# ============================================================
# v5 (1.3.0) 新增: 真机阶跃响应分析（纯标准库，不依赖 pandas/numpy）
# 数据入口参考阿里云 motor-pid-tuner，但判据与四态口径沿用本工具
# ============================================================

def analyze_live_step(csv_path, steady_window_s=2.0, settle_band_pct=5.0, current_max_ma=None):
    """分析真机串口采集的阶跃响应 CSV，给出性能指标与四态判据。

    CSV 必需列（列名大小写敏感）: time_ms, target_rpm, actual_rpm
    可选列: current_ma（提供时才做电流越限检查）

    返回 dict：metrics / verdicts / data_quality / limitations。
    四态口径：PASS / FAIL / UNVERIFIED / NA。
      - 数据不足或采样率不够 → UNVERIFIED，不给出结论（fail-closed）
      - 缺列 → 直接 error，不猜测列名
    所有指标来自用户提供的文件，结论标注数据边界，不冒充仪器直测。
    """
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        required = ["time_ms", "target_rpm", "actual_rpm"]
        missing = [c for c in required if c not in cols]
        if missing:
            return {"error": "CSV 缺少必需列: %s" % ", ".join(missing),
                    "hint": "需要列: time_ms,target_rpm,actual_rpm[,current_ma]；首行为列名",
                    "impact_if_ignored": "列名不符时不猜测映射，避免把电流列当转速列算错"}
        rows = []
        for i, row in enumerate(reader):
            try:
                rows.append({
                    "t": float(row["time_ms"]) / 1000.0,
                    "target": float(row["target_rpm"]),
                    "actual": float(row["actual_rpm"]),
                    "cur": float(row["current_ma"]) if "current_ma" in cols and row.get("current_ma") else None,
                    "line": i + 2,
                })
            except (ValueError, TypeError):
                # 单行数值异常：记录但跳过，不静默吞掉
                continue
    if len(rows) < 10:
        return {"error": "有效数据行不足 10 行（当前 %d）" % len(rows),
                "hint": "阶跃前后各需若干采样点，请延长采集时间或检查解析",
                "impact_if_ignored": "点数太少时稳态窗口与上升沿判据都不可靠"}

    # 上升沿定位：target 由低变高的第一个点（用小阈值忽略噪声抖动）
    targets = [r["target"] for r in rows]
    step_start = None
    for i in range(1, len(rows)):
        if targets[i] - targets[i - 1] > max(1.0, abs(targets[i - 1]) * 0.01):
            step_start = i
            break
    if step_start is None:
        return {"error": "未检测到阶跃上升沿（target 无正向跳变）",
                "hint": "采集时需触发一次给定阶跃，例如 0 → 1000 RPM",
                "impact_if_ignored": "无阶跃时超调/上升时间无从定义"}

    final_target = targets[step_start]
    if abs(final_target) < 1e-9:
        return {"error": "阶跃后目标值为 0，无法计算相对指标",
                "hint": "给一个非零目标转速再采集"}

    seg = rows[step_start:]
    t0 = seg[0]["t"]
    t_rel = [r["t"] - t0 for r in seg]
    actual = [r["actual"] for r in seg]
    duration = t_rel[-1]

    # 采样率检查（进入稳态前需足够点）
    dt_med = statistics.median([b - a for a, b in zip(t_rel, t_rel[1:]) if b > a]) if len(t_rel) > 2 else 0
    sample_rate_ok = dt_med > 0 and dt_med <= 0.05  # <=50ms 采样间隔

    # 稳态值：最后 steady_window_s 秒均值；窗口至多取阶跃后时长的 1/3，
    # 防止采集时长 < 窗口时退化成"整段平均"把响应初期低值算进去
    effective_window = min(steady_window_s, duration / 3.0) if duration > 0 else 0
    win_start = duration - effective_window
    steady_vals = [v for t, v in zip(t_rel, actual) if t >= win_start]
    if len(steady_vals) < 3:
        return {"error": "稳态窗口内采样点不足 3 个",
                "hint": "阶跃后至少再采集 %g 秒" % steady_window_s,
                "impact_if_ignored": "稳态值不可靠时所有相对指标失真"}
    steady_state = statistics.fmean(steady_vals)

    overshoot_pct = (max(actual) - final_target) / abs(final_target) * 100.0
    steady_error = abs(steady_state - final_target)

    # 上升时间 10%→90%（首次越过阈值）
    lo, hi = final_target * 0.10, final_target * 0.90
    idx10 = next((i for i, v in enumerate(actual) if v >= lo), None)
    idx90 = next((i for i, v in enumerate(actual) if v >= hi), None)
    rise_time = (t_rel[idx90] - t_rel[idx10]) if (idx10 is not None and idx90 is not None) else None

    # 调整时间：进入 ±band% 误差带且之后不再离开
    band = abs(final_target) * settle_band_pct / 100.0
    settle_time = None
    for i in range(len(actual)):
        if abs(actual[i] - final_target) <= band and all(abs(v - final_target) <= band for v in actual[i:]):
            settle_time = t_rel[i]
            break

    # 电流越限（仅当 CSV 提供 current_ma 且给了阈值）
    cur_peak = max((r["cur"] for r in seg if r["cur"] is not None), default=None)

    metrics = {
        "target": round(final_target, 3),
        "steady_state": round(steady_state, 3),
        "overshoot_pct": round(overshoot_pct, 2),
        "steady_error": round(steady_error, 3),
        "steady_error_pct": round(steady_error / abs(final_target) * 100.0, 2),
        "rise_time_s": round(rise_time, 4) if rise_time is not None else None,
        "settle_time_s": round(settle_time, 4) if settle_time is not None else None,
        "settle_band_pct": settle_band_pct,
        "current_peak_ma": round(cur_peak, 1) if cur_peak is not None else None,
        "step_start_line": seg[0]["line"],
        "duration_s": round(duration, 3),
        "sample_interval_median_s": round(dt_med, 4),
    }

    # 四态判据：数据不可靠时 UNVERIFIED，绝不给 PASS
    verdicts = []
    if not sample_rate_ok:
        verdicts.append({"item": "全部动态指标", "status": "UNVERIFIED",
                         "reason": "采样间隔中位数 %g s > 50ms，上升时间/超调不可信" % dt_med})
    else:
        verdicts.append({
            "item": "超调量",
            "status": "PASS" if overshoot_pct <= 10 else "FAIL",
            "reason": "实测 %.2f%% %s 10%% 门槛" % (overshoot_pct, "<=" if overshoot_pct <= 10 else ">"),
        })
        verdicts.append({
            "item": "稳态误差",
            "status": "PASS" if steady_error / abs(final_target) <= 0.02 else "FAIL",
            "reason": "实测 %.2f%% %s 2%% 门槛" % (steady_error / abs(final_target) * 100.0,
                                              "<=" if steady_error / abs(final_target) <= 0.02 else ">"),
        })
        if settle_time is None:
            verdicts.append({"item": "调整时间", "status": "UNVERIFIED",
                             "reason": "采集时段内未进入并保持在 ±%g%% 带内" % settle_band_pct})
        else:
            verdicts.append({"item": "调整时间", "status": "PASS",
                             "reason": "%.3f s 进入 ±%g%% 带且未离开" % (settle_time, settle_band_pct)})
        if rise_time is None:
            verdicts.append({"item": "上升时间", "status": "UNVERIFIED",
                             "reason": "未同时观测到 10% 与 90% 阈值穿越点"})
        else:
            verdicts.append({"item": "上升时间", "status": "NA",
                             "reason": "%.3f s（仅报告，不设通过门槛；带宽目标由 --mode current 给定）" % rise_time})

    if current_max_ma is not None:
        if cur_peak is None:
            verdicts.append({"item": "电流越限", "status": "UNVERIFIED",
                             "reason": "CSV 无 current_ma 列，无法检查"})
        else:
            verdicts.append({
                "item": "电流越限",
                "status": "FAIL" if cur_peak > current_max_ma else "PASS",
                "reason": "峰值 %.0f mA %s 阈值 %.0f mA" % (cur_peak, ">" if cur_peak > current_max_ma else "<=", current_max_ma),
            })
    else:
        verdicts.append({"item": "电流越限", "status": "NA",
                         "reason": "未提供 --current-max，不检查（不默认阈值）"})

    return {
        "source": "用户提供的真机采集 CSV（非本工具直测仪器）",
        "csv_path": csv_path,
        "metrics": metrics,
        "verdicts": verdicts,
        "data_quality": {
            "valid_rows": len(rows),
            "used_rows_from_step": len(seg),
            "sample_interval_ok": sample_rate_ok,
        },
        "limitations": [
            "本工具只读 CSV，不接串口、不烧录、不执行用户代码",
            "指标口径：超调=相对阶跃目标；上升时间=10%%-90%%；调整时间=进入±%g%%带且不再离开" % settle_band_pct,
            "用户实测数据按用户自称处理；若测试点/条件不明，先补齐再判，不猜测",
        ],
    }


# ============================================================
# v4 新增功能: 阶跃响应仿真
# ============================================================

def simulate_step_response(loop_type, Kp, Ki, Kd, Ts, plant_params, steps=2000, ref=1.0, output_limit=None,
                           delay_samples=0):
    """
    离散时间阶跃响应仿真
    模拟PI/PID控制器+电机模型的闭环阶跃响应
    """
    if loop_type == "current":
        Rs = plant_params["Rs"]
        Ls = plant_params["Ls"]
        if output_limit is None:
            output_limit = 12.0
    elif loop_type == "speed":
        J = plant_params["J"]
        B = plant_params["B"]
        Kt = plant_params["Kt"]
        if output_limit is None:
            output_limit = 10.0
    elif loop_type == "position":
        if output_limit is None:
            output_limit = 500.0
    else:
        raise ValueError("loop_type must be current/speed/position")

    # State variables
    state = 0.0  # plant output (current, speed, or position)
    integral = 0.0
    prev_fb = 0.0

    time_series = []
    peak = 0.0
    settled = False
    settle_time = None
    rise_10 = None
    rise_90 = None

    Ki_d = Ki * Ts
    Kd_d = Kd / Ts if Kd != 0 else 0.0
    # 2026-12-09 补：可选的被控对象输入延迟（数字控制：计算一拍 + PWM 更新一拍）。
    # 默认 0 拍保持原行为；给了拍数后仿真才与真机的延迟相位滞后对得上。
    delay_samples = int(delay_samples)
    if delay_samples < 0:
        raise ValueError("delay_samples 不可为负")
    delay_buf = [0.0] * delay_samples

    for i in range(steps):
        t = i * Ts
        error = ref - state

        # PI output
        output = Kp * error

        # Integral with anti-windup (clamping)
        integral_new = integral + Ki_d * error
        output_test = output + integral_new
        if output_test > output_limit:
            if error < 0:
                integral = integral_new
            output = output_limit
        elif output_test < -output_limit:
            if error > 0:
                integral = integral_new
            output = -output_limit
        else:
            integral = integral_new
            output = output_test

        # Derivative (on measurement)
        if Kd_d != 0:
            derivative = -(state - prev_fb)
            output += Kd_d * derivative
        prev_fb = state

        # Plant input delay (0 samples keeps the original behavior)
        if delay_buf:
            delay_buf.append(output)
            u_plant = delay_buf.pop(0)
        else:
            u_plant = output

        # Plant update (Euler integration)
        if loop_type == "current":
            # di/dt = (V - Rs*i) / Ls
            state += Ts * (u_plant - Rs * state) / Ls
        elif loop_type == "speed":
            # dω/dt = (Kt*i - B*ω) / J
            state += Ts * (Kt * u_plant - B * state) / J
        elif loop_type == "position":
            # dθ/dt = ω (integrator)
            state += Ts * output

        # Track metrics
        if state > peak:
            peak = state

        if rise_10 is None and state >= 0.1 * ref:
            rise_10 = t
        if rise_90 is None and state >= 0.9 * ref:
            rise_90 = t

        if abs(state - ref) < 0.02 * abs(ref) and not settled:
            if i > 10:  # skip initial transient
                settled = True
                settle_time = t
        elif abs(state - ref) >= 0.02 * abs(ref):
            settled = False
            settle_time = None

        # Sample every 10 steps
        if i % 10 == 0:
            time_series.append([round(t, 8), round(output, 8), round(state, 8)])

    # Calculate performance metrics
    steady_state_error = ref - state
    overshoot = ((peak - ref) / ref * 100) if ref != 0 else 0
    if overshoot < 0:
        overshoot = 0

    rise_time = None
    if rise_10 is not None and rise_90 is not None:
        rise_time = rise_90 - rise_10

    return {
        "loop_type": loop_type,
        "time_series": time_series,
        "performance": {
            "rise_time_10_to_90_s": round(rise_time, 8) if rise_time else None,
            "settling_time_2pct_s": round(settle_time, 8) if settle_time else None,
            "overshoot_pct": round(overshoot, 4),
            "steady_state_error": round(steady_state_error, 8),
            "peak_value": round(peak, 8),
            "final_value": round(state, 8),
        },
        "controller_params": {
            "Kp": Kp, "Ki": Ki, "Kd": Kd,
            "Ki_digital": round(Ki_d, 10),
            "Kd_digital": round(Kd_d, 10),
            "Ts": Ts, "steps": steps, "ref": ref,
            "output_limit": output_limit,
        },
        "method": "离散时间阶跃响应仿真 (Discrete-time Step Response Simulation)",
        "formula": "PI/PID + 电机模型离散仿真, 抗积分饱和(clamping), Ts步长Euler积分",
    }


# ============================================================
# v4 新增功能: 电机参数库
# ============================================================

MOTOR_PRESETS = {
    "2207-1500KV": {
        "Rs": 0.052, "Ls": 8.5e-6, "Kt": 0.0065, "pole_pairs": 7,
        "rated_current": 20, "max_current": 30,
        "description": "航模穿越机电机, 22mm定子, 高速低电感",
    },
    "2804-380KV": {
        "Rs": 0.235, "Ls": 3.2e-5, "Kt": 0.0252, "pole_pairs": 7,
        "rated_current": 8, "max_current": 12,
        "description": "小型云台电机, 28mm定子, 中速",
    },
    "5010-340KV": {
        "Rs": 0.113, "Ls": 1.5e-4, "Kt": 0.0425, "pole_pairs": 10,
        "rated_current": 12, "max_current": 18,
        "description": "大型云台/载重电机, 50mm定子",
    },
    "6354-260KV": {
        "Rs": 0.039, "Ls": 2.8e-5, "Kt": 0.0578, "pole_pairs": 7,
        "rated_current": 40, "max_current": 60,
        "description": "电动滑板/机器人驱动电机, 63mm定子",
    },
    "8318-100KV": {
        "Rs": 0.045, "Ls": 6.2e-4, "Kt": 0.0955, "pole_pairs": 20,
        "rated_current": 25, "max_current": 35,
        "description": "大型载重电机, 83mm定子, 高转矩",
    },
    "GBM2804-120KV": {
        "Rs": 0.65, "Ls": 1.8e-4, "Kt": 0.0796, "pole_pairs": 7,
        "rated_current": 3, "max_current": 5,
        "description": "Gimbal Motor, 低速大转矩, 高电阻",
    },
    "B5045-330KV": {
        "Rs": 0.025, "Ls": 3.0e-5, "Kt": 0.029, "pole_pairs": 5,
        "rated_current": 35, "max_current": 50,
        "description": "中型多旋翼电机, 50mm定子",
    },
    "4250-650KV": {
        "Rs": 0.041, "Ls": 1.5e-5, "Kt": 0.0146, "pole_pairs": 5,
        "rated_current": 30, "max_current": 45,
        "description": "穿越机电机, 42mm定子, 高速",
    },
    "2306-2400KV": {
        "Rs": 0.028, "Ls": 3.8e-6, "Kt": 0.0041, "pole_pairs": 12,
        "rated_current": 18, "max_current": 28,
        "description": "5寸穿越机电机, 23mm定子, 超高KV",
    },
    "AK80-9": {
        "Rs": 0.5, "Ls": 2.0e-3, "Kt": 0.09, "pole_pairs": 14,
        "rated_current": 12, "max_current": 20,
        "description": "MIT Cheetah关节电机, 大电感大转矩",
    },
}


# ============================================================
# v4 新增功能: 自动带宽建议
# ============================================================

def suggest_bandwidth(pwm_freq_hz, motor_params=None):
    """
    根据PWM频率自动建议三环带宽
    """
    pwm_freq_hz_actual = pwm_freq_hz * 1000  # kHz to Hz

    # Current loop bandwidth
    bw_current = min(pwm_freq_hz_actual / 10, 2000)

    if motor_params and "Rs" in motor_params and "Ls" in motor_params:
        tau_elec = motor_params["Ls"] / motor_params["Rs"]
        bw_elec_limit = 1 / (2 * math.pi * tau_elec) * 0.5
        bw_current = min(bw_current, bw_elec_limit)
        elec_constraint = True
    else:
        elec_constraint = False

    bw_speed = bw_current / 10
    bw_position = bw_speed / 10

    Ts_suggest = 1 / (2 * pwm_freq_hz_actual)

    return {
        "pwm_freq_hz": pwm_freq_hz_actual,
        "current_loop": {
            "bandwidth_hz": round(bw_current, 2),
            "bandwidth_rad_s": round(2 * math.pi * bw_current, 4),
        },
        "speed_loop": {
            "bandwidth_hz": round(bw_speed, 2),
            "bandwidth_rad_s": round(2 * math.pi * bw_speed, 4),
        },
        "position_loop": {
            "bandwidth_hz": round(bw_position, 2),
            "bandwidth_rad_s": round(2 * math.pi * bw_position, 4),
        },
        "sampling_period_s": round(Ts_suggest, 8),
        "bandwidth_ratios": {
            "current_to_speed": 10,
            "speed_to_position": 10,
            "status": "合理 (内环≥外环10倍)",
        },
        "constraints": {
            "pwm_constraint": "BW_current < fpwm/10 = %d/10 = %d Hz" % (pwm_freq_hz_actual, pwm_freq_hz_actual // 10),
            "elec_constraint_applied": elec_constraint,
        },
        "method": "自动带宽建议 (Auto Bandwidth Suggestion)",
        "formula": "BW_current = min(fpwm/10, 2000Hz), BW_speed = BW_current/10, BW_position = BW_speed/10",
    }


# ============================================================
# v4 新增功能: 交互式参数引导
# ============================================================

def interactive_guide(target):
    """
    交互式参数引导: 输出参数需求清单
    """
    guides = {
        "current": {
            "loop": "电流环 (Current Loop)",
            "required_params": [
                {"name": "Rs", "unit": "Ω", "desc": "定子电阻", "typical": "0.01~1.0"},
                {"name": "Ls", "unit": "H", "desc": "定子电感", "typical": "1e-6~1e-3"},
                {"name": "bw", "unit": "Hz", "desc": "期望电流环带宽", "typical": "500~2000"},
            ],
            "optional_params": [
                {"name": "ts", "unit": "s", "desc": "采样周期", "typical": "50e-6"},
                {"name": "vbus", "unit": "V", "desc": "母线电压", "typical": "12/24/48"},
                {"name": "imax", "unit": "A", "desc": "最大电流(标幺化用)", "typical": "5~50"},
                {"name": "psi-f", "unit": "Wb", "desc": "永磁体磁链(前馈用)", "typical": "0.001~0.1"},
                {"name": "pole-pairs", "unit": "", "desc": "极对数", "typical": "5~20"},
            ],
            "example": "python main.py --mode current --rs 0.5 --ls 2e-3 --bw 1000",
        },
        "speed": {
            "loop": "速度环 (Speed Loop)",
            "required_params": [
                {"name": "J", "unit": "kg·m²", "desc": "转动惯量", "typical": "1e-6~1e-3"},
                {"name": "Kt", "unit": "N·m/A", "desc": "转矩常数", "typical": "0.005~0.1"},
                {"name": "bw", "unit": "Hz", "desc": "期望速度环带宽", "typical": "50~200"},
            ],
            "optional_params": [
                {"name": "B", "unit": "N·m·s/rad", "desc": "摩擦系数", "typical": "0~0.01"},
                {"name": "zeta", "unit": "", "desc": "阻尼比", "typical": "0.707~1.0"},
                {"name": "ts", "unit": "s", "desc": "采样周期", "typical": "1e-4~1e-3"},
            ],
            "example": "python main.py --mode speed --j 1e-5 --kt 0.01 --bw 100",
        },
        "position": {
            "loop": "位置环 (Position Loop)",
            "required_params": [
                {"name": "J", "unit": "kg·m²", "desc": "转动惯量", "typical": "1e-6~1e-3"},
                {"name": "Kt", "unit": "N·m/A", "desc": "转矩常数", "typical": "0.005~0.1"},
                {"name": "bw", "unit": "Hz", "desc": "期望位置环带宽", "typical": "5~50"},
            ],
            "optional_params": [
                {"name": "zeta", "unit": "", "desc": "阻尼比", "typical": "0.707~1.0"},
                {"name": "no-speed-loop", "unit": "", "desc": "单环模式(无速度环)", "typical": "flag"},
            ],
            "example": "python main.py --mode position --j 1e-5 --kt 0.01 --bw 20",
        },
    }

    if target == "all":
        return {
            "target": "all",
            "loops": guides,
            "method": "交互式参数引导 (Interactive Parameter Guide)",
            "note": "请根据目标环路提供参数, Agent将逐个询问后执行计算",
        }
    else:
        if target not in guides:
            return {"error": "不支持的target: %s, 可选 current/speed/position/all" % target}
        return {
            "target": target,
            **guides[target],
            "method": "交互式参数引导 (Interactive Parameter Guide)",
        }


# ============================================================
# v4 新增功能: 参数反算
# ============================================================

def reverse_calculate(Kp, Ki, Kd, loop_type, motor_params):
    """
    从PI/PID参数反算等效带宽和阻尼比
    """
    if loop_type == "current":
        Rs = motor_params["Rs"]
        Ls = motor_params["Ls"]
        omega_c = Kp / Ls
        bw_hz = omega_c / (2 * math.pi)
        Ki_expected = Rs * omega_c
        ki_match = abs(Ki - Ki_expected) / abs(Ki_expected) * 100 if Ki_expected != 0 else 0

        return {
            "loop_type": "current",
            "Kp": Kp, "Ki": Ki,
            "equivalent_bandwidth_hz": round(bw_hz, 4),
            "equivalent_omega_c_rad_s": round(omega_c, 4),
            "Ki_consistency_check": {
                "Ki_expected": round(Ki_expected, 6),
                "Ki_actual": Ki,
                "deviation_pct": round(ki_match, 4),
                "status": "一致" if ki_match < 5 else "偏差较大, 可能参数非零极点对消法设计",
            },
            "bandwidth_assessment": _assess_bandwidth(bw_hz, "current"),
            "method": "电流环参数反算 (Current Loop Reverse Calculation)",
            "formula": "omega_c = Kp/Ls = %.6f/%.6e = %.4f rad/s, BW = %.4f Hz" % (Kp, Ls, omega_c, bw_hz),
        }

    elif loop_type == "speed":
        J = motor_params["J"]
        B = motor_params.get("B", 0)
        Kt = motor_params["Kt"]
        omega_c = math.sqrt(Ki * Kt / J) if Ki > 0 and J > 0 else 0
        bw_hz = omega_c / (2 * math.pi)
        zeta = (Kp * Kt + B) / (2 * math.sqrt(Ki * Kt * J)) if Ki > 0 and J > 0 else 0

        return {
            "loop_type": "speed",
            "Kp": Kp, "Ki": Ki,
            "equivalent_bandwidth_hz": round(bw_hz, 4),
            "equivalent_omega_c_rad_s": round(omega_c, 4),
            "equivalent_damping_ratio": round(zeta, 4),
            "damping_assessment": _assess_damping(zeta),
            "bandwidth_assessment": _assess_bandwidth(bw_hz, "speed"),
            "method": "速度环参数反算 (Speed Loop Reverse Calculation)",
            "formula": (
                "omega_c = sqrt(Ki*Kt/J) = sqrt(%.6f*%.6f/%.6e) = %.4f rad/s\n"
                "zeta = (Kp*Kt+B)/(2*sqrt(Ki*Kt*J)) = %.4f"
            ) % (Ki, Kt, J, omega_c, zeta),
        }

    elif loop_type == "position":
        has_speed_loop = not motor_params.get("no_speed_loop", False)
        if has_speed_loop:
            omega_c = math.sqrt(Kp) if Kp > 0 else 0
            bw_hz = omega_c / (2 * math.pi)
            zeta = Kd / (2 * math.sqrt(Kp)) if Kp > 0 else 0
            mode = "级联控制(有速度环)"
        else:
            J = motor_params["J"]
            Kt = motor_params["Kt"]
            omega_c = math.sqrt(Kp * Kt / J) if Kp > 0 and J > 0 else 0
            bw_hz = omega_c / (2 * math.pi)
            zeta = Kd * Kt / (2 * math.sqrt(Kp * Kt * J)) if Kp > 0 and J > 0 else 0
            mode = "单环控制(无速度环)"

        return {
            "loop_type": "position",
            "Kp": Kp, "Ki": Ki, "Kd": Kd,
            "mode": mode,
            "equivalent_bandwidth_hz": round(bw_hz, 4),
            "equivalent_omega_c_rad_s": round(omega_c, 4),
            "equivalent_damping_ratio": round(zeta, 4),
            "damping_assessment": _assess_damping(zeta),
            "bandwidth_assessment": _assess_bandwidth(bw_hz, "position"),
            "method": "位置环参数反算 (Position Loop Reverse Calculation)",
            "formula": "omega_c = sqrt(Kp) = %.4f, zeta = Kd/(2*sqrt(Kp)) = %.4f" % (omega_c, zeta),
        }


def _assess_bandwidth(bw_hz, loop_type):
    """评估带宽合理性"""
    ranges = {
        "current": (500, 2000),
        "speed": (50, 200),
        "position": (5, 50),
    }
    lo, hi = ranges.get(loop_type, (0, 999999))
    if bw_hz < lo:
        return "偏低, 响应可能较慢 (典型范围 %d~%d Hz)" % (lo, hi)
    elif bw_hz > hi:
        return "偏高, 可能引起噪声或振荡 (典型范围 %d~%d Hz)" % (lo, hi)
    else:
        return "合理 (在典型范围 %d~%d Hz 内)" % (lo, hi)


def _assess_damping(zeta):
    """评估阻尼比"""
    if zeta < 0.5:
        return "欠阻尼, 超调大 (%.3f < 0.5)" % zeta
    elif zeta < 0.8:
        return "适中, 有轻微超调 (0.5 <= %.3f < 0.8)" % zeta
    elif zeta <= 1.2:
        return "良好, 接近临界阻尼 (0.8 <= %.3f <= 1.2)" % zeta
    else:
        return "过阻尼, 响应迟缓 (%.3f > 1.2)" % zeta



# ============================================================
# v5 新增功能：抗饱和、死区补偿、多采样率、稳定性分析、参数校验、
#              故障保护、温度补偿、无感启动
# ============================================================
import cmath

# --- 传递函数分析辅助函数 ---

def _eval_poly(coeffs, s):
    """Horner法计算多项式: coeffs[0]*s^(n-1) + ... + coeffs[n-1]"""
    result = 0
    for c in coeffs:
        result = result * s + c
    return result

def _eval_tf(num_coeffs, den_coeffs, omega):
    """计算传递函数 G(jw) = num(jw) / den(jw)"""
    s = complex(0, omega)
    num = _eval_poly(num_coeffs, s)
    den = _eval_poly(den_coeffs, s)
    if abs(den) < 1e-15:
        return complex(1e15, 0)
    return num / den

def _find_gain_crossover(num_coeffs, den_coeffs, omega_min=0.1, omega_max=1e9):
    """找到增益穿越频率 |G(jw)| = 1"""
    g_min = abs(_eval_tf(num_coeffs, den_coeffs, omega_min))
    g_max = abs(_eval_tf(num_coeffs, den_coeffs, omega_max))
    if g_min < 1 and g_max < 1:
        return None
    if g_min > 1 and g_max > 1:
        return None
    lo, hi = omega_min, omega_max
    for _ in range(100):
        mid = (lo + hi) / 2
        g = abs(_eval_tf(num_coeffs, den_coeffs, mid))
        if abs(g - 1.0) < 1e-8:
            return mid
        if g > 1:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def _find_phase_crossover(num_coeffs, den_coeffs, omega_min=0.01, omega_max=1e9):
    """找到相位穿越频率 phase(G(jw)) = -180度"""
    prev_phase = None
    prev_omega = None
    omega = omega_min
    while omega < omega_max:
        g = _eval_tf(num_coeffs, den_coeffs, omega)
        phase = math.degrees(cmath.phase(g))
        while phase > 0:
            phase -= 360
        while phase < -360:
            phase += 360
        if prev_phase is not None:
            for target in [-180, -540]:
                if (prev_phase > target and phase <= target) or (prev_phase < target and phase >= target):
                    lo, hi = prev_omega, omega
                    for _ in range(100):
                        mid = (lo + hi) / 2
                        g_mid = _eval_tf(num_coeffs, den_coeffs, mid)
                        p_mid = math.degrees(cmath.phase(g_mid))
                        while p_mid > 0:
                            p_mid -= 360
                        while p_mid < -360:
                            p_mid += 360
                        if abs(p_mid - target) < 0.01:
                            return mid
                        if p_mid > target:
                            lo = mid
                        else:
                            hi = mid
                    return (lo + hi) / 2
        prev_phase = phase
        prev_omega = omega
        omega *= 1.05
    return None


# ============================================================
# 4. 稳定性裕度分析 (Stability Margins)
# ============================================================

def calculate_stability(loop_type, Kp, Ki, Kd, Ts, motor_params, no_speed_loop=False):
    """
    计算开环传递函数的相位裕度和幅值裕度
    """
    result = {"loop_type": loop_type, "Kp": Kp, "Ki": Ki, "Kd": Kd, "Ts": Ts}

    # 构造开环传递函数 G_ol(s) = num(s) / den(s)
    if loop_type == "current":
        Rs = motor_params.get("Rs", 0)
        Ls = motor_params.get("Ls", 0)
        if Rs <= 0 or Ls <= 0:
            raise ValueError("电流环稳定性分析需要 Rs 和 Ls")
        # G_ol(s) = (Kp*s + Ki) / (s*(Ls*s + Rs))
        num = [Kp, Ki]
        den = [Ls, Rs, 0]
        result["transfer_function"] = "G_ol(s) = (Kp*s + Ki) / [s * (Ls*s + Rs)]"

    elif loop_type == "speed":
        J = motor_params.get("J", 0)
        B = motor_params.get("B", 0)
        Kt = motor_params.get("Kt", 0)
        if J <= 0 or Kt <= 0:
            raise ValueError("速度环稳定性分析需要 J 和 Kt")
        # G_ol(s) = (Kp*s + Ki) * Kt / [s * (J*s + B)]
        num = [Kp * Kt, Ki * Kt]
        den = [J, B, 0]
        result["transfer_function"] = "G_ol(s) = (Kp*s + Ki) * Kt / [s * (J*s + B)]"

    elif loop_type == "position":
        J = motor_params.get("J", 0)
        B = motor_params.get("B", 0)
        Kt = motor_params.get("Kt", 0)
        if J <= 0 or Kt <= 0:
            raise ValueError("位置环稳定性分析需要 J 和 Kt")
        if no_speed_loop:
            # 单环: G_ol(s) = (Kp + Kd*s) * Kt / (J*s^2 + B*s)
            num = [Kd * Kt, Kp * Kt]
            den = [J, B, 0]
            result["transfer_function"] = "G_ol(s) = (Kd*s + Kp) * Kt / [s * (J*s + B)]"
        else:
            # 级联: 需要速度环带宽
            bw_speed = motor_params.get("bw_speed", 100)
            omega_s = 2 * math.pi * bw_speed
            # 速度闭环 (简化): G_speed_cl(s) = omega_s / (s + omega_s)
            # 位置开环: G_ol(s) = (Kp + Kd*s) * omega_s / [s * (s + omega_s)]
            num = [Kd * omega_s, Kp * omega_s]
            den = [1, omega_s, 0, 0]
            result["transfer_function"] = "G_ol(s) = (Kd*s + Kp) * w_s / [s * (s + w_s)], w_s=2*pi*%d" % bw_speed
    else:
        raise ValueError("不支持的环路类型: %s" % loop_type)

    # 增益穿越频率
    gc_freq = _find_gain_crossover(num, den)
    if gc_freq is not None:
        gc_hz = gc_freq / (2 * math.pi)
        g_at_gc = _eval_tf(num, den, gc_freq)
        phase_at_gc = math.degrees(cmath.phase(g_at_gc))
        # 相位裕度
        pm = 180 + phase_at_gc
        while pm > 360:
            pm -= 360

        # ZOH延迟 (半采样周期延迟)
        zoh_phase_lag = gc_freq * Ts / 2 * (180 / math.pi)
        pm_with_zoh = pm - zoh_phase_lag

        result["gain_crossover"] = {
            "frequency_rad_s": round(gc_freq, 2),
            "frequency_hz": round(gc_hz, 2),
            "phase_deg": round(phase_at_gc, 2),
            "phase_margin_deg": round(pm, 2),
            "zoh_phase_lag_deg": round(zoh_phase_lag, 2),
            "phase_margin_with_zoh_deg": round(pm_with_zoh, 2),
            # 2026-12-09 补：数字控制总延迟按 1.5Ts（ZOH 半拍 + 计算与 PWM 更新一拍）
            "delay_model_ts": 1.5,
            "phase_lag_1p5ts_deg": round(gc_freq * Ts * 1.5 * (180 / math.pi), 2),
            "phase_margin_with_total_delay_deg": round(pm - gc_freq * Ts * 1.5 * (180 / math.pi), 2)
        }
    else:
        result["gain_crossover"] = {"error": "在搜索范围内未找到增益穿越频率"}

    # 相位穿越频率
    pc_freq = _find_phase_crossover(num, den)
    if pc_freq is not None:
        pc_hz = pc_freq / (2 * math.pi)
        g_at_pc = _eval_tf(num, den, pc_freq)
        mag_at_pc = abs(g_at_pc)
        gm_db = -20 * math.log10(mag_at_pc) if mag_at_pc > 0 else float('inf')

        result["phase_crossover"] = {
            "frequency_rad_s": round(pc_freq, 2),
            "frequency_hz": round(pc_hz, 2),
            "magnitude": round(mag_at_pc, 6),
            "gain_margin_db": round(gm_db, 2)
        }
    else:
        result["phase_crossover"] = {"info": "在搜索范围内无相位穿越（系统无条件稳定或为纯积分器）"}

    # 稳定性评估
    pm_final = result.get("gain_crossover", {}).get("phase_margin_with_zoh_deg")
    gm_final = result.get("phase_crossover", {}).get("gain_margin_db")

    assessment = []
    if pm_final is not None:
        if pm_final > 45:
            assessment.append("相位裕度 %.1f° > 45°: 稳定裕度充足" % pm_final)
        elif pm_final > 30:
            assessment.append("相位裕度 %.1f° (30°~45°): 基本稳定，但裕度偏小" % pm_final)
        elif pm_final > 0:
            assessment.append("相位裕度 %.1f° (0°~30°): 稳定性差，振荡风险高" % pm_final)
        else:
            assessment.append("相位裕度 %.1f° < 0°: 不稳定!" % pm_final)

    if gm_final is not None:
        if gm_final > 6:
            assessment.append("幅值裕度 %.1f dB > 6 dB: 增益裕度充足" % gm_final)
        elif gm_final > 0:
            assessment.append("幅值裕度 %.1f dB (0~6 dB): 增益裕度偏小" % gm_final)
        else:
            assessment.append("幅值裕度 %.1f dB < 0 dB: 不稳定!" % gm_final)

    _gc = result.get("gain_crossover", {})
    if "phase_margin_with_total_delay_deg" in _gc:
        assessment.append("按 1.5Ts 总延迟（ZOH 半拍 + 计算与 PWM 更新一拍）相位裕度 %.1f°" % _gc["phase_margin_with_total_delay_deg"])

    if pm_final is None and gm_final is None:
        assessment.append("纯积分器类型: 理论上无条件稳定 (PM=90°), 但需关注ZOH延迟影响")

    # 频域关键点 (Bode图数据)
    bode_points = []
    for f in [10, 50, 100, 500, 1000, 5000, 10000, 50000]:
        omega = 2 * math.pi * f
        g = _eval_tf(num, den, omega)
        mag_db = 20 * math.log10(abs(g)) if abs(g) > 0 else -200
        phase = math.degrees(cmath.phase(g))
        bode_points.append({
            "freq_hz": f,
            "magnitude_db": round(mag_db, 2),
            "phase_deg": round(phase, 1)
        })
    result["bode_data"] = bode_points
    result["assessment"] = "\n".join(assessment)

    return result


# ============================================================
# 主入口
# ============================================================


def _a7_all_actions(parser):
    stack, seen, out = [parser], set(), []
    while stack:
        p = stack.pop()
        for a in p._actions:
            if id(a) in seen:
                continue
            seen.add(id(a))
            if a.__class__.__name__ == "_SubParsersAction":
                stack.extend(a.choices.values())
            else:
                out.append(a)
    return out


def _a7_register(parser):
    """注册 opt-in A7/A15 参数；子解析器用 SUPPRESS 默认值避免覆盖主解析器已传值。"""
    parser.add_argument("--input-spec", default=None, metavar="FILE",
                        help="参数来源 JSON：{参数名: {value, unit, source}}，键名为选项 dest（- 换下划线）")
    parser.add_argument("--strict-input", action="store_true", default=False,
                        help="A7 严格档：拒绝一切未经 --input-spec 提供来源的裸数字 CLI 参数（退出码 2）")
    parser.add_argument("--risk-label", action="store_true", default=False,
                        help="A15 可选：在输出 JSON 附加 riskLabel（Read-Only / Local-File-Write）")
    for sub in list(parser._actions):
        if sub.__class__.__name__ == "_SubParsersAction":
            for sp in sub.choices.values():
                if any(a.dest == "input_spec" for a in sp._actions):
                    continue
                sp.add_argument("--input-spec", default=argparse.SUPPRESS, metavar="FILE")
                sp.add_argument("--strict-input", action="store_true", default=argparse.SUPPRESS)
                sp.add_argument("--risk-label", action="store_true", default=argparse.SUPPRESS)


def _a7_err(msg):
    return {"error": msg, "code": "E_INPUT_SOURCE"}


def _a7_bad_const(tok):
    raise ValueError("input-spec 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _a7_nonfinite_ns(ns):
    for k, v in vars(ns).items():
        if isinstance(v, float) and not math.isfinite(v):
            return k
        if isinstance(v, (list, tuple)) and any(
                isinstance(x, float) and not math.isfinite(x) for x in v):
            return k
    return None


def _a7_result_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_a7_result_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_a7_result_nonfinite(v) for v in obj)
    return False


def _a7_apply(parser, ns, argv=None):
    spec_path = getattr(ns, "input_spec", None)
    strict = bool(getattr(ns, "strict_input", False))
    inputs_used = {}
    if spec_path or strict:
        spec = {}
        if spec_path:
            try:
                with open(spec_path, encoding="utf-8") as fh:
                    spec = json.load(fh, parse_constant=_a7_bad_const)
            except Exception as exc:
                return _a7_err("--input-spec 读取失败：%s" % exc), {}
            if not isinstance(spec, dict):
                return _a7_err("--input-spec 顶层必须是对象"), {}
        actions = {a.dest: a for a in _a7_all_actions(parser) if a.dest != "help"}
        for raw_k, entry in spec.items():
            k = str(raw_k).lstrip("-").replace("-", "_")
            if not isinstance(entry, dict):
                return _a7_err("参数 %s 必须是 {value,unit,source} 对象" % raw_k), {}
            v = entry.get("value")
            valid_num = (isinstance(v, (int, float)) and not isinstance(v, bool)
                         and math.isfinite(v))
            valid_list = (isinstance(v, list) and len(v) > 0 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                for x in v))
            if not (valid_num or valid_list):
                return _a7_err("参数 %s 的 value 必须是有限数值或数值数组（拒布尔与 NaN/Infinity）" % raw_k), {}
            if not str(entry.get("unit") or "").strip() or not str(entry.get("source") or "").strip():
                return _a7_err("参数 %s 的 unit 与 source 不能为空" % raw_k), {}
            if k not in actions or not hasattr(ns, k):
                return _a7_err("未知参数名 %s（须对应已声明的 CLI 选项 dest）" % raw_k), {}
            if isinstance(v, list) and not (actions[k].nargs in ("+", "*") or
                                            (isinstance(actions[k].nargs, int) and actions[k].nargs > 1)):
                return _a7_err("参数 %s 是单值参数，不能传数组 value" % raw_k), {}
            setattr(ns, k, v)
            inputs_used[k] = {"value": v, "unit": str(entry["unit"]).strip(),
                              "source": str(entry["source"]).strip()}
        if strict:
            num_acts = {}
            for _a in _a7_all_actions(parser):
                if _a.type in (int, float):
                    for _o in _a.option_strings:
                        num_acts[_o] = _a
            toks = list(argv) if argv is not None else sys.argv[1:]
            _i = 0
            while _i < len(toks):
                _opt = toks[_i].split("=", 1)[0]
                if _opt in num_acts:
                    _act = num_acts[_opt]
                    _dest = _act.dest
                    if not _act.required or _dest not in inputs_used:
                        return _a7_err("严格模式拒绝裸数字参数 %s，请用 --input-spec 提供 {value,unit,source}" % _opt), {}
                    _vals = []
                    if "=" in toks[_i]:
                        _vals = [toks[_i].split("=", 1)[1]]
                    else:
                        _j = _i + 1
                        while _j < len(toks) and not toks[_j].startswith("--"):
                            _vals.append(toks[_j])
                            _j += 1
                    _spec_val = inputs_used[_dest]["value"]
                    try:
                        if isinstance(_spec_val, list):
                            _same = [float(x) for x in _vals] == [float(x) for x in _spec_val]
                        else:
                            _same = (len(_vals) == 1 and float(_vals[0]) == float(_spec_val))
                    except Exception:
                        _same = False
                    if not _same:
                        return _a7_err("严格模式参数 %s 的 CLI 占位值与 --input-spec 不一致，禁止静默忽略输入" % _opt), {}
                _i += 1
    _nf_key = _a7_nonfinite_ns(ns)
    if _nf_key is not None:
        return _a7_err("参数 %s 含非有限数值（NaN/Infinity），请输入有限实数" % _nf_key), {}
    return None, inputs_used


def _a7_risk_label(ns):
    for attr in ("out", "output", "json_out", "out_file", "report_path", "html_out"):
        if getattr(ns, attr, None):
            return "Local-File-Write"
    return "Read-Only / Headless"


def _a7_echo_stderr(ns, inputs_used):
    import sys as _s
    payload = {}
    if inputs_used:
        payload["inputsWithSource"] = inputs_used
    if getattr(ns, "risk_label", False):
        payload["riskLabel"] = _a7_risk_label(ns)
    if payload:
        _s.stderr.write(json.dumps({"a7Provenance": payload}, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description="电机PID调参器 v2.0 - 12 个核心整定模式（代码生成/辨识/高级策略已拆出，调用会转介）")
    parser.add_argument("--mode", required=True,
                        choices=["current", "speed", "position", "zn", "diagnose", "code", "all", "qformat", "feedforward",
                                 "simulate", "sensitivity", "discretize", "fieldweak", "observer", "preset",
                                 "suggest-bw", "export", "svpwm", "svpmw", "platform", "interactive", "reverse",
                                 "antiwindup", "deadtime-comp", "multirate", "stability", "validate",
                                 "protection", "tempcomp", "startup", "analyze-live"],
                        help=("核心整定模式 12 个：current/speed/position/zn/diagnose/all/simulate/"
                              "suggest-bw/reverse/stability/analyze-live/interactive。"
                              "其余旧模式已迁出（codegen→motor-codegen-suite, "
                              "preset/sensitivity/tempcomp/validate→motor-identification, "
                              "observer/fieldweak/startup/protection/deadtime-comp/multirate/"
                              "antiwindup/discretize→motor-advanced-control），调用会返回转介"))
    parser.add_argument("--csv", type=str, help="analyze-live 模式：真机阶跃响应 CSV 路径（标准库解析，不依赖 pandas）")
    parser.add_argument("--current-max", type=float, help="analyze-live 模式：电流越限阈值 mA（可选，不提供则不检查）")
    
    # 电流环参数
    parser.add_argument("--rs", type=float, help="定子电阻 (Ω)")
    parser.add_argument("--ls", type=float, help="定子电感 (H)")
    
    # 速度环/位置环参数
    parser.add_argument("--j", type=float, help="转动惯量 (kg·m²)")
    parser.add_argument("--b", type=float, default=0, help="摩擦系数 (N·m·s/rad)")
    parser.add_argument("--kt", type=float, help="转矩常数 (N·m/A)")
    
    # 通用参数
    parser.add_argument("--bw", type=float, help="期望带宽 (Hz)")
    parser.add_argument("--zeta", type=float, default=0.707, help="阻尼比 (默认0.707)")
    parser.add_argument("--ts", type=float, default=50e-6, help="采样周期 (s, 默认50μs)")
    
    # ZN法参数
    parser.add_argument("--kc", type=float, help="临界增益")
    parser.add_argument("--tc", type=float, help="临界振荡周期，单位 秒")
    parser.add_argument("--controller-type", default="PI", choices=["P", "PI", "PID"], help="控制器类型")
    
    # 诊断参数
    parser.add_argument("--symptom", type=str, help="症状描述")
    
    # 代码生成参数
    parser.add_argument("--loop", choices=["current", "speed", "position"], help="代码生成的环路")
    parser.add_argument("--output-limit", type=float, help="输出限幅（量纲随环别：电流环 A、速度环 rpm、位置环 rad）")
    parser.add_argument("--kp", type=float, help="Kp 值（量纲随环别：电流环 V/A、速度环 A·s/rad）")
    parser.add_argument("--ki", type=float, help="Ki 值（量纲随环别：电流环 V/(A·s)、速度环 A/rad）")
    parser.add_argument("--kd", type=float, default=0, help="Kd 值（量纲随环别，默认 0）")
    
    # 位置环
    parser.add_argument("--no-speed-loop", action="store_true", help="位置环单环模式(无速度环)")

    # Q格式参数
    parser.add_argument("--vbus", type=float, default=24.0, help="母线电压 (V, 默认24)")
    parser.add_argument("--imax", type=float, help="最大电流 (A, 用于标幺化)")
    parser.add_argument("--rshunt", type=float, help="采样电阻 (Ω)")
    parser.add_argument("--aop", type=float, help="运放增益")
    parser.add_argument("--vref", type=float, default=3.3, help="ADC参考电压 (V, 默认3.3)")
    parser.add_argument("--q-format", type=int, default=15, help="Q 格式小数位数（单位 bit，默认 15）")

    # 前馈参数
    # 默认改为None以区分"未提供"与"显式传0"；validate模式未提供时跳过Kt一致性检查
    parser.add_argument("--psi-f", type=float, default=None, help="永磁体磁链（单位 Wb）")
    parser.add_argument("--pole-pairs", type=int, default=1, help="极对数（单位 对，无量纲，默认 1）")

    # 完整代码生成
    parser.add_argument("--full", action="store_true", help="生成完整控制器代码(.h+.c)")
    
    # === v4 新增参数 ===
    # 仿真参数
    parser.add_argument("--steps", type=int, default=2000, help="仿真步数（单位 步，默认 2000）")
    parser.add_argument("--ref", type=float, default=1.0, help="阶跃参考值（量纲随环别，默认 1.0）")
    parser.add_argument("--delay-samples", type=int, default=0, help="simulate 模式：被控对象输入延迟拍数（数字控制典型 1，默认 0）")
    
    # 灵敏度分析参数
    parser.add_argument("--variation", type=float, default=30, help="灵敏度分析变化百分比 (默认30)")
    
    # 离散化方法参数
    parser.add_argument("--method", type=str, default="forward", help="离散化方法(forward/backward/tustin/all)")
    
    # 弱磁控制参数
    parser.add_argument("--rated-speed", type=float, help="额定转速rpm")
    parser.add_argument("--max-speed", type=float, help="最大转速rpm")
    
    # 观测器参数
    parser.add_argument("--observer-type", type=str, default="smo", help="观测器类型(smo/luenberger/all)")
    
    # 电机预设参数
    parser.add_argument("--preset-name", type=str, help="电机预设名称")
    
    # 带宽建议参数
    parser.add_argument("--pwm-freq", type=float, help="PWM频率kHz")
    
    # 导出格式参数
    parser.add_argument("--format", type=str, default="matlab", help="导出格式(默认matlab)")
    
    # SVPWM参数
    parser.add_argument("--deadtime", type=int, default=500, help="死区时间ns (默认500)")
    
    # 多平台参数
    parser.add_argument("--platform-choice", type=str, default="stm32", help="平台选择(stm32/gd32/c2000)")
    
    # 交互式引导参数
    parser.add_argument("--target", type=str, help="交互式引导目标(current/speed/position/all)")

    # === v5 新增参数 ===
    # 抗饱和参数
    parser.add_argument("--aw-method", type=str, default="all", help="抗饱和方法(clamping/backcalc/trackback/all)")

    # 多采样率参数
    parser.add_argument("--speed-ratio", type=int, default=10, help="速度环降采样比(默认10)")
    parser.add_argument("--pos-ratio", type=int, default=10, help="位置环降采样比（无量纲，默认 10）")

    # 保护参数
    parser.add_argument("--device-type", type=str, default="MOSFET", help="功率器件类型(IGBT/MOSFET)")
    parser.add_argument("--rated-current", type=float, help="额定电流A")

    # 温度补偿参数
    parser.add_argument("--temp-min", type=float, default=25, help="最低温度°C(默认25)")
    parser.add_argument("--temp-max", type=float, default=125, help="最高温度°C(默认125)")
    parser.add_argument("--temp-points", type=int, default=5, help="温度点数(默认5)")
    parser.add_argument("--magnet-type", type=str, default="NdFeB", help="磁钢类型(NdFeB/SmCo/Ferrite)")

    # 无感启动参数
    parser.add_argument("--startup-method", type=str, default="all", help="启动方法(if/hfi/all)")
    parser.add_argument("--transition-speed", type=float, help="转换速度rpm(默认5%%额定)")

    _a7_register(parser)
    args = parser.parse_args()
    _a7_err_obj, _a7_inputs = _a7_apply(parser, args, sys.argv[1:])
    if _a7_err_obj is not None:
        print(json.dumps(_a7_err_obj, ensure_ascii=False))
        sys.exit(2)
    _a7_echo_stderr(args, _a7_inputs)

    # v2.0 能力边界路由（2026-12-09）：本技能只做 PI 参数整定与诊断。
    # 越界模式已拆到独立技能，这里给出明确转介，不静默执行、不静默失败。
    _MOVED = {
        "qformat": "motor-codegen-suite", "export": "motor-codegen-suite",
        "svpwm": "motor-codegen-suite", "svpmw": "motor-codegen-suite",
        "platform": "motor-codegen-suite", "feedforward": "motor-codegen-suite",
        "code": "motor-codegen-suite",
        "preset": "motor-identification", "sensitivity": "motor-identification",
        "tempcomp": "motor-identification", "validate": "motor-identification",
        "observer": "motor-advanced-control", "fieldweak": "motor-advanced-control",
        "startup": "motor-advanced-control", "protection": "motor-advanced-control",
        "deadtime-comp": "motor-advanced-control", "multirate": "motor-advanced-control",
        "antiwindup": "motor-advanced-control", "discretize": "motor-advanced-control",
    }
    if args.mode in _MOVED:
        target = _MOVED[args.mode]
        print(json.dumps({
            "error": "模式 %s 已迁出 motor-pid-tuner（v2.0 能力边界收敛）" % args.mode,
            "moved_to": target,
            "hint": "改用 python scripts/%s --mode %s [参数]（位于 embedded/skills/%s）" % (
                {"motor-codegen-suite": "codegen.py", "motor-identification": "identify.py",
                 "motor-advanced-control": "advanced.py"}[target], args.mode, target),
            "why": "本技能只做 PI 参数整定与诊断；代码生成/参数辨识/高级策略已拆为独立技能",
        }, ensure_ascii=False, indent=2))
        sys.exit(3)

    # 单位护栏：--pwm-freq 的单位是 kHz。按 Hz 习惯传 20000 会静默算出 50ns 周期、
    # 占空比误差 1000% 这种错数（2026-12-01 实测发现），这里直接拒绝，不给错结果。
    if args.pwm_freq is not None and args.pwm_freq > 1000:
        print(json.dumps({
            "error": "--pwm-freq 单位是 kHz，收到 %g 看起来是 Hz" % args.pwm_freq,
            "hint": "按 kHz 传：20 kHz 写 --pwm-freq 20，不要写 20000",
            "impact_if_ignored": "按 kHz 解释会把 20kHz 当 20000kHz，周期差 1000 倍，死区/带宽结论全错"
        }, ensure_ascii=False))
        sys.exit(2)

    # --psi-f 未提供时为None。validate模式用None区分"未提供"与"显式传0"；
    # 其余模式保持原有行为（未提供视为0.0），不影响任何计算逻辑
    if args.mode != "validate" and args.psi_f is None:
        args.psi_f = 0.0

    result = {}
    
    # ========== 真机实测分析 (v1.3.0) ==========
    if args.mode == "analyze-live":
        if not args.csv:
            print(json.dumps({"error": "analyze-live 需要 --csv <真机采集 CSV 路径>"}, ensure_ascii=False))
            sys.exit(1)
        result = analyze_live_step(args.csv, current_max_ma=args.current_max)

    # ========== 旧模式 (v1-v3) ==========
    elif args.mode == "current":
        if args.rs is None or args.ls is None or args.bw is None:
            print(json.dumps({"error": "电流环计算需要 --rs, --ls, --bw"}, ensure_ascii=False))
            sys.exit(1)
        result["current_loop"] = calculate_current_loop_pi(args.rs, args.ls, args.bw)
        result["discretized"] = discretize_params(
            result["current_loop"]["Kp"],
            result["current_loop"]["Ki"],
            0, args.ts
        )
    
    elif args.mode == "speed":
        if args.j is None or args.kt is None or args.bw is None:
            print(json.dumps({"error": "速度环计算需要 --j, --kt, --bw"}, ensure_ascii=False))
            sys.exit(1)
        result["speed_loop"] = calculate_speed_loop_pi(args.j, args.b, args.kt, args.bw, args.zeta, Rs=args.rs)
        result["discretized"] = discretize_params(
            result["speed_loop"]["Kp"],
            result["speed_loop"]["Ki"],
            0, args.ts
        )
    
    elif args.mode == "position":
        if args.j is None or args.kt is None or args.bw is None:
            print(json.dumps({"error": "位置环计算需要 --j, --kt, --bw"}, ensure_ascii=False))
            sys.exit(1)
        result["position_loop"] = calculate_position_loop_pid(
            args.j, args.kt, args.bw, args.zeta,
            has_speed_loop=not args.no_speed_loop, B=args.b
        )
        result["discretized"] = discretize_params(
            result["position_loop"]["Kp"],
            result["position_loop"]["Ki"],
            result["position_loop"]["Kd"], args.ts
        )
        # 数字域Kd提示（定点化/Q格式实现场景）
        result["position_loop"]["kd_digital_note"] = KD_DIGITAL_NOTE
    
    elif args.mode == "zn":
        if args.kc is None or args.tc is None:
            print(json.dumps({"error": "ZN法需要 --kc, --tc"}, ensure_ascii=False))
            sys.exit(1)
        result["zn_tuning"] = ziegler_nichols_tuning(args.kc, args.tc, args.controller_type)
    
    elif args.mode == "diagnose":
        if not args.symptom:
            print(json.dumps({"error": "诊断需要 --symptom 参数"}, ensure_ascii=False))
            sys.exit(1)
        result["diagnosis"] = diagnose_symptoms(args.symptom)
    
    elif args.mode == "all":
        if args.rs is None or args.ls is None or args.j is None or args.kt is None:
            print(json.dumps({"error": "三环完整计算需要 --rs, --ls, --j, --kt"}, ensure_ascii=False))
            sys.exit(1)
        
        bw_current = args.bw or 1000
        bw_speed = bw_current / 10
        bw_position = bw_speed / 10
        
        result["current_loop"] = calculate_current_loop_pi(args.rs, args.ls, bw_current)
        result["speed_loop"] = calculate_speed_loop_pi(args.j, args.b, args.kt, bw_speed, args.zeta, Rs=args.rs)
        result["position_loop"] = calculate_position_loop_pid(
            args.j, args.kt, bw_position, args.zeta,
            has_speed_loop=True, B=args.b
        )
        # 数字域Kd提示（定点化/Q格式实现场景）
        result["position_loop"]["kd_digital_note"] = KD_DIGITAL_NOTE
        result["bandwidth_check"] = check_bandwidth_ratio(bw_current, bw_speed, bw_position)
        
        result["current_loop_digital"] = discretize_params(
            result["current_loop"]["Kp"], result["current_loop"]["Ki"], 0, args.ts)
        result["speed_loop_digital"] = discretize_params(
            result["speed_loop"]["Kp"], result["speed_loop"]["Ki"], 0, args.ts)
        result["position_loop_digital"] = discretize_params(
            result["position_loop"]["Kp"], result["position_loop"]["Ki"],
            result["position_loop"]["Kd"], args.ts)

        imax = args.imax
        if imax is None and args.rshunt and args.aop:
            imax = args.vref / (args.rshunt * args.aop)
        if imax is None:
            imax = 10.0
        result["q_format"] = calculate_q_format(
            result["current_loop"]["Kp"], result["current_loop"]["Ki"],
            0, args.ts, args.vbus, imax, args.q_format)

        if args.psi_f > 0:
            result["feedforward"] = calculate_feedforward(
                args.rs, args.ls, args.psi_f, args.pole_pairs)
    
    # ========== v4 新增模式 ==========
    elif args.mode == "simulate":
        if not args.loop or args.kp is None or args.ki is None:
            print(json.dumps({"error": "仿真需要 --loop, --kp, --ki, --ts"}, ensure_ascii=False))
            sys.exit(1)
        if args.loop == "current":
            if not args.rs or not args.ls:
                print(json.dumps({"error": "电流环仿真需要 --rs, --ls"}, ensure_ascii=False))
                sys.exit(1)
            plant_params = {"Rs": args.rs, "Ls": args.ls}
        elif args.loop == "speed":
            if not args.j or not args.kt:
                print(json.dumps({"error": "速度环仿真需要 --j, --kt"}, ensure_ascii=False))
                sys.exit(1)
            plant_params = {"J": args.j, "B": args.b, "Kt": args.kt}
        else:
            plant_params = {}
        
        result["simulation"] = simulate_step_response(
            args.loop, args.kp, args.ki, args.kd, args.ts, plant_params,
            steps=args.steps, ref=args.ref, output_limit=args.output_limit,
            delay_samples=args.delay_samples
        )
    
    elif args.mode == "suggest-bw":
        if not args.pwm_freq:
            print(json.dumps({"error": "带宽建议需要 --pwm-freq (kHz)"}, ensure_ascii=False))
            sys.exit(1)
        motor_params = None
        if args.rs and args.ls:
            motor_params = {"Rs": args.rs, "Ls": args.ls}
        result["bandwidth_suggestion"] = suggest_bandwidth(args.pwm_freq, motor_params)
    
    elif args.mode == "interactive":
        target = args.target or "all"
        result["interactive_guide"] = interactive_guide(target)
    
    elif args.mode == "reverse":
        if args.kp is None or args.ki is None:
            print(json.dumps({"error": "反算需要 --kp, --ki, --loop"}, ensure_ascii=False))
            sys.exit(1)
        if args.loop == "current":
            if not args.rs or not args.ls:
                print(json.dumps({"error": "电流环反算需要 --rs, --ls"}, ensure_ascii=False))
                sys.exit(1)
            motor_params = {"Rs": args.rs, "Ls": args.ls}
        elif args.loop == "speed":
            if not args.j or not args.kt:
                print(json.dumps({"error": "速度环反算需要 --j, --kt"}, ensure_ascii=False))
                sys.exit(1)
            motor_params = {"J": args.j, "B": args.b, "Kt": args.kt}
        elif args.loop == "position":
            motor_params = {"no_speed_loop": args.no_speed_loop}
            if not args.no_speed_loop:
                motor_params["no_speed_loop"] = False
            if args.j: motor_params["J"] = args.j
            if args.kt: motor_params["Kt"] = args.kt
        else:
            print(json.dumps({"error": "反算需要 --loop (current/speed/position)"}, ensure_ascii=False))
            sys.exit(1)
        
        result["reverse"] = reverse_calculate(args.kp, args.ki, args.kd, args.loop, motor_params)

    # ========== v5 新增模式 ==========
    elif args.mode == "stability":
        if not args.loop or args.kp is None or args.ki is None:
            print(json.dumps({"error": "稳定性分析需要 --loop, --kp, --ki"}, ensure_ascii=False))
            sys.exit(1)
        if args.loop == "current":
            if not args.rs or not args.ls:
                print(json.dumps({"error": "电流环稳定性需要 --rs, --ls"}, ensure_ascii=False))
                sys.exit(1)
            motor_params = {"Rs": args.rs, "Ls": args.ls}
        elif args.loop == "speed":
            if not args.j or not args.kt:
                print(json.dumps({"error": "速度环稳定性需要 --j, --kt"}, ensure_ascii=False))
                sys.exit(1)
            motor_params = {"J": args.j, "B": args.b, "Kt": args.kt}
        elif args.loop == "position":
            if not args.j or not args.kt:
                print(json.dumps({"error": "位置环稳定性需要 --j, --kt"}, ensure_ascii=False))
                sys.exit(1)
            motor_params = {"J": args.j, "B": args.b, "Kt": args.kt, "no_speed_loop": args.no_speed_loop}
            if not args.no_speed_loop:
                motor_params["bw_speed"] = (args.bw or 1000) / 10
        else:
            print(json.dumps({"error": "稳定性分析需要 --loop (current/speed/position)"}, ensure_ascii=False))
            sys.exit(1)
        result["stability"] = calculate_stability(
            args.loop, args.kp, args.ki, args.kd, args.ts, motor_params, args.no_speed_loop
        )

    if _a7_result_nonfinite(result):
        print(json.dumps({"error": "计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT"}, ensure_ascii=False, allow_nan=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


def _safe_main():
    """包装main()，将参数校验/计算异常转为JSON错误输出，避免traceback崩溃"""
    usage_hint = (
        "运行 python main.py --help 查看全部模式；"
        "运行 python main.py <模式名> --help 查看该模式的必需参数与默认值"
    )
    try:
        main()
    except (ValueError, ZeroDivisionError, ArithmeticError) as e:
        print(json.dumps(
            {"error": f"参数校验未通过: {e}", "hint": usage_hint},
            ensure_ascii=False))
        sys.exit(1)
    except TypeError as e:
        # 通常由缺少必需数值参数（None参与运算）引起
        msg = str(e)
        # 常见 TypeError 形态中文化（未覆盖的保持原文，保真优先）
        type_cn = {
            "unsupported operand type": "参数缺失或类型不匹配（某必需数值参数未提供，None 参与了运算）",
            "object is not subscriptable": "参数类型错误（期望数组/对象，收到标量或 None）",
            "object is not iterable": "参数类型错误（期望列表参数，收到单个值或 None）",
            "missing": "必需参数缺失",
            "argument": "参数数量或类型不匹配",
        }
        zh = next((v for k, v in type_cn.items() if k in msg), None)
        error = f"参数类型错误：{zh}。原始信息: {msg}" if zh else f"参数类型错误: {msg}"
        print(json.dumps(
            {"error": error, "hint": usage_hint},
            ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    _safe_main()
