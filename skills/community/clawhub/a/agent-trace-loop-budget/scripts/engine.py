#!/usr/bin/env python3
"""串行 Agent 执行轨迹分析。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "AI Agent 工具调用链死循环检测、Token 成本归因与端到端延迟瓶颈剖析器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助分析，不构成最终审计或结算依据。"
KEYS = ("prompt", "cached_prompt", "completion", "reasoning")
ZERO = D(0)
DEFAULTS = dict(max_steps=100, max_depth=8, repeat_limit=3, error_limit=3,
                backoff_ms=100, budget="1", sla_ms=30000)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("标识符无效")
    return value


def literal(s):
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,18})?", s):
        raise ValueError("需要普通十进制数，整数及小数部分各最多18位")
    return D(s)


def number(value, key, minimum=ZERO, whole=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 类型错误")
    n = value if isinstance(value, D) else literal(str(value))
    if (not n.is_finite() or n.adjusted() >= 18 or n.as_tuple().exponent < -18
            or n < minimum or (whole and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值越界或非整数")
    return n or ZERO


def vector(obj, whole):
    fields(obj, KEYS)
    return {k: number(obj[k], k, whole=whole) for k in KEYS}


def canonical(v, depth=0):
    """带类型标签，避免布尔与数字、数组与对象发生等值碰撞。"""
    if depth > 32:
        raise ValueError("args 嵌套过深")
    if isinstance(v, dict):
        return ("map", tuple((k, canonical(v[k], depth + 1)) for k in sorted(v)))
    if isinstance(v, list):
        return ("list", tuple(canonical(x, depth + 1) for x in v))
    if type(v) is int or isinstance(v, D):
        return ("number", D(v))
    return (type(v).__name__, v)


def parse_steps(rows, prices):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 2000:
        raise ValueError("steps 须含 1 至 2000 步")
    seen = set()
    previous = ZERO
    steps = []
    common = ("id", "agent", "depth", "kind", "status", "start_ms", "end_ms")
    for row in rows:
        if not isinstance(row, dict) or row.get("kind") not in ("llm", "tool"):
            raise ValueError("kind 应为 llm 或 tool")
        llm = row["kind"] == "llm"
        extra = ("model", "ttft_ms", "tokens") if llm else ("tool_name", "args")
        fields(row, common + extra, ("retry",))
        sid = label(row["id"])
        if sid in seen:
            raise ValueError("重复步骤 ID")
        seen.add(sid)
        retry = row.get("retry", False)
        if type(retry) is not bool or row["status"] not in ("ok", "error"):
            raise ValueError("retry 或 status 无效")
        start = number(row["start_ms"], "start_ms", previous)
        end = number(row["end_ms"], "end_ms", start)
        previous = end
        name = label(row["model" if llm else "tool_name"])
        ttft = cost = ZERO
        tokens = dict.fromkeys(KEYS, ZERO)
        signature = None
        if llm:
            if name not in prices:
                raise ValueError("缺少模型单价")
            ttft = number(row["ttft_ms"], "ttft_ms")
            if ttft > end - start:
                raise ValueError("TTFT 超过步骤耗时")
            tokens = vector(row["tokens"], True)
            cost = sum((tokens[k] * prices[name][k] for k in KEYS), ZERO) / D(1000000)
        else:
            if not isinstance(row["args"], dict):
                raise ValueError("args 必须是对象")
            signature = (name, canonical(row["args"]))
        reasons = ["error"] if row["status"] == "error" else []
        if retry:
            reasons.append("retry")
        steps.append(dict(id=sid, agent=label(row["agent"]), kind=row["kind"], name=name,
                          depth=number(row["depth"], "depth", whole=True), status=row["status"],
                          retry=retry, start_ms=start, end_ms=end, duration_ms=end-start,
                          ttft_ms=ttft, tokens=tokens, total_tokens=sum(tokens.values(), ZERO),
                          cost=cost, waste_reasons=reasons, signature=signature))
    return steps


def detect(steps, policy, alert):
    # Only adjacent calls in the same agent/depth are comparable. Intern signatures
    # once so the diagonal scan never repeatedly compares large argument trees.
    calls = []
    symbols = {}
    segment = 0
    owner = None
    errors = repeats = ZERO
    for i, step in enumerate(steps):
        current = (step["agent"], step["depth"])
        if current != owner:
            segment += 1
            owner = current
        signature = step.pop("signature")
        if signature is None:
            continue
        symbol = symbols.setdefault((segment, signature), len(symbols))
        prev = steps[calls[-1][0]] if calls else None
        same = calls and calls[-1][1] == symbol
        repeats = repeats + D(1) if same else D(1)
        if same:
            if repeats == policy["repeat_limit"]:
                alert("REPEAT", step)
            elif repeats == D(2):
                alert("REPEAT", step, "WARN")
            mark(steps, calls[-1][0], i, "loop")
        if step["status"] == "error":
            rapid = (prev and calls[-1][2] == segment and prev["name"] == step["name"]
                     and step["start_ms"] - prev["end_ms"] < policy["backoff_ms"])
            errors = errors + D(1) if rapid else D(1)
            if errors > D(1):
                mark(steps, calls[-1][0], i, "rapid_retry")
            if errors == policy["error_limit"]:
                alert("RETRY_STORM", step)
        else:
            errors = ZERO
        if len(calls) >= 2 and calls[-2][1] == symbol and not same:
            alert("PING_PONG", step, "WARN")
        calls.append((i, symbol, segment))

    # An uninterrupted run of p matches at offset p proves two identical blocks.
    # Record the shortest period per endpoint and merge overlapping waste ranges.
    periods = {}
    last_change = 0
    changes = []
    for j, call in enumerate(calls):
        if j and calls[j-1][1] != call[1]:
            last_change = j
        changes.append(last_change)
    ranges = {}
    for p in range(2, len(calls) // 2 + 1):
        run = 0
        for j in range(p, len(calls)):
            run = run + 1 if calls[j][1] == calls[j-p][1] else 0
            if run >= p and changes[j] > j-p+1:
                periods.setdefault(j, p)
                ranges[calls[j-p][0]] = calls[j][0]
    for j in sorted(periods):
        alert("CYCLE", steps[calls[j][0]], period=D(periods[j]))
    covered = -1
    for left, end in sorted(ranges.items()):
        mark(steps, max(covered, left), end, "loop")
        covered = max(covered, end)


def mark(steps, left, right, reason):
    for s in steps[left+1:right+1]:
        if reason not in s["waste_reasons"]:
            s["waste_reasons"].append(reason)


def bucket():
    return dict(tokens=dict.fromkeys(KEYS, ZERO), total_tokens=ZERO, cost=ZERO,
                wasted_tokens=dict.fromkeys(KEYS, ZERO), wasted_total=ZERO, wasted_cost=ZERO)


def accumulate(group, step):
    for k in KEYS:
        group["tokens"][k] += step["tokens"][k]
    group["total_tokens"] += step["total_tokens"]
    group["cost"] += step["cost"]
    if step["waste_reasons"]:
        for k in KEYS:
            group["wasted_tokens"][k] += step["tokens"][k]
        group["wasted_total"] += step["total_tokens"]
        group["wasted_cost"] += step["cost"]


def latency(steps, sla):
    times = sorted(s["duration_ms"] for s in steps)
    elapsed = steps[-1]["end_ms"] - steps[0]["start_ms"]
    parts = dict(ttft=sum((s["ttft_ms"] for s in steps), ZERO),
                 tool=sum((s["duration_ms"] for s in steps if s["kind"] == "tool"), ZERO),
                 overhead=elapsed - sum(times, ZERO))
    parts["generation"] = elapsed - sum(parts.values(), ZERO)
    shares = {k: (v * D(100) / elapsed).quantize(D("0.01"), rounding=ROUND_HALF_UP)
              if elapsed else ZERO for k, v in parts.items()}

    def percentile(q):
        position = D(len(times)-1) * D(q)
        i = int(position)
        return times[i] + (position - D(i)) * (times[min(i+1, len(times)-1)] - times[i])

    slowest = max(steps, key=lambda s: s["duration_ms"])
    return dict(elapsed_ms=elapsed, sla_met=elapsed <= sla, p50_ms=percentile(".50"),
                p90_ms=percentile(".90"), p99_ms=percentile(".99"), parts_ms=parts,
                shares_pct=shares, bottleneck_id=slowest["id"])


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("pricing", "steps"), ("policy",))
        config = data.get("policy", {})
        fields(config, (), DEFAULTS)
        policy = {}
        for k, default in DEFAULTS.items():
            low = 2 if k.endswith("_limit") else 1 if k == "max_steps" else 0
            policy[k] = number(config.get(k, default), k, D(low),
                               k in ("max_steps", "max_depth", "repeat_limit", "error_limit"))
        if not isinstance(data["pricing"], dict):
            raise ValueError("pricing 必须为对象")
        prices = {label(k): vector(v, False) for k, v in data["pricing"].items()}
        steps = parse_steps(data["steps"], prices)
        alerts = []

        def alert(code, step, level="CRITICAL", period=None):
            alerts.append(dict(level=level, code=code, step_id=step["id"], period=period))

        detect(steps, policy, alert)
        total = bucket()
        models, agents = {}, {}
        for i, s in enumerate(steps, 1):
            if D(i) == policy["max_steps"] + D(1):
                alert("MAX_STEPS", s)
            if s["depth"] > policy["max_depth"]:
                alert("MAX_DEPTH", s)
            if s["status"] == "error":
                alert("STEP_ERROR", s, "WARN")
            if total["cost"] <= policy["budget"] < total["cost"] + s["cost"]:
                alert("BUDGET", s)
            accumulate(total, s)
            accumulate(agents.setdefault(s["agent"], bucket()), s)
            if s["kind"] == "llm":
                accumulate(models.setdefault(s["name"], bucket()), s)
        timing = latency(steps, policy["sla_ms"])
        if not timing["sla_met"]:
            alert("SLA", steps[-1], "WARN")
        return dict(policy_tag=TAG, disclaimer=NOTICE, policy=policy, pricing=prices,
                    steps=steps, total=total, by_model=models, by_agent=agents,
                    latency=timing, alerts=alerts)


def fixed(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def render_markdown(r):
    t, a = r["latency"], r["total"]
    lines = [f"# {TITLE}", "", NOTICE, "", TAG + "　" +
             "，".join(f"{k}={fixed(v)}" for k, v in r["policy"].items()),
             "", "## 会话概览", "",
             f"合计 {fixed(a['total_tokens'])} Token，费用 {fixed(a['cost'])}，"
             f"疑似浪费 {fixed(a['wasted_total'])} Token，费用 {fixed(a['wasted_cost'])}。",
             "", f"端到端 {fixed(t['elapsed_ms'])} ms，SLA {'达标' if t['sla_met'] else '超时'}，"
             f"瓶颈步骤 {t['bottleneck_id']}。",
             "", " / ".join(f"P{q} {fixed(t[f'p{q}_ms'])} ms" for q in (50, 90, 99)), "",
             "，".join(f"{name} {fixed(t['parts_ms'][k])} ms（{fixed(t['shares_pct'][k])}%）"
                      for k, name in zip(t["parts_ms"], ("首字", "工具", "编排", "生成"))),
             "", "## 风险提示", ""]
    for item in r["alerts"]:
        suffix = f" 周期 {fixed(item['period'])}" if item["period"] else ""
        lines.append(f"- **{item['level']}** {item['code']} · {item['step_id']}{suffix}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 成本归因", "", "|维度|提示|缓存|输出|推理|费用|浪费 Token|浪费费用|",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for prefix, groups in (("模型", r["by_model"]), ("代理", r["by_agent"])):
        for name, group in groups.items():
            values = [*group["tokens"].values(), group["cost"], group["wasted_total"], group["wasted_cost"]]
            lines.append(f"|{prefix} {name}|" + "|".join(map(fixed, values)) + "|")
    lines += ["", "## 逐步明细", "", "|步骤|代理|类型|名称|耗时 ms|提示/缓存/输出/推理|费用|浪费原因|",
              "|---|---|---|---|---:|---|---:|---|"]
    for s in r["steps"]:
        counts = "/".join(map(fixed, s["tokens"].values()))
        lines.append(f"|{s['id']}|{s['agent']}|{s['kind']}|{s['name']}|{fixed(s['duration_ms'])}"
                     f"|{counts}|{fixed(s['cost'])}|{','.join(s['waste_reasons']) or '-'}|")
    return "\n".join(lines)


def demo():
    prices = dict(zip(KEYS, [2, "0.2", 6, 8]))
    rows = []
    for i, name in enumerate(("plan", "lookup", "plan", "lookup", "plan", "lookup")):
        start = D(i) * D(60)
        row = dict(id=f"s{i}", agent="root", depth=0, start_ms=start, end_ms=start+D(50))
        if name == "plan":
            row.update(kind="llm", status="ok", model="m", ttft_ms=12,
                       tokens=dict(zip(KEYS, [400, 100, 30, 10])))
        else:
            row.update(kind="tool", status="error", tool_name=name, args={"key": "item"})
        rows.append(row)
    return dict(pricing={"m": prices}, policy={"budget": "0.002", "sla_ms": 300}, steps=rows)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_float=literal,
                      parse_int=literal, parse_constant=literal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=fixed, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
