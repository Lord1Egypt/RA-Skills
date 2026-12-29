#!/usr/bin/env python3
"""离线主数据质量核验。"""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import unicodedata as ud

TITLE = "政企主数据（组织/人员/物料/设备）编码唯一性、标准化规则与疑似重复实体聚类核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核验，不构成最终审计结论。疑似重复和保留建议须人工复核。"
PATTERN = r"[A-Z][A-Z0-9_-]{0,63}"
KINDS = ("org", "person", "material", "equipment")
ZERO = D(0)
MAX_REQUIRED = 64
# 忽略默认可忽略码点及盲文空白。禁用字符仍在原文上检查，保留有意义的组合标记。
IGNORABLE = re.compile(
    r"[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f"
    r"\u200b-\u200f\u202a-\u202e\u2060-\u206f\u2800\u3164"
    r"\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\U0001bca0-\U0001bca3"
    r"\U0001d173-\U0001d17a\U000e0000-\U000e0fff]"
)


def fields(obj, required, optional):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required | optional:
        raise ValueError("对象字段缺失或多余")


def has_content(value):
    return bool(value and IGNORABLE.sub("", value).strip())


def check_text(value, limit=256, *, allow_blank=False):
    if (not isinstance(value, str) or len(value) > limit
            or (not allow_blank and not has_content(value))
            or any(ud.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in value)):
        raise ValueError("需要有效的单行文本" if allow_blank else "需要有效的非空单行文本")
    return value


def parse_number(token):
    # JSON 数字、非标准常量和字符串阈值共用词法检查，避免 Decimal 宽松解析。
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("需要有限十进制数，不支持指数写法")
    return D(token)


def threshold(value):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError("threshold 类型错误")
    n = parse_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or not ZERO <= n <= D(1) or n.as_tuple().exponent < -12:
        raise ValueError("threshold 须在 0 至 1 之间，至多 12 位小数")
    return n.normalize() if n else ZERO


def strip_org_suffix(name):
    # 先试完整后缀。若 co 属于前一个单词（如 disco），仍可单独去掉 limited。
    for pattern in (r"co[ .,]*(?:limited|ltd)[ .,]*\Z", r"(?:limited|inc|ltd|corp)[ .,]*\Z"):
        match = re.search(pattern, name)
        if not match:
            continue
        prefix = name[:match.start()]
        if not prefix:
            return ""
        last = prefix[-1]
        if not last.isalnum() and not ud.category(last).startswith("M"):
            return prefix
        if ud.name(last, "").startswith(("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-",
                                         "HIRAGANA LETTER ", "KATAKANA LETTER ", "HANGUL SYLLABLE ")):
            return prefix
    return name


def normalize(name, kind):
    # 先去掉可能阻断组合的字符，再做规范化。
    name = ud.normalize("NFKC", IGNORABLE.sub("", name)).casefold()
    if kind == "org":
        name = strip_org_suffix(name)
    name = "".join(c for c in name if not c.isspace() and not ud.category(c).startswith("P"))
    if kind == "org":
        name = re.sub(r"(?:股份有限公司|有限责任公司|有限公司|公司)\Z", "", name)
    if not any(c.isalnum() for c in name):
        raise ValueError("名称标准化后须含文字或数字")
    return name


def validate(data):
    fields(data, {"records"}, {"threshold", "metric", "required_attributes"})
    rows = data["records"]
    metric = data.get("metric", "dice")
    required = data.get("required_attributes", [])
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("records 需要 1 至 1000 行")
    if metric not in ("dice", "jaccard"):
        raise ValueError("metric 仅支持 dice 或 jaccard")
    if not isinstance(required, list) or len(required) > MAX_REQUIRED:
        raise ValueError(f"required_attributes 应为至多 {MAX_REQUIRED} 项的数组")
    for key in required:
        check_text(key, 64)
    if len(set(required)) != len(required):
        raise ValueError("必填属性重复")
    for row in rows:
        fields(row, {"master_id", "name", "type"}, {"parent_id", "attributes"})
        check_text(row["master_id"], 128)
        check_text(row["name"])
        if row["type"] not in KINDS:
            raise ValueError("type 无效")
        if row.get("parent_id") is not None:
            check_text(row["parent_id"], 128)
        attrs = row.get("attributes", {})
        if not isinstance(attrs, dict):
            raise ValueError("attributes 应为对象")
        for key, value in attrs.items():
            check_text(key, 64)
            if value is not None:
                check_text(value, allow_blank=True)
    return rows, metric, required, threshold(data.get("threshold", "0.8"))


def cycle_nodes(edges):
    """每行至多一条明确父边，只标记环内节点。"""
    done, cycles = set(), set()
    for start in edges:
        path = {}
        node = start
        while node in edges and node not in done and node not in path:
            path[node] = len(path)
            node = edges[node]
        if node in path:
            cycles.update(list(path)[path[node]:])
        done.update(path)
    return cycles


def inspect_rows(rows, required):
    counts = Counter(row["master_id"] for row in rows)
    unique = {row["master_id"]: i for i, row in enumerate(rows, 1)
              if counts[row["master_id"]] == 1}
    edges, details = {}, {}
    for i, row in enumerate(rows, 1):
        code, parent = row["master_id"], row.get("parent_id")
        attrs = row.get("attributes", {})
        filled = {k for k, v in attrs.items() if has_content(v)}
        missing = [key for key in required if key not in filled]
        issues = []
        if not re.fullmatch(PATTERN, code):
            issues.append("INVALID_CODE")
        if counts[code] > 1:
            issues.append("DUPLICATE_ID")
        if missing:
            issues.append("MISSING_ATTRIBUTE")
        if parent is not None:
            if parent in unique:
                edges[i] = unique[parent]
            else:
                issues.append("AMBIGUOUS_PARENT" if counts[parent] else "ORPHAN")
        details[i] = dict(row=i, master_id=code, type=row["type"], parent_id=parent,
                          normalized_name=normalize(row["name"], row["type"]),
                          filled=len(filled), missing=missing, issues=issues)
    for i in cycle_nodes(edges):
        details[i]["issues"].append("CYCLE")
    return details


