#!/usr/bin/env python3
"""离线复核密封反向竞价日志。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "采购反向竞价轮次与降幅核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，须经专业人员复核，不构成最终审计或授标意见。"
REASONS = {"EARLY": "未开轮", "LATE": "已截止", "DECREMENT": "降幅不足",
           "CLOSE_CONFLICT": "记录关轮时间与重建结果冲突",
           "NO_WINNER": "无有效报价", "INVALID_AWARD": "授标与有效赢家不符"}


def fields(row, names):
    if not isinstance(row, dict) or row.keys() != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def identifier(value, seen=None):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("标识符无效")
    if seen is not None:
        if value in seen:
            raise ValueError("标识符重复")
        seen.add(value)
    return value


def decimal_token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须用普通十进制，整数部分最多24位，小数最多12位")
    return D(raw)


def number(value, key, *, money=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型无效")
    n = value if isinstance(value, D) else decimal_token(str(value))
    if (not n.is_finite() or n.adjusted() >= 24 or n.as_tuple().exponent < -12
            or n < 0 or (positive and not n)):
        raise ValueError(f"{key} 超出范围")
    n = abs(n)
    rounded = n.quantize(D("0.01") if money else D("1"), rounding=ROUND_HALF_UP)
    if rounded != n:
        raise ValueError(f"{key} 金额须精确到分，时间须为整秒")
    return rounded


def price(row, key="price"):
    return number(row[key], key, money=True, positive=True)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def replay(row, base, leader, params, seen, previous_end, alerts):
    fields(row, "id open close closed_at bids")
    rid = identifier(row["id"], seen)
    start, close, recorded = (number(row[k], k) for k in ("open", "close", "closed_at"))
    if start <= previous_end or close <= start or recorded <= start:
        raise ValueError("轮次时间倒序或重叠")
    window, step = params["window"], params["extension"]
    if window > close - start:
        raise ValueError("触发窗口超过计划轮长")
    if not isinstance(row["bids"], list):
        raise ValueError("bids 须为数组")
    end = close
    ceiling = base - params["min_decrement"]
    events = []
    last = None
    best = None
    bidders = set()
    for bid in row["bids"]:
        fields(bid, "id bidder at price")
        bid_id = identifier(bid["id"], seen)
        bidder = identifier(bid["bidder"], bidders)
        at = number(bid["at"], "at")
        amount = price(bid)
        if last is not None and at < last:
            raise ValueError("轮内提交时间倒序")
        last = at
        reason = None
        extended = False
        if at < start:
            reason = "EARLY"
        elif at > end:
            reason = "LATE"
        elif amount > ceiling:
            reason = "DECREMENT"
        else:
            # 同轮基准冻结，等价按已校验的日志顺序保留先到者。
            if best is None or amount < best["price"]:
                best = dict(id=bid_id, bidder=bidder, at=at, price=amount)
            if window and at >= end - window:
                end += step
                extended = True
        if reason:
            alerts.append(dict(level="WARNING", code=reason, ref=bid_id))
        events.append(dict(id=bid_id, bidder=bidder, at=at, price=amount,
                           decrement=base - amount, reason=reason, extended=extended, end=end))
    if recorded != end:
        alerts.append(dict(level="CRITICAL", code="CLOSE_CONFLICT", ref=rid))
    return dict(id=rid, open=start, close=close, closed_at=recorded, expected_close=end,
                base=base, ceiling=ceiling, bids=events, leader=best or leader)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "opening_price min_decrement window extension rounds award")
        base = price(data, "opening_price")
        params = dict(opening_price=base, min_decrement=price(data, "min_decrement"),
                      window=number(data["window"], "window"),
                      extension=number(data["extension"], "extension"))
        if params["min_decrement"] >= base or bool(params["window"]) != bool(params["extension"]):
            raise ValueError("降幅须小于起始价，窗口与延长秒数须同步启停")
        if not isinstance(data["rounds"], list) or not data["rounds"]:
            raise ValueError("rounds 须为非空数组")
        rounds, alerts, seen = [], [], set()
        end, winner = D("-1"), None
        for row in data["rounds"]:
            result = replay(row, base, winner, params, seen, end, alerts)
            rounds.append(result)
            end = max(result["expected_close"], result["closed_at"])
            winner = result["leader"]
            if winner:
                base = winner["price"]
        if winner is None:
            alerts.append(dict(level="WARNING", code="NO_WINNER", ref=None))
        award = data["award"]
        difference = valid = None
        if award is not None:
            fields(award, "bidder price")
            award = dict(bidder=identifier(award["bidder"]), price=price(award))
            if winner:
                difference = award["price"] - winner["price"]
            valid = winner is not None and award["bidder"] == winner["bidder"] and difference == 0
            if not valid:
                alerts.append(dict(level="CRITICAL", code="INVALID_AWARD", ref=award["bidder"]))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, parameters=params,
                    rounds=rounds, winner=winner, award=award, award_valid=valid,
                    price_difference=difference, alerts=alerts)


def demo():
    return dict(opening_price=1000, min_decrement=10, window=5, extension=10,
                rounds=[
                    dict(id="R1", open=0, close=60, closed_at=70, bids=[
                        dict(id="Q1", bidder="A", at=20, price=970),
                        dict(id="Q2", bidder="B", at=55, price=970)]),
                    dict(id="R2", open=80, close=140, closed_at=140, bids=[
                        dict(id="Q3", bidder="B", at=100, price=960),
                        dict(id="Q4", bidder="A", at=139, price=965)])],
                award=dict(bidder="A", price=965))


def render_markdown(report):
    p = report["parameters"]

    def code_id(value):
        # identifier 已排除反引号、空白及表格分隔符。
        return f"`{value}`"

    def label(item):
        return f"{code_id(item['bidder'])} / {item['price']} 元" if item else "无"

    lines = [f"# {TITLE}", "", NOTICE, "", f"全部规则及参数均为{POLICY}。",
             f"起始价 {p['opening_price']} 元，最低降幅 {p['min_decrement']} 元，"
             f"末段窗口 {p['window']} 秒，每次延长 {p['extension']} 秒。",
             "", "## 授标核验", "", f"- 有效赢家 {label(report['winner'])}",
             f"- 记录授标 {label(report['award'])}",
             "- 授标匹配 " + {True: "是", False: "否", None: "未授标"}[report["award_valid"]],
             "- 授标价减赢家价（元） " + ("无法计算" if report["price_difference"] is None
                                  else str(report["price_difference"]))]
    for row in report["rounds"]:
        lines += ["", f"## 轮次 {code_id(row['id'])}", "",
                  f"开轮 {row['open']}，计划截止 {row['close']}，应截止 {row['expected_close']}，"
                  f"记录关轮 {row['closed_at']}（秒）。",
                  f"基准 {row['base']} 元，上限 {row['ceiling']} 元，关轮领先 {label(row['leader'])}。",
                  "", "|提交|报价方|秒|报价|降幅|结果|延期|新截止|", "|---|---|---:|---:|---:|---|---|---:|"]
        for b in row["bids"]:
            lines.append(f"|{code_id(b['id'])}|{code_id(b['bidder'])}|{b['at']}|{b['price']}|{b['decrement']}|"
                         f"{REASONS.get(b['reason'], '有效')}|{'是' if b['extended'] else '否'}|{b['end']}|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        ref = f" {code_id(a['ref'])}" if a["ref"] is not None else ""
        lines.append(f"- **{a['level']}** {a['code']}{ref} {REASONS[a['code']]}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
        return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
