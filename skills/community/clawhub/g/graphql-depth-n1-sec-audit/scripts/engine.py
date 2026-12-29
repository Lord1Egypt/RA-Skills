#!/usr/bin/env python3
"""离线审计 GraphQL 对象定义与查询样本。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "GraphQL Schema 查询深度炸弹、复杂度成本上限、N+1 风险与字段鉴权静态审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助静态排查，不构成最终审计结论；数据库次数为模型上界，非实测。"
ZERO, ONE = D(0), D(1)
NAME = r"[_A-Za-z][_A-Za-z0-9]*"
MAX_NAME = 80
SCALARS = {"ID", "String", "Int", "Float", "Boolean"}
PII = {"email", "phone", "mobile", "address", "ssn", "idcard", "phonenumber",
       "mobilephone", "emailaddress", "nationalid", "passport", "bankaccount"}


def require(ok, message="输入结构或取值非法"):
    if not ok:
        raise ValueError(message)


def keys(obj, required, optional=""):
    needed = set(required.split())
    require(isinstance(obj, dict) and needed <= obj.keys() <= needed.union(optional.split()),
            "对象字段缺失或多余，必填 " + required + "，可选 " + optional)


def name(value):
    require(isinstance(value, str) and len(value) <= MAX_NAME and re.fullmatch(NAME, value),
            "标识符无效")
    return value


def json_number(text):
    require("e" not in text.lower(), "计数不支持科学计数法")
    value = D(text)
    require(value.is_finite(), "计数必须是有限数")
    return value


def count(value, minimum=ZERO):
    require(not isinstance(value, bool) and isinstance(value, (int, D)), "计数必须是数字")
    n = D(value)
    require(n.is_finite() and minimum <= n <= D("999999999999999999") and
            n == n.to_integral_value(), "计数越界或非整数")
    return n.copy_abs().quantize(ONE, rounding=ROUND_HALF_UP)


def flag(value):
    require(type(value) is bool, "开关须为布尔值")
    return value


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 键重复")
    return obj


def cycles(graph):
    """Tarjan 强连通分量，每个递归分量报告一次。"""
    index, low, active, stack = {}, {}, set(), []

    def visit(node):
        low[node] = index[node] = len(index)
        active.add(node)
        stack.append(node)
        for child in sorted(graph[node]):
            if child not in index:
                yield from visit(child)
                low[node] = min(low[node], low[child])
            elif child in active:
                low[node] = min(low[node], index[child])
        if low[node] == index[node]:
            group = []
            while node in active:
                item = stack.pop()
                active.remove(item)
                group.append(item)
            if len(group) > 1 or node in graph[node]:
                yield sorted(group)

    for node in sorted(graph):
        if node not in index:
            yield from visit(node)


def schema(types, alert):
    require(isinstance(types, dict) and "Query" in types and len(types) <= 400,
            "types 必须包含 Query，最多 400 个对象")
    graph = {t: set() for t in types}
    fields = {}
    for t, members in types.items():
        require(name(t) not in SCALARS and isinstance(members, dict) and members,
                "对象类型或字段表无效")
        for key, field in members.items():
            path = t + "." + name(key)
            keys(field, "type", "first limit batched dataLoader directives pii")
            ref = field["type"]
            require(isinstance(ref, str) and re.fullmatch(
                rf"(?:{NAME}|\[{NAME}!?\])!?", ref), "字段类型格式无效")
            target = ref.strip("[]!")
            listing = ref.startswith("[")
            require(target in types or target in SCALARS, "引用了未知类型")
            if target in types:
                graph[t].add(target)
            caps = [count(field[k], ONE) for k in ("first", "limit") if k in field]
            require(listing or not caps, "非列表字段不可设置分页上限")
            cap = min(caps, default=None)
            if listing and cap is None:
                alert("LIST_UNBOUNDED", path, "列表缺少服务端 first/limit 上限")
            directives = field.get("directives", [])
            require(isinstance(directives, list), "指令列表无效")
            for directive in directives:
                require(isinstance(directive, str) and directive.startswith("@"), "指令格式无效")
                name(directive[1:])
            require(len(set(directives)) == len(directives), "指令重复")
            auth = bool({"@auth", "@role", "@roles"}.intersection(directives))
            if t == "Mutation" and not auth:
                alert("MUTATION_AUTH", path, "变更缺少鉴权指令")
            if (flag(field.get("pii", False)) or key.lower().replace("_", "") in PII) and not auth:
                alert("PII_AUTH", path, "敏感字段缺少字段级鉴权")
            batch = flag(field.get("batched", False))
            loader = flag(field.get("dataLoader", False))
            fields[t, key] = (target, listing, cap, batch or loader)
    for group in cycles(graph):
        alert("TYPE_CYCLE", ",".join(group), "递归类型可反复展开，请核实深度限制", "WARN")
    return fields


# 源码允许制表和换行作为排版空白。普通字符串内必须转义这些字符。
INVALID_SOURCE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]")
STRING_SPECIAL = re.compile(r'["\\\t\r\n]')
UNICODE_ESCAPE = re.compile(r"\\u(?:([0-9A-Fa-f]{4})|\{0*([0-9A-Fa-f]{1,6})\})")
LOW_SURROGATE = re.compile(r"\\u[dD][c-fC-F][0-9A-Fa-f]{2}")


def string_end(source, start):
    """只校验普通字符串并跳过它，转义后的字符不参与查询分词。"""
    pos = start + 1
    while True:
        special = STRING_SPECIAL.search(source, pos)
        require(special, "字符串未闭合")
        pos = special.start()
        if source[pos] == '"':
            return pos + 1
        require(source[pos] == "\\" and pos + 1 < len(source), "字符串含控制字符或转义不完整")
        if source[pos + 1] in '"\\/bfnrt':
            pos += 2
            continue
        escape = UNICODE_ESCAPE.match(source, pos)
        require(escape, "字符串转义无效")
        fixed, braced = escape.groups()
        value = int(fixed or braced, 16)
        pos = escape.end()
        if fixed and 0xD800 <= value <= 0xDBFF:
            low = LOW_SURROGATE.match(source, pos)
            require(low, "高代理项后缺少低代理项")
            pos = low.end()
        else:
            require(value <= 0x10FFFF and not 0xD800 <= value <= 0xDFFF, "无效 Unicode 标量")


# 逐个读取词元，注释只到本行末，字符串整体消费。
def tokens(source):
    require(isinstance(source, str), "document 必须为字符串")
    require(not INVALID_SOURCE.search(source), "document 含非法控制字符或代理项")
    pos = 0
    while pos < len(source):
        ch = source[pos]
        if ch in " \t\r\n,\ufeff":
            pos += 1
        elif ch == "#":
            while pos < len(source) and source[pos] not in "\r\n":
                pos += 1
        elif source.startswith('"""', pos):
            pos += 3
            while not source.startswith('"""', pos):
                require(pos < len(source), "块字符串未闭合")
                pos += 4 if source.startswith('\\"""', pos) else 1
            pos += 3
            yield '""'
        elif ch == '"':
            pos = string_end(source, pos)
            yield '""'
        elif ch in "{}():!$":
            yield ch
            pos += 1
        else:
            end = pos + MAX_NAME + 1
            match = re.match(NAME + r"|-?(?:0|[1-9][0-9]*)(?![.0-9A-Za-z_])", source[pos:end])
            require(match and len(match[0]) <= MAX_NAME, "不支持的查询词元")
            yield match[0]
            pos += len(match[0])
    yield ""


