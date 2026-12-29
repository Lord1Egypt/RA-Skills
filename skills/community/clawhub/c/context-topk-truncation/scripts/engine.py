#!/usr/bin/env python3
"""大模型上下文截断与证据保留。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "大模型上下文截断与证据保留"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助工具，位置与丢失仅为暴露指标，不预测回答质量，不构成最终审计结论，须专业复核。"
ZERO = D(0)
ONE = D(1)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def plain_number(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须使用普通十进制数，整数部分最多 24 位，小数部分最多 12 位")
    return D(raw)


def parse_json(raw):
    return json.loads(raw, parse_int=plain_number, parse_float=plain_number,
                      parse_constant=plain_number, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为数字或数字字符串")
    if isinstance(value, D):
        # JSON 原始词法已校验。极小小数的 str 表示可能自动转为指数。
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数字无效")
        value = format(value, "f")
    n = plain_number(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不能为负")
    return n if n else ZERO


def count(obj, key, minimum=ZERO):
    n = number(obj[key], key)
    if n < minimum or n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 须为至少 {minimum} 的整数")
    return n.quantize(ONE, rounding=ROUND_HALF_UP)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def ranked(data):
    passages = data["passages"]
    if not isinstance(passages, list) or not passages:
        raise ValueError("passages 须为非空数组")
    seen = set()
    rows = []
    for item in passages:
        fields(item, "id score tokens", "required")
        ident = item["id"]
        if (not isinstance(ident, str) or not ident or ident.strip() != ident
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in ident)):
            raise ValueError("证据 ID 为空、含首尾空白或非法字符")
        if ident in seen:
            raise ValueError("证据 ID 重复")
        seen.add(ident)
        required = item.get("required", False)
        if type(required) is not bool:
            raise ValueError("required 须为布尔值")
        rows.append(dict(id=ident, score=number(item["score"], "score"),
                         tokens=count(item, "tokens", ONE), required=required))
    if data["tie_break"] == "id":
        rows.sort(key=lambda row: row["id"])
    rows.sort(key=lambda row: row["score"], reverse=True)
    return rows


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return assemble(data)


def assemble(data):
    fields(data, "window_tokens instruction_tokens history_tokens output_tokens "
           "top_k tie_break truncation middle_start middle_end passages")
    if data["tie_break"] not in ("input", "id") or data["truncation"] not in ("prefix", "skip"):
        raise ValueError("tie_break 或 truncation 无效")
    low, high = (number(data[k], k) for k in ("middle_start", "middle_end"))
    if not low < high <= ONE:
        raise ValueError("中段须满足 0 ≤ middle_start < middle_end ≤ 1")
    k = count(data, "top_k", ONE)
    window = count(data, "window_tokens", ONE)
    instructions, history, output = (count(data, key) for key in
                                     ("instruction_tokens", "history_tokens", "output_tokens"))
    prefix = instructions + history
    reserved = prefix + output
    budget = max(ZERO, window - reserved)
    remaining = budget
    rows = ranked(data)
    alerts, dropped, middle = [], [], []

    def alert(level, code, message, ident=None):
        alerts.append(dict(level=level, code=code, message=message, id=ident))

    if reserved > window:
        alert("CRITICAL", "RESERVE_OVERFLOW", "预留超过窗口，停止装配")
    rank = ZERO
    for row in rows:
        rank += ONE
        size = row["tokens"]
        kept = ZERO
        if rank > k:
            reason = "TOP_K"
        elif size <= remaining:
            kept, reason = size, "FULL"
        elif remaining and data["truncation"] == "prefix":
            kept, reason = remaining, "PREFIX"
        else:
            reason = "BUDGET"
        start = prefix + (budget - remaining)
        remaining -= kept
        row.update(rank=rank, reason=reason, kept_tokens=kept,
                   start=start if kept else None, end=start + kept if kept else None)
        row["score"] = format(row["score"].normalize(), "f")
        if not kept:
            dropped.append(row["id"])
        if kept < size:
            if row["required"]:
                alert("CRITICAL", "REQUIRED_LOSS", "必保证据未完整保留", row["id"])
            elif kept:
                alert("WARNING", "TRUNCATED", "仅保留前缀", row["id"])
            else:
                alert("WARNING", "DROPPED", "证据未装入", row["id"])

    used = budget - remaining
    length = prefix + used
    left, right = low * length, high * length
    for row in rows:
        if row["kept_tokens"] and row["start"] < right and row["end"] > left:
            middle.append(dict(id=row["id"], start=row["start"], end=row["end"]))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                rules=dict(top_k=k, tie_break=data["tie_break"], truncation=data["truncation"],
                           middle_start=format(low.normalize(), "f"), middle_end=format(high.normalize(), "f")),
                budget=dict(window_tokens=window, instruction_tokens=instructions, history_tokens=history,
                            output_tokens=output, reserved_tokens=reserved, available_tokens=budget,
                            used_tokens=used, remaining_tokens=remaining, input_tokens=length),
                passages=rows, dropped_ids=dropped, middle_positions=middle, alerts=alerts)


def escape(value):
    # Underscores are word characters in Python but can delimit Markdown emphasis.
    return re.sub(r"_|[^\w ]", lambda m: f"&#{ord(m[0])};", value)


def render_markdown(report):
    b, rules = report["budget"], report["rules"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部规则及阈值均为{POLICY}。",
             "Top-{top_k}，同分 {tie_break}，截断 {truncation}，中段 [{middle_start}, {middle_end})。".format(**rules),
             "", "## 窗口预算（token）", "",
             "窗口 {window_tokens}，指令 {instruction_tokens}，历史 {history_tokens}，输出 {output_tokens}，"
             "合计预留 {reserved_tokens}。".format(**b),
             "证据可用 {available_tokens}，装入 {used_tokens}，剩余 {remaining_tokens}，输入总长 {input_tokens}。".format(**b),
             "", "## 证据明细（从零起，右端不含）", "",
             "|名次|ID|得分|必保|原长|保留|位置|结果|", "|---:|---|---:|---|---:|---:|---|---|"]
    for row in report["passages"]:
        pos = "[{start}, {end})".format(**row) if row["kept_tokens"] else "—"
        lines.append(f"|{row['rank']}|{escape(row['id'])}|{row['score']}|{'是' if row['required'] else '否'}|"
                     f"{row['tokens']}|{row['kept_tokens']}|{pos}|{row['reason']}|")
    lines += ["", "## 暴露指标", "",
              "丢弃 ID：" + ("、".join(map(escape, report["dropped_ids"])) or "无"), "",
              "中段相交证据：" + ("、".join(f"{escape(p['id'])} [{p['start']}, {p['end']})"
                                    for p in report["middle_positions"]) or "无"), "", "## 告警", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {escape(a['id'] or '')} {a['message']}")
    if not report["alerts"]:
        lines.append("无告警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(window_tokens=4096, instruction_tokens=256, history_tokens=768, output_tokens=1024,
                top_k=3, tie_break="id", truncation="prefix", middle_start="0.3", middle_end="0.7",
                passages=[dict(id="B", score="0.95", tokens=800), dict(id="A", score="0.95", tokens=900),
                          dict(id="C", score="0.91", tokens=600, required=True),
                          dict(id="D", score="0.80", tokens=300)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="本地 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=int)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
