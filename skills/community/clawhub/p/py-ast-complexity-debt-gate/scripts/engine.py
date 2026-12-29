#!/usr/bin/env python3
"""Python AST 质量与覆盖率增量门禁。"""
import argparse
import ast
import json
import re
import sys
import warnings
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Python 代码圈复杂度（Cyclomatic Complexity）、函数膨胀、死分支与覆盖率增量门禁器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅供代码复核，不构成最终审计结论。"
DEFAULTS = dict(cc_warn=10, cc_critical=15, depth=4, loc=80, args=5)
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith,
          ast.Try, getattr(ast, "TryStar", ast.Try), ast.Match)
STOP = (ast.Return, ast.Raise, ast.Break, ast.Continue)
MUTABLE = (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)
UNKNOWN = object()


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def number(v, key, limit, places):
    if isinstance(v, bool) or not isinstance(v, (int, D, str)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v):
        raise ValueError(f"{key} 格式无效")
    n = D(v)
    if not n.is_finite() or not D(0) <= n <= D(limit) or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return n.copy_abs() if n else D(0)


def thresholds(config):
    fields(config, (), DEFAULTS)
    result = {}
    for key, value in {**DEFAULTS, **config}.items():
        n = number(value, key, 1000000, 6)
        if n != n.to_integral_value(rounding=ROUND_HALF_UP) or n < D(1):
            raise ValueError(f"{key} 必须为正整数")
        result[key] = int(n)
    if result["cc_warn"] >= result["cc_critical"]:
        raise ValueError("cc_warn 必须小于 cc_critical")
    return result


def literal(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        if isinstance(node.operand, ast.Constant) and type(node.operand.value) is int:
            value = node.operand.value
            return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.Tuple):
        parts = tuple(map(literal, node.elts))
        if UNKNOWN not in parts:
            return parts
    return UNKNOWN


def irrefutable(pattern):
    if isinstance(pattern, ast.MatchAs):
        return pattern.pattern is None or irrefutable(pattern.pattern)
    return isinstance(pattern, ast.MatchOr) and any(map(irrefutable, pattern.patterns))


