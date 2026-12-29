#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""常见电机类型计算：有刷直流 / 步进 / 感应异步，纯标准库。

公式来自联网实取的权威资料，每条带 source 与可复算标准算例：

【有刷直流】
  - ROHM 电源设计 R 课堂（中文原厂教程）：
    Ea = Ia×R + Ec；Ec = Ke×N；T = Kt×Ia
    → N = Ea/Ke - R/(Kt×Ke)×T
    URL: https://techclass.rohm.com.cn?p=16994/
  - Laurent Lessard ME4555（推导）：
    ω_nl = K·Vin/(K²+bR)；I_stall = Vin/R；T_stall = K·Vin/R
    URL: https://laurentlessard.github.io/me4555/a4-motor-performance
  - awesome-FOC 选型六步第2步：有刷堵转 5-10 倍额定

【步进】
  - 步距角 θ = 360°/(Nr×Nph)；50 齿×4 = 1.8°（200 步/圈）
  - 转速 rpm = f×60/每转步数
  - 位置误差 = arcsin(TL/Th)/Nr（半保持转矩时 0.6°）
  - 相电流 Iph = (Vsupply - Vce(sat))/Rwinding（ULN2003 Vce≈1V）
  - 保持转矩只存在于零速，速度上升按牵出转矩曲线下降
  URL: https://control.education/lessons/stepper-and-switched-reluctance-motors
       https://tools.next.gr/tutorials/motor-control-systems/stepper-motor-with-uln2003-driver-tutorial

【感应异步】
  - 同步转速 n_s = 120f/P（4极50Hz=1500rpm 标准算例）
  - 滑差 s = (n_s - n)/n_s，额定 1-5%（IE3 高端 1-2%）
  - 转矩 T = 9550×P(kW)/rpm
  - V/f 恒磁通：V ≈ V_rated×(f/f_rated)（基频以下），以上弱磁
  URL: https://mechcodex.com/learn/controls/vfd-output-frequency-to-motor-speed
       https://www.instrumentationblog.in/?p=14656

边界：
  - 本技能只做三类电机的**基础参数换算与选型校核**，不做 FOC 控制参数
    （PMSM/BLDC-FOC 用 motor-pid-tuner / motor-advanced-control）
  - 步进的牵出转矩曲线、感应的等效电路转矩式是简化模型，不给绝对精度承诺
  - 无实测铭牌数据不给"推荐型号"
