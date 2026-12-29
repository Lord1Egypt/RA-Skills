#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参数化 DFM 工艺规则包模板 / 单条规则编辑器 / 校验器 / 实测指标求值器（纯标准库离线）。

设计边界（诚实声明）：
- 总纲 §E 提到德业「12 大类 600 余条规则、规则编辑器 5 分钟 1 条」[自述]，但原文未公开 12 大类
  具体名称与 600 条规则阈值，本脚本**绝不编造德业专有阈值**。
- 提供可承载任意大类数（默认 12 类）的参数化模板、单条规则增改（5 分钟编辑范式的离线 JSON 载体）、
  严格出处校验（A7：阈值 + unit + source 缺一不可）以及对用户实测指标 JSON 的离线求值。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

OPS = (">=", "<=", "==", "between")
SEVERITIES = ("ERROR", "WARN")
PLACEHOLDER_TOKENS = ("待填", "TO" + "DO", "TBD", "tbd", "待定", "place" + "holder")

LIMITS = [
    "不内置德业等企业未公开的 600 余条专有规则阈值，模板中的大类名仅为可改名的占位槽位，用户须替换为自己企业/板厂规则并写清出处。",
    "只按用户声明的数值阈值做比较，不做单位自动换算，输入实测值的 unit 与规则 unit 不一致时拒绝求值（报 RP-UNIT-MISMATCH ERROR）。",
]


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_placeholder(s):
    if not isinstance(s, str) or not s.strip():
        return True
    st = s.strip()
    return any(tok in st for tok in PLACEHOLDER_TOKENS)


def build_template(categories=12, name="自定义 DFM 工艺规则包"):
    if isinstance(categories, bool) or not isinstance(categories, int) or not (1 <= categories <= 50):
        raise ValueError("categories 必须是 1..50 的整数")
    cats = []
    for i in range(1, categories + 1):
        cats.append({
            "id": "cat-%02d" % i,
            "name": "自定义工艺大类 %02d（请改为本企业/板厂规则分类名）" % i,
            "rules": [],
        })
    return {
        "schemaVersion": "dfm-rulepack/1.0",
        "name": name,
        "sourceBenchmarkNote": "范式参考总纲[自述]德业 12 大类 600 余条/5 分钟编辑 1 条；本模板不内置其未公开规则阈值。",
        "categories": cats,
    }


def validate_rule(rule):
    errors = []

    def err(code, msg):
        errors.append({"id": code, "severity": "ERROR", "detail": msg})

    if not isinstance(rule, dict):
        err("RP-RULE-NOT-OBJECT", "rule 必须是 JSON 对象")
        return errors
    rid = rule.get("id")
    if not isinstance(rid, str) or not rid.strip():
        err("RP-ID-MISSING", "规则 id 缺失或为空")
    if _is_placeholder(rule.get("title")):
        err("RP-TITLE-MISSING", "规则 title 缺失或含占位字样")
    if _is_placeholder(rule.get("metric")):
        err("RP-METRIC-MISSING", "规则 metric（实测 JSON 键名）缺失")
    op = rule.get("op")
    if op not in OPS:
        err("RP-BAD-OP", "op 必须是 %s 之一，收到 %r" % (list(OPS), op))
    if op == "between":
        lo, hi = rule.get("min"), rule.get("max")
        if not (_is_num(lo) and _is_num(hi)) or lo > hi:
            err("RP-RANGE-BAD", "between 规则须给数值 min<=max（布尔值不算数值）")
    else:
        if not _is_num(rule.get("threshold")):
            err("RP-THRESHOLD-MISSING", "非 between 规则必须给数值 threshold（禁布尔/字符串/None）")
    if rule.get("severity") not in SEVERITIES:
        err("RP-BAD-SEVERITY", "severity 必须是 ERROR 或 WARN")
    if _is_placeholder(rule.get("unit")):
        err("RP-UNIT-MISSING", "unit 必填（如 mm、mm2、ratio、1），拒隐式单位换算")
    if _is_placeholder(rule.get("source")):
        err("RP-SOURCE-MISSING", "source 必填且须写清标准/厂规文件名与版本条款，禁止占位词")
    return errors