class Audit(ast.NodeVisitor):
    def __init__(self, limits, source):
        self.limits = limits
        # AST columns are UTF-8 byte offsets. bytes.splitlines keeps form feeds.
        self.lines = source.encode("utf-8").splitlines()
        self.functions = []
        self.alerts = []
        self.scope = []
        self.current = None
        self.depth = D(0)

    def alert(self, code, node, level="WARN"):
        self.alerts.append(dict(level=level, code=code, line=node.lineno,
                                scope=".".join(self.scope) or "<module>"))

    def check_suite(self, suite):
        for previous, child in zip(suite, suite[1:]):
            if isinstance(previous, STOP) and isinstance(child, ast.stmt):
                self.alert("UNREACHABLE", child)

    def generic_visit(self, node):
        for _, children in ast.iter_fields(node):
            if isinstance(children, list) and children and isinstance(children[0], ast.stmt):
                self.check_suite(children)
        yield from ast.iter_child_nodes(node)

    def visit(self, node):
        # Handlers yield children in visit order. Resume each parent only after
        # its child finishes, keeping scope and depth off the Python call stack.
        stack = [self._visit_node(node)]
        while stack:
            child = next(stack[-1], None)
            if child is None:
                stack.pop()
            else:
                stack.append(self._visit_node(child))

    def _visit_node(self, node):
        parent_depth = self.depth
        if self.current is not None:
            points = D(0)
            if isinstance(node, (ast.If, ast.IfExp, ast.While, ast.For, ast.AsyncFor,
                                 ast.ExceptHandler, ast.Assert)):
                points = D(1)
            elif isinstance(node, ast.BoolOp):
                points = D(len(node.values)) - D(1)
            elif isinstance(node, ast.comprehension):
                points = D(1) + D(len(node.ifs))
            elif isinstance(node, ast.match_case):
                if not irrefutable(node.pattern):
                    points += D(1)
                if node.guard is not None:
                    points += D(1)
            self.current["cc"] += points
            # An elif is an If nested in orelse, with its parent depth still active.
            is_elif = isinstance(node, ast.If) and self.lines[node.lineno - 1].startswith(
                b"elif", node.col_offset)
            if isinstance(node, BLOCKS) and not is_elif:
                self.depth += D(1)
                self.current["depth"] = max(self.current["depth"], self.depth)
        yield from super().visit(node)
        self.depth = parent_depth

    def visit_If(self, node):
        condition = literal(node.test)
        if condition is not UNKNOWN:
            dead = node.orelse if condition else node.body
            if dead:
                self.alert("DEAD_BRANCH", dead[0])
        yield from self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.alert("BARE_EXCEPT", node)
        yield from self.generic_visit(node)

    def visit_Dict(self, node):
        seen = set()
        for key in node.keys:
            value = literal(key)
            if value is not UNKNOWN:
                if value in seen:
                    self.alert("DUPLICATE_KEY", key)
                seen.add(value)
        yield from self.generic_visit(node)

    def visit_ClassDef(self, node):
        yield from node.decorator_list
        yield from getattr(node, "type_params", ())
        yield from node.bases
        yield from node.keywords
        self.scope.append(node.name)
        outer, self.current = self.current, None
        self.check_suite(node.body)
        yield from node.body
        self.current = outer
        self.scope.pop()

    def defaults(self, args):
        for value in args.defaults + args.kw_defaults:
            if isinstance(value, MUTABLE) or (
                isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                and value.func.id in {"dict", "list", "set", "bytearray"}
            ):
                self.alert("MUTABLE_DEFAULT", value)

    def visit_Lambda(self, node):
        self.defaults(node.args)
        outer, self.current = self.current, None
        yield from self.generic_visit(node)
        self.current = outer

    def visit_FunctionDef(self, node):
        self.scope.append(node.name)
        a = node.args
        count = D(len(a.posonlyargs + a.args + a.kwonlyargs))
        for extra in (a.vararg, a.kwarg):
            if extra is not None:
                count += D(1)
        row = dict(name=".".join(self.scope), line=node.lineno,
                   loc=D(node.end_lineno) - D(node.lineno) + D(1),
                   args=count, cc=D(1), depth=D(0))
        self.functions.append(row)
        outer = self.current
        self.depth = D(0)
        self.defaults(a)
        # Function headers are outside the body metrics.
        self.current = None
        yield a
        yield from node.decorator_list
        if node.returns is not None:
            yield node.returns
        yield from getattr(node, "type_params", ())
        self.current = row
        self.check_suite(node.body)
        yield from node.body
        if row["cc"] > D(self.limits["cc_critical"]):
            self.alert("CC_HIGH", node, "CRITICAL")
        elif row["cc"] > D(self.limits["cc_warn"]):
            self.alert("CC_HIGH", node)
        for key in ("depth", "loc", "args"):
            if row[key] > D(self.limits[key]):
                self.alert(key.upper() + "_HIGH", node)
        for key in ("cc", "depth", "loc", "args"):
            row[key] = int(row[key])
        self.current = outer
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef


