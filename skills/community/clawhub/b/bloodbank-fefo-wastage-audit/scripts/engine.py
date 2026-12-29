#!/usr/bin/env python3
"""血库及试剂库存事件回放。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医院血库/检验试剂先过期先出（FEFO）效期损耗率、冷库告警与跨院调剂预警审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供院内运营辅助复核，不构成临床输血建议、调剂授权或最终审计结论。"
WINDOW = {"RBC": D("72"), "Platelets": D("24")}
ZERO = D("0")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, names):
    require(isinstance(row, dict) and row.keys() == set(names.split()),
            f"字段应恰为 {names}")


def ident(v):
    require(isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9一-龥+_-]{1,64}", v),
            "标识符无效")
    return v


def number(v):
    require(not isinstance(v, bool) and isinstance(v, (str, int, D))
            and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,6})?", str(v)),
            "仅支持普通十进制，整数部分最多30位，小数最多6位")
    n = D(v)
    return n or ZERO


def count(v, allow_zero=False):
    n = number(v)
    require(n == n.to_integral_value() and (n >= ZERO if allow_zero else n > ZERO),
            "数量须为正整数，最低库存可为零")
    return n.to_integral_value()


def stamp(v):
    require(isinstance(v, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", v),
        "时间须为 UTC 秒级时间戳")
    return datetime.fromisoformat(v[:-1])


def key(row):
    component = ident(row["component"])
    require(component in ("RBC", "Platelets", "FFP", "Cryo", "Reagent"), "未知成分")
    return component, ident(row["group"])


def ratio(a, b):
    return (a / b).quantize(D("0.0001"), rounding=ROUND_HALF_UP) if b else None


def metrics(totals, subject, alert):
    loss = totals["expired"] + totals["discarded"]
    base = totals["issued"] + loss
    c, t = totals["crossmatched"], totals["transfused"]
    pct = loss * D("100")
    if pct > base * D("2"):
        alert("CRITICAL" if pct > base * D("5") else "WARN",
              "WASTAGE", subject, f"损耗 {loss}/{base}，超过拟议损耗线")
    if c > t * D("2"):
        if t:
            alert("CRITICAL", "CT_HIGH", subject, f"配血/输注 {c}/{t} 超过 2")
        else:
            alert("WARN", "CT_UNDEFINED", subject, "有配血无输注，C/T 无法计算")
    return dict(totals, loss=loss, denominator=base, wastage_pct=ratio(pct, base),
                ct_ratio=ratio(c, t))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "as_of groups lots events")
    end = stamp(data["as_of"])
    for name in ("groups", "lots", "events"):
        require(isinstance(data[name], list), f"{name} 须为数组")
    require(data["groups"], "至少配置一组")
    alerts = []

    def alert(level, code, subject, message):
        alerts.append(dict(level=level, code=code, subject=subject, message=message))

    groups, lots, pools = {}, {}, {}
    counters = "issued expired discarded crossmatched transfused".split()
    for row in data["groups"]:
        fields(row, "component group par min_c max_c near_hours")
        k = key(row)
        low, high, hours = map(number, (row["min_c"], row["max_c"], row["near_hours"]))
        require(k not in groups and low < high and low >= D("-273.15")
                and hours > ZERO and hours == WINDOW.get(k[0], hours),
                "重复分组、温区或临期窗口无效")
        groups[k] = dict(component=k[0], group=k[1], par=count(row["par"], True),
                         min_c=low, max_c=high, near_hours=hours, available=ZERO,
                         totals=dict.fromkeys(counters, ZERO))
        pools[k] = []

    for row in data["lots"]:
        fields(row, "id component group received expires qty")
        lid, k = ident(row["id"]), key(row)
        start, expiry = stamp(row["received"]), stamp(row["expires"])
        require(lid not in lots and k in groups and start <= end and start < expiry,
                "重复批号、分组未配置或入库时间无效")
        lots[lid] = dict(id=lid, key=k, start=start, expiry=expiry, expires=row["expires"],
                         left=count(row["qty"]), hold=False, exposed=False)
        pools[k].append(lots[lid])
    for pool in pools.values():
        pool.sort(key=lambda x: (x["expiry"], x["id"]))

    seen, issued = set(), {}
    previous = datetime.min
    for row in data["events"]:
        require(isinstance(row, dict), "事件须为对象")
        kind = row.get("type")
        require(kind in ("issue", "discard", "crossmatch", "transfuse", "temperature"),
                "事件类型无效")
        extra = {"temperature": "c quarantined", "transfuse": "qty issue_id"}.get(kind, "qty")
        fields(row, "id type lot at " + extra)
        eid, lid, at = ident(row["id"]), ident(row["lot"]), stamp(row["at"])
        require(eid not in seen and lid in lots and previous <= at <= end,
                "重复事件、未知批号或事件时间顺序无效")
        seen.add(eid)
        previous = at
        lot = lots[lid]
        k = lot["key"]
        g = groups[k]
        totals = g["totals"]
        require(at >= lot["start"], "事件早于入库")
        expired = at >= lot["expiry"]
        if kind == "transfuse":
            ref, qty = ident(row["issue_id"]), count(row["qty"])
            require(k[0] != "Reagent" and ref in issued and issued[ref][0] == lid
                    and qty <= issued[ref][1], "输注与出库不符")
            issued[ref][1] -= qty
            totals["transfused"] += qty
            if expired:
                alert("CRITICAL", "EXPIRED_TRANSFUSION", eid, f"{lid} 已过期，复核输注记录")
            continue

        require(lot["left"], "批次无在库余量")
        if kind == "temperature":
            c, hold = number(row["c"]), row["quarantined"]
            require(c >= D("-273.15") and type(hold) is bool and (hold or not lot["hold"]),
                    "温度或隔离状态无效，不支持解除隔离")
            lot["hold"] = hold
            if not g["min_c"] <= c <= g["max_c"]:
                lot["exposed"] = True
                alert("WARN" if hold else "CRITICAL", "EXCURSION" if hold else "NO_QUARANTINE",
                      eid, f"{lid} 余量 {lot['left']} 温度 {c}℃ 越界，" +
                      ("已隔离" if hold else "缺少隔离处置"))
            continue

        qty = count(row["qty"])
        require(qty <= lot["left"], "数量超过在库余量")
        if kind == "discard":
            totals["expired" if expired else "discarded"] += qty
        else:
            if expired or lot["hold"] or lot["exposed"]:
                alert("CRITICAL", "RESTRICTED", eid, f"{lid} 过期、隔离或曾越温，复核{kind}")
            if kind == "crossmatch":
                require(k[0] != "Reagent", "试剂不支持配血")
                totals["crossmatched"] += qty
                continue
            for older in pools[k]:
                if older["expiry"] >= lot["expiry"]:
                    break
                if (older["start"] <= at < older["expiry"] and older["left"]
                        and not older["hold"] and not older["exposed"]):
                    alert("WARN", "FEFO", eid,
                          f"出库 {lid}（{lot['expires']}），更早到期 {older['id']}"
                          f"（{older['expires']}）尚余 {older['left']}")
                    break
            issued[eid] = [lid, qty]
            totals["issued"] += qty
        lot["left"] -= qty

    stock = []
    for lid, lot in lots.items():
        qty = lot["left"]
        if not qty:
            continue
        k = lot["key"]
        g = groups[k]
        delta = lot["expiry"] - end
        seconds = D(delta.days) * D("86400") + D(delta.seconds)
        if seconds <= ZERO:
            g["totals"]["expired"] += qty
            status = "EXPIRED"
            alert("CRITICAL", status, lid, f"过期在库 {qty}，复核报废记录")
        elif lot["hold"] or lot["exposed"]:
            status = "QUARANTINED" if lot["hold"] else "EXPOSED"
        else:
            g["available"] += qty
            status = "SAFE"
            if seconds <= g["near_hours"] * D("3600"):
                status = "CRITICAL_EXPIRY"
                alert("CRITICAL", status, lid, f"临期 {qty}，请复核优先使用或跨院调剂可行性")
        stock.append(dict(id=lid, component=k[0], group=k[1], qty=qty,
                          expires=lot["expires"], remaining_seconds=seconds, status=status))

    overall = dict.fromkeys(counters, ZERO)
    for k, g in groups.items():
        label = "/".join(k)
        g["below_par"] = g["available"] < g["par"]
        if g["below_par"]:
            alert("CRITICAL", "BELOW_PAR", label, f"可用 {g['available']} 低于最低库存 {g['par']}")
        for field in counters:
            overall[field] += g["totals"][field]
        g["totals"] = metrics(g["totals"], label, alert)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"],
                totals=metrics(overall, "ALL", alert), groups=list(groups.values()),
                stock=stock, alerts=alerts)


def display(n):
    if n is None:
        return "—"
    if isinstance(n, D):
        raw = format(n, "f")
        return raw.rstrip("0").rstrip(".") if "." in raw else raw
    return str(n)


def md_text(text):
    # Escape emphasis and repeated signs in IDs, including those embedded in messages.
    return text.replace("_", r"\_").replace("++", r"\+\+").replace("--", r"\-\-")


def markdown(r):
    lines = [f"# {TITLE}", "", r["as_of"], "", POLICY, "", NOTICE, "", "## 预警", ""]
    lines.extend(f"- **{a['level']}** {a['code']} [{md_text(a['subject'])}] {md_text(a['message'])}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 分组与损耗", "", "|组别|可用/最低|损耗/总量|损耗率 %|配血/输注|C/T|",
              "|---|---|---|---|---|---|"]
    for g in [*r["groups"], r]:
        label = f"{g['component']}/{g['group']}" if g is not r else "合计"
        par = f"{g['available']}/{g['par']}" if g is not r else "—"
        t = g["totals"]
        lines.append(f"|{md_text(label)}|{par}|{t['loss']}/{t['denominator']}|{display(t['wastage_pct'])}"
                     f"|{t['crossmatched']}/{t['transfused']}|{display(t['ct_ratio'])}|")
    lines += ["", "## 在库明细", "", "|批号|分组|余量|到期时间|状态|", "|---|---|---|---|---|"]
    lines.extend(f"|{md_text(s['id'])}|{s['component']}/{md_text(s['group'])}|"
                 f"{s['qty']}|{s['expires']}|{s['status']}|"
                 for s in r["stock"])
    return "\n".join(lines)


def demo():
    return dict(as_of="2026-04-05T00:00:00Z",
                groups=[dict(component="RBC", group="A+", par=8, min_c=2, max_c=6, near_hours=72)],
                lots=[dict(id=lid, component="RBC", group="A+", qty=5,
                           received="2026-04-01T00:00:00Z", expires=f"2026-04-{day}T00:00:00Z")
                      for lid, day in (("A", "07"), ("B", "15"), ("C", "16"))],
                events=[dict(id="M", type="crossmatch", lot="B", qty=3, at="2026-04-02T00:00:00Z"),
                        dict(id="I", type="issue", lot="B", qty=2, at="2026-04-02T01:00:00Z"),
                        dict(id="T", type="transfuse", lot="B", issue_id="I", qty=1,
                             at="2026-04-02T02:00:00Z"),
                        dict(id="D", type="discard", lot="B", qty=1, at="2026-04-03T00:00:00Z"),
                        dict(id="S", type="temperature", lot="C", c=8, quarantined=False,
                             at="2026-04-04T00:00:00Z")])


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 键重复")
    return obj


def parse(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique)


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
        if args.demo:
            data = demo()
        else:
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if str(args.input) == "-"
                   else args.input.read_text(encoding="utf-8-sig"))
            data = parse(raw)
        r = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, default=display, indent=2)
          if args.format == "json" else markdown(r))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
