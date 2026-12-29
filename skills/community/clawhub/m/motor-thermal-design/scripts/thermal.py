#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""电机驱动热设计与损耗计算（L6 工程交付），纯标准库。

公式与算例来自 TI 原厂手册，每条输出带 source：
  1. TI DRV8962 数据手册 §8.1.1.2（Power Dissipation / Junction Temperature）
     P_HB = Rds(on)×IL² + [(2×Vd×tD) + (VM×tRF)]×IL×fPWM
     P_TOT = n×P_HB + P_Q
     Tj = Ta + P_TOT×θJA
     算例：VM=24V, IL=3A, Rds=53mΩ, Vd=1V, tD=300ns, tRF=70ns, f=20kHz,
           n=4, PQ=0.096W, θJA=22.2°C/W, Ta=25°C
           → P_HB=0.614W, P_TOT=2.552W, Tj=81.7°C
     URL: https://ti.com/document-viewer/DRV8962/datasheet
  2. TI SLVA505（Thermal Estimations）：瞬态热阻 RθJA 表、结温估算、
     热管理技术（连续顶层铺铜、1.5–2oz 铜、直接连接热过孔）。
     URL: https://ti.com/lit/SLVA505
  3. TI SLYY193：E_RR = (VIN×IL×tRR) + (VIN×QRR)，反向恢复损耗；
     RθJA 随裸片面积缩小指数恶化。
     URL: https://ti.com/lit/SLYY193

边界：
  - θJA 强依赖 PCB/散热/气流，本工具用用户给的值，不给"标准 θJA"默认真相
  - 结温超限判 FAIL 只是数值判据，不等于热设计通过——还需实测热像/热电偶
  - 效率地图需真实转速-转矩-电流数据，本工具不凭空生成
