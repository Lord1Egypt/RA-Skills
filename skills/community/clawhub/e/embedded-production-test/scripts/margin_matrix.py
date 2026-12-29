#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""研发验证阶段温度/电压拉偏与老化矩阵生成（并入 embedded-production-test 的扩展工具）。

与 spec_gen.py（产线 L1–L4 规范）分工：本工具生成研发验证用的温压拉偏角点矩阵 +
老化三要素计划，硬卡：hours/temperature/load 三要素齐全、burn-temp 落在温度角点区间内、
若指定 --min-burn-hours 则计划小时数不得低于下限（防老化时间被随意砍短）。
生成矩阵不等于已完成试验；未给规格来源时在 unverified 中明示。

退出码：0 = 生成成功；2 = 参数自检未通过（与 spec_gen.py 口径一致）或写文件失败。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys


def _unique_sorted(vals):
    return sorted({round(v, 6) for v in vals})


def build_matrix(a) -> dict:
    unverified = []
    if a.v_source and a.v_source.strip():
        v_src = a.v_source.strip()
    else:
        v_src = None
        unverified.append("电压拉偏上下限未附 --v-source 规格来源，须核对设计规格书后使用")
    if a.t_source and a.t_source.strip():
        t_src = a.t_source.strip()
    else:
        t_src = None
        unverified.append("温度角点上下限未附 --t-source 规格来源，须核对设计规格书后使用")

    v_min, v_max, v_nom = a.v_min, a.v_max, a.v_nom
    v_points = _unique_sorted([v_min, v_nom, v_max]) if v_nom is not None else _unique_sorted([
        v_min, (v_min + v_max) / 2.0, v_max])
    t_room = a.t_room
    t_points = _unique_sorted([a.t_min, t_room, a.t_max])
    loads = [x.strip() for x in (a.loads or "").split(",") if x.strip()]

    corner_grid = []
    for t in t_points:
        for v in v_points:
            corner_grid.append({"tempC": t, "voltV": v})

    return {
        "riskLabel": "Read-Only / Headless",
        "title": a.title or "温压拉偏与老化验证矩阵",
        "passedParameterCheck": True,
        "voltageRange": {"min": v_min, "nom": v_nom, "max": v_max, "unit": "V", "source": v_src},
        "temperatureRange": {"min": a.t_min, "room": t_room, "max": a.t_max, "unit": "degC", "source": t_src},
        "cornerCount": len(corner_grid),
        "conditionCount": len(corner_grid) * len(loads),
        "loads": loads,
        "cornerGrid": corner_grid,
        "agingPlan": {
            "hours": a.burn_hours,
            "minRequiredHours": a.min_burn_hours,
            "temperatureC": a.burn_temp,
            "load": a.burn_load.strip(),
            "unitRule": "小时数(h) / 温度(degC) / 负载描述三要素齐全，缺一不得下发",
        },
        "unverified": unverified,
        "limitations": "本输出仅为验证条件矩阵生成，不代表拉偏或老化试验已执行、不代表通过可靠性认证",
    }


def validate_args(a):
    errs = []
    if a.v_min is not None or a.v_max is not None or a.v_nom is None:
        if a.v_min is None or a.v_max is None:
            errs.append("MM-V-INCOMPLETE 指定 --v-min/--v-max 时必须成对给出，或直接给 --v-nom")
        elif a.v_min >= a.v_max:
            errs.append("MM-V-RANGE-INVERTED --v-min 必须小于 --v-max（区间倒置或相等退化成单点）")
    elif a.v_tol_pct < 0 or a.v_tol_pct >= 100:
        errs.append("MM-V-TOL-INVALID --v-tol-pct 应在 [0, 100) 内")
    if a.v_min is None and a.v_max is None and a.v_nom is not None:
        if a.v_nom <= 0:
            errs.append("MM-V-NOM-INVALID --v-nom 必须 > 0")
        elif a.v_tol_pct >= 0:
            a.v_min = round(a.v_nom * (1 - a.v_tol_pct / 100.0), 6)
            a.v_max = round(a.v_nom * (1 + a.v_tol_pct / 100.0), 6)
            if a.v_min <= 0 or a.v_min >= a.v_max:
                errs.append("MM-V-RANGE-INVERTED 由 --v-nom 与 --v-tol-pct 换算出的电压区间非法")
    if a.v_min is not None and a.v_min <= 0:
        errs.append("MM-V-NONPOSITIVE 电压拉偏下限必须 > 0")

    if a.t_min >= a.t_max:
        errs.append("MM-T-RANGE-INVERTED --t-min 必须小于 --t-max")
    if not (a.t_min <= a.t_room <= a.t_max):
        errs.append("MM-T-ROOM-OUTSIDE --t-room 须落在 [--t-min, --t-max] 内（可用 --t-room 显式指定）")
    if a.burn_hours <= 0:
        errs.append("MM-BURN-HOURS-NONPOSITIVE --burn-hours 必须 > 0")
    if a.min_burn_hours is not None:
        if a.min_burn_hours < 0:
            errs.append("MM-MIN-BURN-HOURS-NEGATIVE --min-burn-hours 不能为负")
        elif a.burn_hours < a.min_burn_hours:
            errs.append("MM-BURN-HOURS-BELOW-MIN 计划老化小时数 %g 低于要求下限 %g（拒绝砍短老化时长）" % (a.burn_hours, a.min_burn_hours))
    if a.burn_temp < a.t_min or a.burn_temp > a.t_max:
        errs.append("MM-BURN-TEMP-OUTSIDE-CORNER --burn-temp 须落在温度角点 [--t-min, --t-max] 内")
    if not (a.burn_load or "").strip():
        errs.append("MM-BURN-LOAD-EMPTY --burn-load 不能为空或纯空白")
    if not [x.strip() for x in (a.loads or "").split(",") if x.strip()]:
        errs.append("MM-LOADS-EMPTY --loads 拆分后为空")
    return errs


