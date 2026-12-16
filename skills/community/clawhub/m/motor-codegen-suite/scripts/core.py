#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 motor-pid-tuner 拆出的独立能力模块。纯标准库，函数自包含。
来源: motor-pid-tuner v1.3.0（2026-12-09 拆分），函数原样保留。"""
import json
import math
import sys

__version__ = "1.0.0"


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


def generate_c_code(loop_type, Kp, Ki, Kd=0, Ts=50e-6, output_limit=None, platform="stm32"):
    """
    生成PID/PI控制器的C代码
    
    参数:
        loop_type: "current" / "speed" / "position"
        Kp, Ki, Kd: 控制器参数（数字域）
        Ts: 采样周期
        output_limit: 输出限幅
        platform: "stm32" / "generic"
    """
    # 离散化
    Ki_d = Ki * Ts
    Kd_d = Kd / Ts if Kd != 0 else 0
    
    if output_limit is None:
        if loop_type == "current":
            output_limit = 12.0  # V，假设12V母线
        elif loop_type == "speed":
            output_limit = 10.0  # A，假设10A最大电流
        else:
            output_limit = 100.0  # RPM或rad/s
    
    loop_name = {"current": "Current", "speed": "Speed", "position": "Position"}[loop_type]
    
    has_d = Kd != 0
    controller_type_str = "PI+D" if has_d else "PI"
    kd_comment = f", Kd={Kd:.6f}" if has_d else ""
    
    # Pre-build derivative code block
    if has_d:
        derivative_code = """
    /* Derivative term (on measurement to avoid setpoint kick) */
    float derivative = -(feedback - pi->prev_fb);
    output += pi->Kd * derivative;
    pi->prev_fb = feedback;"""
        prev_fb_decl = "    float prev_fb;       /* Previous feedback for derivative */\n"
    else:
        derivative_code = ""
        prev_fb_decl = ""
    
    code = f"""/*=============================================
 * {loop_name} Loop {controller_type_str} Controller
 * Auto-generated by Motor PID Tuner
 * Kp={Kp:.6f}, Ki={Ki:.6f}{kd_comment}
 * Ts={Ts*1e6:.0f}us, Output limit=+/-{output_limit}
 *=============================================*/

typedef struct {{
    float Kp;           /* Proportional gain */
    float Ki;           /* Integral gain (discretized) */
    float Kd;           /* Derivative gain (discretized) */
    float integral;     /* Integral accumulator */
{prev_fb_decl}    float output_max;   /* Output upper limit */
    float output_min;   /* Output lower limit */
}} {loop_name}PI_t;

/* Initialize {loop_name} loop controller */
void {loop_name}_PI_Init({loop_name}PI_t *pi) {{
    pi->Kp = {Kp:.6f}f;
    pi->Ki = {Ki_d:.8f}f;
    pi->Kd = {Kd_d:.8f}f;
    pi->integral = 0.0f;
    pi->output_max = {output_limit}f;
    pi->output_min = -{output_limit}f;
}}

