#!/usr/bin/env python3
"""在固定合成语料上审计脱敏规则，不向回溯引擎提交用户表达式。"""
import argparse
import json
import re
import sys
import warnings
from dataclasses import dataclass
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

try:
    from re import _parser as rx
except ImportError:  # Python 3.10
    import sre_parse as rx

TITLE = "日志敏感信息脱敏规则覆盖率与正则表达式 ReDoS 灾难性回溯静态审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，合成样本与静态启发式结果不构成最终审计结论。"
DEFAULTS = {"max_rules": 32, "max_timeout_ms": 100, "max_collateral_pct": 10}
LIMITS = {"max_rules": 128, "max_timeout_ms": 60000, "max_collateral_pct": 100}
HUNDRED = D(100)
MATCH_BUDGET = D(50000)


def card():
    prefix = "000000000000004"
    total = D(0)
    for i, digit in enumerate(prefix):
        value = D(digit) * (2 if i % 2 == 0 else 1)
        total += value - 9 if value > 9 else value
    return prefix + str((10 - total % 10) % 10)


# 样本标签、前缀、唯一敏感区间内容、后缀；只对原始位置计分。
CASES = (
    ("card", "card=", card(), ""),
    ("bearer", "Authorization: Bearer ", "Test_9-x", ""),
    ("jwt", "Authorization: Bearer ", "eyJ0eXAiOiJKV1QifQ.e30.ZHVtbXk", ""),
    ("national_id", "id=", "00000020000101001X", ""),
    ("email", "email=", "audit@example.com", ""),
    ("phone", "phone=", "0" * 11, ""),
    ("password", "password=", "Fake!42", ""),
    ("api_key", "api_key=", "demo_A7-z", ""),
    ("json", '{"password":"', "Fake!42", '"}'),
    ("url", "email=", "audit%40example.com", "&ok=1"),
)
CONTROLS = {
    "status": "status=ok",
    "counter": "count=42",
    "field": "password_policy=strong",
    "auth": "Authorization: none",
    "version": "version=2.0",
    "message": "reset password requested",
    "identifier": "cardinality=8",
    "path": "route=/health",
    "flag": '{"email_enabled":true}',
    "duration": "duration_ms=100",
}
ALPHABET = frozenset(chr(n) for n in range(128))
DOT_CHARS = ALPHABET - {"\n"}
ASCII_SPACE = frozenset(" \t\n\r\f\v")
CATEGORIES = {"DIGIT": str.isdigit, "SPACE": str.isspace,
              "WORD": lambda c: c == "_" or c.isalnum()}


def charset(op, arg, flags, alphabet):
    """将字符谓词映射为有限字符集。语料均为 ASCII。"""
    if op == "ANY":
        return alphabet if flags & re.S else alphabet - {"\n"}
    if op == "IN":
        negate = str(arg[0][0]) == "NEGATE"
        chars = set()
        for kind, value in arg[int(negate):]:
            chars.update(charset(str(kind), value, flags, alphabet))
        return alphabet - chars if negate else frozenset(chars)
    if op == "CATEGORY":
        name = str(arg).removeprefix("CATEGORY_")
        category = name.removeprefix("NOT_")
        if category == "SPACE" and flags & re.A:
            chars = alphabet & ASCII_SPACE
        else:
            chars = frozenset(filter(CATEGORIES[category], alphabet))
        return alphabet - chars if name.startswith("NOT_") else chars
    if op not in ("RANGE", "LITERAL", "NOT_LITERAL"):
        raise ValueError("不支持此正则结构")
    lo, hi = arg if op == "RANGE" else (arg, arg)
    if hi > 127:
        raise ValueError("规则字符和范围仅支持 ASCII")
    chars = frozenset(chr(i) for i in range(lo, hi + 1))
    if flags & re.I:
        chars |= frozenset(c.swapcase() for c in chars)
    return alphabet - chars if op == "NOT_LITERAL" else chars


@dataclass(frozen=True)
class Run:
    """可变多次重复在序列边界暴露的首字符集。"""
    first: frozenset
    dot: bool
    anchored: bool


def check_boundary(left, right, risks):
    """后续项即使不以重复开头，也会使前一项的通配重复不再位于末尾。"""
    for prev in left:
        if prev.dot and not prev.anchored:
            risks.add("UNANCHORED_WILDCARD")
        for following in right:
            if prev.first & following.first:
                risks.add("ADJACENT_WILDCARDS" if prev.dot and following.dot
                          else "ADJACENT_OVERLAP")


