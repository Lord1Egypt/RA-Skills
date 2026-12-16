"""python3 scripts/test_reading.py - these values matched the ParallelU server on 2026-12-14."""
from datetime import datetime

from reading import build

r = build(datetime(1990, 5, 15, 14, 30), "female", "en")
assert r["bazi"] == "年柱〔庚午〕、月柱〔辛巳〕、日柱〔庚辰〕、時柱〔癸未〕", r["bazi"]
assert (r["pan_summary"], r["start_age"], r["zodiac"]) == ("陽遁4局 · 小满", 7.33, "Horse"), r
assert len(r["palace_scores"]) == 9
assert "時柱〔丙子〕" in build(datetime(1990, 5, 15, 0, 30), None, "zh")["bazi"], "midnight birth"
print("ok")
