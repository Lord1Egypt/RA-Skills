# -*- coding: utf-8 -*-
"""test_v07200 — 0.72 手机专门版式:表格标签行 / 横滑图版带 / 全宽按钮。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import kit, render  # noqa: E402


class TestMobileNative(unittest.TestCase):
    def test_table_has_labels(self):
        html = kit.table(["No.", "作品"], [["01", "花篮"]])
        self.assertIn('class="tbl"', html)
        self.assertIn('data-label="No."', html)
        self.assertIn('data-label="作品"', html)

    def test_css_rules_present(self):
        with open(os.path.join(ROOT, "engine", "examples", "worlds", "event.json"),
                  encoding="utf-8") as f:
            doc = json.load(f)
        css = kit.css(render.WORLDS[doc["world"]])
        for needle in ("scroll-snap-type:x mandatory", "content:attr(data-label)",
                       "flex-direction:row", ".btn{{width:100%}}".replace("{{", "{").replace("}}", "}")):
            self.assertIn(needle, css)

    def test_hero_ratio_on_mobile(self):
        css = kit.css(render.WORLDS["product"])
        self.assertIn("aspect-ratio:4/5", css)


if __name__ == "__main__":
    unittest.main()
