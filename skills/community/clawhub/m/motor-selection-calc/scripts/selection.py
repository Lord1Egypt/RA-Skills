#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机本体选型计算（选型六步的量化工具），纯标准库。

公式来源（联网实取 + awesome-FOC 开源仓库，每条带 source）：
  1. TI SLLU335 Equation 1：f_e = n_polepairs × rpm / 60（机械转速→电气频率）
     URL: https://ti.com/lit/pdf/sllu335
  2. TI SLLU335 Equation 3/4：
     BEMF(mV/Hz) = BEMF(mV/rpm) × 60 / 极对数
     BEMF(mV/Hz) = Kt(mNm/A) × 2π / 极对数
  3. TI SLLU335 Equation 5 + Figure 3-4：Ke = E_PH × T_E / √3（手测法）
  4. TI SLLU335 §3.3.1：无极对数时用手捏定位法数极对数（本工具不实现，只提示）
  5. awesome-FOC《电机选型六步与审查清单》第 2/3/5 步：
     堵转电流口径分类型（有刷 5-10 倍额定；无刷/FOC 由控制器限流决定）
  6. awesome-FOC《调试与测量经验》第 6 条：
     J_L/N² 反射、惯量比 1-5 优秀 / 5-10 可接受 / >10 物理无解
  7. SI 单位制恒等式：Kt(N·m/A) = Ke(V·s/rad)（同一物理量的两种口径）

边界：
  - 机械/电磁设计（磁路、轴承、选型采购）不做，只做需求→指标的换算与校核
  - 电机类型口径只覆盖 PMSM/BLDC-FOC；有刷/步进/感应只给堵转口径提示
  - 不给"推荐具体型号"，只给可复算的指标
