# -*- coding: utf-8 -*-
"""模型口体检（只读本机，零凭证零积分）
用法：python3 model_rates.py [--quota | --advice]
做三件事：
  1. 从 WorkBuddy 产品配置缓存读出全部模型与倍率（credits，x0.00=免费）；
  2. 对照 workbuddy.db 里 ACTIVE/PAUSED 未删卡的 model_id，找两类异常：
     ①卡锁在免费口（x0.00）＝断供风险；②卡锁的模型倍率 > 当前最低付费倍率×1.5＝有更便宜档没跟上；
  3. 输出建议清单（只建议不擅改，改不改由用户拍板）。
退出码：0=无异常；1=有免费口卡；2=有更便宜档可用。两者同时=3。
"""
import glob, json, os, sqlite3, sys

DB = os.path.expanduser("~/.workbuddy/workbuddy.db")
CACHE_GLOB = os.path.expanduser("~/.workbuddy/cache/acc-product-config-v3-*.json")


def load_rates():
    rates = {}
    for p in glob.glob(CACHE_GLOB):
        try:
            d = json.load(open(p))
        except Exception:
            continue
        stack = [d]
        while stack:
            o = stack.pop()
            if isinstance(o, dict):
                mid, cr = o.get("id"), o.get("credits")
                if isinstance(mid, str) and isinstance(cr, str) and cr.startswith("x"):
                    try:
                        rates[mid] = float(cr[1:])
                    except ValueError:
                        pass
                stack.extend(o.values())
            elif isinstance(o, list):
                stack.extend(o)
    return rates


def main():
    rates = load_rates()
    if not rates:
        print("ERR 未找到模型倍率配置缓存")
        return 3
    paid = {k: v for k, v in rates.items() if v > 0}
    cheapest = min(paid.values()) if paid else None
    cheapest_ids = sorted(k for k, v in paid.items() if v == cheapest) if paid else []

    print("== 模型倍率表（本机缓存实读，%d 个）==" % len(rates))
    for k in sorted(rates, key=lambda x: rates[x]):
        print("  %-28s x%.2f%s" % (k, rates[k], "  ←免费口" if rates[k] == 0 else ""))

    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    rows = con.execute(
        "SELECT id,name,model_id FROM automations WHERE deleted_at IS NULL AND status IN ('ACTIVE','PAUSED')"
    ).fetchall()

    print("\n== 卡体检（%d 张活卡）==" % len(rows))
    free_cards, expensive_cards = [], []
    for cid, name, mid in rows:
        r = rates.get(mid)
        if r is None:
            print("  [?] %-22s model=%s 倍率未知（缓存没这个模型，可能是新模型或已下架）" % (name[:22], mid))
        elif r == 0:
            free_cards.append((cid, name, mid))
            print("  [!] %-22s model=%-16s 免费口·断供风险 → 建议 %s" % (name[:22], mid, cheapest_ids))
        elif cheapest is not None and r > cheapest * 1.5:
            expensive_cards.append((cid, name, mid, r))
            print("  [$] %-22s model=%-16s x%.2f 比最低付费档(x%.2f %s)贵一截" % (name[:22], mid, r, cheapest, cheapest_ids))

    rc = 0
    if free_cards:
        rc |= 1
    if expensive_cards:
        rc |= 2
    print("\n== 结论 ==")
    if rc == 0:
        print("全部活卡都在付费口且无显著更便宜档，正常。")
    if free_cards:
        print("免费口卡 %d 张，清单：%s" % (len(free_cards), ",".join(n[:18] for _, n, _ in free_cards)))
    if expensive_cards:
        print("可降档卡 %d 张，清单：%s" % (len(expensive_cards), ",".join(n[:18] for _, n, _, _ in expensive_cards)))
    if cheapest_ids:
        print("当前最低付费倍率 x%.2f：%s" % (cheapest, cheapest_ids))
    return rc


