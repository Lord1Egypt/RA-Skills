#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计前规格/corner 输入契约核对（纯标准库、离线、只读输入）。

核什么：参数 {min, max, unit, source} 四要素齐全、数值区间不倒置、nom 落在区间内、
角色必需维度（voltage/current/temperature）不缺、单位与角色匹配、参数名不重复。
未声明的负载瞬态/寿命约束进 unverified（不报错，但 status 不写成全绿）。

退出码：0 = 无 ERROR（可能仍有 unverified，须看 status/unverified）；
        1 = 命中规则 ERROR；2 = 用法/文件/JSON/顶层结构错误。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys

RISK_READ = "Read-Only / Headless"
RISK_WRITE = "Local-File-Write"

ROLE_UNITS = {
    "voltage": {"V", "mV"},
    "current": {"A", "mA", "uA", "µA"},
    "temperature": {"degC", "℃"},
    "power": {"W", "mW"},
    "transient": {"A/us", "A/μs", "A/ms"},
    "lifetime": {"h", "cycle", "cycles", "次"},
}
REQUIRED_ROLES = ("voltage", "current", "temperature")


# --- A7 非有限值纵深防御（2026-12-29，与 H1 同标准）---
# 拒裸 NaN/Infinity 常量、拦 1e999 指数溢出、结果不吐非标准 JSON；触发时退出码 2。
class _A7NonFinite(ValueError):
    """输入或结果含非有限数值。"""