def render_markdown(res: dict) -> str:
    vr = res["voltageRange"]
    tr = res["temperatureRange"]
    ap = res["agingPlan"]
    lines = [
        f"# {res['title']}",
        "",
        "> 说明：本表仅为验证条件矩阵生成结果，不代表试验已执行或通过。来源未填项须核对设计规格书。",
        "",
        f"- 电压范围：{vr['min']}–{vr['max']} V（标称 {vr['nom'] if vr['nom'] is not None else '—'} V；来源：{vr['source'] or '未提供'}）",
        f"- 温度范围：{tr['min']}–{tr['max']} ℃（室温参考 {tr['room']} ℃；来源：{tr['source'] or '未提供'}）",
        f"- 角点数：{res['cornerCount']}；负载状态：{' / '.join(res['loads'])}；组合条件数：{res['conditionCount']}",
        "",
        "## 一、温压拉偏角点矩阵",
        "",
        "| 序号 | 温度 (℃) | 电压 (V) | 负载档位 | 实测结果记录 |",
        "|---:|---:|---:|---|---|",
    ]
    for i, c in enumerate(res["cornerGrid"], 1):
        lines.append(f"| {i} | {c['tempC']} | {c['voltV']} | {' / '.join(res['loads'])} | （待实测填写） |")
    lines += [
        "",
        "## 二、老化验证三要素（缺一不得下发）",
        "",
        f"- 小时数：{ap['hours']} h（要求下限 {ap['minRequiredHours'] if ap['minRequiredHours'] is not None else '未指定'} h）",
        f"- 老化温度：{ap['temperatureC']} ℃",
        f"- 老化负载：{ap['load']}",
        "",
        f"> {res['limitations']}",
        "",
    ]
    if res["unverified"]:
        lines += ["## 未验证/待核实来源项", ""] + [f"- {u}" for u in res["unverified"]] + [""]
    return "\n".join(lines)


def build_parser():
    p = argparse.ArgumentParser(description="温度/电压拉偏与老化矩阵生成器（embedded-production-test 扩展）")
    p.add_argument("--selftest", action="store_true", help="运行内置离线自测")
    p.add_argument("--v-min", type=float, default=None, help="电压下限（V），与 --v-max 成对给")
    p.add_argument("--v-max", type=float, default=None, help="电压上限（V），与 --v-min 成对给")
    p.add_argument("--v-nom", type=float, default=None, help="标称电压（V），与 --v-tol-pct 配合自动算上下限")
    p.add_argument("--v-tol-pct", type=float, default=5.0, help="用 --v-nom 模式时的电压容差百分比（默认 5）")
    p.add_argument("--v-source", default="", help="电压边界来源（如规格书章节号）")
    p.add_argument("--t-min", type=float, help="最低工作/拉偏温度（℃）")
    p.add_argument("--t-max", type=float, help="最高工作/拉偏温度（℃）")
    p.add_argument("--t-room", type=float, default=25.0, help="室温参考点（℃，默认 25，须在温度区间内）")
    p.add_argument("--t-source", default="", help="温度边界来源")
    p.add_argument("--burn-hours", type=float, help="计划老化小时数 h（>0）")
    p.add_argument("--min-burn-hours", type=float, default=None, help="规格要求的最小老化小时数 h，计划值低于它则拒绝")
    p.add_argument("--burn-temp", type=float, help="老化温度（℃，须落在 t-min..t-max 内）")
    p.add_argument("--burn-load", help="老化负载描述（非空，如「额定负载 80%%」）")
    p.add_argument("--loads", default="轻载,额定,满载", help="拉偏矩阵负载档位逗号分隔（默认 轻载,额定,满载）")
    p.add_argument("--title", default="", help="矩阵标题")
    p.add_argument("-o", "--out-md", default="", help="可选：输出 Markdown 矩阵路径")
    p.add_argument("--json-out", default="", help="可选：输出 JSON 结果路径")
    return p


