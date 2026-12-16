#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机控制高级策略 CLI（从 motor-pid-tuner 拆出）：无感/弱磁/启动/保护/时序。"""
import argparse
import importlib.util
import json
import os
import sys

spec = importlib.util.spec_from_file_location(
    "motor_adv_core", os.path.join(os.path.dirname(os.path.abspath(__file__)), "core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

# 2026-12-09 补：dq 轴转矩 / MTPA / 弱磁轨迹（此前人设声称有 MTPA 但全仓无公式）
_dq_spec = importlib.util.spec_from_file_location(
    "motor_adv_dq", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dq_calc.py"))
dq = importlib.util.module_from_spec(_dq_spec)
_dq_spec.loader.exec_module(dq)



def _check_positive(**kwargs):
    """物理参数必须为正/非负；无意义输入 fail-closed，不给假结果。"""
    for name, v in kwargs.items():
        if v is None:
            continue
        # psi_f=0 对表贴式永磁机合法（无永磁磁链场景），只要求非负
        if name in ("deadtime", "deadtime_ns", "driver_delay_ns", "opamp_settle_ns",
                    "adc_hold_ns", "psi_f"):
            if v < 0:
                return "--%s 不可为负（收到 %g）" % (name.replace("_", "-"), v)
        elif v <= 0:
            return "--%s 必须为正（收到 %g）" % (name.replace("_", "-"), v)
    return None

def main():
    p = argparse.ArgumentParser(description="电机控制高级策略 v1.2.0")
    p.add_argument("--mode", required=True,
                   choices=["observer", "fieldweak", "startup", "protection",
                            "deadtime-comp", "multirate", "antiwindup", "discretize",
                            "torque", "mtpa", "dq-trajectory"])
    p.add_argument("--rs", type=float); p.add_argument("--ls", type=float)
    p.add_argument("--psi-f", type=float); p.add_argument("--pole-pairs", type=int, default=1)
    p.add_argument("--j", type=float); p.add_argument("--kt", type=float)
    p.add_argument("--bw", type=float)
    p.add_argument("--kp", type=float); p.add_argument("--ki", type=float); p.add_argument("--kd", type=float, default=0)
    p.add_argument("--ts", type=float, default=50e-6)
    p.add_argument("--vbus", type=float, default=24.0)
    p.add_argument("--pwm-freq", type=float)
    p.add_argument("--deadtime", type=int, default=500)
    p.add_argument("--imax", type=float)
    p.add_argument("--rated-current", type=float)
    p.add_argument("--rated-speed", type=float); p.add_argument("--max-speed", type=float)
    p.add_argument("--observer-type", default="smo")
    p.add_argument("--startup-method", default="all")
    p.add_argument("--transition-speed", type=float)
    p.add_argument("--device-type", default="MOSFET")
    p.add_argument("--speed-ratio", type=int, default=10)
    p.add_argument("--pos-ratio", type=int, default=10)
    p.add_argument("--method", default="forward")
    p.add_argument("--aw-method", default="all")
    p.add_argument("--loop", choices=["current", "speed", "position"], default="current")
    p.add_argument("--output-limit", type=float)
    # ---- dq 轴转矩 / MTPA / 弱磁轨迹参数（2026-12-09 补）----
    p.add_argument("--ld", type=float, help="d 轴电感 H")
    p.add_argument("--lq", type=float, help="q 轴电感 H")
    p.add_argument("--id", type=float, help="torque 模式：d 轴电流 A")
    p.add_argument("--iq", type=float, help="mtpa/torque 模式：q 轴电流 A")
    p.add_argument("--is", dest="is", type=float, help="mtpa 模式：电流幅值 A（与 --iq 二选一）")
    p.add_argument("--rpm-list", type=float, nargs="+", help="dq-trajectory：要算的转速点 rpm")
    p.add_argument("--id-points", type=int, default=801, help="dq-trajectory：id 扫描点数")
    args = p.parse_args()
    _bad = _check_positive(**{
        k: getattr(args, k, None) for k in (
            "vbus", "rs", "ls", "psi_f", "j", "kt", "bw", "pwm_freq",
            "rated_current", "rated_speed", "max_speed", "deadtime",
            "kp", "ki", "ts", "i_ripple", "freq", "pmax", "ld", "lq", "is")
    })
    if _bad:
        print(json.dumps({"error": _bad, "hint": "物理参数无意义时不给假结果，请修正输入"}, ensure_ascii=False))
        return 1

    if args.pwm_freq is not None and args.pwm_freq > 1000:
        print(json.dumps({"error": "--pwm-freq 单位是 kHz，20kHz 写 20"}, ensure_ascii=False))
        return 2

    r = {}
    m = args.mode
    if m == "observer":
        if any(x is None for x in (args.rs, args.ls, args.psi_f)):
            return _err("observer 需要 --rs --ls --psi-f")
        r["observer"] = core.calculate_observer_gains(
            args.rs, args.ls, args.psi_f, args.pole_pairs, args.bw or 1000,
            args.observer_type, int(args.max_speed or 3000))
    elif m == "fieldweak":
        if any(x is None for x in (args.ls, args.psi_f, args.rated_speed, args.max_speed)):
            return _err("fieldweak 需要 --ls --psi-f --rated-speed --max-speed")
        # 2026-12-09 修复：core 签名 (psi_f, Ls, ...) 曾按 (args.ls, args.psi_f) 传入，
        # 电感与磁链互换导致基速算出 1556 万 rpm。改用关键字参数钉死绑定。
        fw = core.calculate_field_weakening(
            psi_f=args.psi_f, Ls=args.ls, Vbus=args.vbus,
            pole_pairs=args.pole_pairs, rated_speed_rpm=args.rated_speed,
            max_speed_rpm=args.max_speed)
        # 2026-12-09：此前 max_speed < 基速时静默输出单点 Id=0，等于什么都没算
        if fw["max_speed_rpm"] <= fw["base_speed_rpm"]:
            fw["region_notice"] = {
                "status": "NOT_IN_FW_REGION",
                "reason": ("max_speed %.0f rpm 未超过基速 %.0f rpm：该电机在此母线下全速域都在恒转矩区，"
                           "Id_fw 恒为 0。要看弱磁曲线请提高 --max-speed 或降低 --vbus" % (
                               fw["max_speed_rpm"], fw["base_speed_rpm"])),
            }
        fw["rated_speed_note"] = "--rated-speed 只用于标注额定点，不参与弱磁计算"
        if args.pole_pairs == 1:
            fw["pole_pairs_notice"] = "未给 --pole-pairs 时按 1 对极计算，基速 rpm 会偏高，请给出实际极对数"
        r["fieldweakening"] = fw
    elif m == "startup":
        if any(x is None for x in (args.rs, args.ls, args.psi_f, args.j, args.kt)):
            return _err("startup 需要 --rs --ls --psi-f --j --kt")
        # 2026-12-09 修复：core 第 8 位起是 (rated_speed_rpm, pwm_freq_khz, method,
        # transition_speed_rpm, rated_current)，旧代码把 startup_method 字符串塞进
        # rated_speed_rpm 位，乘 0.05 时 TypeError 崩溃。改用关键字参数。
        r["startup"] = core.calculate_startup(
            Rs=args.rs, Ls=args.ls, psi_f=args.psi_f, pole_pairs=args.pole_pairs,
            J=args.j, Kt=args.kt, vbus=args.vbus,
            rated_speed_rpm=args.rated_speed or 3000,
            pwm_freq_khz=args.pwm_freq or 20.0,
            method=args.startup_method,
            transition_speed_rpm=args.transition_speed,
            rated_current=args.rated_current)
    elif m == "protection":
        if args.rated_current is None:
            return _err("protection 需要 --rated-current")
        r["protection"] = core.calculate_protection(args.rated_current, args.vbus, args.device_type, args.imax)
    elif m == "deadtime-comp":
        if args.pwm_freq is None:
            return _err("deadtime-comp 需要 --pwm-freq (kHz)")
        r["deadtime_comp"] = core.calculate_deadtime_comp(args.vbus, args.pwm_freq, args.deadtime, args.rated_current)
    elif m == "multirate":
        if args.pwm_freq is None or args.bw is None:
            return _err("multirate 需要 --pwm-freq --bw")
        r["multirate"] = core.calculate_multirate(args.pwm_freq, args.bw, args.speed_ratio, args.pos_ratio)
    elif m == "torque":
        if any(x is None for x in (args.psi_f, args.ld, args.lq, args.id, args.iq)):
            return _err("torque 需要 --psi-f --ld --lq --id --iq（--pole-pairs 默认 1）")
        r["torque"] = dq.torque(args.pole_pairs, args.psi_f, args.ld, args.lq, args.id, args.iq)
    elif m == "mtpa":
        if any(x is None for x in (args.psi_f, args.ld, args.lq)):
            return _err("mtpa 需要 --psi-f --ld --lq，再给 --iq 或 --is 二选一")
        r["mtpa"] = dq.mtpa(args.pole_pairs, args.psi_f, args.ld, args.lq,
                            iq=args.iq, is_=getattr(args, "is"), imax=args.imax)
    elif m == "dq-trajectory":
        if any(x is None for x in (args.psi_f, args.ld, args.lq, args.rpm_list)) or args.imax is None:
            return _err("dq-trajectory 需要 --psi-f --ld --lq --imax --rpm-list <rpm...>（--vbus 默认 24，建议给 --rs）")
        r["dq_trajectory"] = dq.dq_trajectory(
            args.pole_pairs, args.psi_f, args.ld, args.lq, args.vbus, args.imax,
            args.rpm_list, rs=args.rs or 0.0, id_points=args.id_points)
    elif m == "antiwindup":
        if args.kp is None or args.ki is None or args.output_limit is None:
            return _err("antiwindup 需要 --kp --ki --output-limit")
        r["antiwindup"] = core.calculate_antiwindup(args.loop, args.kp, args.ki, args.output_limit, args.ts, args.aw_method)
    else:  # discretize
        if args.kp is None or args.ki is None:
            return _err("discretize 需要 --kp --ki")
        r["discretize"] = core.discretize_params_advanced(args.kp, args.ki, args.kd, args.ts, args.method)

    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python advanced.py --help"}, ensure_ascii=False))
    return 1




def _safe_main():
    """异常护栏（对齐 motor-pid-tuner）：数值/类型异常转 JSON 错误，不吐 traceback。"""
    hint = "运行 python %s --help 查看必需参数与默认值"
    try:
        sys.exit(main() or 0)
    except (ValueError, ZeroDivisionError, ArithmeticError) as e:
        print(json.dumps({"error": "参数校验未通过: %s" % e, "hint": hint % sys.argv[0]}, ensure_ascii=False))
        sys.exit(1)
    except TypeError as e:
        print(json.dumps({"error": "参数类型错误: %s" % e, "hint": hint % sys.argv[0]}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    _safe_main()
