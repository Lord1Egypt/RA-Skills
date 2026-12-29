#!/usr/bin/env python3
"""经营指标口径与分母核验。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "经营指标口径与分母核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助核验，须经专业复核，不构成最终审计结论。"
ZERO = D(0)
ONE = D(1)
SIDES = ("baseline", "candidate")
PARTS = ("numerator", "denominator")
MANY = ("1:N", "N:N")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def mapping(obj):
    require(isinstance(obj, dict), "需要 JSON 对象")
    return obj


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(keys <= mapping(obj).keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[\w.-]{1,80}", value),
            "标识或维度值须为 1 至 80 个字母、数字、下划线、点或连字符")
    return value


def number(value):
    if isinstance(value, D):
        require(value.is_finite() and -12 <= value.as_tuple().exponent <= 0
                and value.adjusted() < 30, "数值精度或范围无效")
        value = format(value, "f")
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", str(value)),
            "只接受整数部分最多 30 位、小数最多 12 位的普通十进制数")
    n = D(value)
    require(n >= ZERO, "数值不能为负")
    return n if n else ZERO


def token(raw):
    require("e" not in raw and "E" not in raw, "禁止科学计数法")
    # Preserve numeric type separately from dimension strings, including tiny decimals.
    return number(raw)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "重复 JSON 键")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(n, d):
    if not d:
        return None
    return fmt((n / d).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def normalize(part):
    fields(part, "grain filters agg", "field")
    grain = part["grain"]
    require(isinstance(grain, list), "grain 须为数组")
    keys = sorted(label(k) for k in grain)
    require(len(keys) == len(set(keys)), "粒度字段重复")
    filters = {label(k): label(v) for k, v in mapping(part["filters"]).items()}
    agg = label(part["agg"]).lower()
    require(agg in ("sum", "count"), "agg 限 sum 或 count")
    out = dict(grain=keys, filters=dict(sorted(filters.items())), agg=agg)
    if agg == "sum":
        require("field" in part, "sum 缺少 field")
        out["field"] = label(part["field"])
    else:
        require("field" not in part, "count 不接受 field")
    return out


def definition(obj):
    fields(obj, "id numerator denominator joins")
    joins = {}
    for key, kind in mapping(obj["joins"]).items():
        require(kind in ("1:1", "N:1", *MANY), "关联基数无效")
        joins[label(key)] = kind
    require(len(joins) <= 8, "每版最多 8 个关联")
    return dict(id=label(obj["id"]), joins=dict(sorted(joins.items())),
                **{p: normalize(obj[p]) for p in PARTS})


def fixtures(rows, definitions):
    require(isinstance(rows, list) and 1 <= len(rows) <= 100000, "需要 1 至 100000 行样例")
    dims, measures, factors = set(), set(), set()
    for spec in definitions.values():
        factors.update(k for k, v in spec["joins"].items() if v in MANY)
        for p in PARTS:
            dims.update(spec[p]["grain"])
            dims.update(spec[p]["filters"])
            if "field" in spec[p]:
                measures.add(spec[p]["field"])
    seen, groups = set(), {}
    for row in rows:
        fields(row, "id dashboard dims values factors")
        key = label(row["id"])
        require(key not in seen, "样例 id 重复")
        seen.add(key)
        board = label(row["dashboard"])
        attributes = {label(k): label(v) for k, v in mapping(row["dims"]).items()}
        values = {label(k): number(v) for k, v in mapping(row["values"]).items()}
        copies = {label(k): number(v) for k, v in mapping(row["factors"]).items()}
        require(dims <= attributes.keys() and measures <= values.keys(), "缺少维度或度量")
        require(copies.keys() == factors, "factors 必须覆盖且仅覆盖两版所有向多关联")
        for n in copies.values():
            require(ONE <= n <= D("1000000") and n == n.to_integral_value(),
                    "关联倍数须为 1 至 1000000 的整数")
        groups.setdefault(board, []).append((attributes, values, copies))
    return groups


def aggregate(part, weighted):
    total = ZERO
    seen = {}
    for dims, values, weight in weighted:
        if any(dims[k] != v for k, v in part["filters"].items()):
            continue
        amount = ONE if part["agg"] == "count" else values[part["field"]]
        if part["grain"]:
            key = tuple(dims[k] for k in part["grain"])
            if key in seen:
                if seen[key] != amount:
                    return None
                continue
            seen[key] = amount
            total += amount
        else:
            total += amount * weight
    return total


def recompute(spec, rows, warn):
    weighted = []
    expanded = ZERO
    for dims, values, factors in rows:
        weight = ONE
        for name, kind in spec["joins"].items():
            if kind in MANY:
                weight *= factors[name]
        expanded += weight
        weighted.append((dims, values, weight))
    if expanded > D(len(rows)):
        warn("CRITICAL", "ROW_MULTIPLICATION", "关联后样例行数增加")
    n, d = (aggregate(spec[p], weighted) for p in PARTS)
    for p, value in zip(PARTS, (n, d)):
        if value is None:
            warn("CRITICAL", "GRAIN_CONFLICT", f"{p} 同粒度出现不同值")
    if d == ZERO:
        warn("CRITICAL", "ZERO_DENOMINATOR", "分母为零")
    valid = n is not None and d is not None and d > ZERO
    result = dict(expanded_rows=fmt(expanded),
                  numerator=fmt(n) if n is not None else None,
                  denominator=fmt(d) if d is not None else None,
                  value=ratio(n, d) if valid else None)
    return result, (n, d) if valid else None


def calculate(data):
    # At most 30 integer digits + 48 factor digits + 5 row digits per sum.
    # Keep products and threshold comparisons exact before display rounding.
    with localcontext() as ctx:
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "baseline candidate rows", "tolerance")
    threshold = number(data.get("tolerance", "0"))
    specs = {s: definition(data[s]) for s in SIDES}
    old, new = specs.values()
    require(old["id"] != new["id"], "定义 id 重复")
    groups = fixtures(data["rows"], specs)
    alerts, dashboards = [], []

    def alert(level, code, message, dashboard=None, side=None):
        alerts.append(dict(level=level, code=code, message=message,
                           dashboard=dashboard, side=side))

    if old["denominator"] != new["denominator"]:
        alert("CRITICAL", "DENOMINATOR_MISMATCH", "分母粒度、过滤、聚合或字段不一致")
    if old["numerator"] != new["numerator"]:
        alert("WARNING", "NUMERATOR_CHANGE", "分子定义变更")
    if old["joins"] != new["joins"]:
        alert("WARNING", "JOIN_CHANGE", "关联声明变更")
        fanouts = [{k: v for k, v in s["joins"].items() if v in MANY}
                   for s in (old, new)]
        if fanouts[0] != fanouts[1] and not new["denominator"]["grain"] and (
                old["denominator"] == new["denominator"]):
            alert("CRITICAL", "DENOMINATOR_FANOUT", "按行分母的向多关联声明变化")
    for side, spec in specs.items():
        for name, kind in spec["joins"].items():
            if kind in MANY:
                alert("WARNING", "FANOUT_RISK", f"{name} 声明 {kind}，存在行放大风险", side=side)

    for board, rows in sorted(groups.items()):
        item = dict(dashboard=board, source_rows=fmt(D(len(rows))), delta=None)
        results = {}
        for side, spec in specs.items():
            def warn(level, code, message, target=side):
                alert(level, code, message, board, target)

            item[side], results[side] = recompute(spec, rows, warn)
        if all(results.values()):
            a, b = results["baseline"]
            c, d = results["candidate"]
            diff, scale = c * b - a * d, b * d
            item["delta"] = ratio(diff, scale)
            if abs(diff) > threshold * scale:
                alert("CRITICAL", "DELTA_EXCEEDED", "未舍入绝对差超过容差", board)
        dashboards.append(item)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tolerance=fmt(threshold),
                definitions=specs, dashboards=dashboards, alerts=alerts)


def demo():
    numerator = dict(grain=[], filters={"state": "paid"}, agg="count")
    baseline = dict(id="v1", numerator=numerator, joins={},
                    denominator=dict(grain=["user"], filters={}, agg="count"))
    candidate = dict(id="v2", numerator=numerator, joins={"detail": "1:N"},
                     denominator=dict(grain=[], filters={}, agg="count"))
    rows = [dict(id=i, dashboard=b, dims=dict(user=u, state=s), values={},
                 factors=dict(detail=f)) for i, b, u, s, f in (
                     ("r1", "A", "u1", "paid", 2), ("r2", "A", "u1", "open", 1),
                     ("r3", "B", "u2", "paid", 1))]
    return dict(baseline=baseline, candidate=candidate, rows=rows)


def markdown(report):
    def dashboard_label(name):
        return "全局" if name is None else f"`{name}`"

    lines = [f"# {TITLE}", "", NOTICE, "", f"规则及绝对容差 {report['tolerance']} 均为{POLICY}。",
             "", "## 规范化定义", "", "~~~json",
             json.dumps(report["definitions"], ensure_ascii=False, indent=2), "~~~",
             "", "## 看板复算", "", "差值为候选减基准，— 表示无法计算。",
             "", "|看板|原行数|版本|关联后行数|分子|分母|比值|差值|",
             "|---|---:|---|---:|---:|---:|---:|---:|"]
    for row in report["dashboards"]:
        dashboard = dashboard_label(row["dashboard"])
        for side, name in zip(SIDES, ("基准", "候选")):
            r = row[side]
            cells = [dashboard, row["source_rows"], name, r["expanded_rows"],
                     r["numerator"], r["denominator"], r["value"],
                     row["delta"] if side == "candidate" else ""]
            lines.append("|" + "|".join(c if c is not None else "—" for c in cells) + "|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        dashboard = dashboard_label(a["dashboard"])
        lines.append(f"- **{a['level']}** {a['code']} · {dashboard} "
                     f"{a['side'] or ''} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏样例")
    source.add_argument("--input", type=Path, help="离线 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
