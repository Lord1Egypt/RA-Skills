#!/usr/bin/env python3
"""工期并发延误责任天数切分。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工期并发延误责任天数切分"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，非最终审计或责任认定结论，须人工复核关键路径、排除日及计价约定。"
LABELS = {"owner_only": "发包方独有", "contractor_only": "承包方独有",
          "concurrent": "并发", "excluded": "实际排除"}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("仅接受有限的普通十进制数")
    return D(raw)


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < 0 or (key == "concurrent_share" and n > 1):
        raise ValueError(f"{key} 超出允许范围")
    return n if n else D(0)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value).toordinal()


def calculate(data):
    fields(data, "intervals exclusions daily_overhead concurrent_share")
    rate = number(data["daily_overhead"], "daily_overhead")
    share = number(data["concurrent_share"], "concurrent_share")
    rows = data["intervals"]
    exclusions = data["exclusions"]
    if not isinstance(rows, list) or not rows or not isinstance(exclusions, list):
        raise ValueError("intervals 须为非空数组，exclusions 须为数组")
    excluded = {day(item) for item in exclusions}
    parties = {"owner": set(), "contractor": set()}
    seen = set()
    alerts = []
    for row in rows:
        fields(row, "id party start end critical")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            raise ValueError("区间 ID 格式错误")
        if key in seen:
            raise ValueError("区间 ID 重复")
        seen.add(key)
        party = row["party"]
        if party not in ("owner", "contractor") or type(row["critical"]) is not bool:
            raise ValueError("party 或 critical 无效")
        start, end = day(row["start"]), day(row["end"])
        if start > end:
            alerts.append(dict(level="CRITICAL", code="REVERSED_DATES", id=key,
                               message=f"开始日 {row['start']} 晚于结束日 {row['end']}，已跳过。"))
        elif row["critical"]:
            parties[party].update(range(start, end + 1))

    owner, contractor = parties["owner"], parties["contractor"]
    removed = excluded & (owner | contractor)
    owner -= excluded
    contractor -= excluded
    groups = dict(owner_only=owner - contractor, contractor_only=contractor - owner,
                  concurrent=owner & contractor, excluded=removed)
    dates = {k: [date.fromordinal(i).isoformat() for i in sorted(days)]
             for k, days in groups.items()}
    counts = {k: len(days) for k, days in groups.items()}
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                  daily_overhead=plain(rate), concurrent_share=plain(share),
                  dates=dates, counts=counts, priced_days=None, amount=None)
    if alerts:
        return report
    # 日期序数最多七位；为比例小数、乘积及分位进位留足精度。
    with localcontext() as ctx:
        ctx.prec = max(50, len(report["daily_overhead"]) + len(report["concurrent_share"]) + 16)
        # 精度与指数范围独立，乘积和分位进位均可能越过默认指数上限。
        ctx.Emax = MAX_EMAX
        ctx.Emin = MIN_EMIN
        ctx.rounding = ROUND_HALF_UP
        days = D(counts["owner_only"]) + D(counts["concurrent"]) * share
        report["priced_days"] = plain(days)
        report["amount"] = format((days * rate).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")
    return report


def build_demo_data():
    return dict(daily_overhead="850.01", concurrent_share="0.5", exclusions=["2026-04-04"],
                intervals=[
                    dict(id="A", party="owner", start="2026-04-01", end="2026-04-04", critical=True),
                    dict(id="B", party="contractor", start="2026-04-03", end="2026-04-05", critical=True),
                    dict(id="C", party="owner", start="2026-04-08", end="2026-04-06", critical=True),
                ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"计价参数为{POLICY}。日管理费 {r['daily_overhead']} 元，"
             f"并发计入比例 {r['concurrent_share']}。", "", "## 区间复核", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} 区间 `{a['id']}`　{a['message']}")
    if not r["alerts"]:
        lines.append("未发现倒序区间。")
    lines += ["", "## 有效关键区间切分", "", "|类别|天数|日期|", "|---|---:|---|"]
    for k, label in LABELS.items():
        lines.append(f"|{label}|{r['counts'][k]}|{'、'.join(r['dates'][k]) or '无'}|")
    lines += ["", "## 计价", ""]
    if r["amount"] is None:
        lines.append("存在倒序区间，明细仅供核对，暂停计价。")
    else:
        lines.append(f"发包方独有 {r['counts']['owner_only']} 天 + 并发 {r['counts']['concurrent']} 天"
                     f" × {r['concurrent_share']} = {r['priced_days']} 天，合计 {r['amount']} 元。")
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
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
