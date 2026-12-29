#!/usr/bin/env python3
"""多租户赤字轮询与带宽份额回放。"""

import argparse
import heapq
import json
import re
import string
import sys
from collections import deque
from dataclasses import dataclass
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多租户赤字轮询与带宽份额回放"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供调度回放辅助分析，不构成最终审计结论或带宽承诺。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
UNIT = D("0.0001")


def plain(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("只接受普通十进制数")
    return D(token)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=plain, parse_float=plain, parse_constant=plain,
                      object_pairs_hook=unique)


def count(value, label, minimum=ONE):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{label} 必须为整数")
    n = plain(value) if isinstance(value, str) else D(value)
    if (not n.is_finite() or n < minimum or n.adjusted() >= 30
            or n != n.to_integral_value()):
        raise ValueError(f"{label} 须为至少 {minimum} 的整数，最多 30 位")
    return n.quantize(ONE, rounding=ROUND_HALF_UP) if n else ZERO


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填项为 " + ", ".join(sorted(required)))


@dataclass
class Queue:
    quantum: D
    packets: deque
    deficit: D = ZERO
    last_round: D = ZERO
    served: D = ZERO

    def next_round(self):
        # 每次访问后队首严格大于余额。用整数上取整跳过只能累计额度的轮次。
        missing = self.packets[0] - self.deficit
        return self.last_round + ONE + (missing - ONE) // self.quantum

    def accrue(self, current):
        self.deficit += (current - self.last_round) * self.quantum
        self.last_round = current


def validate(data):
    fields(data, {"queues", "round_limit"}, {"max_backlog_bytes"})
    limit = count(data["round_limit"], "round_limit", ZERO)
    cap = count(data["max_backlog_bytes"], "max_backlog_bytes", ZERO) if (
        "max_backlog_bytes" in data) else None
    if not isinstance(data["queues"], list) or not data["queues"]:
        raise ValueError("queues 必须是非空数组")
    queues = {}
    for row in data["queues"]:
        fields(row, {"id", "quantum", "packets"})
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                       or 0xd800 <= ord(c) <= 0xdfff for c in key)):
            raise ValueError("队列 ID 无效")
        if key in queues:
            raise ValueError("队列 ID 重复")
        if not isinstance(row["packets"], list):
            raise ValueError("packets 必须是数组")
        queues[key] = Queue(count(row["quantum"], "quantum"),
                            deque(count(p, "packets[]") for p in row["packets"]))
    return limit, cap, queues


def replay(queues, limit):
    pending = [(q.next_round(), key) for key, q in queues.items() if q.packets]
    heapq.heapify(pending)
    events = []
    current = ZERO
    while pending and pending[0][0] <= limit:
        current, key = heapq.heappop(pending)
        q = queues[key]
        q.accrue(current)
        sent = []
        while q.packets and q.packets[0] <= q.deficit:
            size = q.packets.popleft()
            q.deficit -= size
            q.served += size
            sent.append(str(size))
        if q.packets:
            heapq.heappush(pending, (q.next_round(), key))
        else:
            q.deficit = ZERO
        events.append(dict(round=str(current), id=key, packets=sent, deficit=str(q.deficit)))
    for _, key in pending:
        queues[key].accrue(limit)
    return events, limit if pending else current


def percent(numerator, denominator):
    value = (HUNDRED * numerator / denominator).quantize(UNIT, rounding=ROUND_HALF_UP)
    return format(value if value else ZERO, "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 112
        ctx.rounding = ROUND_HALF_UP
        limit, cap, queues = validate(data)
        events, rounds = replay(queues, limit)
        total = sum((q.served for q in queues.values()), ZERO)
        weight = sum((q.quantum for q in queues.values()), ZERO)
        backlog = ZERO
        rows = []
        for key in sorted(queues):
            q = queues[key]
            remaining = sum(q.packets, ZERO)
            backlog += remaining
            actual = target = gap = None
            if total:
                actual = percent(q.served, total)
                target = percent(q.quantum, weight)
                gap = percent(q.served * weight - q.quantum * total, total * weight)
            rows.append(dict(id=key, quantum=str(q.quantum), served_bytes=str(q.served),
                             deficit=str(q.deficit), backlog_bytes=str(remaining),
                             backlog=list(map(str, q.packets)), served_pct=actual,
                             quantum_pct=target, gap_pp=gap))
        alerts = []
        if cap is not None and backlog > cap:
            alerts.append(dict(level="CRITICAL", code="BACKLOG_LIMIT",
                               message="总积压超过拟议上限。"))
        elif backlog:
            alerts.append(dict(level="WARNING", code="BACKLOG", message="截止时仍有待发包。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, round_limit=str(limit),
                    max_backlog_bytes=str(cap) if cap is not None else None,
                    rounds=str(rounds), served_bytes=str(total), backlog_bytes=str(backlog),
                    queues=rows, events=events, alerts=alerts)


def build_demo_data():
    return dict(round_limit=2, max_backlog_bytes=600, queues=[
        dict(id="B", quantum=500, packets=[800, 900, 100]),
        dict(id="A", quantum=1000, packets=[600, 400, 700])])


def escape(key):
    return "".join("\\" + c if c in string.punctuation else c for c in key)


def render_markdown(r):
    cap = r["max_backlog_bytes"]
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"参数为{r['policy']}。总积压上限（字节）为 {cap if cap is not None else '未设置'}。",
             f"已运行 {r['rounds']} 轮，轮限 {r['round_limit']}，"
             f"发送 {r['served_bytes']} 字节，积压 {r['backlog_bytes']} 字节。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 截止份额与积压", ""]
    if r["served_bytes"] == "0":
        lines += ["未发送字节，跳过份额比较。", ""]
    lines += ["|队列|每轮额度|已发字节|余额|积压字节|待发包（FIFO）|实发 %|额度 %|偏差（百分点）|",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    for q in r["queues"]:
        lines.append(f"|{escape(q['id'])}|{q['quantum']}|{q['served_bytes']}|{q['deficit']}|"
                     f"{q['backlog_bytes']}|{', '.join(q['backlog']) or '—'}|"
                     f"{q['served_pct'] or '—'}|{q['quantum_pct'] or '—'}|{q['gap_pp'] or '—'}|")
    lines += ["", "## 发送回放", "", "|轮次|队列|包大小（字节）|发送后余额|", "|---:|---|---|---:|"]
    for e in r["events"]:
        lines.append(f"|{e['round']}|{escape(e['id'])}|{', '.join(e['packets'])}|{e['deficit']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
