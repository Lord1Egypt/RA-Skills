#!/usr/bin/env python3
"""单工作线程批量轮询等待时间模拟。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "批量轮询等待时间模拟"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助模拟，须经人工复核，不构成最终审计结论。"
ZERO = Decimal("0")
STEP = Decimal("0.01")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise ValueError("数值类型无效")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制精度无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,18})?", token):
        raise ValueError("须用普通十进制，整数部分最多 40 位，小数最多 18 位")
    result = Decimal(token)
    if result < ZERO:
        raise ValueError("数值不得为负")
    return result or ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(source):
    return json.loads(source, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def validate(data):
    fields(data, "arrivals batch_cap timeout processing_duration")
    cap = number(data["batch_cap"])
    if not cap or cap != cap.to_integral_value():
        raise ValueError("batch_cap 须为正整数")
    timeout = number(data["timeout"])
    duration = number(data["processing_duration"])
    rows = data["arrivals"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("arrivals 须为非空数组")
    seen = set()
    items = []
    alerts = []
    for index, row in enumerate(rows, 1):
        fields(row, "id time")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
            raise ValueError(f"第 {index} 项 id 格式无效")
        if key in seen:
            raise ValueError(f"第 {index} 项 id 重复")
        seen.add(key)
        arrival = number(row["time"])
        if items and arrival < items[-1][0]:
            alerts.append(dict(level="CRITICAL", code="UNORDERED_ARRIVALS", position=index,
                               message=f"第 {index} 项早于前项，已按到达时间稳定排序模拟。"))
        items.append((arrival, key))
    if alerts:
        items.sort(key=lambda item: item[0])
    return items, int(cap), timeout, duration, alerts


def rounded(value):
    return format(value.quantize(STEP, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # 40 位整数 + 18 位小数，时钟及累计等待最多各增加约 20 位。
        ctx.prec = 104
        ctx.rounding = ROUND_HALF_UP
        items, cap, timeout, duration, alerts = validate(data)
        batches = []
        ready = total = ZERO
        start = 0
        while start < len(items):
            opened = max(ready, items[start][0])
            deadline = opened + timeout
            end = start
            while end < len(items) and end - start < cap and items[end][0] <= deadline:
                end += 1
            full = end - start == cap
            dispatch = max(opened, items[end - 1][0]) if full else deadline
            ready = dispatch + duration
            members = []
            subtotal = ZERO
            for arrival, key in items[start:end]:
                wait = dispatch - arrival
                subtotal += wait
                members.append(dict(id=key, time=format(arrival, "f"), wait=rounded(wait)))
            total += subtotal
            batches.append(dict(open=rounded(opened), dispatch=rounded(dispatch),
                                finish=rounded(ready), reason="FULL" if full else "TIMEOUT",
                                items=members, batch_wait=rounded(subtotal)))
            start = end
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, batch_cap=cap,
                    timeout=format(timeout, "f"), processing_duration=format(duration, "f"),
                    alerts=alerts, batches=batches, total_wait=rounded(total))


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数（{POLICY}）",
             f"- 批量上限 {report['batch_cap']}，超时 {report['timeout']} 秒，"
             f"每批处理 {report['processing_duration']} 秒。",
             f"- 总等待时间 **{report['total_wait']} 秒**。", "", "## 顺序检查", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not report["alerts"]:
        lines.append("到达顺序正常。")
    lines += ["", "## 批次明细（秒）", "",
              "|批次|开启|派发|完成|原因|任务（到达 / 等待）|合计等待|",
              "|---:|---:|---:|---:|---|---|---:|"]
    for index, batch in enumerate(report["batches"], 1):
        reason = "满批" if batch["reason"] == "FULL" else "超时"
        members = "、".join(f"`{m['id']}`（{m['time']} / {m['wait']}）" for m in batch["items"])
        lines.append(f"|{index}|{batch['open']}|{batch['dispatch']}|{batch['finish']}|"
                     f"{reason}|{members}|{batch['batch_wait']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(batch_cap=2, timeout=3, processing_duration=4,
                arrivals=[dict(id=key, time=t) for key, t in
                          zip("ABCDE", (0, 3, 6, 5, 12))])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="到达逆序时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
