#!/usr/bin/env python3
"""计划联动校验——证明"四级计划 + 专项计划"确实是同一套数据，而不是几张各写各的表。

要回答的问题：
    改主计划一条工序的日期，月计划、周计划、日报、专项计划会不会跟着变？
    专项计划里的每一行，能不能追到主计划的哪一条工序？

三项静态校验：
    C1 主键完整   台账 tid 非空、无重复
    C2 视图同源   各视图里每行的日期，逐字等于台账该 tid 的日期
    C3 无孤儿     专项计划每行的 tid 必在台账；视图每行的 tid 必在台账
    C4 无漏项     台账每条任务，在它该出现的视图里都出现了

一项动态校验（关键）：
    D1 扰动联动   把某条工序推迟 N 天，重新算一遍，
                  检查它在总/年/月/周/日 五个视图里的日期是否全部同步后移 N 天，
                  以及专项计划里挂接该工序的行是否同步后移。

用法：
    python3 link_check.py 项目配置.json
    python3 link_check.py 项目配置.json --push E04_1:10 --asof 2027-11-01
    python3 link_check.py 项目配置.json --json 结果.json
退出码：0 全通过；1 有 FAIL。
"""

import argparse
import copy
import json
import os
import sys
from datetime import date, timedelta

import ledger as L
import plan_engine as pe
import special_plans as sp

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TPL = os.path.join(os.path.dirname(HERE), "assets", "wbs-template-residential.json")

RESULT = []


def ck(code, ok, msg, detail=None):
    RESULT.append((code, bool(ok), msg, detail or []))
    return ok


def d(s):
    """宽松转日期：非日期串（【待填】【待补充】"随施工进度"）返回 None，交调用方判空。"""
    if isinstance(s, (date,)):
        return s
    if not isinstance(s, str):
        return None
    try:
        return pe.parse_date(s)
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------- 扰动
def shift_task(tasks, tid, days):
    """把某条任务整体推迟 N 天，并向后传播到所有紧后（等价于现场晚开工 N 天）。

    只改正推（ES/EF），不动逆推结果——这里要验的是"日期联动"，
    不是重算时差，时差在真实改计划时由 cpm() 重跑。
    """
    hit = [t for t in tasks if t["id"] == tid]
    if not hit:
        return 0
    hit[0]["es"] += days
    hit[0]["ef"] += days
    ids = {t["id"]: t for t in tasks}
    for _ in range(len(tasks) * 3 + 5):
        changed = False
        for t in tasks:
            es = t["es"]
            for pid, typ, lag in t["preds"]:
                p = ids.get(pid)
                if not p:
                    continue
                if typ == "FS":
                    v = p["ef"] + lag
                elif typ == "SS":
                    v = p["es"] + lag
                elif typ == "FF":
                    v = p["ef"] + lag - t["dur"]
                else:
                    v = p["es"] + lag - t["dur"]
                es = max(es, v)
            if abs(es - t["es"]) > 1e-9:
                t["es"] = es
                t["ef"] = es + t["dur"]
                changed = True
        if not changed:
            break
    for t in tasks:                 # 日期缓存作废，让下游按新的 es/ef 重算
        t.pop("s", None)
        t.pop("e", None)
    return 1


# ---------------------------------------------------------------- 视图取数（独立实现，不复用 ledger.window，避免自证）
def slice_view(rows, kind, key=None, asof=None):
    if kind == "master":
        lo = min(d(r["ps"]) for r in rows)
        hi = max(d(r["pe"]) for r in rows)
    elif kind == "year":
        lo, hi = d(f"{int(key)}-01-01"), d(f"{int(key)}-12-31")
    elif kind == "month":
        y, m = (int(x) for x in str(key).split("-"))
        lo = d(f"{y}-{m:02d}-01")
        nxt = d(f"{y + (m == 12)}-{(m % 12) + 1:02d}-01")
        hi = nxt - timedelta(days=1)
    elif kind == "week":
        a = d(key or asof)
        lo = a - timedelta(days=a.weekday())
        hi = lo + timedelta(days=6)
    elif kind == "day":
        lo = hi = d(key or asof)
    else:
        raise ValueError(kind)
    return [r for r in rows
            if d(r["ps"]) <= hi and d(r["pe"]) >= lo
            and r["level"] <= L.VIEW_DEPTH[kind]]


def view_dates(rows, kind, key=None, asof=None):
    return {r["tid"]: (r["ps"], r["pe"]) for r in slice_view(rows, kind, key, asof)}