def run_selftest() -> int:
    import tempfile
    p = build_parser()
    a = p.parse_args(["--v-min", "4.5", "--v-max", "5.5", "--t-min", "-20", "--t-max", "70",
                      "--burn-hours", "48", "--min-burn-hours", "24",
                      "--burn-temp", "45", "--burn-load", "额定负载"])
    errs = validate_args(a)
    assert not errs, errs
    res = build_matrix(a)
    assert res["cornerCount"] == 9 and res["conditionCount"] == 27, res["cornerCount"]

    bad = p.parse_args(["--v-min", "5.5", "--v-max", "4.5", "--t-min", "-20", "--t-max", "70",
                        "--burn-hours", "0.5", "--min-burn-hours", "4",
                        "--burn-temp", "120", "--burn-load", "  "])
    berrs = " | ".join(validate_args(bad))
    for code in ("MM-V-RANGE-INVERTED", "MM-BURN-HOURS-BELOW-MIN", "MM-BURN-TEMP-OUTSIDE-CORNER", "MM-BURN-LOAD-EMPTY"):
        assert code in berrs, (code, berrs)

    with tempfile.TemporaryDirectory() as td:
        md = os.path.join(td, "m.md")
        with io.open(md, "w", encoding="utf-8", newline="\n") as f:
            f.write(render_markdown(res))
        assert os.path.getsize(md) > 100
    print("SELFTEST PASS margin_matrix.py (9 角点矩阵 + 4 拒绝规则 + 写文件)")
    return 0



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


def main(argv=None) -> int:
    ap = build_parser()
    _a7_register(ap)
    a = ap.parse_args(argv)
    if a.selftest:
        return run_selftest()
    _a7_err_obj, _a7_inputs = _a7_apply(ap, a, list(argv) if argv is not None else sys.argv[1:])
    if _a7_err_obj is not None:
        print(json.dumps(_a7_err_obj, ensure_ascii=False))
        return 2
    missing = []
    if a.t_min is None:
        missing.append("--t-min")
    if a.t_max is None:
        missing.append("--t-max")
    if a.burn_hours is None:
        missing.append("--burn-hours")
    if a.burn_temp is None:
        missing.append("--burn-temp")
    if a.burn_load is None:
        missing.append("--burn-load")
    if missing:
        print("缺少必填参数: " + ", ".join(missing), file=sys.stderr)
        return 2
    if a.v_min is None and a.v_max is None and a.v_nom is None:
        print("须给 --v-min/--v-max 或 --v-nom 至少一种电压输入", file=sys.stderr)
        return 2

    errs = validate_args(a)
    if errs:
        print("参数自检未通过，未生成矩阵：", file=sys.stderr)
        for e in errs:
            print("  - " + e, file=sys.stderr)
        return 2

    res = build_matrix(a)
    if _a7_result_nonfinite(res):
        print(json.dumps({"error": "计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT"}, ensure_ascii=False, allow_nan=False))
        return 2
    try:
        if a.out_md:
            with io.open(a.out_md, "w", encoding="utf-8", newline="\n") as f:
                f.write(render_markdown(res))
            res["outMd"] = a.out_md
        if a.json_out:
            with io.open(a.json_out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(res, f, ensure_ascii=False, indent=2, allow_nan=False)
                f.write("\n")
            res["outJson"] = a.json_out
    except OSError as e:
        print(f"矩阵文件写出失败: {e}", file=sys.stderr)
        return 2

    if a.out_md or a.json_out:
        res["riskLabel"] = "Local-File-Write"
    if isinstance(res, dict):
        if _a7_inputs:
            res["inputsWithSource"] = _a7_inputs
        if getattr(a, "risk_label", False):
            res["riskLabel"] = _a7_risk_label(a)
    print(json.dumps(res, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
