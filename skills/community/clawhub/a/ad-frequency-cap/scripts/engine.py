#!/usr/bin/env python3
"""广告滚动频控库存回放。"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict, deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "广告滚动频控库存回放"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助回放，机会估值不代表实际损失，结果不构成最终审计结论。"
ZERO = D("0")
THOUSAND = D("1000")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError("仅支持普通十进制数，整数部分最多30位，小数部分最多18位")
    return D(raw)


def number(value, key, *, integral=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -18:
            raise ValueError(f"{key} 数值超限")
        n = value
    else:
        n = token(str(value))
    if key != "window_seconds" and n < ZERO:
        raise ValueError(f"{key} 不得为负")
    if integral and n != n.to_integral_value():
        raise ValueError(f"{key} 必须是整数")
    return n or ZERO


def plain(n):
    return format(n.normalize(), "f")


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=token,
                      parse_float=token, parse_constant=token, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须且只能包含 {names}")


def parse_events(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("events 必须是非空数组")
    events = []
    previous = ZERO
    for index, row in enumerate(rows, 1):
        fields(row, "audience_id timestamp sequence cpm")
        audience = row["audience_id"]
        if not isinstance(audience, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", audience):
            raise ValueError(f"第{index}条 audience_id 无效")
        t = number(row["timestamp"], "timestamp")
        if t < previous:
            raise ValueError(f"第{index}条 timestamp 倒序")
        previous = t
        seq = number(row["sequence"], "sequence", integral=True)
        events.append((t, seq, audience, number(row["cpm"], "cpm")))
    return events


def calculate(data):
    with localcontext() as ctx:
        # 30 位整数、18 位小数，另留累计及千次换算精度。
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return replay(data)


def replay(data):
    fields(data, "window_seconds cap events")
    window = number(data["window_seconds"], "window_seconds")
    cap = number(data["cap"], "cap", integral=True)
    if cap == ZERO:
        raise ValueError("cap 必须为正整数")
    events = parse_events(data["events"])
    counts = Counter(event[1] for event in events)
    alerts = []
    details = []
    report = dict(skill_id="456_ad_frequency_cap", policy=POLICY, disclaimer=NOTICE,
                  window_seconds=plain(window), cap=int(cap), input_count=len(events),
                  status="COMPLETE", alerts=alerts, summary=None, decisions=details)
    if window <= ZERO:
        alerts.append(dict(level="CRITICAL", code="NONPOSITIVE_WINDOW",
                           message="窗口秒数必须为正，停止回放。"))
    for seq, count in counts.items():
        if count > 1:
            alerts.append(dict(level="CRITICAL", code="DUPLICATE_SEQUENCE",
                               message=f"序号 {plain(seq)} 重复，隔离该序号全部 {count} 条记录。"))
    if window <= ZERO:
        report["status"] = "BLOCKED"
        return report
    if alerts:
        report["status"] = "PARTIAL"

    active = defaultdict(deque)
    total = accepted = suppressed = ZERO
    for t, seq, audience, cpm in sorted(events, key=lambda event: event[:2]):
        if counts[seq] > 1:
            continue
        queue = active[audience]
        boundary = t - window
        while queue and queue[0] <= boundary:
            queue.popleft()
        before = D(len(queue))
        value = ZERO
        if before < cap:
            queue.append(t)
            accepted += D(1)
            decision = "ACCEPTED"
        else:
            suppressed += D(1)
            decision = "SUPPRESSED"
            value = cpm / THOUSAND
            total += value
        details.append(dict(timestamp=plain(t), sequence=int(seq), audience_id=audience,
                            cpm=plain(cpm), active_before=int(before), decision=decision,
                            suppressed_value=money(value)))
    report["summary"] = dict(accepted=int(accepted), suppressed=int(suppressed),
                             excluded=len(events) - len(details), suppressed_value=money(total))
    if suppressed:
        alerts.append(dict(level="WARNING", code="CAP_REACHED",
                           message=f"达到频次上限，抑制 {plain(suppressed)} 次机会。"))
    return report


def build_demo_data():
    return dict(window_seconds=60, cap=1, events=[
        dict(timestamp=t, sequence=s, audience_id=a, cpm=p)
        for t, s, a, p in [(0, 2, "A", "25.50"), (0, 1, "A", 20),
                           (15, 3, "B", 12), (60, 4, "A", 18),
                           (62, 5, "A", 10), (63, 5, "B", 20)]
    ])


def render_markdown(r):
    status = {"COMPLETE": "完整回放", "PARTIAL": "部分回放", "BLOCKED": "已停止"}
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"窗口 {r['window_seconds']} 秒，每人上限 {r['cap']} 次（{r['policy']}）。",
             f"输入 {r['input_count']} 条，状态为{status[r['status']]}。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    s = r["summary"]
    if s is not None:
        lines += ["", "## 回放结果", "",
                  f"接纳 {s['accepted']} 次，抑制 {s['suppressed']} 次，隔离 {s['excluded']} 条。"
                  f"抑制机会估值 {s['suppressed_value']} 元（先汇总再舍入）。", "",
                  "|秒|序号|匿名受众|千次价（元）|判定前有效次数|结果|抑制估值（元）|",
                  "|---:|---:|---|---:|---:|---|---:|"]
        for row in r["decisions"]:
            result = "接纳" if row["decision"] == "ACCEPTED" else "抑制"
            lines.append(f"|{row['timestamp']}|{row['sequence']}|\x60{row['audience_id']}\x60|"
                         f"{row['cpm']}|{row['active_before']}|{result}|{row['suppressed_value']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_json(args.input))
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