"""
import argparse
import json
import math
import sys

SCHEMA_VERSION = 1


def half_bridge_loss(il, rds_on, vd, td_ns, vm, trf_ns, fpwm_khz, duty=None):
    """半桥总损耗。TI DRV8962 §8.1.1.2.1 原式，导通按 IL² 不是 IL²×D（手册口径）。"""
    if min(il, rds_on, vd, vm, fpwm_khz) <= 0 or td_ns < 0 or trf_ns < 0:
        raise ValueError("电流/电阻/电压/频率必须为正，时间不可为负")
    p_cond = rds_on * il * il
    p_sw = ((2 * vd * td_ns * 1e-9) + (vm * trf_ns * 1e-9)) * il * (fpwm_khz * 1000)
    return {
        "P_cond_W": round(p_cond, 6),
        "P_switch_W": round(p_sw, 6),
        "P_HB_W": round(p_cond + p_sw, 6),
        "formula": "P_HB = Rds(on)×IL² + [(2×Vd×tD)+(VM×tRF)]×IL×fPWM",
        "source": "TI DRV8962 datasheet §8.1.1.2.1",
        "note": "tD=死区、tRF=输出上升/下降时间；按手册口径未乘占空比 D",
    }


def junction_temp(p_tot, ta, theta_ja, limit_c=150):
    """结温估算 Tj = Ta + P_TOT×θJA。判据：结温 < limit（默认 150°C）。"""
    if p_tot < 0 or theta_ja <= 0:
        raise ValueError("功耗非负、θJA 必须为正")
    tj = ta + p_tot * theta_ja
    return {
        "Tj_C": round(tj, 3),
        "Ta_C": ta,
        "theta_JA_C_per_W": theta_ja,
        "P_TOT_W": round(p_tot, 6),
        "limit_C": limit_c,
        "margin_C": round(limit_c - tj, 3),
        "formula": "Tj = Ta + P_TOT × θJA = %g + %g × %g" % (ta, p_tot, theta_ja),
        "verdict": {
            "item": "结温",
            "status": "PASS" if tj < limit_c else "FAIL",
            "reason": "Tj=%.2f°C vs 上限 %g°C（余量 %.2f°C）；θJA 强依赖 PCB/散热/气流，需实测复核" % (
                tj, limit_c, limit_c - tj),
        },
        "source": "TI DRV8962 datasheet §8.1.1.2.2 + TI SLVA505",
        "caveats": [
            "θJA 强依赖 PCB 铺铜/铜厚/热过孔/气流——不给默认'标准值'，必须用户给实测或手册值",
            "DRV8962 DDW 包在 JEDEC 标准 PCB 上 θJA=22.2°C/W；带合适散热器 DDV 包接近 5°C/W",
            "瞬态工况用瞬态热阻表（SLVA505 §1.5），稳态 θJA 不能套瞬时脉冲",
        ],
    }


def total_loss(n_hb, p_hb, p_quiescent_w):
    """总损耗 P_TOT = n×P_HB + P_Q。"""
    if n_hb < 1 or p_hb < 0 or p_quiescent_w < 0:
        raise ValueError("半桥数 >=1，损耗非负")
    return {
        "P_TOT_W": round(n_hb * p_hb + p_quiescent_w, 6),
        "n_half_bridges": n_hb,
        "P_HB_W": p_hb,
        "P_quiescent_W": p_quiescent_w,
        "formula": "P_TOT = n × P_HB + P_Q",
        "source": "TI DRV8962 datasheet §8.1.1.2.1",
    }


def reverse_recovery_loss(vin, il, trr_ns, qrr_c):
    """反向恢复损耗 E_RR = VIN×IL×tRR + VIN×QRR（TI SLYY193 Eq.4）。"""
    if min(vin, il) <= 0 or trr_ns < 0 or qrr_c < 0:
        raise ValueError("电压电流为正、时间与电荷非负")
    e = vin * il * trr_ns * 1e-9 + vin * qrr_c
    return {
        "E_RR_J": round(e, 9),
        "P_RR_W_at_20kHz": round(e * 20000, 6),
        "formula": "E_RR = (VIN×IL×tRR) + (VIN×QRR)",
        "source": "TI SLYY193 Eq.4",
        "caveat": "降低开通死区可大幅缓解；但死区过小有直通风险（Q15）",
    }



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
    p = argparse.ArgumentParser(description="电机驱动热设计与损耗计算 v1.0.0")
    p.add_argument("--calc", required=True,
                   choices=["half-bridge-loss", "junction-temp", "total-loss", "reverse-recovery"])
    p.add_argument("--il", type=float, help="负载电流 A")
    p.add_argument("--rds", type=float, help="导通电阻 Ω")
    p.add_argument("--vd", type=float, default=1.0, help="体二极管压降 V（默认 1V，DRV8962 口径）")
    p.add_argument("--td", type=float, default=300, help="死区 ns（默认 300ns，DRV8962 口径）")
    p.add_argument("--vm", type=float, help="母线电压 V")
    p.add_argument("--trf", type=float, default=70, help="上升/下降时间 ns（默认 70ns）")
    p.add_argument("--fpwm", type=float, help="PWM 频率 kHz")
    p.add_argument("--n-hb", type=int, help="同时开关的半桥数")
    p.add_argument("--p-hb", type=float, help="单个半桥损耗 W（total-loss 用）")
    p.add_argument("--pq", type=float, default=0, help="静态功耗 W")
    p.add_argument("--p-tot", type=float, help="总功耗 W（junction-temp 用）")
    p.add_argument("--ta", type=float, default=25, help="环境温度 °C")
    p.add_argument("--theta-ja", type=float, help="结到环境热阻 °C/W")
    p.add_argument("--limit", type=float, default=150, help="结温上限 °C（默认 150）")
    p.add_argument("--trr", type=float, default=0, help="反向恢复时间 ns")
    p.add_argument("--qrr", type=float, default=0, help="反向恢复电荷 C")
    _a7_register(p)
    args = p.parse_args()
    _a7_err_obj, _a7_inputs = _a7_apply(p, args, sys.argv[1:])
    if _a7_err_obj is not None:
        print(json.dumps(_a7_err_obj, ensure_ascii=False))
        return 2

    try:
        if args.calc == "half-bridge-loss":
            need = ("il", "rds", "vm", "fpwm")
            if any(getattr(args, k) is None for k in need):
                return _err("half-bridge-loss 需要 --il --rds --vm --fpwm")
            r = half_bridge_loss(args.il, args.rds, args.vd, args.td, args.vm, args.trf, args.fpwm)
        elif args.calc == "junction-temp":
            if args.p_tot is None or args.theta_ja is None:
                return _err("junction-temp 需要 --p-tot --theta-ja")
            r = junction_temp(args.p_tot, args.ta, args.theta_ja, args.limit)
        elif args.calc == "total-loss":
            if args.n_hb is None or args.p_hb is None:
                return _err("total-loss 需要 --n-hb --p-hb")
            r = total_loss(args.n_hb, args.p_hb, args.pq)
        else:
            if args.vm is None or args.il is None:
                return _err("reverse-recovery 需要 --vm --il（可选 --trr --qrr）")
            r = reverse_recovery_loss(args.vm, args.il, args.trr, args.qrr)
    except ValueError as e:
        return _err(str(e))

    r["schema"] = SCHEMA_VERSION
    if isinstance(r, dict):
        if _a7_inputs:
            r["inputsWithSource"] = _a7_inputs
        if getattr(args, "risk_label", False):
            r["riskLabel"] = _a7_risk_label(args)
    if _a7_result_nonfinite(r):
        print(json.dumps({"error": "计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT"}, ensure_ascii=False, allow_nan=False))
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


def _err(msg):
    print(json.dumps({"error": msg, "hint": "python thermal.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