def product(a, b):
    if a == ZERO or b == ZERO:
        return ZERO
    return None if a is None or b is None else a * b


def plus(a, b):
    return None if a is None or b is None else a + b


class Document:
    def __init__(self, row, fields, alert):
        keys(row, "id document", "variables batch_size")
        self.id = name(row["id"])
        self.fields = fields
        self.alert = alert
        self.stream = tokens(row["document"])
        self.token = next(self.stream)
        self.depth = self.aliases = self.cost = self.db = ZERO
        self.batch = count(row.get("batch_size", 1), ONE)
        self.variables = row.get("variables", {})
        require(isinstance(self.variables, dict))
        self.used = set()

    def take(self, expected=None):
        value = self.token
        require(value and (expected is None or value == expected), "查询结构错误或未闭合")
        self.token = next(self.stream)
        return value

    def arguments(self):
        args = {}
        if self.token == "(":
            self.take()
            while True:
                key = name(self.take())
                require(key not in args, "参数重复")
                self.take(":")
                value = self.take()
                if value == "$":
                    var = name(self.take())
                    require(var in self.variables, "变量未提供")
                    self.used.add(var)
                    value = self.variables[var]
                elif key in ("first", "limit"):
                    require(re.fullmatch(r"-?[0-9]+", value), "分页参数须为整数")
                    value = D(value)
                else:
                    require(value == '""' or re.fullmatch(NAME + r"|-?[0-9]+", value),
                            "不支持的参数值")
                args[key] = value
                if self.token == ")":
                    self.take()
                    break
        return [count(args[k]) for k in ("first", "limit") if k in args]

    def selection(self, owner, path, depth, parents, below_list):
        require(depth <= D(128), "样本超过解析深度 128")
        self.depth = max(self.depth, depth)
        self.take("{")
        seen = set()
        while self.token != "}":
            response = key = name(self.take())
            require(response not in seen, "同层响应键冲突")
            seen.add(response)
            if self.token == ":":
                self.take()
                key = name(self.take())
                self.aliases += ONE
            require((owner, key) in self.fields, "未知字段")
            target, listing, cap, batched = self.fields[owner, key]
            here = path + "." + response
            limits = self.arguments()
            require(listing or not limits, "非列表字段包含分页参数")
            if cap is not None:
                limits.append(cap)
            size = min(limits, default=None) if listing else ONE
            rows = product(parents, size)
            if listing and size is None:
                self.alert("QUERY_UNBOUNDED", here, "查询列表无分页界限")
            if depth == ONE or listing or target not in SCALARS:
                calls = (ZERO if parents == ZERO else ONE) if batched else parents
                self.db = plus(self.db, calls)
                if below_list and not batched and (parents is None or parents > ONE):
                    self.alert("N_PLUS_ONE", here, "列表下的解析器缺少批处理标记", "WARN")
            if target in SCALARS:
                self.cost = plus(self.cost, rows)
            else:
                self.selection(target, here, depth + ONE, rows, below_list or listing)
        require(seen, "空选择集")
        self.take("}")

    def run(self, policy):
        operation = "query"
        declared = set()
        if self.token != "{":
            operation = self.take()
            require(operation in ("query", "mutation"), "仅支持 query 或 mutation")
            if self.token not in ("(", "{"):
                name(self.take())
            if self.token == "(":
                self.take()
                while True:
                    self.take("$")
                    var = name(self.take())
                    require(var not in declared, "变量重复")
                    declared.add(var)
                    self.take(":")
                    self.take("Int")
                    if self.token == "!":
                        self.take()
                    if self.token == ")":
                        self.take()
                        break
        require(declared == self.variables.keys(), "变量与声明不一致")
        for value in self.variables.values():
            count(value)
        self.selection(operation.capitalize(), self.id, ONE, ONE, False)
        require(not self.token and declared == self.used, "多余文档内容或未使用变量")
        result = dict(depth=self.depth, complexity=self.cost, aliases=self.aliases,
                      batch_size=self.batch, db_queries=self.db)
        for metric, limit in policy.items():
            value = result[metric]
            if limit is not None and (value is None or value > limit):
                self.alert(metric.upper() + "_EXCEEDED", self.id, metric + " 超出拟议上限")
        return dict(id=self.id, operation=operation, **result)


