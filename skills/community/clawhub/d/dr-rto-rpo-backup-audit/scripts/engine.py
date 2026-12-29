#!/usr/bin/env python3
"""脱敏灾备演练、备份隔离与容量核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政企灾备体系 RTO/RPO 达标核验、3-2-1 备份介质隔离与定时备份容量测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅供辅助核验，不构成最终审计结论。"
WARN_DAYS, CRITICAL_DAYS = D("180"), D("365")
MIN_COPIES, MIN_MEDIA, MIN_ISOLATED = D("3"), D("2"), D("1")
RESTORE_MIN = D("0.95")
ONE = D("1")
LIMIT = D("999999999.999999")
MEDIA = ("disk", "tape", "optical", "flash")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("系统或等级标识无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


class JSONNumber:
    """保留数字原文，待字段名已知时校验，避免与字符串字段混淆。"""

    def __init__(self, token):
        self.token = token


def number(obj, key, *, positive=False, integer=False, maximum=LIMIT):
    value = obj[key]
    if isinstance(value, JSONNumber):
        value = value.token
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 类型无效")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 须为普通十进制数，整数最多九位，小数最多六位")
    n = D(value)
    if (not n.is_finite() or not D("0") <= n <= maximum or
            n.as_tuple().exponent < -6 or (positive and not n)):
        raise ValueError(f"{key} 超出范围或精度无效")
    if not n:
        return D("0")
    if integer:
        whole = n.to_integral_value()
        if n != whole:
            raise ValueError(f"{key} 须为整数值")
        return whole
    return n.normalize()


def fixed(n):
    return format(n, "f")


def gb(n):
    return fixed(n.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def capacity(plan):
    fields(plan, "base_gb daily_change_rate full_cycles incremental_cycles compression_ratio growth_margin")
    base = number(plan, "base_gb", positive=True)
    change = number(plan, "daily_change_rate", maximum=ONE)
    full = number(plan, "full_cycles", integer=True, positive=True)
    inc = number(plan, "incremental_cycles", integer=True)
    ratio = number(plan, "compression_ratio", maximum=ONE, positive=True)
    margin = number(plan, "growth_margin", maximum=ONE)
    raw = base * (full + change * inc)
    return raw, raw * ratio * (ONE + margin)


def inventory(copies):
    if not isinstance(copies, list):
        raise ValueError("copies 须为数组")
    ids, media = set(), set()
    isolated = D("0")
    for copy in copies:
        fields(copy, "id media offsite air_gapped immutable")
        key = identifier(copy["id"])
        if key in ids:
            raise ValueError("同系统副本 ID 重复")
        ids.add(key)
        if copy["media"] not in MEDIA:
            raise ValueError("介质类型无效")
        media.add(copy["media"])
        if any(type(copy[k]) is not bool for k in ("offsite", "air_gapped", "immutable")):
            raise ValueError("隔离属性须为布尔值")
        if copy["immutable"] and (copy["offsite"] or copy["air_gapped"]):
            isolated += ONE
    return D(len(ids)), D(len(media)), isolated


def audit_system(row, targets, as_of):
    rto, rpo = targets
    result = dict(id=row["id"], tier=row["tier"], target_rto_min=fixed(rto),
                  target_rpo_min=fixed(rpo), drill=None, alerts=[])

    def alert(code, message, level="CRITICAL"):
        result["alerts"].append(dict(level=level, code=code, message=message))

    drill = row["drill"]
    if drill is None:
        alert("NO_DRILL", "缺少演练记录，无法核验 RTO/RPO")
    else:
        fields(drill, "date rto_min rpo_min")
        age = D((as_of - day(drill["date"])).days)
        if age < D("0"):
            raise ValueError("演练日期晚于核验日")
        actual = number(drill, "rto_min")
        loss = number(drill, "rpo_min")
        result["drill"] = dict(date=drill["date"], age_days=fixed(age),
                               rto_min=fixed(actual), rpo_min=fixed(loss))
        if actual > rto:
            alert("RTO", "实测恢复用时超标")
        if loss > rpo:
            alert("RPO", "实测数据丢失时间窗超标")
        if age > CRITICAL_DAYS:
            alert("STALE", "演练已超过严重时限")
        elif age > WARN_DAYS:
            alert("STALE", "演练已超过预警时限", "WARN")

    count, media, isolated = inventory(row["copies"])
    result.update(copy_count=fixed(count), media_count=fixed(media), isolated_count=fixed(isolated))
    if count < MIN_COPIES:
        alert("COPIES", "副本不足")
    if media < MIN_MEDIA:
        alert("MEDIA", "介质种类不足")
    if isolated < MIN_ISOLATED:
        alert("ISOLATION", "缺少异地或气隙隔离的不可变副本")

    total = number(row, "restore_attempts", integer=True)
    passed = number(row, "restore_passed", integer=True, maximum=total)
    result.update(restore_attempts=fixed(total), restore_passed=fixed(passed),
                  restore_rate=fixed((passed / total).quantize(D("0.000001"))) if total else None)
    if not total:
        alert("NO_RESTORE", "无恢复验证记录")
    elif passed < total * RESTORE_MIN:
        alert("RESTORE_RATE", "恢复验证通过率低于目标")

    raw, required = capacity(row["plan"])
    result.update(raw_gb=gb(raw), required_gb=gb(required))
    return result, required


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of tiers systems")
        as_of = day(data["as_of"])
        if not isinstance(data["tiers"], dict) or not data["tiers"]:
            raise ValueError("tiers 须为非空对象")
        tiers = {}
        for name, spec in data["tiers"].items():
            fields(spec, "rto_min rpo_min")
            tiers[identifier(name)] = number(spec, "rto_min"), number(spec, "rpo_min")
        if not isinstance(data["systems"], list) or not data["systems"]:
            raise ValueError("systems 须为非空数组")
        results, seen = [], set()
        total = D("0")
        for row in data["systems"]:
            fields(row, "id tier drill copies restore_attempts restore_passed plan")
            key = identifier(row["id"])
            if key in seen:
                raise ValueError("系统 ID 重复")
            seen.add(key)
            tier = identifier(row["tier"])
            if tier not in tiers:
                raise ValueError("未知等级")
            result, required = audit_system(row, tiers[tier], as_of)
            results.append(result)
            total += required
        levels = {a["level"] for r in results for a in r["alerts"]}
        status = "CRITICAL" if "CRITICAL" in levels else "WARN" if levels else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER, as_of=data["as_of"],
                    warn_days=fixed(WARN_DAYS), critical_days=fixed(CRITICAL_DAYS),
                    min_copies=fixed(MIN_COPIES), min_media=fixed(MIN_MEDIA),
                    min_isolated=fixed(MIN_ISOLATED), min_restore_rate=fixed(RESTORE_MIN),
                    status=status, total_required_gb=gb(total), systems=results)


def render_markdown(report):
    r = report
    lines = [f"# {TITLE}", "", f"> {DISCLAIMER}", "",
             f"核验日 {r['as_of']} · **{r['status']}** · 总需求 **{r['total_required_gb']} GB**",
             "", f"全部阈值与等级目标均为{POLICY}。演练超过 {r['warn_days']} 天预警，"
             f"超过 {r['critical_days']} 天或无记录为严重。恢复验证率下限 {r['min_restore_rate']}。",
             f"副本、介质种类、隔离不可变副本下限依次为 {r['min_copies']}、"
             f"{r['min_media']}、{r['min_isolated']}。", "", "## 分系统核验", "",
             "|系统|等级|演练日 / 距核验日天数|RTO 实测/目标(分钟)|RPO 实测/目标(分钟)|副本/介质/隔离|恢复通过/尝试|通过率|原始/需求 GB|",
             "|---|---|---|---|---|---|---|---|---|"]
    risks = []
    for s in r["systems"]:
        d = s["drill"]
        when = f"{d['date']} / {d['age_days']}" if d else "无记录"
        d = d or {"rto_min": "—", "rpo_min": "—"}
        lines.append(f"|{s['id']}|{s['tier']}|{when}|{d['rto_min']}/{s['target_rto_min']}|"
                     f"{d['rpo_min']}/{s['target_rpo_min']}|{s['copy_count']}/{s['media_count']}/"
                     f"{s['isolated_count']}|{s['restore_passed']}/{s['restore_attempts']}|"
                     f"{s['restore_rate'] or '—'}|{s['raw_gb']}/{s['required_gb']}|")
        risks.extend(f"- {s['id']} **{a['level']}** {a['code']} {a['message']}" for a in s["alerts"])
    return "\n".join(lines + ["", "## 风险提示", ""] + (risks or ["无预警。"]))


def build_demo_data():
    copies = [dict(id="A", media="disk", offsite=False, air_gapped=False, immutable=False),
              dict(id="B", media="disk", offsite=False, air_gapped=False, immutable=False),
              dict(id="C", media="tape", offsite=True, air_gapped=False, immutable=True)]
    plan = dict(base_gb="1000", daily_change_rate="0.05", full_cycles=2,
                incremental_cycles=12, compression_ratio="0.6", growth_margin="0.2")
    system = dict(id="Core", tier="T1", drill=dict(date="2026-12-01", rto_min=30, rpo_min=5),
                  copies=copies, restore_attempts=20, restore_passed=19, plan=plan)
    older = dict(system, id="Archive", tier="T2", drill=dict(date="2026-04-01", rto_min=60, rpo_min=10))
    failed = dict(system, id="Batch", copies=copies[:2], restore_passed=16,
                  drill=dict(date="2026-11-01", rto_min=45, rpo_min=8))
    return dict(as_of="2026-12-31", tiers=dict(T1=dict(rto_min=30, rpo_min=5),
                                              T2=dict(rto_min=90, rpo_min=15)),
                systems=[system, older, failed])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=JSONNumber,
            parse_float=JSONNumber, parse_constant=JSONNumber, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
