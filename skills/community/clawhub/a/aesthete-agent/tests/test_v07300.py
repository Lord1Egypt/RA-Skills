# -*- coding: utf-8 -*-
"""test_v07300 — 0.73 L4 修复适配器:发现→字面补丁→复检。"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import repair  # noqa: E402

BAD = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="#F4F0E8,#1A1816,#A84632"><title>bad</title><style>
*{box-sizing:border-box;margin:0}
body{background:#F4F0E8;color:#1A1816;font:400 15px/1.7 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif}
.wrap{padding:24px}h1{font-size:40px}.tiny{font-size:10px;color:#1A1816}
.btn{display:inline-flex;min-height:36px;padding:0 12px;background:linear-gradient(#fff,#000);
  border-radius:12px;box-shadow:0 2px 8px #000;color:#1A1816;text-decoration:none}
</style></head><body><div class="wrap"><h1>测试标题</h1><p class="tiny">小字说明</p>
<a class="btn" href="#x">按钮</a>
<img src="assets/hokusai/hero.jpg" alt="a" width="10" height="10">
<img src="assets/hokusai/bird.jpg" alt="b" width="10" height="10"></div></body></html>
"""


class TestRepair(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        # 素材相对路径要能解析:把用例页放进 demo 目录的临时名
        self.page = os.path.join(ROOT, "docs", "demo", "_t07300.html")
        with open(self.page, "w", encoding="utf-8", newline="\n") as f:
            f.write(BAD)

    def tearDown(self):
        for p in (self.page, self.page + ".bak"):
            if os.path.exists(p):
                os.remove(p)
        self.tmp.cleanup()

    def test_dry_run_leaves_file(self):
        before = open(self.page, encoding="utf-8").read()
        r = repair.repair(self.page, apply=False)
        self.assertIn("font-floor", r["applied"])
        self.assertIn("gradient", r["applied"])
        self.assertEqual(r["after"]["p1"], 0)
        self.assertEqual(open(self.page, encoding="utf-8").read(), before)

    def test_apply_backup_and_clean(self):
        r = repair.repair(self.page, apply=True)
        self.assertTrue(os.path.exists(self.page + ".bak"))
        self.assertEqual(r["after"]["p1"], 0)
        self.assertEqual(r["after"]["p2"], 0)
        html = open(self.page, encoding="utf-8").read()
        self.assertIn('loading="lazy"', html)
        self.assertNotIn("gradient(", html)

    def test_clean_page_noop(self):
        r = repair.repair(os.path.join(ROOT, "docs", "demo", "w-docs.html"))
        self.assertEqual(r["applied"], [])


if __name__ == "__main__":
    unittest.main()
