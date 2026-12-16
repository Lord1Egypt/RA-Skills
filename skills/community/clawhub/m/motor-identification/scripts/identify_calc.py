#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真·参数辨识计算（2026-12-09 补）。纯标准库。

背景：motor-identification 此前只有参数库 / 灵敏度 / 温度补偿 / 参数校验四个模式，
agent 人设却声称提供"辨识方法与流程（离线注入 / 在线 RLS）"——没有任何一项
"由测量值 → 参数"的辨识计算。本模块补齐，每项输出带 source。

口径约定（与同包其它技能一致）：
  - 铜温度系数 αCu = 0.00393 /°C（与 calculate_tempcomp 同值）
  - 线电压 ↔ 相电压按 Y 接：Vph_peak = Vline_pp / 2 / √3
    （与 motor-selection-calc bemf-measure 同口径）
"""

import math

ALPHA_CU = 0.00393


def rs_from_dc(v_dc, i_dc, connection="y", temp_c=None, ref_temp_c=25.0):
    """两线端加直流电压 V、测稳态电流 I → 端电阻 R_term = V/I。

    Y 接：两端之间是两相串联，R_term = 2·Rs；
    Δ 接：两端之间是 Rs ∥ 2Rs，R_term = (2/3)·Rs。
    给了测量时绕组温度 temp_c，则按 R(T) = R_ref·[1 + αCu·(T − T_ref)] 折算到参考温度。
    """
    if v_dc <= 0 or i_dc <= 0:
        raise ValueError("v_dc 与 i_dc 必须为正")
    if connection not in ("y", "delta"):
        raise ValueError("connection 只能是 y 或 delta")
    r_term = v_dc / i_dc
    k = 2.0 if connection == "y" else 2.0 / 3.0
    rs = r_term / k
    out = {
        "R_terminal_ohm": round(r_term, 6),
        "Rs_measured_ohm": round(rs, 6),
        "connection": connection,
        "terminal_to_phase_factor": k,
        "formula": "R_term = V/I = %g/%g = %g Ω；Rs = R_term/%.4g = %g Ω" % (
            v_dc, i_dc, r_term, k, rs),
        "source": "欧姆定律 + 串并联拓扑；R(T)=R_ref·[1+αCu·(T−T_ref)]，αCu=0.00393/°C",
    }
    if temp_c is not None:
        rs_ref = rs / (1.0 + ALPHA_CU * (temp_c - ref_temp_c))
        out["winding_temp_C"] = temp_c
        out["Rs_at_ref_temp_ohm"] = round(rs_ref, 6)
        out["ref_temp_C"] = ref_temp_c
    return out


def ls_from_injection(v_rms, i_rms, f_hz, rs, axis="d"):
    """交流电压注入测电感：|Z| = V_rms/I_rms，L = √(|Z|² − Rs²) / (2πf)。

    转子定向到 d 轴后注入得 Ld；定向到 q 轴注入得 Lq。
    |Z| ≤ Rs 说明测量无效（Rs 偏大 / 频率太低 / 电流未达稳态），直接报错不给结果。
    """
    if v_rms <= 0 or i_rms <= 0 or f_hz <= 0:
        raise ValueError("v_rms / i_rms / f_hz 必须为正")
    if rs < 0:
        raise ValueError("rs 不可为负")
    if axis not in ("d", "q"):
        raise ValueError("axis 只能是 d 或 q")
    z = v_rms / i_rms
    if z <= rs:
        raise ValueError("阻抗模 |Z|=%g Ω 未超过 Rs=%g Ω，测量无效（提高频率或核对 Rs）" % (z, rs))
    reactance = math.sqrt(z * z - rs * rs)
    L = reactance / (2.0 * math.pi * f_hz)
    return {
        "axis": axis,
        "Z_ohm": round(z, 6),
        "X_ohm": round(reactance, 6),
        "L_H": L,
        "L_mH": round(L * 1000.0, 6),
        "phase_deg": round(math.degrees(math.atan2(reactance, rs)), 3),
        "formula": "|Z|=V/I=%g/%g=%g；X=√(|Z|²−Rs²)=%g；L=X/(2πf)=%g H" % (
            v_rms, i_rms, z, reactance, L),
        "source": "交流阻抗定义 |Z|=√(R²+(ωL)²)；离线电压注入法（TI InstaSPIN / ST MCSDK 电感辨识同法）",
    }


def flux_from_bemf(v_line_pp, t_elec_s):
    """恒速反电动势法测磁链。

    线电压峰峰值 Vpp → 相电压峰值 = Vpp/2/√3（Y 接）；
    法拉第定律 e = ωe·ψf → ψf = Vph_peak / ωe，ωe = 2π / T_elec。
    t_elec_s 是【电周期】（相邻两个同向过零点间隔），不是机械周期。
    """
    if v_line_pp <= 0 or t_elec_s <= 0:
        raise ValueError("v_line_pp 与 t_elec_s 必须为正")
    v_ph_peak = v_line_pp / 2.0 / math.sqrt(3.0)
    omega_e = 2.0 * math.pi / t_elec_s
    psi_f = v_ph_peak / omega_e
    return {
        "V_line_pp": v_line_pp,
        "V_phase_peak": round(v_ph_peak, 6),
        "omega_e_rad_s": round(omega_e, 4),
        "psi_f_Wb": psi_f,
        "formula": "Vph_pk=Vpp/2/√3=%g；ωe=2π/T=%g；ψf=Vph_pk/ωe=%g Wb" % (
            v_ph_peak, omega_e, psi_f),
        "source": "法拉第定律 e=ωe·ψf；TI SLLU335 Eq.5 线/相电压 √3 换算（与 motor-selection-calc bemf-measure 同口径）",
        "caveats": [
            "T_elec 是电周期（一个电角度 360°），机械周期 = 电周期 × 极对数",
            "空载或轻载恒速下测；带载时绕组压降会使结果偏小",
            "SI 制下 ψf 数值上等于 Ke（V·s/rad，电角速度口径）",
        ],
    }


def inertia_from_accel(torque_nm, rpm_change, time_s):
    """加减速法测转动惯量：J = T·Δt/Δω，Δω = 2π·Δrpm/60（牛顿第二定律，净转矩口径）。

    torque_nm 必须是【扣除摩擦与负载后的净加速转矩】。若只给了电磁转矩，
    请先用 --friction-torque 扣除空载摩擦转矩。
    """
    if torque_nm <= 0 or rpm_change <= 0 or time_s <= 0:
        raise ValueError("净转矩 / 转速变化 / 时间必须为正")
    omega_change = 2.0 * math.pi * rpm_change / 60.0
    J = torque_nm * time_s / omega_change
    return {
        "omega_change_rad_s": round(omega_change, 6),
        "J_kg_m2": J,
        "formula": "Δω=2π·Δrpm/60=%g；J=T·Δt/Δω=%g×%g/%g=%g kg·m²" % (
            omega_change, torque_nm, time_s, omega_change, J),
        "source": "转动牛顿第二定律 J·dω/dt = T",
        "caveats": [
            "转矩须为净加速转矩：电磁转矩 − 摩擦转矩 − 负载转矩",
            "结果包含电机自身 + 负载 + 联轴器，要电机空载惯量请脱开负载再测",
        ],
    }


def rls_forgetting(ts_s, memory_s=None, lam=None):
    """带遗忘因子 RLS 的 λ ↔ 渐近有效记忆长度换算。

    指数加权最小二乘的渐近有效记忆长度 N ≈ 1/(1−λ)，对应时间窗 T_mem = N·Ts。
    给 memory_s 求 λ，或给 lambda 求 T_mem。
    """
    if ts_s <= 0:
        raise ValueError("ts_s 必须为正")
    if (memory_s is None) == (lam is None):
        raise ValueError("memory_s 与 lambda 必须且只能给一个")
    if lam is not None:
        if not (0.0 < lam < 1.0):
            raise ValueError("lambda 须在 (0,1) 开区间")
        n = 1.0 / (1.0 - lam)
        memory_s = n * ts_s
    else:
        if memory_s <= 0:
            raise ValueError("memory_s 必须为正")
        n = memory_s / ts_s
        if n <= 1.0:
            raise ValueError("记忆窗须大于一个采样周期（memory_s > ts_s）")
        lam = 1.0 - 1.0 / n
    return {
        "Ts_s": ts_s,
        "lambda": round(lam, 8),
        "effective_memory_samples": round(n, 3),
        "effective_memory_s": round(memory_s, 6),
        "formula": "N ≈ 1/(1−λ)；T_mem = N·Ts",
        "source": "递推最小二乘遗忘因子渐近有效记忆长度（Åström & Wittenmark, Adaptive Control；指数加权等价窗长）",
        "caveats": [
            "λ 越接近 1 越稳但跟踪越慢；跟踪 Rs 温升这类慢参数常用 T_mem 取热时间常数的同量级",
            "初值协方差 P0 取大值（如 1e3~1e6）可加快初始收敛，但上电瞬间估计值波动大",
        ],
    }
