#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机控制代码生成套件 CLI。

从 motor-pid-tuner 拆出的 7 个越界模式：qformat/export/svpwm/platform/feedforward/code。
函数实体在 core.py（原样抽取，零依赖），本文件只做参数解析与输出组织。
"""
import argparse
import json
import os
import sys

# 普通模块导入（同目录 core.py / svpwm_calc.py）：不再用 importlib 动态 exec，
# 便于静态分析（2026-12-22 修，ClawHub 复审）。
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import core            # noqa: E402
import svpwm_calc      # noqa: E402

# ---------- PID 核心：仅 --full 需要，按需加载 ----------
# 2026-12-09 修：原来在模块导入时无条件加载兄弟技能 motor-pid-tuner/main.py。
# 后果是 qformat / svpwm-calc 这些根本用不到 PID 的模式也被拖崩——
# 单独安装 motor-codegen-suite 时同级目录没有 motor-pid-tuner，
# codegen.py 一导入就抛 importlib 异常（干净环境实测抓到，源码树里跑不出来）。
def _load_pid():
    """加载 PID 三环参数计算核心（--full 专用）。

    安全约束：只从固定位置加载——与本技能同级的 motor-pid-tuner/main.py，
    且 realpath 必须落在该固定目录内；不再读 MOTOR_PID_MAIN 环境变量
    （2026-12-22 修：环境变量可指向任意 Python 文件 → 任意代码执行）。
    """
    here = os.path.dirname(os.path.abspath(__file__))                 # .../scripts
    skills_dir = os.path.dirname(os.path.dirname(here))               # .../skills
    expected_dir = os.path.realpath(os.path.join(skills_dir, "motor-pid-tuner"))
    main_path = os.path.realpath(os.path.join(expected_dir, "main.py"))
    if not (main_path == os.path.join(expected_dir, "main.py")
            and os.path.isfile(main_path)):
        raise RuntimeError(
            "--full 完整代码生成需要同级的 motor-pid-tuner 技能（它提供 PID 三环参数计算）。\n"
            "两种做法：\n"
            "  1) 同时安装 motor-pid-tuner 技能（与本技能同目录）；\n"
            "  2) 改用单环：--mode code --loop current --kp --ki（不需要 PID 核心）。")
    # 固定路径已校验；用 sys.path 临时前置 + 普通 import（不再动态 exec）。
    sys.path.insert(0, expected_dir)
    try:
        import main as mod
    finally:
        try:
            sys.path.remove(expected_dir)
        except ValueError:
            pass
    return mod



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
    p = argparse.ArgumentParser(description="电机控制代码生成套件 v1.2.2")
    p.add_argument("--mode", required=True,
                   choices=["qformat", "export", "svpwm", "svpmw", "svpwm-calc", "platform", "feedforward", "code"])
    p.add_argument("--valpha", type=float, help="svpwm-calc：α 轴电压 V")
    p.add_argument("--vbeta", type=float, help="svpwm-calc：β 轴电压 V")
    p.add_argument("--timer-clk", type=float, help="platform：定时器时钟 MHz（stm32 默认 168，gd32 默认 120）")
    p.add_argument("--rs", type=float); p.add_argument("--ls", type=float)
    p.add_argument("--j", type=float); p.add_argument("--kt", type=float)
    p.add_argument("--b", type=float, default=0); p.add_argument("--bw", type=float)
    p.add_argument("--zeta", type=float, default=0.707)
    p.add_argument("--kp", type=float); p.add_argument("--ki", type=float); p.add_argument("--kd", type=float, default=0)
    p.add_argument("--ts", type=float, default=50e-6)
    p.add_argument("--vbus", type=float, default=24.0)
    p.add_argument("--imax", type=float)
    p.add_argument("--rshunt", type=float); p.add_argument("--aop", type=float)
    p.add_argument("--vref", type=float, default=3.3)
    p.add_argument("--q-format", type=int, default=15)
    p.add_argument("--psi-f", type=float, default=0.0)
    p.add_argument("--pole-pairs", type=int, default=1)
    p.add_argument("--loop", choices=["current", "speed", "position"], default="current")
    p.add_argument("--deadtime", type=int, default=500)
    p.add_argument("--pwm-freq", type=float)
    p.add_argument("--platform-choice", default="stm32")
    p.add_argument("--c2000-adc-trigger", choices=["zero", "prd"], default="zero",
                   help="platform(c2000)：电流采样触发点。zero=TBCTR=0 下管导通中点（双电阻/下管采样，默认）；"
                        "prd=TBCTR=TBPRD 上管导通中点（三电阻在线或上管采样）")
    p.add_argument("--full", action="store_true")
    p.add_argument("--no-speed-loop", action="store_true")
    p.add_argument("--output-limit", type=float)
    args = p.parse_args()
    _check_keys = ("vbus", "rs", "ls", "psi_f", "j", "kt", "bw", "pwm_freq",
                   "rated_current", "rated_speed", "max_speed", "deadtime",
                   "kp", "ki", "ts", "i_ripple", "freq", "pmax")
    _bad = _check_positive(**{k: args.__dict__.get(k) for k in _check_keys})
    if _bad:
        print(json.dumps({"error": _bad, "hint": "物理参数无意义时不给假结果，请修正输入"}, ensure_ascii=False))
        return 1

    if args.pwm_freq is not None and args.pwm_freq > 1000:
        print(json.dumps({"error": "--pwm-freq 单位是 kHz，20kHz 写 20"}, ensure_ascii=False))
        return 2

    r = {}
    m = args.mode
    if m == "qformat":
        if args.kp is not None and args.ki is not None:
            kp, ki = args.kp, args.ki
        elif args.rs and args.ls and args.bw:
            wc = 2 * 3.141592653589793 * args.bw
            kp, ki = args.ls * wc, args.rs * wc
        else:
            return _err("qformat 需要 --kp --ki 或 --rs --ls --bw")
        imax = args.imax
        if imax is None and args.rshunt and args.aop:
            imax = args.vref / (args.rshunt * args.aop)
        if imax is None:
            imax = 10.0
        r["qformat"] = core.calculate_q_format(kp, ki, args.kd, args.ts,
                                               args.vbus, imax, args.q_format)
    elif m == "export":
        if any(x is None for x in (args.kp, args.ki, args.rs, args.ls, args.j, args.kt)):
            return _err("export 需要 --kp --ki --rs --ls --j --kt")
        r["export"] = core.export_matlab(
            {"Kp": args.kp, "Ki": args.ki, "Kd": args.kd}, args.loop)
    elif m in ("svpwm", "svpmw"):
        r["svpwm"] = core.generate_svpwm_code(args.vbus, args.deadtime)
    elif m == "svpwm-calc":
        if args.valpha is None or args.vbeta is None:
            return _err("svpwm-calc 需要 --valpha --vbeta（--vbus 默认 24）")
        r["svpwm"] = svpwm_calc.svpwm_duties(args.valpha, args.vbeta, args.vbus)
    elif m == "platform":
        if args.pwm_freq is None:
            return _err("platform 需要 --pwm-freq (kHz)")
        clk_mhz = None
        if args.timer_clk is not None:
            if args.timer_clk <= 0:
                return _err("--timer-clk 必须为正（单位 MHz）")
            clk_mhz = args.timer_clk * 1e6
        # 2026-12-09 修复：--deadtime 此前对生成代码完全不生效（DTG 硬编码 42 且只对应 250ns）
        r["platform"] = core.generate_platform_code(
            args.platform_choice,
            {"Kp": args.kp or 1.0, "Ki": args.ki or 1.0, "Kd": args.kd,
             "pwm_freq_khz": args.pwm_freq, "vbus": args.vbus,
             "imax": args.imax or 10.0, "Ts": args.ts,
             "deadtime_ns": args.deadtime, "timer_clk_hz": clk_mhz,
             "c2000_adc_trigger": args.c2000_adc_trigger})
    elif m == "feedforward":
        if any(x is None for x in (args.rs, args.ls, args.psi_f)):
            return _err("feedforward 需要 --rs --ls --psi-f")
        r["feedforward"] = core.calculate_feedforward(args.rs, args.ls, args.psi_f, args.pole_pairs)
    else:  # code
        if args.full:
            if any(x is None for x in (args.rs, args.ls, args.j, args.kt)):
                return _err("完整代码生成需要 --rs --ls --j --kt")
            bwc = args.bw or 1000
            try:
                pid = _load_pid()
            except RuntimeError as e:
                return _err(str(e), rc=3)  # rc=3 = 转介：缺兄弟技能，不是本包错误
            curr = pid.calculate_current_loop_pi(args.rs, args.ls, bwc)
            spd = pid.calculate_speed_loop_pi(args.j, args.b, args.kt, bwc / 10, args.zeta)
            pos = None if args.no_speed_loop else pid.calculate_position_loop_pid(
                args.j, args.kt, bwc / 100, args.zeta, True, args.b)
            ff = core.calculate_feedforward(args.rs, args.ls, args.psi_f, args.pole_pairs) if args.psi_f > 0 else None
            imax = args.imax or 10.0
            q = core.calculate_q_format(curr["Kp"], curr["Ki"], 0, args.ts, args.vbus, imax, args.q_format)
            r["code"] = core.generate_full_code(curr, spd, pos, ff, q, args.ts, args.vbus)
        else:
            if args.kp is None or args.ki is None:
                return _err("单环代码生成需要 --kp --ki")
            r["code"] = core.generate_c_code(args.loop, args.kp, args.ki, args.kd,
                                             args.ts, args.output_limit, args.platform_choice)

    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def _err(msg, rc=1):
    print(json.dumps({"error": msg, "hint": "python codegen.py --help"}, ensure_ascii=False))
    return rc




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
