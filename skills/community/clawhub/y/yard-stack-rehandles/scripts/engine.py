#!/usr/bin/env python3
"""堆场提箱倒箱次数模拟。"""

import argparse
import json
import re
import string
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "堆场提箱倒箱次数模拟"
POLICY = "堆高上限及吊次单价均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助模拟，须人工复核，不构成最终审计结论或作业指令。"
ZERO = D("0")
ONE = D("1")
MARKDOWN_ESCAPES = str.maketrans({c: "\\" + c for c in string.punctuation})


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    if isinstance(value, D):
        if not value.is_finite() or not -64 <= value.as_tuple().exponent <= 0:
            raise ValueError("数值精度无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,64}(?:\.[0-9]{1,64})?", raw):
        raise ValueError("须用普通十进制，整数及小数部分各最多 64 位")
    n = D(raw)
    if n < ZERO:
        raise ValueError("数值不得为负")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError("标识不得为空、含控制字符或首尾空白")
    return value


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象字段应为 {keys}")


def validate(data):
    fields(data, "stacks retrievals lift_rates")
    if not isinstance(data["lift_rates"], dict) or not data["lift_rates"]:
        raise ValueError("lift_rates 须为非空对象")
    rates = {identifier(k): number(v) for k, v in data["lift_rates"].items()}
    for key in ("stacks", "retrievals"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    yard, caps, locations, classes = {}, {}, {}, {}
    for stack in data["stacks"]:
        fields(stack, "id cap boxes")
        sid = identifier(stack["id"])
        cap = number(stack["cap"])
        if sid in yard or cap < ONE or cap != cap.to_integral_value():
            raise ValueError("堆栈编号重复或上限不是正整数")
        boxes = stack["boxes"]
        if not isinstance(boxes, list) or D(len(boxes)) > cap:
            raise ValueError("boxes 必须为数组且不得超高")
        yard[sid], caps[sid] = [], cap
        for box in boxes:
            fields(box, "id class")
            bid, kind = identifier(box["id"]), identifier(box["class"])
            if bid in locations or kind not in rates:
                raise ValueError("箱号重复或箱类缺少单价")
            yard[sid].append(bid)
            locations[bid], classes[bid] = sid, kind
    requests = [identifier(v) for v in data["retrievals"]]
    if len(set(requests)) != len(requests):
        raise ValueError("提箱请求重复")
    return yard, caps, locations, classes, requests, rates


def plain(n):
    return format(n, "f").rstrip("0").rstrip(".") if n.as_tuple().exponent < 0 else format(n, "f")


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # 64 integer digits + 64 fractional digits + headroom for all list counts.
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return simulate(*validate(data))


def simulate(yard, caps, locations, classes, requests, rates):
    counts = dict.fromkeys(rates, ZERO)
    steps, alerts = [], []
    for target in requests:
        source = locations.get(target)
        moves = []
        status = "NOT_FOUND"
        if source is not None:
            stack = yard[source]
            while stack[-1] != target:
                candidates = ((D(len(boxes)), sid) for sid, boxes in yard.items()
                              if sid != source and D(len(boxes)) < caps[sid])
                dest = min(candidates, default=(None, None))[1]
                if dest is None:
                    status = "BLOCKED"
                    break
                blocker = stack.pop()
                yard[dest].append(blocker)
                locations[blocker] = dest
                kind = classes[blocker]
                counts[kind] += ONE
                moves.append(dict(box=blocker, kind=kind, to=dest))
            else:
                stack.pop()
                del locations[target]
                status = "RETRIEVED"
        if status != "RETRIEVED":
            alerts.append(dict(level="CRITICAL", code=status, target=target,
                               blocker=stack[-1] if status == "BLOCKED" else None))
        steps.append(dict(target=target, source=source, status=status, moves=moves))

    by_class, total = [], ZERO
    for kind in sorted(rates):
        amount = money(counts[kind] * rates[kind])
        total += D(amount)
        by_class.append(dict(kind=kind, rate=plain(rates[kind]), lifts=str(counts[kind]),
                             amount=amount))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts, steps=steps,
                by_class=by_class, extra_lifts=str(sum(counts.values(), ZERO)),
                total_cost=money(total), final_stacks=yard)


def escape(value):
    return value.translate(MARKDOWN_ESCAPES)


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"额外倒箱 **{r['extra_lifts']}** 次，合计 **{r['total_cost']}** 元。",
             "", "## 风险提示", ""]
    for alert in r["alerts"]:
        reason = ("无可用堆位，挡箱 " + escape(alert["blocker"])
                  if alert["code"] == "BLOCKED" else "未找到目标箱")
        lines.append(f"- **CRITICAL** {alert['code']} · {escape(alert['target'])} · {reason}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 分类费用", "", "|箱类|元/次|倒箱次数|金额（元）|", "|---|---:|---:|---:|"]
    for row in r["by_class"]:
        lines.append(f"|{escape(row['kind'])}|{row['rate']}|{row['lifts']}|{row['amount']}|")
    lines += ["", "## 提箱及倒箱顺序", ""]
    for step in r["steps"]:
        source = escape(step["source"] or "未知")
        lines.append(f"- {escape(step['target'])}（来源 {source}）· {step['status']}")
        for move in step["moves"]:
            lines.append(f"  - {escape(move['box'])}（{escape(move['kind'])}）→ {escape(move['to'])}")
    lines += ["", "## 最终堆位（底 → 顶）", ""]
    for sid, boxes in r["final_stacks"].items():
        line = f"- {escape(sid)}（剩余 {len(boxes)} 箱）"
        if boxes:
            line += "　" + " → ".join(map(escape, boxes))
        lines.append(line)
    return "\n".join(lines)


def demo():
    return {"stacks": [
        {"id": "A", "cap": 4, "boxes": [{"id": k, "class": "普"} for k in ("a", "b", "c", "d")]},
        {"id": "B", "cap": 2, "boxes": [{"id": "e", "class": "普"}, {"id": "f", "class": "冷"}]},
        {"id": "C", "cap": 1, "boxes": []}],
        "retrievals": ["e", "a"], "lift_rates": {"普": "12.50", "冷": "20.005"}}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
