#!/usr/bin/env python3
"""束搜索候选扩展计算量核算。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "束搜索候选扩展计算量核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
ZERO = D(0)
ONE = D(1)


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,64}(?:\.[0-9]{1,64})?", raw):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 64 位")
    n = D(raw)
    return n.to_integral_value() if n == n.to_integral_value() else n


def count(value, key, minimum=ONE):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为整数")
    n = token(str(value))
    if n < minimum or n != n.to_integral_value():
        raise ValueError(f"{key} 须为不小于 {minimum} 的整数")
    return n or ZERO


def fmt(n):
    return str(n.quantize(ONE, rounding=ROUND_HALF_UP))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(items, key):
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 须为非空数组")
    return items


def identifier(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(unicodedata.category(c) in {"Cc", "Cs", "Zl", "Zp"} for c in value)):
        raise ValueError("ID 须为无首尾空白、控制符或换行符的非空字符串")
    return value


def expand(candidates, live, seen, width, vocab, remaining):
    # 即使提前停止选取，也校验本步输入的整个排名前缀。
    usage = dict.fromkeys(live, ZERO)
    selected, finished = [], []
    ranked = scanned = ZERO
    for row in rows(candidates, "candidates"):
        fields(row, "rank id parent terminal")
        ranked += ONE
        if count(row["rank"], "rank") != ranked:
            raise ValueError("排名须按输入顺序从 1 连续递增")
        cid, parent = identifier(row["id"]), identifier(row["parent"])
        if cid in seen:
            raise ValueError("候选 ID 重复或占用 ROOT")
        seen.add(cid)
        if parent not in usage:
            raise ValueError("父节点过期或不存在")
        usage[parent] += ONE
        if usage[parent] > vocab:
            raise ValueError("单个父节点的候选数超过词表大小")
        if not isinstance(row["terminal"], bool):
            raise ValueError("terminal 须为布尔值")
        if D(len(selected)) == width or D(len(finished)) == remaining:
            continue
        scanned += ONE
        if row["terminal"]:
            finished.append(cid)
        else:
            selected.append(cid)

    scored = D(len(live)) * vocab
    if D(len(finished)) == remaining:
        selected.clear()  # 达到配额，不再为下一步保留任何父节点。
    elif D(len(selected)) < width and ranked < scored:
        raise ValueError("排名不完整，无法确定下一束")
    retained = D(len(selected)) + D(len(finished))
    return dict(parents=fmt(D(len(live))), scored=fmt(scored), ranked=fmt(ranked),
                scanned=fmt(scanned), returned_ids=finished, next_live_ids=selected,
                retained=fmt(retained), discarded=fmt(scored - retained))


def calculate(data):
    with localcontext() as ctx:
        # 输入最多 64 位，乘积及跨步累加预留额外位数。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "beam_width vocab_size requested_returns steps", "logit_budget")
    width = count(data["beam_width"], "beam_width")
    vocab = count(data["vocab_size"], "vocab_size")
    quota = count(data["requested_returns"], "requested_returns")
    if quota > width:
        raise ValueError("请求返回数不能超过束宽")
    budget = count(data["logit_budget"], "logit_budget", ZERO) if "logit_budget" in data else None
    live, seen = ["ROOT"], {"ROOT"}
    returned, details, alerts = [], [], []
    totals = dict.fromkeys(("scored", "ranked", "scanned", "retained", "discarded"), ZERO)
    for step in rows(data["steps"], "steps"):
        if not live:
            raise ValueError("搜索停止后仍有步骤")
        fields(step, "step candidates")
        index = D(len(details)) + ONE
        if count(step["step"], "step") != index:
            raise ValueError("步骤须从 1 连续递增")
        result = expand(step["candidates"], live, seen, width, vocab, quota - D(len(returned)))
        details.append(dict(step=fmt(index), **result))
        live = result["next_live_ids"]
        returned.extend(result["returned_ids"])
        for key in totals:
            totals[key] += D(result[key])

    if D(len(returned)) == quota:
        stop = "QUOTA"
    elif not live:
        stop = "EXHAUSTED"
        alerts.append(dict(level="CRITICAL", code="RETURN_SHORTFALL", message="候选耗尽，返回数不足"))
    else:
        stop = "TRACE_END"
        alerts.append(dict(level="WARNING", code="TRACE_END", message="记录结束，仍有活跃节点且未达配额"))
    if budget is not None and totals["scored"] > budget:
        alerts.append(dict(level="CRITICAL", code="OVER_BUDGET", message="累计 logits 超过拟议预算"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, beam_width=fmt(width),
                vocab_size=fmt(vocab), requested_returns=fmt(quota),
                logit_budget=None if budget is None else fmt(budget), stop=stop,
                returned_ids=returned, steps=details, alerts=alerts,
                totals={k: fmt(v) for k, v in totals.items()})


def build_demo_data():
    return dict(beam_width=2, vocab_size=32000, requested_returns=2, logit_budget=90000,
                steps=[dict(step=1, candidates=[
                    dict(rank=1, id="A", parent="ROOT", terminal=False),
                    dict(rank=2, id="B", parent="ROOT", terminal=False)]),
                       dict(step=2, candidates=[
                    dict(rank=1, id="C", parent="B", terminal=True),
                    dict(rank=2, id="D", parent="A", terminal=False),
                    dict(rank=3, id="E", parent="A", terminal=True)])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             f"束宽 {r['beam_width']}，词表 {r['vocab_size']}，拟议预算 {r['logit_budget'] or '未设置'}。",
             f"已返回 {len(r['returned_ids'])} / {r['requested_returns']}，停止原因 {r['stop']}。",
             "", "## 逐步核算", "", "|步|活跃父节点|计分 logits|列出|扫描|新增返回|下一束|保留|丢弃|",
             "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in r["steps"]:
        lines.append(f"|{s['step']}|{s['parents']}|{s['scored']}|{s['ranked']}|{s['scanned']}|"
                     f"{len(s['returned_ids'])}|{len(s['next_live_ids'])}|{s['retained']}|{s['discarded']}|")
    t = r["totals"]
    lines += ["", f"累计计分 {t['scored']} = 保留 {t['retained']} + 丢弃 {t['discarded']}。",
              "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=token, parse_float=token,
            parse_constant=token, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
