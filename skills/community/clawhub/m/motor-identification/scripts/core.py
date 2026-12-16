#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 motor-pid-tuner 拆出的独立能力模块。纯标准库，函数自包含。
来源: motor-pid-tuner v1.3.0（2026-12-09 拆分），函数原样保留。"""
import json
import math
import sys

__version__ = "1.0.0"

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


def get_motor_preset(preset_name=None):
    """获取电机预设参数"""
    if preset_name is None:
        presets_list = []
        for name, params in MOTOR_PRESETS.items():
            presets_list.append({
                "name": name,
                "description": params["description"],
                "Rs": params["Rs"],
                "Ls": params["Ls"],
                "Kt": params["Kt"],
                "pole_pairs": params["pole_pairs"],
                "rated_current_A": params["rated_current"],
            })
        return {
            "available_presets": presets_list,
            "count": len(presets_list),
            "method": "电机参数库 (Motor Parameter Database)",
            "usage": "使用 --preset-name \"型号\" 查看完整参数",
        }

    if preset_name not in MOTOR_PRESETS:
        return {
            "error": "未找到电机型号: %s" % preset_name,
            "available": list(MOTOR_PRESETS.keys()),
        }

    p = MOTOR_PRESETS[preset_name]
    psi_f = p["Kt"] / (1.5 * p["pole_pairs"])
    J_est = 0.001

    return {
        "name": preset_name,
        "Rs": p["Rs"],
        "Ls": p["Ls"],
        "Kt": p["Kt"],
        "psi_f": round(psi_f, 8),
        "pole_pairs": p["pole_pairs"],
        "rated_current_A": p["rated_current"],
        "max_current_A": p["max_current"],
        "J_estimated": J_est,
        "description": p["description"],
        "method": "电机参数库 (Motor Parameter Database)",
        "formula": "psi_f = Kt / (1.5 * pole_pairs) = %.6f / (1.5 * %d) = %.8f Wb" % (p["Kt"], p["pole_pairs"], psi_f),
    }


# ============================================================
# v4 新增功能: 自动带宽建议
# ============================================================


def sensitivity_analysis(base_params, loop_type, variation_pct=30):
    """
    电机参数变化对PI参数的灵敏度分析
    """
    results = []
    omega_c = 2 * math.pi * base_params["bw"]
    zeta = base_params.get("zeta", 0.707)

    if loop_type == "current":
        Rs = base_params["Rs"]
        Ls = base_params["Ls"]
        Kp_base = Ls * omega_c
        Ki_base = Rs * omega_c

        for param_name, base_val, calc_kp, calc_ki in [
            ("Rs", Rs, lambda v: Kp_base, lambda v: v * omega_c),
            ("Ls", Ls, lambda v: v * omega_c, lambda v: Ki_base),
        ]:
            for delta in [-variation_pct, +variation_pct]:
                new_val = base_val * (1 + delta / 100)
                new_kp = calc_kp(new_val)
                new_ki = calc_ki(new_val)
                kp_dev = (new_kp - Kp_base) / Kp_base * 100 if Kp_base != 0 else 0
                ki_dev = (new_ki - Ki_base) / Ki_base * 100 if Ki_base != 0 else 0
                max_dev = max(abs(kp_dev), abs(ki_dev))
                if max_dev < 10:
                    rating = "低"
                elif max_dev < 25:
                    rating = "中"
                else:
                    rating = "高"
                results.append({
                    "param": param_name, "variation_pct": delta,
                    "original": base_val, "new_value": new_val,
                    "Kp_base": round(Kp_base, 8), "Kp_new": round(new_kp, 8),
                    "Ki_base": round(Ki_base, 8), "Ki_new": round(new_ki, 8),
                    "Kp_deviation_pct": round(kp_dev, 4),
                    "Ki_deviation_pct": round(ki_dev, 4),
                    "sensitivity": rating,
                })

    elif loop_type == "speed":
        J = base_params["J"]
        B = base_params.get("B", 0)
        Kt = base_params["Kt"]
        Kp_base = (2 * zeta * omega_c * J - B) / Kt
        Ki_base = omega_c ** 2 * J / Kt

        for param_name, base_val, calc_kp, calc_ki in [
            ("J", J,
             lambda v: (2 * zeta * omega_c * v - B) / Kt,
             lambda v: omega_c ** 2 * v / Kt),
            ("Kt", Kt,
             lambda v: (2 * zeta * omega_c * J - B) / v,
             lambda v: omega_c ** 2 * J / v),
        ]:
            for delta in [-variation_pct, +variation_pct]:
                new_val = base_val * (1 + delta / 100)
                new_kp = calc_kp(new_val)
                new_ki = calc_ki(new_val)
                kp_dev = (new_kp - Kp_base) / abs(Kp_base) * 100 if Kp_base != 0 else 0
                ki_dev = (new_ki - Ki_base) / abs(Ki_base) * 100 if Ki_base != 0 else 0
                max_dev = max(abs(kp_dev), abs(ki_dev))
                if max_dev < 10:
                    rating = "低"
                elif max_dev < 25:
                    rating = "中"
                else:
                    rating = "高"
                results.append({
                    "param": param_name, "variation_pct": delta,
                    "original": base_val, "new_value": new_val,
                    "Kp_base": round(Kp_base, 8), "Kp_new": round(new_kp, 8),
                    "Ki_base": round(Ki_base, 8), "Ki_new": round(new_ki, 8),
                    "Kp_deviation_pct": round(kp_dev, 4),
                    "Ki_deviation_pct": round(ki_dev, 4),
                    "sensitivity": rating,
                })

    return {
        "loop_type": loop_type,
        "variation_pct": variation_pct,
        "base_bandwidth_hz": base_params["bw"],
        "base_Kp": round(Kp_base, 8) if loop_type in ("current", "speed") else None,
        "base_Ki": round(Ki_base, 8) if loop_type in ("current", "speed") else None,
        "results": results,
        "method": "参数灵敏度分析 (Parameter Sensitivity Analysis)",
        "formula": "对Rs/Ls(J/Kt)施加±%d%%变化, 计算Kp/Ki偏差百分比, 评级: 低<10%%, 中10-25%%, 高>25%%" % variation_pct,
    }


# ============================================================
# v4 新增功能: 多种离散化方法对比
# ============================================================


def calculate_tempcomp(Rs, Ls, psi_f, bw_hz, pole_pairs,
                       temp_min=25, temp_max=125, temp_points=5,
                       magnet_type="NdFeB"):
    """
    温度对电机参数和PI增益的影响分析
    """
    # 温度系数
    alpha_cu = 0.00393  # 铜: 0.393%/°C
    if magnet_type.upper() == "NDFEB":
        alpha_mag = -0.0012   # NdFeB: -0.12%/°C
    elif magnet_type.upper() == "SMCO":
        alpha_mag = -0.0003   # SmCo: -0.03%/°C
    elif magnet_type.upper() == "FERRITE":
        alpha_mag = -0.002    # Ferrite: -0.20%/°C
    else:
        alpha_mag = -0.0012   # 默认NdFeB

    T_ref = 25.0  # 参考温度
    omega_c = 2 * math.pi * bw_hz

    # 生成温度点
    temps = []
    for i in range(temp_points):
        if temp_points > 1:
            t = temp_min + (temp_max - temp_min) * i / (temp_points - 1)
        else:
            t = temp_min
        temps.append(round(t, 1))

    # 计算每个温度点的参数
    table = []
    for T in temps:
        Rs_T = Rs * (1 + alpha_cu * (T - T_ref))
        psi_f_T = psi_f * (1 + alpha_mag * (T - T_ref))
        Kt_T = 1.5 * psi_f_T * pole_pairs

        # 电流环PI (Kp不变因为Ls不变, Ki随Rs变化)
        Kp_cur = Ls * omega_c
        Ki_cur = Rs_T * omega_c

        # 速度环PI (Kp和Ki都随Kt变化)
        # 使用零极点配置法 (zeta=0.707)
        zeta = 0.707
        omega_c_speed = omega_c / 10
        J = 1e-5  # 默认惯量, 速度环参数仅供趋势参考
        Kp_spd = (2 * zeta * omega_c_speed * J) / Kt_T if Kt_T > 0 else 0
        Ki_spd = (omega_c_speed ** 2 * J) / Kt_T if Kt_T > 0 else 0

        table.append({
            "temp_C": T,
            "Rs": round(Rs_T, 6),
            "psi_f": round(psi_f_T, 8),
            "Kt": round(Kt_T, 6),
            "Rs_change_pct": round((Rs_T / Rs - 1) * 100, 2),
            "psi_f_change_pct": round((psi_f_T / psi_f - 1) * 100, 2),
            "Kp_current": round(Kp_cur, 6),
            "Ki_current": round(Ki_cur, 6),
            "Kp_speed": round(Kp_spd, 6),
            "Ki_speed": round(Ki_spd, 6)
        })

    # 影响分析
    Rs_change_total = (table[-1]["Rs"] / table[0]["Rs"] - 1) * 100 if len(table) > 1 else 0
    psi_f_change_total = (table[-1]["psi_f"] / table[0]["psi_f"] - 1) * 100 if len(table) > 1 else 0
    Ki_cur_change = (table[-1]["Ki_current"] / table[0]["Ki_current"] - 1) * 100 if len(table) > 1 and table[0]["Ki_current"] > 0 else 0

    # 补偿策略
    c_code = (
        "// Temperature Compensation\n"
        "// Rs补偿: Rs(T) = Rs_25 * (1 + alpha_Cu * (T - 25))\n"
        "// psi_f补偿: psi_f(T) = psi_f_25 * (1 + alpha_mag * (T - 25))\n"
        "#define ALPHA_CU 0.00393f\n"
        "#define ALPHA_MAG %.6ff\n" % alpha_mag +
        "#define RS_25 %.6ff\n" % Rs +
        "#define PSI_F_25 %.8ff\n" % psi_f +
        "#define OMEGA_C %.2ff\n" % omega_c +
        "#define LS %.8ff\n" % Ls +
        "\n"
        "void temp_compensate(float temp_C, float *Kp_cur, float *Ki_cur,\n"
        "                      float *psi_f_comp) {\n"
        "    float dT = temp_C - 25.0f;\n"
        "    float Rs_T = RS_25 * (1.0f + ALPHA_CU * dT);\n"
        "    *psi_f_comp = PSI_F_25 * (1.0f + ALPHA_MAG * dT);\n"
        "    // 电流环: Kp不变(Ls不变), Ki随Rs变化\n"
        "    *Kp_cur = LS * OMEGA_C;\n"
        "    *Ki_cur = Rs_T * OMEGA_C;\n"
        "}\n"
    )

    return {
        "magnet_type": magnet_type,
        "temperature_coefficients": {
            "alpha_Cu_per_C": alpha_cu,
            "alpha_mag_per_C": alpha_mag,
            "description": "铜电阻: +0.393%%/°C, %s磁链: %+.3f%%/°C" % (magnet_type, alpha_mag * 100)
        },
        "compensation_table": table,
        "impact_analysis": {
            "Rs_total_change_pct": round(Rs_change_total, 2),
            "psi_f_total_change_pct": round(psi_f_change_total, 2),
            "Ki_current_change_pct": round(Ki_cur_change, 2),
            "summary": (
                "温度 %.0f→%.0f°C: Rs变化 %+.1f%%, psi_f变化 %+.1f%%\n" % (
                    temps[0], temps[-1], Rs_change_total, psi_f_change_total) +
                "电流环Ki变化 %+.1f%% (Kp不变), 速度环Kp/Ki均受Kt影响\n" % Ki_cur_change +
                "建议: Rs补偿必须做, psi_f补偿影响弱磁和速度环增益"
            )
        },
        "c_code": c_code,
        "recommendations": (
            "1. Rs补偿: 用NTC或PTC读取温度, 实时更新Ki_current\n"
            "2. psi_f补偿: 影响反电动势和弱磁, 高速时更重要\n"
            "3. 查表法比实时计算更快, 建议预计算5-10个温度点存LUT\n"
            "4. 温度传感器应贴近绕组或功率模块, 滞后<5°C"
        )
    }


# ============================================================
# 8. 无感启动策略 (Sensorless Startup)
# ============================================================


def validate_params(Rs=None, Ls=None, psi_f=None, J=None, Kt=None, B=None,
                    pole_pairs=None, Ts=None, bw=None, pwm_freq_khz=None,
                    psi_f_provided=True):
    """
    电机参数物理合理性与控制稳定性校验

    psi_f_provided: psi_f 是否由调用方显式提供（新增）。
    为False时跳过Kt与1.5*psi_f*极对数一致性检查，避免psi_f缺失时的误导性警告。
    """
    checks = []
    warnings = []
    errors = []

    # --- 范围检查 ---
    range_specs = [
        ("Rs", Rs, 0.001, 100, "Omega"),
        ("Ls", Ls, 1e-7, 10, "H"),
        ("psi_f", psi_f, 1e-4, 5, "Wb"),
        ("J", J, 1e-8, 1, "kg*m^2"),
        ("Kt", Kt, 1e-4, 100, "N*m/A"),
        ("B", B, 0, 10, "N*m*s/rad"),
        ("pole_pairs", pole_pairs, 1, 50, ""),
        ("Ts", Ts, 1e-6, 0.01, "s"),
        ("bw", bw, 10, 50000, "Hz"),
        ("pwm_freq", pwm_freq_khz, 1, 100, "kHz"),
    ]

    for name, val, lo, hi, unit in range_specs:
        if val is None:
            continue
        if val < lo or val > hi:
            msg = "%s = %s %s 超出典型范围 [%s, %s] %s" % (name, val, unit, lo, hi, unit)
            if name in ("Rs", "Ls", "psi_f", "J", "Kt"):
                errors.append(msg)
            else:
                warnings.append(msg)
        else:
            checks.append("%s = %s %s: 范围正常" % (name, val, unit))

    # --- 物理一致性检查 ---
    # psi_f未由用户提供时跳过该检查（psi_f缺失时Kt对比无意义，偏差100%警告属误导）
    if psi_f_provided and psi_f is not None and pole_pairs is not None and Kt is not None:
        kt_expected = 1.5 * psi_f * pole_pairs
        kt_ratio = Kt / kt_expected if kt_expected > 0 else 0
        if kt_ratio < 0.5 or kt_ratio > 2.0:
            warnings.append(
                "Kt(%.6f) 与 1.5*psi_f*极对数(%.6f) 偏差 %.0f%%, 检查参数一致性" % (
                    Kt, kt_expected, abs(1 - kt_ratio) * 100))
        else:
            checks.append("Kt vs 1.5*psi_f*极对数: 一致 (偏差%.1f%%)" % (abs(1 - kt_ratio) * 100))

    if Rs is not None and Ls is not None and Rs > 0 and Ls > 0:
        tau = Ls / Rs
        if tau < 1e-4:
            warnings.append("电气时间常数 Ls/Rs = %.2e s < 0.1ms, 电感可能偏小" % tau)
        elif tau > 0.1:
            warnings.append("电气时间常数 Ls/Rs = %.2e s > 100ms, 电阻可能偏小或电感偏大" % tau)
        else:
            checks.append("电气时间常数 Ls/Rs = %.2e s: 正常" % tau)

    # --- 控制稳定性检查 ---
    if bw is not None and Ts is not None:
        omega_c = 2 * math.pi * bw
        wc_ts = omega_c * Ts
        if wc_ts > 0.3:
            errors.append("omega_c*Ts = %.4f > 0.3, 数字实现不稳定风险高!" % wc_ts)
        elif wc_ts > 0.1:
            warnings.append("omega_c*Ts = %.4f (0.1~0.3), 稳定但裕度偏小" % wc_ts)
        else:
            checks.append("omega_c*Ts = %.4f < 0.1: 数字实现稳定" % wc_ts)

    if bw is not None and pwm_freq_khz is not None:
        f_pwm = pwm_freq_khz * 1000
        ratio = f_pwm / bw
        if ratio < 10:
            errors.append("PWM频率/带宽 = %.1f < 10, 带宽过高!" % ratio)
        elif ratio < 20:
            warnings.append("PWM频率/带宽 = %.1f (10~20), 建议提高PWM频率或降低带宽" % ratio)
        else:
            checks.append("PWM频率/带宽 = %.1f >= 20: 充足" % ratio)

    if psi_f is not None and pole_pairs is not None:
        # 反电动势检查 (假设额定转速3000rpm)
        n_rated = 3000
        omega_rated = 2 * math.pi * pole_pairs * n_rated / 60
        e_rated = psi_f * omega_rated
        checks.append("额定3000rpm反电动势: %.2f V (需 < Vdc/sqrt(3))" % e_rated)

    # --- 总评 ---
    if errors:
        overall = "FAIL: %d个严重问题" % len(errors)
    elif warnings:
        overall = "WARNING: %d个潜在问题" % len(warnings)
    else:
        overall = "PASS: 所有检查通过"

    return {
        "overall": overall,
        "passed_checks": checks,
        "warnings": warnings,
        "errors": errors,
        "summary": {
            "total_checks": len(checks) + len(warnings) + len(errors),
            "passed": len(checks),
            "warnings": len(warnings),
            "errors": len(errors)
        }
    }


# ============================================================
# 6. 故障保护阈值计算 (Fault Protection)
# ============================================================