@dataclass(frozen=True)
class Node:
    kind: str
    value: object
    first: frozenset
    nullable: bool = False
    repeated: bool = False
    overlap: bool = False
    single_char: bool = False
    anchored: bool = False
    leading: frozenset = frozenset()
    trailing: frozenset = frozenset()

    @property
    def dot(self):
        """仅单字符谓词可等价于普通点号或 DOTALL 点号。"""
        return self.single_char and DOT_CHARS <= self.first

    @property
    def empty_sequence(self):
        return self.kind == "seq" and not self.value


def sequence(items, flags, risks, anchored=False):
    nodes = []
    start = anchored
    for op, arg in items:
        kind = str(op)
        if kind == "SUBPATTERN":
            _, add, remove, body = arg
            # 局部 a、u 模式互斥，离开分组时恢复外层模式。
            if add & (re.A | re.U):
                remove |= re.A | re.U
            node = sequence(body, (flags & ~remove) | add, risks, start)
            # 零次项移除后，空分组不遮挡点号，也不构成后续项。
            if node.empty_sequence:
                continue
        elif kind == "BRANCH":
            branches = [sequence(b, flags, risks, start) for b in arg[1]]
            first = frozenset()
            overlap = False
            for branch in branches:
                overlap |= branch.nullable or bool(first & branch.first) or branch.overlap
                first |= branch.first
            node = Node("choice", branches, first, any(b.nullable for b in branches),
                        any(b.repeated for b in branches), overlap,
                        single_char=all(b.single_char for b in branches),
                        anchored=all(b.anchored for b in branches),
                        leading=frozenset().union(*(b.leading for b in branches)),
                        trailing=frozenset().union(*(b.trailing for b in branches)))
        elif kind in ("MAX_REPEAT", "MIN_REPEAT"):
            low, high, body = arg
            if not high:
                # 零次仍校验语法和支持范围，但不传播不可执行的风险。
                sequence(body, flags, set(), start)
                continue
            child = sequence(body, flags, risks, start)
            if child.empty_sequence:
                continue
            variable = high > 1 and low != high
            if variable and child.repeated:
                risks.add("NESTED_REPEAT")
            if high > 1 and child.overlap:
                risks.add("OVERLAPPING_BRANCH")
            if high > 1:
                # 只要可能有下一副本，就检查副本间边界，独立于嵌套告警。
                check_boundary(child.trailing, child.leading, risks)
            leading, trailing = child.leading, child.trailing
            if variable:
                outer = Run(child.first, child.dot, start)
                leading |= {outer}
                trailing |= {outer}
            node = Node("repeat", (low, high, child, kind == "MIN_REPEAT"),
                        child.first, not low or child.nullable,
                        variable or child.repeated, child.overlap,
                        single_char=low == high == 1 and child.single_char,
                        anchored=bool(low) and child.anchored,
                        leading=leading, trailing=trailing)
        elif kind == "AT":
            anchor = str(arg).removeprefix("AT_")
            if anchor not in ("BEGINNING", "BEGINNING_STRING", "END", "END_STRING",
                              "BOUNDARY", "NON_BOUNDARY"):
                raise ValueError("不支持此锚点")
            node = Node("anchor", anchor, frozenset(), True,
                        anchored=anchor.startswith("BEGINNING"))
        else:
            chars = charset(kind, arg, flags, ALPHABET)
            node = Node("char", chars, chars, single_char=True)
        nodes.append(node)
        start |= node.anchored

    first = frozenset()
    leading = trailing = frozenset()
    nullable = True
    for node in nodes:
        if nullable:
            first |= node.first
            leading |= node.leading
        check_boundary(trailing, node.leading, risks)
        trailing = trailing | node.trailing if node.nullable else node.trailing
        nullable &= node.nullable
    if len(nodes) == 1:
        return nodes[0]
    # 首字符集含选填项时，后面的必经起始锚点仍对整个序列有效。
    return Node("seq", nodes, first, nullable, any(n.repeated for n in nodes),
                any(n.overlap for n in nodes), anchored=any(n.anchored for n in nodes),
                leading=leading, trailing=trailing)


def preserve_choices(pattern):
    """在真正的 | 后加空标志组，防止解析器提取公共前缀或合并字符类。"""
    source = rx.Tokenizer(pattern)
    parts = []
    start = 0
    while source.next is not None:
        token = source.get()
        if token == "[":
            source.match("^")
            source.match("]")
            while source.next is not None and source.get() != "]":
                pass
        elif token == "(" and source.match("?") and source.match("#"):
            while source.next is not None and source.get() != ")":
                pass
        elif token == "|":
            end = source.tell()
            parts.extend((pattern[start:end], "(?i:)"))
            start = end
    return "".join(parts) + pattern[start:]


