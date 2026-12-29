#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机机械与反馈侧计算（motor-mechatronics-calc，2026-12-09 新增）。纯标准库。

覆盖此前整个专家包没有工具的机械谐振与位置反馈两类问题：
  resonance    双惯量谐振 / 反谐振频率
  notch        陷波器设计与双线性离散化
  encoder-res  编码器角度分辨率与 M 法测速分辨率
  hall-table   三霍尔扇区表
  align-offset 编码器电角度零位偏置与运行时电角度
  pole-pairs   极对数测定
"""

import argparse
import json
import math
import sys

HALL_ORDER = (0b101, 0b100, 0b110, 0b010, 0b011, 0b001)   # 常见顺序，随相序/安装而异


def resonance(j_motor, j_load, k_shaft):
    """双惯量模型：Jm — 轴刚度 Ks — Jl。

    反谐振（抗谐振）频率 far = (1/2π)·√(Ks/Jl)        ——电机侧看，负载惯性"不动"
    谐振（共振）频率     fr  = (1/2π)·√(Ks·(Jm+Jl)/(Jm·Jl)) = far·√(1 + Jl/Jm)
    """
    if j_motor <= 0 or j_load <= 0 or k_shaft <= 0:
        raise ValueError("j_motor / j_load / k_shaft 必须为正")
    w_ar = math.sqrt(k_shaft / j_load)
    w_r = math.sqrt(k_shaft * (j_motor + j_load) / (j_motor * j_load))
    far, fr = w_ar / (2 * math.pi), w_r / (2 * math.pi)
    return {
        "anti_resonance_Hz": far,
        "resonance_Hz": fr,
        "inertia_ratio_Jl_over_Jm": round(j_load / j_motor, 6),
        "ratio_fr_over_far": round(math.sqrt(1 + j_load / j_motor), 6),
        "formula": ("far=(1/2π)√(Ks/Jl)；fr=(1/2π)√(Ks·(Jm+Jl)/(Jm·Jl))"
                    " = %g×√(1+%g/%g)" % (far, j_load, j_motor)),
        "source": "双惯量扭转振子特征方程（Jm·Jl·s² + Ks·(Jm+Jl) = 0；负载固定时 Jl·s² + Ks = 0）",
        "verdict": {
            "item": "速度环带宽相对反谐振频率",
            "status": "UNVERIFIED",
            "reason": ("工程经验：速度环带宽宜低于反谐振频率的 1/3（far/3 = %.2f Hz）；"
                       "这是经验口径非标准，最终以实测扫频为准" % (far / 3.0)),
        },
        "caveats": [
            "Ks 是扭转刚度（N·m/rad），联轴器/减速器/丝杠各自刚度串联后按 1/K 求和等效",
            "惯量比 Jl/Jm > 10 时谐振与反谐振频率靠得很近，陷波难分开，优先改机械或加减速机",
        ],
    }


def notch(f_notch, ts, zeta_zero=0.1, zeta_pole=0.707):
    """二阶陷波器 N(s) = (s² + 2ζz·ωn·s + ωn²) / (s² + 2ζp·ωn·s + ωn²)，双线性离散化 s = (2/Ts)·(z−1)/(z+1)。

    输出差分方程系数（已按 a0 归一）：
      y[n] = b0·x[n] + b1·x[n−1] + b2·x[n−2] − a1·y[n−1] − a2·y[n−2]
    """
    if f_notch <= 0 or ts <= 0:
        raise ValueError("f_notch / ts 必须为正")
    if not (0.0 < zeta_zero < 1.0) or not (0.0 < zeta_pole < 1.0):
        raise ValueError("阻尼比须在 (0,1) 开区间")
    if f_notch >= 0.5 / ts:
        raise ValueError("陷波频率 %.1f Hz 不满足奈奎斯特（< %.1f Hz）" % (f_notch, 0.5 / ts))
    wn = 2.0 * math.pi * f_notch
    c = 2.0 / ts

    def _bilin(n2, n1, n0):
        return [n2 * c * c + n1 * c + n0, 2.0 * n0 - 2.0 * n2 * c * c, n2 * c * c - n1 * c + n0]

    num = _bilin(1.0, 2.0 * zeta_zero * wn, wn * wn)
    den = _bilin(1.0, 2.0 * zeta_pole * wn, wn * wn)
    a0 = den[0]
    depth = zeta_zero / zeta_pole          # 连续域在 ωn 处的幅值 |N(jωn)|
    return {
        "f_notch_Hz": f_notch,
        "Ts_s": ts,
        "zeta_zero": zeta_zero,
        "zeta_pole": zeta_pole,
        "continuous": {"num": [1.0, round(2.0 * zeta_zero * wn, 8), round(wn * wn, 8)],
                       "den": [1.0, round(2.0 * zeta_pole * wn, 8), round(wn * wn, 8)]},
        "discrete_bilinear": {
            "b": [round(v / a0, 10) for v in num],
            "a": [1.0, round(den[1] / a0, 10), round(den[2] / a0, 10)],
        },
        "difference_equation": "y[n] = b0·x[n] + b1·x[n-1] + b2·x[n-2] - a1·y[n-1] - a2·y[n-2]",
        "depth_at_wn_linear": round(depth, 6),
        "formula": ("N(s)=(s²+2ζz·ωn·s+ωn²)/(s²+2ζp·ωn·s+ωn²)；s=(2/Ts)(z−1)/(z+1)；"
                    "ωn=2π·%g=%g rad/s" % (f_notch, wn)),
        "source": "标准二阶陷波器；双线性变换（Tustin，无预畸变）",
        "caveats": [
            "陷波频率必须对准实测谐振峰（扫频或撞击测试），用错频率等于白加相位滞后",
            "ζz 越小陷波越窄、对频率误差越敏感；谐振频率会随负载/温度漂移时留够宽度",
        ],
    }


def encoder_resolution(ppr, mult=4, ts_s=None, max_rpm=None, pole_pairs=None):
    """角度分辨率 360/(ppr·mult)；M 法测速分辨率 Δn = 60/(ppr·mult·Ts) rpm。"""
    if ppr <= 0 or mult not in (1, 2, 4):
        raise ValueError("ppr 必须为正、mult 只能是 1/2/4")
    cpr = ppr * mult
    out = {
        "counts_per_rev": cpr,
        "angle_resolution_deg": round(360.0 / cpr, 6),
        "formula_angle": "Δθ = 360/(ppr·mult) = 360/%d = %.6f°" % (cpr, 360.0 / cpr),
        "source": "增量编码器四倍频计数定义；M 法（固定时间窗计脉冲）测速分辨率 Δn = 60/(CPR·Ts)",
    }
    if pole_pairs is not None:
        if pole_pairs < 1:
            raise ValueError("pole_pairs 必须 >= 1")
        out["electrical_angle_resolution_deg"] = round(360.0 / cpr * pole_pairs, 6)
    if ts_s is not None:
        if ts_s <= 0:
            raise ValueError("ts_s 必须为正")
        dn = 60.0 / (cpr * ts_s)
        out["speed_resolution_rpm_Mmethod"] = round(dn, 6)
        out["speed_window_s"] = ts_s
        if max_rpm is not None:
            if max_rpm <= 0:
                raise ValueError("max_rpm 必须为正")
            out["pulses_per_window_at_max_rpm"] = round(max_rpm / 60.0 * cpr * ts_s, 3)
            out["speed_quantization_percent_at_max_rpm"] = round(100.0 * dn / max_rpm, 4)
    return out


def hall_table(state=None):
    """三霍尔 60° 扇区表。state 给 3 位二进制（如 101）时给出所在扇区与中心电角度。"""
    rows = []
    for i, s in enumerate(HALL_ORDER):
        rows.append({"hall": format(s, "03b"), "sector": i + 1,
                     "elec_angle_from_deg": i * 60, "elec_angle_to_deg": (i + 1) * 60,
                     "center_deg": i * 60 + 30})
    out = {
        "table": rows,
        "source": "120° 导通三霍尔布置：每 60° 机械角切换一次状态，一个电周期 6 个状态",
        "caveats": [
            "状态↔角度的对应随相序、霍尔安装方向与旋转方向而变——上机前必须用直流注入对齐实测校正",
            "一个机械周期内霍尔状态重复 极对数 次，霍尔只能给出 60° 电角度粒度的位置",
        ],
    }
    if state is not None:
        st = int(str(state), 2) if isinstance(state, str) and set(state) <= set("01") else state
        if st in (0, 7):
            raise ValueError("霍尔状态 %s 非法（000/111 表示断线或短路）" % format(st, "03b"))
        if st not in HALL_ORDER:
            raise ValueError("霍尔状态 %s 不在 120° 导通序列内" % format(st, "03b"))
        r = next(x for x in rows if x["hall"] == format(st, "03b"))
        out["state"] = r
    return out


def align_offset(enc_at_align, counts_per_rev, pole_pairs, enc_now=None):
    """电角度零位标定：把转子定向到电角度 0（d 轴直流注入）时读编码器 enc_at_align。

    θ_mech = 360·(enc − enc_align)/CPR；θ_elec = (pole_pairs·θ_mech) mod 360。
    """
    if counts_per_rev <= 0 or pole_pairs < 1:
        raise ValueError("counts_per_rev 必须为正、pole_pairs >= 1")
    theta_mech = 0.0                                  # 标定点本身定义为机械零位
    offset_counts = enc_at_align % counts_per_rev
    out = {
        "counts_per_rev": counts_per_rev,
        "pole_pairs": pole_pairs,
        "offset_counts_modulo_rev": offset_counts,
        "offset_deg_mech": round(360.0 * offset_counts / counts_per_rev, 6),
        "align_point_mech_deg": theta_mech,
        "formula": "θ_elec = (p·360·(enc − enc_align)/CPR) mod 360",
        "source": "电角度 = 极对数 × 机械角度；d 轴直流注入对齐法（编码器零位标定）",
        "caveats": [
            "标定时必须确认转子停在 d 轴（注入电流足够克服齿槽与摩擦，且重复三次读数一致）",
            "绝对编码器直接记 offset_counts；增量编码器上电需另做回零或先对齐",
        ],
    }
    if enc_now is not None:
        th = (pole_pairs * 360.0 * (enc_now - enc_at_align) / counts_per_rev) % 360.0
        out["elec_angle_deg_now"] = round(th, 6)
        out["mech_angle_deg_now"] = round((360.0 * (enc_now - enc_at_align) / counts_per_rev) % 360.0, 6)
    return out


def pole_pairs_count(hall_edges=None, bemf_cycles=None):
    """手转一整圈：霍尔跳变次数 / 6，或反电动势完整周期数。"""
    if hall_edges is None and bemf_cycles is None:
        raise ValueError("hall_edges 与 bemf_cycles 至少给一个")
    res = {}
    if hall_edges is not None:
        if hall_edges <= 0 or hall_edges % 6:
            raise ValueError("霍尔一圈跳变次数应为 6 的整数倍（收到 %s），多半是没转满一圈" % hall_edges)
        res["from_hall_edges"] = hall_edges // 6
    if bemf_cycles is not None:
        if bemf_cycles <= 0:
            raise ValueError("bemf_cycles 必须为正")
        res["from_bemf_cycles"] = bemf_cycles
    vals = set(res.values())
    res["consistent"] = len(vals) == 1
    res["pole_pairs"] = vals.pop() if len(vals) == 1 else None
    res["source"] = "一个机械周期内电周期数 = 极对数；三霍尔一个电周期 6 次跳变"
    return res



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
    p = argparse.ArgumentParser(description="电机机械与反馈侧计算 v1.0.0（谐振/陷波/编码器/霍尔/对齐/极对数）")
    p.add_argument("--calc", required=True,
                   choices=["resonance", "notch", "encoder-res", "hall-table", "align-offset", "pole-pairs"])
    p.add_argument("--j-motor", type=float, help="resonance：电机惯量 kg·m²")
    p.add_argument("--j-load", type=float, help="resonance：负载惯量 kg·m²")
    p.add_argument("--k-shaft", type=float, help="resonance：轴扭转刚度 N·m/rad")
    p.add_argument("--f-notch", type=float, help="notch：陷波频率 Hz")
    p.add_argument("--ts", type=float, default=50e-6, help="notch：采样周期 s（默认 50µs）")
    p.add_argument("--zeta-zero", type=float, default=0.1, help="notch：零点阻尼比（越小越窄）")
    p.add_argument("--zeta-pole", type=float, default=0.707, help="notch：极点阻尼比")
    p.add_argument("--ppr", type=int, help="encoder-res：编码器每转脉冲数")
    p.add_argument("--mult", type=int, choices=[1, 2, 4], default=4, help="encoder-res：倍频数")
    p.add_argument("--ts-s", type=float, help="encoder-res：M 法测速时间窗 s")
    p.add_argument("--max-rpm", type=float, help="encoder-res：最高转速 rpm（给了出量化占比）")
    p.add_argument("--pole-pairs", type=int, help="encoder-res：极对数（给了出电角度分辨率）")
    p.add_argument("--state", help="hall-table：3 位霍尔状态，如 101")
    p.add_argument("--enc-align", type=float, help="align-offset：d 轴对齐时的编码器读数")
    p.add_argument("--cpr", type=float, help="align-offset：每转计数（ppr×倍频）")
    p.add_argument("--enc-now", type=float, help="align-offset：运行中编码器读数（给了出当前电角度）")
    p.add_argument("--hall-edges", type=int, help="pole-pairs：手转一圈霍尔跳变次数")
    p.add_argument("--bemf-cycles", type=int, help="pole-pairs：手转一圈反电动势周期数")
    _a7_register(p)
    args = p.parse_args()
    _a7_err_obj, _a7_inputs = _a7_apply(p, args, sys.argv[1:])
    if _a7_err_obj is not None:
        print(json.dumps(_a7_err_obj, ensure_ascii=False))
        return 2
    try:
        c = args.calc
        if c == "resonance":
            if any(x is None for x in (args.j_motor, args.j_load, args.k_shaft)):
                return _err("resonance 需要 --j-motor --j-load --k-shaft")
            out = resonance(args.j_motor, args.j_load, args.k_shaft)
        elif c == "notch":
            if args.f_notch is None:
                return _err("notch 需要 --f-notch（--ts 默认 50µs）")
            out = notch(args.f_notch, args.ts, args.zeta_zero, args.zeta_pole)
        elif c == "encoder-res":
            if args.ppr is None:
                return _err("encoder-res 需要 --ppr（--mult 默认 4）")
            out = encoder_resolution(args.ppr, args.mult, args.ts_s, args.max_rpm, args.pole_pairs)
        elif c == "hall-table":
            out = hall_table(args.state)
        elif c == "align-offset":
            if any(x is None for x in (args.enc_align, args.cpr)) or args.pole_pairs is None:
                return _err("align-offset 需要 --enc-align --cpr --pole-pairs（可选 --enc-now）")
            out = align_offset(args.enc_align, args.cpr, args.pole_pairs, args.enc_now)
        else:
            if args.hall_edges is None and args.bemf_cycles is None:
                return _err("pole-pairs 需要 --hall-edges 或 --bemf-cycles")
            out = pole_pairs_count(args.hall_edges, args.bemf_cycles)
            if not out["consistent"]:
                out["error"] = "霍尔跳变/6（%s）与反电动势周期数（%s）不一致，多半是没转满一圈或计数有误" % (
                    out.get("from_hall_edges"), out.get("from_bemf_cycles"))
        out["schema"] = 1
        if isinstance(out, dict):
            if _a7_inputs:
                out["inputsWithSource"] = _a7_inputs
            if getattr(args, "risk_label", False):
                out["riskLabel"] = _a7_risk_label(args)
        if _a7_result_nonfinite(out):
            print(json.dumps({"error": "计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                              "code": "E_NONFINITE_RESULT"}, ensure_ascii=False, allow_nan=False))
            return 2
        print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if "error" not in out else 1
    except (ValueError, TypeError) as e:
        print(json.dumps({"error": "参数校验未通过: %s" % e, "hint": "python mechatronics.py --help"},
                         ensure_ascii=False))
        return 1


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python mechatronics.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
