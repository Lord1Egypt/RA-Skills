#!/usr/bin/env python3
"""工龄跨档年假应计核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工龄跨档年假应计核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论。"
ZERO = D(0)
ONE = D(1)


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    if len(raw) > 64 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("须使用有限十进制数")
    return D(raw)


def number(value, key, integral=True):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为数值")
    n = token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n > D("999999999999999999"):
        raise ValueError(f"{key} 超出非负数值范围")
    if integral and n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    if n.as_tuple().exponent < -18:
        raise ValueError(f"{key} 最多支持 18 位小数")
    return n or ZERO


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(numerator, denominator):
    return plain((numerator / denominator).quantize(D("0.01"), rounding=ROUND_HALF_UP))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def ordinal(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return D(date.fromisoformat(value).toordinal())


def interval(row):
    start, end = ordinal(row["start"]), ordinal(row["end"])
    if start > end:
        raise ValueError("起日不能晚于止日")
    return start, end


def iso(day):
    return date.fromordinal(int(day)).isoformat()


def read_tiers(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise ValueError("tiers 须含 1 至 500 档")
    seen = set()
    tiers = []
    for row in rows:
        fields(row, "id min_days max_days annual_grant")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", key):
            raise ValueError("档位 ID 格式无效")
        if key in seen:
            raise ValueError("档位 ID 重复")
        seen.add(key)
        low = number(row["min_days"], "min_days")
        high = None if row["max_days"] is None else number(row["max_days"], "max_days")
        if high is not None and high <= low:
            raise ValueError("档位上限须大于下限")
        grant = number(row["annual_grant"], "annual_grant", integral=False)
        tiers.append((low, key, high, grant))
    return sorted(tiers)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "year start end tiers exclusions")
    year = number(data["year"], "year")
    if not ONE <= year <= D(9999):
        raise ValueError("年份须在 1 至 9999 之间")
    jan = D(date(int(year), 1, 1).toordinal())
    dec = D(date(int(year), 12, 31).toordinal())
    length = dec - jan + ONE
    origin, last = interval(data)
    start, end = max(origin, jan), min(last, dec)
    excluded = set()
    if not isinstance(data["exclusions"], list):
        raise ValueError("exclusions 须为数组")
    for item in data["exclusions"]:
        fields(item, "start end")
        a, b = interval(item)
        day = max(a, start)
        while day <= min(b, end):
            excluded.add(day)
            day += ONE

    tiers = read_tiers(data["tiers"])
    alerts = []
    rows = []
    total = covered = ZERO
    furthest = owner = None
    for low, key, high, grant in tiers:
        # 按下限排序，保留已见档中延伸最远的一档，避免漏报嵌套冲突。
        if owner is not None and (furthest is None or low < furthest):
            alerts.append(dict(level="CRITICAL", code="TIER_OVERLAP",
                               message=f"档位 {owner} 与 {key} 工龄范围重叠"))
        if owner is None or (furthest is not None and (high is None or high > furthest)):
            owner, furthest = key, high
        left = max(start, origin + low)
        right = end if high is None else min(end, origin + high - ONE)
        span = max(ZERO, right - left + ONE)
        removed = sum((ONE for day in excluded if left <= day <= right), ZERO)
        eligible = span - removed
        weighted = grant * eligible
        total += weighted
        covered += eligible
        rows.append(dict(id=key, min_days=int(low), max_days=None if high is None else int(high),
                         annual_grant=plain(grant), start=iso(left) if span else None,
                         end=iso(right) if span else None, excluded_days=int(removed),
                         eligible_days=int(eligible), accrued_days=rounded(weighted, length)))

    conflict = bool(alerts)
    available = max(ZERO, end - start + ONE) - D(len(excluded))
    if not conflict and covered < available:
        alerts.append(dict(level="WARNING", code="TIER_GAP",
                           message=f"{plain(available - covered)} 个未排除在职日未匹配档位，按零计"))
    return dict(skill_id="412_leave_service_tiers", policy=POLICY, disclaimer=NOTICE,
                year=int(year), year_days=int(length), excluded_days=len(excluded),
                eligible_days=None if conflict else int(covered),
                accrued_days=None if conflict else rounded(total, length),
                tiers=rows, alerts=alerts)


def build_demo_data():
    return dict(year=2024, start="2023-07-01", end="2024-12-31",
                tiers=[dict(id="A", min_days=0, max_days=365, annual_grant=5),
                       dict(id="B", min_days=365, max_days=730, annual_grant=10),
                       dict(id="C", min_days=540, max_days=None, annual_grant=12)],
                exclusions=[dict(start="2024-02-28", end="2024-02-29")])


def markdown_text(text):
    # 档位 ID 的下划线在表格和冲突提示中都可能被解析为强调标记。
    return text.replace("_", r"\_")


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"档位及核算口径均为{r['policy']}。{r['disclaimer']}",
             "", f"{r['year']} 年共 {r['year_days']} 天，在职期内排除 {r['excluded_days']} 天。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {markdown_text(a['message'])}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 分档试算（天）", "",
              "|档位|工龄下限（含）|上限（不含）|年额度|起日|止日|排除|有效|应计|",
              "|---|---:|---:|---:|---|---|---:|---:|---:|"]
    for row in r["tiers"]:
        cells = (markdown_text(str(v)) if v is not None else "—" for v in row.values())
        lines.append("|" + "|".join(cells) + "|")
    if r["accrued_days"] is None:
        lines += ["", "档位冲突，分档仅供核对，禁止相加，暂停年度合计。"]
    else:
        lines += ["", f"有效 {r['eligible_days']} 天，年度应计 **{r['accrued_days']} 天**。"]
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
    parser.add_argument("--strict-exit", action="store_true", help="档位冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