def analyze(pattern):
    if (not isinstance(pattern, str) or not pattern.strip() or D(len(pattern)) > 256
            or not all(32 <= ord(c) <= 126 for c in pattern)):
        raise ValueError("pattern 须为 1 至 256 个非全空白可打印 ASCII 字符")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", FutureWarning)
            warnings.simplefilter("error", DeprecationWarning)
            parsed = rx.parse(pattern, 0)
            if parsed.state.flags & rx.FLAGS.get("t", 0):
                raise ValueError("不支持正则模板模式 (?t)")
            risks = set()
            root = sequence(parsed, parsed.state.flags, risks)
            # 匹配仍用原树，静态分析单独保留源分支，不改变节点访问预算。
            if "|" in pattern:
                marked = preserve_choices(pattern)
                if marked != pattern:
                    original_choices = rx.parse(marked, 0)
                    # 保留原树的风险，源分支检查只补充告警。
                    sequence(original_choices, original_choices.state.flags, risks)
        return root, sorted(risks)
    except (re.error, FutureWarning, DeprecationWarning, OverflowError, RecursionError, KeyError) as exc:
        raise ValueError("正则语法无效或不受支持") from exc


class Exhausted(Exception):
    pass


def match_spans(root, text, budget):
    """按左优先、非重叠顺序生成非空匹配区间。每条规则共享固定预算。"""
    end = len(text)

    def visit(node, pos, index=0):
        budget[0] -= 1
        if budget[0] < 0:
            raise Exhausted
        if node.kind == "char":
            if pos < end and text[pos] in node.first:
                yield pos + 1
        elif node.kind == "anchor":
            left = pos > 0 and (text[pos-1].isalnum() or text[pos-1] == "_")
            right = pos < end and (text[pos].isalnum() or text[pos] == "_")
            if {"BEGINNING": pos == 0, "BEGINNING_STRING": pos == 0,
                "END": pos == end, "END_STRING": pos == end,
                "BOUNDARY": left != right, "NON_BOUNDARY": left == right}[node.value]:
                yield pos
        elif node.kind == "choice":
            for child in node.value:
                yield from visit(child, pos)
        elif node.kind == "seq":
            if index == len(node.value):
                yield pos
            else:
                for stop in visit(node.value[index], pos):
                    yield from visit(node, stop, index + 1)
        else:
            low, high, child, lazy = node.value
            if index >= low and lazy:
                yield pos
            if index < high:
                for stop in visit(child, pos):
                    # 必选次即使为空也要继续。只有额外尝试的空迭代才停止扩展。
                    if stop == pos and index >= low:
                        yield pos
                    else:
                        yield from visit(node, stop, index + 1)
            if index >= low and not lazy:
                yield pos

    pos = 0
    while pos < end:
        stop = next((s for s in visit(root, pos) if s > pos), None)
        if stop is None:
            pos += 1
        else:
            yield pos, stop
            pos = stop


def matches(root, text, budget):
    covered = set()
    for start, stop in match_spans(root, text, budget):
        covered.update(range(start, stop))
    return covered


def number(value, key, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, (int, D)):
        raise ValueError(f"{key} 须为 JSON 数值")
    n = D(value)
    if not n.is_finite() or not minimum <= n <= maximum:
        raise ValueError(f"{key} 超出范围")
    if key == "max_collateral_pct":
        if n.as_tuple().exponent < -2:
            raise ValueError("比例最多两位小数")
        return abs(n)
    if n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    return abs(n)


