#!/usr/bin/env python3
"""投标提交前结构化自检。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标实质性条款（★/▲）偏离、三类信用记录与密封签章废标红线核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供投标前辅助自检，非最终审计或废标认定。请按采购文件和原始凭证复核。"
CHANNELS = {
    "enforcement": "失信被执行人",
    "tax": "重大税收违法失信主体",
    "procurement": "政府采购严重违法失信记录",
}
MARKS = {"negative": "负偏离", "met": "满足", "positive": "正偏离"}


def fields(obj, keys, optional=""):
    required = set(keys.split())
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {keys}，可选 {optional or '无'}")


def flag(value, key):
    if type(value) is not bool:
        raise ValueError(f"{key} 必须为布尔值")
    return value


def number(value, key, *, score=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,6}(?:\.[0-9]{1,4})?", raw):
        raise ValueError(f"{key} 最多六位整数、四位小数，不支持指数")
    n = D(raw)
    if n < 0 or (positive and not n) or (not score and n != n.to_integral_value()):
        raise ValueError(f"{key} 数值或精度不合要求")
    if not n:
        return D(0)
    return n if score else n.to_integral_value(rounding=ROUND_HALF_UP)


def timestamp(value, key):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError(f"{key} 须为 UTC 秒级时间")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def clauses(rows, limit, rate, alerts):
    if not isinstance(rows, list) or not rows or D(len(rows)) > D("999999"):
        raise ValueError("clauses 需含 1 至 999999 条")
    seen = set()
    negative = D(0)
    results = []
    for row in rows:
        fields(row, "id mark response", "note")
        key, mark, response = row["id"], row["mark"], row["response"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z]{1,8}-[0-9]{1,6}", key):
            raise ValueError("条款编号格式错误")
        if key in seen:
            raise ValueError(f"重复条款编号 {key}")
        seen.add(key)
        if mark not in ("★", "●", "▲") or not isinstance(response, str) or response not in MARKS:
            raise ValueError(f"{key} 标记或响应无效")
        if not isinstance(row.get("note", ""), str):
            raise ValueError("note 须为字符串")
        results.append(dict(id=key, mark=mark, response=response))
        if response == "negative":
            if mark == "▲":
                negative += D(1)
            else:
                alerts.append(issue("SUBSTANTIVE", f"{key} {mark} 实质性条款负偏离，有直接否决风险"))
    total = (negative * rate).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    if limit is not None and negative >= limit:
        alerts.append(issue("TRIANGLE_LIMIT", f"▲ 负偏离 {negative} 项，达到或超过 {limit} 项"))
    elif negative:
        alerts.append(issue("TRIANGLE_DEDUCTION", f"▲ 负偏离 {negative} 项，拟扣 {total} 分", "WARNING"))
    return dict(clauses=results, triangle_count=str(negative), deduction=format(total, "f"),
                triangle_limit=None if limit is None else str(limit), points_each=format(rate, "f"))


def issue(code, message, level="CRITICAL"):
    return dict(level=level, code=code, message=message)


def credit_checks(records, deadline, alerts):
    fields(records, " ".join(CHANNELS))
    results = {}
    for key, label in CHANNELS.items():
        row = records[key]
        fields(row, "listed checked_at valid_until")
        listed = flag(row["listed"], "listed")
        start = timestamp(row["checked_at"], "checked_at")
        end = timestamp(row["valid_until"], "valid_until")
        if start > end or start > deadline:
            raise ValueError(f"{label} 查询晚于有效期末或投标截止")
        if listed:
            alerts.append(issue(key.upper() + "_LISTED", f"{label} 命中，需核实记录"))
        if end < deadline:
            alerts.append(issue(key.upper() + "_EXPIRED", f"{label} 查询凭证在截止前失效"))
        results[key] = dict(listed=listed, checked_at=row["checked_at"],
                            valid_until=row["valid_until"], valid=end >= deadline)
    return results


def package_checks(p, deadline, alerts):
    fields(p, "required_originals originals required_copies copies sealed signed ca_match bond_received_at")
    result = {}
    for key, label in (("originals", "正本"), ("copies", "副本")):
        required = "required_" + key
        expected = number(p[required], required, positive=key == "originals")
        actual = number(p[key], key)
        result[required], result[key] = str(expected), str(actual)
        if actual != expected:
            alerts.append(issue(key.upper() + "_CONFLICT", f"{label}要求 {expected} 份，实备 {actual} 份"))
    for key, message in (("sealed", "密封不合要求"), ("signed", "签章不完整"),
                         ("ca_match", "电子 U-key 与 CA 签章不匹配")):
        result[key] = flag(p[key], key)
        if not result[key]:
            alerts.append(issue(key.upper() + "_FAIL", message))
    received = result["bond_received_at"] = p["bond_received_at"]
    if received is None:
        alerts.append(issue("BOND_MISSING", "未确认保证金到账"))
    elif timestamp(received, "bond_received_at") >= deadline:
        alerts.append(issue("BOND_LATE", "保证金未在截止时刻之前到账"))
    return result


def calculate(data):
    fields(data, "deadline clauses credit package", "triangle_limit points_each")
    deadline = timestamp(data["deadline"], "deadline")
    limit = data.get("triangle_limit", 3)
    if limit is not None:
        limit = number(limit, "triangle_limit", positive=True)
    rate = number(data.get("points_each", "1"), "points_each", score=True)
    alerts = []
    with localcontext() as ctx:
        ctx.prec = 32
        ctx.rounding = ROUND_HALF_UP
        audit = clauses(data["clauses"], limit, rate, alerts)
    credit = credit_checks(data["credit"], deadline, alerts)
    package = package_checks(data["package"], deadline, alerts)
    status = "WARNING" if alerts else "CLEAN"
    if any(a["level"] == "CRITICAL" for a in alerts):
        status = "CRITICAL"
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                deadline=data["deadline"], **audit, credit=credit, package=package, alerts=alerts)


def build_demo_data():
    credit = {key: dict(listed=key == "tax", checked_at="2026-04-01T08:00:00Z",
                        valid_until="2026-04-30T08:00:00Z") for key in CHANNELS}
    credit["procurement"]["valid_until"] = "2026-04-09T08:00:00Z"
    return dict(deadline="2026-04-10T08:00:00Z", credit=credit,
                clauses=[dict(id="A-1", mark="★", response="negative"),
                         dict(id="A-2", mark="●", response="met"),
                         dict(id="B-1", mark="▲", response="negative")],
                package=dict(required_originals=1, originals=1, required_copies=2, copies=1,
                             sealed=True, signed=True, ca_match=False,
                             bond_received_at="2026-04-10T07:59:59Z"))


def render_markdown(r):
    limit = r["triangle_limit"]
    rule = "不设否决线" if limit is None else f"满 {limit} 项触发否决风险"
    lines = [f"# {TITLE}", "", f"**{r['status']}**　投标截止 {r['deadline']}",
             "", f"全部规则及参数均为{POLICY}。{NOTICE}", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未触发预警。")
    lines += ["", "## 条款核验", "",
              f"▲ 负偏离 {r['triangle_count']} 项，每项 {r['points_each']} 分，"
              f"累计拟扣 {r['deduction']} 分，{rule}。", "",
              "|编号|标记|响应|", "|---|---|---|"]
    lines.extend(f"|{c['id']}|{c['mark']}|{MARKS[c['response']]}|" for c in r["clauses"])
    lines += ["", "## 信用查询", "", "|渠道|命中|查询时间|有效期末|截止时有效|",
              "|---|---|---|---|---|"]
    for key, c in r["credit"].items():
        lines.append(f"|{CHANNELS[key]}|{'是' if c['listed'] else '否'}|{c['checked_at']}|"
                     f"{c['valid_until']}|{'是' if c['valid'] else '否'}|")
    p = r["package"]
    lines += ["", "## 封装与保证金", "",
              f"- 实备 / 要求（份）　正本 {p['originals']} / {p['required_originals']}，"
              f"副本 {p['copies']} / {p['required_copies']}"]
    for key, label in (("sealed", "密封"), ("signed", "签章"), ("ca_match", "U-key 与 CA 匹配")):
        lines.append(f"- {label}　{'通过' if p[key] else '未通过'}")
    lines.append(f"- 保证金到账　{p['bond_received_at'] or '未确认'}")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_number(token):
    if not re.fullmatch(r"-?[0-9]{1,6}(?:\.[0-9]{1,4})?", token):
        raise ValueError("不支持非有限数、指数或超长数值")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=parse_number,
            parse_float=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError):
        print("[ERROR] 无法读取 UTF-8 文件或 JSON 嵌套过深", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