def fixed(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def clusters(details, metric, cutoff):
    groups = defaultdict(list)
    grams, roots = {}, {}
    for i, item in details.items():
        groups[item["type"]].append(i)
        name = item["normalized_name"]
        grams[i] = set(zip(name, name[1:])) or {(name,)}
        roots[i] = i

    def root(i):
        while roots[i] != i:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    # 只存首次连通的证据边，避免稠密簇的二次输出。
    links = []
    for group in groups.values():
        for a, b in combinations(group, 2):
            x, y = root(a), root(b)
            if x == y:
                continue
            common = D(len(grams[a] & grams[b]))
            if not common:
                continue
            size = D(len(grams[a])) + D(len(grams[b]))
            num, den = (D(2) * common, size) if metric == "dice" else (common, size - common)
            if num >= cutoff * den:
                roots[y] = x
                links.append(dict(a=a, b=b, numerator=int(num), denominator=int(den),
                                  similarity=fixed(num / den, "0.000000")))

    members, evidence = defaultdict(list), defaultdict(list)
    for i in details:
        members[root(i)].append(i)
    for link in links:
        evidence[root(link["a"])].append(link)

    def rank(i):
        item = details[i]
        return (len(item["issues"]), len(item["missing"]), -item["filled"], item["master_id"], i)

    return [dict(members=group, golden_row=min(group, key=rank), links=evidence[key])
            for key, group in members.items() if len(group) > 1]


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        rows, metric, required, cutoff = validate(data)
        details = inspect_rows(rows, required)
        matches = clusters(details, metric, cutoff)
        bad = {i for i, item in details.items() if item["issues"]}
        redundant = {i for group in matches for i in group["members"] if i != group["golden_row"]}
        total = D(len(rows))
        return dict(policy=POLICY, disclaimer=NOTICE, code_pattern=PATTERN,
                    required_attributes=required, metric=metric, threshold=format(cutoff, "f"),
                    status="CRITICAL" if bad else "WARNING" if matches else "CLEAN",
                    total=len(rows), critical_rows=len(bad), duplicate_count=len(redundant),
                    duplicate_rate_pct=fixed(D(len(redundant)) * D(100) / total),
                    quality_score=fixed((total - D(len(bad | redundant))) * D(100) / total),
                    records=list(details.values()), clusters=matches)


def demo():
    return {"required_attributes": ["类别"], "records": [
        dict(type="org", master_id="O01", name="示例单元", attributes={"类别": "根"}),
        dict(type="equipment", master_id="E01", name="试验泵－Ａ", parent_id="O01",
             attributes={"类别": "泵"}),
        dict(type="equipment", master_id="E02", name="试验泵 a", parent_id="O01"),
        dict(type="material", master_id="M01", name="样件", parent_id="M02",
             attributes={"类别": "耗材"}),
        dict(type="person", master_id="P01", name="模拟人员甲", parent_id="P01",
             attributes={"类别": "操作岗"})]}


def markdown(r):
    labels = {"INVALID_CODE": "编码格式错误", "DUPLICATE_ID": "编码重复",
              "MISSING_ATTRIBUTE": "缺必填属性", "AMBIGUOUS_PARENT": "父编码不唯一",
              "ORPHAN": "父节点不存在", "CYCLE": "父引用成环"}
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"规则与阈值均为{r['policy']}。采用 {r['metric']}，阈值 {r['threshold']}。",
             "", f"## 核验结果 {r['status']}", "",
             f"共 {r['total']} 行，严重问题 {r['critical_rows']} 行，疑似冗余 {r['duplicate_count']} 行，"
             f"重复率 {r['duplicate_rate_pct']}%，质量分 {r['quality_score']}。", "",
             "## 严重问题（按输入行号）", ""]
    if not r["critical_rows"]:
        lines.append("无。")
    for item in r["records"]:
        if item["issues"]:
            problems = "、".join(labels[k] for k in item["issues"])
            lines.append(f"- CRITICAL 第 {item['row']} 行，{problems}。")
    lines += ["", "## 疑似重复与保留建议", ""]
    if not r["clusters"]:
        lines.append("无。")
    for group in r["clusters"]:
        members = "、".join(map(str, group["members"]))
        lines.append(f"- WARNING 行号 {members}，建议优先复核保留第 {group['golden_row']} 行。")
        for edge in group["links"]:
            lines.append(f"  - 行 {edge['a']} 与 {edge['b']} 相似度 {edge['similarity']}"
                         f"（{edge['numerator']}/{edge['denominator']}）。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def input_path(value):
    if any(ud.category(c) == "Cc" for c in value):
        raise argparse.ArgumentTypeError("输入路径含控制字符")
    return Path(value)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=input_path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重问题返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_int=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError):
        print("[ERROR] 无法读取文件或 JSON 编码、数值、嵌套无效", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"[ERROR] 输入无效，{error}", file=sys.stderr)
        return 1
    if args.format == "md":
        print(markdown(report))
    else:
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        print()
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