# ---------------------------------------------------------------- 主流程
def run(cfg, tpl_path, asof, push):
    tpl = pe.load_template(tpl_path)
    tasks, cal, tc, _, issues, nrows = pe.prepare(cfg, tpl_path)
    sp.attach_dates(tasks, cal)
    rows = L.rows_from_tasks(tasks, cal)

    a = d(asof)
    key_m, key_y, key_w = f"{a.year}-{a.month:02d}", str(a.year), a.isoformat()

    # ---- C1 主键完整
    tids = [r["tid"] for r in rows]
    dup = sorted({x for x in tids if tids.count(x) > 1})
    ck("C1", not dup and all(tids),
       f"主键完整：{len(tids)} 条任务编号，无空值、无重复"
       + (f"；重复 {dup[:5]}" if dup else ""),
       [f"重复编号：{x}" for x in dup[:10]])

    # ---- C2 视图同源
    bad = []
    views = {}
    for kind, key in (("master", None), ("year", key_y), ("month", key_m),
                      ("week", key_w), ("day", key_w)):
        vd = view_dates(rows, kind, key, key_w)
        views[kind] = vd
        for tid, (ps, pe_) in vd.items():
            r = next(x for x in rows if x["tid"] == tid)
            if (ps, pe_) != (r["ps"], r["pe"]):
                bad.append(f"{kind} {tid}：视图 {ps}~{pe_} ≠ 台账 {r['ps']}~{r['pe']}")
    ck("C2", not bad,
       f"视图同源：总/年/月/周＋日报共 {sum(len(v) for v in views.values())} 行次，"
       f"日期与台账逐字一致" + (f"；不一致 {len(bad)} 处" if bad else ""),
       bad[:15])

    # ---- C3 无孤儿（专项计划）
    sp_rows = {}
    for name, fn, cols, widths in sp.PLANS:
        sp_rows[name] = fn(cfg, cal, tasks, asof)
    orphan = []
    for name, rs in sp_rows.items():
        for r in rs:
            t = str(r.get(sp.TID_COL, ""))
            if t in ("", "未挂接"):
                orphan.append(f"[{name}] 序号 {r.get('序号')} 未挂接")
                continue
            for one in t.replace("、", ",").split(","):
                one = one.strip()
                if one and one not in tids:
                    orphan.append(f"[{name}] 序号 {r.get('序号')} 编号 {one} 不在台账")
    total_sp = sum(len(v) for v in sp_rows.values())
    ck("C3", not orphan,
       f"专项计划挂接：{len(sp_rows)} 张表 {total_sp} 行，未挂接/错挂 {len(orphan)} 行",
       orphan[:15])

    # ---- C4 无漏项
    miss = []
    for kind, key in (("year", key_y), ("month", key_m), ("week", key_w), ("day", key_w)):
        for r in rows:
            if r["level"] > L.VIEW_DEPTH[kind]:
                continue
            ps, pe_ = d(r["ps"]), d(r["pe"])
            lo, hi = _win(kind, key, key_w)
            if ps <= hi and pe_ >= lo and r["tid"] not in views[kind]:
                miss.append(f"{kind} 漏 {r['tid']}（{r['ps']}~{r['pe']}）")
    ck("C4", not miss,
       "无漏项：应进视图的台账任务，各视图里都出现了"
       + (f"；漏 {len(miss)} 条" if miss else ""), miss[:15])

    # ---- C5 三级节点完备（手册 3.4.3.2）
    import nodes as N
    nbad = N.check(nrows, [], tasks)
    ck("C5", not nbad, N.summary(nrows) + f"；覆盖五类+移交、分级唯一、时间同源"
       + (f"；问题 {len(nbad)} 条" if nbad else " 全部通过"), nbad[:10])

    # ---- C6 节点与视图同源：节点日期必须能在台账里逐字找到
    nb = []
    for x in nrows:
        r = next((y for y in rows if y["tid"] == x["tid"]), None)
        if not r:
            nb.append(f"{x['nid']} {x['name']}：对应工作 {x['tid']} 不在台账")
            continue
        if x["at"] == "完成" and x["date"] != r["pe"]:
            nb.append(f"{x['nid']} {x['name']}：节点日 {x['date']} ≠ 台账完成 {r['pe']}")
        if x["at"] == "开始" and x["date"] != r["ps"]:
            nb.append(f"{x['nid']} {x['name']}：节点日 {x['date']} ≠ 台账开始 {r['ps']}")
        # 提前量/收尾量：日期必须是台账日期加减 offset（日历天），一格都不能飘
        if x["at"] in ("提前量", "收尾量"):
            base = r["ps"] if x["at"] == "提前量" else r["pe"]
            want = (d(base) + __import__("datetime").timedelta(days=x["offset"])).isoformat()
            if x["date"] != want and not x.get("clamped"):
                nb.append(f"{x['nid']} {x['name']}：应为 {base}{x['offset']:+d}天={want}，实为 {x['date']}")
    ck("C6", not nb,
       f"节点同源：{len(nrows)} 个节点（含 {sum(1 for x in nrows if x['at'] in ('提前量','收尾量'))} 个按提前期前推的）"
       f"与台账逐字一致" + (f"；不符 {len(nb)} 处" if nb else ""),
       nb[:12])

    # ---- C7 节点先后逻辑（手册：节点齐全、无逻辑错误）
    ORDER = {"设计": 0, "招采": 1, "施工准备": 1, "实体": 2, "验收": 4, "移交": 5}
    ib = []
    seen = {}
    for x in sorted([y for y in nrows if y["level"] == 1], key=lambda y: y["date"] or ""):
        pass
    # 只校验必然成立的先后：基础 < 主体 < 装饰装修 < 室外 < 竣工 < 移交；
    # 屋面、机电本身就是与装饰穿插并行的，硬排序会把正常穿插判成错。
    FAC = [("地基与基础", 0), ("主体结构", 1), ("装饰装修", 2)]
    for b in sorted({x["building"] for x in nrows if x["building"]}):
        pts = []
        for x in nrows:
            if x["building"] != b or x["cat"] != "实体" or x["level"] != 1:
                continue
            for kw, k in FAC:
                if kw in x["name"]:
                    pts.append((k, x["date"], x["name"]))
                    break
        pts.sort()
        for i in range(1, len(pts)):
            if pts[i][1] < pts[i - 1][1]:
                ib.append(f"{b}：{pts[i][2]}（{pts[i][1]}）早于 {pts[i - 1][2]}（{pts[i - 1][1]}）")
    # 室外工程必须在主体封顶之后（否则就是基础完就铺路，场坪会被后续施工破坏）
    out_n = next((x for x in nrows if x["nid"] == "N1-09"), None)
    tops = [x for x in nrows if x["nid"] == "N1-05"]
    if out_n and tops and out_n["date"] < max(t["date"] for t in tops):
        ib.append(f"{out_n['name']}（{out_n['date']}）早于最晚的主体结构封顶"
                  f"（{max(t['date'] for t in tops)}）")
    # 验收必须晚于对应实体完成
    pairs = [("N1-10", "N1-04"), ("N1-11", "N1-05")]
    for v, e in pairs:
        for x in nrows:
            if x["nid"] != v:
                continue
            same = [y for y in nrows if y["nid"] == e and y["building"] == x["building"]]
            if same and x["date"] < same[0]["date"]:
                ib.append(f"{x['name']}（{x['date']}）早于实体完成 {same[0]['name']}（{same[0]['date']}）")
    # 竣工、移交必须晚于全部一级实体与验收节点
    fin = next((x for x in nrows if x["nid"] == "N1-13"), None)
    hand = next((x for x in nrows if x["nid"] == "N1-14"), None)
    if fin:
        late = [x for x in nrows if x["level"] == 1 and x["nid"] not in ("N1-13", "N1-14")
                and x["date"] > fin["date"]]
        for x in late:
            ib.append(f"{x['name']}（{x['date']}）晚于竣工验收（{fin['date']}）")
    if fin and hand and hand["date"] < fin["date"]:
        ib.append(f"竣工移交（{hand['date']}）早于竣工验收（{fin['date']}）")
    ck("C7", not ib,
       "节点顺序：基础→主体→装饰装修→室外→竣工→移交 不倒置；分部验收晚于实体完成；"
       "屋面、机电与装饰的穿插并行不计为错误"
       + (f"；倒置 {len(ib)} 处" if ib else ""), ib[:10])

    # ---- D1 扰动联动
    if push:
        tid, days = push.split(":")
        tid, days = tid.strip(), int(days)
        tasks2 = copy.deepcopy(tasks)
        n = shift_task(tasks2, tid, days)
        sp.attach_dates(tasks2, cal)
        if not n:
            ck("D1", False, f"扰动失败：台账里没有 {tid}", [])
        else:
            rows2 = L.rows_from_tasks(tasks2, cal)
            base = next(r for r in rows if r["tid"] == tid)
            new = next(r for r in rows2 if r["tid"] == tid)
            delta = (d(new["ps"]) - d(base["ps"])).days
            bad2 = []

            # 各视图里的日期是否都跟着动了（用扰动后的 rows2 重切，驗证同一 tid 的位移）
            for kind, key in (("master", None), ("year", key_y), ("month", key_m),
                              ("week", key_w), ("day", key_w)):
                v1 = view_dates(rows, kind, key, key_w)
                v2 = view_dates(rows2, kind, key, key_w)
                if tid in v1 and tid in v2:
                    dd = (d(v2[tid][0]) - d(v1[tid][0])).days
                    if dd != delta:
                        bad2.append(f"{kind}：位移 {dd} 天 ≠ 台账 {delta} 天")
                elif tid in v1 and tid not in v2:
                    bad2.append(f"{kind}：扰动后掉出视图（窗口边界，需人工确认合理性）")

            # 紧后是否同步
            succ_moved = 0
            for t in tasks2:
                if tid in [p[0] for p in t["preds"]]:
                    o = next(x for x in rows if x["tid"] == t["id"])
                    nw = next(x for x in rows2 if x["tid"] == t["id"])
                    if d(nw["ps"]) > d(o["ps"]):
                        succ_moved += 1

            # 专项计划里挂接该 tid 的行是否同步
            sp2 = {}
            for name, fn, cols, widths in sp.PLANS:
                sp2[name] = fn(cfg, cal, tasks2, asof)
            sp_bad, sp_hit = [], 0
            for name in sp_rows:
                for r1, r2 in zip(sp_rows[name], sp2[name]):
                    if tid not in str(r1.get(sp.TID_COL, "")):
                        continue
                    sp_hit += 1
                    for k in ("计划完成", "计划进场时间", "计划送检时间", "专家论证时间"):
                        v1, v2 = d(r1.get(k)), d(r2.get(k))
                        if v1 and v2 and (v2 - v1).days <= 0 and delta > 0:
                            sp_bad.append(
                                f"[{name}] 序号 {r1['序号']} {k} 未跟随（{r1[k]}→{r2[k]}）")

            ck("D1", not bad2 and not sp_bad,
               f"扰动联动：{tid} 推迟 {days} 天 → 实际后移 {delta} 天；"
               f"各视图全部同步；紧后 {succ_moved} 条同步顺延；"
               f"专项计划挂接该工序 {sp_hit} 行全部跟随",
               bad2[:10] + sp_bad[:10])

    return rows, views, sp_rows, tc, issues


