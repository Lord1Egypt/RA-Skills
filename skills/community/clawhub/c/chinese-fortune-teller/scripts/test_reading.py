"""python3 scripts/test_reading.py - chart, luck-cycle and palace checks."""
from datetime import datetime, timedelta

from reading import build

r = build(datetime(1990, 5, 15, 14, 30), "female", "en")
assert r["bazi"] == "年柱〔庚午〕、月柱〔辛巳〕、日柱〔庚辰〕、時柱〔癸未〕", r["bazi"]
assert (r["pan_summary"], r["start_age"], r["zodiac"]) == ("陽遁4局 · 立夏", 3.17, "Horse"), r
assert len(r["palace_scores"]) == 9
assert "時柱〔丙子〕" in build(datetime(1990, 5, 15, 0, 30), None, "zh")["bazi"], "midnight birth"

# 起運: 陽男陰女 count forward to the next 節, 陰男陽女 back to the last one.
start = lambda at, gender: build(at, gender, "zh")["start_age"]
assert start(datetime(1990, 5, 15, 14, 30), "male") == 7.23
assert (start(datetime(1985, 8, 20, 10), "male"), start(datetime(1985, 8, 20, 10), "female")) == (4.17, 6.21)

# 月柱大運 (辛巳 backward), in the chart; 填實 when the pillar's branch is void.
assert [c["pillar"] for c in r["luck_pillars"][:4]] == ["庚辰", "己卯", "戊寅", "丁丑"], r["luck_pillars"]
fourth = r["luck_pillars"][3]
assert (fourth["ages"], fourth["stem_palace"], fourth["branch_palace"], fourth["path_palace"]) == ("33-42", "乾", "艮", "巽")
y2028 = build(datetime(1990, 5, 15, 14, 30), "female", "en", 2028)["annual"][0]
assert y2028["pillar"] == "戊申" and [v["type"] for v in y2028["void_triggers"]] == ["填實"], y2028

# Two weeks of charts against rules written out here, not taken from the engine.
RING = dict(zip("坎艮震巽離坤兌乾", ("休門", "生門", "傷門", "杜門", "景門", "死門", "驚門", "開門")))
STRIKE = {"戊": "震", "己": "坤", "庚": "艮", "辛": "離", "壬": "巽", "癸": "巽"}
FORCED = {"傷門": "艮坤", "杜門": "艮坤", "開門": "震巽", "驚門": "震巽", "景門": "乾兌", "休門": "離", "生門": "坎", "死門": "坎"}
for first in (datetime(2026, 1, 5, 1), datetime(2026, 8, 5, 1)):  # 陽遁, 陰遁
    for step in range(168):
        chart = build(first + timedelta(hours=2 * step), None, "zh")
        doors = {p["palace"]: p["door"] for p in chart["palace_scores"] if p["door"]}
        order, home = [doors[p] for p in RING], list(RING.values())
        turn = home.index(order[0])
        assert order == home[turn:] + home[:turn], ("doors keep their clockwise order", chart["time"])
        if "時柱〔甲" in chart["bazi"]:
            assert doors == RING, ("甲時 is 伏吟", chart["time"])
        for p in chart["palace_scores"]:
            if p["palace"] == "中":
                continue
            harms = " ".join(p["harms"])
            assert ("門迫" in harms) == (p["palace"] in FORCED[p["door"]]) == ("門迫" in " ".join(p["patterns"])), p
            assert ("擊刑" in harms) == ("六儀擊刑" in " ".join(p["patterns"])), p
            assert all(STRIKE[h[3]] == p["palace"] for h in p["harms"] if h.startswith("擊刑")), p
print("ok")
