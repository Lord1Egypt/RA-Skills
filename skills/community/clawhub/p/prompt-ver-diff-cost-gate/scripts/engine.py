#!/usr/bin/env python3
"""离线审查提示词版本、变量隔离与输入成本。"""

import argparse
import difflib
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "大模型提示词模板版本差异、变量注入防转义安全与 Token 成本回归 CI 门禁器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为静态审查辅助工具，不构成最终审计。隔离标签不能替代运行时转义，Token 数由调用方提供。"
NAME = r"[A-Za-z_][A-Za-z_0-9]*"
TAG = r"[A-Za-z_][A-Za-z_0-9.-]*"
DEFAULTS = {"max_growth_pct": "10", "max_monthly_delta": "100"}

# Opening and closing quotes follow the same escape and apostrophe rules.
QUOTES = re.compile(r"""\\[\\'"]|(?<=[A-Za-z])'(?=[A-Za-z])|(?P<quote>["'])""")
TOKENS = re.compile(
    QUOTES.pattern + r"|\x60[^\x60]*\x60|(?P<comment><!--)|(?P<orphan>-->)|"
    rf"(?P<tag></?{TAG} */?>)|(?P<broken>(?:</|(?<!\w)<){TAG}(?= *$| *[<{{]))|"
    rf"(?P<double>{{{{ *{NAME} *}}}})|(?P<single>{{ *{NAME} *}})|"
    rf"(?P<bad>{{{{|{{ *{NAME} *(?=$|[<{{]))"
)


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {', '.join(optional) or '无'}")