"""
import argparse
import json
import math
import sys

SCHEMA_VERSION = 1


def brushed_speed(v, ia, r, ke_rpm_v):
    """有刷转速 N = (V - Ia×R)/Ke（ROHM 式4；Ke 单位 V/rpm）。"""
    if v <= 0 or r <= 0 or ke_rpm_v <= 0 or ia < 0:
        raise ValueError("电压/电阻/Ke 必须为正，电流非负")
    n = (v - ia * r) / ke_rpm_v
    return {
        "speed_rpm": round(n, 4),
        "back_emf_V": round(ke_rpm_v * n, 6),
        "formula": "N = Ea/Ke - R/(Kt×Ke)×T = (V-Ia×R)/Ke",
        "source": "ROHM 电源设计 R 课堂（有刷直流 T-N 特性式4）",
        "caveat": "Ki 用 Kt(Nm/A) 时 N 需 SI 换算；本入口按 Ke(V/rpm) 口径直接给 rpm",
    }


def brushed_stall(v, r, kt=None):
    """堵转 I_stall=V/R（Lessard Eq.4）；有 Kt 时给 T_stall=Kt×V/R。"""
    if v <= 0 or r <= 0:
        raise ValueError("电压与电阻必须为正")
    i_stall = v / r
    out = {
        "I_stall_A": round(i_stall, 6),
        "formula": "I_stall = Vin/R",
        "source": "Laurent Lessard ME4555 Eq.4",
        "caveat": "实际电刷压降会略降低；选型六步口径有刷堵转为额定 5-10 倍",
    }
    if kt is not None:
        if kt <= 0:
            raise ValueError("Kt 必须为正")
        out["T_stall_Nm"] = round(kt * i_stall, 6)
        out["T_stall_formula"] = "T_stall = Kt × Vin/R"
    return out


def stepper_step_angle(rotor_teeth=50, phase_positions=4):
    """步距角 θ=360/(Nr×Nph)；默认 50×4=1.8°（200 步/圈）。"""
    if rotor_teeth < 1 or phase_positions < 1:
        raise ValueError("转子齿数与相位位置数必须 >=1")
    steps = rotor_teeth * phase_positions
    return {
        "step_angle_deg": round(360.0 / steps, 6),
        "steps_per_rev": steps,
        "electrical_deg_per_full_step": round(360.0 / phase_positions, 4),
        "formula": "θ = 360°/(Nr×Nph) = 360/(%d×%d)" % (rotor_teeth, phase_positions),
        "source": "control.education Stepper lesson + Next.gr ULN2003 tutorial",
        "caveat": "1.8° 混合式步进固定 50 齿×4 相位位置；整步=90 电气度与品牌尺寸无关",
    }


def stepper_speed(pulse_hz, steps_per_rev=200):
    """rpm = f×60/步数；1000Hz×200步 → 300rpm。"""
    if pulse_hz < 0 or steps_per_rev < 1:
        raise ValueError("脉冲频率非负、每转步数 >=1")
    return {
        "speed_rpm": round(pulse_hz * 60.0 / steps_per_rev, 6),
        "formula": "rpm = %g×60/%d" % (pulse_hz, steps_per_rev),
        "source": "百度爱采购《步进电机计算公式》+ Next.gr tutorial",
        "caveat": "实际受牵出转矩限制，速度越高可用转矩越低——保持转矩只在零速有效",
    }


def stepper_position_error(load_torque, holding_torque, rotor_teeth=50):
    """静态位置误差 = arcsin(TL/Th)/Nr；半保持转矩时 0.6°。"""
    if holding_torque <= 0 or load_torque < 0:
        raise ValueError("保持转矩必须为正、负载转矩非负")
    if load_torque > holding_torque:
        return {
            "error_deg": None,
            "verdict": {"item": "步进静态负载", "status": "FAIL",
                        "reason": "负载 %.3f > 保持转矩 %.3f——无平衡点，丢步（control.education）" % (
                            load_torque, holding_torque)},
            "source": "control.education Stepper lesson",
        }
    e = math.degrees(math.asin(load_torque / holding_torque)) / rotor_teeth
    return {
        "error_deg": round(e, 6),
        "error_percent_of_step": round(100 * e / (360.0 / (rotor_teeth * 4)), 3),
        "verdict": {"item": "步进静态负载", "status": "PASS",
                    "reason": "静态偏差 %.4f°（半保持转矩时约 0.6°，control.education 算例）" % e},
        "source": "control.education Stepper lesson（T=-Th·sin(Nr·Δθ) 平衡解）",
    }


def stepper_phase_current(v_supply, v_ce_sat, r_winding):
    """Iph = (Vsupply - Vce(sat))/Rwinding；ULN2003 Vce(sat)≈1V。"""
    if r_winding <= 0 or v_supply <= 0 or v_ce_sat < 0:
        raise ValueError("供电为正、电阻为正、饱和压降非负")
    i = (v_supply - v_ce_sat) / r_winding
    return {
        "I_phase_A": round(i, 6),
        "formula": "Iph = (%g - %g)/%g" % (v_supply, v_ce_sat, r_winding),
        "source": "Next.gr ULN2003 tutorial",
        "caveat": "ULN2003 Vce(sat)≈1V；达林顿对热阻约 65°C/W，>350mA 需散热",
    }


def induction_sync_speed(f_hz, poles):
    """n_s = 120f/P；4极50Hz=1500rpm。"""
    if f_hz <= 0 or poles < 2 or poles % 2 != 0:
        raise ValueError("频率为正、极数为偶数且 >=2")
    return {
        "sync_speed_rpm": round(120 * f_hz / poles, 6),
        "formula": "n_s = 120×%g/%d" % (f_hz, poles),
        "source": "mechcodex VFD speed + Wikiwand 异步电动机",
        "caveat": "同步转速是旋转磁场速度；实际转子速度低于它（滑差）",
    }


def induction_slip(sync_rpm, actual_rpm):
    """s = (n_s-n)/n_s；额定滑差 1-5%，IE3 1-2%。"""
    if sync_rpm <= 0 or actual_rpm < 0:
        raise ValueError("同步转速为正、实际转速非负")
    s = (sync_rpm - actual_rpm) / sync_rpm
    if s < 0:
        verdict = {"item": "感应电机工况", "status": "FAIL",
                   "reason": "转子超同步（s<0）——发电工况，非电动运行"}
    elif s == 0:
        verdict = {"item": "感应电机工况", "status": "FAIL",
                   "reason": "s=0 无相对运动→无转子感应电流→无转矩，物理上带载不可能"}
    elif s <= 0.05:
        verdict = {"item": "额定滑差", "status": "PASS",
                   "reason": "s=%.2f%% 在额定 1-5%% 区间（IE3 高端 1-2%%）" % (s * 100)}
    else:
        verdict = {"item": "额定滑差", "status": "UNVERIFIED",
                   "reason": "s=%.2f%% >5%% 额定区间，可能过载/堵转或超速工况" % (s * 100)}
    return {
        "slip": round(s, 6),
        "slip_percent": round(s * 100, 4),
        "verdict": verdict,
        "source": "mechcodex + instrumentationblog（4极50Hz 1450rpm → 3.33%）",
    }


def induction_vf(f_hz, f_rated, v_rated):
    """基频以下 V ≈ Vrated×f/f_rated（恒磁通）；以上弱磁电压不升。"""
    if f_hz <= 0 or f_rated <= 0 or v_rated <= 0:
        raise ValueError("频率与电压必须为正")
    v = v_rated * min(f_hz / f_rated, 1.0)
    return {
        "V_output_V": round(v, 6),
        "region": "恒磁通(V/f)" if f_hz <= f_rated else "弱磁(电压封顶)",
        "formula": "V = V_rated × min(f/f_rated, 1)",
        "source": "mechcodex VFD V/Hz constant-torque scaling",
        "caveat": "简化模型——实际需补偿定子电阻压降（低频转矩提升），非调试/保护设定工具",
    }


def induction_torque_from_power(p_kw, rpm):
    """T = 9550×P(kW)/rpm。"""
    if p_kw < 0 or rpm <= 0:
        raise ValueError("功率非负、转速为正")
    return {
        "T_Nm": round(9550 * p_kw / rpm, 6),
        "formula": "T = 9550×%g/%g" % (p_kw, rpm),
        "source": "mechcodex + PLC4Me VFD simulator",
        "caveat": "机械输出转矩估算，未计效率；怠速低速时需另查转矩提升",
    }


def main():
    p = argparse.ArgumentParser(description="常见电机类型计算 v1.0.0")
    p.add_argument("--calc", required=True, choices=[
        "brushed-speed", "brushed-stall", "step-angle", "stepper-speed",
        "step-error", "step-current", "ind-sync-speed", "ind-slip", "ind-vf", "ind-torque"])
    p.add_argument("--v", type=float); p.add_argument("--ia", type=float)
    p.add_argument("--r", type=float); p.add_argument("--kt", type=float)
    p.add_argument("--ke", type=float, help="反电动势常数 V/rpm")
    p.add_argument("--rotor-teeth", type=int, default=50)
    p.add_argument("--phase-positions", type=int, default=4)
    p.add_argument("--steps-per-rev", type=int, default=200)
    p.add_argument("--pulse-hz", type=float)
    p.add_argument("--load-torque", type=float); p.add_argument("--holding-torque", type=float)
    p.add_argument("--v-ce-sat", type=float, default=1.0)
    p.add_argument("--f", type=float); p.add_argument("--poles", type=int)
    p.add_argument("--actual-rpm", type=float); p.add_argument("--f-rated", type=float)
    p.add_argument("--v-rated", type=float); p.add_argument("--power-kw", type=float)
    p.add_argument("--rpm", type=float)
    p.add_argument("--input-spec", default=None, metavar="FILE",
                   help="参数来源 JSON：{\"参数名\": {\"value\": 数, \"unit\": \"单位\", \"source\": \"来源\"}}")
    p.add_argument("--strict-input", action="store_true",
                   help="严格 A7 模式：所有非空数值参数必须经 --input-spec 给 {value,unit,source}，拒绝裸数字")
    p.add_argument("--risk-label", action="store_true",
                   help="在输出 JSON 中附加风险标签 riskLabel（opt-in，默认输出不变）")
    args = p.parse_args()
    inputs_used = {}
    if args.input_spec or args.strict_input:
        spec = {}
        if args.input_spec:
            try:
                with open(args.input_spec, encoding="utf-8") as fh:
                    spec = json.load(fh, parse_constant=_input_bad_const)
            except Exception as exc:
                return _input_err("--input-spec 读取失败：%s" % exc)
            if not isinstance(spec, dict):
                return _input_err("--input-spec 顶层必须是对象")
        for raw_k, entry in spec.items():
            k = str(raw_k).lstrip("-").replace("-", "_")
            if not isinstance(entry, dict) or isinstance(entry.get("value"), bool) or not isinstance(entry.get("value"), (int, float)):
                return _input_err("参数 %s 必须含数值 value 的 {value,unit,source} 对象" % raw_k)
            if not math.isfinite(entry["value"]):
                return _input_err("参数 %s 的 value 不能是 NaN/Infinity" % raw_k)
            if not str(entry.get("unit") or "").strip() or not str(entry.get("source") or "").strip():
                return _input_err("参数 %s 的 unit 与 source 不能为空" % raw_k)
            if not hasattr(args, k):
                return _input_err("未知参数名 %s" % raw_k)
            setattr(args, k, entry["value"])
            inputs_used[k] = {"value": entry["value"], "unit": entry["unit"].strip(), "source": entry["source"].strip()}
        if args.strict_input:
            num_acts = {}
            for _a in p._actions:
                if _a.type in (int, float):
                    for _o in _a.option_strings:
                        num_acts[_o] = _a
            toks = sys.argv[1:]
            _i = 0
            while _i < len(toks):
                _opt = toks[_i].split("=", 1)[0]
                if _opt in num_acts:
                    _act = num_acts[_opt]
                    _dest = _act.dest
                    if not _act.required or _dest not in inputs_used:
                        return _input_err("严格模式拒绝裸数字参数 %s，请用 --input-spec 提供 {value,unit,source}" % _opt)
                    _raw_v = toks[_i].split("=", 1)[1] if "=" in toks[_i] else (toks[_i + 1] if _i + 1 < len(toks) else "")
                    try:
                        _same = float(_raw_v) == float(inputs_used[_dest]["value"])
                    except Exception:
                        _same = False
                    if not _same:
                        return _input_err("严格模式参数 %s 的命令行裸值与 --input-spec 不一致，禁止静默忽略输入" % _opt)
                _i += 1
    for _k, _v in vars(args).items():
        if (isinstance(_v, float) and not math.isfinite(_v)) or (
                isinstance(_v, (list, tuple)) and any(isinstance(x, float) and not math.isfinite(x) for x in _v)):
            return _input_err("参数 --%s 含非有限数值（NaN/Infinity），请输入有限实数" % _k.replace("_", "-"))
    try:
        c = args.calc
        if c == "brushed-speed":
            if None in (args.v, args.ia, args.r, args.ke):
                return _err("brushed-speed 需要 --v --ia --r --ke")
            r = brushed_speed(args.v, args.ia, args.r, args.ke)
        elif c == "brushed-stall":
            if args.v is None or args.r is None:
                return _err("brushed-stall 需要 --v --r")
            r = brushed_stall(args.v, args.r, args.kt)
        elif c == "step-angle":
            r = stepper_step_angle(args.rotor_teeth, args.phase_positions)
        elif c == "stepper-speed":
            if args.pulse_hz is None:
                return _err("stepper-speed 需要 --pulse-hz")
            r = stepper_speed(args.pulse_hz, args.steps_per_rev)
        elif c == "step-error":
            if args.load_torque is None or args.holding_torque is None:
                return _err("step-error 需要 --load-torque --holding-torque")
            r = stepper_position_error(args.load_torque, args.holding_torque, args.rotor_teeth)
        elif c == "step-current":
            if args.v is None or args.r is None:
                return _err("step-current 需要 --v --r（可选 --v-ce-sat）")
            r = stepper_phase_current(args.v, args.v_ce_sat, args.r)
        elif c == "ind-sync-speed":
            if args.f is None or args.poles is None:
                return _err("ind-sync-speed 需要 --f --poles")
            r = induction_sync_speed(args.f, args.poles)
        elif c == "ind-slip":
            if args.actual_rpm is None or args.f is None or args.poles is None:
                return _err("ind-slip 需要 --f --poles --actual-rpm")
            ns = induction_sync_speed(args.f, args.poles)["sync_speed_rpm"]
            r = induction_slip(ns, args.actual_rpm)
        elif c == "ind-vf":
            if None in (args.f, args.f_rated, args.v_rated):
                return _err("ind-vf 需要 --f --f-rated --v-rated")
            r = induction_vf(args.f, args.f_rated, args.v_rated)
        else:
            if args.power_kw is None or args.rpm is None:
                return _err("ind-torque 需要 --power-kw --rpm")
            r = induction_torque_from_power(args.power_kw, args.rpm)
    except ValueError as e:
        return _err(str(e))
    r["schema"] = SCHEMA_VERSION
    if inputs_used:
        r["inputsWithSource"] = inputs_used
    if getattr(args, "risk_label", False):
        r["riskLabel"] = "Read-Only / Headless"
    if _result_nonfinite(r):
        return _input_err("计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON")
    print(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


def _input_bad_const(tok):
    raise ValueError("input-spec 禁止非有限常量 %s" % tok)


def _result_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_result_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_result_nonfinite(v) for v in obj)
    return False


def _input_err(msg):
    print(json.dumps({"error": msg, "code": "E_INPUT_SOURCE"}, ensure_ascii=False))
    return 2


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python motor_types.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