def _a7_bad_const(tok):
    raise _A7NonFinite("[E_NONFINITE_INPUT] 输入 JSON 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _a7_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_a7_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_a7_nonfinite(v) for v in obj)
    return False


def _a7_ns_nonfinite(ns):
    for _k, _v in vars(ns).items():
        if isinstance(_v, float) and not math.isfinite(_v):
            return _k
    return None


def _a7_guard_input(data, label="输入"):
    if _a7_nonfinite(data):
        raise _A7NonFinite(
            "[E_NONFINITE_INPUT] %s含非有限数值（NaN/Infinity/1e999 溢出），请改为有限实数" % label)
    return data


def _a7_ns_guard(ns):
    """CLI 数值参数非有限检查；返回错误 dict 或 None。"""
    _k = _a7_ns_nonfinite(ns)
    if _k is None:
        return None
    return {"error": "[E_NONFINITE_INPUT] 参数 %s 含非有限数值（NaN/Infinity），请输入有限实数" % _k,
            "code": "E_NONFINITE_INPUT", "riskLabel": "Read-Only / Headless"}


def _a7_emit(obj, indent=2):
    """输出前扫描；含非有限数值时改吐错误 JSON 并返回 False。"""
    if _a7_nonfinite(obj):
        print(json.dumps({"error": "[E_NONFINITE_RESULT] 计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT", "riskLabel": "Read-Only / Headless"},
                         ensure_ascii=False, allow_nan=False))
        return False
    print(json.dumps(obj, ensure_ascii=False, indent=indent, allow_nan=False))
    return True


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def lint_spec(data: dict) -> dict:
    errors = []
    unverified = []
    params = data.get("params")
    if not isinstance(params, list) or not params:
        raise ValueError("顶层 params 必须是非空数组")

    seen_names = set()
    roles_present = set()
    for idx, p in enumerate(params):
        label = f"params[{idx}]"
        if not isinstance(p, dict):
            errors.append({"code": "SPC-SCHEMA-TYPE", "param": label, "message": "参数项不是 JSON 对象"})
            continue
        name = p.get("name")
        label = name if isinstance(name, str) and name else label
        if not isinstance(name, str) or not name.strip():
            errors.append({"code": "SPC-MISSING-NAME", "param": label, "message": "缺少非空 name"})
        else:
            if name in seen_names:
                errors.append({"code": "SPC-DUPLICATE-PARAM", "param": label, "message": f"参数名 {name} 重复定义"})
            seen_names.add(name)
        role = p.get("role")
        if isinstance(role, str) and role.strip():
            roles_present.add(role.strip())
        unit = p.get("unit")
        source = p.get("source")
        missing_fields = []
        if not isinstance(unit, str) or not unit.strip():
            missing_fields.append("unit")
        if not isinstance(source, str) or not source.strip():
            missing_fields.append("source")
        if not _is_num(p.get("min")) or not _is_num(p.get("max")):
            missing_fields.extend(["min" if not _is_num(p.get("min")) else None,
                                   "max" if not _is_num(p.get("max")) else None])
        missing_fields = [x for x in missing_fields if x]
        if missing_fields:
            errors.append({"code": "SPC-INCOMPLETE-TRIPLE", "param": label,
                           "message": "缺完整四要素（min/max/unit/source）：" + "、".join(missing_fields)})
            continue
        if p["min"] > p["max"]:
            errors.append({"code": "SPC-RANGE-INVERTED", "param": label,
                           "message": f"区间倒置 min({p['min']}) > max({p['max']})"})
        nom = p.get("nom")
        if nom is not None:
            if not _is_num(nom):
                errors.append({"code": "SPC-NOMINAL-NOT-NUMERIC", "param": label, "message": "nom 非数值"})
            elif nom < p["min"] or nom > p["max"]:
                errors.append({"code": "SPC-NOMINAL-OUTSIDE-RANGE", "param": label,
                               "message": f"nom({nom}) 不在 [{p['min']}, {p['max']}] 区间内"})
        if isinstance(role, str) and role in ROLE_UNITS:
            if unit not in ROLE_UNITS[role]:
                errors.append({"code": "SPC-UNIT-ROLE-MISMATCH", "param": label,
                               "message": f"单位 {unit} 与角色 {role} 不匹配（允许 {sorted(ROLE_UNITS[role])}）"})
        else:
            unverified.append(f"参数 {label} 的 role={role!r} 不在已知角色表内，未做单位-角色一致性核对")

    for r in REQUIRED_ROLES:
        if r not in roles_present:
            errors.append({"code": "SPC-REQUIRED-ROLE-MISSING", "param": r,
                           "message": f"缺少必需维度角色 {r} 的参数"})
    if "transient" not in roles_present:
        unverified.append("未声明负载瞬态约束（role=transient，单位 A/us 等），需确认是否适用")
    if "lifetime" not in roles_present:
        unverified.append("未声明寿命/任务剖面约束（role=lifetime），需确认是否适用")

    status = "FAIL" if errors else ("PASS_WITH_UNVERIFIED" if unverified else "PASS")
    return {
        "riskLabel": RISK_READ,
        "status": status,
        "paramCount": len(params),
        "roleCoverage": sorted(roles_present),
        "errorCount": len(errors),
        "errors": errors,
        "unverified": unverified,
    }


def run_selftest() -> int:
    base_params = [
        {"name": "vin", "role": "voltage", "min": 9, "max": 16, "unit": "V", "source": "spec §3"},
        {"name": "iout", "role": "current", "min": 0, "max": 3, "unit": "A", "source": "spec §3"},
        {"name": "ta", "role": "temperature", "min": -20, "max": 85, "unit": "degC", "source": "spec §3"},
        {"name": "didt", "role": "transient", "min": 0.1, "max": 2, "unit": "A/us", "source": "spec §4"},
        {"name": "life", "role": "lifetime", "min": 5, "max": 10, "unit": "cycle", "source": "spec §5"},
    ]
    ok = lint_spec({"project": "selftest", "params": base_params})
    assert ok["status"] == "PASS" and ok["errorCount"] == 0 and not ok["unverified"], ok

    bad_inv = {"project": "x", "params": [dict(base_params[0], min=20), base_params[1], base_params[2]]}
    r = lint_spec(bad_inv)
    assert r["status"] == "FAIL" and any(e["code"] == "SPC-RANGE-INVERTED" for e in r["errors"]), r

    bad_unit = {"project": "x", "params": [dict(base_params[1], unit="V"), base_params[0], base_params[2]]}
    r2 = lint_spec(bad_unit)
    assert any(e["code"] == "SPC-UNIT-ROLE-MISMATCH" for e in r2["errors"]), r2

    unv = lint_spec({"project": "x", "params": base_params[:3]})
    assert unv["status"] == "PASS_WITH_UNVERIFIED" and len(unv["unverified"]) == 2, unv

    try:
        lint_spec({"project": "x", "params": []})
        raise AssertionError("空 params 应抛 ValueError")
    except ValueError:
        pass
    print("SELFTEST PASS hw-spec-corner spec_lint (1 PASS + 4 rule/gap checks)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="设计前规格/corner 参数契约核对（只读）")
    ap.add_argument("--selftest", action="store_true", help="运行内置离线自测")
    sub = ap.add_subparsers(dest="cmd")
    p_chk = sub.add_parser("check", help="核对规格 JSON 文件")
    p_chk.add_argument("--spec", required=True, help="规格 JSON 路径")
    p_chk.add_argument("--out", default="", help="可选：另存核对报告 JSON 路径")
    p_chk.add_argument("--strict", action="store_true",
                       help="严格模式：存在 unverified 未判定项也使退出码为 1（默认不阻断）")
    argv_list = list(sys.argv[1:] if argv is None else argv)
    strict_flag = "--strict" in argv_list
    if strict_flag:
        argv_list = [a for a in argv_list if a != "--strict"]
    args = ap.parse_args(argv_list)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2

    if args.selftest:
        return run_selftest()
    if args.cmd != "check":
        ap.print_help(sys.stderr)
        return 2

    try:
        with io.open(args.spec, encoding="utf-8-sig") as f:
            data = json.load(f, parse_constant=_a7_bad_const)
        _a7_guard_input(data, "规格 JSON ")
    except _A7NonFinite as e:
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR", "code": "E_NONFINITE_INPUT",
                          "message": str(e)}, ensure_ascii=False))
        return 2
    except (OSError, ValueError) as e:
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR",
                          "message": f"无法读取或解析规格 JSON: {e}"}, ensure_ascii=False))
        return 2
    if not isinstance(data, dict):
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR",
                          "message": "规格 JSON 顶层必须是对象"}, ensure_ascii=False))
        return 2
    try:
        res = lint_spec(data)
    except ValueError as e:
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR", "message": str(e)}, ensure_ascii=False))
        return 2
    res["sourceSpec"] = args.spec
    if args.out:
        res["riskLabel"] = RISK_WRITE
        try:
            with io.open(args.out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(res, f, ensure_ascii=False, indent=2, allow_nan=False)
                f.write("\n")
        except OSError as e:
            res["status"] = "INPUT_ERROR"
            res["message"] = f"报告写出失败: {e}"
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 2
    if not _a7_emit(res):
        return 2
    if res["errors"]:
        return 1
    if strict_flag and res.get("unverified"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