"""
import argparse
import json
import math
import sys

SCHEMA_VERSION = 1

TI_EQ1 = "TI SLLU335 Eq.1 (https://ti.com/lit/pdf/sllu335)"
TI_EQ34 = "TI SLLU335 Eq.3/4 (https://ti.com/lit/pdf/sllu335)"
TI_EQ5 = "TI SLLU335 Eq.5 (https://ti.com/lit/pdf/sllu335)"
FOC_STEP = "awesome-FOC 电机选型六步"
FOC_DEBUG6 = "awesome-FOC 调试与测量经验 第6条"


def electrical_freq(rpm, pole_pairs):
    """f_e = n_polepairs × rpm / 60（TI SLLU335 Eq.1）。"""
    if rpm < 0 or pole_pairs < 1:
        raise ValueError("转速不可为负、极对数 >= 1")
    fe = pole_pairs * rpm / 60.0
    return {
        "electrical_freq_Hz": round(fe, 4),
        "formula": "f_e = %d × %g / 60" % (pole_pairs, rpm),
        "source": TI_EQ1,
        "caveat": "这是电气频率；采样率按其 10-20 倍起步（选型六步第5步）",
    }


def kt_ke_conversion(kt_nm_a=None, kv_rpm_v=None, pole_pairs=1):
    """SI 制 Kt(N·m/A) = Ke(V·s/rad)；KV 换算 Kt = 60/(2π·KV)。"""
    if kt_nm_a is None and kv_rpm_v is None:
        raise ValueError("需给 --kt 或 --kv")
    if kt_nm_a is not None and kt_nm_a <= 0:
        raise ValueError("Kt 必须为正")
    if kv_rpm_v is not None and kv_rpm_v <= 0:
        raise ValueError("KV 必须为正")
    if kt_nm_a is None:
        kt = 60.0 / (2 * math.pi * kv_rpm_v)
        src = "SI 恒等式 Kt=60/(2π·KV)；KV 定义=空载 rpm/V"
    else:
        kt = kt_nm_a
        kv = 60.0 / (2 * math.pi * kt)
        src = "SI 恒等式 Kt(N·m/A)=Ke(V·s/rad)；KV=60/(2π·Kt)"
    return {
        "Kt_Nm_per_A": round(kt, 8),
        "Ke_Vs_per_rad": round(kt, 8),
        "KV_rpm_per_V": round(60.0 / (2 * math.pi * kt), 4),
        "Ke_mV_per_Hz": round(kt * 1000 * 2 * math.pi / pole_pairs, 4),
        "source": src + " ; " + TI_EQ34,
        "caveat": "Kt=Ke 仅在 SI 制成立；mV/Hz 口径需除以极对数（TI SLLU335 Eq.4）",
    }


def bemf_from_measurement(e_ph_mv, t_e_s):
    """手测 Ke = E_PH × T_E / √3（TI SLLU335 Eq.5）。"""
    if e_ph_mv <= 0 or t_e_s <= 0:
        raise ValueError("峰值电压与周期必须为正")
    ke = e_ph_mv * t_e_s / math.sqrt(3)
    return {
        "Ke_mV_per_Hz": round(ke, 6),
        "formula": "Ke = E_PH × T_E / √3 = %g mV × %g s / √3" % (e_ph_mv, t_e_s),
        "source": TI_EQ5,
        "caveat": "E_PH 是任意两相间手工转动测得的峰值电压，T_E 是周期（秒）",
    }


def inertia_ratio(j_load, j_motor, gear_ratio=None):
    """J_L/N² 反射与惯量比判据（debug-methods 第6条）。"""
    if j_load <= 0 or j_motor <= 0:
        raise ValueError("负载与电机惯量必须为正")
    if gear_ratio is not None:
        if gear_ratio <= 0:
            raise ValueError("减速比必须为正")
        j_reflected = j_load / (gear_ratio * gear_ratio)
        note = "负载经减速机按平方反射 J_L/N² = %g/%g²" % (j_load, gear_ratio)
    else:
        j_reflected = j_load
        note = "未给减速比，按直驱 J_reflected = J_L"
    ratio = j_reflected / j_motor
    if ratio < 1:
        status, verdict = "UNVERIFIED", ("<1 负载反射惯量小于电机自身惯量——不在 1-10 经验区间，"
                                       "需确认减速比/惯量输入是否正确")
    elif ratio <= 5:
        status, verdict = "PASS", "1-5 优秀（awesome-FOC 体系判据）"
    elif ratio <= 10:
        status, verdict = "PASS", "5-10 能接受（awesome-FOC 体系判据）"
    else:
        status, verdict = "FAIL", ">10 物理无解——再好的参数也压不住抖，需加减速机或换电机"
    return {
        "J_reflected": round(j_reflected, 9),
        "J_motor": j_motor,
        "inertia_ratio": round(ratio, 4),
        "formula_note": note,
        "verdict": {"item": "惯量比", "status": status, "reason": verdict},
        "source": FOC_DEBUG6,
        "caveat": "减速机背隙要双编码器全闭环才补得回来；别在没接负载时调外环",
    }


def stall_current(irated, motor_type):
    """堵转电流口径分类型（选型六步第2步）。"""
    if irated <= 0:
        raise ValueError("额定电流必须为正")
    t = motor_type.lower()
    if t in ("brushed", "有刷", "dc"):
        return {
            "stall_current_A": round(irated * 7.5, 3),
            "range_A": [round(irated * 5, 3), round(irated * 10, 3)],
            "basis": "有刷直流堵转可达额定 5-10 倍（取中值 7.5 倍）",
            "verdict": {"item": "堵电流口径", "status": "PASS", "reason": "按有刷口径"},
            "source": FOC_STEP + " 第2步",
            "caveat": "ULN2003 这类 500mA 驱动阵列推电机是经典惨案",
        }
    if t in ("bldc", "pmsm", "foc", "无刷"):
        return {
            "stall_current_A": None,
            "range_A": None,
            "basis": "无刷/FOC 电流上限由控制器限流给定，套不上 5-10 倍口径",
            "verdict": {"item": "堵电流口径", "status": "UNVERIFIED",
                        "reason": "需按控制器限流值取，本工具不猜"},
            "source": FOC_STEP + " 第2步",
            "caveat": "驱动 MOS/采样电阻/过流阈值按峰值电流+占空比倒推，额定只做参考",
        }
    raise ValueError("motor_type 仅支持 brushed/有刷/dc 或 bldc/pmsm/foc/无刷")


def power_torque_speed(torque_nm, rpm):
    """机械功率 P = T×ω = T×2πn/60。"""
    if torque_nm < 0 or rpm < 0:
        raise ValueError("转矩与转速不可为负")
    omega = 2 * math.pi * rpm / 60
    return {
        "omega_rad_s": round(omega, 6),
        "P_mech_W": round(torque_nm * omega, 4),
        "formula": "P = T × 2πn/60 = %g × 2π×%g/60" % (torque_nm, rpm),
        "source": "SI 力学定义 P=T·ω（选型六步第1步需求转化）",
        "caveat": "机械功率；电功率还要除效率，效率地图本工具不生成",
    }


def main():
    p = argparse.ArgumentParser(description="电机本体选型计算 v1.0.0")
    p.add_argument("--calc", required=True,
                   choices=["elec-freq", "kt-ke", "bemf-measure", "inertia", "stall-current", "power"])
    p.add_argument("--rpm", type=float); p.add_argument("--pole-pairs", type=int, default=1)
    p.add_argument("--kt", type=float); p.add_argument("--kv", type=float)
    p.add_argument("--e-ph-mv", type=float); p.add_argument("--t-e", type=float)
    p.add_argument("--j-load", type=float); p.add_argument("--j-motor", type=float)
    p.add_argument("--gear-ratio", type=float)
    p.add_argument("--rated-current", type=float); p.add_argument("--motor-type")
    p.add_argument("--torque", type=float)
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
        if args.calc == "elec-freq":
            if args.rpm is None:
                return _err("elec-freq 需要 --rpm")
            r = electrical_freq(args.rpm, args.pole_pairs)
        elif args.calc == "kt-ke":
            r = kt_ke_conversion(args.kt, args.kv, args.pole_pairs)
        elif args.calc == "bemf-measure":
            if args.e_ph_mv is None or args.t_e is None:
                return _err("bemf-measure 需要 --e-ph-mv --t-e")
            r = bemf_from_measurement(args.e_ph_mv, args.t_e)
        elif args.calc == "inertia":
            if args.j_load is None or args.j_motor is None:
                return _err("inertia 需要 --j-load --j-motor")
            r = inertia_ratio(args.j_load, args.j_motor, args.gear_ratio)
        elif args.calc == "stall-current":
            if args.rated_current is None or args.motor_type is None:
                return _err("stall-current 需要 --rated-current --motor-type")
            r = stall_current(args.rated_current, args.motor_type)
        else:
            if args.torque is None or args.rpm is None:
                return _err("power 需要 --torque --rpm")
            r = power_torque_speed(args.torque, args.rpm)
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
    print(json.dumps({"error": msg, "hint": "python selection.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
