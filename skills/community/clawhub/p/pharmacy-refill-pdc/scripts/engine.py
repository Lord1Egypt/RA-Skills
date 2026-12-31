"""处方续配覆盖天数核算，按闭区间核对供药与缺口。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "处方续配覆盖天数核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不代表实际服药情况，不构成最终审核结论或医疗建议。"
ZERO, ONE = D("0"), D("1")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制数，整数部分最多24位，小数部分最多12位")
    return D(raw)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{field} 必须为数值")
    n = value if isinstance(value, D) else token(str(value))
    if not n.is_finite() or n < ZERO or n.adjusted() >= 24 or n.as_tuple().exponent < -12:
        raise ValueError(f"{field} 超出非负十进制范围")
    return n if n else ZERO


def day(value, field):
    n = number(value, field)
    if n != n.to_integral_value():
        raise ValueError(f"{field} 必须为整数")
    return n.quantize(ONE, rounding=ROUND_HALF_UP)


def identifier(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-龥-]{1,64}", value):
        raise ValueError(f"{field} 必须为1至64位脱敏标识")
    return value


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def schedule(fills):
    seen, available, rows = set(), {}, []
    previous = ZERO
    for fill in fills:
        fields(fill, "id therapy fill_day days_supply")
        key = identifier(fill["id"], "id")
        therapy = identifier(fill["therapy"], "therapy")
        date = day(fill["fill_day"], "fill_day")
        supply = day(fill["days_supply"], "days_supply")
        if key in seen:
            raise ValueError("续配 id 重复")
        if date < previous or not supply:
            raise ValueError("fill_day 须按非降序排列，days_supply 须为正")
        seen.add(key)
        previous = date
        start = max(date, available.get(therapy, date))
        available[therapy] = start + supply
        rows.append(dict(id=key, therapy=therapy, fill_day=date, days_supply=supply,
                         start=start, end=available[therapy] - ONE))
    return rows


def find_gaps(first, last, rows, excluded):
    # 缺口是观察窗内“供药区间并集与排除日”的补集。顺延后须重新排序。
    spans = [(r["start"], r["end"]) for r in rows]
    spans.extend((d, d) for d in excluded)
    cursor = first
    for start, end in sorted(spans):
        if start > last or cursor > last:
            break
        if cursor < start:
            yield dict(start=cursor, end=start - ONE, days=start - cursor)
        cursor = max(cursor, end + ONE)
    if cursor <= last:
        yield dict(start=cursor, end=last, days=last - cursor + ONE)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "observation_start observation_end fills", "excluded_days threshold")
        first = day(data["observation_start"], "observation_start")
        last = day(data["observation_end"], "observation_end")
        if first > last:
            raise ValueError("观察期起止倒置")
        threshold = number(data.get("threshold", "0.8"), "threshold")
        if threshold > ONE:
            raise ValueError("threshold 不得大于1")
        exclusions = data.get("excluded_days", [])
        if not isinstance(exclusions, list) or not isinstance(data["fills"], list):
            raise ValueError("excluded_days 和 fills 必须为数组")
        excluded = set()
        for item in exclusions:
            date = day(item, "excluded_days")
            if not first <= date <= last or date in excluded:
                raise ValueError("排除日越界或重复")
            excluded.add(date)
        eligible = last - first + ONE - D(len(excluded))
        if not eligible:
            raise ValueError("合格观察天数为零")
        rows = schedule(data["fills"])
        gaps = list(find_gaps(first, last, rows, excluded))
        missing = sum((g["days"] for g in gaps), ZERO)
        covered = eligible - missing
        pdc = (covered / eligible).quantize(D("0.0001"), rounding=ROUND_HALF_UP)
        alerts = []
        if gaps:
            alerts.append(dict(level="WARNING", code="COVERAGE_GAP", message=f"合格日中有 {missing} 天未覆盖"))
        if covered < eligible * threshold:
            alerts.append(dict(level="CRITICAL", code="LOW_PDC", message="未舍入覆盖比例低于拟议阈值"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    observation_start=first, observation_end=last, excluded_days=sorted(excluded),
                    eligible_days=eligible, covered_days=covered, gap_days=missing,
                    pdc=pdc, threshold=format(threshold.normalize(), "f"),
                    schedule=rows, gaps=gaps, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"观察日 {r['observation_start']} 至 {r['observation_end']}，排除日 {', '.join(map(str, r['excluded_days'])) or '无'}。",
             f"覆盖 {r['covered_days']} / {r['eligible_days']} 天，PDC **{r['pdc']}**，"
             f"阈值 {r['threshold']}（{r['policy']}）。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines.extend(["", f"## 覆盖缺口（共 {r['gap_days']} 天）", ""])
    lines.extend(f"- 第 {g['start']} 至 {g['end']} 日，共 {g['days']} 天" for g in r["gaps"])
    lines.extend(["", "## 顺延明细（未裁剪）", "", "|编号|疗法|续配日|供药天数|起日|止日|",
                  "|---|---|---:|---:|---:|---:|"])
    for row in r["schedule"]:
        lines.append("|" + "|".join(map(str, row.values())) + "|")
    return "\n".join(lines)


def demo():
    return dict(observation_start=1, observation_end=30, excluded_days=[6, 25],
                fills=[dict(id="F1", therapy="A", fill_day=1, days_supply=10),
                       dict(id="F2", therapy="A", fill_day=8, days_supply=10),
                       dict(id="F3", therapy="B", fill_day=19, days_supply=4)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时退出码为 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=token, parse_float=token,
            parse_constant=token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print("[ERROR] 输入无效", str(exc) if type(exc) is ValueError else "请检查文件与 JSON 内容", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