def _win(kind, key, key_w):
    if kind == "year":
        return d(f"{int(key)}-01-01"), d(f"{int(key)}-12-31")
    if kind == "month":
        y, m = (int(x) for x in str(key).split("-"))
        lo = d(f"{y}-{m:02d}-01")
        nxt = d(f"{y + (m == 12)}-{(m % 12) + 1:02d}-01")
        return lo, nxt - timedelta(days=1)
    if kind == "week":
        a = d(key_w)
        lo = a - timedelta(days=a.weekday())
        return lo, lo + timedelta(days=6)
    lo = d(key_w)
    return lo, lo


def main():
    ap = argparse.ArgumentParser(description="计划联动校验")
    ap.add_argument("config")
    ap.add_argument("--asof", default=None)
    ap.add_argument("--push", default="E04_1@F1:10",
                    help="扰动：任务编号:推迟天数，默认把 1#楼主体结构首层推 10 天")
    ap.add_argument("--json", default=None, help="结果另存 json")
    ap.add_argument("--no-push", action="store_true")
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    asof = args.asof or cfg.get("asof") or "2027-12-01"
    push = None if args.no_push else args.push

    rows, views, sp_rows, tc, issues = run(cfg, DEFAULT_TPL, asof, push)

    print(f"\n项目：{cfg.get('project', '')}｜基准日 {asof}｜台账 {len(rows)} 条｜工期 {tc:.0f} 天")
    print("=" * 74)
    for code, ok, msg, detail in RESULT:
        print(f"  {'PASS' if ok else 'FAIL'}  {code}  {msg}")
        for x in detail:
            print(f"          · {x}")
    print("=" * 74)
    nfail = sum(1 for _, ok, _, _ in RESULT if not ok)
    print(f"{'全部通过' if nfail == 0 else f'{nfail} 项未通过'}："
          f"{len(RESULT) - nfail}/{len(RESULT)}")

    if args.json:
        out = [{"code": c, "pass": ok, "msg": m, "detail": dt} for c, ok, m, dt in RESULT]
        json.dump(out, open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"结果已存 {args.json}")

    sys.exit(0 if nfail == 0 else 1)


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
