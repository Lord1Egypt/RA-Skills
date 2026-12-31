#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 motor-pid-tuner 拆出的独立能力模块。纯标准库，函数自包含。
来源: motor-pid-tuner v1.3.0（2026-12-09 拆分），函数原样保留。"""
import json
import math
import sys

__version__ = "1.2.1"


def calculate_field_weakening(psi_f, Ls, Vbus, pole_pairs, rated_speed_rpm, max_speed_rpm):
    """
    弱磁控制(Field Weakening)参数计算
    """
    if psi_f <= 0 or Ls <= 0 or Vbus <= 0:
        raise ValueError("psi_f, Ls, Vbus必须为正数")

    Vmax = Vbus / math.sqrt(3)
    omega_base = Vmax / psi_f  # rad/s (electrical)
    n_base = omega_base * 60 / (2 * math.pi * pole_pairs)  # rpm (mechanical)

    # Maximum weakening current (demagnetization limit)
    Id_fw_max = -psi_f / Ls

    # K_fw coefficient for proportional FW control
    K_fw = 1.0 / Ls

    # Generate 5 points from base speed to max speed
    fw_points = []
    if max_speed_rpm > n_base:
        for i in range(5):
            ratio = i / 4.0
            n = n_base + (max_speed_rpm - n_base) * ratio
            omega_e = 2 * math.pi * pole_pairs * n / 60  # rad/s electrical
            if omega_e > omega_base:
                Id_fw = (Vmax / omega_e - psi_f) / Ls
                if Id_fw < Id_fw_max:
                    Id_fw = Id_fw_max
            else:
                Id_fw = 0.0
            fw_points.append({
                "speed_rpm": round(n, 2),
                "omega_e_rad_s": round(omega_e, 4),
                "Id_fw_A": round(Id_fw, 6),
            })
    else:
        fw_points.append({
            "speed_rpm": round(n_base, 2),
            "omega_e_rad_s": round(omega_base, 4),
            "Id_fw_A": 0.0,
        })

    # C code snippet
    c_code = (
        "/* Field Weakening Control */\n"
        "#define FW_K               (%.6ef)   /* 1/Ls */\n"
        "#define FW_ID_MAX_NEG      (%.6ef)   /* -psi_f/Ls demagnetization limit */\n"
        "#define FW_OMEGA_BASE      (%.6ef)   /* base electrical speed rad/s */\n"
        "#define FW_VMAX            (%.6ef)   /* Vbus/sqrt(3) */\n"
        "\n"
        "float calc_Id_fw(float omega_e) {\n"
        "    if (omega_e <= FW_OMEGA_BASE) return 0.0f;\n"
        "    float Id_fw = (FW_VMAX / omega_e - %.6ef) * FW_K;\n"
        "    if (Id_fw < FW_ID_MAX_NEG) Id_fw = FW_ID_MAX_NEG;\n"
        "    return Id_fw;\n"
        "}"
    ) % (K_fw, Id_fw_max, omega_base, Vmax, psi_f)

    return {
        "base_speed_rpm": round(n_base, 2),
        "rated_speed_rpm": rated_speed_rpm,
        "max_speed_rpm": max_speed_rpm,
        "omega_base_rad_s": round(omega_base, 4),
        "Vmax": round(Vmax, 4),
        "Id_fw_max_demag_A": round(Id_fw_max, 6),
        "K_fw": round(K_fw, 6),
        "fw_curve_points": fw_points,
        "c_code": c_code,
        "method": "弱磁控制参数计算 (Field Weakening Control)",
        "formula": (
            "基速: omega_base = Vmax/psi_f = %.4f/%.6f = %.4f rad/s, n_base = %.2f rpm\n"
            "弱磁电流: Id_fw = (Vmax/omega_e - psi_f) / Ls (当omega_e > omega_base)\n"
            "退磁极限: Id_fw_max = -psi_f/Ls = %.6f A"
        ) % (Vmax, psi_f, omega_base, n_base, Id_fw_max),
    }


# ============================================================
# v4 新增功能: 观测器增益计算
# ============================================================


def calculate_observer_gains(Rs, Ls, psi_f, pole_pairs, bandwidth_hz, observer_type="smo", max_speed_rpm=3000):
    """
    观测器增益计算: SMO(滑模) / Luenberger(龙伯格)
    """
    result = {}

    omega_obs = 2 * math.pi * bandwidth_hz * 2  # observer bandwidth = 2x current loop
    zeta_obs = 0.707

    if observer_type in ("smo", "all"):
        omega_e_max = 2 * math.pi * pole_pairs * max_speed_rpm / 60
        K_smo = omega_e_max * psi_f * 1.5
        f_cutoff = bandwidth_hz * 2
        omega_cutoff = 2 * math.pi * f_cutoff
        # Phase compensation at max speed
        theta_comp_max = math.atan2(omega_e_max, omega_cutoff) if omega_cutoff > 0 else 0

        smo_c_code = (
            "/* SMO Observer */\n"
            "#define SMO_K              (%.6ef)   /* K_smo = omega_e_max * psi_f * 1.5 */\n"
            "#define SMO_FCUTOFF        (%.4f)     /* Low-pass filter cutoff Hz */\n"
            "#define SMO_RS_OVER_LS     (%.6ef)   /* Rs/Ls */\n"
            "#define SMO_INV_LS         (%.6ef)   /* 1/Ls */\n"
            "\n"
            "static float i_alpha_est = 0, i_beta_est = 0;\n"
            "static float z_alpha = 0, z_beta = 0;\n"
            "static float emf_alpha_f = 0, emf_beta_f = 0;\n"
            "\n"
            "void smo_update(float valpha, float vbeta, float ialpha, float ibeta, float Ts) {\n"
            "    float i_alpha_err = i_alpha_est - ialpha;\n"
            "    float i_beta_err = i_beta_est - ibeta;\n"
            "    z_alpha = (i_alpha_err > 0) ? SMO_K : -SMO_K;\n"
            "    z_beta = (i_beta_err > 0) ? SMO_K : -SMO_K;\n"
            "    i_alpha_est += Ts * (-SMO_RS_OVER_LS * i_alpha_est + SMO_INV_LS * valpha - SMO_INV_LS * z_alpha);\n"
            "    i_beta_est += Ts * (-SMO_RS_OVER_LS * i_beta_est + SMO_INV_LS * vbeta - SMO_INV_LS * z_beta);\n"
            "    float alpha = 6.28318530718 * SMO_FCUTOFF * Ts;\n"
            "    emf_alpha_f += alpha * (z_alpha - emf_alpha_f);\n"
            "    emf_beta_f += alpha * (z_beta - emf_beta_f);\n"
            "}"
        ) % (K_smo, f_cutoff, Rs / Ls, 1.0 / Ls)

        result["smo"] = {
            "K_smo": round(K_smo, 6),
            "omega_e_max": round(omega_e_max, 4),
            "f_cutoff_hz": round(f_cutoff, 4),
            "theta_comp_max_deg": round(math.degrees(theta_comp_max), 4),
            "Rs_over_Ls": round(Rs / Ls, 6),
            "inv_Ls": round(1.0 / Ls, 6),
            "c_code": smo_c_code,
            "method": "滑模观测器 (Sliding Mode Observer)",
            "formula": "K_smo = omega_e_max * psi_f * 1.5 = %.4f * %.6f * 1.5 = %.6f" % (omega_e_max, psi_f, K_smo),
        }

    if observer_type in ("luenberger", "all"):
        L1 = 2 * zeta_obs * omega_obs * Ls
        L2 = omega_obs ** 2 * Ls

        luenberger_c_code = (
            "/* Luenberger Full-Order Observer */\n"
            "#define OBS_L1             (%.6ef)   /* Current error gain */\n"
            "#define OBS_L2             (%.6ef)   /* Back-EMF error gain */\n"
            "#define OBS_RS_OVER_LS     (%.6ef)\n"
            "#define OBS_INV_LS         (%.6ef)\n"
            "#define OBS_INV_PSI_F      (%.6ef)\n"
            "\n"
            "static float i_alpha_est = 0, i_beta_est = 0;\n"
            "static float emf_alpha = 0, emf_beta = 0;\n"
            "\n"
            "void luenberger_update(float valpha, float vbeta, float ialpha, float ibeta, float Ts) {\n"
            "    float i_err_a = i_alpha_est - ialpha;\n"
            "    float i_err_b = i_beta_est - ibeta;\n"
            "    i_alpha_est += Ts * (-OBS_RS_OVER_LS * i_alpha_est + OBS_INV_LS * (valpha - emf_alpha) - OBS_L1 * i_err_a);\n"
            "    i_beta_est += Ts * (-OBS_RS_OVER_LS * i_beta_est + OBS_INV_LS * (vbeta - emf_beta) - OBS_L1 * i_err_b);\n"
            "    emf_alpha += Ts * (OBS_L2 * i_err_a);\n"
            "    emf_beta += Ts * (OBS_L2 * i_err_b);\n"
            "}"
        ) % (L1, L2, Rs / Ls, 1.0 / Ls, 1.0 / psi_f if psi_f > 0 else 0)

        result["luenberger"] = {
            "L1": round(L1, 6),
            "L2": round(L2, 6),
            "omega_obs_rad_s": round(omega_obs, 4),
            "zeta_obs": zeta_obs,
            "Rs_over_Ls": round(Rs / Ls, 6),
            "inv_Ls": round(1.0 / Ls, 6),
            "c_code": luenberger_c_code,
            "method": "龙伯格全阶观测器 (Luenberger Full-Order Observer)",
            "formula": (
                "omega_obs = 2*pi*BW*2 = %.4f rad/s, zeta=0.707\n"
                "L1 = 2*zeta*omega_obs*Ls = %.6f\n"
                "L2 = omega_obs^2 * Ls = %.6f"
            ) % (omega_obs, L1, L2),
        }

    if observer_type == "all":
        result["comparison"] = {
            "smo": "适合高速, 结构简单, 但有抖振问题",
            "luenberger": "全阶观测器, 平滑无抖振, 但需要精确参数",
            "recommendation": "低成本方案选SMO, 高精度方案选Luenberger",
        }

    return result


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


def calculate_startup(Rs, Ls, psi_f, pole_pairs, J=None, Kt=None,
                      vbus=24.0, rated_speed_rpm=3000, pwm_freq_khz=20.0,
                      method="all", transition_speed_rpm=None,
                      rated_current=None):
    """
    无感启动策略：I/F开环启动 + HF高频注入
    """
    result = {"method": method}

    # 默认转换速度: 5%额定转速
    if transition_speed_rpm is None:
        transition_speed_rpm = rated_speed_rpm * 0.05
    n_trans = transition_speed_rpm

    # 转换速度对应电气频率
    f_elec_trans = pole_pairs * n_trans / 60.0  # Hz
    omega_elec_trans = 2 * math.pi * f_elec_trans

    # 默认额定电流
    if rated_current is None:
        rated_current = 5.0  # 默认5A

    methods_list = ["if", "hfi"] if method == "all" else [method]

    # === I/F 开环启动 ===
    if "if" in methods_list:
        I_if = 0.7 * rated_current  # I/F电流幅值
        T_ramp = 2.0  # 频率爬坡时间2s
        ramp_rate = f_elec_trans / T_ramp  # Hz/s

        # I/F模式电流环PI (带宽降低, 平滑启动)
        bw_if = min(500, 2 * math.pi * f_elec_trans / (2 * math.pi))  # 限制带宽
        omega_c_if = 2 * math.pi * 500  # 固定500Hz
        Kp_if = Ls * omega_c_if
        Ki_if = Rs * omega_c_if

        # 电压限制
        V_max = vbus / math.sqrt(3) * 0.9  # 90%线性调制区

        # 转换判据
        speed_error_threshold = n_trans * 0.15  # 15%转换速度
        stable_duration_ms = 100

        result["if_method"] = {
            "description": (
                "I/F开环启动: 施加固定幅值电流, 频率从0线性爬升到转换频率,\n"
                "然后切换到闭环观测器控制。适用于中高速启动。"
            ),
            "parameters": {
                "current_amplitude_A": round(I_if, 3),
                "current_ratio": "70%% of rated (%.1fA)" % rated_current,
                "start_freq_hz": 0,
                "transition_freq_hz": round(f_elec_trans, 2),
                "transition_speed_rpm": round(n_trans, 1),
                "ramp_time_s": T_ramp,
                "ramp_rate_hz_per_s": round(ramp_rate, 2),
                "voltage_limit_V": round(V_max, 2),
                "current_loop_bw_hz": 500,
                "Kp_if": round(Kp_if, 6),
                "Ki_if": round(Ki_if, 6)
            },
            "transition_criteria": {
                "speed_error_threshold_rpm": round(speed_error_threshold, 1),
                "stable_duration_ms": stable_duration_ms,
                "conditions": [
                    "观测器速度估计与I/F指令速度差 < %.1f rpm" % speed_error_threshold,
                    "上述条件持续 %d ms" % stable_duration_ms,
                    "电流误差 < 10%% 额定电流"
                ]
            },
            "c_code": (
                "// I/F Startup Code\n"
                "typedef struct {\n"
                "    float I_amplitude;\n"
                "    float freq_hz;\n"
                "    float freq_target;\n"
                "    float ramp_rate;\n"
                "    float theta_elec;\n"
                "    float transition_speed;\n"
                "    float stable_ms; // 转换判据连续满足计时 (ms)\n"
                "    uint8_t state; // 0=idle, 1=ramping, 2=transition, 3=closed_loop\n"
                "} IF_Startup_t;\n"
                "\n"
                "void IF_Startup_Update(IF_Startup_t *ifs, float Ts, float speed_est, float i_err) {\n"
                "    switch (ifs->state) {\n"
                "    case 0: // idle\n"
                "        ifs->freq_hz = 0;\n"
                "        ifs->theta_elec = 0;\n"
                "        ifs->state = 1;\n"
                "        break;\n"
                "    case 1: // ramping\n"
                "        ifs->freq_hz += ifs->ramp_rate * Ts;\n"
                "        if (ifs->freq_hz >= ifs->freq_target) {\n"
                "            ifs->freq_hz = ifs->freq_target;\n"
                "            ifs->state = 2;\n"
                "        }\n"
                "        break;\n"
                "    case 2: // transition: 速度误差/电流误差/持续时间三项判据同时满足才切闭环\n"
                "        {\n"
                "            float speed_cmd = ifs->freq_hz * 60 / %d;\n" % pole_pairs +
                "            int speed_ok = fabsf(speed_est - speed_cmd) < %.1f;\n" % speed_error_threshold +
                "            int curr_ok  = fabsf(i_err) < %.2f; // 电流误差 < 10%% 额定电流\n" % (0.1 * rated_current) +
                "            if (speed_ok && curr_ok) {\n"
                "                ifs->stable_ms += Ts * 1000.0f;\n"
                "                if (ifs->stable_ms >= %.1ff) {\n" % stable_duration_ms +
                "                    ifs->state = 3; // 连续满足持续时间，切闭环\n"
                "                }\n"
                "            } else {\n"
                "                ifs->stable_ms = 0.0f; // 任一判据不满足即重新计时\n"
                "            }\n"
                "        }\n"
                "        break;\n"
                "    case 3: // closed loop\n"
                "        break;\n"
                "    }\n"
                "    // 更新电角度\n"
                "    ifs->theta_elec += 2 * 3.14159f * ifs->freq_hz * Ts;\n"
                "    if (ifs->theta_elec > 2 * 3.14159f) ifs->theta_elec -= 2 * 3.14159f;\n"
                "    // I/F: d轴施加电流幅值, q轴电流=0\n"
                "    Id_ref = ifs->I_amplitude;\n"
                "    Iq_ref = 0;\n"
                "}\n"
            ),
            "notes": (
                "1. I/F电流幅值取70%%额定, 太小带不动负载, 太大易失步\n"
                "2. 爬坡速率需根据负载惯量调整, 惯量大则慢\n"
                "3. 转换速度通常5-10%%额定, 太低观测器不可靠\n"
                "4. 转换瞬间会有转矩波动, 可用斜坡过渡(50%%权重→100%%)"
            )
        }

    # === HF 高频注入 ===
    if "hfi" in methods_list:
        f_pwm = pwm_freq_khz * 1000
        # 注入频率: 5-10倍电流环带宽, 且 < f_pwm/4
        f_inj = min(1000, f_pwm / 10)  # 默认1kHz或PWM/10
        omega_inj = 2 * math.pi * f_inj

        # 注入电压幅值: 5-15% Vdc
        V_inj = vbus * 0.1

        # 高频电感 (近似等于Ls)
        Ls_hf = Ls

        # 位置误差信号增益
        K_pemf = V_inj / (omega_inj * Ls_hf) if omega_inj > 0 and Ls_hf > 0 else 0

        # 解调滤波器参数
        f_lpf = f_inj / 5  # 低通截止
        f_bpf_center = f_inj
        f_bpf_bw = f_inj / 2  # 带宽

        # PLL参数 (跟踪转子位置)
        f_pll = 100  # PLL带宽100Hz
        omega_pll = 2 * math.pi * f_pll
        zeta_pll = 0.707
        Kp_pll = 2 * zeta_pll * omega_pll
        Ki_pll = omega_pll ** 2

        result["hfi_method"] = {
            "description": (
                "高频注入法: 注入高频电压到d轴, 利用凸极效应(saliency)\n"
                "从高频电流响应中提取转子位置。适用于零低速启动。"
            ),
            "parameters": {
                "injection_freq_hz": round(f_inj, 1),
                "injection_voltage_V": round(V_inj, 3),
                "voltage_ratio": "10%% of Vdc (%.1fV)" % vbus,
                "high_freq_inductance_H": round(Ls_hf, 8),
                "position_error_gain": round(K_pemf, 8),
                "requires_saliency": "Ld != Lq (内置式PMSM, IPMSM)",
                "not_suitable": "表贴式PMSM (SPMSM) 无凸极效应"
            },
            "demodulation": {
                "description": "注入V_inj*sin(w_inj*t)到d轴, 提取iq高频分量解调",
                "steps": [
                    "1. 注入: Vd_inj = V_inj * sin(w_inj * t)",
                    "2. 采集iq, 带通滤波提取w_inj频率分量",
                    "3. 乘以sin(w_inj * t)解调",
                    "4. 低通滤波得到位置误差信号 epsilon",
                    "5. PLL跟踪: epsilon -> 锁相环 -> 转子位置估计"
                ],
                "bpf_center_hz": round(f_bpf_center, 1),
                "bpf_bandwidth_hz": round(f_bpf_bw, 1),
                "lpf_cutoff_hz": round(f_lpf, 1)
            },
            "pll_parameters": {
                "bandwidth_hz": f_pll,
                "damping_ratio": zeta_pll,
                "Kp_pll": round(Kp_pll, 4),
                "Ki_pll": round(Ki_pll, 4),
                "formula": "Kp = 2*zeta*w_pll, Ki = w_pll^2"
            },
            "c_code": (
                "// HF Injection Sensorless Code\n"
                "#define F_INJ %.1ff\n" % f_inj +
                "#define OMEGA_INJ %.2ff\n" % omega_inj +
                "#define V_INJ %.3ff\n" % V_inj +
                "#define Kp_PLL %.4ff\n" % Kp_pll +
                "#define Ki_PLL %.4ff\n" % Ki_pll +
                "\n"
                "typedef struct {\n"
                "    float theta_inj;   // 注入角度\n"
                "    float theta_est;   // 估计转子角度\n"
                "    float speed_est;   // 估计转速\n"
                "    float pll_integral;\n"
                "} HFI_t;\n"
                "\n"
                "void HFI_Update(HFI_t *hfi, float id, float iq, float Ts) {\n"
                "    // 1. 更新注入角度\n"
                "    hfi->theta_inj += OMEGA_INJ * Ts;\n"
                "    if (hfi->theta_inj > 2*3.14159f) hfi->theta_inj -= 2*3.14159f;\n"
                "    // 2. 注入高频电压 (在d轴)\n"
                "    float Vd_inj = V_INJ * sinf(hfi->theta_inj);\n"
                "    // 3. 解调: iq * sin(theta_inj)\n"
                "    float demod = iq * sinf(hfi->theta_inj);\n"
                "    // 4. 低通滤波 (一阶IIR)\n"
                "    static float epsilon = 0;\n"
                "    float alpha = 0.05f; // LPF系数\n"
                "    epsilon = alpha * demod + (1-alpha) * epsilon;\n"
                "    // 5. PLL: 从epsilon提取位置\n"
                "    hfi->pll_integral += Ki_PLL * epsilon * Ts;\n"
                "    hfi->speed_est = Kp_PLL * epsilon + hfi->pll_integral;\n"
                "    hfi->theta_est += hfi->speed_est * Ts;\n"
                "    if (hfi->theta_est > 2*3.14159f) hfi->theta_est -= 2*3.14159f;\n"
                "    if (hfi->theta_est < 0) hfi->theta_est += 2*3.14159f;\n"
                "    // Vd_inj叠加到d轴电压命令\n"
                "    Vd_ref += Vd_inj;\n"
                "}\n"
            ),
            "notes": (
                "1. 仅适用于IPMSM(内置式), SPMSM(表贴式)无凸极效应不能用\n"
                "2. 注入频率选PWM/10, 避免与PWM谐波干扰\n"
                "3. 注入电压5-15%% Vdc, 太大噪声大太小信噪比差\n"
                "4. LPF系数alpha需根据注入频率调整: alpha ~ f_lpf/f_inj\n"
                "5. HF和I/F可组合: 零低速用HF, 中高速切I/F, 再切闭环"
            )
        }

    # 组合策略
    if method == "all":
        result["combined_strategy"] = {
            "description": "HF注入→I/F→闭环 三段式启动",
            "stage_1": "零低速: HF高频注入 (0 ~ %.0f rpm)" % (n_trans * 0.3),
            "stage_2": "低速: I/F开环爬升 (%.0f ~ %.0f rpm)" % (n_trans * 0.3, n_trans),
            "stage_3": "中高速: 闭环观测器 (> %.0f rpm)" % n_trans,
            "transition_notes": "每段切换需平滑过渡, 建议用权重融合(50/50→100/0)"
        }

    return result
# ============================================================
# 主入口
# ============================================================


def calculate_protection(rated_current, vbus, device_type="MOSFET", imax=None):
    """
    过流/过压/欠压/过温/堵转保护阈值计算与代码生成
    """
    I_rated = rated_current
    V_rated = vbus

    # 过流阈值
    overcurrent = {
        "rated_current_A": I_rated,
        "warning_A": round(I_rated * 1.2, 3),
        "derating_A": round(I_rated * 1.1, 3),
        "trip_A": round(I_rated * 1.5, 3),
        "hardware_trip_A": round(I_rated * 2.0, 3),
        "note": "软件保护(1.5x) + 硬件比较器(2.0x)双重保护"
    }

    # 过压/欠压
    overvoltage = {
        "rated_vbus_V": V_rated,
        "ov_warning_V": round(V_rated * 1.1, 2),
        "ov_trip_V": round(V_rated * 1.2, 2),
        "uv_warning_V": round(V_rated * 0.8, 2),
        "uv_trip_V": round(V_rated * 0.7, 2),
        "note": "泵升电压需单独设置制动电阻阈值"
    }

    # 过温
    if device_type.upper() == "IGBT":
        temp = {
            "device": "IGBT",
            "derating_temp_C": 80,
            "warning_temp_C": 100,
            "trip_temp_C": 150,
            "junction_limit_C": 175
        }
    else:
        temp = {
            "device": "MOSFET",
            "derating_temp_C": 100,
            "warning_temp_C": 120,
            "trip_temp_C": 150,
            "junction_limit_C": 175
        }

    # 堵转检测
    stall = {
        "speed_threshold_rpm": 30,
        "duration_ms": 200,
        "current_threshold_A": round(I_rated * 0.8, 3),
        "action": "断开PWM输出, 等待手动复位或超时重启",
        "note": "速度<阈值且电流>阈值持续>duration时判定堵转"
    }

    # I2t 保护
    t_thermal_motor = 10.0    # 电机热时间常数 10s
    t_thermal_dev = 0.1       # 器件热时间常数 100ms
    i2t = {
        "motor": {
            "thermal_time_const_s": t_thermal_motor,
            "trip_integral": round(I_rated**2 * t_thermal_motor, 4),
            "formula": "I2t_trip = I_rated^2 * tau_thermal = %.3f^2 * %.1f = %.4f A^2*s" % (
                I_rated, t_thermal_motor, I_rated**2 * t_thermal_motor)
        },
        "device": {
            "thermal_time_const_s": t_thermal_dev,
            "trip_integral": round(I_rated**2 * t_thermal_dev, 6),
            "formula": "I2t_trip = I_rated^2 * tau_thermal = %.3f^2 * %.1f = %.6f A^2*s" % (
                I_rated, t_thermal_dev, I_rated**2 * t_thermal_dev)
        }
    }

    # C代码
    c_code = (
        "// Fault Protection Code\n"
        "#define I_RATED %.3ff\n" % I_rated +
        "#define I_TRIP (%.3ff * I_RATED)\n" % 1.5 +
        "#define I_WARN (%.3ff * I_RATED)\n" % 1.2 +
        "#define V_OV_TRIP (%.2ff * %.2ff)\n" % (1.2, V_rated) +
        "#define V_UV_TRIP (%.2ff * %.2ff)\n" % (0.7, V_rated) +
        "#define TEMP_TRIP %d\n" % temp["trip_temp_C"] +
        "#define STALL_SPEED_RPM 30\n"
        "#define STALL_DURATION_MS 200\n"
        "\n"
        "typedef struct {\n"
        "    float i2t_motor;\n"
        "    float i2t_device;\n"
        "    uint32_t stall_timer;\n"
        "    uint8_t fault;\n"
        "} Protection_t;\n"
        "\n"
        "void protection_check(Protection_t *p, float i_a, float i_b, float i_c,\n"
        "                       float vbus, float temp_c, float speed_rpm, float Ts) {\n"
        "    float i_max = fabsf(i_a);\n"
        "    if (fabsf(i_b) > i_max) i_max = fabsf(i_b);\n"
        "    if (fabsf(i_c) > i_max) i_max = fabsf(i_c);\n"
        "\n"
        "    // 过流 (立即动作)\n"
        "    if (i_max > I_TRIP) { p->fault |= 0x01; return; }\n"
        "\n"
        "    // I2t 积分\n"
        "    float i_ratio = i_max / I_RATED;\n"
        "    p->i2t_motor += (i_ratio * i_ratio - 1.0f) * Ts;\n"
        "    p->i2t_device += (i_ratio * i_ratio - 1.0f) * Ts;\n"
        "    if (p->i2t_motor < 0) p->i2t_motor = 0;\n"
        "    if (p->i2t_device < 0) p->i2t_device = 0;\n"
        "    if (p->i2t_device > %.6ff) { p->fault |= 0x02; }\n" % (I_rated**2 * t_thermal_dev) +
        "\n"
        "    // 过压/欠压\n"
        "    if (vbus > V_OV_TRIP) { p->fault |= 0x04; }\n"
        "    if (vbus < V_UV_TRIP) { p->fault |= 0x08; }\n"
        "\n"
        "    // 过温\n"
        "    if (temp_c > TEMP_TRIP) { p->fault |= 0x10; }\n"
        "\n"
        "    // 堵转检测\n"
        "    if (speed_rpm < STALL_SPEED_RPM && i_max > I_RATED * 0.8f) {\n"
        "        p->stall_timer++;\n"
        "        if (p->stall_timer > (uint32_t)(STALL_DURATION_MS / (Ts * 1000))) {\n"
        "            p->fault |= 0x20;\n"
        "        }\n"
        "    } else {\n"
        "        p->stall_timer = 0;\n"
        "    }\n"
        "}\n"
    )

    return {
        "overcurrent": overcurrent,
        "overvoltage": overvoltage,
        "overtemperature": temp,
        "stall_detection": stall,
        "i2t_protection": i2t,
        "c_code": c_code,
        "fault_codes": {
            "0x01": "过流 (Overcurrent)",
            "0x02": "I2t器件保护 (Device thermal)",
            "0x04": "过压 (Overvoltage)",
            "0x08": "欠压 (Undervoltage)",
            "0x10": "过温 (Overtemperature)",
            "0x20": "堵转 (Stall)"
        }
    }


# ============================================================
# 7. 温度补偿 (Temperature Compensation)
# ============================================================


def calculate_deadtime_comp(vbus, pwm_freq_khz, deadtime_ns, rated_current=None):
    """
    死区电压误差计算与补偿策略
    """
    T_pwm = 1.0 / (pwm_freq_khz * 1000)  # PWM周期 (s)
    t_dead = deadtime_ns * 1e-9           # 死区时间 (s)
    duty_error = t_dead / T_pwm           # 占空比误差

    # 每相峰值电压误差
    dv_peak = vbus * duty_error

    # 平均电压误差 (基波幅值, 6次谐波在dq帧表现为6次纹波)
    dv_avg = (4.0 / math.pi) * dv_peak

    # 基波电流畸变 (假设电气频率下的阻抗近似为Rs)
    di_distortion = None
    if rated_current and rated_current > 0:
        # 电压畸变占额定电压比例 (近似)
        v_fundamental = vbus / math.sqrt(3)  # 相电压幅值
        thd_voltage = dv_avg / v_fundamental * 100 if v_fundamental > 0 else 0
        di_distortion = thd_voltage

    result = {
        "vbus": vbus,
        "pwm_freq_khz": pwm_freq_khz,
        "pwm_period_us": round(T_pwm * 1e6, 2),
        "deadtime_ns": deadtime_ns,
        "deadtime_s": round(t_dead, 10),
        "duty_cycle_error_pct": round(duty_error * 100, 4),
        "voltage_error_peak_per_phase_V": round(dv_peak, 4),
        "voltage_error_avg_V": round(dv_avg, 4),
        "analysis": {
            "peak_error_formula": "dV_peak = Vdc * (t_dead / T_pwm) = %.2f * (%.2e / %.2e) = %.4f V" % (
                vbus, t_dead, T_pwm, dv_peak),
            "avg_error_formula": "dV_avg = (4/pi) * dV_peak = %.4f V" % dv_avg,
            "effect": (
                "死区导致每相电压在电流过零附近跳变，产生6次谐波纹波(dq帧)。\n"
                "在abc帧表现为5次和7次谐波，引起转矩脉动和效率下降。"
            )
        }
    }

    if di_distortion is not None:
        result["voltage_thd_pct"] = round(di_distortion, 2)

    # 补偿策略
    result["compensation"] = {
        "strategy": "根据电流极性在每相电压命令上叠加补偿量",
        "abc_frame": "V_comp_x = sign(i_x) * dV_peak",
        "dq_frame": "Vd_comp = dV_avg * cos(theta_i), Vq_comp = dV_avg * sin(theta_i)",
        "c_code": (
            "// Dead-time Compensation (abc帧)\n"
            "// 在SVPWM输出后、比较器寄存器写入前补偿\n"
            "#define VBUS 24.0f\n"
            "#define DEADTIME_NS 500\n"
            "#define PWM_FREQ_KHZ 20.0f\n"
            "static const float dt_comp = VBUS * (DEADTIME_NS * 1e-9f) * (PWM_FREQ_KHZ * 1e3f);\n"
            "\n"
            "void apply_deadtime_comp(float *vd, float *vq, float id, float iq,\n"
            "                         float theta_elec) {\n"
            "    // dq -> alpha-beta（电流，不是电压）\n"
            "    float ialpha = id * cosf(theta_elec) - iq * sinf(theta_elec);\n"
            "    float ibeta  = id * sinf(theta_elec) + iq * cosf(theta_elec);\n"
            "    // alpha-beta -> abc 相电流\n"
            "    float ia = ialpha;\n"
            "    float ib = -0.5f * ialpha + 0.866f * ibeta;\n"
            "    float ic = -0.5f * ialpha - 0.866f * ibeta;\n"
            "    // 按相电流极性补偿（过零附近建议加滞环/按电流符号函数表防抖）\n"
            "    float sa = (ia > 0.0f) ? 1.0f : ((ia < 0.0f) ? -1.0f : 0.0f);\n"
            "    float sb = (ib > 0.0f) ? 1.0f : ((ib < 0.0f) ? -1.0f : 0.0f);\n"
            "    float sc = (ic > 0.0f) ? 1.0f : ((ic < 0.0f) ? -1.0f : 0.0f);\n"
            "    float va_c = sa * dt_comp, vb_c = sb * dt_comp, vc_c = sc * dt_comp;\n"
            "    // abc 补偿量折算回 alpha-beta，再回 dq 叠加到电压指令\n"
            "    float valpha = (2.0f / 3.0f) * (va_c - 0.5f * vb_c - 0.5f * vc_c);\n"
            "    float vbeta  = (2.0f / 3.0f) * 0.8660254f * (vb_c - vc_c);\n"
            "    *vd += valpha * cosf(theta_elec) + vbeta * sinf(theta_elec);\n"
            "    *vq += -valpha * sinf(theta_elec) + vbeta * cosf(theta_elec);\n"
            "}\n"
        )
    }

    result["recommendations"] = (
        "1. 补偿量dV_peak = %.4f V，占母线电压 %.2f%%\n" % (dv_peak, dv_peak/vbus*100) +
        "2. 电流过零点附近补偿方向切换，建议加滞环防止抖动\n"
        "3. 若dV_peak > 5%% Vdc，建议必须补偿；当前为 %.2f%%" % (dv_peak/vbus*100)
    )

    return result


# ============================================================
# 3. 多采样率控制指导 (Multi-rate Control)
# ============================================================


def calculate_multirate(pwm_freq_khz, bw_current_hz, speed_ratio=10, pos_ratio=10):
    """
    多采样率控制：电流环/速度环/位置环不同采样率指导
    """
    f_pwm = pwm_freq_khz * 1000  # Hz
    Ts_current = 1.0 / f_pwm     # s

    # 速度环采样率
    f_speed = f_pwm / speed_ratio
    Ts_speed = 1.0 / f_speed

    # 位置环采样率
    f_pos = f_speed / pos_ratio
    Ts_pos = 1.0 / f_pos

    # 带宽约束检查
    bw_speed = bw_current_hz / 10  # 典型级联比
    bw_pos = bw_speed / 10

    # 采样率约束: f_sample >= 10 * BW
    check_current = f_pwm / bw_current_hz
    check_speed = f_speed / bw_speed
    check_pos = f_pos / bw_pos

    # CPU负载估算 (假设各环执行时间)
    t_exec_current = 5   # us (FOC核心计算: Park/Clarke/PI/SVPWM)
    t_exec_speed = 2     # us (速度PI + 滤波)
    t_exec_pos = 1       # us (位置PD)

    cpu_load_current = t_exec_current / (Ts_current * 1e6) * 100
    cpu_load_speed = t_exec_speed / (Ts_speed * 1e6) * 100
    cpu_load_total = cpu_load_current + t_exec_speed / (Ts_current * 1e6) * 100 + t_exec_pos / (Ts_current * 1e6) * 100

    result = {
        "pwm_freq_khz": pwm_freq_khz,
        "sampling_rates": {
            "current_loop": {
                "freq_hz": f_pwm,
                "period_us": round(Ts_current * 1e6, 2),
                "exec_in": "PWM ISR (最高优先级)"
            },
            "speed_loop": {
                "freq_hz": round(f_speed, 1),
                "period_us": round(Ts_speed * 1e6, 2),
                "ratio": "1/%d of current" % speed_ratio,
                "exec_in": "Timer ISR or decimation counter in PWM ISR"
            },
            "position_loop": {
                "freq_hz": round(f_pos, 1),
                "period_us": round(Ts_pos * 1e6, 2),
                "ratio": "1/%d of speed" % pos_ratio,
                "exec_in": "Main loop or low-priority ISR"
            }
        },
        "bandwidth_constraints": {
            "current_bw_hz": bw_current_hz,
            "speed_bw_hz": round(bw_speed, 1),
            "position_bw_hz": round(bw_pos, 1),
            "current_oversampling": round(check_current, 1),
            "speed_oversampling": round(check_speed, 1),
            "position_oversampling": round(check_pos, 1),
            "assessment": (
                "过采样比 = f_sample / BW, 推荐 >= 10\n"
                "电流环: %.1fx %s\n" % (check_current, "OK" if check_current >= 10 else "WARNING: <10x") +
                "速度环: %.1fx %s\n" % (check_speed, "OK" if check_speed >= 10 else "WARNING: <10x") +
                "位置环: %.1fx %s" % (check_pos, "OK" if check_pos >= 10 else "WARNING: <10x")
            )
        },
        "cpu_load_estimate": {
            "current_loop_pct": round(cpu_load_current, 2),
            "speed_loop_pct": round(t_exec_speed / (Ts_current * 1e6) * 100, 2),
            "position_loop_pct": round(t_exec_pos / (Ts_current * 1e6) * 100, 2),
            "total_pct": round(cpu_load_total, 2),
            "note": "估算基于典型执行时间(电流5us/速度2us/位置1us), 实际取决于MCU和代码优化"
        },
        "isr_priority": {
            "pwm_isr": "最高优先级 (电流环), 不可被其他ISR抢占",
            "speed_isr": "中等优先级, 可被PWM ISR抢占",
            "position_loop": "最低优先级, 主循环或低优先级ISR"
        },
        "c_code_skeleton": (
            "// Multi-rate Control Skeleton\n"
            "// 全局计数器实现降采样\n"
            "static uint16_t speed_counter = 0;\n"
            "static uint16_t pos_counter = 0;\n"
            "#define SPEED_RATIO %d\n" % speed_ratio +
            "#define POS_RATIO %d\n" % pos_ratio +
            "\n"
            "// PWM ISR - 最高优先级, 每PWM周期执行\n"
            "void PWM_ISR(void) {\n"
            "    // 1. ADC采样 (电流/电压)\n"
            "    // 2. Clarke/Park变换\n"
            "    // 3. 电流环PI (每次都执行)\n"
            "    current_loop_pi();\n"
            "    // 4. SVPWM输出\n"
            "    svpwm_output();\n"
            "\n"
            "    // 速度环: 每SPEED_RATIO次执行一次\n"
            "    if (++speed_counter >= SPEED_RATIO) {\n"
            "        speed_counter = 0;\n"
            "        speed_loop_pi();\n"
            "    }\n"
            "    // 位置环: 每SPEED_RATIO*POS_RATIO次执行一次\n"
            "    if (++pos_counter >= SPEED_RATIO * POS_RATIO) {\n"
            "        pos_counter = 0;\n"
            "        position_loop_pd();\n"
            "    }\n"
            "}\n"
        ),
        "design_notes": (
            "1. 速度环降采样比 %d:1, 位置环再降 %d:1\n" % (speed_ratio, pos_ratio) +
            "2. 速度估算需在速度环周期内做滑动平均, 减少微分噪声\n"
            "3. 位置环输出作为速度环参考, 注意单位转换(rad/s vs rpm)\n"
            "4. 若CPU负载>80%%, 考虑: a)降低PWM频率 b)优化代码 c)用DMA搬运ADC"
        )
    }

    return result


# ============================================================
# 4. 稳定性裕度分析 (Stability Margins)
# ============================================================


def calculate_antiwindup(loop_type, Kp, Ki, output_limit, Ts, method="all"):
    """
    抗积分饱和策略：Clamping / Back-calculation / Tracking
    """
    results = {"loop_type": loop_type, "Kp": Kp, "Ki": Ki, "output_limit": output_limit}
    methods_list = ["clamping", "backcalc", "trackback"] if method == "all" else [method]
    results["methods"] = {}

    for m in methods_list:
        info = {"method_name": m}

        if m == "clamping":
            info["description"] = (
                "条件积分法：输出饱和且误差方向一致时停止积分。\n"
                "优点：实现简单，计算量小。缺点：退出饱和有延迟。"
            )
            info["c_code"] = (
                "// Anti-windup: Clamping (条件积分)\n"
                "typedef struct {\n"
                "    float Kp, Ki;\n"
                "    float integral;\n"
                "    float out_min, out_max;\n"
                "} PI_Clamp_t;\n"
                "\n"
                "float PI_Clamp_Update(PI_Clamp_t *pi, float error, float Ts) {\n"
                "    float u_unsat = pi->Kp * error + pi->integral;\n"
                "    float u_sat = u_unsat;\n"
                "    if (u_sat > pi->out_max) u_sat = pi->out_max;\n"
                "    if (u_sat < pi->out_min) u_sat = pi->out_min;\n"
                "    // 仅在未饱和或误差有助于退出饱和时积分\n"
                "    int saturating = (u_unsat > pi->out_max) || (u_unsat < pi->out_min);\n"
                "    int exiting = (u_unsat > pi->out_max && error < 0) ||\n"
                "                  (u_unsat < pi->out_min && error > 0);\n"
                "    if (!saturating || exiting) {\n"
                "        pi->integral += pi->Ki * error * Ts;\n"
                "    }\n"
                "    return u_sat;\n"
                "}\n"
            )

        elif m == "backcalc":
            Kt_aw = Ki / Kp if Kp > 0 else 0.1
            Kt_aw = round(Kt_aw, 6)
            info["description"] = (
                "反算法：饱和差值乘以抗饱和增益Kt_aw反馈到积分器。\n"
                "修正项: Kt_aw * (u_sat - u_unsat) * Ts\n"
                "优点：退出平滑。缺点：需调Kt_aw。"
            )
            info["parameters"] = {"Kt_aw": Kt_aw, "Kt_aw_formula": "Kt_aw = Ki/Kp"}
            info["c_code"] = (
                "// Anti-windup: Back-calculation (反算法)\n"
                "typedef struct {\n"
                "    float Kp, Ki, Kt_aw;\n"
                "    float integral;\n"
                "    float out_min, out_max;\n"
                "} PI_BackCalc_t;\n"
                "\n"
                "float PI_BackCalc_Update(PI_BackCalc_t *pi, float error, float Ts) {\n"
                "    float u_unsat = pi->Kp * error + pi->integral;\n"
                "    float u_sat = u_unsat;\n"
                "    if (u_sat > pi->out_max) u_sat = pi->out_max;\n"
                "    if (u_sat < pi->out_min) u_sat = pi->out_min;\n"
                "    float aw = pi->Kt_aw * (u_sat - u_unsat);\n"
                "    pi->integral += pi->Ki * error * Ts + aw * Ts;\n"
                "    return u_sat;\n"
                "}\n"
            )

        elif m == "trackback":
            tau_t = Ts * 10
            Kt_track = 1.0 / tau_t if tau_t > 0 else 100
            Kt_track = round(Kt_track, 6)
            info["description"] = (
                "跟踪法：带跟踪时间常数tau_t的反算法。\n"
                "修正项: (1/tau_t) * (u_sat - u_unsat) * Ts\n"
                "优点：跟踪速度可调。缺点：需调tau_t。"
            )
            info["parameters"] = {
                "tau_t_s": round(tau_t, 8),
                "Kt_track": Kt_track,
                "tau_t_formula": "tau_t = 10 * Ts"
            }
            info["c_code"] = (
                "// Anti-windup: Tracking (跟踪法)\n"
                "typedef struct {\n"
                "    float Kp, Ki, Kt_track;\n"
                "    float integral;\n"
                "    float out_min, out_max;\n"
                "} PI_Track_t;\n"
                "\n"
                "float PI_Track_Update(PI_Track_t *pi, float error, float Ts) {\n"
                "    float u_unsat = pi->Kp * error + pi->integral;\n"
                "    float u_sat = u_unsat;\n"
                "    if (u_sat > pi->out_max) u_sat = pi->out_max;\n"
                "    if (u_sat < pi->out_min) u_sat = pi->out_min;\n"
                "    pi->integral += pi->Ki * error * Ts +\n"
                "                     pi->Kt_track * (u_sat - u_unsat) * Ts;\n"
                "    return u_sat;\n"
                "}\n"
            )

        info["implementation_notes"] = (
            "适用环路: %s\n采样周期: %.1f us\n限幅: [%.4f, %.4f]\n"
            "建议: 量产代码可clamping+backcalc组合使用" % (loop_type, Ts*1e6, -output_limit, output_limit)
        )
        results["methods"][m] = info

    return results


# ============================================================
# 2. 死区补偿 (Dead-time Compensation)
# ============================================================


def discretize_params_advanced(Kp, Ki, Kd, Ts, method="forward"):
    """
    三种离散化方法对比: 前向欧拉/后向欧拉/Tustin(双线性)
    """
    if Ts is None or Ts <= 0:
        raise ValueError("采样周期Ts必须为正数（不能为0或负），否则离散化无意义")
    methods = {
        "forward": {
            "name": "前向欧拉 (Forward Euler)",
            "Ki_d": Ki * Ts,
            "Kd_d": Kd / Ts if Kd != 0 else 0,
            "integral_code": "integral += Ki_d * error;",
            "stability": "条件稳定, 可能产生不稳定零点",
        },
        "backward": {
            "name": "后向欧拉 (Backward Euler)",
            "Ki_d": Ki * Ts,
            "Kd_d": Kd / Ts if Kd != 0 else 0,
            "integral_code": "integral += Ki_d * error;  // 误差用当前步(实现差异在采样时序)",
            "stability": "无条件稳定",
        },
        "tustin": {
            "name": "Tustin双线性 (Bilinear/Tustin)",
            "Ki_d": Ki * Ts / 2,
            "Kd_d": 2 * Kd / Ts if Kd != 0 else 0,
            "integral_code": "integral += Ki_d * (error + prev_error);",
            "stability": "精度最高, 保持频率响应形状",
        },
    }

    if method == "all":
        output = {}
        for key, info in methods.items():
            output[key] = {
                "name": info["name"],
                "Kp_digital": Kp,
                "Ki_digital": round(info["Ki_d"], 10),
                "Kd_digital": round(info["Kd_d"], 10),
                "integral_update_code": info["integral_code"],
                "stability": info["stability"],
            }
        return {
            "method": "多种离散化方法对比 (Discretization Comparison)",
            "comparison": output,
            "Ts": Ts,
            "original_params": {"Kp": Kp, "Ki": Ki, "Kd": Kd},
            "recommendation": "工程实践推荐Tustin法(精度最高), 资源受限时用前向欧拉",
        }
    else:
        info = methods.get(method, methods["forward"])
        return {
            "method": info["name"],
            "Kp_digital": Kp,
            "Ki_digital": round(info["Ki_d"], 10),
            "Kd_digital": round(info["Kd_d"], 10),
            "integral_update_code": info["integral_code"],
            "stability": info["stability"],
            "Ts": Ts,
            "original_params": {"Kp": Kp, "Ki": Ki, "Kd": Kd},
        }


# ============================================================
# v4 新增功能: 弱磁控制参数计算
# ============================================================
