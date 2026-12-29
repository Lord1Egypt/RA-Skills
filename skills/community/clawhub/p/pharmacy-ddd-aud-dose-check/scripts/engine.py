#!/usr/bin/env python3
"""住院抗菌药物统计及处方预审。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医院药房抗菌药物使用强度（AUD / DDDs）合规监测与超剂量/重复用药预审器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供药房分析辅助质控，不构成临床处方建议或最终审计结论。"
DEFAULTS = dict(hospital=40, general=40, icu=60, special_pct=10, window_hours=24)
ZERO = D("0")
HUNDRED = D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 [{required}]，可选 [{optional}]")


def rows(value, key):
    if not isinstance(value, list):
        raise ValueError(f"{key} 应为数组")
    return value


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 应为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if (not n.is_finite() or not -6 <= n.as_tuple().exponent <= 11
            or not ZERO <= n < D("1e12") or (positive and not n)):
        raise ValueError(f"{key} 取值或精度无效")
    return n if n else ZERO


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    # 正数精确整除到第七位，保留用于 HALF_UP 的首个舍弃位。
    return fmt(((a * D("10000000") // b) / D("10000000")).quantize(
        D("0.000001"), rounding=ROUND_HALF_UP))


def token(value, pattern=r"[A-Za-z][A-Za-z0-9_-]{0,31}"):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("标识符或编码格式无效")
    return value


def unique(value, seen):
    key = token(value)
    if key in seen:
        raise ValueError("标识符重复或保留")
    seen.add(key)
    return key


def instant(value):
    token(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}")
    return datetime.fromisoformat(value)


def screen(items, alerts, window):
    seen, groups, result = set(), {}, []
    for rx in rows(items, "prescriptions"):
        fields(rx, "id patient atc5 start end daily_mg unit min max",
               "weight_kg clean_prophylaxis")
        key = unique(rx["id"], seen)
        patient = token(rx["patient"])
        drug = token(rx["atc5"], r"[A-Z][0-9]{2}[A-Z]{2}[0-9]{2}")
        start, end = instant(rx["start"]), instant(rx["end"])
        if end < start:
            raise ValueError("处方结束早于开始")
        clean = rx.get("clean_prophylaxis", False)
        if type(clean) is not bool:
            raise ValueError("clean_prophylaxis 必须为布尔值")
        unit = rx["unit"]
        if unit not in ("mg/day", "mg/kg/day") or ("weight_kg" in rx) != (unit == "mg/kg/day"):
            raise ValueError("参考单位与体重字段不匹配")
        weight = number(rx.get("weight_kg", 1), "weight_kg", True)
        dose = number(rx["daily_mg"], "daily_mg", True)
        low = number(rx["min"], "min") * weight
        high = number(rx["max"], "max", True) * weight
        if low > high:
            raise ValueError("参考剂量上下限倒置")
        delta = end - start
        minutes = D(delta.days) * D("1440") + D(delta.seconds) / D("60")
        result.append(dict(id=key, atc5=drug, daily_mg=fmt(dose), min_daily_mg=fmt(low),
                           max_daily_mg=fmt(high), duration_hours=ratio(minutes, D("60")),
                           clean_prophylaxis=clean))
        if dose > high:
            alerts.append(dict(level="CRITICAL", code="DOSE_HIGH", target=key, message="日剂量高于参考上限"))
        elif dose < low:
            alerts.append(dict(level="WARNING", code="DOSE_LOW", target=key, message="日剂量低于参考下限"))
        if clean and minutes > window * D("60"):
            alerts.append(dict(level="CRITICAL", code="PROPHYLAXIS_LONG", target=key,
                               message=f"清洁切口预防用药超过 {fmt(window)} 小时"))
        groups.setdefault((patient, drug[:5]), []).append((start, end, key, drug))

    for group in groups.values():
        active = []
        for start, end, key, drug in sorted(group):
            active = [entry for entry in active if entry[0] >= start]
            for _, other, previous in active:
                code = "ATC5" if drug == previous else "ATC4"
                alerts.append(dict(level="CRITICAL", code="DUP_" + code, target=other + "/" + key,
                                   message=f"同一患者处方时间重叠，{code} 相同"))
            active.append((end, key, drug))
    return result


def calculate(data):
    fields(data, "agents wards", "policy prescriptions")
    agents = rows(data["agents"], "agents")
    if not 1 <= len(agents) <= 256:
        raise ValueError("药品目录需有 1 至 256 项")
    with localcontext() as ctx:
        # 每个 DDD 最多 18 位有效数字。通分后为汇总、交叉比较及展示留足位数。
        ctx.prec = 100 + 18 * len(agents)
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    config = data.get("policy", {})
    fields(config, "", " ".join(DEFAULTS))
    limits = {k: number(config.get(k, v), k, True) for k, v in DEFAULTS.items()}
    if limits["special_pct"] > HUNDRED or limits["window_hours"] not in (D("24"), D("48")):
        raise ValueError("特殊级占比或时限无效")
    catalog, common = {}, D("1")
    for a in data["agents"]:
        fields(a, "id who_ddd_grams special")
        key = token(a["id"])
        if key in catalog or type(a["special"]) is not bool:
            raise ValueError("药品重复或特殊级标志无效")
        ddd = number(a["who_ddd_grams"], "who_ddd_grams", True)
        catalog[key] = (ddd, a["special"])
        common *= ddd
    factors = {key: common / ddd for key, (ddd, _) in catalog.items()}
    alerts = []

    def summary(key, kind, days, amounts):
        total = special = ZERO
        details = []
        for agent, grams in amounts.items():
            ddd, restricted = catalog[agent]
            units = grams * factors[agent]
            total += units
            if restricted:
                special += units
            details.append(dict(id=agent, grams=fmt(grams), who_ddd_grams=fmt(ddd),
                                special=restricted, ddds=ratio(grams, ddd)))
        denominator = days * common
        if total * HUNDRED > limits[kind] * denominator:
            alerts.append(dict(level="CRITICAL", code="AUD_HIGH", target=key, message="AUD 超过拟议上限"))
        if special * HUNDRED > limits["special_pct"] * total:
            alerts.append(dict(level="WARNING", code="SPECIAL_HIGH", target=key,
                               message="特殊级 DDDs 占比超过拟议上限"))
        return dict(id=key, kind=kind, bed_days=fmt(days), agents=details,
                    ddds=ratio(total, common), aud=ratio(total * HUNDRED, denominator),
                    aud_limit=fmt(limits[kind]), special_pct=ratio(special * HUNDRED, total) if total else None)

    wards, seen, days = [], {"HOSPITAL"}, ZERO
    totals = dict.fromkeys(catalog, ZERO)
    for ward in rows(data["wards"], "wards"):
        fields(ward, "id kind bed_days usage")
        key = unique(ward["id"], seen)
        kind = ward["kind"]
        count = number(ward["bed_days"], "bed_days", True)
        if kind not in ("general", "icu") or count != count.to_integral_value():
            raise ValueError("病区类型或床日无效")
        amounts = {}
        for item in rows(ward["usage"], "usage"):
            fields(item, "id grams")
            agent = token(item["id"])
            if agent not in catalog or agent in amounts:
                raise ValueError("病区药品未知或重复")
            amounts[agent] = number(item["grams"], "grams")
            totals[agent] += amounts[agent]
        days += count
        wards.append(summary(key, kind, count, amounts))
    if not wards:
        raise ValueError("至少需要一个病区")
    hospital = summary("HOSPITAL", "hospital", days, totals)
    checks = screen(data.get("prescriptions", []), alerts, limits["window_hours"])
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                limits={k: fmt(v) for k, v in limits.items()}, hospital=hospital,
                wards=wards, prescriptions=checks, alerts=alerts)


def build_demo_data():
    rx = dict(id="R1", patient="P1", atc5="J01AA01", start="2026-01-01T08:00",
              end="2026-01-02T09:00", daily_mg=500, unit="mg/day", min=250, max=500)
    return dict(agents=[dict(id="A", who_ddd_grams=2, special=False),
                        dict(id="B", who_ddd_grams=1, special=True)],
                wards=[dict(id="W1", kind="general", bed_days=100, usage=[dict(id="A", grams=60)]),
                       dict(id="W2", kind="icu", bed_days=50,
                            usage=[dict(id="A", grams=50), dict(id="B", grams=10)])],
                prescriptions=[rx, dict(rx, id="R2", atc5="J01AA02", unit="mg/kg/day",
                                        weight_kg=50, min=5, max=9, clean_prophylaxis=True)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"所有参考限值均为{POLICY}。",
             "，".join(f"{k}={v}" for k, v in r["limits"].items()), "", "## 预审提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['target']}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 使用强度（DDDs/100 床日）", "",
              "|范围|类型|床日|DDDs|AUD|上限|特殊级占比 (%)|", "|---|---|---:|---:|---:|---:|---:|"]
    scopes = [r["hospital"], *r["wards"]]
    for s in scopes:
        lines.append(f"|{s['id']}|{s['kind']}|{s['bed_days']}|{s['ddds']}|{s['aud']}|"
                     f"{s['aud_limit']}|{s['special_pct'] or '不适用'}|")
    lines += ["", "## 药品明细", "", "|范围|药品|用量 (g)|DDD (g)|特殊级|DDDs|", "|---|---|---:|---:|---|---:|"]
    for s in scopes:
        for a in s["agents"]:
            lines.append(f"|{s['id']}|{a['id']}|{a['grams']}|{a['who_ddd_grams']}|"
                         f"{'是' if a['special'] else '否'}|{a['ddds']}|")
    lines += ["", "## 处方预审", "", "|处方|ATC5|日剂量 (mg)|参考范围 (mg/日)|时长 (h)|清洁切口预防|",
              "|---|---|---:|---:|---:|---|"]
    for p in r["prescriptions"]:
        lines.append(f"|{p['id']}|{p['atc5']}|{p['daily_mg']}|{p['min_daily_mg']}–{p['max_daily_mg']}|"
                     f"{p['duration_hours']}|{'是' if p['clean_prophylaxis'] else '否'}|")
    if not r["prescriptions"]:
        lines.append("\n未提供处方。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(raw):
    if "e" in raw.lower():
        raise ValueError("不支持科学计数法")
    return number(raw, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=parse_number, parse_int=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