def fixed(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失、多余或对象类型错误")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ["rules"], ["timeout_ms", "policy"])
    rules = data["rules"]
    if not isinstance(rules, list) or not 1 <= D(len(rules)) <= 128:
        raise ValueError("rules 需要 1 至 128 条规则")
    timeout = number(data.get("timeout_ms", 0), "timeout_ms", 0, 60000)
    custom = data.get("policy", {})
    fields(custom, [], DEFAULTS)
    policy = {k: number(custom.get(k, v), k, 0 if k == "max_collateral_pct" else 1,
                        LIMITS[k]) for k, v in DEFAULTS.items()}
    alerts = []

    def alert(code, subject, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, subject=subject))

    texts = [p + secret + s for _, p, secret, s in CASES] + list(CONTROLS.values())
    covered = [set() for _ in texts]
    seen = set()
    skipped = []
    for rule in rules:
        fields(rule, ["id", "pattern"])
        key = rule["id"]
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key)
                or key in seen):
            raise ValueError("规则 id 无效或重复")
        seen.add(key)
        try:
            root, risks = analyze(rule["pattern"])
        except ValueError as exc:
            raise ValueError(f"规则 {key}：{exc}") from exc
        if not risks:
            try:
                budget = [MATCH_BUDGET]
                spans = [matches(root, text, budget) for text in texts]
            except (Exhausted, RecursionError):
                risks.append("MATCH_LIMIT")
        if risks:
            skipped.append(key)
            for risk in risks:
                alert(risk, key)
        else:
            for union, span in zip(covered, spans):
                union.update(span)

    leaks = []
    for (label, prefix, secret, _), span in zip(CASES, covered):
        if not span.issuperset(range(len(prefix), len(prefix) + len(secret))):
            leaks.append(label)
            alert("SECRET_LEAK", label)
    collateral = [label for label, span in zip(CONTROLS, covered[len(CASES):]) if span]
    if D(len(rules)) > policy["max_rules"]:
        alert("RULE_LIMIT", "rules", "WARNING")
    if not timeout:
        alert("NO_TIMEOUT", "timeout_ms")
    elif timeout > policy["max_timeout_ms"]:
        alert("TIMEOUT_LIMIT", "timeout_ms", "WARNING")
    if D(len(collateral)) * HUNDRED > policy["max_collateral_pct"] * len(CONTROLS):
        alert("COLLATERAL_LIMIT", "controls", "WARNING")
    total = D(len(CASES))
    hits = total - len(leaks)
    recall = hits * HUNDRED / total
    rate = D(len(collateral)) * HUNDRED / len(CONTROLS)
    critical = any(a["level"] == "CRITICAL" for a in alerts)
    penalties = sum((D(5) for a in alerts if a["level"] == "WARNING"), D(0))
    score = D(0) if critical else max(D(0), recall * (HUNDRED - rate) / HUNDRED - penalties)
    return dict(policy_status=POLICY, disclaimer=NOTICE,
                policy={k: fixed(v) if k == "max_collateral_pct" else int(v)
                        for k, v in policy.items()},
                rule_count=len(rules), timeout_ms=int(timeout), skipped_rules=skipped,
                case_count=len(CASES), covered_count=int(hits), leaks=leaks,
                recall_pct=fixed(recall), leak_pct=fixed(HUNDRED - recall),
                control_count=len(CONTROLS), collateral=collateral,
                collateral_pct=fixed(rate), readiness_score=fixed(score),
                status="CRITICAL" if critical else "WARNING" if alerts else "CLEAN",
                alerts=alerts)


def build_demo_data():
    return dict(timeout_ms=120, rules=[
        dict(id="digits", pattern=r"\b\d{11,16}\b"),
        dict(id="auth", pattern=r"Bearer [\w.-]+"),
        dict(id="legacy", pattern=r"(a+)+$"),
    ])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"## {r['status']} · 就绪分 {r['readiness_score']} / 100", "",
             f"门槛与评分均为{POLICY}。规则 {r['rule_count']} 条（上限 {p['max_rules']}），"
             f"声明超时 {r['timeout_ms']} ms（上限 {p['max_timeout_ms']} ms），"
             f"误脱敏上限 {p['max_collateral_pct']}%。", "",
             f"跳过规则：{', '.join(r['skipped_rules']) or '无'}", "",
             "|指标|样本数 / 总数|比例|", "|---|---:|---:|",
             f"|完整召回|{r['covered_count']} / {r['case_count']}|{r['recall_pct']}%|",
             f"|漏脱敏|{len(r['leaks'])} / {r['case_count']}|{r['leak_pct']}%|",
             f"|误脱敏|{len(r['collateral'])} / {r['control_count']}|{r['collateral_pct']}%|",
             "", f"误脱敏样本：{', '.join(r['collateral']) or '无'}", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} · `{a['subject']}`"
                 for a in r["alerts"])
    return "\n".join(lines if r["alerts"] else lines + ["无预警。"])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if len(token) > 32 or "e" in token.lower() or token.endswith(("NaN", "Infinity")):
        raise ValueError("仅支持普通十进制数，最长 32 字符")
    return D(token)


def read_input(path):
    with path.open("rb") as stream:
        raw = stream.read(131073)
    if len(raw) > 131072:
        raise ValueError("文件超过 128 KiB")
    return json.loads(raw.decode("utf-8-sig"), parse_float=decimal_token,
                      parse_int=decimal_token, parse_constant=decimal_token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请参阅 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="合成演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 规则文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读或 JSON 无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
