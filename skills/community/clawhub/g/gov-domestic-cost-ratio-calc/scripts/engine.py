#!/usr/bin/env python3
"""本国产品成本与企业优惠情景复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政府采购本国产品 80% 成本占比核算与小微/残疾人/监狱企业价格扣除叠加核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计、资格认定或中标结论。请核对采购文件和证明材料。"
DEFAULTS = dict(domestic_min_pct="80.00", share_min_pct="30.00", small="10",
                micro="10", disability="10", prison="10", consortium="4")
CLAIMS = tuple(DEFAULTS)[2:]
ZERO, HUNDRED = D("0"), D("100")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + " ".join(required))


def number(value, key, pct=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]+)?", raw):
        raise ValueError(f"{key} 数字格式无效")
    places = 6 if pct else 2
    if len(raw.partition(".")[2]) > places:
        raise ValueError(f"{key} 最多 {places} 位小数")
    n = D(raw)
    if n < ZERO or (pct and n > HUNDRED):
        raise ValueError(f"{key} 超出范围")
    return n.copy_abs()


def fixed(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def evaluate(bid, policy, alerts):
    fields(bid, ("id", "price", "domestic_cost", "total_production_cost",
                 "key_component_domestic", "claims", "evidence"), ("sme_share_pct",))
    ident = bid["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}", ident):
        raise ValueError("id 格式错误")

    def alert(level, code, message):
        alerts.append(dict(id=ident, level=level, code=code, message=message))

    price = number(bid["price"], "price")
    cost = number(bid["domestic_cost"], "domestic_cost")
    total = number(bid["total_production_cost"], "total_production_cost")
    if not price or not total or cost > total:
        raise ValueError("报价与总成本须为正，国内成本不得超过总成本")
    key = bid["key_component_domestic"]
    if type(key) is not bool:
        raise ValueError("key_component_domestic 须为布尔值")
    ratio_ok = cost * HUNDRED >= total * policy["domestic_min_pct"]
    if not ratio_ok:
        alert("WARNING", "LOW_RATIO", "国内成本占比低于拟议门槛")
    if not key:
        alert("WARNING", "KEY_COMPONENT", "关键部件未满足国产条件")

    claims, evidence = bid["claims"], bid["evidence"]
    for items in (claims, evidence):
        if (not isinstance(items, list) or any(x not in CLAIMS for x in items)
                or len(set(items)) != len(items)):
            raise ValueError("claims 和 evidence 须为无重复项的有效类别数组")
    share = number(bid["sme_share_pct"], "sme_share_pct", True) if "sme_share_pct" in bid else None
    share_ok = None if share is None else share >= policy["share_min_pct"]
    missing = [x for x in claims if x not in evidence]
    if len(claims) > 1:
        alert("CRITICAL", "STACKING", "互斥优惠同时申报，暂停全部企业扣除")
    if missing:
        alert("CRITICAL", "MISSING_EVIDENCE", "缺少申报依据 " + "、".join(missing))
    if share is not None and any(x != "consortium" for x in claims):
        alert("CRITICAL", "MODE_CONFLICT", "混合联合体不能按单体申报")
    if "consortium" in claims and not share_ok:
        alert("CRITICAL", "SHARE_CONFLICT", "联合体份额缺失或未达拟议门槛")

    applied = None
    if len(claims) == 1 and not missing:
        if (claims[0] == "consortium" and share_ok) or (claims[0] != "consortium" and share is None):
            applied = claims[0]
    rate = policy[applied] if applied else ZERO
    exact = price * (HUNDRED - rate) / HUNDRED
    return dict(id=ident, price=fixed(price), domestic_cost=fixed(cost),
                total_production_cost=fixed(total), domestic_ratio_pct=fixed(cost * HUNDRED / total, "0.000001"),
                ratio_ok=ratio_ok, key_component_domestic=key, domestic_ok=ratio_ok and key,
                claims=claims, evidence=evidence, missing_evidence=missing,
                sme_share_pct=None if share is None else format(share, "f"), share_ok=share_ok,
                applied=applied, deduction_pct=format(rate, "f"), exact_price=format(exact, "f"),
                evaluation_price=fixed(exact))


def ranks(rows, field):
    result = {}
    for i, value in enumerate(sorted(D(row[field]) for row in rows), 1):
        result.setdefault(value, i)
    return result


def calculate(data):
    fields(data, ("bids",), ("policy",))
    overrides = data.get("policy", {})
    fields(overrides, (), DEFAULTS)
    bids = data["bids"]
    if not isinstance(bids, list) or not 1 <= len(bids) <= 1000:
        raise ValueError("bids 需要 1 至 1000 条记录")
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        policy = {k: number(v, k, True) for k, v in (DEFAULTS | overrides).items()}
        if any(not ZERO < v < HUNDRED for k, v in policy.items() if k in CLAIMS):
            raise ValueError("扣除率须大于 0 且小于 100")
        if not policy["share_min_pct"]:
            raise ValueError("联合体门槛须为正")
        alerts = []
        rows = [evaluate(b, policy, alerts) for b in bids]
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("id 重复")
        before, after = ranks(rows, "price"), ranks(rows, "evaluation_price")
        for row in rows:
            old, new = before[D(row["price"])], after[D(row["evaluation_price"])]
            row.update(rank_before=old, rank_after=new, rank_delta=int(D(old) - D(new)))
        return dict(policy_status=POLICY, disclaimer=NOTICE,
                    policy={k: format(v, "f") for k, v in policy.items()}, bids=rows, alerts=alerts)


def build_demo_data():
    base = dict(price=98000, domestic_cost=64000, total_production_cost=80000,
                key_component_domestic=True, claims=[], evidence=[])
    return dict(bids=[dict(base, id="A"),
                      dict(base, id="B", price=100000, claims=["micro"], evidence=["micro"]),
                      dict(base, id="C", price=99000, domestic_cost=62000,
                           claims=["small", "prison"], evidence=["small", "prison"]),
                      dict(base, id="D", price=101000, sme_share_pct=30,
                           claims=["consortium"], evidence=["consortium"])])


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "", "## " + POLICY, "",
             f"国内成本门槛 {p['domestic_min_pct']}%，联合体份额门槛 {p['share_min_pct']}%。",
             "扣除率 " + "，".join(f"{k} {p[k]}%" for k in CLAIMS), "",
             "## 评审测算（元，名次变化为正表示上升）", "",
             "|编号|报价|适用类别|扣除率|未舍入评审价|评审价|原名次|新名次|变化|",
             "|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    for r in report["bids"]:
        lines.append(f"|{r['id']}|{r['price']}|{r['applied'] or '无'}|{r['deduction_pct']}%|"
                     f"{r['exact_price']}|{r['evaluation_price']}|{r['rank_before']}|"
                     f"{r['rank_after']}|{r['rank_delta']:+d}|")
    lines += ["", "## 成本与申报依据", ""]
    state = {True: "是", False: "否", None: "不适用"}
    for r in report["bids"]:
        share = "不适用" if r["sme_share_pct"] is None else r["sme_share_pct"] + "%"
        lines += [f"- {r['id']} 国内成本 {r['domestic_cost']} / 总成本 {r['total_production_cost']}，"
                  f"占比 {r['domestic_ratio_pct']}%，达标 {state[r['ratio_ok']]}，"
                  f"关键部件国产 {state[r['key_component_domestic']]}，本国产品条件满足 {state[r['domestic_ok']]}。",
                  f"  - 申报 {'、'.join(r['claims']) or '无'}，依据 {'、'.join(r['evidence']) or '无'}，"
                  f"联合体份额 {share}，达标 {state[r['share_ok']]}。"]
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['id']} {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower() or len(token) > 23:
        raise ValueError("请使用定点十进制数")
    return D(token)


def invalid_constant(token):
    raise ValueError("不支持非有限数")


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
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_int=parse_number, parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
