#!/usr/bin/env python3
"""distribution_gate.py — 量產配分發閘門（焗米 Skill 包）

原則：做一款新作，必須配分發動作；外部開始（external starts）沒在漲時，
分發配重要加倍。沒配分發的新作不放行——產量不是成績，真玩家才是。

用法:
  python3 distribution_gate.py --json '{"title":"躲水桶","channels":["bluesky"],
      "utm":"utm_source=bluesky&utm_medium=post&utm_campaign=dodge",
      "distribution_actions":2,"external_trend":"flat"}'
  python3 distribution_gate.py --file plan.json
  echo '{...}' | python3 distribution_gate.py -
  python3 distribution_gate.py --self-test     # 三情境實跑

輸入欄位（中英別名皆可）:
  title/標題            新作名稱（選填，僅顯示）
  channels/管道         分發管道清單，如 ["bluesky","itch"]（或單一字串）
  utm                   UTM 字串或物件 {utm_source, utm_medium, utm_campaign}
  distribution_actions/分發動作數  已排定的分發動作數（整數）
  external_trend/外部開始趨勢     up|flat|down|unknown（漲/平/跌/未知）

判定:
  G1 無管道或分發動作數 = 0        → 擋（無分發配對）
  G2 無 UTM（缺 utm_source）       → 擋（量不到來源 = 白推）
  G3 外部趨勢非 up 且動作數 < 2    → 擋（外部未增需 ≥2 動作）
  其餘                              → 放行
exit: 0 放行 / 1 擋下 / 2 用法或輸入錯誤。--json-out 輸出機器可讀 JSON。
"""
import argparse, json, sys

TREND_ALIASES = {"up": "up", "rising": "up", "漲": "up", "上升": "up", "增加": "up",
                 "flat": "flat", "平": "flat", "持平": "flat",
                 "down": "down", "跌": "down", "下降": "down", "減少": "down",
                 "unknown": "unknown", "未知": "unknown", "": "unknown"}


def pick(d, *keys, default=None):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return default


def normalize(plan: dict) -> dict:
    channels = pick(plan, "channels", "channel", "管道", default=[])
    if isinstance(channels, str):
        channels = [c.strip() for c in channels.replace("，", ",").split(",") if c.strip()]
    utm = pick(plan, "utm", "UTM", default="")
    if isinstance(utm, dict):
        utm = "&".join(f"{k}={v}" for k, v in utm.items() if v)
    actions = pick(plan, "distribution_actions", "actions", "分發動作數", default=0)
    try:
        actions = int(actions)
    except (TypeError, ValueError):
        actions = 0
    trend_raw = str(pick(plan, "external_trend", "trend", "外部開始趨勢",
                         default="unknown")).strip().lower()
    return {"title": str(pick(plan, "title", "標題", "name", default="(未命名)")),
            "channels": list(channels or []), "utm": str(utm or ""),
            "distribution_actions": actions,
            "external_trend": TREND_ALIASES.get(trend_raw, "unknown")}


def judge(plan: dict) -> dict:
    p = normalize(plan)
    reasons, blocks = [], []
    if not p["channels"] or p["distribution_actions"] <= 0:
        blocks.append("G1 無分發配對：新作必須配至少 1 個管道 + 1 個分發動作，"
                      f"目前管道={p['channels'] or '無'}、動作數={p['distribution_actions']}")
    else:
        reasons.append(f"分發配對 OK：管道 {','.join(p['channels'])}，動作 {p['distribution_actions']} 個")
    if "utm_source=" not in p["utm"]:
        blocks.append("G2 無 UTM：缺 utm_source，推了也量不到來源，先補 UTM 再來")
    else:
        reasons.append(f"UTM OK：{p['utm']}")
        if "utm_campaign=" not in p["utm"]:
            reasons.append("提醒：UTM 缺 utm_campaign，建議補上以分辨是哪一款")
    if p["external_trend"] != "up" and p["distribution_actions"] < 2:
        blocks.append(f"G3 外部開始趨勢={p['external_trend']}（未增），"
                      f"分發動作需 ≥2，目前 {p['distribution_actions']} 個")
    elif p["external_trend"] == "up":
        reasons.append("外部開始趨勢 up：維持至少 1 個分發動作即可")
    else:
        reasons.append(f"外部未增但已配 {p['distribution_actions']} 個分發動作（≥2），過 G3")
    return {"title": p["title"], "verdict": "BLOCK" if blocks else "PASS",
            "pass": not blocks, "blocks": blocks, "reasons": reasons, "input": p}


def self_test() -> int:
    cases = [
        ("情境1 無分發配對→擋",
         {"title": "樓梯瀑布躲水桶", "channels": [], "utm": "",
          "distribution_actions": 0, "external_trend": "flat"}, False),
        ("情境2 外部未增只配1動作→擋",
         {"title": "夜市撈罐頭", "channels": ["bluesky"],
          "utm": "utm_source=bluesky&utm_medium=post&utm_campaign=night-market",
          "distribution_actions": 1, "external_trend": "down"}, False),
        ("情境3 外部未增配2動作+UTM→放行",
         {"title": "凌晨三點不要吵", "channels": ["bluesky", "itch"],
          "utm": "utm_source=bluesky&utm_medium=post&utm_campaign=dont-wake",
          "distribution_actions": 2, "external_trend": "flat"}, True),
    ]
    ok_all = True
    for name, plan, expect_pass in cases:
        r = judge(plan)
        ok = r["pass"] == expect_pass
        ok_all &= ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: verdict={r['verdict']}")
        for b in r["blocks"]:
            print(f"    擋: {b}")
        for s in r["reasons"]:
            print(f"    理由: {s}")
    print(f"self-test: {sum(judge(p)['pass'] == e for _, p, e in cases)}/{len(cases)}")
    return 0 if ok_all else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="量產配分發閘門")
    ap.add_argument("file", nargs="?", help="企劃 JSON 檔路徑，或 - 讀 stdin")
    ap.add_argument("--file", dest="file_opt")
    ap.add_argument("--json", dest="json_str", help="直接給 JSON 字串")
    ap.add_argument("--json-out", action="store_true", help="輸出機器可讀 JSON")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    raw = None
    if a.json_str:
        raw = a.json_str
    elif a.file_opt or a.file:
        path = a.file_opt or a.file
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    if raw is None:
        ap.print_usage()
        return 2
    try:
        plan = json.loads(raw)
        if not isinstance(plan, dict):
            raise ValueError("企劃 JSON 必須是物件")
    except (ValueError, OSError) as e:
        print(f"ERROR 輸入不是合法企劃 JSON: {e}")
        return 2
    r = judge(plan)
    if a.json_out:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"{'✅ 放行 PASS' if r['pass'] else '⛔ 擋下 BLOCK'} 《{r['title']}》")
        for b in r["blocks"]:
            print(f"  擋: {b}")
        for s in r["reasons"]:
            print(f"  理由: {s}")
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
