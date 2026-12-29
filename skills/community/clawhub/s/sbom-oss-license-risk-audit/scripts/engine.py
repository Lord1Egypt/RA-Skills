#!/usr/bin/env python3
"""离线 SBOM 交付预检。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SBOM（SPDX / CycloneDX）开源许可证合规、强传染 Copyleft 污染与版本漏洞基线审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅供辅助预检，不构成法律意见或最终审计结论。未提供通报不代表无漏洞。"
MODES = ("saas-network", "proprietary-binary", "open-source")
HIGH, CRITICAL = D("7.0"), D("9.0")
MESSAGES = {
    "MISSING_LICENSE": "补齐许可证声明",
    "UNKNOWN_LICENSE": "核实未知许可或占位声明",
    "DECLARATION_DIFF": "核对声明与认定许可差异",
    "CHOICE": "记录实际选用的许可分支，复核兼容性",
    "EXCEPTION": "核实例外适用范围",
    "COPYLEFT": "复核链接、分发和源码提供义务",
    "PROPRIETARY": "确认专有许可授权范围",
    "MODE_CONFLICT": "所有许可路径均触发交付模式限制",
    "LICENSE_CONFLICT": "同一交付组合无法避开 GPL-2.0-only 与 Apache-2.0，共同分发前复核",
    "MISSING_COPYRIGHT": "补录版权归属",
    "MISSING_NOTICE": "核对上游 NOTICE 及随附材料",
    "UNPINNED": "固定依赖版本",
    "EOL": "核实停止维护风险并安排替换",
    "DEPRECATED": "核实弃用风险并安排迁移",
    "CVSS_HIGH": "复核高危漏洞和缓解措施",
    "CVSS_CRITICAL": "核实严重漏洞并跟踪修复",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def obj(value, label):
    require(isinstance(value, dict), f"{label} 须为对象")
    return value


def array(value, label, required=False):
    require(isinstance(value, list) and (value or not required), f"{label} 数组无效")
    return value


def text(value, label, optional=False):
    require(isinstance(value, str) and (optional or value.strip()), f"{label} 字符串无效")
    value.encode("utf-8")
    return value.strip()


def identifier(value, label):
    key = text(value, label)
    # Reject controls and the other two line separators folded by cell().
    require(key == value and not re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", key),
            f"{label} 标识无效")
    return key


def flag(row, key):
    value = row.get(key, False)
    require(type(value) is bool, f"{key} 须为布尔值")
    return value


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "JSON 字段重复")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("不允许非有限数")


def json_decimal(token):
    require("e" not in token.lower(), "JSON 数值不允许科学计数法")
    return D(token)


def score(value):
    require(not isinstance(value, bool) and isinstance(value, (D, int, str)), "CVSS 类型无效")
    if isinstance(value, str):
        require(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value), "CVSS 格式无效")
    n = D(value)
    require(n.is_finite() and 0 <= n <= 10 and n.as_tuple().exponent >= -100,
            "CVSS 须在 0 至 10，最多 100 位小数")
    return n if n else D(0)


def classify(token):
    if not token.isascii():
        return "Unknown", set()
    key = token.upper()
    if key in ("MIT", "APACHE-2.0", "BSD", "BSD-2-CLAUSE", "BSD-3-CLAUSE", "BSD-0-CLAUSE", "0BSD"):
        return "Permissive", {"apache"} if key == "APACHE-2.0" else set()
    if re.fullmatch(r"LGPL-(?:2\.0|2\.1|3\.0)(?:-ONLY|-OR-LATER|\+)?|MPL-(?:1\.0|1\.1|2\.0)", key):
        return "Weak Copyleft", set()
    if re.fullmatch(r"(?:GPL-[23]\.0|AGPL-3\.0)(?:-ONLY|-OR-LATER|\+)?", key):
        risk = "network" if key.startswith("AGPL") else "binary"
        return "Strong Copyleft", {risk, "gpl2"} if key in ("GPL-2.0", "GPL-2.0-ONLY") else {risk}
    if key in ("PROPRIETARY", "LICENSEREF-PROPRIETARY"):
        return "Proprietary", set()
    return "Unknown", set()


def combine(left, right):
    # Each path stores only four possible risk markers, bounding the Cartesian product.
    return {a | b for a in left for b in right}


def parse_expression(source, classes, warnings):
    tokens = re.findall(r"[()]|[^() \t]+", source)
    require(0 < len(tokens) <= 256, "许可表达式长度无效")
    stream = iter(tokens)
    current = next(stream, None)

    def take():
        nonlocal current
        token = current
        current = next(stream, None)
        return token

    def atom():
        token = take()
        if token == "(":
            result = expression()
            require(take() == ")", "许可括号不匹配")
            return result
        require(token and token not in ("AND", "OR", "WITH") and
                re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.:-]*\+?", token), "许可标识无效")
        category, markers = classify(token)
        classes.add(category)
        if current == "WITH":
            take()
            exception = take()
            require(exception and exception not in ("AND", "OR", "WITH") and
                    re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", exception), "许可例外无效")
            warnings.add("EXCEPTION")
        return {frozenset(markers)}

    def conjunction():
        result = atom()
        while current == "AND":
            take()
            result = combine(result, atom())
        return result

    def expression():
        result = conjunction()
        while current == "OR":
            take()
            warnings.add("CHOICE")
            result |= conjunction()
        return result

    paths = expression()
    require(current is None, "许可表达式存在多余内容")
    return paths


def licenses(row, spdx, warnings):
    if spdx:
        declared = text(row.get("licenseDeclared", ""), "licenseDeclared", True)
        concluded = text(row.get("licenseConcluded", ""), "licenseConcluded", True)
        # Unicode uppercasing can turn a non-ASCII token into NOASSERTION.
        require(declared.isascii() and concluded.isascii(), "许可标识无效")
        if declared.upper() in ("", "NONE", "NOASSERTION"):
            warnings.add("MISSING_LICENSE")
        if concluded.upper() not in ("", "NONE", "NOASSERTION"):
            if declared and declared != concluded:
                parse_expression(declared, set(), set())
                if declared.upper() != concluded.upper():
                    warnings.add("DECLARATION_DIFF")
            return [concluded]
        return [declared] if declared else []
    result = []
    for item in array(row.get("licenses", []), "licenses"):
        obj(item, "licenses[]")
        require(("expression" in item) != ("license" in item), "须提供 expression 或 license")
        if "expression" in item:
            result.append(text(item["expression"], "expression"))
        else:
            record = obj(item["license"], "license")
            require(("id" in record) != ("name" in record), "须提供许可 id 或 name")
            if "id" in record:
                key = identifier(record["id"], "license.id")
                require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.:-]*\+?", key), "许可 id 无效")
                result.append(key)
            else:
                name = text(record["name"], "license.name")
                result.append(name if classify(name)[0] != "Unknown" else "NOASSERTION")
    return result


def pinned(version):
    dotted = r"([0-9]+(?:\.[0-9]+)*)"
    interval = re.fullmatch(rf"(\[|\()\s*{dotted}\s*,\s*{dotted}\s*(\]|\))", version)
    if interval:
        left, low, high, right = interval.groups()
        a, b = ([D(part) for part in v.split(".")] for v in (low, high))
        width = max(len(a), len(b))
        a.extend([D(0)] * (width - len(a)))
        b.extend([D(0)] * (width - len(b)))
        require(a < b or (a == b and left + right == "[]"), "版本区间倒序或为空")
    if version.lower() in ("", "latest", "dev", "main", "master", "head", "stable",
                           "next", "any", "unknown", "none", "noassertion", "snapshot"):
        return False
    return not re.search(r"[*~^<>=|,\[\]()\s]|(?:^|\.)x(?:\.|$)|-snapshot$",
                         version, re.I)


def components(rows, spdx):
    for row in array(rows, "packages" if spdx else "components"):
        yield obj(row, "组件")
        if not spdx:
            yield from components(row.get("components", []), False)


def check_dates(item):
    previous = None
    for field in ("published", "updated"):
        if field not in item:
            continue
        raw = text(item[field], field)
        require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                             r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", raw),
                f"{field} 时间格式无效")
        base, zone = (raw[:-1], "+00:00") if raw.endswith("Z") else (raw[:-6], raw[-6:])
        if "." in base:
            whole, fraction = base.split(".")
            base = whole + "." + fraction.ljust(6, "0")
        stamp = datetime.fromisoformat(base + zone)
        require(previous is None or previous <= stamp, "通报更新时间早于发布时间")
        previous = stamp


def advisories(data, index):
    seen = set()
    for item in array(data.get("advisories", []), "advisories"):
        require(set(obj(item, "advisory")) == {"id", "ref", "cvss"}, "通报字段错误")
        yield from attach(item["id"], [item["ref"]], score(item["cvss"]), index, seen)
    for item in array(data.get("vulnerabilities", []), "vulnerabilities"):
        obj(item, "vulnerability")
        check_dates(item)
        ratings = array(item.get("ratings"), "ratings", True)
        values = []
        for rating in ratings:
            if "score" not in obj(rating, "rating"):
                continue
            value = score(rating["score"])
            method = text(rating.get("method", "CVSSv3"), "method")
            if method in ("CVSSv2", "CVSSv3", "CVSSv31", "CVSSv4"):
                values.append(value)
        require(values, "缺少 CVSS 评分")
        refs = [obj(a, "affects[]").get("ref") for a in array(item.get("affects"), "affects", True)]
        yield from attach(item.get("id"), refs, max(values), index, seen)


def attach(raw_id, refs, value, index, seen):
    key = identifier(raw_id, "advisory.id")
    require(key not in seen, "通报 ID 重复")
    seen.add(key)
    targets = set()
    level = "Critical" if value >= CRITICAL else "High" if value >= HIGH else "Other"
    for raw in refs:
        ref = identifier(raw, "ref")
        require(ref in index and ref not in targets, "通报组件引用无效或重复")
        targets.add(ref)
        index[ref]["advisories"].append(key)
        if level != "Other":
            index[ref]["codes"].add("CVSS_" + level.upper())
    yield dict(id=key, refs=sorted(targets), cvss=format(value, "f"), severity=level)


def audit(data):
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        return _audit(obj(data, "SBOM"))


def _audit(data):
    mode = data.get("distribution_mode", "proprietary-binary")
    require(mode in MODES, "distribution_mode 无效")
    spdx = "spdxVersion" in data
    if spdx:
        require(re.fullmatch(r"SPDX-2\.[0-9]+", text(data["spdxVersion"], "spdxVersion"))
                and "bomFormat" not in data and "components" not in data, "SPDX 格式无效")
        require("vulnerabilities" not in data, "SPDX 请使用 advisories")
        rows = array(data.get("packages"), "packages", True)
    else:
        require(data.get("bomFormat") == "CycloneDX" and "packages" not in data, "CycloneDX 格式无效")
        rows = array(data.get("components", []), "components")
        metadata = obj(data.get("metadata", {}), "metadata")
        if "component" in metadata:
            rows = [metadata["component"], *rows]
        require(rows, "组件不能为空")

    index = {}
    total_paths = {frozenset()}
    for row in components(rows, spdx):
        ref = identifier(row.get("SPDXID" if spdx else "bom-ref"), "组件 ID")
        require(ref not in index, "组件 ID 重复")
        name = text(row.get("name"), "name")
        version = text(row.get("versionInfo" if spdx else "version", ""), "版本", True)
        copyright_text = text(row.get("copyrightText" if spdx else "copyright", ""), "版权", True)
        codes, classes = set(), set()
        expressions = licenses(row, spdx, codes)
        if not expressions:
            codes.add("MISSING_LICENSE")
        paths = {frozenset()}
        for expr in expressions or ["NOASSERTION"]:
            paths = combine(paths, parse_expression(expr, classes, codes))
        total_paths = combine(total_paths, paths)
        if "Unknown" in classes:
            codes.add("UNKNOWN_LICENSE")
        if "Proprietary" in classes:
            codes.add("PROPRIETARY")
        if classes & {"Weak Copyleft", "Strong Copyleft"}:
            codes.add("COPYLEFT")
        if mode != "open-source" and all("network" in p or
                                         (mode == "proprietary-binary" and "binary" in p)
                                         for p in paths):
            codes.add("MODE_CONFLICT")
        if copyright_text.upper() in ("", "NONE", "NOASSERTION"):
            codes.add("MISSING_COPYRIGHT")
        if not flag(row, "notice_present") and any("apache" in p for p in paths):
            codes.add("MISSING_NOTICE")
        if not pinned(version):
            codes.add("UNPINNED")
        for key in ("deprecated", "eol"):
            if flag(row, key):
                codes.add(key.upper())
        index[ref] = dict(ref=ref, name=name, version=version, expressions=expressions,
                          classes=sorted(classes), codes=codes, advisories=[])

    records = list(advisories(data, index))
    alerts = []

    def alert(ref, code):
        level = "CRITICAL" if code in ("MODE_CONFLICT", "LICENSE_CONFLICT", "CVSS_CRITICAL") else "WARN"
        alerts.append(dict(ref=ref, level=level, code=code, message=MESSAGES[code]))

    if all({"apache", "gpl2"} <= path for path in total_paths):
        alert(None, "LICENSE_CONFLICT")
    for ref, component in index.items():
        component["codes"] = sorted(component["codes"])
        for code in component["codes"]:
            alert(ref, code)
    counts = {level: int(sum((D(1) for a in records if a["severity"] == level), D(0)))
              for level in ("Critical", "High", "Other")}
    blocked = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(policy=POLICY, disclaimer=DISCLAIMER, format="SPDX" if spdx else "CycloneDX",
                distribution_mode=mode, thresholds=dict(critical=str(CRITICAL), high=str(HIGH)),
                verdict="BLOCK" if blocked else "REVIEW" if alerts else "PASS",
                severity_counts=counts, components=list(index.values()), advisories=records, alerts=alerts)


def cell(value):
    return re.sub(r"([\\|\x60*_\[\]<>!&~])", r"\\\1", " ".join(value.splitlines()))


def markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"**发布门禁 {report['verdict']}** · {report['format']} · {report['distribution_mode']}",
             "", f"策略 {POLICY}，CVSS 严重 ≥ {CRITICAL}，高危 ≥ {HIGH} 且低于 {CRITICAL}。",
             "", "## 组件与义务", "", "|标识|组件|版本|许可|分类|", "|---|---|---|---|---|"]
    for c in report["components"]:
        fields = [c["ref"], c["name"], c["version"], "；".join(c["expressions"]), "、".join(c["classes"])]
        lines.append("|" + "|".join(cell(v) or "缺失" for v in fields) + "|")
    lines += ["", "## 漏洞基线", "", " · ".join(f"{k} {v}" for k, v in report["severity_counts"].items())]
    if report["advisories"]:
        lines.append("")
    for a in report["advisories"]:
        lines.append(f"- {cell(a['id'])} · {cell('、'.join(a['refs']))} · {a['severity']} {a['cvss']}")
    lines += ["", "## 风险与核查清单", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {cell(a['ref'] or '整体')} · {a['code']} · {a['message']}")
    return "\n".join(lines if report["alerts"] else lines + ["无预警。"])


def demo():
    return {"bomFormat": "CycloneDX", "distribution_mode": "saas-network", "components": [
        {"bom-ref": "a", "name": "基础模块", "version": "1.0.0", "copyright": "已提供",
         "licenses": [{"license": {"id": "MIT"}}]},
        {"bom-ref": "b", "name": "服务模块", "version": "latest", "eol": True,
         "licenses": [{"expression": "AGPL-3.0-only AND Apache-2.0"}]}],
        "advisories": [{"id": "ADV-A", "ref": "b", "cvss": "9.0"},
                       {"id": "ADV-B", "ref": "b", "cvss": "7.0"}]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=json_decimal,
            parse_constant=reject_constant, object_pairs_hook=unique)
        report = audit(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
        return 2 if args.strict_exit and report["verdict"] == "BLOCK" else 0
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
