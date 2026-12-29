#!/usr/bin/env python3
"""换电站离线事件回放与候选库存测算。"""

import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "换电站电池周转与排队测算"
POLICY = "全部调度规则及阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须经专业复核，不构成最终审计或配置结论。"
ZERO = D(0)
KEYS = "bays chargers swap_minutes charge_minutes close_minute max_wait max_unserved"
LIMIT = D("1000000000000000")


def token(raw):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:[.][0-9]{1,6})?", raw) or len(raw) > 24:
        raise ValueError("仅接受普通十进制数，最多六位小数")
    return D(raw)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def number(value, key, *, integer=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    n = token(str(value))
    if not ZERO <= n <= LIMIT or (positive and not n) or (integer and n != n.to_integral_value()):
        raise ValueError(f"{key} 数值范围或整数要求不符")
    return n if n else ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段必须为 {names}")


def events(rows, name, seen, close):
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError(f"{name} 需为至多一万条的数组")
    result = []
    previous = ZERO
    for row in rows:
        fields(row, "id minute")
        label = row["id"]
        if (not isinstance(label, str) or not 1 <= len(label) <= 64
                or not label.isprintable() or label.strip() != label or label in seen):
            raise ValueError(f"{name} 标识无效或重复")
        seen.add(label)
        minute = number(row["minute"], "minute")
        if not previous <= minute <= close:
            raise ValueError(f"{name} 时间逆序或超过截止时刻")
        result.append((minute, label))
        previous = minute
    return result


def validate(data):
    fields(data, KEYS + " candidates arrivals returns")
    params = {k: number(data[k], k, integer=k in ("bays", "chargers", "max_unserved"),
                        positive=not k.startswith("max_")) for k in KEYS.split()}
    seen = set()
    arrivals = events(data["arrivals"], "arrivals", seen, params["close_minute"])
    returns = events(data["returns"], "returns", seen, params["close_minute"])
    if not arrivals or params["max_unserved"] > len(arrivals):
        raise ValueError("需有到站车辆且未服务上限不得超过需求量")
    counts = data["candidates"]
    if not isinstance(counts, list) or not 1 <= len(counts) <= 100:
        raise ValueError("候选数组需有 1 至 100 项")
    packs = [number(v, "candidates", integer=True, positive=True) for v in counts]
    if len(set(packs)) != len(packs) or min(packs) < len(returns):
        raise ValueError("候选重复或总库存小于预登记归还量")
    return params, arrivals, returns, sorted(packs)


def replay(p, arrivals, returns, count, trace=False):
    # 等时长、先到先服务，因此工位释放和充电完成各自保持有序。
    bays, chargers = deque(), deque()
    pending, swaps = deque(returns), deque()
    ready = count - D(len(returns))
    vehicles, charges = [], []
    peak = served = ZERO

    def charge_next():
        external = pending and (not swaps or pending[0][0] <= swaps[0][0])
        minute, label = (pending if external else swaps).popleft()
        free = chargers.popleft() if len(chargers) == p["chargers"] else ZERO
        start = max(minute, free)
        end = start + p["charge_minutes"]
        chargers.append(end)
        if trace:
            charges.append(dict(id=label, source="return" if external else "swap",
                                returned=minute, start=start, end=end))
        return end

    last = ZERO
    for minute, label in arrivals:
        free = bays.popleft() if len(bays) == p["bays"] else ZERO
        if ready:
            ready -= 1
            available = ZERO
        else:
            # 仅在需要下一块满电包时合并两条归还流。
            available = charge_next()
        start = max(last, minute, free, available)
        end = start + p["swap_minutes"]
        if end > p["close_minute"]:
            break  # 后续到站不早于本车，且服务时长相同
        last = start
        bays.append(end)
        swaps.append((end, label))
        wait = start - minute
        peak = max(peak, wait)
        served += 1
        if trace:
            vehicles.append(dict(id=label, arrival=minute, start=start, end=end, wait=wait))

    if trace:
        for minute, label in arrivals[len(vehicles):]:
            vehicles.append(dict(id=label, arrival=minute, start=None, end=None, wait=None))
        while pending or swaps:
            charge_next()
    missed = D(len(arrivals)) - served
    reasons = []
    if peak > p["max_wait"]:
        reasons.append("WAIT_LIMIT")
    if missed > p["max_unserved"]:
        reasons.append("UNSERVED_LIMIT")
    summary = dict(packs=count, served=served, unserved=missed, max_wait=peak,
                   feasible=not reasons, violations=reasons)
    return summary, vehicles, charges


def clean(value):
    if isinstance(value, D):
        return format(value.normalize(), "f") if value else "0"
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        params, arrivals, returns, counts = validate(data)
        results = [replay(params, arrivals, returns, c)[0] for c in counts]
        best = next((r["packs"] for r in results if r["feasible"]), None)
        selected = best if best is not None else counts[-1]
        summary, vehicles, charges = replay(params, arrivals, returns, selected, True)
        alerts = []
        if best is None:
            alerts.append(dict(level="CRITICAL", code="NO_FEASIBLE_CANDIDATE",
                               message="候选均超限，请复核库存、工位及充电能力。"))
        elif summary["unserved"]:
            alerts.append(dict(level="WARNING", code="UNSERVED",
                               message="最小达标方案仍有未服务车辆。"))
        return clean(dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, parameters=params,
                          candidates=results, minimum_packs=best, replay_packs=selected,
                          vehicles=vehicles, charges=charges, alerts=alerts))


def build_demo_data():
    return dict(bays=2, chargers=1, swap_minutes=4, charge_minutes=30, close_minute=45,
                max_wait=5, max_unserved=0, candidates=[2, 3],
                arrivals=[dict(id=f"V{i}", minute=t) for i, t in enumerate([0, 1, 3, 8, 12])],
                returns=[dict(id="R0", minute=2)])


def escape(label):
    return re.sub(r"([^\w ])", r"\\\1", label)


def render_markdown(r):
    p = r["parameters"]
    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "",
             f"工位 {p['bays']}，充电机 {p['chargers']}。时间单位为分钟。",
             f"换电 {p['swap_minutes']}，充电 {p['charge_minutes']}，截止 {p['close_minute']}，"
             f"等待上限 {p['max_wait']}，未服务上限 {p['max_unserved']} 辆。", "",
             "## 候选测算", "", f"最小达标包数：{r['minimum_packs'] or '无'}", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    lines += ["", "|总包数|已服务|未服务|最大等待|超限项|", "|---:|---:|---:|---:|---|"]
    for c in r["candidates"]:
        lines.append(f"|{c['packs']}|{c['served']}|{c['unserved']}|{c['max_wait']}|"
                     f"{'、'.join(c['violations']) or '达标'}|")
    lines += ["", f"## {r['replay_packs']} 包回放（— 表示未服务）", "",
              "|车辆|到站|开始|结束|等待|", "|---|---:|---:|---:|---:|"]
    for v in r["vehicles"]:
        lines.append(f"|{escape(v['id'])}|{v['arrival']}|{v['start'] or '—'}|"
                     f"{v['end'] or '—'}|{v['wait'] or '—'}|")
    lines += ["", "## 充电排程（含跨截止时刻任务）", "",
              "|标识|来源|归还|开始|完成|", "|---|---|---:|---:|---:|"]
    for c in r["charges"]:
        source = "预登记" if c["source"] == "return" else "换电"
        lines.append(f"|{escape(c['id'])}|{source}|{c['returned']}|{c['start']}|{c['end']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="离线 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

