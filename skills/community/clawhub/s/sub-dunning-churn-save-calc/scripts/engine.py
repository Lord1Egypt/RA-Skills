#!/usr/bin/env python3
"""订阅续费失败后的同卡重试与挽回收益测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "订阅业务支付失败智能催收（Dunning）重试策略、挽回率与非自愿流失营收测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅供辅助测算，不构成最终审计结论或卡组织处罚认定。"
SOFT = ("insufficient_funds", "do_not_honor", "processor_timeout")
HARD = ("stolen_card", "closed_card", "invalid_card")
ZERO = D("0")
ONE = D("1")
HUNDRED = D("100")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def number(obj, key, places=0, positive=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 数字格式无效")
    n = D(raw)
    if n < ZERO or (positive and not n) or (n and n.as_tuple().exponent < -places):
        raise ValueError(f"{key} 数值或精度无效")
    return n or ZERO


def fixed(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def pct(part, total):
    return fixed(part * HUNDRED / total) if total else None


def updater(row):
    fields(row, "baseline_count baseline_saved updater_count updater_saved")
    b, x, u, y = (number(row, k) for k in
                  ("baseline_count", "baseline_saved", "updater_count", "updater_saved"))
    if x > b or y > u:
        raise ValueError("到期前挽回数超过对应样本量")
    return dict(baseline_pct=pct(x, b), updater_pct=pct(y, u),
                lift_pp=pct(y * b - x * u, b * u))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "failures avg_lifetime_months retry_fee email_fee sms_fee "
                 "grace_days grace_cap_days pre_dunning")
    rows = data["failures"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("failures 须含 1 至 100000 笔")
    lifetime = number(data, "avg_lifetime_months", 2, True)
    retry, email, sms = (number(data, k, 6) for k in ("retry_fee", "email_fee", "sms_fee"))
    grace = number(data, "grace_days")
    cap = number(data, "grace_cap_days")
    alerts = []
    if grace > cap:
        alerts.append(dict(level="WARNING", code="GRACE_OVER_CAP",
                           message=f"宽限期超出{POLICY}上限 {grace-cap} 天，建议缩短以控制坏账与履约风险。"))

    seen = set()
    steps = []
    cases = []
    failed = soft = attempts = risky = emails = texts = ZERO
    for row in rows:
        fields(row, "id mrr decline retries emails sms")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z][0-9]{1,8}", key) or key in seen:
            raise ValueError("续费 id 格式不符或重复")
        seen.add(key)
        amount = number(row, "mrr", 2, True)
        emails += number(row, "emails")
        texts += number(row, "sms")
        reason = row["decline"]
        if reason not in SOFT + HARD:
            raise ValueError("未知初始拒付原因")
        kind = "SOFT" if reason in SOFT else "HARD"
        if kind == "SOFT":
            soft += ONE
        failed += amount
        retries = row["retries"]
        if not isinstance(retries, list) or len(retries) > 1000:
            raise ValueError("retries 须为最多 1000 项的数组")
        last = count = unsafe = ZERO
        blocked = kind == "HARD"
        for index, event in enumerate(retries):
            fields(event, "day result")
            day = number(event, "day", positive=True)
            result = event["result"]
            if day <= last or reason == "success":
                raise ValueError("重试日须严格递增且成功后不得重试")
            if result not in SOFT + HARD + ("success",):
                raise ValueError("未知重试结果")
            last = day
            count += ONE
            attempts += ONE
            if index == len(steps):
                steps.append(dict(step=count, attempts=ZERO, recovered=ZERO, recovered_MRR=ZERO))
            step = steps[index]
            step["attempts"] += ONE
            if blocked:
                risky += ONE
                unsafe += ONE
            if result in HARD:
                blocked = True
            if result == "success":
                step["recovered"] += ONE
                step["recovered_MRR"] += amount
            reason = result
        if unsafe:
            alerts.append(dict(level="CRITICAL", code="HARD_RETRY",
                               message=f"{key} 硬拒付后仍重试 {unsafe} 次，可能浪费网关费并面临卡组织过度重试罚款。建议停试并换卡。"))
        cases.append(dict(id=key, decline=row["decline"], classification=kind,
                          attempts=count, hard_retries=unsafe, recovered=reason == "success"))

    total = D(len(rows))
    saved = recovered = ZERO
    for step in steps:
        recovered += step["recovered"]
        saved += step["recovered_MRR"]
        step.update(recovery_pct=pct(step["recovered"], step["attempts"]),
                    cumulative_pct=pct(recovered, total),
                    recovered_MRR=fixed(step["recovered_MRR"]))
    ltv = saved * lifetime
    cost = attempts * retry + emails * email + texts * sms
    return dict(policy=POLICY, disclaimer=NOTICE, grace_days=grace, grace_cap_days=cap,
                pre_dunning=updater(data["pre_dunning"]), cases=cases, steps=steps,
                failures=total, soft=soft, hard=total-soft, attempts=attempts,
                hard_retries=risky, hard_retry_cost=fixed(risky * retry),
                recovered=recovered, recovery_pct=pct(recovered, total),
                failed_MRR=fixed(failed), recovered_MRR=fixed(saved),
                unrecovered_failed_MRR=fixed(failed-saved), mrr_recovery_pct=pct(saved, failed),
                saved_LTV=fixed(ltv), retry_cost=fixed(attempts * retry),
                email_cost=fixed(emails * email), sms_cost=fixed(texts * sms),
                total_cost=fixed(cost), net_value=fixed(ltv-cost),
                net_roi_pct=pct(ltv-cost, cost), alerts=alerts)


def render_markdown(r):
    def rate(n, unit="%"):
        return n + unit if n is not None else "无分母，无法计算"

    p = r["pre_dunning"]
    lines = [f"# {TITLE}", "", NOTICE, "", "## 策略与风险", "",
             f"宽限期 {r['grace_days']} 天，上限 {r['grace_cap_days']} 天（{POLICY}）。",
             f"到期前基线挽回率 {rate(p['baseline_pct'])}，换卡更新组 {rate(p['updater_pct'])}，"
             f"差值 {rate(p['lift_pp'], ' 个百分点')}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 同卡重试漏斗", "",
              f"初始失败 {r['failures']} 笔（软拒付 {r['soft']}，硬拒付 {r['hard']}），"
              f"重试 {r['attempts']} 次，其中硬拒付后 {r['hard_retries']} 次，涉及费用 {r['hard_retry_cost']} 元。",
              "", "|步骤|尝试|挽回|本步成功率|累计挽回率|新增挽回 MRR（元）|", "|---:|---:|---:|---:|---:|---:|"]
    for s in r["steps"]:
        lines.append(f"|{s['step']}|{s['attempts']}|{s['recovered']}|{s['recovery_pct']}%|"
                     f"{s['cumulative_pct']}%|{s['recovered_MRR']}|")
    lines += ["", f"共挽回 {r['recovered']} 笔，挽回率 {r['recovery_pct']}%。",
              "", "## 收益测算（元）", "",
              f"失败 MRR {r['failed_MRR']}，挽回 {r['recovered_MRR']}（{r['mrr_recovery_pct']}%），"
              f"非自愿流失 MRR {r['unrecovered_failed_MRR']}。",
              "", f"重试费 {r['retry_cost']}，邮件费 {r['email_cost']}，短信费 {r['sms_cost']}，合计 {r['total_cost']}。",
              "", f"挽回 LTV {r['saved_LTV']}，净收益 {r['net_value']}，净 ROI {rate(r['net_roi_pct'])}。"]
    return "\n".join(lines)


def build_demo_data():
    return dict(avg_lifetime_months=8, retry_fee="0.25", email_fee="0.01", sms_fee="0.08",
                grace_days=10, grace_cap_days=7,
                pre_dunning=dict(baseline_count=50, baseline_saved=10, updater_count=50, updater_saved=17),
                failures=[
                    dict(id="A1", mrr=59, decline="processor_timeout", emails=1, sms=0,
                         retries=[dict(day=1, result="success")]),
                    dict(id="A2", mrr=99, decline="insufficient_funds", emails=2, sms=1,
                         retries=[dict(day=1, result="do_not_honor"), dict(day=4, result="success")]),
                    dict(id="A3", mrr=39, decline="closed_card", emails=1, sms=1,
                         retries=[dict(day=2, result="closed_card"), dict(day=5, result="closed_card")])])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(raw):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", raw):
        raise ValueError("仅支持有限普通十进制数")
    return D(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_int=numeric_token,
                              parse_float=numeric_token, parse_constant=numeric_token,
                              object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件读取、编码、嵌套深度或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=lambda n: int(n), ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