/* {loop_name} loop {controller_type_str} update - call at control rate */
float {loop_name}_PI_Update({loop_name}PI_t *pi, float setpoint, float feedback) {{
    float error = setpoint - feedback;
    
    /* Proportional term */
    float output = pi->Kp * error;
    
    /* Integral term with anti-windup (clamping) */
    float integral_new = pi->integral + pi->Ki * error;
    float output_test = output + integral_new;
    
    /* Anti-windup: only integrate if not saturated */
    if (output_test > pi->output_max) {{
        if (error < 0) {{
            pi->integral = integral_new;
        }}
        output = pi->output_max;
    }} else if (output_test < pi->output_min) {{
        if (error > 0) {{
            pi->integral = integral_new;
        }}
        output = pi->output_min;
    }} else {{
        pi->integral = integral_new;
        output = output_test;
    }}
{derivative_code}
    return output;
}}
"""
    return code


# ============================================================
# 完整代码模板生成
# ============================================================


def generate_full_code(current_result, speed_result, position_result=None,
                       ff_result=None, q_result=None, Ts=50e-6, vbus=24.0):
    """
    生成完整的电机控制器C代码(.h + .c)

    包含:
    - 电流环PI(含前馈补偿接口)
    - 速度环PI
    - 位置环PD(可选)
    - 抗积分饱和(clamping)
    - 初始化函数
    - FOC控制主函数模板
    """
    curr_kp = current_result["Kp"]
    curr_ki = current_result["Ki"]
    spd_kp = speed_result["Kp"]
    spd_ki = speed_result["Ki"]

    has_pos = position_result is not None
    has_ff = ff_result is not None
    has_q = q_result is not None

    pos_kp = position_result["Kp"] if has_pos else 0
    pos_kd = position_result["Kd"] if has_pos else 0

    # 离散化
    curr_ki_d = curr_ki * Ts
    spd_ki_d = spd_ki * Ts
    pos_kd_d = pos_kd / Ts if has_pos and pos_kd != 0 else 0

    Vmax = vbus / math.sqrt(3)

    # --- 构建 .h 文件 ---
    h_lines = []
    h_lines.append("/*=============================================")
    h_lines.append(" * motor_controller.h")
    h_lines.append(" * Auto-generated by Motor PID Tuner")
    h_lines.append(" *")
    h_lines.append(" * Current loop: Kp=%.6f, Ki=%.6f (Ts=%dus)" % (curr_kp, curr_ki, Ts * 1e6))
    h_lines.append(" * Speed loop:   Kp=%.6f, Ki=%.6f" % (spd_kp, spd_ki))
    if has_pos:
        h_lines.append(" * Position loop: Kp=%.6f, Kd=%.6f" % (pos_kp, pos_kd))
    h_lines.append(" * Vbus=%.1fV, Vmax=%.4fV" % (vbus, Vmax))
    h_lines.append(" *=============================================*/")
    h_lines.append("#ifndef MOTOR_CONTROLLER_H")
    h_lines.append("#define MOTOR_CONTROLLER_H")
    h_lines.append("")
    h_lines.append("#include <stdint.h>")
    h_lines.append("")

    # 前馈宏定义
    if has_ff:
        h_lines.append("/* Feedforward parameters */")
        h_lines.append("#define FF_LS              (%.6ef)" % ff_result["cross_coupling"]["K_cross_d"])
        h_lines.append("#define FF_PSI_F           (%.6ef)" % ff_result["back_emf"]["K_emf"])
        h_lines.append("#define POLE_PAIRS         (%d)" % ff_result["pole_pairs"])
        h_lines.append("")

    # Q格式宏定义
    if has_q:
        q = q_result["q_format"]
        h_lines.append("/* Q-format parameters (for fixed-point implementation) */")
        h_lines.append("#define CURRENT_KP_RAW     (%d)" % q["Kp_raw"])
        h_lines.append("#define CURRENT_KI_RAW     (%d)" % q["Ki_raw"])
        h_lines.append("#define CURRENT_KPDIV      (%d)" % q["KpDIV"])
        h_lines.append("#define CURRENT_KIDIV      (%d)" % q["KiDIV"])
        h_lines.append("#define CURRENT_KPDIV_LOG  (%d)" % q["KpDIV_LOG"])
        h_lines.append("#define CURRENT_KIDIV_LOG  (%d)" % q["KiDIV_LOG"])
        h_lines.append("")

    # 结构体定义
    h_lines.append("/* PI Controller Structure */")
    h_lines.append("typedef struct {")
    h_lines.append("    float Kp;")
    h_lines.append("    float Ki;          /* Discretized: Ki * Ts */")
    h_lines.append("    float Kd;          /* Discretized: Kd / Ts */")
    h_lines.append("    float integral;")
    h_lines.append("    float prev_feedback;")
    h_lines.append("    float output_max;")
    h_lines.append("    float output_min;")
    h_lines.append("} PI_Controller_t;")
    h_lines.append("")
    h_lines.append("/* Motor Controller Structure */")
    h_lines.append("typedef struct {")
    h_lines.append("    PI_Controller_t current_d;")
    h_lines.append("    PI_Controller_t current_q;")
    h_lines.append("    PI_Controller_t speed;")
    if has_pos:
        h_lines.append("    PI_Controller_t position;")
    h_lines.append("    float vbus;")
    h_lines.append("    float Ts;")
    h_lines.append("} MotorController_t;")
    h_lines.append("")

    # 函数声明
    h_lines.append("void MotorController_Init(MotorController_t *mc);")
    h_lines.append("")
    if has_ff:
        h_lines.append("/* Current loop: returns Vd, Vq (with feedforward) */")
        h_lines.append("void CurrentLoop_Update(MotorController_t *mc,")
        h_lines.append("                         float id_ref, float iq_ref,")
        h_lines.append("                         float id_meas, float iq_meas,")
        h_lines.append("                         float omega_e,")
        h_lines.append("                         float *vd_out, float *vq_out);")
    else:
        h_lines.append("/* Current loop: returns Vd, Vq */")
        h_lines.append("void CurrentLoop_Update(MotorController_t *mc,")
        h_lines.append("                         float id_ref, float iq_ref,")
        h_lines.append("                         float id_meas, float iq_meas,")
        h_lines.append("                         float *vd_out, float *vq_out);")
    h_lines.append("")
    h_lines.append("/* Speed loop: returns Iq reference */")
    h_lines.append("float SpeedLoop_Update(MotorController_t *mc, float speed_ref, float speed_meas);")
    h_lines.append("")
    if has_pos:
        h_lines.append("/* Position loop: returns speed reference */")
        h_lines.append("float PositionLoop_Update(MotorController_t *mc, float pos_ref, float pos_meas);")
        h_lines.append("")
    h_lines.append("#endif /* MOTOR_CONTROLLER_H */")

    header = "\n".join(h_lines)

    # --- 构建 .c 文件 ---
    c_lines = []
    c_lines.append("/*=============================================")
    c_lines.append(" * motor_controller.c")
    c_lines.append(" * Auto-generated by Motor PID Tuner")
    c_lines.append(" *=============================================*/")
    c_lines.append('#include "motor_controller.h"')
    c_lines.append("")

    # 初始化函数
    c_lines.append("/* Initialize all controllers */")
    c_lines.append("void MotorController_Init(MotorController_t *mc) {")
    c_lines.append("    /* Current loop (d-axis) */")
    c_lines.append("    mc->current_d.Kp = %.6ff;" % curr_kp)
    c_lines.append("    mc->current_d.Ki = %.8ff;" % curr_ki_d)
    c_lines.append("    mc->current_d.Kd = 0.0f;")
    c_lines.append("    mc->current_d.integral = 0.0f;")
    c_lines.append("    mc->current_d.prev_feedback = 0.0f;")
    c_lines.append("    mc->current_d.output_max = %.4ff;" % Vmax)
    c_lines.append("    mc->current_d.output_min = -%.4ff;" % Vmax)
    c_lines.append("    ")
    c_lines.append("    /* Current loop (q-axis) - same params as d-axis */")
    c_lines.append("    mc->current_q = mc->current_d;")
    c_lines.append("    ")
    c_lines.append("    /* Speed loop */")
    c_lines.append("    mc->speed.Kp = %.6ff;" % spd_kp)
    c_lines.append("    mc->speed.Ki = %.8ff;" % spd_ki_d)
    c_lines.append("    mc->speed.Kd = 0.0f;")
    c_lines.append("    mc->speed.integral = 0.0f;")
    c_lines.append("    mc->speed.prev_feedback = 0.0f;")
    c_lines.append("    mc->speed.output_max = 10.0f;   /* Max current (A) */")
    c_lines.append("    mc->speed.output_min = -10.0f;")
    if has_pos:
        c_lines.append("    ")
        c_lines.append("    /* Position loop (PD) */")
        c_lines.append("    mc->position.Kp = %.6ff;" % pos_kp)
        c_lines.append("    mc->position.Ki = 0.0f;")
        c_lines.append("    mc->position.Kd = %.8ff;" % pos_kd_d)
        c_lines.append("    mc->position.integral = 0.0f;")
        c_lines.append("    mc->position.prev_feedback = 0.0f;")
        c_lines.append("    mc->position.output_max = 500.0f;  /* Max speed (rad/s) */")
        c_lines.append("    mc->position.output_min = -500.0f;")
    c_lines.append("    ")
    c_lines.append("    mc->vbus = %.1ff;" % vbus)
    c_lines.append("    mc->Ts = %ff;" % Ts)
    c_lines.append("}")
    c_lines.append("")

    # 前馈函数
    if has_ff:
        c_lines.append("/* Feedforward: cross-coupling + back-EMF compensation */")
        c_lines.append("static void feedforward_update(float omega_e,")
        c_lines.append("                                float id_meas, float iq_meas,")
        c_lines.append("                                float *vd_ff, float *vq_ff) {")
        c_lines.append("    /* d-axis cross-coupling: Vd_ff = -omega_e * Ls * Iq */")
        c_lines.append("    *vd_ff = -omega_e * FF_LS * iq_meas;")
        c_lines.append("    ")
        c_lines.append("    /* q-axis cross-coupling + back-EMF */")
        c_lines.append("    *vq_ff = omega_e * FF_LS * id_meas + omega_e * FF_PSI_F;")
        c_lines.append("}")
        c_lines.append("")

    # PI更新函数(内部)
    c_lines.append("/* PI update with anti-windup (clamping) */")
    c_lines.append("static float pi_update(PI_Controller_t *pi, float setpoint, float feedback) {")
    c_lines.append("    float error = setpoint - feedback;")
    c_lines.append("    float output = pi->Kp * error;")
    c_lines.append("    float integral_new = pi->integral + pi->Ki * error;")
    c_lines.append("    float output_test = output + integral_new;")
    c_lines.append("    ")
    c_lines.append("    if (output_test > pi->output_max) {")
    c_lines.append("        if (error < 0) pi->integral = integral_new;")
    c_lines.append("        output = pi->output_max;")
    c_lines.append("    } else if (output_test < pi->output_min) {")
    c_lines.append("        if (error > 0) pi->integral = integral_new;")
    c_lines.append("        output = pi->output_min;")
    c_lines.append("    } else {")
    c_lines.append("        pi->integral = integral_new;")
    c_lines.append("        output = output_test;")
    c_lines.append("    }")
    c_lines.append("    ")
    c_lines.append("    return output;")
    c_lines.append("}")
    c_lines.append("")

    # 电流环更新函数
    if has_ff:
        c_lines.append("/* Current loop update (both d and q axes, with feedforward) */")
        c_lines.append("void CurrentLoop_Update(MotorController_t *mc,")
        c_lines.append("                         float id_ref, float iq_ref,")
        c_lines.append("                         float id_meas, float iq_meas,")
        c_lines.append("                         float omega_e,")
        c_lines.append("                         float *vd_out, float *vq_out) {")
        c_lines.append("    float vd = pi_update(&mc->current_d, id_ref, id_meas);")
        c_lines.append("    float vq = pi_update(&mc->current_q, iq_ref, iq_meas);")
        c_lines.append("    ")
        c_lines.append("    /* Feedforward compensation */")
        c_lines.append("    float vd_ff = 0.0f, vq_ff = 0.0f;")
        c_lines.append("    feedforward_update(omega_e, id_meas, iq_meas, &vd_ff, &vq_ff);")
        c_lines.append("    vd += vd_ff;")
        c_lines.append("    vq += vq_ff;")
        c_lines.append("    ")
        c_lines.append("    *vd_out = vd;")
        c_lines.append("    *vq_out = vq;")
        c_lines.append("}")
    else:
        c_lines.append("/* Current loop update (both d and q axes) */")
        c_lines.append("void CurrentLoop_Update(MotorController_t *mc,")
        c_lines.append("                         float id_ref, float iq_ref,")
        c_lines.append("                         float id_meas, float iq_meas,")
        c_lines.append("                         float *vd_out, float *vq_out) {")
        c_lines.append("    *vd_out = pi_update(&mc->current_d, id_ref, id_meas);")
        c_lines.append("    *vq_out = pi_update(&mc->current_q, iq_ref, iq_meas);")
        c_lines.append("}")
    c_lines.append("")

    # 速度环更新函数
    c_lines.append("/* Speed loop update (output = Iq reference) */")
    c_lines.append("float SpeedLoop_Update(MotorController_t *mc, float speed_ref, float speed_meas) {")
    c_lines.append("    return pi_update(&mc->speed, speed_ref, speed_meas);")
    c_lines.append("}")
    c_lines.append("")

    # 位置环更新函数
    if has_pos:
        c_lines.append("/* Position loop update (PD controller, output = speed reference) */")
        c_lines.append("float PositionLoop_Update(MotorController_t *mc, float pos_ref, float pos_meas) {")
        c_lines.append("    float error = pos_ref - pos_meas;")
        c_lines.append("    float output = mc->position.Kp * error;")
        c_lines.append("    /* Derivative on measurement to avoid setpoint kick */")
        c_lines.append("    float derivative = -(pos_meas - mc->position.prev_feedback);")
        c_lines.append("    output += mc->position.Kd * derivative;")
        c_lines.append("    mc->position.prev_feedback = pos_meas;")
        c_lines.append("    /* Clamp */")
        c_lines.append("    if (output > mc->position.output_max) output = mc->position.output_max;")
        c_lines.append("    if (output < mc->position.output_min) output = mc->position.output_min;")
        c_lines.append("    return output;")
        c_lines.append("}")
        c_lines.append("")

    # FOC中断服务函数模板
    c_lines.append("/*=============================================")
    c_lines.append(" * FOC Control ISR Template")
    c_lines.append(" * Call this function at PWM frequency")
    c_lines.append(" * (e.g., in TIM1 UP interrupt for STM32)")
    c_lines.append(" *=============================================*/")
    c_lines.append("/*")
    c_lines.append("void FOC_ISR_Template(MotorController_t *mc) {")
    c_lines.append("    // 1. Read ADC (phase currents)")
    c_lines.append("    float i_a = (float)ADC1->DR * ADC_TO_AMP;")
    c_lines.append("    float i_b = (float)ADC2->DR * ADC_TO_AMP;")
    c_lines.append("    float i_c = -i_a - i_b; // Kirchhoff")
    c_lines.append("    ")
    c_lines.append("    // 2. Clarke transform: abc -> alpha-beta")
    c_lines.append("    float i_alpha = i_a;")
    c_lines.append("    float i_beta = (2*i_b + i_a) * 0.57735026919f; // 1/sqrt(3)")
    c_lines.append("    ")
    c_lines.append("    // 3. Park transform: alpha-beta -> d-q")
    c_lines.append("    //    Requires rotor angle from encoder/observer")
    c_lines.append("    float sin_val = sinf(angle);")
    c_lines.append("    float cos_val = cosf(angle);")
    c_lines.append("    float id_meas = i_alpha * cos_val + i_beta * sin_val;")
    c_lines.append("    float iq_meas = -i_alpha * sin_val + i_beta * cos_val;")
    c_lines.append("    ")
    c_lines.append("    // 4. Speed/Position loop (outer loops, lower rate)")
    c_lines.append("    //    Run speed loop at 1/N of current loop rate")
    c_lines.append("    if (++speed_loop_counter >= SPEED_LOOP_DIV) {")
    c_lines.append("        speed_loop_counter = 0;")
    c_lines.append("        iq_ref = SpeedLoop_Update(mc, speed_ref, speed_meas);")
    c_lines.append("        id_ref = 0.0f; // Id=0 control for SPMSM")
    c_lines.append("    }")
    c_lines.append("    ")
    c_lines.append("    // 5. Current loop (inner loop, every ISR)")
    if has_ff:
        c_lines.append("    float omega_e = pole_pairs * speed_meas;")
        c_lines.append("    float vd_out, vq_out;")
        c_lines.append("    CurrentLoop_Update(mc, id_ref, iq_ref, id_meas, iq_meas,")
        c_lines.append("                       omega_e, &vd_out, &vq_out);")
    else:
        c_lines.append("    float vd_out, vq_out;")
        c_lines.append("    CurrentLoop_Update(mc, id_ref, iq_ref, id_meas, iq_meas,")
        c_lines.append("                       &vd_out, &vq_out);")
    c_lines.append("    ")
    c_lines.append("    // 6. Inverse Park: d-q -> alpha-beta")
    c_lines.append("    float valpha = vd_out * cos_val - vq_out * sin_val;")
    c_lines.append("    float vbeta  = vd_out * sin_val + vq_out * cos_val;")
    c_lines.append("    ")
    c_lines.append("    // 7. SVPWM: alpha-beta -> duty cycles")
    c_lines.append("    //    (Insert your SVPWM implementation here)")
    c_lines.append("    ")
    c_lines.append("    // 8. Write PWM compare registers")
    c_lines.append("    // TIM1->CCR1 = duty_a;")
    c_lines.append("    // TIM1->CCR2 = duty_b;")
    c_lines.append("    // TIM1->CCR3 = duty_c;")
    c_lines.append("}")
    c_lines.append("*/")

    source = "\n".join(c_lines)

    return {"header": header, "source": source}



# ============================================================
# v5 (1.3.0) 新增: 真机阶跃响应分析（纯标准库，不依赖 pandas/numpy）
# 数据入口参考阿里云 motor-pid-tuner，但判据与四态口径沿用本工具
# ============================================================


def export_matlab(params, loop_type):
    """
    生成MATLAB .m文件代码
    """
    Kp = params["Kp"]
    Ki = params["Ki"]
    Kd = params.get("Kd", 0)

    if loop_type == "current":
        Rs = params.get("Rs", 0.5)
        Ls = params.get("Ls", 2e-3)
        code = (
            "%% Motor Current Loop Analysis\n"
            "%% Auto-generated by Motor PID Tuner\n\n"
            "Rs = %.6f;  %% Stator resistance (Ohm)\n"
            "Ls = %.6e;  %% Stator inductance (H)\n"
            "Kp = %.6f;  %% Proportional gain\n"
            "Ki = %.6f;  %% Integral gain\n\n"
            "%% Plant: Gp = 1/(Ls*s + Rs)\n"
            "Gp = tf(1, [Ls, Rs]);\n\n"
            "%% Controller: Gc = Kp + Ki/s = (Kp*s + Ki)/s\n"
            "Gc = tf([Kp, Ki], [1, 0]);\n\n"
            "%% Closed-loop: Gcl = Gc*Gp / (1 + Gc*Gp)\n"
            "Gcl = feedback(Gc * Gp, 1);\n\n"
            "%% Step response\n"
            "figure;\n"
            "step(Gcl);\n"
            "title('Current Loop Step Response');\n"
            "xlabel('Time (s)');\n"
            "ylabel('Current (A)');\n"
            "grid on;\n\n"
            "%% Bode plot\n"
            "figure;\n"
            "bode(Gcl);\n"
            "title('Current Loop Bode Plot');\n"
            "grid on;\n\n"
            "%% Stability margins\n"
            "[Gm, Pm, Wcg, Wcp] = margin(Gcl);\n"
            "fprintf('Gain Margin: %%.2f dB at %%.2f rad/s\\n', 20*log10(Gm), Wcg);\n"
            "fprintf('Phase Margin: %%.2f deg at %%.2f rad/s\\n', Pm, Wcp);\n"
        ) % (Rs, Ls, Kp, Ki)

    elif loop_type == "speed":
        J = params.get("J", 1e-5)
        B = params.get("B", 0)
        Kt = params.get("Kt", 0.01)
        code = (
            "%% Motor Speed Loop Analysis\n"
            "%% Auto-generated by Motor PID Tuner\n\n"
            "J = %.6e;   %% Inertia (kg.m^2)\n"
            "B = %.6f;   %% Friction (N.m.s/rad)\n"
            "Kt = %.6f;  %% Torque constant (N.m/A)\n"
            "Kp = %.6f;  %% Proportional gain\n"
            "Ki = %.6f;  %% Integral gain\n\n"
            "%% Plant: Gp = Kt/(J*s + B)\n"
            "Gp = tf(Kt, [J, B]);\n\n"
            "%% Controller: Gc = (Kp*s + Ki)/s\n"
            "Gc = tf([Kp, Ki], [1, 0]);\n\n"
            "%% Closed-loop\n"
            "Gcl = feedback(Gc * Gp, 1);\n\n"
            "%% Step response\n"
            "figure;\n"
            "step(Gcl);\n"
            "title('Speed Loop Step Response');\n"
            "xlabel('Time (s)');\n"
            "ylabel('Speed (rad/s)');\n"
            "grid on;\n\n"
            "%% Bode plot\n"
            "figure;\n"
            "bode(Gcl);\n"
            "title('Speed Loop Bode Plot');\n"
            "grid on;\n\n"
            "[Gm, Pm, Wcg, Wcp] = margin(Gcl);\n"
            "fprintf('Gain Margin: %%.2f dB at %%.2f rad/s\\n', 20*log10(Gm), Wcg);\n"
            "fprintf('Phase Margin: %%.2f deg at %%.2f rad/s\\n', Pm, Wcp);\n"
        ) % (J, B, Kt, Kp, Ki)

    else:
        code = (
            "%% Motor Position Loop Analysis\n"
            "%% Auto-generated by Motor PID Tuner\n\n"
            "Kp = %.6f;  %% Proportional gain\n"
            "Kd = %.6f;  %% Derivative gain\n\n"
            "%% Plant: integrator 1/s (cascaded with speed loop)\n"
            "Gp = tf(1, [1, 0]);\n\n"
            "%% Controller: PD = Kp + Kd*s\n"
            "Gc = tf([Kd, Kp], 1);\n\n"
            "%% Closed-loop\n"
            "Gcl = feedback(Gc * Gp, 1);\n\n"
            "%% Step response\n"
            "figure;\n"
            "step(Gcl);\n"
            "title('Position Loop Step Response');\n"
            "xlabel('Time (s)');\n"
            "ylabel('Position (rad)');\n"
            "grid on;\n\n"
            "%% Bode plot\n"
            "figure;\n"
            "bode(Gcl);\n"
            "title('Position Loop Bode Plot');\n"
            "grid on;\n"
        ) % (Kp, Kd)

    return {
        "loop_type": loop_type,
        "format": "matlab",
        "code": code,
        "method": "MATLAB格式导出 (MATLAB Export)",
    }


# ============================================================
# v4 新增功能: 完整SVPWM代码生成
# ============================================================


def generate_svpwm_code(vbus, deadtime_ns=500):
    """
    生成完整七段式SVPWM C代码
    """
    Vmax = vbus / math.sqrt(3)
    deadtime_s = deadtime_ns * 1e-9

    code = (
        "/*=============================================\n"
        " * Seven-Segment SVPWM Generator\n"
        " * Auto-generated by Motor PID Tuner\n"
        " * Vbus=%.1fV, Vmax=%.4fV, Deadtime=%dns\n"
        " *=============================================*/\n"
        "\n"
        "#include <math.h>\n"
        "\n"
        "#define SVPWM_VBUS          (%.1ff)\n"
        "#define SVPWM_VMAX          (%.6ff)   /* Vbus/sqrt(3) */\n"
        "#define SVPWM_DEADTIME_NS   (%d)\n"
        "#define SQRT3              (1.7320508075688772f)\n"
        "#define INV_SQRT3          (0.5773502691896258f)\n"
        "\n"
        "/* SVPWM: Valpha, Vbeta -> duty_a, duty_b, duty_c (0.0~1.0) */\n"
        "void svpwm_calc(float valpha, float vbeta, float *duty_a, float *duty_b, float *duty_c) {\n"
        "    /* Step 1: Inverse Clarke to get phase voltages reference */\n"
        "    float va = valpha;\n"
        "    float vb = -0.5f * valpha + 0.5f * SQRT3 * vbeta;\n"
        "    float vc = -0.5f * valpha - 0.5f * SQRT3 * vbeta;\n"
        "\n"
        "    /* Step 2: Sector determination */\n"
        "    int n1 = (vb > 0) ? 1 : 0;\n"
        "    int n2 = (vc > 0) ? 1 : 0;\n"
        "    int n3 = (va > 0) ? 1 : 0;\n"
        "    /* Alternative: use sign of (vb-vc), (vc-va), (va-vb) */\n"
        "    float a = vbeta;\n"
        "    float b = -0.5f * vbeta + 0.5f * SQRT3 * valpha;\n"
        "    float c = -0.5f * vbeta - 0.5f * SQRT3 * valpha;\n"
        "    int na = (a > 0) ? 1 : 0;\n"
        "    int nb = (b > 0) ? 1 : 0;\n"
        "    int nc = (c > 0) ? 1 : 0;\n"
        "    int sector = na + 2*nb + 4*nc;\n"
        "    if (sector == 0) sector = 1;\n"
        "\n"
        "    /* Step 3: T1, T2 calculation */\n"
        "    float x = SQRT3 * vbeta / SVPWM_VMAX;\n"
        "    float y = (1.5f * valpha + 0.5f * SQRT3 * vbeta) / SVPWM_VMAX;\n"
        "    float z = (-1.5f * valpha + 0.5f * SQRT3 * vbeta) / SVPWM_VMAX;\n"
        "    float t1 = 0, t2 = 0;\n"
        "    switch (sector) {\n"
        "        case 1: t1 = -z; t2 =  x; break;  /* Sector 1 */\n"
        "        case 2: t1 =  z; t2 =  y; break;  /* Sector 2 */\n"
        "        case 3: t1 =  x; t2 = -y; break;  /* Sector 3 */\n"
        "        case 4: t1 = -x; t2 =  z; break;  /* Sector 4 */\n"
        "        case 5: t1 = -y; t2 = -z; break;  /* Sector 5 */\n"
        "        case 6: t1 =  y; t2 = -x; break;  /* Sector 6 */\n"
        "        default: t1 = 0; t2 = 0; break;\n"
        "    }\n"
        "    /* Over-modulation clamp */\n"
        "    if (t1 + t2 > 1.0f) {\n"
        "        float k = 1.0f / (t1 + t2);\n"
        "        t1 *= k;\n"
        "        t2 *= k;\n"
        "    }\n"
        "\n"
        "    /* Step 4: Tcm calculation (seven-segment) */\n"
        "    float t0 = 0.5f * (1.0f - t1 - t2);\n"
        "    float tcm_a = 0, tcm_b = 0, tcm_c = 0;\n"
        "    switch (sector) {\n"
        "        case 1: tcm_a = t1 + t2 + t0; tcm_b = t2 + t0;     tcm_c = t0;          break;\n"
        "        case 2: tcm_a = t1 + t0;      tcm_b = t1 + t2 + t0; tcm_c = t0;          break;\n"
        "        case 3: tcm_a = t0;           tcm_b = t1 + t2 + t0; tcm_c = t2 + t0;     break;\n"
        "        case 4: tcm_a = t0;           tcm_b = t1 + t0;      tcm_c = t1 + t2 + t0; break;\n"
        "        case 5: tcm_a = t2 + t0;      tcm_b = t0;           tcm_c = t1 + t2 + t0; break;\n"
        "        case 6: tcm_a = t1 + t2 + t0; tcm_b = t0;           tcm_c = t1 + t0;      break;\n"
        "        default: tcm_a = 0.5f; tcm_b = 0.5f; tcm_c = 0.5f; break;\n"
        "    }\n"
        "\n"
        "    /* Step 5: Duty cycle output (0.0 ~ 1.0) */\n"
        "    *duty_a = tcm_a;\n"
        "    *duty_b = tcm_b;\n"
        "    *duty_c = tcm_c;\n"
        "\n"
        "    /* Step 6: Dead time compensation (optional) */\n"
        "    /* Deadtime = %d ns, applied by hardware timer */\n"
        "    /* For STM32: TIM1->BDTR.DTG = deadtime_ns / (1/fpwm_clk * 2) */\n"
        "}\n"
    ) % (vbus, Vmax, deadtime_ns, vbus, Vmax, deadtime_ns, deadtime_ns)

    return {
        "vbus": vbus,
        "Vmax": round(Vmax, 6),
        "deadtime_ns": deadtime_ns,
        "code": code,
        "method": "七段式SVPWM代码生成 (Seven-Segment SVPWM)",
        "formula": "扇区判断N=sign(A)+2*sign(B)+4*sign(C), T1/T2由x/y/z计算, Tcm七段排列",
    }


# ============================================================
# v4 新增功能: 多平台代码适配
# ============================================================


def stm32_dtg(deadtime_ns, timer_clk_hz=168e6):
    """高级定时器死区寄存器编码（STM32 BDTR.DTG[7:0]，RM0090 三段式）。

      DTG[7:5]=0xx  DT = DTG[7:0]·tDTS              (0 ~ 127 tDTS)
      DTG[7:5]=10x  DT = (64 + DTG[5:0])·2·tDTS     (128 ~ 254 tDTS)
      DTG[7:5]=110  DT = (32 + DTG[4:0])·8·tDTS     (256 ~ 504 tDTS)
      DTG[7:5]=111  DT = (32 + DTG[4:0])·16·tDTS    (512 ~ 1008 tDTS)
    取不小于目标死区的最小可表示值。

    2026-12-09 修复：此前生成代码硬编码 (42 << DTG_Pos) 且注释写 ~500ns。
    42·tDTS 在 168MHz 下只有 250ns——注释与实际差一倍，且 --deadtime 参数完全不生效。
    权威算例（72MHz）：3µs → DTG=0xAC，14µs → DTG=0xFF
    https://m.eeworld.com.cn/ic_article/268/43513.html
    """
    if deadtime_ns < 0 or timer_clk_hz <= 0:
        raise ValueError("deadtime_ns 不可为负、timer_clk_hz 必须为正")
    tdts_ns = 1e9 / timer_clk_hz
    cands = []
    for g in range(128):
        cands.append((g * tdts_ns, g, "0xx"))
    for x in range(64):
        cands.append(((64 + x) * 2 * tdts_ns, 0x80 | x, "10x"))
    for x in range(32):
        cands.append(((32 + x) * 8 * tdts_ns, 0xC0 | x, "110"))
    for x in range(32):
        cands.append(((32 + x) * 16 * tdts_ns, 0xE0 | x, "111"))
    ok = [c for c in cands if c[0] >= deadtime_ns - 1e-9]
    if not ok:
        raise ValueError("死区 %.1f ns 超过 DTG 可表示上限 %.1f ns" % (deadtime_ns, 1008 * tdts_ns))
    actual, dtg, rng = min(ok)
    return {"dtg": dtg, "dtg_hex": "0x%02X" % dtg, "actual_deadtime_ns": round(actual, 3),
            "timer_clk_hz": timer_clk_hz, "tdts_ns": round(tdts_ns, 6), "range": rng}


def generate_platform_code(platform, params):
    """
    多平台硬件初始化代码生成: STM32 / GD32 / C2000
    """
    pwm_freq = params.get("pwm_freq_khz", 20)
    vbus = params.get("vbus", 24)
    imax = params.get("imax", 10)
    deadtime_ns = params.get("deadtime_ns", 500)
    deadtime_info = {}
    c2000_adc = {}

    if platform == "stm32":
        code = (
            "/*=============================================\n"
            " * STM32 FOC Hardware Init (TIM1 + ADC + DMA)\n"
            " * PWM: %d kHz Center-Aligned, Vbus=%.1fV, Imax=%.1fA\n"
            " *=============================================*/\n"
            "\n"
            "/* TIM1 PWM Configuration (Center-aligned mode) */\n"
            "void TIM1_PWM_Init(void) {\n"
            "    /* Enable TIM1 clock */\n"
            "    RCC->APB2ENR |= RCC_APB2ENR_TIM1EN;\n"
            "    \n"
            "    /* Center-aligned mode 1 */\n"
            "    TIM1->CR1 = TIM_CR1_CMS_0;\n"
            "    \n"
            "    /* Set PWM frequency: ARR = fpclk / (2 * pwm_freq) */\n"
            "    /* Assuming 168MHz APB2: ARR = 168e6/(2*%d000) = %d */\n"
            "    TIM1->PSC = 0;\n"
            "    TIM1->ARR = %d;\n"
            "    \n"
            "    /* CH1-3 as PWM output, CH4 for ADC trigger */\n"
            "    TIM1->CCER |= TIM_CCER_CC1E | TIM_CCER_CC2E | TIM_CCER_CC3E;\n"
            "    TIM1->CCMR1 |= TIM_CCMR1_OC1M_1 | TIM_CCMR1_OC1M_2;  /* PWM mode 1 */\n"
            "    TIM1->CCMR1 |= TIM_CCMR1_OC2M_1 | TIM_CCMR1_OC2M_2;\n"
            "    TIM1->CCMR2 |= TIM_CCMR2_OC3M_1 | TIM_CCMR2_OC3M_2;\n"
            "    \n"
            "    /* Dead time: ~%dns at 168MHz */\n"
            "    TIM1->BDTR |= (42 << TIM_BDTR_DTG_Pos);  /* DT = DTG * 2 / 168e6 */\n"
            "    TIM1->BDTR |= TIM_BDTR_MOE;  /* Main output enable */\n"
            "    \n"
            "    TIM1->CR1 |= TIM_CR1_CEN;\n"
            "}\n"
            "\n"
            "/* ADC Injected Channel for Current Sensing */\n"
            "void ADC_CurrentSense_Init(void) {\n"
            "    RCC->APB2ENR |= RCC_APB2ENR_ADC1EN | RCC_APB2ENR_ADC2EN;\n"
            "    \n"
            "    /* Dual mode, injected simultaneous */\n"
            "    ADC->CCR |= ADC_CCR_DUAL_0 | ADC_CCR_DUAL_2;\n"
            "    \n"
            "    /* Trigger from TIM1 TRGO (update event) */\n"
            "    ADC1->CR2 |= ADC_CR2_JEXTSEL_2;  /* TIM1 TRGO */\n"
            "    ADC1->CR2 |= ADC_CR2_JEXTEN_0;   /* Rising edge */\n"
            "    \n"
            "    /* JSQR: 2 injected channels, 12-bit */\n"
            "    /* ADC1: Phase A current (PA0), ADC2: Phase B current (PA1) */\n"
            "    ADC1->JSQR = (1 << 15);  /* 1 conversion, channel 1 */\n"
            "    ADC2->JSQR = (2 << 15);  /* 1 conversion, channel 2 */\n"
            "    \n"
            "    ADC1->CR2 |= ADC_CR2_ADON;\n"
            "    ADC2->CR2 |= ADC_CR2_ADON;\n"
            "}\n"
        ) % (pwm_freq, vbus, imax, pwm_freq, int(168e6 / (2 * pwm_freq * 1000)), int(168e6 / (2 * pwm_freq * 1000)), 500)
        d32 = stm32_dtg(deadtime_ns, params.get("timer_clk_hz") or 168e6)
        code = code.replace("~500ns at 168MHz", "~%dns at 168MHz" % int(round(d32["actual_deadtime_ns"])))
        code = code.replace("(42 << TIM_BDTR_DTG_Pos);  /* DT = DTG * 2 / 168e6 */",
                            "(%d << TIM_BDTR_DTG_Pos);  /* DTG three-range encoding (RM0090): %s */" % (d32["dtg"], d32["range"]))
        deadtime_info["stm32"] = d32

    elif platform == "gd32":
        code = (
            "/*=============================================\n"
            " * GD32 FOC Hardware Init (TIMER0 + ADC)\n"
            " * PWM: %d kHz Center-Aligned, Vbus=%.1fV, Imax=%.1fA\n"
            " * Note: GD32 register names differ from STM32\n"
            " *=============================================*/\n"
            "\n"
            "/* TIMER0 PWM Configuration (equivalent to STM32 TIM1) */\n"
            "void TIMER0_PWM_Init(void) {\n"
            "    rcu_periph_clock_enable(RCU_TIMER0);\n"
            "    \n"
            "    /* Center-aligned mode */\n"
            "    TIMER_CTL0(TIMER0) |= TIMER_CTL0_CAM_0;\n"
            "    \n"
            "    /* ARR = fpclk / (2 * pwm_freq) */\n"
            "    /* Assuming 120MHz APB2: ARR = 120e6/(2*%d000) = %d */\n"
            "    TIMER_PSC(TIMER0) = 0;\n"
            "    TIMER_CAR(TIMER0) = %d;\n"
            "    \n"
            "    /* CH0-2 PWM output */\n"
            "    TIMER_CH0CV(TIMER0) = 0;  /* duty_a */\n"
            "    TIMER_CH1CV(TIMER0) = 0;  /* duty_b */\n"
            "    TIMER_CH2CV(TIMER0) = 0;  /* duty_c */\n"
            "    \n"
            "    /* Dead time config */\n"
            "    TIMER_CCHP(TIMER0) |= (42 << TIMER_CCHP_DTCFG_Pos);\n"
            "    TIMER_CCHP(TIMER0) |= TIMER_CCHP_POEN;\n"
            "    \n"
            "    TIMER_CTL0(TIMER0) |= TIMER_CTL0_CEN;\n"
            "}\n"
            "\n"
            "/* ADC Regular Group for Current Sensing */\n"
            "void ADC_CurrentSense_Init(void) {\n"
            "    rcu_periph_clock_enable(RCU_ADC0);\n"
            "    \n"
            "    /* ADC triggered by TIMER0 */\n"
            "    adc_external_trigger_source_config(ADC0, ADC_REGULAR_CHANNEL,\n"
            "                                        ADC0_1_EXTTRIG_T0_CH0);\n"
            "    \n"
            "    /* Rule group: 2 channels for phase currents */\n"
            "    adc_regular_channel_config(ADC0, 0, ADC_CHANNEL_0, ADC_SAMPLETIME_15);\n"
            "    adc_regular_channel_config(ADC0, 1, ADC_CHANNEL_1, ADC_SAMPLETIME_15);\n"
            "    \n"
            "    adc_enable(ADC0);\n"
            "}\n"
        ) % (pwm_freq, vbus, imax, pwm_freq, int(120e6 / (2 * pwm_freq * 1000)), int(120e6 / (2 * pwm_freq * 1000)))
        # GD32 TIMERx_CCHP.DTCFG 与 STM32 DTG 位段同构；此处按同构假设编码，上机前须对照 GD32 用户手册核对
        dgd = stm32_dtg(deadtime_ns, params.get("timer_clk_hz") or 120e6)
        code = code.replace("(42 << TIMER_CCHP_DTCFG_Pos);",
                            "(%d << TIMER_CCHP_DTCFG_Pos);  /* DTCFG encoded as %s, UNVERIFIED on silicon */" % (dgd["dtg"], dgd["range"]))
        dgd = dict(dgd)
        dgd["status"] = "UNVERIFIED"
        dgd["note"] = "GD32 DTCFG 按 STM32 DTG 同构假设编码，须对照 GD32 用户手册核对"
        deadtime_info["gd32"] = dgd

    elif platform == "c2000":
        # C2000 电流采样触发点：zero = TBCTR=0（下管导通中点，双电阻默认）；prd = TBCTR=TBPRD（上管）
        adc_trigger = params.get("c2000_adc_trigger", "zero")
        if adc_trigger not in ("zero", "prd"):
            raise ValueError("c2000_adc_trigger 只接受 zero / prd，收到: %r" % (adc_trigger,))
        code = (
            "/*=============================================\n"
            " * TI C2000 FOC Hardware Init (ePWM + ADC SOC)\n"
            " * PWM: %d kHz Center-Aligned, Vbus=%.1fV, Imax=%.1fA\n"
            " *=============================================*/\n"
            "\n"
            "/* ePWM1 Configuration (Center-aligned / Up-Down count) */\n"
            "void ePWM1_Init(void) {\n"
            "    /* Enable ePWM clock */\n"
            "    SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_EPWM1);\n"
            "    \n"
            "    /* Up-Down count mode (center-aligned) */\n"
            "    EPwm1Regs.TBCTL.bit.CTRMODE = TB_COUNT_UPDOWN;\n"
            "    EPwm1Regs.TBCTL.bit.PHSEN = TB_DISABLE;\n"
            "    \n"
            "    /* TBPRD = SYSCLK / (2 * pwm_freq) */\n"
            "    /* Assuming 100MHz: TBPRD = 100e6/(2*%d000) = %d */\n"
            "    EPwm1Regs.TBPRD = %d;\n"
            "    EPwm1Regs.TBCTL.bit.HSPCLKDIV = TB_DIV1;\n"
            "    EPwm1Regs.TBCTL.bit.CLKDIV = TB_DIV1;\n"
            "    \n"
            "    /* AQ: set on CAU, clear on CAD (PWM mode) */\n"
            "    EPwm1Regs.AQCTLA.bit.CAU = AQ_SET;\n"
            "    EPwm1Regs.AQCTLA.bit.CAD = AQ_CLEAR;\n"
            "    EPwm1Regs.AQCTLB.bit.CAU = AQ_SET;\n"
            "    EPwm1Regs.AQCTLB.bit.CAD = AQ_CLEAR;\n"
            "    \n"
            "    /* Dead band module */\n"
            "    EPwm1Regs.DBCTL.bit.OUT_MODE = DB_FULL_ENABLE;\n"
            "    EPwm1Regs.DBCTL.bit.POLSEL = DB_ACTV_HIC;\n"
            "    EPwm1Regs.DBFED = 50;  /* FED = 50 TBCLK cycles (~500ns) */\n"
            "    EPwm1Regs.DBRED = 50;  /* RED = 50 TBCLK cycles (~500ns) */\n"
            "    \n"
            "    /* ADC SOC trigger: ETSEL.SOCASEL (pick the one matching your shunt topology)\n"
            "     * ET_CTR_ZERO : TBCTR = 0      -> center of LOWER switch on-time (low-side shunt)\n"
            "     * ET_CTR_PRD  : TBCTR = TBPRD  -> center of UPPER switch on-time (AQ: CAU=SET / CAD=CLEAR)\n"
            "     * A low-side shunt sampled at PRD reads its off interval -> wrong current */\n"
            "    EPwm1Regs.ETSEL.bit.SOCASEL = ET_%s;\n"
            "    EPwm1Regs.ETSEL.bit.SOCAEN = 1;\n"
            "    EPwm1Regs.ETPS.bit.SOCAPRD = ET_1ST;\n"
            "}\n"
            "\n"
            "/* ADC SOC Configuration for Current Sensing (F2837x-class: ADC-A / ADC-B) */\n"
            "void ADC_CurrentSense_Init(void) {\n"
            "    /* Enable ADC peripheral clocks (confirm against your Device_init()) */\n"
            "    SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_ADCA);\n"
            "    SysCtl_enablePeripheral(SYSCTL_PERIPH_CLK_ADCB);\n"
            "    \n"
            "    /* ADCCLK: PRESCALE reset value 0 = SYSCLK/1, above the 50 MHz ADCCLK limit.\n"
            "     * 6 -> SYSCLK/4: 100MHz -> 25MHz, 200MHz -> 50MHz (value used by TI examples) */\n"
            "    AdcaRegs.ADCCTL2.bit.PRESCALE = 6;\n"
            "    AdcbRegs.ADCCTL2.bit.PRESCALE = 6;\n"
            "    \n"
            "    /* Power up, then wait >= 1 ms before conversions are triggered */\n"
            "    AdcaRegs.ADCCTL1.bit.ADCPWDN = 1;\n"
            "    AdcbRegs.ADCCTL1.bit.ADCPWDN = 1;\n"
            "    DEVICE_DELAY_US(1000);\n"
            "    \n"
            "    /* ADC-A and ADC-B are two independent converters, each with its own SOC0.\n"
            "     * Same trigger (TRIGSEL 5 = ePWM1 ADCSOCA) -> phase A/B sampled simultaneously. */\n"
            "    AdcaRegs.ADCSOC0CTL.bit.CHSEL = 0;   /* ADCINA0, phase A current */\n"
            "    AdcaRegs.ADCSOC0CTL.bit.TRIGSEL = 5;  /* ePWM1 ADCSOCA */\n"
            "    AdcaRegs.ADCSOC0CTL.bit.ACQPS = 14;   /* 15 SYSCLK cycles (12-bit minimum) */\n"
            "    \n"
            "    AdcbRegs.ADCSOC0CTL.bit.CHSEL = 0;   /* ADCINB0, phase B current */\n"
            "    AdcbRegs.ADCSOC0CTL.bit.TRIGSEL = 5;\n"
            "    AdcbRegs.ADCSOC0CTL.bit.ACQPS = 14;\n"
            "    \n"
            "    /* Results: AdcaResultRegs.ADCRESULT0 (A), AdcbResultRegs.ADCRESULT0 (B) */\n"
            "}\n"
        ) % (pwm_freq, vbus, imax, pwm_freq, int(100e6 / (2 * pwm_freq * 1000)), int(100e6 / (2 * pwm_freq * 1000)),
             "CTR_ZERO" if adc_trigger == "zero" else "CTR_PRD")
        # C2000 死区子模块：DBRED/DBFED 直接以 TBCLK 周期数计（模板假设 100MHz）
        db_cycles = int(round(deadtime_ns * 100e6 / 1e9))
        code = code.replace("EPwm1Regs.DBFED = 50;  /* FED = 50 TBCLK cycles (~500ns) */",
                            "EPwm1Regs.DBFED = %d;  /* FED = %d TBCLK cycles (~%dns at 100MHz) */" % (db_cycles, db_cycles, int(round(db_cycles * 10.0))))
        code = code.replace("EPwm1Regs.DBRED = 50;  /* RED = 50 TBCLK cycles (~500ns) */",
                            "EPwm1Regs.DBRED = %d;  /* RED = %d TBCLK cycles (~%dns at 100MHz) */" % (db_cycles, db_cycles, int(round(db_cycles * 10.0))))
        deadtime_info["c2000"] = {"tbclk_hz": 100e6, "db_cycles": db_cycles,
                                  "actual_deadtime_ns": round(db_cycles * 10.0, 3)}
        # 2026-12-09 修复：此前注释写 "TBCTR=0 (PRD event)"——PRD 是 TBCTR=TBPRD，不是 0；
        # 且 PRESCALE 未配置（复位值 0 = SYSCLK/1，超 50MHz 上限）、上电后无 1ms 延时。
        c2000_adc = {
            "socasel": "ET_CTR_ZERO" if adc_trigger == "zero" else "ET_CTR_PRD",
            "sample_point": ("TBCTR=0，下管导通中点（AQ: CAU=SET/CAD=CLEAR）" if adc_trigger == "zero"
                             else "TBCTR=TBPRD，上管导通中点（AQ: CAU=SET/CAD=CLEAR）"),
            "suited_for": ("双电阻 / 下管采样" if adc_trigger == "zero" else "三电阻在线采样或上管采样"),
            "prescale": 6,
            "adcclk_hz": 100e6 / 4.0,
            "adcclk_limit_hz": 50e6,
            "power_up_delay_us": 1000,
            "source": ("TRIGSEL/SOCASEL 编号：F2837xD TRM ADCSOCxCTL 与 ETSEL 表；ADCCLK<=50MHz："
                       "SPRS880 数据手册（TI E2E https://e2e.ti.com/support/microcontrollers/c2000-microcontrollers-group/c2000/f/c2000-microcontrollers-forum/1048106）；"
                       "PRESCALE=6 与上电延时：C2000Ware adc 例程"),
            "nature": "DERIVED_FROM_VENDOR_DOCS_NOT_SILICON_TESTED",
        }

    else:
        code = "不支持的平台: %s, 可选 stm32/gd32/c2000" % platform

    return {
        "platform": platform,
        "pwm_freq_khz": pwm_freq,
        "vbus": vbus,
        "imax": imax,
        "deadtime_ns_requested": deadtime_ns,
        "deadtime_encoding": deadtime_info,
        "c2000_adc": c2000_adc,
        "code": code,
        "method": "多平台代码适配 (Multi-Platform Code Adaptation)",
        "platform_notes": {
            "stm32": "TIM1高级定时器, BDTR死区, ADC注入组双模",
            "gd32": "TIMER0, 寄存器名不同(CAR vs ARR, CCHP vs BDTR)",
            "c2000": ("ePWM模块(AQ+DB), ADC SOC硬件触发, 无需DMA；ADC-A/ADC-B 双转换器并行采样，"
                      "见 c2000_adc 字段（采样触发点 zero/prd 需与电阻采样拓扑匹配）"),
        },
    }


# ============================================================
# v4 新增功能: 交互式参数引导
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