def number(value, key="JSON", count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 仅支持普通十进制，整数最多24位，小数最多12位")
    n = D(raw)
    if n < 0 or (count and (not n or n != n.to_integral_value())):
        raise ValueError(f"{key} 须为正整数" if count else f"{key} 不得为负")
    return n if n else D(0)


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def checked(text):
    if not isinstance(text, str) or any(
            ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
            or 0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise ValueError("字符串类型无效或含控制字符、非法码点")
    return text


def validate(data):
    fields(data, "baseline candidate variables monthly_requests price_per_million", ["policy"])
    for side in ("baseline", "candidate"):
        item = data[side]
        fields(item, "id lines tokens")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", checked(item["id"])):
            raise ValueError("版本 ID 无效")
        lines = item["lines"]
        if not isinstance(lines, list) or len(lines) > 4000:
            raise ValueError("lines 须为最多4000行的数组")
        if sum(len(checked(line)) for line in lines) > 200000 or not any(s.strip() for s in lines):
            raise ValueError("模板为空或超过20万字符")
    if data["baseline"]["id"] == data["candidate"]["id"]:
        raise ValueError("版本 ID 重复")
    if not isinstance(data["variables"], list):
        raise ValueError("variables 须为数组")
    contract = {}
    for row in data["variables"]:
        fields(row, "name required untrusted", ["wrapper"])
        name = checked(row["name"])
        if not re.fullmatch(NAME, name) or name in contract:
            raise ValueError("变量名无效或重复")
        if any(type(row[k]) is not bool for k in ("required", "untrusted")):
            raise ValueError("变量标志须为布尔值")
        if not re.fullmatch(TAG, checked(row.get("wrapper", "user_input"))):
            raise ValueError("隔离标签名无效")
        contract[name] = row
    return contract


def template_tokens(lines, issue):
    """Skip literals without letting an unmatched quote hide the rest of a line."""
    comment = None
    for line_no, line in enumerate(lines, 1):
        pos = 0
        while pos < len(line):
            if comment is not None:
                end = line.find("-->", pos)
                body = line[pos:] if end < 0 else line[pos:end]
                if "--" in body or (end >= 0 and body.endswith("-")):
                    issue("MALFORMED", line_no, "注释内部含双连字符或结束符前多出连字符")
                if end < 0:
                    break
                pos = end + 3
                comment = None
                continue
            match = TOKENS.search(line, pos)
            if match is None:
                break
            pos = match.end()
            if match.lastgroup == "comment":
                comment = line_no
            elif match.lastgroup == "orphan":
                issue("MALFORMED", line_no, "注释结束符缺少起始符")
            elif match.lastgroup == "quote":
                # Each successful search consumes the whole literal. Only the
                # last unpaired delimiter of each kind can scan to end of line.
                for other in QUOTES.finditer(line, pos):
                    if other["quote"] == match["quote"]:
                        pos = other.end()
                        break
            elif match.lastgroup in ("bad", "broken"):
                issue("MALFORMED", line_no, "占位符或标签残缺")
            elif match.lastgroup in ("tag", "single", "double"):
                yield line_no, match
    if comment is not None:
        issue("MALFORMED", comment, "注释未闭合")


def scan(lines, contract, issue):
    """Match only complete tag pairs. Defer trust decisions until their close is seen."""
    stack, uses, found = [], [], set()
    active = {}
    paired = set()
    for line_no, match in template_tokens(lines, issue):
        raw = match.group()
        if match.lastgroup == "tag":
            tag = raw.strip("</> ")
            if raw.startswith("</"):
                if raw.endswith("/>") or not stack or stack[-1][0] != tag:
                    issue("TAG_MISMATCH", line_no, f"闭合标签不匹配 {tag}")
                else:
                    _, _, key = stack.pop()
                    active[tag].pop()
                    paired.add(key)
            elif not raw.endswith("/>"):
                key = (line_no, match.end())
                stack.append((tag, line_no, key))
                active.setdefault(tag, []).append(key)
        elif match.lastgroup in ("single", "double"):
            name = raw.strip("{} ")
            found.add(name)
            if name not in contract:
                issue("UNDECLARED", line_no, f"未声明变量 {name}")
            elif contract[name]["untrusted"]:
                wrapper = contract[name].get("wrapper", "user_input")
                enclosing = active.get(wrapper)
                uses.append((name, line_no, enclosing[-1] if enclosing else None))
    for tag, line_no, _ in stack:
        issue("UNCLOSED_TAG", line_no, f"标签未闭合 {tag}")
    for name, line_no, key in uses:
        if key not in paired:
            issue("UNISOLATED", line_no, f"不可信变量缺少完整隔离 {name}")
    for name, row in contract.items():
        if name not in found:
            issue("MISSING_REQUIRED" if row["required"] else "UNUSED_OPTIONAL",
                  None, f"未使用变量 {name}")
    return found


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 112
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    contract = validate(data)
    policy = data.get("policy", {})
    fields(policy, "", DEFAULTS)
    caps = {k: number(policy.get(k, v), k) for k, v in DEFAULTS.items()}
    base, cand = data["baseline"], data["candidate"]
    before, after = (number(v["tokens"], "tokens", True) for v in (base, cand))
    volume = number(data["monthly_requests"], "monthly_requests", True)
    price = number(data["price_per_million"], "price_per_million")
    factor = volume * price / D(1000000)
    delta = after - before
    growth = (delta * D(100) / before).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    alerts = []

    def alert(side, code, line, message):
        level = "WARNING" if side == "baseline" or code == "UNUSED_OPTIONAL" else "CRITICAL"
        alerts.append(dict(level=level, side=side, code=code, line=line, message=message))

    old = scan(base["lines"], contract, lambda *args: alert("baseline", *args))
    new = scan(cand["lines"], contract, lambda *args: alert("candidate", *args))
    if delta * D(100) > before * caps["max_growth_pct"]:
        alert("cost", "TOKEN_CAP", None, "Token 增幅超过拟议上限")
    if delta * factor > caps["max_monthly_delta"]:
        alert("cost", "BUDGET_CAP", None, "月增费用超过拟议上限")
    diff = list(difflib.unified_diff(base["lines"], cand["lines"], base["id"], cand["id"], lineterm=""))
    blocked = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(title=TITLE, disclaimer=NOTICE, policy=dict(status=POLICY, **{k: plain(v) for k, v in caps.items()}),
                baseline_id=base["id"], candidate_id=cand["id"], added=sorted(new-old), removed=sorted(old-new),
                diff=diff, alerts=alerts, verdict="BLOCK" if blocked else "PASS",
                metrics=dict(baseline_tokens=plain(before), candidate_tokens=plain(after),
                             delta_tokens=plain(delta), growth_pct=plain(growth),
                             monthly_requests=plain(volume), price_per_million=plain(price),
                             baseline_monthly=plain(before * factor), candidate_monthly=plain(after * factor),
                             monthly_delta=plain(delta * factor)))


def markdown(r):
    p, m = r["policy"], r["metrics"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## {r['baseline_id']} → {r['candidate_id']} · {r['verdict']}",
             "", f"上限（{POLICY}）为增幅 {p['max_growth_pct']}%，月增 {p['max_monthly_delta']} 元。",
             f"月请求 {m['monthly_requests']} 次，每百万输入 Token {m['price_per_million']} 元。", "",
             "|指标|基线|候选|变化|", "|---|---:|---:|---:|",
             f"|Token|{m['baseline_tokens']}|{m['candidate_tokens']}|{m['delta_tokens']}（{m['growth_pct']}%）|",
             f"|月费（元）|{m['baseline_monthly']}|{m['candidate_monthly']}|{m['monthly_delta']}|",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}（{a['side']}，行 {a['line'] or '—'}）{a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 模板差异", "", "新增变量 " + (", ".join(r["added"]) or "无"),
              "", "移除变量 " + (", ".join(r["removed"]) or "无"), ""]
    lines.extend("    " + s for s in r["diff"] or ["无行差异"])
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 键")
    return obj


def load(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique)


def demo():
    return dict(baseline=dict(id="v1", lines=["按 {style} 摘要", "<user_input>{{query}}</user_input>"], tokens=100),
                candidate=dict(id="v2", lines=["摘要 {query}", "<user_input>{{query}}</user_input>"], tokens=130),
                variables=[dict(name="style", required=True, untrusted=False),
                           dict(name="query", required=True, untrusted=True),
                           dict(name="hint", required=False, untrusted=False)],
                monthly_requests=1000000, price_per_million="5")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    src.add_argument("--demo", action="store_true")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(checked(args.input)).read_bytes()
            data = load(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["verdict"] == "BLOCK" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
