#!/usr/bin/env python3
"""离线评测配对的结构化输出日志。"""

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal as D, DecimalException, InvalidOperation, ROUND_HALF_UP, localcontext
from pathlib import Path
from typing import NamedTuple

TITLE = "大模型结构化输出（JSON Schema）一次合规率、重试成本税与字段漂移评测器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，不构成最终审计结论。"
VERSIONS = ("baseline", "candidate")
TYPES = ("object", "array", "integer", "number", "string", "boolean", "null")
ZERO = D(0)
HUNDRED = D(100)
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
NON_WHITESPACE_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, mandatory, optional=""):
    keys = set(mandatory.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {mandatory}，可选 {optional or '无'}")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "JSON 键重复")
    return result


def invalid_constant(_):
    raise ValueError("禁止非有限数")


def check_strings(value, *, output=False):
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            require(not any(CONTROL.search(k) for k in item), "字段名包含控制字符")
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, str):
            # 模型正文允许 JSON 转义的换行、回车和制表符。
            forbidden = NON_WHITESPACE_CONTROL if output else CONTROL
            require(not forbidden.search(item), "字符串包含控制字符")


class WideNumber(NamedTuple):
    """超出 Decimal 指数范围时，分开保存有效数字与十进制指数。"""
    coefficient: D
    exponent: D


def json_number(text):
    try:
        return D(text)
    except InvalidOperation:
        base, exponent = text.lower().split("e")
        coefficient = D(base)
        if not coefficient:
            return ZERO
        sign, digits, scale = coefficient.as_tuple()
        end = len(digits)
        while digits[end - 1] == 0:
            end -= 1
        with localcontext() as ctx:
            ctx.prec = len(exponent) + 20
            power = D(exponent) + (scale + len(digits) - end)
        return WideNumber(D((sign, digits[:end], 0)), power)


def number_key(value):
    # 按符号、数量级、带符号的尾数精确排序，不展开指数。
    n, power = value if isinstance(value, WideNumber) else (D(value), ZERO)
    if not n:
        return 0, ZERO, ZERO
    sign, digits, _ = n.as_tuple()
    with localcontext() as ctx:
        ctx.prec = len(power.as_tuple().digits) + 20
        order = power + n.adjusted()
    return (-1 if sign else 1, order.copy_negate() if sign else order,
            D((sign, digits, 1 - len(digits))))


def decode_nested(text, decoder):
    """仅在标准解码器递归溢出时改用显式容器栈，标量仍由标准库解析。"""
    space = re.compile(r"[ \t\r\n]*")
    pos = space.match(text).end()
    stack = []
    while True:
        if stack:
            parent = stack[-1]
            obj = isinstance(parent, dict)
            close = "}" if obj else "]"
            if text.startswith(close, pos):
                stack.pop()
                pos = space.match(text, pos + 1).end()
                if not stack:
                    break
                continue
            if parent:
                if not text.startswith(",", pos):
                    raise json.JSONDecodeError("Expecting ',' delimiter", text, pos)
                pos = space.match(text, pos + 1).end()
            if obj:
                if not text.startswith('"', pos):
                    raise json.JSONDecodeError("Expecting property name", text, pos)
                key, pos = decoder.raw_decode(text, pos)
                require(key not in parent, "JSON 键重复")
                pos = space.match(text, pos).end()
                if not text.startswith(":", pos):
                    raise json.JSONDecodeError("Expecting ':' delimiter", text, pos)
                pos = space.match(text, pos + 1).end()
        if text.startswith(("[", "{"), pos):
            value = [] if text[pos] == "[" else {}
            pos += 1
        else:
            value, pos = decoder.raw_decode(text, pos)
        pos = space.match(text, pos).end()
        if not stack:
            root = value
        elif obj:
            parent[key] = value
        else:
            parent.append(value)
        if isinstance(value, (dict, list)):
            stack.append(value)
        elif not stack:
            break
    if pos != len(text):
        raise json.JSONDecodeError("Extra data", text, pos)
    return root


def decode(text):
    decoder = json.JSONDecoder(parse_float=json_number, parse_int=D, parse_constant=invalid_constant,
                               object_pairs_hook=unique)
    try:
        return decoder.decode(text)
    except RecursionError:
        return decode_nested(text, decoder)


