"""python3 scripts/test_render.py - the page shows the script's chart and never runs the reading's text."""
from datetime import datetime

from reading import build
from render import page, tone

chart = build(datetime(1990, 5, 15, 14, 30), "female", "en")
html = page(chart, {"question": "<script>alert(1)</script>", "art": "dream",
                    "cards": [{"title": "A", "tone": '"><b>', "body": "one\n- <img src=x>"}],
                    "next": ["And love?"], "labels": {"reading": "Lectura"}}, "es")

assert "<script" not in html and "<img src=x>" not in html and '"><b>' not in html, "unescaped input"
assert html.count("<details class=\"cell") == 8 and "庚午" in html and "Lectura" in html
assert "<li><" not in html and "And love?" in html and 'lang="es"' in html
assert tone({"score": 95, "patterns": ["六儀擊刑: 極凶"]}) == "avoid", "severe pattern beats a high score"
for note in ("三奇入墓: …", "青龍逃走: …", "騰蛇妖嬌: …"):
    assert tone({"score": 95, "patterns": [note]}) == "caution", note
assert tone({"score": 95, "patterns": ["青龍逃走: …", "六儀擊刑: 極凶"]}) == "avoid", "avoid beats caution"
assert tone({"score": 95, "patterns": [], "harms": ["空亡（申）"]}) == "caution" and tone({"score": 60, "patterns": []}) == ""
assert "waiting" not in page(chart, {}, "zh") and "解讀撰寫中" in page(chart, {}, "zh"), "chart-only page"
assert "丁丑" in html and "33-42" in html and "空亡（申）" in html, "luck pillars and harms on the page"
print("ok")
