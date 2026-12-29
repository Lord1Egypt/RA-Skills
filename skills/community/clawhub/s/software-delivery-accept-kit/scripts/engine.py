#!/usr/bin/env python3
"""软件终验交付清单与质量核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "软件项目终验交付物齐全度、源代码/文档/测试缺陷关闭率与知识产权移交清单核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计或验收结论。仅检查申报清单，未重算文件摘要或认定授权效力。"
ITEMS = {
    "repo": "源代码仓库", "tag": "发布标签", "build": "构建脚本",
    "deployment": "部署手册", "ops": "运维手册", "schema": "数据库结构",
    "dictionary": "数据字典", "api": "接口规范", "test_report": "测试报告",
    "training": "用户培训记录", "ip_transfer": "知识产权移交清单",
}
HUNDRED = D("100")
ZERO = D("0")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {required}，可选 {optional or '无'}")


def number(v, key, percent=False):
    if isinstance(v, bool) or not isinstance(v, (int, D, str)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v):
        raise ValueError(f"{key} 数字格式错误")
    n = D(v)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须为有限非负数")
    if n.is_zero():
        return ZERO
    if percent:
        if n > HUNDRED or n != n.quantize(D("0.000001"), rounding=ROUND_HALF_UP):
            raise ValueError(f"{key} 须为 0 至 100 且最多六位有效小数")
        return n.normalize()
    if n > D("999999999999999") or n != n.to_integral_value():
        raise ValueError(f"{key} 必须为不超过十五位的非负整数")
    return n.to_integral_value().quantize(D("1"))


def day(v):
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(v)


def rate(part, total):
    if not total:
        return None
    return format((part * HUNDRED / total).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def checklist(ids, manifest, alert):
    if not isinstance(ids, list) or any(not isinstance(i, str) or i not in ITEMS for i in ids):
        raise ValueError("artifacts 须为已知交付物 ID 数组")
    if len(set(ids)) != len(ids):
        raise ValueError("交付物 ID 重复")
    if not isinstance(manifest, dict) or not manifest.keys() <= ITEMS.keys():
        raise ValueError("sha256 须为交付物 ID 到摘要的映射")
    if not manifest:
        alert("MANIFEST_MISSING", "缺少 SHA-256 清单")
    rows = []
    for key, label in ITEMS.items():
        present = key in ids
        if not present:
            alert("ITEM_MISSING", f"缺少{label}")
        state = "missing"
        if key in manifest:
            digest = manifest[key]
            if not isinstance(digest, str):
                raise ValueError("SHA-256 摘要须为字符串")
            state = "valid" if re.fullmatch(r"[a-fA-F0-9]{64}", digest) else "invalid"
            if state == "invalid":
                alert("HASH_INVALID", f"{label}摘要格式错误")
            if not present:
                alert("HASH_CONFLICT", f"{label}有摘要但未交付")
        elif present and manifest:
            alert("HASH_MISSING", f"{label}缺少摘要")
        rows.append(dict(id=key, label=label, present=present, sha256=state))
    return rows


def licenses(entries, alert):
    if entries is None:
        alert("LICENSE_MISSING", "缺少第三方许可清单")
        return None
    if not isinstance(entries, list):
        raise ValueError("licenses 须为数组或 null")
    seen = set()
    for entry in entries:
        fields(entry, "id license compliant")
        key = entry["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", key):
            raise ValueError("组件 ID 格式错误")
        if key.lower() in seen:
            raise ValueError("组件 ID 重复")
        seen.add(key.lower())
        name = entry["license"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}", name):
            raise ValueError("许可标识格式错误")
        if not isinstance(entry["compliant"], bool):
            raise ValueError("compliant 须为布尔值")
        if not entry["compliant"]:
            alert("LICENSE_RISK", f"组件 {key} 未确认许可合规")
    return entries


def quality(defects, tests, policy, alert):
    fields(defects, "total closed p0_open p1_open")
    fields(tests, "total passed")
    fields(policy, "", "closure_pct pass_pct")
    thresholds = {"closure_pct": D("95"), "pass_pct": D("98")}
    for k, v in policy.items():
        thresholds[k] = number(v, k, True)
    d = {k: number(v, k) for k, v in defects.items()}
    t = {k: number(v, k) for k, v in tests.items()}
    if d["closed"] + d["p0_open"] + d["p1_open"] > d["total"]:
        raise ValueError("关闭与严重未关闭缺陷合计超过总数")
    if t["passed"] > t["total"]:
        raise ValueError("通过用例超过总数")
    for key, label in (("p0_open", "P0/Blocker"), ("p1_open", "P1/Critical")):
        if d[key]:
            alert(key.upper(), f"{label} 存在未关闭缺陷")
    for row, part, metric, label in ((d, "closed", "closure_pct", "缺陷关闭率"),
                                    (t, "passed", "pass_pct", "用例通过率")):
        total = row["total"]
        if not total:
            if row is d:
                alert("NO_DEFECTS", "缺陷总数为零，关闭率不适用，请核实台账", "WARNING")
            else:
                alert("NO_TESTS", "无测试用例，无法证明达标")
        elif row[part] * HUNDRED < total * thresholds[metric]:
            alert(metric.upper() + "_LOW", f"{label}低于门槛（按未舍入值判断）")
        row[metric] = rate(row[part], total)
    return thresholds, d, t


def audit(data):
    fields(data, "artifacts defects tests warranty", "sha256 licenses thresholds")
    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    rows = checklist(data["artifacts"], data.get("sha256", {}), alert)
    components = licenses(data.get("licenses"), alert)
    warranty = data["warranty"]
    fields(warranty, "acceptance start end")
    acceptance, start, end = (day(warranty[k]) for k in ("acceptance", "start", "end"))
    if start != acceptance:
        alert("START_CONFLICT", "质保起始日与终验日不一致")
    if end < start:
        alert("END_CONFLICT", "质保截止日早于起始日")
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        limits, defects, tests = quality(data["defects"], data["tests"],
                                         data.get("thresholds", {}), alert)
        completeness = rate(D(len(data["artifacts"])), D(len(ITEMS)))
    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else (
        "WARNING" if alerts else "OK")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                thresholds=limits, completeness_pct=completeness, checklist=rows,
                defects=defects, tests=tests, licenses=components, warranty=warranty, alerts=alerts)


def markdown(r):
    d, t, limits, w = (r[k] for k in ("defects", "tests", "thresholds", "warranty"))
    lines = [f"# {TITLE}", "", NOTICE, "", f"**{r['status']}**　全部核验规则与门槛均为{POLICY}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", f"## 必交材料齐全度 {r['completeness_pct']}%", "",
              "|交付物|交付|SHA-256 格式|", "|---|---|---|"]
    states = {"missing": "缺失", "valid": "符合", "invalid": "错误"}
    for item in r["checklist"]:
        lines.append(f"|{item['label']}|{'是' if item['present'] else '否'}|{states[item['sha256']]}|")
    lines += ["", "## 质量门槛", "",
              f"P0 未关闭 {d['p0_open']}，P1 未关闭 {d['p1_open']}，均要求为 0。", "",
              "|指标|数量/总数|实际|最低要求|", "|---|---:|---:|---:|"]
    for label, row, key, metric in (("缺陷关闭率", d, "closed", "closure_pct"),
                                    ("用例通过率", t, "passed", "pass_pct")):
        actual = row[metric] + "%" if row[metric] else "不适用"
        lines.append(f"|{label}|{row[key]}/{row['total']}|{actual}|{limits[metric]:f}%|")
    lines += ["", "## 第三方许可与质保", ""]
    if not r["licenses"]:
        lines.append("未提供许可清单。" if r["licenses"] is None else "申报无第三方组件。")
    for c in r["licenses"] or []:
        lines.append(f"- {c['id']} / {c['license']}　{'申报合规' if c['compliant'] else '待核实'}")
    lines += ["", f"终验日 {w['acceptance']}，质保期 {w['start']} 至 {w['end']}。"]
    return "\n".join(lines)


def demo():
    ids = [k for k in ITEMS if k != "training"]
    return dict(artifacts=ids, sha256={k: "a" * 64 for k in ids if k != "api"},
                defects=dict(total=40, closed=38, p0_open=0, p1_open=1),
                tests=dict(total=100, passed=97),
                licenses=[dict(id="lib_a", license="MIT", compliant=True)],
                warranty=dict(acceptance="2026-06-01", start="2026-06-01", end="2027-05-31"))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数字")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] 参数错误，{message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟数据")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=D,
            parse_constant=invalid_constant, object_pairs_hook=unique)
        report = audit(data)
        print(markdown(report) if args.format == "md" else json.dumps(
            report, ensure_ascii=False, indent=2, allow_nan=False, default=lambda n: format(n, "f")))
    except (ValueError, DecimalException, RecursionError, OSError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