def numeric(v):
    return isinstance(v, WideNumber) or (not isinstance(v, bool) and
                                         isinstance(v, (int, D)) and D(v).is_finite())


def quantity(v, name, high, places=0):
    require(numeric(v) and not isinstance(v, WideNumber), f"{name} 必须为范围内的 JSON 数字")
    n = D(v)
    require(ZERO <= n <= high and n == n.quantize(D(1).scaleb(-places)),
            f"{name} 范围或小数位无效")
    return n.normalize() if n else ZERO


def fixed(n):
    return format(n.normalize(), "f") if n else "0"


def percent(part, total):
    return fixed((part * HUNDRED / total).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def matches(v, t):
    if t in ("integer", "number"):
        if isinstance(v, WideNumber):
            return t == "number" or v.exponent >= ZERO
        return numeric(v) and (t == "number" or D(v) == D(v).to_integral_value())
    return type(v) is {"object": dict, "array": list, "boolean": bool,
                       "string": str, "null": type(None)}[t]


def types(schema):
    t = schema["type"]
    return t if isinstance(t, list) else [t]


def same(a, b):
    # Python 的布尔值与整数可相等，JSON 枚举须区分。
    pending = [(a, b)]
    while pending:
        a, b = pending.pop()
        if a is b:
            continue
        if numeric(a):
            if not numeric(b) or number_key(a) != number_key(b):
                return False
        elif type(a) is not type(b):
            return False
        elif isinstance(a, dict):
            if a.keys() != b.keys():
                return False
            pending.extend((a[k], b[k]) for k in a)
        elif isinstance(a, list):
            if len(a) != len(b):
                return False
            pending.extend(zip(a, b))
        elif a != b:
            return False
    return True


def check_schema(s):
    pending, enums = [s], []
    while pending:
        node = pending.pop()
        check_node(node)
        pending.extend(node.get("properties", {}).values())
        if "items" in node:
            pending.append(node["items"])
        if "enum" in node:
            enums.append(node)
    for node in reversed(enums):
        require(any(not violations(v, node) for v in node["enum"]), "enum 与约束冲突")


def check_node(s):
    fields(s, "type", "properties required additionalProperties items enum minimum maximum")
    ts = types(s)
    require(ts and all(t in TYPES for t in ts) and len(ts) == len(set(ts)), "type 无效")
    props, req = s.get("properties", {}), s.get("required", [])
    require("object" in ts or not s.keys() & {"properties", "required", "additionalProperties"},
            "对象关键字与类型冲突")
    require(isinstance(props, dict) and all(k and k.isprintable() for k in props)
            and isinstance(req, list) and all(isinstance(k, str) and k in props for k in req)
            and len(req) == len(set(req)) and isinstance(s.get("additionalProperties", True), bool),
            "属性、必填项或额外字段配置无效")
    if "items" in s:
        require("array" in ts, "items 仅适用于数组")
    for key in ("minimum", "maximum"):
        if key in s:
            require(("integer" in ts or "number" in ts) and numeric(s[key]), "数值边界无效")
    if "minimum" in s and "maximum" in s:
        require(number_key(s["minimum"]) <= number_key(s["maximum"]), "数值区间反向")
    if "enum" in s:
        values = s["enum"]
        require(isinstance(values, list) and values, "enum 必须为非空数组")
        check_strings(values)
        for i, v in enumerate(values):
            require(not any(same(v, other) for other in values[:i]), "enum 重复")


def violations(v, s, path="", nulls=None):
    errors = set()
    pending = [(v, s, path)]
    while pending:
        v, s, path = pending.pop()
        if v is None and nulls is not None and path:
            nulls.add(path)
        if not any(matches(v, t) for t in types(s)):
            errors.add("Type-Mismatch")
        if "enum" in s and not any(same(v, item) for item in s["enum"]):
            errors.add("Enum-Hallucination")
        if numeric(v) and ("minimum" in s or "maximum" in s):
            key = number_key(v)
            if (("minimum" in s and key < number_key(s["minimum"])) or
                    ("maximum" in s and key > number_key(s["maximum"]))):
                errors.add("Out-Of-Range")
        if isinstance(v, dict):
            props = s.get("properties", {})
            if set(s.get("required", [])) - v.keys():
                errors.add("Missing-Required")
            if not s.get("additionalProperties", True) and v.keys() - props.keys():
                errors.add("Extra-Field")
            for k in props.keys() & v.keys():
                ptr = path + "/" + k.replace("~", "~0").replace("/", "~1").replace("*", "~2")
                pending.append((v[k], props[k], ptr))
        if isinstance(v, list) and "items" in s:
            pending.extend((item, s["items"], path + "/*") for item in v)
    return errors


def inspect_output(row, schema, nulls):
    raw = row["raw"]
    errors = set()
    if row.get("finish_reason") in ("length", "max_tokens"):
        errors.add("Truncated-MaxTokens")
    try:
        value = decode(raw)
        check_strings(value, output=True)
    except ValueError as exc:
        errors.add("Syntax-Broken")
        if raw.lstrip().startswith(("\x60\x60\x60", "~~~")):
            errors.add("Markdown-Fence")
        if isinstance(exc, json.JSONDecodeError):
            before = raw[:exc.pos].rstrip(" \t\r\n")
            if (exc.msg.startswith("Illegal trailing comma") or
                    (raw[exc.pos:exc.pos + 1] in ("}", "]") and before.endswith(","))):
                errors.add("Trailing-Comma")
            if (exc.pos == len(raw) or exc.msg.startswith("Unterminated string")
                    or (exc.msg.startswith(r"Invalid \u") and
                        re.fullmatch(r"\\?u[0-9a-fA-F]{0,4}", raw[exc.pos:]))
                    or raw[exc.pos:] in ("t", "tr", "tru", "f", "fa", "fal", "fals", "n", "nu", "nul")):
                errors.add("Truncated-JSON")
        return errors
    return errors | violations(value, schema, nulls=nulls)


def summarize(cases, version, schema, price):
    tokens = retries = attempts = passed = first = ZERO
    failures, null_counts = Counter(), Counter()
    details = []
    for case in cases:
        rows = case[version]
        require(isinstance(rows, list) and rows, "每个版本须有尝试记录")
        previous = None
        for index, row in enumerate(rows):
            fields(row, "raw tokens", "finish_reason timestamp_ms")
            require(("timestamp_ms" in row) == ("timestamp_ms" in rows[0]), "同组时间戳须完整")
            require(isinstance(row["raw"], str) and row.get("finish_reason", "stop")
                    in ("stop", "length", "max_tokens"), "输出或结束原因无效")
            if "timestamp_ms" in row:
                stamp = quantity(row["timestamp_ms"], "timestamp_ms", D("1e18"))
                require(previous is None or previous < stamp, "时间戳须严格递增")
                previous = stamp
            count = quantity(row["tokens"], "tokens", D("1e12"))
            require(count > ZERO, "tokens 须为正整数")
            tokens += count
            attempts += D(1)
            if index:
                retries += count
            nulls = set()
            issues = inspect_output(row, schema, nulls)
            if not index:
                null_counts.update(nulls)
            if issues:
                failures.update(issues)
                details.append(dict(id=case["id"], attempt=index + 1, codes=sorted(issues)))
            else:
                require(index == len(rows) - 1, "合规后仍有修复重试")
                passed += D(1)
                if not index:
                    first += D(1)
    summary = dict(first_pass_valid=int(first), first_pass_valid_pct=percent(first, D(len(cases))),
                   attempts=int(attempts), compliant=int(passed),
                   strict_schema_compliance_pct=percent(passed, attempts),
                   total_tokens=int(tokens), retry_tokens=int(retries),
                   retry_token_tax_pct=percent(retries, tokens),
                   extra_cost_usd=fixed(retries * price / D(1000000)),
                   failures=dict(sorted(failures.items())), details=details)
    return summary, null_counts


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "schema cases usd_per_million_tokens", "sla_floor_pct null_spike_pp")
        check_schema(data["schema"])
        price = quantity(data["usd_per_million_tokens"], "usd_per_million_tokens", D("1e9"), 12)
        floor = quantity(data.get("sla_floor_pct", 95), "sla_floor_pct", HUNDRED, 6)
        spike = quantity(data.get("null_spike_pp", 5), "null_spike_pp", HUNDRED, 6)
        cases = data["cases"]
        require(isinstance(cases, list) and cases, "cases 须为非空数组")
        seen = set()
        for case in cases:
            fields(case, "id baseline candidate")
            key = case["id"]
            require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key)
                    and key not in seen, "样本 ID 无效或重复")
            seen.add(key)
        alerts = []
        report = dict(policy=POLICY, disclaimer=NOTICE, sla_floor_pct=fixed(floor),
                      null_spike_pp=fixed(spike), usd_per_million_tokens=fixed(price),
                      cases=len(cases), alerts=alerts)
        nulls = {}
        for version in VERSIONS:
            r, nulls[version] = summarize(cases, version, data["schema"], price)
            report[version] = r
            for metric, good, total in (("first_pass_valid_pct", r["first_pass_valid"], len(cases)),
                                        ("strict_schema_compliance_pct", r["compliant"], r["attempts"])):
                if D(good) * HUNDRED < floor * D(total):
                    alerts.append(dict(level="CRITICAL", code="Below-SLA", target=version + "." + metric))
        b, c = report["baseline"], report["candidate"]
        for metric, regressed in (
            ("first_pass_valid_pct", c["first_pass_valid"] < b["first_pass_valid"]),
            ("strict_schema_compliance_pct", D(c["compliant"]) * D(b["attempts"])
             < D(b["compliant"]) * D(c["attempts"]))):
            if regressed:
                alerts.append(dict(level="WARNING", code="Compliance-Regression", target=metric))
        report["null_drift"] = []
        size = D(len(cases))
        for path in sorted(nulls["baseline"].keys() | nulls["candidate"].keys()):
            old, new = (D(nulls[v][path]) for v in VERSIONS)
            report["null_drift"].append(dict(path=path, baseline_pct=percent(old, size),
                                             candidate_pct=percent(new, size),
                                             delta_pp=percent(new - old, size)))
            if new > old and (new - old) * HUNDRED >= spike * size:
                alerts.append(dict(level="WARNING", code="Null-Spike", target=path))
        return report


