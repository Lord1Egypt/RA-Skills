#!/usr/bin/env python3
"""广告串行填充底价优化。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "广告串行填充底价优化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或收益承诺。"
ZERO, ONE = D("0"), D("1")


def number(value, key, fraction=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError(f"{key} 仅接受普通十进制，整数最多 30 位，小数最多 12 位")
    n = D(value)
    if n < ZERO or (fraction and n > ONE):
        raise ValueError(f"{key} 超出允许范围")
    return n if n else ZERO


def decimal_token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法或非有限值")
    return number(raw, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def menu(items, key):
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 必须为非空数组")
    return items


def validate(data):
    fields(data, "fallback_cpm partners", ("max_miss",))
    fallback = number(data["fallback_cpm"], "fallback_cpm")
    limit = number(data["max_miss"], "max_miss", True) if "max_miss" in data else None
    ids = set()
    partners = []
    for partner in menu(data["partners"], "partners"):
        fields(partner, "id candidates")
        pid = partner["id"]
        if not isinstance(pid, str) or not re.fullmatch(r"[A-Za-z0-9_.一-鿿-]+", pid):
            raise ValueError("id 仅允许汉字、英文字母、数字、点、下划线和连字符")
        if pid in ids:
            raise ValueError("合作方 id 重复")
        ids.add(pid)
        floors = set()
        options = []
        for item in menu(partner["candidates"], "candidates"):
            fields(item, "floor fill net_cpm attempt_cost")
            floor = number(item["floor"], "floor")
            if floor in floors:
                raise ValueError(f"{pid} 底价重复")
            floors.add(floor)
            options.append((floor, number(item["fill"], "fill", True),
                            number(item["net_cpm"], "net_cpm"),
                            number(item["attempt_cost"], "attempt_cost")))
        partners.append((pid, options))
    return fallback, limit, partners


def display(n):
    # 保留精确值，避免微小超限在报告中看似相等。
    return format(n.normalize(), "f") if n else "0"


def calculate(data):
    fallback, limit, partners = validate(data)
    with localcontext() as ctx:
        # 每级至多增加 12 位小数，另留金额、累加进位及每千次换算空间。
        ctx.prec = 50 + 12 * len(partners) + len(str(len(partners)))
        ctx.rounding = ROUND_HALF_UP
        continuation = fallback
        choices = []
        for pid, options in reversed(partners):
            def score(option):
                floor, fill, cpm, cost = option
                return fill * cpm + (ONE - fill) * continuation - cost, -floor

            chosen = max(options, key=score)
            continuation, _ = score(chosen)
            choices.append((pid, chosen, continuation))

        reach = ONE
        revenue = ZERO
        rows = []
        for pid, (floor, fill, cpm, cost), value in reversed(choices):
            filled = reach * fill
            contribution = filled * cpm - reach * cost
            revenue += contribution
            rows.append(dict(id=pid, floor=display(floor), fill=display(fill),
                             net_cpm=display(cpm), attempt_cost=display(cost),
                             value=display(value), reach=display(reach),
                             filled=display(filled), contribution=display(contribution)))
            reach -= filled
        tail = reach * fallback
        revenue += tail
        if revenue != continuation:
            raise ArithmeticError("正反向收益不一致")
        alerts = []
        if limit is not None and reach > limit:
            alerts.append(dict(level="CRITICAL", code="MISS_LIMIT",
                               message="兜底前未填充率超过拟议上限"))
        rounded = revenue.quantize(D("0.01"), rounding=ROUND_HALF_UP)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    fallback_cpm=display(fallback), rows=rows,
                    pre_fallback_miss=display(reach), misses_per_1000=display(reach * D("1000")),
                    fallback_revenue=display(tail), revenue=display(revenue),
                    revenue_rounded=display(rounded),
                    max_miss=None if limit is None else display(limit), alerts=alerts)


def build_demo_data():
    return dict(fallback_cpm="2", max_miss="0.20", partners=[
        dict(id="渠道甲", candidates=[
            dict(floor=4, fill="0.8", net_cpm=5, attempt_cost="0.1"),
            dict(floor=7, fill="0.5", net_cpm=8, attempt_cost="0.1")]),
        dict(id="渠道乙", candidates=[
            dict(floor=3, fill="0.5", net_cpm=4, attempt_cost="0.05"),
            dict(floor=5, fill="0.2", net_cpm=6, attempt_cost="0.05")])])


def render_markdown(r):
    limit = r["max_miss"] if r["max_miss"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数状态：{POLICY}。比例以 1 表示全部。",
             "", "## 每千次初始请求的预期结果", "",
             f"净收益 {r['revenue']}，按两位小数四舍五入为 {r['revenue_rounded']}。",
             f"兜底前未填充率 {r['pre_fallback_miss']}，预计 {r['misses_per_1000']} 次进入兜底。",
             f"兜底 CPM {r['fallback_cpm']}，兜底收益 {r['fallback_revenue']}。",
             "", "## 按请求顺序推荐底价", "",
             "|渠道|底价|条件填充率|净 CPM|每千次尝试成本|到达后期望值|到达率|填充占比|净贡献|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["rows"]:
        lines.append(("|`{id}`|{floor}|{fill}|{net_cpm}|{attempt_cost}|"
                      "{value}|{reach}|{filled}|{contribution}|").format_map(row))
    lines.extend(["", "## 风险提示", "", f"拟议未填充率上限：{limit}。"])
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="超限返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
            parse_float=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