def display(value):
    return "UNBOUNDED" if value is None else format(value, "f")


def audit(data):
    with localcontext() as ctx:
        # 128 层，每层最多 18 位，另留足够位数累计所有叶子。
        ctx.prec = 2400
        ctx.rounding = ROUND_HALF_UP
        keys(data, "types queries production introspection", "policy")
        config = data.get("policy", {})
        keys(config, "", "depth complexity aliases batch_size")
        policy = dict(depth=count(config.get("depth", 8), ONE),
                      complexity=count(config.get("complexity", 10000), ONE))
        alerts = []

        def alert(code, path, message, level="CRITICAL"):
            alerts.append(dict(level=level, code=code, path=path, message=message))

        for key in ("aliases", "batch_size"):
            value = config.get(key)
            policy[key] = None if value is None else count(value, ZERO if key == "aliases" else ONE)
            if value is None:
                alert(key.upper() + "_UNBOUNDED", "policy." + key, key + " 未设上限")
        production = flag(data["production"])
        if flag(data["introspection"]) and production:
            alert("PROD_INTROSPECTION", "introspection", "生产环境开启内省")
        fields = schema(data["types"], alert)
        queries = data["queries"]
        require(isinstance(queries, list) and queries, "queries 须为非空数组")
        seen, results = set(), []
        for row in queries:
            doc = Document(row, fields, alert)
            require(doc.id not in seen, "查询 ID 重复")
            seen.add(doc.id)
            results.append(doc.run(policy))
        return dict(title=TITLE, disclaimer=NOTICE, policy_status=POLICY,
                    policy=policy, queries=results, alerts=alerts)


def markdown(report):
    limits = "，".join(f"{k}={display(v)}" for k, v in report["policy"].items())
    lines = ["# " + TITLE, "", NOTICE, "", f"策略（{POLICY}） {limits}", "",
             "## 查询上界", "", "|样本|操作|深度|复杂度|别名|批量|单次数据库调用|",
             "|---|---|---:|---:|---:|---:|---:|"]
    for row in report["queries"]:
        values = [row["id"], row["operation"]] + [
            display(row[k]) for k in ("depth", "complexity", "aliases", "batch_size", "db_queries")]
        lines.append("|" + "|".join(values) + "|")
    lines.extend(["", "## 风险提示", ""])
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} \x60{a['path']}\x60 {a['message']}")
    if not report["alerts"]:
        lines.append("未触发已配置规则。")
    return "\n".join(lines)


def demo():
    return dict(production=True, introspection=True, policy=dict(depth=3, complexity=50),
                types={"Query": {"status": {"type": "String"}, "users": {"type": "[User]", "first": 10}},
                       "User": {"friends": {"type": "[User]"}, "email": {"type": "String"},
                                "team": {"type": "Team"}},
                       "Team": {"id": {"type": "ID"}},
                       "Mutation": {"reset": {"type": "Boolean"}}},
                queries=[dict(id="Simple", document="{ status }"),
                         dict(id="Nested", document="{ a:users { friends(limit:6) { team { id } } } }"),
                         dict(id="Open", document="{ users { friends { email } } }")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            with args.input.open("rb") as stream:
                raw = stream.read(1048577)
            require(len(raw) <= 1048576, "输入超过 1 MiB")
            data = json.loads(raw.decode("utf-8-sig"), parse_int=D, parse_float=json_number,
                              parse_constant=json_number, object_pairs_hook=unique)
        report = audit(data)
    except (ValueError, DecimalException, RecursionError, OSError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, default=display, indent=2))
    return 2 if args.strict_exit and any(
        a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