def demo():
    good = dict(raw='{"status":"ok","note":"ready"}', tokens=80)
    return dict(schema=dict(type="object", required=["status", "note"], additionalProperties=False,
                            properties=dict(status=dict(type="string", enum=["ok", "hold"]),
                                            note=dict(type=["string", "null"]))),
                usd_per_million_tokens=3, cases=[
                    dict(id="A", baseline=[good], candidate=[good]),
                    dict(id="B", baseline=[good], candidate=[
                        dict(raw='{"status":"other","note":null}', tokens=60), good]),
                    dict(id="C", baseline=[good], candidate=[
                        dict(raw='{"status":', tokens=40, finish_reason="length")])])


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{POLICY}，两项 SLA 下限 {r['sla_floor_pct']}%，空值升幅阈值 {r['null_spike_pp']} 个百分点。",
             f"配对样本 {r['cases']}，每百万 Token {r['usd_per_million_tokens']} 美元。",
             "", "## 合规与重试", "",
             "|版本|首轮合规|全部尝试合规|重试 / 总 Token|重试税|额外美元|",
             "|---|---:|---:|---:|---:|---:|"]
    for v in VERSIONS:
        s = r[v]
        lines.append(f"|{v}|{s['first_pass_valid']}/{r['cases']} ({s['first_pass_valid_pct']}%)|"
                     f"{s['compliant']}/{s['attempts']} ({s['strict_schema_compliance_pct']}%)|"
                     f"{s['retry_tokens']}/{s['total_tokens']}|{s['retry_token_tax_pct']}%|{s['extra_cost_usd']}|")
    lines += ["", "## 失败明细", ""]
    for v in VERSIONS:
        for d in r[v]["details"]:
            lines.append(f"- {v} {escape(d['id'])} 第 {d['attempt']} 次，{', '.join(d['codes'])}")
    lines += ["", "## 首轮空值漂移（基线 → 候选）", ""]
    for item in r["null_drift"]:
        lines.append(f"- {escape(item['path'])}　{item['baseline_pct']}% → {item['candidate_pct']}%"
                     f"（变化 {item['delta_pp']} 个百分点）")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{escape(a['target'])}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def escape(text):
    return re.sub(r"([\\*_\x60<>\[\]&|])", r"\\\1", text)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        check_strings(data)
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