def fixed(n):
    value = format(n, "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def coverage(file, alerts):
    metrics = ("line", "branch")
    for side in ("baseline", "candidate"):
        fields(file[side], metrics)
    result = {}
    for key in metrics:
        before, after = (number(file[side][key], key, 100, 6)
                         for side in ("baseline", "candidate"))
        change = after - before
        result[key] = dict(baseline=fixed(before), candidate=fixed(after), delta=fixed(change))
        if file["modified"] and change < D(0):
            alerts.append(dict(level="CRITICAL", code=key.upper() + "_REGRESSION",
                               line=None, scope="<file>"))
    return result


def analyze(data):
    fields(data, ("files",), ("thresholds",))
    limits = thresholds(data.get("thresholds", {}))
    if not isinstance(data["files"], list) or not data["files"]:
        raise ValueError("files 必须为非空数组")
    report = dict(policy=POLICY, disclaimer=NOTICE, thresholds=limits,
                  allowed_drop_pp="0", files=[], status="PASS")
    seen = set()
    for file in data["files"]:
        fields(file, ("path", "source", "modified", "baseline", "candidate"))
        path = file["path"]
        if (not isinstance(path, str) or not re.fullmatch(r"(?:[\w.-]+/)*[\w.-]+\.py", path)
                or any(part in (".", "..") for part in path.split("/")) or path in seen):
            raise ValueError("path 无效或重复")
        seen.add(path)
        if type(file["modified"]) is not bool:
            raise ValueError("modified 须为布尔值")
        src = file["source"]
        if not isinstance(src, str) or not src.strip():
            raise ValueError("source 须为非空 Python 源码")
        if re.search(r"[\x00-\x08\x0b\x0e-\x1f\x7f-\x9f]", src):
            raise ValueError("source 含不允许的控制字符")
        audit = Audit(limits, src)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            warnings.simplefilter("ignore", DeprecationWarning)
            tree = ast.parse(src)
        audit.visit(tree)
        audit.alerts.sort(key=lambda item: item["line"])
        stats = coverage(file, audit.alerts)
        report["files"].append(dict(path=path, modified=file["modified"], coverage=stats,
                                    functions=audit.functions, alerts=audit.alerts))
        for alert in audit.alerts:
            if alert["level"] == "CRITICAL" or report["status"] == "PASS":
                report["status"] = alert["level"]
    return report


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return analyze(data)


def demo():
    source = """def ready(value):
    return value is not None

def select(items, cache={}):
    if False:
        return None
    try:
        return {1: items, 1: cache}
    except:
        return {}
        cache.clear()
"""
    return dict(files=[dict(path="sample.py", source=source, modified=True,
                            baseline=dict(line=92, branch=84), candidate=dict(line=93, branch=83))])


def markdown(report):
    limits = report["thresholds"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"## 门禁结果 {report['status']}",
             "", f"阈值均为{POLICY}。圈复杂度超过 {limits['cc_warn']} 预警，"
             f"超过 {limits['cc_critical']} 严重。嵌套、行数、参数上限分别为 "
             f"{limits['depth']}、{limits['loc']}、{limits['args']}。修改文件覆盖率容许下降 0 个百分点。"]
    for file in report["files"]:
        state = "已修改" if file["modified"] else "未修改"
        lines += ["", f"## 文件 `{file['path']}`（{state}）", "",
                  "|覆盖率|基线 %|候选 %|变化（百分点）|", "|---|---:|---:|---:|"]
        for key, label in (("line", "行"), ("branch", "分支")):
            row = file["coverage"][key]
            lines.append(f"|{label}|{row['baseline']}|{row['candidate']}|{row['delta']}|")
        lines += ["", "|函数|起始行|圈复杂度|最大嵌套|行数|参数数|", "|---|---:|---:|---:|---:|---:|"]
        for f in file["functions"]:
            lines.append("|`{name}`|{line}|{cc}|{depth}|{loc}|{args}|".format(**f))
        lines += ["", "### 风险提示", ""]
        for a in file["alerts"]:
            lines.append(f"- **{a['level']}** `{a['code']}`　"
                         f"位置 {a['line'] or '文件级'}，范围 `{a['scope']}`")
        if not file["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("不允许非有限数")


def decimal_token(token):
    if "e" in token.lower():
        raise ValueError("不允许科学计数法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="运行脱敏示例")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token, parse_int=D,
            parse_constant=reject_constant, object_pairs_hook=unique)
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0
    except SyntaxError as exc:
        print(f"[ERROR] Python 语法错误，行 {exc.lineno}", file=sys.stderr)
    except (OSError, UnicodeError, DecimalException, RecursionError, OverflowError, MemoryError):
        print("[ERROR] 文件读取、编码、数值或嵌套深度无效", file=sys.stderr)
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