def validate_pack(pack):
    errors, unverified = [], []

    def err(code, msg):
        errors.append({"id": code, "severity": "ERROR", "detail": msg})

    if not isinstance(pack, dict):
        return {"valid": False, "categoryCount": 0, "ruleCount": 0, "errors": [{"id": "RP-PACK-NOT-OBJECT", "detail": "pack 不是对象"}], "unverified": unverified}
    if _is_placeholder(pack.get("name")):
        err("RP-PACK-NAME", "规则包 name 缺失或为占位词")
    cats = pack.get("categories")
    if not isinstance(cats, list) or not cats:
        err("RP-CATEGORIES-EMPTY", "categories 必须是非空数组")
        cats = []
    seen_cat, seen_rule, empty_cat_ids = set(), set(), []
    rule_count, active_count = 0, 0
    for ci, cat in enumerate(cats):
        if not isinstance(cat, dict):
            err("RP-CAT-NOT-OBJECT", "第 %d 个 category 不是对象" % ci)
            continue
        cid = cat.get("id")
        if not isinstance(cid, str) or not cid.strip() or cid in seen_cat:
            err("RP-CAT-ID-DUP-OR-EMPTY", "category id 为空或重复：%r" % (cid,))
        seen_cat.add(cid)
        if _is_placeholder(cat.get("name")):
            err("RP-CAT-NAME-MISSING", "category %s name 为空或占位词" % cid)
        rules = cat.get("rules")
        if not isinstance(rules, list):
            err("RP-RULES-NOT-LIST", "category %s rules 必须是数组" % cid)
            continue
        if not rules:
            empty_cat_ids.append(cid)
        for r in rules:
            rule_count += 1
            rerrs = validate_rule(r)
            rid = (r or {}).get("id") if isinstance(r, dict) else None
            if isinstance(rid, str) and rid in seen_rule:
                rerrs.append({"id": "RP-DUP-ID", "severity": "ERROR", "detail": "规则 id 重复：%s" % rid})
            if isinstance(rid, str) and rid.strip():
                seen_rule.add(rid)
            if rerrs:
                errors.extend(rerrs)
            else:
                active_count += 1
    if active_count == 0:
        unverified.append({"id": "RP-NO-ACTIVE-RULES", "detail": "当前包内可执行规则数为 0，不可据此宣称 DFM 评审已完成"})
    return {
        "valid": not errors,
        "categoryCount": len(cats),
        "ruleCount": rule_count,
        "activeRuleCount": active_count,
        "emptyCategoryIds": empty_cat_ids,
        "errors": errors,
        "unverified": unverified,
    }


def add_or_update_rule(pack, cat_id, rule, replace=False):
    v = validate_pack(pack)
    if not v["valid"]:
        raise ValueError("现有规则包本身校验未过，拒绝在其上追加：%s" % v["errors"][:3])
    rerrs = validate_rule(rule)
    if rerrs:
        raise ValueError("待写入规则校验未过：%s" % rerrs)
    cats = pack["categories"]
    target = next((c for c in cats if c.get("id") == cat_id), None)
    if target is None:
        raise ValueError("找不到 category id=%s（本脚本不静默新建未声明大类）" % cat_id)
    rid = rule["id"]
    exists = any(r.get("id") == rid for r in target["rules"])
    if exists and not replace:
        raise ValueError("规则 id=%s 已存在；需覆盖请显式传 --replace" % rid)
    if exists:
        target["rules"] = [dict(rule) if r.get("id") == rid else r for r in target["rules"]]
        action = "replaced"
    else:
        target["rules"].append(dict(rule))
        action = "added"
    return action


def _write_json_a1(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)
    with open(path, "r", encoding="utf-8") as f:
        back = json.load(f)
    if back != obj:
        raise IOError("A1 写后回读不一致：%s" % path)


