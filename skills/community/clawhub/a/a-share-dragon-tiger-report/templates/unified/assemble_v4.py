#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 A · v4.0 数据装配（2026-11-13）
全部数值来自 westock-mcp 实取的落盘真值 cache/*.md，禁止编造。
关键口径：龙虎榜同一标的因不同上榜原因多次出现 → 必须按 code 聚合净买额。
"""
import json, re, pathlib, collections

D = pathlib.Path(__file__).resolve().parent
CACHE = D / "cache"
DATA = D / "data.json"

def read_md_table(path):
    rows, head = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c or "") for c in cells):
            continue
        if head is None:
            head = cells
            continue
        if len(cells) == len(head):
            rows.append(dict(zip(head, cells)))
    return rows

def board_limit(code):
    if code.startswith(("sz30", "sh688")):
        return 19.8
    if code.startswith(("bj", "sz8", "sh8")):
        return 29.8
    return 9.8

# ---------------- 1. 涨停源主池 / 背离池（按个股聚合龙虎榜净买） ----------------
agg = {}
for r in read_md_table(CACHE / "lhb_all.md"):
    try:
        code = str(r.get("code", "")).strip()
        name = str(r.get("name", "")).strip()
        pct = float(r.get("changePct") or 0)
        net = float(r.get("netBuyAmount") or 0)
    except (ValueError, TypeError):
        continue
    if not re.fullmatch(r"(sh|sz)\d{6}", code):
        continue
    if code.startswith(("sz12", "sh11")) or "转债" in name:
        continue
    if "ST" in name.upper() or "退" in name:
        continue
    a = agg.setdefault(code, {"code": code, "name": name, "pct": pct,
                              "net": 0.0, "n_records": 0})
    a["net"] += net
    a["n_records"] += 1

pool, divergence, watch = [], [], []
for a in agg.values():
    code, name, pct, net_yi = a["code"], a["name"], a["pct"], a["net"] / 1e8
    lim = board_limit(code)
    item = {"code": code, "name": name, "change_pct": round(pct, 2),
            "net_buy_yi": round(net_yi, 4), "kind": "涨停源",
            "records": a["n_records"],
            "source": "westock data_lhb(2026-11-13) 按个股聚合"}
    if pct < lim:
        # 准涨停（涨幅≥9% 但未达所属板块涨停阈值）单列，不进池、不伪造成涨停
        if pct >= 9.0:
            item["kind"] = "准涨停·未达板块阈值"
            item["note"] = (f"涨幅 {pct:.2f}% 未达 {lim:.1f}% 涨停阈值；"
                            "按冻结闸门 _board_limit 单列观察，不进主池/背离池")
            watch.append(item)
        continue
    if net_yi > 0:
        pool.append(item)
    elif net_yi < 0:
        divergence.append(item)

pool.sort(key=lambda x: -x["net_buy_yi"])
divergence.sort(key=lambda x: x["net_buy_yi"])
watch.sort(key=lambda x: x["net_buy_yi"])

# 连板梯队（接口 TradeDate=20261112 → T-1 滞后，显式标注）
ld = read_md_table(CACHE / "limitup_days.md")
ladder = collections.defaultdict(list)
for r in ld:
    try:
        b = int(float(r.get("LimitUpDays") or 0))
        ladder[b].append(str(r.get("name", "")).strip())
    except (ValueError, TypeError):
        pass
max_height = max(ladder) if ladder else None
lianban_n = sum(len(v) for k, v in ladder.items() if k >= 2)

data = json.loads(DATA.read_text(encoding="utf-8"))
ctx = data["context"]

# ---------------- 2. v4.0 顶层契约 ----------------
data["_source"] = "腾讯自选股（westock-mcp）· 2026-11-13 收盘快照 · v4.0 装配"
data["_caliber_version"] = "v2.3"
data["selection_mode"] = "limitup"
ctx["equity"] = 700000000            # 7 亿机构容量口径（冻结）
ctx["lianban_height"] = max_height
ctx["lianban_height_prev"] = 4       # 11-12 口径 4 板
ctx["lianban_rate"] = round(lianban_n / max(1, ctx.get("limit_up_count") or 38), 4)
ctx["margin_net3d"] = 5.82
data["context"] = ctx

data["limitup"] = {
    "enabled": True,
    "source": "westock data_lhb(2026-11-13，按个股聚合) + tool_ranking(limitup_days) + data_changedist",
    "fetched_at": "2026-11-13 17:31 (cache/lhb_all.md, limitup_days.md)",
    "market": {
        "limit_up": ctx.get("limit_up_count"),
        "limit_down": 39,
        "max_height": max_height,
        "lianban_n": lianban_n,
        "limitup_days_basis_date": "2026-11-12（接口 T-1 滞后，已显式标注）",
        "lianban_rate": ctx["lianban_rate"],
    },
    "mainline_industries": [
        {"code": "pt01801766", "name": "影视院线", "net_inflow_yi": 13.54,
         "net_yi": 13.54, "pct": 3.50},
        {"code": "pt01801125", "name": "白酒Ⅱ", "net_inflow_yi": 8.71,
         "net_yi": 8.71, "pct": 1.81},
    ],
    "pool": pool,
    "divergence": divergence,
    "watch": watch,
    "readonly_note": "只读旁路：不写回 scoring/funnel/predictions；无剔除权、无打分权、无仓位上调权",
    "caliber_diff": "主口径 limitup（从涨停梯队找）替代 v2.3 超跌池；龙虎榜按个股聚合净买；准涨停按板块阈值单列",
}
data["capital"] = {
    "equity": 700000000,
    "alpha_budget_pct": 0.30,
    "alpha_budget": 210000000,
    "single_name_cap_pct": 0.01,
    "participation_cap_pct": 0.10,
    "note": "7 亿机构容量口径参考，与 10 万元实盘无关",
}

DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------------- 3. predictions.json（5 条，目标日 T+1 交易日） ----------------
pred = {
    "report_date": "2026-11-13",
    "data_basis_date": "2026-11-13",
    "target_date": "2026-11-16",
    "items": [
        {"n": 1,
         "claim": "冰点未缓解，涨停仍<50家",
         "falsify": "westock data_changedist：11-16 涨停家数<50 且上涨占比<20%=命中；涨停≥60 或上涨占比≥40%=未命中（今日 38 / 13.5%）",
         "source": "westock data_changedist"},
        {"n": 2,
         "claim": "影视院线主线不延续",
         "falsify": "westock data_sector(mainNetInflow)：影视院线净额转负，或文投控股/横店影视两只均断板=命中；净额仍>0 且至少1只续涨停=未命中（今日 +13.5 亿 / 文投控股+4.19亿聚合净买）",
         "source": "westock data_sector + data_lhb"},
        {"n": 3,
         "claim": "L2.5 剔除数维持≥50只",
         "falsify": "11-16 报告 L2.5 不可交易清单≥50 只=命中；<30 只=未命中（今日 54 只）",
         "source": "framework/L2.5 清单 + data_quote 名称核对"},
        {"n": 4,
         "claim": "AI三链资金延续净流出",
         "falsify": "westock data_sector(mainNetInflow)：通信设备+元件+半导体合计仍<0=命中；合计转正≥+100亿=未命中（今日 −276.97 亿）",
         "source": "westock data_sector"},
        {"n": 5,
         "claim": "情绪闸门仍否决，仓位≤15%",
         "falsify": "六项健康阈值中上涨占比仍<40% 且封板率仍<60%=命中；上涨占比≥40% 且封板率≥60%=未命中（今日 13.5% / 4.8%）",
         "source": "westock data_changedist + data_market_overview"},
    ],
}
(D / "predictions.json").write_text(json.dumps(pred, ensure_ascii=False, indent=1), encoding="utf-8")

print(json.dumps({
    "pool_n": len(pool), "divergence_n": len(divergence), "watch_n": len(watch),
    "coverage": f"{len(pool)+len(divergence)}/{ctx.get('limit_up_count')}",
    "max_height": max_height, "lianban_n": lianban_n,
    "lianban_rate": ctx["lianban_rate"],
    "pool_top": [(p["name"], p["net_buy_yi"]) for p in pool[:6]],
    "divergence": [(p["name"], p["net_buy_yi"], p["change_pct"]) for p in divergence],
    "watch": [(p["name"], p["net_buy_yi"], p["change_pct"]) for p in watch],
    "equity": ctx["equity"],
}, ensure_ascii=False, indent=1))
