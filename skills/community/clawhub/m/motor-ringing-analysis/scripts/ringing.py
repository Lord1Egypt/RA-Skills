#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""开关节点振铃量化与 RC 缓冲设计（L1/L6），纯标准库。

公式与判据来自 TI SLPA010（Ringing Reduction Techniques for NexFET）原厂应用报告：
  - 80% 电压裕度：Vds 峰值不应超过击穿电压的 80%（25V 管 ≤20V）
  - 寄生电感 L_P = 1/(2π·F_P·√C_P)
  - 最优阻尼 R_snub = 1/(4π·F_P·C_P)（= ½√(L_P/C_P)）
  - C_snub 取 0.5~2×C_P
  - 缓冲损耗 P_snub = ½·C_snub·V²·F_SW
  - 自举/栅极电阻降低振铃峰值但不改变振荡频率，代价是开关损耗增加
  - 测量：短地线差分探头尽量靠近器件；3 英寸地线会人为抬高振铃读数

TI SLVA714 实测（Smart Gate Driver IDRIVE 与 EMI）：
  IDRIVE 10/20mA → 35/65/160MHz 峰值 <0 dBμV/m
  IDRIVE 200/400mA → 28/12 dBμV/m（35/65MHz）
  → 降低驱动电流可显著抑制振铃/EMI，但过慢增加损耗

URL:
  http://www.ti.com/lit/an/slpa010/slpa010.pdf
  https://www.ti.com.cn/cn/lit/an/zhca637/zhca637.pdf
  https://ti.com/lit/SLVA714