def evaluate_pack(pack, measurements):
    vp = validate_pack(pack)
    if not vp["valid"]:
        return {
            "status": "INVALID_RULEPACK", "passedAllRules": False, "findings": vp["errors"],
            "unverified": vp["unverified"], "evaluatedCount": 0, "unverifiedCount": len(vp["unverified"]),
            "riskLabel": "Read-Only / Headless",
        }
    if not isinstance(measurements, dict) or not isinstance(measurements.get("metrics"), dict):
        return {
            "status": "INVALID_MEASUREMENTS", "passedAllRules": False,
            "findings": [{"id": "RP-MEAS-FORMAT", "detail": "measurements 须含对象键 metrics: {<metric>: {value, unit, source?}}"}],
            "unverified": [], "evaluatedCount": 0, "unverifiedCount": 0, "riskLabel": "Read-Only / Headless",
        }
    mdict = measurements["metrics"]
    findings, unverified = [], []
    for cid in vp.get("emptyCategoryIds") or []:
        unverified.append({"id": "RP-CATEGORY-EMPTY", "category": cid,
                           "detail": "大类 %s 已声明但规则数为 0，该大类未做规则覆盖，不等于合格" % cid})
    evaluated = 0
    for cat in pack["categories"]:
        for r in cat["rules"]:
            rid, metric, unit = r["id"], r["metric"], r["unit"]
            m = mdict.get(metric)
            if m is None:
                unverified.append({"id": "RP-METRIC-MISSING", "ruleId": rid, "metric": metric,
                                   "detail": "实测数据未提供指标 %s，未判定（不等于合格）" % metric})
                continue
            if not isinstance(m, dict) or not _is_num(m.get("value")) or not isinstance(m.get("unit"), str):
                unverified.append({"id": "RP-MEAS-NOT-A7", "ruleId": rid, "metric": metric,
                                   "detail": "实测项须为 {value:数值, unit:字符串}，裸数字/布尔/字符串不被接受"})
                continue
            if m["unit"] != unit:
                findings.append({"id": "RP-UNIT-MISMATCH", "severity": "ERROR", "ruleId": rid, "metric": metric,
                                 "expectedUnit": unit, "actualUnit": m["unit"],
                                 "detail": "单位不一致（期望 %s，实测 %s），不自动换算，判 ERROR" % (unit, m["unit"])})
                evaluated += 1
                continue
            val = m["value"]
            op = r["op"]
            if op == ">=":
                ok = val >= r["threshold"]
                cmp_desc = "%s >= %s" % (val, r["threshold"])
            elif op == "<=":
                ok = val <= r["threshold"]
                cmp_desc = "%s <= %s" % (val, r["threshold"])
            elif op == "==":
                ok = val == r["threshold"]
                cmp_desc = "%s == %s" % (val, r["threshold"])
            else:
                ok = r["min"] <= val <= r["max"]
                cmp_desc = "%s in [%s, %s]" % (val, r["min"], r["max"])
            evaluated += 1
            if not ok:
                findings.append({
                    "id": "RP-RULE-VIOLATION", "severity": r["severity"], "ruleId": rid, "metric": metric,
                    "value": val, "unit": unit, "expect": cmp_desc,
                    "detail": "规则 %s 未满足（%s，依据：%s）" % (r["title"], cmp_desc, r["source"]),
                })
    has_err = any(f.get("severity") == "ERROR" for f in findings)
    has_warn = any(f.get("severity") == "WARN" for f in findings)
    passed_all = (not findings) and (not unverified) and evaluated > 0
    if has_err:
        status = "FAIL"
    elif unverified:
        status = "CONDITIONAL_UNVERIFIED"
    elif has_warn:
        status = "WARN"
    else:
        status = "PASS"
    return {
        "status": status,
        "passedAllRules": passed_all,
        "evaluatedCount": evaluated,
        "unverifiedCount": len(unverified),
        "findings": findings,
        "unverified": unverified,
        "ruleCount": vp["activeRuleCount"],
        "categoryCount": vp["categoryCount"],
        "limitations": LIMITS,
    }


