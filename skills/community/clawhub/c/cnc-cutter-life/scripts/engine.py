#!/usr/bin/env python3
"""数控刀具寿命与换刀成本，离线实测前缀回放。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数控刀具寿命与换刀成本"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须经专业人员复核，不作为最终审计结论或机床操作指令。"
ZERO = D("0")


def number(value, key, *, positive=False, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 格式错误，最多18位整数和6位小数")
    n = D(raw)
    if n < ZERO or (positive and not n) or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 范围或件数无效")
    return n or ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("禁止科学计数法")
    number(raw, "JSON")
    # 保留原始小数位，避免小数转换后改变输入格式。
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def rows(value, key, limit):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError(f"{key} 需要 1 至 {limit} 条记录")
    return value


def identifier(value, key):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff-]{0,63}", value):
        raise ValueError(f"{key} 标识无效")
    return value


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def history(edges, intervals):
    exposure = []
    samples = {t: [] for t in intervals}
    seen = set()
    for edge in rows(edges, "edges", 500):
        fields(edge, "edge_id history")
        name = identifier(edge["edge_id"], "edge_id")
        if name in seen:
            raise ValueError("edge_id 重复")
        seen.add(name)
        last = peak = good = bad = ZERO
        by_material = {}
        for row in rows(edge["history"], "history", 5000):
            fields(row, "material end_min wear_mm parts scrap")
            mat = identifier(row["material"], "material")
            end = number(row["end_min"], "end_min", positive=True)
            wear = number(row["wear_mm"], "wear_mm")
            parts = number(row["parts"], "parts", positive=True, count=True)
            scrap = number(row["scrap"], "scrap", count=True)
            if end <= last or scrap > parts:
                raise ValueError(f"{name} 累计时间须递增，废品不得超过本批加工数")
            by_material[mat] = by_material.get(mat, ZERO) + (end - last)
            last = end
            peak = max(peak, wear)
            good += parts - scrap
            bad += scrap
            if end in samples:
                samples[end].append((name, peak, good, bad))
        exposure.extend(dict(edge_id=name, material=m, cutting_min=plain(t))
                        for m, t in by_material.items())
    return exposure, samples


def calculate(data):
    with localcontext() as ctx:
        # 三个最多18位整数相乘，另留汇总位和单位成本比较所需精度。
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        fields(data, "edge_cost scrap_cost change_min downtime_rate wear_limit_mm intervals_min edges")
        edge, scrap, minutes, rate = (
            number(data[k], k) for k in ("edge_cost", "scrap_cost", "change_min", "downtime_rate"))
        limit = number(data["wear_limit_mm"], "wear_limit_mm", positive=True)
        times = [number(t, "intervals_min", positive=True)
                 for t in rows(data["intervals_min"], "intervals_min", 100)]
        if len(set(times)) != len(times):
            raise ValueError("候选间隔重复")
        exposure, samples = history(data["edges"], times)
        cycles = D(len(data["edges"]))
        tooling = cycles * edge
        downtime = cycles * minutes * rate
        ranked = []
        alerts = []
        for t in sorted(times):
            group = samples[t]
            if len(group) != len(data["edges"]):
                raise ValueError(f"{plain(t)} 分钟缺少部分刃口实测点")
            accepted = rejected = peak = ZERO
            critical = False
            for name, wear, good, bad in group:
                accepted += good
                rejected += bad
                peak = max(peak, wear)
                if wear >= limit:
                    critical |= wear > limit
                    alerts.append(dict(interval_min=plain(t), edge_id=name,
                                       level="CRITICAL" if wear > limit else "WARN",
                                       code="WEAR_OVER" if wear > limit else "WEAR_AT",
                                       peak_mm=plain(wear)))
            if not accepted:
                critical = True
                alerts.append(dict(interval_min=plain(t), edge_id=None, level="CRITICAL",
                                   code="NO_ACCEPTED", peak_mm=None))
            loss = rejected * scrap
            total = tooling + loss + downtime
            unit = total / accepted if accepted else None
            row = dict(interval_min=plain(t), peak_mm=plain(peak), accepted=plain(accepted),
                       scrap=plain(rejected), tooling=money(tooling), scrap_loss=money(loss),
                       downtime=money(downtime), total=money(total),
                       per_accepted=money(unit) if accepted else None,
                       level="CRITICAL" if critical else "WARN" if peak == limit else "OK")
            ranked.append(((unit is None, unit, t), row))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, wear_limit_mm=plain(limit),
                    cycles=plain(cycles), exposure=exposure,
                    ranking=[row for _, row in sorted(ranked)], alerts=alerts)


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"规则与参数均为{POLICY}。磨损限值 {r['wear_limit_mm']} mm，每方案 {r['cycles']} 个刃口周期。",
             "", "## 刃口全历史切削暴露", "", "|刃口|材料|分钟|", "|---|---|---:|"]
    for item in r["exposure"]:
        lines.append("|{edge_id}|{material}|{cutting_min}|".format(**item))
    lines += ["", "## 单件成本排序（元，严重告警方案仅供对照）", "",
              "|间隔分钟|峰值 mm|合格|废品|刀具|废品损失|停机|合计|每合格件|状态|",
              "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in r["ranking"]:
        lines.append("|" + "|".join(v if v is not None else "不可计算" for v in row.values()) + "|")
    lines += ["", "## 风险提示", ""]
    if not r["alerts"]:
        lines.append("无预警。")
    for a in r["alerts"]:
        reason = "无合格件" if not a["edge_id"] else (
            f"刃口 {a['edge_id']} 峰值 {a['peak_mm']} mm " +
            ("超过限值" if a["code"] == "WEAR_OVER" else "达到限值"))
        lines.append(f"- **{a['level']}** {a['interval_min']} 分钟，{reason}")
    return "\n".join(lines)


def demo():
    return dict(edge_cost=36, scrap_cost=15, change_min=4, downtime_rate="2.5",
                wear_limit_mm="0.3", intervals_min=[20, 40, 60],
                edges=[dict(edge_id="E1", history=[
                    dict(material="钢A", end_min=20, wear_mm="0.12", parts=24, scrap=0),
                    dict(material="钢B", end_min=40, wear_mm="0.30", parts=20, scrap=1),
                    dict(material="钢A", end_min=60, wear_mm="0.38", parts=24, scrap=6)])])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="离线 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