"""
import argparse
import json
import math
import sys

SCHEMA_VERSION = 1
VOLTAGE_MARGIN = 0.8   # TI SLPA010：客户通常用 80% 电压裕度


def voltage_margin(v_peak, v_breakdown, margin=VOLTAGE_MARGIN):
    """振铃峰值电压裕度判据：Vpeak <= 0.8 × Vbreakdown。"""
    if v_peak <= 0 or v_breakdown <= 0:
        raise ValueError("峰值电压与击穿电压必须为正")
    allowed = v_breakdown * margin
    ok = v_peak <= allowed
    return {
        "V_peak_V": v_peak,
        "V_breakdown_V": v_breakdown,
        "allowed_V": round(allowed, 3),
        "headroom_V": round(allowed - v_peak, 3),
        "utilization_percent": round(100 * v_peak / v_breakdown, 2),
        "verdict": {
            "item": "开关节点电压裕度",
            "status": "PASS" if ok else "FAIL",
            "reason": ("Vpeak=%.1fV vs 允许 %.1fV（%.0f%%×%.0fV）；%s" % (
                v_peak, allowed, margin * 100, v_breakdown,
                "裕度足够" if ok else "超 80% 裕度——振铃尖峰可能击穿，需优化布局/加缓冲")),
        },
        "source": "TI SLPA010 §1（客户通常用 80% 电压裕度；25V 管不应超过 20V）",
        "caveat": "Vpeak 必须用短地线的差分探头靠近器件测量——3 英寸地线会人为抬高读数（SLPA010 §2）",
    }


def parasitic_inductance(fp_hz, cp_f):
    """L_P = 1/(2π·F_P·√C_P)。F_P=实测振铃频率，C_P=寄生电容（从 CoSS 估）。"""
    if fp_hz <= 0 or cp_f <= 0:
        raise ValueError("振铃频率与寄生电容必须为正")
    # LC 谐振 f = 1/(2π√(LC)) → L = 1/((2πf)²·C)
    # 注：SLPA010 原文在 PDF→文本转换时该分式丢了平方，按物理定义复原；
    #     复原后与原文 step 5 的 R_snub=1/(4πF_P·C_P) 自洽（见 snubber_design 测试）。
    lp = 1.0 / ((2 * math.pi * fp_hz) ** 2 * cp_f)
    return {
        "L_parasitic_H": lp,
        "L_parasitic_nH": round(lp * 1e9, 4),
        "formula": "L_P = 1/((2π·F_P)²·C_P) = 1/((2π×%g)²×%g)" % (fp_hz, cp_f),
        "source": "TI SLPA010 §Optimized Switch-Node Snubber step 2/3（LC 谐振物理定义复原）",
        "caveat": "C_P 取同步管在 VDS=VIN 时的 CoSS（数据手册值随 VDS 变化）",
    }


def snubber_design(fp_hz, cp_f):
    """RC 缓冲：R_snub=1/(4π·F_P·C_P)，C_snub 取 0.5~2×C_P。"""
    if fp_hz <= 0 or cp_f <= 0:
        raise ValueError("振铃频率与寄生电容必须为正")
    r = 1.0 / (4 * math.pi * fp_hz * cp_f)
    lp = parasitic_inductance(fp_hz, cp_f)["L_parasitic_H"]
    r_alt = 0.5 * math.sqrt(lp / cp_f)
    return {
        "R_snub_ohm": round(r, 4),
        "R_snub_alt_ohm": round(r_alt, 4),
        "C_snub_range_F": [round(0.5 * cp_f, 12), round(2 * cp_f, 12)],
        "formula": "R_snub = 1/(4π·F_P·C_P) = ½√(L_P/C_P)",
        "source": "TI SLPA010 §Optimized Switch-Node Snubber step 5",
        "caveat": "板间/负载/输入变化会让最优设计点漂移；留 snubber 焊盘但不贴片可保持成本灵活",
    }


def snubber_loss(c_snub_f, v_swing, f_sw_hz):
    """P_snub = ½·C_snub·V²·F_SW。"""
    if c_snub_f <= 0 or v_swing <= 0 or f_sw_hz <= 0:
        raise ValueError("电容/电压摆幅/开关频率必须为正")
    p = 0.5 * c_snub_f * v_swing ** 2 * f_sw_hz
    return {
        "P_snub_W": round(p, 6),
        "formula": "P_snub = ½·C_snub·V²·F_SW = ½×%g×%g²×%g" % (c_snub_f, v_swing, f_sw_hz),
        "source": "TI SLPA010 §Optimized Switch-Node Snubber (energy loss)",
        "caveat": "缓冲损耗换来的振铃抑制——需在效率与 EMI 间权衡",
    }


def idrive_emi_reference(idrive_ma):
    """TI SLVA714 实测 IDRIVE 与 EMI 峰值参考（35/65/160MHz）。"""
    table = {
        (10, 20): {"MHz35_dBuVm": "<0", "MHz65_dBuVm": "<0", "MHz160_dBuVm": "<0"},
        (20, 40): {"MHz35_dBuVm": 12, "MHz65_dBuVm": "<0", "MHz160_dBuVm": "<0"},
        (50, 100): {"MHz35_dBuVm": 12, "MHz65_dBuVm": "<0", "MHz160_dBuVm": "<0"},
        (200, 400): {"MHz35_dBuVm": 28, "MHz65_dBuVm": 12, "MHz160_dBuVm": "<0"},
        (250, 500): {"MHz35_dBuVm": 30, "MHz65_dBuVm": 15, "MHz160_dBuVm": 5},
    }
    key = (idrive_ma, idrive_ma * 2)
    if key in table:
        row = table[key]
    else:
        # 就近取相邻档，不线性外推（EMI 与布局强相关，外推无意义）
        nearest = min(table, key=lambda k: abs(k[0] - idrive_ma))
        row = table[nearest]
        return {
            "requested": idrive_ma,
            "nearest_measured_tier": list(nearest),
            "data": row,
            "verdict": {"item": "IDRIVE-EMI 参考", "status": "UNVERIFIED",
                        "reason": "非实测档位，只给最近实测档参考，不外推"},
            "source": "TI SLVA714 Table 2-2 (CISPR 25 30-200MHz 实测)",
        }
    return {
        "requested": idrive_ma,
        "measured_tier": list(key),
        "data": row,
        "verdict": {"item": "IDRIVE-EMI 参考", "status": "PASS" if row["MHz35_dBuVm"] == "<0" else "INFO",
                    "reason": "实测档位；降低 IDRIVE 可减小振铃但会增加开关损耗"},
        "source": "TI SLVA714 Table 2-2 (CISPR 25 30-200MHz 实测)",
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
    p = argparse.ArgumentParser(description="开关节点振铃量化与缓冲设计 v1.0.0")
    p.add_argument("--calc", required=True,
                   choices=["voltage-margin", "parasitic-L", "snubber-RC", "snubber-loss", "idrive-emi"])
    p.add_argument("--v-peak", type=float); p.add_argument("--v-breakdown", type=float)
    p.add_argument("--fp", type=float, help="实测振铃频率 Hz")
    p.add_argument("--cp", type=float, help="寄生电容 F（同步管 CoSS @ VDS=VIN）")
    p.add_argument("--c-snub", type=float); p.add_argument("--v-swing", type=float)
    p.add_argument("--f-sw", type=float, help="开关频率 Hz")
    p.add_argument("--idrive", type=float, help="驱动电流 mA（源/灌对称档）")
    _a7_register(p)
    args = p.parse_args()
    _a7_err_obj, _a7_inputs = _a7_apply(p, args, sys.argv[1:])
    if _a7_err_obj is not None:
        print(json.dumps(_a7_err_obj, ensure_ascii=False))
        return 2
    try:
        if args.calc == "voltage-margin":
            if args.v_peak is None or args.v_breakdown is None:
                return _err("voltage-margin 需要 --v-peak --v-breakdown")
            r = voltage_margin(args.v_peak, args.v_breakdown)
        elif args.calc == "parasitic-L":
            if args.fp is None or args.cp is None:
                return _err("parasitic-L 需要 --fp --cp")
            r = parasitic_inductance(args.fp, args.cp)
        elif args.calc == "snubber-RC":
            if args.fp is None or args.cp is None:
                return _err("snubber-RC 需要 --fp --cp")
            r = snubber_design(args.fp, args.cp)
        elif args.calc == "snubber-loss":
            if args.c_snub is None or args.v_swing is None or args.f_sw is None:
                return _err("snubber-loss 需要 --c-snub --v-swing --f-sw")
            r = snubber_loss(args.c_snub, args.v_swing, args.f_sw)
        else:
            if args.idrive is None:
                return _err("idrive-emi 需要 --idrive")
            r = idrive_emi_reference(args.idrive)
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
    print(json.dumps({"error": msg, "hint": "python ringing.py --help"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