def quota(db_path=None):
    """免费额度探针（分口版）：官方不公布免费 token 数，用 session_usage×sessions.model 实测反推。
    - token 按会话累计、跟口无关；credit_json 是 WorkBuddy 平台积分扣减（key 为内部用量记录 id，非模型名）；
    - 必须按 sessions.model 分口统计，否则免费口/付费口混算（混算无意义）；
    - 外部自定义 API（custom-local）不走 WorkBuddy 积分体系，扣 0 分≠吃免费额度——探针只测官方口，
      外部口 token 花的是自己买的外部额度，本表测不到也不需要测（它无平台断供问题）。"""
    import datetime
    rates = load_rates()
    free_ids = {k for k, v in rates.items() if v == 0}
    con = sqlite3.connect("file:%s?mode=ro" % (db_path or DB), uri=True)
    rows = con.execute(
        "SELECT s.model, u.used, u.credit_json, u.updated_at "
        "FROM session_usage u JOIN sessions s ON s.id = u.session_id "
        "ORDER BY u.updated_at"
    ).fetchall()
    days = {}  # date -> model -> [n, token, credits]
    for m, used, cj, ts in rows:
        d = datetime.datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d")
        try:
            credits = sum(json.loads(cj or "{}").values())
        except Exception:
            credits = 0.0
        a = days.setdefault(d, {}).setdefault(m or "(口未记录)", [0, 0, 0.0])
        a[0] += 1
        a[1] += used
        a[2] += credits
    print("【免费额度探针·分口实测账本】(session_usage×sessions.model，按口分组)")
    print("日期         口                       会话  token      平台积分")
    for d in sorted(days)[-14:]:
        flag = " ←今天" if d == datetime.date.today().strftime("%Y-%m-%d") else ""
        first = True
        for m, (n, tok, cr) in sorted(days[d].items(), key=lambda x: -x[1][1]):
            tag = ""
            if m in free_ids:
                tag = "  ←官方免费口(吃平台额度)"
            elif m.startswith("custom"):
                tag = "  ←外部自定义口(自己买的外部token,平台测不到)"
            print("%s  %-24s %4d  %9d  %10.1f%s%s" % (
                d if first else "           ", m, n, tok, cr, tag, flag if first else ""))
            first = False
    print("\n解读：①免费额度估计＝『官方免费口』行的 token 合计，每天不同（额度按参与热度分配）；")
    print("      ②付费口积分＝真实扣减，混口合计无意义（按口分开看）；")
    print("      ③外部自定义口扣 0 分但≠免费额度——token 走外部账单，本探针测不到，属正常。")


def advice():
    """选型建议卡：聊天用免费口、任务卡锁最低付费口，附免费额度规则与对账入口。"""
    rates = load_rates()
    paid = {k: v for k, v in rates.items() if v > 0}
    free = [k for k, v in rates.items() if v == 0]
    cheapest = min(paid.values()) if paid else None
    cheap_ids = sorted(k for k, v in paid.items() if v == cheapest) if paid else []
    lite_ids = [k for k, v in paid.items() if v <= cheapest * 1.5] if paid else []
    print("【模型选型建议卡】(生成于本机配置缓存实读)")
    print("1. 聊天用：免费口 %s —— 额度官方不公布固定 token 数（按参与热度分配、用完才提示、UI 有额度格）；" % free)
    print("   对账入口＝App「套餐与积分→消耗明细」逐笔看真实扣减，恒为 0 即在免费额度内。")
    print("2. 任务/自动化卡锁：最低付费档 %s (x%.2f)；近距备选 %s。" % (cheap_ids, cheapest or 0, lite_ids))
    print("3. 免费口三风险：额度用完即断（自动化任务半途而废）、限免窗口随时到期、倍率随平台调整——任务卡禁用免费口。")
    print("4. 本脚本同仓体检模式（无参数运行）可查所有活卡是否漏锁免费口。")


if __name__ == "__main__":
    if "--quota" in sys.argv:
        quota()
    elif "--advice" in sys.argv:
        advice()
    else:
        sys.exit(main())
