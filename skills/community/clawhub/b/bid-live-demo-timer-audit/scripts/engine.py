#!/usr/bin/env python3
"""现场演示彩排排程与评分核验。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标现场演示控时排程、评分项覆盖率与盲评缺陷检出核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供彩排辅助筛查，非最终审计或评标结论。阈值与权重须按项目文件复核。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,4}(?:\.[0-9]{1,4})?", token):
        raise ValueError("请使用普通十进制数，整数与小数部分各最多四位")
    return D(token)


def number(value, key, high, positive=False):
    if isinstance(value, str):
        value = decimal_token(value)
    if type(value) not in (int, D):
        raise ValueError(f"{key} 须为十进制数")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= high or n.as_tuple().exponent < -4
            or (positive and not n)):
        raise ValueError(f"{key} 超出范围")
    return n if n else ZERO


def rows(data, key, required=False):
    items = data[key]
    if not isinstance(items, list) or len(items) > 500 or (required and not items):
        raise ValueError(f"{key} 数组长度无效")
    return items


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("ID 格式错误")
    return value


def indexed(data, key, required, optional="", nonempty=False):
    result = {}
    for row in rows(data, key, nonempty):
        fields(row, required, optional)
        uid = identifier(row["id"])
        if uid in result:
            raise ValueError(f"{key} 重复 ID {uid}")
        result[uid] = row
    return result


def label(value, key):
    if (not isinstance(value, str) or len(value) > 120 or
            any(unicodedata.category(c) in ("Cc", "Cs", "Cf", "Zl", "Zp") for c in value)):
        raise ValueError(f"{key} 须为单行文本")
    return value.strip()


def fixed(n):
    return format(n, "f") if n else "0"


def points(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def schedule(plan, qa):
    cues = []
    clock = ZERO
    totals = dict.fromkeys(("demo", "transition", "qa"), ZERO)

    def append(kind, uid, duration):
        nonlocal clock
        end = clock + duration
        if end > D("1440"):
            raise ValueError("排程超出单日处理范围")
        totals[kind] += duration
        while clock < end:
            minute = clock // ONE + ONE
            stop = min(end, minute)
            cues.append(dict(minute=fixed(minute), start=fixed(clock), end=fixed(stop),
                             kind=kind, id=uid))
            clock = stop

    for uid, row in plan.items():
        if row["mode"] not in ("live", "ppt"):
            raise ValueError("mode 须为 live 或 ppt")
        append("transition", uid, number(row["transition"], "transition", D("1440")))
        append("demo", uid, number(row["duration"], "duration", D("1440"), True))
    append("qa", None, qa)
    return cues, totals, clock


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "items plan injected findings", "limit qa minimum blind_weight")
    limit = number(data.get("limit", 30), "limit", D("1440"), True)
    qa = number(data.get("qa", 3), "qa", D("1440"))
    minimum = number(data.get("minimum", 2), "minimum", D("500"), True)
    if minimum != minimum.to_integral_value():
        raise ValueError("minimum 须为整数")
    blind = number(data.get("blind_weight", 20), "blind_weight", HUNDRED, True)
    items = indexed(data, "items", "id name mark live_required weight", nonempty=True)
    plan = indexed(data, "plan", "id mode duration transition")
    if plan.keys() - items.keys():
        raise ValueError("排程引用未知评分项")
    cues, totals, used = schedule(plan, qa)
    alerts = []
    fallback = ["预检备用实机、离线脱敏数据和计时器，故障时切换实机并复核剩余时间。"]

    def alert(level, code, message, action):
        alerts.append(dict(level=level, code=code, message=message))
        if action not in fallback:
            fallback.append(action)

    if used > limit:
        alert("CRITICAL", "OVERTIME", f"超时 {fixed(used-limit)} 分钟",
              "压缩可选环节与切换耗时，保留必演项和答疑后重新计时。")
    elif used == limit:
        alert("WARNING", "NO_SLACK", "时间恰好用尽", "预演快速切换并设置收尾提醒。")

    checks = []
    earned = possible = covered = ZERO
    for uid, item in items.items():
        name = label(item["name"], "name")
        mark, live = item["mark"], item["live_required"]
        if not name or mark not in ("●", "★", "optional") or type(live) is not bool:
            raise ValueError("评分项名称、标记或实机要求无效")
        weight = number(item["weight"], "weight", HUNDRED, True)
        possible += weight
        mode = plan[uid]["mode"] if uid in plan else None
        ok = False
        if mode is None:
            mandatory = mark != "optional"
            alert("CRITICAL" if mandatory else "WARNING", "MISSING_ITEM",
                  f"{uid} {'必演' if mandatory else '可选'}项未排程", f"补排 {uid} 并复测总时长。")
        elif mode == "ppt" and (live or mark != "optional"):
            alert("CRITICAL", "LIVE_REQUIRED", f"{uid} 实机项使用 PPT",
                  f"为 {uid} 准备可操作的备用系统。")
        else:
            ok = True
            earned += weight
            covered += ONE
        checks.append(dict(id=uid, name=name, mark=mark, live_required=live,
                           mode=mode, weight=fixed(weight), covered=ok))

    pool = rows(data, "injected", True)
    injected = {identifier(x) for x in pool}
    if len(injected) != len(pool):
        raise ValueError("预置缺陷 ID 重复")
    if minimum > D(len(pool)):
        alert("CRITICAL", "MINIMUM_CONFLICT", "最低检出数超过预置数", "复核预置清单与检出门槛。")
    findings = indexed(data, "findings", "id", "locator risk")
    results = []
    hits = ZERO
    for uid, row in findings.items():
        locator = label(row.get("locator", ""), "locator")
        risk = row.get("risk", "")
        if risk not in ("", "low", "medium", "high"):
            raise ValueError("risk 等级无效")
        matched = uid in injected
        valid = matched and bool(locator and risk)
        if valid:
            hits += ONE
        else:
            alert("WARNING", "UNVERIFIED", f"{uid} 未匹配预置清单或缺少定位、风险等级",
                  f"核对 {uid} 的预置编号、证据定位和风险等级。")
        results.append(dict(id=uid, locator=locator, risk=risk, matched=matched, valid=valid))
    if hits < minimum:
        alert("CRITICAL", "LOW_DETECTION", "有效检出数不足", "回放盲测操作，逐条核实漏检与证据。")
    maximum = possible + blind
    if maximum != HUNDRED:
        alert("CRITICAL", "WEIGHT_CONFLICT", f"总权重 {fixed(maximum)} 与 100 冲突",
              "对照评分表复核各项权重及盲评权重。")
    blind_points = blind * min(hits, minimum) / minimum
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                timing=dict(limit=fixed(limit), **{k: fixed(v) for k, v in totals.items()},
                            total=fixed(used), remaining=fixed(limit-used)),
                items=checks, coverage_pct=points(covered * HUNDRED / D(len(items))),
                injected=pool, findings=results, hits=fixed(hits), minimum=fixed(minimum),
                score=dict(item_points=points(earned), blind_weight=fixed(blind),
                           blind_points=points(blind_points), total_weight=fixed(maximum),
                           total=points(earned + blind_points) if maximum == HUNDRED else None),
                cues=cues, alerts=alerts, fallback=fallback)


def build_demo_data():
    return dict(items=[
        dict(id="A", name="数字教材公式互转", mark="●", live_required=True, weight=35),
        dict(id="B", name="虚仿本地运行", mark="★", live_required=True, weight=30),
        dict(id="C", name="学习统计导出", mark="optional", live_required=False, weight=15)],
        plan=[dict(id="A", mode="live", duration=15, transition=1),
              dict(id="B", mode="ppt", duration=12, transition="0.5")],
        injected=["D1", "D2"], findings=[dict(id="D1", locator="预览第3页公式", risk="high"),
                                       dict(id="D2", risk="medium")])


def cell(value):
    return re.sub(r"([\\|<>&*_\x60\[\]~])", r"\\\1", str(value))


def render_markdown(r):
    t, s = r["timing"], r["score"]
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 时间预算（分钟）", "",
             f"演示 {t['demo']}，转场 {t['transition']}，答疑 {t['qa']}，"
             f"总计 {t['total']}，上限 {t['limit']}，剩余 {t['remaining']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {cell(a['message'])}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", f"## 评分项覆盖率 {r['coverage_pct']}%", "",
              "|编号|名称|标记|须实机|方式|权重|覆盖|", "|---|---|---|---|---|---:|---|"]
    for x in r["items"]:
        live = x["live_required"] or x["mark"] != "optional"
        lines.append(f"|{cell(x['id'])}|{cell(x['name'])}|{x['mark']}|{'是' if live else '否'}|"
                     f"{x['mode'] or '未排'}|{x['weight']}|{'是' if x['covered'] else '否'}|")
    lines += ["", "## 盲评与加权得分", "", "预置缺陷 " + "、".join(map(cell, r["injected"])),
              "", f"有效检出 {r['hits']}，最低 {r['minimum']}。演示 {s['item_points']} 分，"
              f"盲评 {s['blind_points']} / {s['blind_weight']} 分，总权重 {s['total_weight']}，"
              f"合计 {s['total'] or '权重冲突，暂停汇总'}。",
              "", "|缺陷|证据定位|风险|匹配|计入|", "|---|---|---|---|---|"]
    for x in r["findings"]:
        lines.append(f"|{cell(x['id'])}|{cell(x['locator']) or '缺失'}|{x['risk'] or '缺失'}|"
                     f"{'是' if x['matched'] else '否'}|{'是' if x['valid'] else '否'}|")
    lines += ["", "## 逐分钟执行单", "", "|第几分钟|开始|结束|环节|编号|", "|---:|---:|---:|---|---|"]
    kinds = dict(demo="演示", transition="转场", qa="答疑")
    for c in r["cues"]:
        lines.append(f"|{c['minute']}|{c['start']}|{c['end']}|{kinds[c['kind']]}|{cell(c['id'] or '—')}|")
    return "\n".join(lines + ["", "## 风险应急清单", ""] + ["- [ ] " + cell(x) for x in r["fallback"]])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏彩排")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
            parse_float=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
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
