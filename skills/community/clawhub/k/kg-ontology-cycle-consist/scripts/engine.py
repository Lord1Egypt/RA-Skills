#!/usr/bin/env python3
"""知识图谱本体与实例静态审计。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "知识图谱本体（Ontology）类继承环路、孤立类、基数约束与属性域值域一致性审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作静态检查辅助工具，不构成最终审计结论。"
# Metric key, display name, proposed threshold, default, upper bound flag.
RULES = (
    ("coveragePct", "本体覆盖率 (%)", "minCoveragePct", 80, False),
    ("averageDegree", "平均实体度", "minAverageDegree", 1, False),
    ("missingPct", "必填属性缺失率 (%)", "maxMissingPct", 5, True),
    ("readiness", "就绪评分", "minReadiness", 85, False),
)


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段错误，必填 {required or '无'}，可选 {optional or '无'}")


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in '\u2028\u2029'
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("ID 不能为空、含首尾空白、控制符或非法字符")
    return value


def evidence(*ids):
    return " / ".join(json.dumps(value, ensure_ascii=False) for value in ids)


def array(items):
    if not isinstance(items, list):
        raise ValueError("需要数组")
    return items


def index(rows, required, optional=""):
    table = {}
    for row in array(rows):
        fields(row, "id " + required, optional)
        key = identifier(row["id"])
        if key in table:
            raise ValueError("重复 ID")
        table[key] = row
    return table


def references(items, table):
    ids = {identifier(item) for item in array(items)}
    if len(ids) != len(items) or not ids <= table.keys():
        raise ValueError("重复或未声明的引用")
    return ids


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("仅接受普通十进制格式")
    n = D(value)
    if not n.is_finite() or n < 0:
        raise ValueError("必须为非负有限值")
    # Clear the sign of negative zero without losing its scale before validation.
    return n.copy_abs()


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def limits(row):
    low = number(row.get("minCardinality", 0))
    high = number(row["maxCardinality"]) if "maxCardinality" in row else None
    functional = row.get("functionalProperty", False)
    if type(functional) is not bool:
        raise ValueError("functionalProperty 必须为布尔值")
    if functional:
        if high is not None and high > 1:
            raise ValueError("函数属性上限冲突")
        high = D(1) if high is None else high
    if low != low.to_integral_value() or (high is not None and
                                         (high != high.to_integral_value() or high < low)):
        raise ValueError("基数必须为整数且下限不超过有效上限")
    return low, high


def reachable(start, graph):
    seen = set()
    stack = [start]
    while stack:
        node = stack.pop()
        if node not in seen:
            seen.add(node)
            stack.extend(graph[node] - seen)
    return seen


def hierarchy(rows, field, code, alert):
    graph = {k: references(v.get(field, []), rows) for k, v in rows.items()}
    # Back edges to the active path give actual cycle witnesses.
    done = set()
    active = {}
    for root in sorted(graph):
        if root in done:
            continue
        stack = [(root, iter(sorted(graph[root])))]
        active[root] = 0
        while stack:
            node, edges = stack[-1]
            parent = next(edges, None)
            if parent is None:
                done.add(node)
                del active[node]
                stack.pop()
            elif parent in active:
                path = [k for k, _ in stack[active[parent]:]] + [parent]
                alert(code, "继承环 " + json.dumps(path, ensure_ascii=False))
            elif parent not in done:
                active[parent] = len(stack)
                stack.append((parent, iter(sorted(graph[parent]))))
    return graph


def entity_types(classes, entities, alert):
    parents = hierarchy(classes, "subClassOf", "CLASS_CYCLE", alert)
    connected = set()
    disjoint = set()
    for c, row in classes.items():
        for parent in parents[c] - {c}:
            connected.update((c, parent))
        for other in references(row.get("disjointWith", []), classes):
            if c == other:
                raise ValueError("不能声明自身互斥")
            disjoint.add(tuple(sorted((c, other))))
    for c in sorted(classes.keys() - connected):
        alert("ORPHAN_CLASS", f"无类继承连接 {evidence(c)}", "WARNING")

    types = {}
    pairs = sorted(disjoint)
    for e, row in entities.items():
        declared = references(row["types"], classes)
        if not declared:
            raise ValueError("实体类型不能为空")
        effective = set()
        for c in declared:
            effective.update(reachable(c, parents))
        types[e] = effective
        for a, b in pairs:
            if a in effective and b in effective:
                alert("DISJOINT_TYPES", f"实体 {evidence(e)} 同时属于互斥类 {evidence(a)} 与 {evidence(b)}")
    return types


def check_edges(triples, types, props, supers, alert):
    seen = set()
    targets = defaultdict(set)
    valid = defaultdict(set)
    edges = D(0)
    ancestors = {}
    for triple in array(triples):
        fields(triple, "s p o")
        s, p, o = (identifier(triple[k]) for k in ("s", "p", "o"))
        if s not in types or p not in props or (s, p, o) in seen:
            raise ValueError("主体或属性未声明，或三元组重复")
        seen.add((s, p, o))
        triple_label = evidence(s, p, o)
        if o not in types:
            alert("DANGLING_TARGET", f"{triple_label} 目标不存在")
        else:
            edges += D(1)
        if p not in ancestors:
            ancestors[p] = sorted(reachable(p, supers))
        checks = ancestors[p]
        ok = o in types
        for q in checks:
            targets[s, q].add(o)
            domain, rng = props[q]["domain"], props[q]["range"]
            label = f"{triple_label} 按属性 {evidence(q)}"
            if domain not in types[s]:
                alert("DOMAIN", f"{label} 主体应属于 {evidence(domain)}")
                ok = False
            if o in types and rng not in types[o]:
                alert("RANGE", f"{label} 目标应属于 {evidence(rng)}")
                ok = False
        if ok:
            for q in checks:
                valid[s, q].add(o)
    return edges, targets, valid


def check_counts(types, props, targets, valid, alert):
    bounds = {p: limits(row) for p, row in props.items()}
    required = missing = D(0)
    for s, effective in types.items():
        for p, (low, high) in bounds.items():
            in_domain = props[p]["domain"] in effective
            if low and in_domain:
                required += D(1)
                count = D(len(valid.get((s, p), ())))
                if count < low:
                    missing += D(1)
                    alert("MIN_CARDINALITY", f"{evidence(s, p)} 有效目标 {count} 少于 {plain(low)}")
            total = D(len(targets.get((s, p), ())))
            if high is not None and total > high:
                alert("MAX_CARDINALITY", f"{evidence(s, p)} 声明目标 {total} 超过 {plain(high)}")
    return missing, required


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "classes properties entities triples", "thresholds")
    classes = index(data["classes"], "", "subClassOf disjointWith")
    props = index(data["properties"], "domain range",
                  "subPropertyOf minCardinality maxCardinality functionalProperty")
    entities = index(data["entities"], "types")
    if not classes:
        raise ValueError("类表不能为空")
    for row in props.values():
        for key in ("domain", "range"):
            if identifier(row[key]) not in classes:
                raise ValueError("属性域或值域未声明")
    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    types = entity_types(classes, entities, alert)
    supers = hierarchy(props, "subPropertyOf", "PROPERTY_CYCLE", alert)
    edges, targets, valid = check_edges(data["triples"], types, props, supers, alert)
    missing, required = check_counts(types, props, targets, valid, alert)
    rate = missing * 100 / required if required else D(0)
    covered = set().union(*types.values())
    coverage = D(len(covered)) * 100 / D(len(classes))
    degree = edges * 2 / D(len(types)) if types else D(0)
    # Divide once so repeating intermediate ratios cannot move a half-cent tie.
    score = (D(len(covered)) * 100 * (required - missing) / (D(len(classes)) * required)
             if required else coverage)
    config = data.get("thresholds", {})
    fields(config, "", " ".join(rule[2] for rule in RULES))
    metrics, thresholds = {}, {}
    for rule, value in zip(RULES, (coverage, degree, rate, score)):
        key, name, limit, default, upper = rule
        threshold = number(config.get(limit, default))
        if (key != "averageDegree" and threshold > 100) or threshold.as_tuple().exponent < -2:
            raise ValueError("阈值最多两位小数，百分比和评分不超过 100")
        rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
        metrics[key] = plain(rounded)
        thresholds[limit] = plain(threshold)
        if (rounded > threshold if upper else rounded < threshold):
            direction = "高于" if upper else "低于"
            alert("THRESHOLD", f"{name} {plain(rounded)} {direction} {plain(threshold)}", "WARNING")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                thresholds=thresholds, metrics=metrics, alerts=alerts)


def render_markdown(r):
    lines = ["# " + r["title"], "", r["disclaimer"], "", "## 指标与阈值（" + r["policy"] + "）", "",
             "|指标|结果|阈值|", "|---|---:|---:|"]
    for key, name, limit, _, upper in RULES:
        op = "≤" if upper else "≥"
        lines.append(f"|{name}|{r['metrics'][key]}|{op} {r['thresholds'][limit]}|")
    lines += ["", "## 风险提示", ""]
    for item in r["alerts"]:
        msg = re.sub(r"([\\\x60*_{}\[\]()<>#+.!|&~$-])", r"\\\1", item["message"])
        lines.append(f"- **{item['level']}** {item['code']}　{msg}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    return dict(classes=[dict(id="文档", disjointWith=["主题"]), dict(id="摘要", subClassOf=["文档"]),
                         dict(id="主题"), dict(id="甲", subClassOf=["乙"]), dict(id="乙", subClassOf=["甲"])],
                properties=[dict(id="归类", domain="文档", range="主题", minCardinality=1,
                                 functionalProperty=True)],
                entities=[dict(id="文一", types=["摘要"]), dict(id="类一", types=["主题"]),
                          dict(id="文二", types=["摘要", "主题"])],
                triples=[dict(s="文一", p="归类", o="类一"), dict(s="文二", p="归类", o="缺项")])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读、编码错误、嵌套过深或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(item["level"] == "CRITICAL" for item in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