def run_selftest():
    pack = build_template(1)
    pack["categories"][0]["name"] = "钢网工艺"
    r = {"id": "r-ar", "title": "钢网面积比下限", "metric": "ar", "op": ">=", "threshold": 0.66, "unit": "ratio", "severity": "ERROR", "source": "IPC-7525 / 本仓 §3"}
    assert add_or_update_rule(pack, "cat-01", r) == "added"
    assert validate_pack(pack)["valid"] and validate_pack(pack)["activeRuleCount"] == 1
    res_ok = evaluate_pack(pack, {"metrics": {"ar": {"value": 0.7, "unit": "ratio"}}})
    assert res_ok["status"] == "PASS" and res_ok["passedAllRules"] is True, res_ok
    res_ng = evaluate_pack(pack, {"metrics": {"ar": {"value": 0.5, "unit": "ratio"}}})
    assert res_ng["status"] == "FAIL" and res_ng["passedAllRules"] is False
    res_mm = evaluate_pack(pack, {"metrics": {"ar": {"value": 0.7, "unit": "mm"}}})
    assert res_mm["status"] == "FAIL" and any(f["id"] == "RP-UNIT-MISMATCH" for f in res_mm["findings"])
    res_miss = evaluate_pack(pack, {"metrics": {}})
    assert res_miss["status"] == "CONDITIONAL_UNVERIFIED" and res_miss["passedAllRules"] is False
    try:
        add_or_update_rule(pack, "cat-01", dict(r, id="r-bad", source="待填"))
        raise AssertionError("placeholder source should be rejected")
    except ValueError:
        pass
    return {"selftest": "PASS", "riskLabel": "Read-Only / Headless"}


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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")

    p_t = sub.add_parser("template", help="生成参数化规则包模板")
    p_t.add_argument("--categories", type=int, default=12)
    p_t.add_argument("--name", default="自定义 DFM 工艺规则包")
    p_t.add_argument("--out")

    p_a = sub.add_parser("add-rule", help="向规则包单条新增/替换规则（5 分钟编辑载体）")
    p_a.add_argument("--pack", required=True)
    p_a.add_argument("--category", required=True)
    p_a.add_argument("--rule-json", required=True, help="规则 JSON 字符串或 @规则.json 文件路径")
    p_a.add_argument("--replace", action="store_true")
    p_a.add_argument("--out")

    p_v = sub.add_parser("validate", help="校验规则包结构与出处完整性")
    p_v.add_argument("--pack", required=True)

    p_e = sub.add_parser("eval", help="对用户实测指标 JSON 执行规则包")
    p_e.add_argument("--pack", required=True)
    p_e.add_argument("--measurements", required=True)
    p_e.add_argument("--strict", action="store_true", help="有 WARN 也使退出码为 1")
    p_e.add_argument("--out")

    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2
    if args.selftest:
        print(json.dumps(run_selftest(), ensure_ascii=False, indent=2))
        return 0
    if not args.cmd:
        ap.print_help()
        return 2

    out = getattr(args, "out", None)
    risk = "Local-File-Write" if out else "Read-Only / Headless"
    try:
        if args.cmd == "template":
            obj = build_template(args.categories, args.name)
            obj["riskLabel"] = risk
            obj["validation"] = validate_pack(obj)
            if out:
                _write_json_a1(out, obj)
                obj["writtenAndReadBack"] = out
            if not _a7_emit(obj):
                return 2
            return 0

        if args.cmd == "add-rule":
            with open(args.pack, encoding="utf-8") as f:
                pack = json.load(f, parse_constant=_a7_bad_const)
            _a7_guard_input(pack, "规则包 JSON ")
            rj_text = args.rule_json
            if rj_text.startswith("@"):
                with open(rj_text[1:], encoding="utf-8") as f:
                    rj_text = f.read()
            rule = json.loads(rj_text, parse_constant=_a7_bad_const)
            _a7_guard_input(rule, "规则 JSON ")
            act = add_or_update_rule(pack, args.category, rule, replace=args.replace)
            pack["riskLabel"] = risk
            if out:
                _write_json_a1(out, pack)
            summary = {"action": act, "ruleId": rule["id"], "category": args.category,
                       "validation": validate_pack(pack), "riskLabel": risk, "out": out}
            if not _a7_emit(summary):
                return 2
            return 0

        with open(args.pack, encoding="utf-8") as f:
            pack = json.load(f, parse_constant=_a7_bad_const)
        _a7_guard_input(pack, "规则包 JSON ")
        if args.cmd == "validate":
            res = validate_pack(pack)
            res["riskLabel"] = risk
            if not _a7_emit(res):
                return 2
            return 0 if res["valid"] else 1

        with open(args.measurements, encoding="utf-8") as f:
            meas = json.load(f, parse_constant=_a7_bad_const)
        _a7_guard_input(meas, "实测指标 JSON ")
        res = evaluate_pack(pack, meas)
        res["riskLabel"] = risk
        if out:
            _write_json_a1(out, res)
            res["writtenAndReadBack"] = out
        if not _a7_emit(res):
            return 2
        if res["status"] in ("INVALID_RULEPACK", "INVALID_MEASUREMENTS"):
            return 2
        if res["status"] == "FAIL":
            return 1
        if res["status"] == "WARN" and args.strict:
            return 1
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print(json.dumps({"status": "ERROR", "code": "RP-INPUT-ERROR", "detail": str(e), "riskLabel": risk},
                         ensure_ascii=False, allow_nan=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
