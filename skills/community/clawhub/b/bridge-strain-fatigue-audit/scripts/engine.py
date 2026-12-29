#!/usr/bin/env python3
"""桥梁 SHM 摘要与 Miner 疲劳损伤筛查。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路/公路桥梁健康监测应变/挠度阈值超限与疲劳循环损伤（Miner 准则）审计器"
POLICY = "所有限值、曲线及分级均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作桥梁 SHM 数据辅助筛查，不构成最终审计或持证结构工程师检验签章。传感器异常时须复核关联结果。"
ZERO = D("0")
ONE = D("1")
WARN = D("0.80")


class SamplingConflict(ValueError):
    """各采样计数单独合法，但不能同时成立。"""


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须恰含字段 {names}")


def rows(value, required=True):
    if not isinstance(value, list) or len(value) > 10000 or (required and not value):
        raise ValueError("数组长度无效")
    return value


def number(value, signed=False, positive=False, integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError("十进制数超界")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError("仅接受普通十进制，整数部分最多 30 位，小数最多 12 位")
    n = D(value)
    if (not signed and n < ZERO) or (positive and n <= ZERO) or (integer and n != n.to_integral_value()):
        raise ValueError("数值符号或整数约束不符")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return number(raw, signed=True)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def parse(text):
    return json.loads(text, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def quotient(a, b):
    with localcontext() as ctx:
        ctx.prec = 34
        ctx.rounding = ROUND_HALF_UP
        return a / b


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def decimal_text(obj):
    if isinstance(obj, D):
        return plain(obj)
    if isinstance(obj, dict):
        return {k: decimal_text(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [decimal_text(v) for v in obj]
    return obj


def fatigue(data):
    fields(data, "C m elapsed_years design_years bins")
    c = number(data["C"], positive=True)
    m = number(data["m"], positive=True, integer=True)
    elapsed = number(data["elapsed_years"], positive=True)
    design = number(data["design_years"], positive=True)
    if m > D("12") or elapsed > design:
        raise ValueError("m 超过 12 或已用年限超过设计年限")
    total = last = ZERO
    bins = []
    for b in rows(data["bins"]):
        fields(b, "delta_mpa cycles")
        delta = number(b["delta_mpa"], positive=True)
        count = number(b["cycles"], integer=True)
        if delta <= last:
            raise ValueError("应力范围须严格递增")
        last = delta
        power = delta ** m
        term = count * power
        total += term
        bins.append(dict(delta_mpa=delta, cycles=count, allowable_cycles=quotient(c, power),
                         damage=quotient(term, c)))
    # 共用分母 C，逐箱除法的尾差不进入累计及阈值判定。
    level = "CRITICAL" if total >= c else "WARN" if total >= WARN * c else "OK"
    life = max(ZERO, c - total) * elapsed / total if total else None
    remaining = design - elapsed
    return dict(C=c, m=m, elapsed_years=elapsed, design_years=design, bins=bins,
                numerator=total, damage=quotient(total, c), level=level,
                fatigue_years=quotient(life, ONE) if total else None,
                remaining_years=quotient(min(remaining, life), ONE) if total else remaining)


def calculate(data):
    with localcontext() as ctx:
        # (30+12) × 13 位乘积及最多一万项累加，保留完整分子。
        ctx.prec = 600
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "spans gauges cables fatigue sensors")
    checks = []
    seen = set()

    def records(key, names):
        for row in rows(data[key], key != "cables"):
            fields(row, "id " + names)
            ident = row["id"]
            if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", ident):
                raise ValueError("标识无效")
            if ident in seen:
                raise ValueError("标识重复")
            seen.add(ident)
            yield ident, row

    def check(ident, metric, value, limit, upper=None, severity="CRITICAL", divisor=None):
        if upper is not None and upper <= limit:
            raise ValueError("三级限值须大于二级限值")
        # 用原始分子交叉相乘判级，仅对报告中的商舍入。
        scale = ONE if divisor is None else divisor
        exceeded = abs(value) > limit * scale
        grade = None
        if exceeded and upper is not None:
            grade = "III" if abs(value) > upper * scale else "II"
        displayed = value if divisor is None else quotient(value, divisor)
        checks.append(dict(id=ident, metric=metric, value=displayed, limit=limit,
                           upper=upper, grade=grade, level=severity if exceeded else "OK"))

    for ident, r in records("spans", "span_mm ratio live_mm"):
        span = number(r["span_mm"], positive=True)
        ratio = number(r["ratio"], positive=True)
        if ratio <= ONE:
            raise ValueError("跨径比分母须大于 1")
        live = number(r["live_mm"], signed=True)
        check(ident, "挠度(mm)", live * ratio, span)
        checks[-1].update(value=live, limit=quotient(span, ratio))

    for ident, r in records("gauges", "material E_mpa raw_ue temp_delta_c alpha_ue_c tension_mpa compression_mpa"):
        if r["material"] not in ("steel", "concrete"):
            raise ValueError("材料应为 steel 或 concrete")
        strain = number(r["raw_ue"], signed=True) - number(
            r["temp_delta_c"], signed=True) * number(r["alpha_ue_c"])
        numerator = number(r["E_mpa"], positive=True) * strain
        tension = number(r["tension_mpa"], positive=True)
        compression = number(r["compression_mpa"], positive=True)
        check(ident, r["material"] + "应力(MPa)", numerator,
              tension if numerator >= ZERO else compression, divisor=D("1000000"))
        checks[-1]["strain_ue"] = strain

    for ident, r in records("cables", "left_kn right_kn grade2_pct grade3_pct"):
        a, b = number(r["left_kn"]), number(r["right_kn"])
        low, high = number(r["grade2_pct"], positive=True), number(r["grade3_pct"], positive=True)
        if not a + b or high > D("200"):
            raise ValueError("索力均值须为正，限值不得超过 200%")
        check(ident, "索力偏差(%)", abs(a - b) * D("200"), low, high, divisor=a + b)

    for ident, r in records("sensors", "expected received same_run stuck_limit gap_s gap_limit_s drift_ue drift_limit_ue"):
        expected = number(r["expected"], positive=True, integer=True)
        received = number(r["received"], integer=True)
        run = number(r["same_run"], integer=True)
        stuck = number(r["stuck_limit"], positive=True, integer=True)
        if received > expected or run > received or bool(received) != bool(run):
            raise SamplingConflict("采样计数冲突")
        check(ident, "缺测(次)" if received else "离线缺测(次)", expected - received, ZERO,
              severity="WARN" if received else "CRITICAL")
        check(ident, "间断(s)", number(r["gap_s"]), number(r["gap_limit_s"]), severity="WARN")
        drift_limit = number(r["drift_limit_ue"], positive=True)
        if received:
            check(ident, "恒值(次)", run, stuck, severity="WARN")
            check(ident, "温补漂移(με)", number(r["drift_ue"], signed=True), drift_limit, severity="WARN")
        elif r["drift_ue"] is not None:
            raise ValueError("离线传感器无漂移读数，应填 null")

    result = fatigue(data["fatigue"])
    levels = {x["level"] for x in checks + [result]}
    level = next(x for x in ("CRITICAL", "WARN", "OK") if x in levels)
    return decimal_text(dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                             level=level, checks=checks, fatigue=result))


def demo():
    return dict(spans=[dict(id="L1", span_mm=60000, ratio=600, live_mm=-101)],
                gauges=[dict(id="G1", material="steel", E_mpa=200000, raw_ue=520,
                             temp_delta_c=10, alpha_ue_c=12, tension_mpa=120, compression_mpa=100)],
                cables=[dict(id="P1", left_kn=1100, right_kn=900, grade2_pct=10, grade3_pct=15)],
                sensors=[dict(id="S1", expected=600, received=590, same_run=3, stuck_limit=30,
                              gap_s=10, gap_limit_s=5, drift_ue=-6, drift_limit_ue=5)],
                fatigue=dict(C=1000000000000, m=3, elapsed_years=20, design_years=100,
                             bins=[dict(delta_mpa=50, cycles=800000), dict(delta_mpa=100, cycles=700000)]))


def markdown(r):
    f = r["fatigue"]
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", f"## 综合等级 {r['level']}", "",
             "|标识|指标|值|限值|三级限值|温补应变(με)|分级|结果|", "|---|---|---:|---:|---:|---:|---|---|"]
    for x in r["checks"]:
        lines.append(f"|`{x['id']}`|" + "|".join(x.get(k) or "—" for k in
                     ("metric", "value", "limit", "upper", "strain_ue", "grade", "level")) + "|")
    lines += ["", f"## Miner 损伤 {f['level']}", "",
              f"C = {f['C']}，m = {f['m']}，累计 D = {f['damage']}。",
              f"已用 {f['elapsed_years']} 年，设计 {f['design_years']} 年。按历史均速推算，"
              f"疲劳余年 {f['fatigue_years'] or '无法估算'}，设计期内剩余 {f['remaining_years']} 年。",
              "", "|应力范围(MPa)|循环数|允许循环数|损伤|", "|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(b.values()) + "|" for b in f["bins"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, action="append", dest="inputs", metavar="PATH")
    source.add_argument("--demo", action="count", default=0)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    if args.demo > 1 or (args.inputs and len(args.inputs) > 1):
        parser.error("输入来源只能指定一次，请选择 --demo 或 --input 路径")
    try:
        report = calculate(demo() if args.demo else parse(args.inputs[0].read_text(encoding="utf-8-sig")))
    except SamplingConflict as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
