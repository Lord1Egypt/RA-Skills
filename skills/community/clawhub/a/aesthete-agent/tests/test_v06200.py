# -*- coding: utf-8 -*-
"""test_v06200 — 0.62 L1 渲染级审美不变量:
干净页 PASS;渐变/阴影/圆角/字号/对比/横向溢出受控退化必被抓;基线比较。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import render_audit as ra  # noqa: E402

DEMO = os.path.join(ROOT, "docs", "demo")
ACCENT = "EA526F"
TMP = tempfile.mkdtemp(prefix="t620_")


def _html(name):
    with open(os.path.join(DEMO, name), encoding="utf-8") as f:
        return f.read()


def _inject(name, css):
    p = os.path.join(TMP, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(_html("report-2026.html").replace("</head>", f"<style>{css}</style></head>"))
    return p


def _codes(findings):
    return {f["code"] for f in findings}


class TestRenderAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            ra.measure(os.path.join(DEMO, "report-2026.html"), 390, 844, ACCENT)
        except Exception as e:
            raise unittest.SkipTest(f"render unavailable: {type(e).__name__}: {e}")

    def test_clean_report_desktop(self):
        d = ra.measure(os.path.join(DEMO, "report-2026.html"), 1440, 900, ACCENT)
        f = ra.audit(d, 1440, ACCENT)
        self.assertFalse([x for x in f if x["sev"] == "P1"], f)

    def test_clean_report_mobile(self):
        d = ra.measure(os.path.join(DEMO, "report-2026.html"), 390, 844, ACCENT)
        f = ra.audit(d, 390, ACCENT)
        self.assertFalse([x for x in f if x["sev"] == "P1"], f)

    def test_degrade_surface(self):
        p = _inject("surface.html",
                    "body{background:linear-gradient(180deg,#F6F2EB,#111)!important}"
                    ".ledger{border-radius:28px!important;box-shadow:0 8px 24px #000!important}")
        d = ra.measure(p, 1440, 900, ACCENT)
        codes = _codes(ra.audit(d, 1440, ACCENT))
        for c in ("gradient", "radius", "shadow"):
            self.assertIn(c, codes)

    def test_degrade_text(self):
        p = _inject("text.html", ".deck{font-size:9px!important;color:#F6F2EB!important}")
        d = ra.measure(p, 1440, 900, ACCENT)
        codes = _codes(ra.audit(d, 1440, ACCENT))
        self.assertIn("font-floor", codes)
        self.assertIn("contrast", codes)

    def test_degrade_overflow(self):
        p = _inject("overflow.html", ".wrap{width:1500px!important;max-width:none!important}")
        d = ra.measure(p, 390, 844, ACCENT)
        codes = _codes(ra.audit(d, 390, ACCENT))
        self.assertIn("overflow-page", codes)

    def test_baseline_compare(self):
        base = json.load(open(os.path.join(ROOT, "tests", "baselines", "render",
                                           "report-1440.json"), encoding="utf-8"))
        cur = json.loads(json.dumps(base))
        cur["maxLine"] = base["maxLine"] + 5
        cur["image"]["whitespace"] = base["image"]["whitespace"] - 0.1
        regs = {x["code"] for x in ra.compare(base, cur)}
        self.assertIn("baseline-maxLine", regs)
        self.assertIn("baseline-whitespace", regs)


if __name__ == "__main__":
    unittest.main()
