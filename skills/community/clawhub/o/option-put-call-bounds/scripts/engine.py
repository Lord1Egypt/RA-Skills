#!/usr/bin/env python3
"""欧式期权平价价差核验。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "欧式期权平价价差核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，不构成最终审计结论或投资建议，不保证成交。"
ZERO = D("0")
UNIT = D("0.0001")
DIRECTIONS = {"sell_synthetic": "卖合成、买现货", "sell_spot": "卖现货、买合成"}


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        n = value
    else:
        token = str(value)
        if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", token):
            raise ValueError(f"{key} 须用普通十进制，整数最多30位，小数最多18位")
        n = D(token)
    if not n.is_finite() or n.as_tuple().exponent < -18 or n.adjusted() >= 30 or n < ZERO:
        raise ValueError(f"{key} 数值越界或为负")
    return n or ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_token, parse_int=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def quote(obj, key):
    option = key != "spot"
    fields(obj, "bid ask strike expiry" if option else "bid ask")
    bid, ask = (number(obj[k], f"{key}.{k}") for k in ("bid", "ask"))
    if bid > ask:
        raise ValueError(f"{key} 买价超过卖价")
    if not option:
        if not bid:
            raise ValueError("现货买价须为正")
        return bid, ask
    strike = number(obj["strike"], f"{key}.strike")
    expiry = obj["expiry"]
    if not strike or not isinstance(expiry, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", expiry):
        raise ValueError(f"{key} 需要正行权价和 YYYY-MM-DD 到期日")
    date.fromisoformat(expiry)
    return bid, ask, strike, expiry


def exact(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def display(n):
    rounded = n.quantize(UNIT, rounding=ROUND_HALF_UP)
    return format(rounded or ZERO, ".4f")


def check(row, seen, alerts):
    fields(row, "id call put spot d dividend_pv fees")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
        raise ValueError("id 格式无效")
    if key in seen:
        raise ValueError("id 重复")
    seen.add(key)
    cb, ca, k, expiry = quote(row["call"], "call")
    pb, pa, pk, pe = quote(row["put"], "put")
    if k != pk or expiry != pe:
        raise ValueError("看涨与看跌行权价或到期日不一致")
    sb, sa = quote(row["spot"], "spot")
    d, div, fees = (number(row[f], f) for f in ("d", "dividend_pv", "fees"))
    if not d or div > sb:
        raise ValueError("折现因子须为正，股息现值不得超过现货买价")
    kd = k * d
    syn_bid, syn_ask = cb - pa + kd, ca - pb + kd
    spot_bid, spot_ask = sb - div, sa - div
    gaps = {"sell_synthetic": syn_bid - spot_ask - fees,
            "sell_spot": spot_bid - syn_ask - fees}
    for direction, gap in gaps.items():
        if gap > ZERO:
            alerts.append(dict(id=key, level="CRITICAL", direction=direction,
                               gap=display(gap), exact_gap=exact(gap)))
    return dict(id=key, expiry=expiry, strike=exact(k), d=exact(d),
                dividend_pv=exact(div), fees=exact(fees), kd=display(kd),
                synthetic_bid=display(syn_bid), synthetic_ask=display(syn_ask),
                prepaid_spot_bid=display(spot_bid), prepaid_spot_ask=display(spot_ask),
                **{name: display(value) for name, value in gaps.items()})


def calculate(data):
    fields(data, "quotes")
    quotes = data["quotes"]
    if not isinstance(quotes, list) or not quotes:
        raise ValueError("quotes 须为非空数组")
    seen, alerts = set(), []
    with localcontext() as ctx:
        # Kd 最多 60 位整数、36 位小数，另留加减进位空间。
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        results = [check(row, seen, alerts) for row in quotes]
    return dict(title=TITLE, policy=POLICY, threshold="0", disclaimer=NOTICE,
                results=results, alerts=alerts)


def build_demo_data():
    def sample(key, call):
        terms = dict(strike=100, expiry="2030-06-21")
        return dict(id=key, call=dict(bid=call, ask=call + D("0.2"), **terms),
                    put=dict(bid="4", ask="4.2", **terms), spot=dict(bid=100, ask="100.2"),
                    d="0.99", dividend_pv=1, fees="0.1")
    return {"quotes": [sample("A", D("4")), sample("B", D("5")), sample("C", D("3"))]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"净价差严格大于 0 时提示。阈值为{POLICY}。",
             "", "## 正价差", ""]
    for a in report["alerts"]:
        lines.append(f"- **CRITICAL** `{a['id']}` {DIRECTIONS[a['direction']]}，"
                     f"扣费后净价差 {a['gap']}（精确值 {a['exact_gap']}）。")
    if not report["alerts"]:
        lines.append("未发现正价差。")
    lines += ["", "## 每单位双边核验", "",
              "|编号|到期日|行权价|折现因子|股息现值|费用|行权价现值|合成买价|合成卖价|"
              "预付现货买价|预付现货卖价|卖合成买现货净差|卖现货买合成净差|",
              "|---|---|" + "---:|" * 11]
    for r in report["results"]:
        lines.append("|`" + r["id"] + "`|" + "|".join(v for k, v in r.items() if k != "id") + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，仅单独的 - 表示标准输入，./- 读取文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现正价差时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
