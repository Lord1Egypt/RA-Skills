#!/usr/bin/env python3
"""专利期限补偿重叠日核算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "专利期限补偿重叠日核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，须人工复核，不构成最终审计或法律结论。"
ZERO, ONE = D(0), D(1)


def numeric(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数字")
    return D(token)


def cap_value(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("cap_days 类型无效")
    n = numeric(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO or n != n.to_integral_value():
        raise ValueError("cap_days 必须为非负整天数")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=numeric, parse_float=numeric,
                      parse_constant=numeric, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def label(s):
    if (not isinstance(s, str) or not s or s != s.strip()
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in s)):
        raise ValueError("标识或类别为空、有首尾空白或含非法字符")
    return s


def ordinal(s):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", label(s)):
        raise ValueError("日期须为 YYYY-MM-DD")
    return D(date.fromisoformat(s).toordinal())


def iso(day):
    return date.fromordinal(int(day)).isoformat()


def whole(n):
    return int(n.quantize(ONE, rounding=ROUND_HALF_UP))


def merge(spans):
    result = []
    for start, end in sorted(spans):
        if result and start <= result[-1][1] + ONE:
            left, right = result[-1]
            result[-1] = (left, max(right, end))
        else:
            result.append((start, end))
    return result


def intersection(left, right):
    # 两侧均已合并，较早结束的区间可直接移出。
    a, b = iter(left), iter(right)
    x, y = next(a, None), next(b, None)
    while x and y:
        lo, hi = max(x[0], y[0]), min(x[1], y[1])
        if lo <= hi:
            yield lo, hi
        if x[1] <= y[1]:
            x = next(a, None)
        else:
            y = next(b, None)


def days(spans):
    return sum((end - start + ONE for start, end in spans), ZERO)


def ranges(spans):
    return [dict(start=iso(a), end=iso(b)) for a, b in spans]


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "base_expiry cap_days eligible_delays applicant_delays")
        base = ordinal(data["base_expiry"])
        cap = cap_value(data["cap_days"])
        # 上限以定点字符串展示，无需将任意长的上限转换为机器整数。
        alerts = []
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                      base_expiry=iso(base), cap_days=format(cap.to_integral_value(), "f"),
                      alerts=alerts, result=None)
        groups, applicant, seen = {}, [], set()
        for source in ("eligible_delays", "applicant_delays"):
            rows = data[source]
            if not isinstance(rows, list):
                raise ValueError(f"{source} 必须为数组")
            eligible = source == "eligible_delays"
            for row in rows:
                fields(row, "id category start end" if eligible else "id start end")
                key = label(row["id"])
                if key in seen:
                    raise ValueError("区间 id 重复")
                seen.add(key)
                target = groups.setdefault(label(row["category"]), []) if eligible else applicant
                start, end = ordinal(row["start"]), ordinal(row["end"])
                if start > end:
                    alerts.append(dict(level="CRITICAL", code="REVERSED_INTERVAL",
                                       source=source, id=key, message="起日晚于止日，暂停核算"))
                else:
                    target.append((start, end))
        if alerts:
            return report

        merged = {k: merge(groups[k]) for k in sorted(groups)}
        union = merge(span for spans in merged.values() for span in spans)
        exclusions = merge(applicant)
        deducted = list(intersection(union, exclusions))
        gross, removed = days(union), days(deducted)
        net = gross - removed
        applied = min(net, cap)
        if base + applied > D(date.max.toordinal()):
            raise ValueError("补偿后到期日超出日期范围")
        if net > cap:
            alerts.append(dict(level="WARNING", code="CAP_APPLIED",
                               message="净天数超过拟议上限，已按上限计入"))
        report["result"] = dict(
            categories=[dict(category=k, intervals=ranges(v), days=whole(days(v)))
                        for k, v in merged.items()],
            union_intervals=ranges(union), applicant_intervals=ranges(exclusions),
            excluded_intervals=ranges(deducted), union_days=whole(gross),
            excluded_days=whole(removed), net_days=whole(net), applied_days=whole(applied),
            adjusted_expiry=iso(base + applied))
        return report


def build_demo_data():
    return dict(base_expiry="2030-12-30", cap_days="6", eligible_delays=[
        dict(id="A1", category="审查", start="2024-02-25", end="2024-02-29"),
        dict(id="A2", category="审查", start="2024-02-28", end="2024-03-02"),
        dict(id="B1", category="复核", start="2024-03-01", end="2024-03-05")],
        applicant_delays=[
        dict(id="D1", start="2024-02-29", end="2024-03-01"),
        dict(id="D2", start="2024-03-01", end="2024-03-01"),
        dict(id="D3", start="2024-03-09", end="2024-03-08")])


def md_label(value):
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", value)


def span_text(items):
    return "、".join(f"{i['start']} 至 {i['end']}" for i in items) or "无"


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"基础到期日 {report['base_expiry']}，补偿上限 {report['cap_days']} 天（{POLICY}）。",
             "", "## 复核提示", ""]
    for alert in report["alerts"]:
        ref = f" {alert['source']} / {md_label(alert['id'])}" if "id" in alert else ""
        lines.append(f"- **{alert['level']}** {alert['code']}{ref}　{alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    r = report["result"]
    if r is None:
        return "\n".join(lines + ["", "请修正倒置区间后重新核算。"])
    lines += ["", "## 分类合并（含首尾日）", "", "|类别|合并区间|天数|", "|---|---|---:|"]
    for row in r["categories"]:
        lines.append(f"|{md_label(row['category'])}|{span_text(row['intervals'])}|{row['days']}|")
    lines += ["", "## 重叠日核算", "",
              f"- 跨类并集 {span_text(r['union_intervals'])}",
              f"- 申请人延误 {span_text(r['applicant_intervals'])}",
              f"- 实扣交集 {span_text(r['excluded_intervals'])}", "",
              f"并集 {r['union_days']} 天，扣除 {r['excluded_days']} 天，净计 {r['net_days']} 天。"
              f"实际顺延 {r['applied_days']} 天，推算到期日 **{r['adjusted_expiry']}**。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true", help="运行脱敏示例")
    src.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
