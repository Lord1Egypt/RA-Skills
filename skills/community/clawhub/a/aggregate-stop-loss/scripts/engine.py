#!/usr/bin/env python3
"""团险年度累计止损赔付测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "团险年度累计止损赔付测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不能作为最终审计或赔付结论。"
ZERO = D("0")
PARAMS = ("member_retention", "attachment_rate", "limit")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 数值超出精度范围")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 需要普通十进制格式，整数最多30位，小数最多12位")
    result = D(raw)
    if result < ZERO:
        raise ValueError(f"{key} 不能为负")
    return result or ZERO


def json_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=json_number, parse_float=json_number,
                      parse_constant=json_number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("字段必须且只能包含 " + ", ".join(keys))


def identifier(value, key):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError(f"{key} 须为1至64位英文字母、数字、下划线或短横线")
    return value


def money(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # 30 digits per factor, two extra digits for 12 months, 12 fractional.
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, (*PARAMS, "monthly_lives", "claims"))
    params = {key: number(data[key], key) for key in PARAMS}
    lives = data["monthly_lives"]
    if not isinstance(lives, list) or len(lives) != 12:
        raise ValueError("monthly_lives 须按保单月顺序提供12个月人数")
    months = ZERO
    for value in lives:
        count = number(value, "monthly_lives")
        if count != count.to_integral_value():
            raise ValueError("参保人数必须为整数")
        months += count

    if not isinstance(data["claims"], list):
        raise ValueError("claims 必须为数组")
    seen, annual, alerts = {}, {}, []
    conflict = False
    for index, row in enumerate(data["claims"], 1):
        fields(row, ("claim_id", "member_id", "amount"))
        cid = identifier(row["claim_id"], "claim_id")
        mid = identifier(row["member_id"], "member_id")
        amount = number(row["amount"], "amount")
        if cid in seen:
            differs = seen[cid] != (mid, amount)
            conflict |= differs
            alerts.append(dict(level="CRITICAL", claim_id=cid, row=index,
                               code="CLAIM_CONFLICT" if differs else "DUPLICATE_CLAIM"))
            continue
        seen[cid] = (mid, amount)
        annual[mid] = annual.get(mid, ZERO) + amount

    if not conflict and D(len(annual)) > months:
        raise ValueError("出险成员数不能超过累计参保人月数")
    attachment = months * params["attachment_rate"]
    report = dict(policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                  parameters={k: format(v, "f") for k, v in params.items()},
                  member_months=format(months, ".0f"), attachment=money(attachment),
                  members=None, retained_total=None, excess=None, payout=None)
    if conflict:
        return report

    retained = ZERO
    members = []
    for mid, gross in sorted(annual.items()):
        capped = min(gross, params["member_retention"])
        retained += capped
        members.append(dict(member_id=mid, gross=money(gross), retained=money(capped)))
    excess = max(ZERO, retained - attachment)
    report.update(members=members, retained_total=money(retained), excess=money(excess),
                  payout=money(min(excess, params["limit"])))
    return report


def render_markdown(r):
    p = r["parameters"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", "## 核查提示", ""]
    for item in r["alerts"]:
        reason = "同号内容冲突" if item["code"] == "CLAIM_CONFLICT" else "重复记录，仅计一次"
        lines.append(f"- **CRITICAL** {item['code']} 第 {item['row']} 条 "
                     f"`{item['claim_id']}`，{reason}。")
    if not r["alerts"]:
        lines.append("未发现重复赔案编号。")
    lines.extend(["", f"## 年度测算（{r['policy']}）", "",
                  f"每人年度自留额 {p['member_retention']} 元，起赔费率 "
                  f"{p['attachment_rate']} 元/人月，年度限额 {p['limit']} 元。",
                  "", f"累计 {r['member_months']} 人月，年度起赔点 {r['attachment']} 元。"])
    if r["members"] is None:
        return "\n".join(lines + ["", "赔案冲突，暂停赔款汇总和赔付测算。"])
    lines.extend(["", f"自留合计 {r['retained_total']} 元，超额 {r['excess']} 元，"
                  f"**测算赔付 {r['payout']} 元**。", "", "## 成员明细（元）", "",
                  "|成员编号|年度赔款|自留赔款|", "|---|---:|---:|"])
    for row in r["members"]:
        lines.append(f"|`{row['member_id']}`|{row['gross']}|{row['retained']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(member_retention="50000", attachment_rate="100", limit="20000",
                monthly_lives=[50] * 12,
                claims=[dict(claim_id="C1", member_id="A", amount="32000"),
                        dict(claim_id="C2", member_id="A", amount="25000"),
                        dict(claim_id="C3", member_id="B", amount="45000"),
                        dict(claim_id="C3", member_id="B", amount="45000")])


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
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
