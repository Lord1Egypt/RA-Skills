#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机参数辨识与验证 CLI（从 motor-pid-tuner 拆出）。"""
import argparse
import importlib.util
import json
import os
import sys

spec = importlib.util.spec_from_file_location(
    "motor_ident_core", os.path.join(os.path.dirname(os.path.abspath(__file__)), "core.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

# 2026-12-09 补：真·辨识计算（由测量值 → 参数）
_calc_spec = importlib.util.spec_from_file_location(
    "motor_ident_calc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "identify_calc.py"))
calc = importlib.util.module_from_spec(_calc_spec)
_calc_spec.loader.exec_module(calc)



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
    p = argparse.ArgumentParser(description="电机参数辨识 v1.2.0")
    p.add_argument("--mode", required=True,
                   choices=["preset", "sensitivity", "tempcomp", "validate",
                            "rs-measure", "ls-measure", "flux-measure", "inertia-measure", "rls"])
    p.add_argument("--preset-name")
    # ---- 真·辨识计算参数（2026-12-09 补）----
    p.add_argument("--v-dc", type=float, help="rs-measure：两线端直流电压 V")
    p.add_argument("--i-dc", type=float, help="rs-measure：稳态直流电流 A")
    p.add_argument("--conn", choices=["y", "delta"], default="y", help="rs-measure：绕组接法")
    p.add_argument("--temp-c", type=float, help="rs-measure：测量时绕组温度 °C，给了则折算到 25°C")
    p.add_argument("--v-rms", type=float, help="ls-measure：注入电压有效值 V")
    p.add_argument("--i-rms", type=float, help="ls-measure：响应电流有效值 A")
    p.add_argument("--f-hz", type=float, help="ls-measure：注入频率 Hz")
    p.add_argument("--axis", choices=["d", "q"], default="d", help="ls-measure：注入轴")
    p.add_argument("--v-line-pp", type=float, help="flux-measure：线反电动势峰峰值 V")
    p.add_argument("--t-elec", type=float, help="flux-measure：电周期 s（同向过零间隔）")
    p.add_argument("--torque", type=float, help="inertia-measure：电磁转矩 N·m（或用 --kt × --current）")
    p.add_argument("--current", type=float, help="inertia-measure：加速电流 A，与 --kt 相乘得转矩")
    p.add_argument("--rpm-change", type=float, help="inertia-measure：转速变化量 rpm")
    p.add_argument("--time-s", type=float, help="inertia-measure：加速时间 s")
    p.add_argument("--friction-torque", type=float, default=None, help="inertia-measure：空载摩擦转矩 N·m")
    p.add_argument("--memory-s", type=float, help="rls：期望有效记忆窗 s")
    p.add_argument("--lam", type=float, help="rls：遗忘因子 λ (0,1)")
    p.add_argument("--rs", type=float); p.add_argument("--ls", type=float)
    p.add_argument("--psi-f", type=float); p.add_argument("--pole-pairs", type=int, default=1)
    p.add_argument("--j", type=float); p.add_argument("--kt", type=float); p.add_argument("--b", type=float, default=0)
    p.add_argument("--bw", type=float); p.add_argument("--zeta", type=float, default=0.707)
    p.add_argument("--ts", type=float, default=50e-6)
    p.add_argument("--pwm-freq", type=float)
    p.add_argument("--variation", type=float, default=30)
    p.add_argument("--loop", choices=["current", "speed", "position"], default="current")
    p.add_argument("--temp-min", type=float, default=25)
    p.add_argument("--temp-max", type=float, default=125)
    p.add_argument("--temp-points", type=int, default=5)
    p.add_argument("--magnet-type", default="NdFeB")
    args = p.parse_args()
    _bad = _check_positive(**{
        k: getattr(args, k, None) for k in (
            "vbus", "rs", "ls", "psi_f", "j", "kt", "bw", "pwm_freq",
            "rated_current", "rated_speed", "max_speed", "deadtime",
            "kp", "ki", "ts", "i_ripple", "freq", "pmax",
            "v_dc", "i_dc", "v_rms", "i_rms", "f_hz", "v_line_pp", "t_elec",
            "torque", "current", "rpm_change", "time_s", "friction_torque", "memory_s")
    })
    if _bad:
        print(json.dumps({"error": _bad, "hint": "物理参数无意义时不给假结果，请修正输入"}, ensure_ascii=False))
        return 1

    r = {}
    m = args.mode
    if m == "preset":
        r["preset"] = core.get_motor_preset(args.preset_name)
    elif m == "sensitivity":
        if any(x is None for x in (args.rs, args.ls, args.j, args.kt, args.bw)):
            return _err("sensitivity 需要 --rs --ls --j --kt --bw")
        # 2026-12-09 修复：core.sensitivity_analysis 只收 (base_params, loop_type,
        # variation_pct) 三个参数，旧代码多传 args.bw；且 base_params 缺 "bw" 键
        # （函数内部 base_params["bw"] 会 KeyError）。bw/zeta 并入字典。
        r["sensitivity"] = core.sensitivity_analysis(
            {"Rs": args.rs, "Ls": args.ls, "J": args.j, "Kt": args.kt,
             "B": args.b, "bw": args.bw, "zeta": args.zeta},
            args.loop, args.variation)
    elif m == "tempcomp":
        if any(x is None for x in (args.rs, args.ls, args.psi_f)):
            return _err("tempcomp 需要 --rs --ls --psi-f")
        r["tempcomp"] = core.calculate_tempcomp(
            args.rs, args.ls, args.psi_f, args.bw or 1000, args.pole_pairs,
            args.temp_min, args.temp_max, args.temp_points, args.magnet_type)
    elif m == "rs-measure":
        if args.v_dc is None or args.i_dc is None:
            return _err("rs-measure 需要 --v-dc --i-dc（可选 --conn y|delta、--temp-c）")
        r["rs_measure"] = calc.rs_from_dc(args.v_dc, args.i_dc, args.conn, args.temp_c)
    elif m == "ls-measure":
        if any(x is None for x in (args.v_rms, args.i_rms, args.f_hz, args.rs)):
            return _err("ls-measure 需要 --v-rms --i-rms --f-hz --rs（可选 --axis d|q）")
        r["ls_measure"] = calc.ls_from_injection(args.v_rms, args.i_rms, args.f_hz, args.rs, args.axis)
    elif m == "flux-measure":
        if args.v_line_pp is None or args.t_elec is None:
            return _err("flux-measure 需要 --v-line-pp --t-elec（电周期 s）")
        r["flux_measure"] = calc.flux_from_bemf(args.v_line_pp, args.t_elec)
    elif m == "inertia-measure":
        t_em = args.torque
        if t_em is None and args.kt is not None and args.current is not None:
            t_em = args.kt * args.current
        if t_em is None or args.rpm_change is None or args.time_s is None:
            return _err("inertia-measure 需要 (--torque 或 --kt × --current) --rpm-change --time-s")
        t_fric = args.friction_torque or 0.0
        if t_em - t_fric <= 0:
            return _err("净加速转矩须为正：电磁转矩 %.4g 未超过摩擦转矩 %.4g" % (t_em, t_fric))
        out = calc.inertia_from_accel(t_em - t_fric, args.rpm_change, args.time_s)
        out["T_electromagnetic_Nm"] = t_em
        out["T_friction_Nm"] = t_fric
        r["inertia_measure"] = out
    elif m == "rls":
        r["rls"] = calc.rls_forgetting(args.ts, args.memory_s, args.lam)
    else:  # validate
        if any(x is None for x in (args.rs, args.ls, args.j, args.kt, args.bw)):
            return _err("validate 需要 --rs --ls --j --kt --bw")
        # 2026-12-09 修复：core 签名 (Rs, Ls, psi_f, J, Kt, B, pole_pairs, Ts, bw,
        # pwm_freq_khz, psi_f_provided)，旧代码按 (...B, bw, Ts, pwm_freq, pole_pairs)
        # 传，导致 bw 落到 pole_pairs 位、pwm_freq 落到 bw 位、极对数落到 pwm_freq 位
        # ——不崩溃但所有校验结论全错。改用关键字参数钉死。
        r["validate"] = core.validate_params(
            Rs=args.rs, Ls=args.ls, psi_f=args.psi_f, J=args.j, Kt=args.kt, B=args.b,
            pole_pairs=args.pole_pairs, Ts=args.ts, bw=args.bw,
            pwm_freq_khz=args.pwm_freq,
            psi_f_provided=args.psi_f is not None)

    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python identify.py --help"}, ensure_ascii=False))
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
