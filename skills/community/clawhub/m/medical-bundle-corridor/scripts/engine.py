#!/usr/bin/env python3
"""医疗打包支付风险走廊结算，脱敏辅助测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医疗打包支付风险走廊结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审核或支付依据。"
PARAMS = ("neutral_band", "gain_share", "loss_share", "gain_cap", "loss_cap")
ZERO = Decimal("0")
CENT = Decimal("0.01")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须是十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,8})?", token):
        raise ValueError(f"{key} 限普通十进制，整数最多30位，小数最多8位")
    n = Decimal(token)
    if n < ZERO or (key.endswith("_share") and n > Decimal("1")):
        raise ValueError(f"{key} 不得为负，分成比例须在 [0,1] 内")
    return n or ZERO


def raw_number(token):
    if "e" in token.lower():
        raise ValueError("禁止科学计数法")
    # 保留原始位数，避免小数在转换为字符串时自动改写成指数形式。
    return NumericToken(token)


class NumericToken(str):
    """保留 JSON 数值词法，同时与真正的字符串 ID 区分。"""


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("禁止非有限数值")


def parse_json(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def fields(obj, *keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("字段须恰为 " + ", ".join(keys))


def records(value, key):
    if not isinstance(value, list) or not 1 <= len(value) <= 10000:
        raise ValueError(f"{key} 需要 1 至 10000 条记录")
    return value


def identifier(value, key):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError(f"{key} 限1至64个汉字、英文字母、数字、下划线或短横线")
    return value


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, ".2f")


def plain(n):
    return format(n.normalize(), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "episodes", *PARAMS)
    params = {key: number(data[key], key) for key in PARAMS}
    rows, alerts = [], []
    report = dict(policy=POLICY, disclaimer=NOTICE,
                  parameters={key: plain(n) for key, n in params.items()},
                  episodes=rows, pool=None, alerts=alerts)
    seen_episodes, owners = set(), {}
    total_target = total_net = ZERO
    for episode in records(data["episodes"], "episodes"):
        fields(episode, "episode_id", "target", "charges")
        eid = identifier(episode["episode_id"], "episode_id")
        if eid in seen_episodes:
            raise ValueError("episode_id 重复")
        seen_episodes.add(eid)
        target = number(episode["target"], "target")
        allowed = excluded = ZERO
        valid = True
        for charge in records(episode["charges"], "charges"):
            fields(charge, "charge_id", "allowed_cost", "excluded")
            cid = identifier(charge["charge_id"], "charge_id")
            cost = number(charge["allowed_cost"], "allowed_cost")
            deduction = number(charge["excluded"], "excluded")
            if cid in owners:
                alerts.append(dict(level="CRITICAL", code="DUPLICATE_CHARGE",
                                   episode_id=eid, charge_id=cid,
                                   message=f"收费重复，首次出现于病例 {owners[cid]}"))
                valid = False
            else:
                owners[cid] = eid
            if deduction > cost:
                alerts.append(dict(level="CRITICAL", code="EXCLUSION_ABOVE_COST",
                                   episode_id=eid, charge_id=cid, message="排除额超过该笔允许费用"))
                valid = False
            allowed += cost
            excluded += deduction
        if valid:
            net = allowed - excluded
            total_net += net
            total_target += target
            rows.append(dict(episode_id=eid, target=money(target), allowed_cost=money(allowed),
                             excluded=money(excluded), net_cost=money(net),
                             difference=money(target - net)))
    if alerts:
        rows.clear()
        return report

    diff = total_target - total_net
    excess = max(ZERO, abs(diff) - params["neutral_band"])
    direction = "neutral"
    share = cap = ZERO
    if excess:
        direction = "gain" if diff > ZERO else "loss"
        share = params[direction + "_share"]
        cap = params[direction + "_cap"]
    before_cap = excess * share
    amount = min(before_cap, cap)
    report["pool"] = dict(target=money(total_target), net_cost=money(total_net),
                          difference=money(diff), direction=direction, excess=money(excess),
                          before_cap=money(before_cap), capped=before_cap > cap,
                          settlement=money(-amount if direction == "loss" else amount))
    return report


def build_demo_data():
    return dict(neutral_band=500, gain_share="0.6", loss_share="0.4",
                gain_cap=2000, loss_cap=1500, episodes=[
                    dict(episode_id="E-A", target=12000, charges=[
                        dict(charge_id="C-A", allowed_cost=9800, excluded=300)]),
                    dict(episode_id="E-B", target=9000, charges=[
                        dict(charge_id="C-A", allowed_cost=9800, excluded=300),
                        dict(charge_id="C-B", allowed_cost=600, excluded=650)])])


def render_markdown(report):
    p = report["parameters"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"目标及走廊参数均为{report['policy']}。金额单位为元。",
             f"中性带单侧 {p['neutral_band']}，结余分成 {p['gain_share']}、上限 {p['gain_cap']}，"
             f"超支分担 {p['loss_share']}、上限 {p['loss_cap']}。", "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} 病例 {a['episode_id']} "
                     f"收费 {a['charge_id']}，{a['message']}。")
    pool = report["pool"]
    if pool is None:
        return "\n".join(lines + ["", "存在冲突，暂停整池结算。"])
    lines += ["无预警。", "", "## 病例明细", "",
              "|病例|目标|允许费用|排除额|净成本|差额|", "|---|---:|---:|---:|---:|---:|"]
    for row in report["episodes"]:
        lines.append("|" + "|".join(row.values()) + "|")
    label = {"neutral": "带内", "gain": "结余", "loss": "超支"}[pool["direction"]]
    status = "已封顶" if pool["capped"] else "未截减"
    lines += ["", "## 整池结算", "",
              f"总目标 {pool['target']}，净成本 {pool['net_cost']}，差额 {pool['difference']}。",
              f"{label}，带外金额 {pool['excess']}，封顶前分摊额 {pool['before_cap']}，{status}。",
              f"**结算调整额 {pool['settlement']} 元**（正为奖励，负为扣减）。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
