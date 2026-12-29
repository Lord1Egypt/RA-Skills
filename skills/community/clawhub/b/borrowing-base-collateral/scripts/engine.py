"""抵押池借款基数与补仓缺口。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "抵押池借款基数与补仓缺口"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为离线辅助测算工具，非最终审计或授信结论，须由专业人员复核。"
ZERO, HUNDRED = D("0"), D("100")


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def plain(n):
    return format(n.normalize(), "f")


def number(value, key, kind="amount"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 数字格式或位数错误")
    n = D(raw)
    if n < ZERO or (kind == "pct" and n > HUNDRED):
        raise ValueError(f"{key} 超出范围")
    if kind == "amount" and n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 金额最多两位小数")
    if kind == "days" and n != n.to_integral_value():
        raise ValueError("估值有效天数必须为整数")
    return n or ZERO


def identifier(s):
    if not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", s):
        raise ValueError("标识符无效")
    return s


def day(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(s)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"必须且仅可提供 {keys}")


def records(rows, key, maximum):
    if not isinstance(rows, list) or not 1 <= len(rows) <= maximum:
        raise ValueError(f"{key} 需要 1 至 {maximum} 项")
    return rows


def screen(rows, as_of, days, rates, alerts):
    seen = set()
    assets = []
    for row in records(rows, "assets", 1000):
        fields(row, "id issuer asset_class value valued_on pledged")
        asset_id = identifier(row["id"])
        if asset_id in seen:
            raise ValueError("资产 ID 重复")
        seen.add(asset_id)
        issuer = identifier(row["issuer"])
        group = identifier(row["asset_class"])
        if group not in rates:
            raise ValueError("资产类别缺少折扣率")
        value = number(row["value"], "value")
        age = D((as_of - day(row["valued_on"])).days)
        if age < ZERO:
            raise ValueError("估值日晚于基准日")
        if not isinstance(row["pledged"], bool):
            raise ValueError("pledged 必须为布尔值")
        reasons = []
        if age > days:
            reasons.append("STALE")
        if row["pledged"]:
            reasons.append("PLEDGED")
        if reasons:
            alerts.append(dict(level="WARNING", code="EXCLUDED", message=f"{asset_id} 已剔除"))
        assets.append(dict(id=asset_id, issuer=issuer, asset_class=group, value=money(value),
                           age_days=plain(age), reasons=reasons))
    return assets


def scenario(assets, rates, cap, limit, drawn, shock, alerts):
    totals = {}
    for asset in assets:
        if asset["reasons"]:
            continue
        issuer = asset["issuer"]
        stressed = D(asset["value"]) * (HUNDRED - shock) / HUNDRED
        net = stressed * (HUNDRED - rates[asset["asset_class"]]) / HUNDRED
        totals[issuer] = totals.get(issuer, ZERO) + net

    issuers = []
    base = ZERO
    for issuer, total in totals.items():
        adjusted = D(money(total))
        accepted = min(adjusted, cap)
        base += accepted
        issuers.append(dict(issuer=issuer, after_haircut=money(adjusted),
                            cap_deduction=money(adjusted - accepted), accepted=money(accepted)))
    drawable = min(base, limit)
    gap = max(ZERO, drawn - drawable)
    if gap:
        alerts.append(dict(level="CRITICAL", code="SHORTFALL",
                           message=f"跌幅 {plain(shock)}% 时缺口 {money(gap)} 元"))
    return dict(shock_pct=plain(shock), issuers=issuers, borrowing_base=money(base),
                drawable=money(drawable), available=money(max(ZERO, drawable - drawn)),
                shortfall=money(gap), top_up=money(max(ZERO, min(limit, drawn) - drawable)))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of limit outstanding max_age_days issuer_cap_pct haircuts_pct shocks_pct assets")
        as_of = day(data["as_of"])
        limit = number(data["limit"], "limit")
        if not limit:
            raise ValueError("授信额度必须为正")
        drawn = number(data["outstanding"], "outstanding")
        days = number(data["max_age_days"], "max_age_days", "days")
        pct = number(data["issuer_cap_pct"], "issuer_cap_pct", "pct")
        cap = D(money(limit * pct / HUNDRED))
        rules = data["haircuts_pct"]
        if not isinstance(rules, dict) or not rules:
            raise ValueError("haircuts_pct 需要非空对象")
        rates = {identifier(k): number(v, "haircuts_pct", "pct") for k, v in rules.items()}
        shocks = [ZERO]
        for raw in records(data["shocks_pct"], "shocks_pct", 50):
            shock = number(raw, "shocks_pct", "pct")
            if shock <= shocks[-1]:
                raise ValueError("跌幅必须为正且严格递增")
            shocks.append(shock)
        alerts = []
        assets = screen(data["assets"], as_of, days, rates, alerts)
        excess = max(ZERO, drawn - limit)
        if excess:
            alerts.append(dict(level="CRITICAL", code="OVER_LIMIT",
                               message=f"超授信 {money(excess)} 元，补仓无法消除该部分"))
        scenarios = [scenario(assets, rates, cap, limit, drawn, s, alerts) for s in shocks]
        return dict(policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"], limit=money(limit),
                    outstanding=money(drawn), over_limit=money(excess), max_age_days=plain(days),
                    issuer_cap_pct=plain(pct), issuer_cap=money(cap),
                    haircuts_pct={k: plain(v) for k, v in rates.items()},
                    assets=assets, scenarios=scenarios, alerts=alerts)


def escape_underscores(text):
    return text.replace("_", r"\_")


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"全部规则与阈值均为{r['policy']}。金额单位为元。",
             "", f"截至 {r['as_of']}，授信 {r['limit']}，已提款 {r['outstanding']}，超授信 {r['over_limit']}。",
             f"估值有效期 {r['max_age_days']} 天，单一发行人上限为授信的 {r['issuer_cap_pct']}%（{r['issuer_cap']} 元）。",
             "类别扣减率为 " + "、".join(f"{escape_underscores(k)} {v}%" for k, v in r["haircuts_pct"].items()),
             "", "## 风险提示", ""]
    lines.extend([f"- **{a['level']}** {a['code']}　{escape_underscores(a['message'])}"
                  for a in r["alerts"]] or ["无预警。"])
    lines += ["", "## 抵押品筛选", "", "|资产|发行人|类别|估值|账龄天数|结果|", "|---|---|---|---:|---:|---|"]
    for a in r["assets"]:
        reason = "、".join({"STALE": "估值过期", "PLEDGED": "已质押"}[k] for k in a["reasons"])
        lines.append(f"|{escape_underscores(a['id'])}|{escape_underscores(a['issuer'])}|"
                     f"{escape_underscores(a['asset_class'])}|{a['value']}|{a['age_days']}|{reason or '纳入'}|")
    lines += ["", "## 跌价压力测算", "", "补仓按新增可贷净值计，假设先归还超授信部分。",
              "", "|跌幅|借款基数|可贷总额|剩余可提|总缺口|需补仓|", "|---:|---:|---:|---:|---:|---:|"]
    for s in r["scenarios"]:
        lines.append(f"|{s['shock_pct']}%|{s['borrowing_base']}|{s['drawable']}|{s['available']}|{s['shortfall']}|{s['top_up']}|")
    lines += ["", "## 发行人明细", "", "|跌幅|发行人|折后价值|超限扣减|认可额|", "|---:|---|---:|---:|---:|"]
    for s in r["scenarios"]:
        for i in s["issuers"]:
            lines.append(f"|{s['shock_pct']}%|{escape_underscores(i['issuer'])}|"
                         f"{i['after_haircut']}|{i['cap_deduction']}|{i['accepted']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(as_of="2026-04-30", limit=100000, outstanding=80000, max_age_days=30,
                issuer_cap_pct=50, haircuts_pct={"票据": 20, "存货": 40}, shocks_pct=[10, 30],
                assets=[dict(id=key, issuer=issuer, asset_class=group, value=value,
                             valued_on=valued, pledged=pledged)
                        for key, issuer, group, value, valued, pledged in [
                            ("A", "甲", "票据", 80000, "2026-04-15", False),
                            ("B", "乙", "存货", 60000, "2026-03-31", False),
                            ("C", "丙", "票据", 20000, "2026-03-30", False),
                            ("D", "丁", "票据", 30000, "2026-04-29", True)]])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def token(raw):
    if "e" in raw or "E" in raw or len(raw) > 32:
        raise ValueError("不接受指数或超长数字")
    return D(raw)


def invalid_constant(raw):
    raise ValueError("不接受非有限数")


def load_json(text):
    return json.loads(text, parse_int=token, parse_float=token, parse_constant=invalid_constant,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
