# -*- coding: utf-8 -*-
"""test_v03700 — 0.37.0 回归:暗幕双向别名(dark 主→light 别名;light 主→dark 别名)。"""
import io
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import token_sheet  # noqa: E402

PAL = "01161E,124559,598392,AEC3B0,EFF6E0"
TMP = tempfile.mkdtemp(prefix="t370_")


class TestBidirectionalAlias(unittest.TestCase):
    def test_light_primary_gets_dark_alias(self):
        out = os.path.join(TMP, "l")
        token_sheet.emit([h.upper() for h in PAL.split(",")], out_base=out, dark=False)
        css = io.open(out + ".css", encoding="utf-8").read()
        self.assertIn("@media (prefers-color-scheme: dark){", css)
        self.assertNotIn("@media (prefers-color-scheme: light){", css)

    def test_dark_primary_gets_light_alias(self):
        out = os.path.join(TMP, "d")
        token_sheet.emit([h.upper() for h in PAL.split(",")], out_base=out, dark=True)
        css = io.open(out + ".css", encoding="utf-8").read()
        self.assertIn("@media (prefers-color-scheme: light){", css)
        self.assertNotIn("@media (prefers-color-scheme: dark){", css)

    def test_alias_values_differ_from_primary(self):
        out = os.path.join(TMP, "d2")
        payload, _ = token_sheet.emit([h.upper() for h in PAL.split(",")],
                                      out_base=out, dark=True)
        css = io.open(out + ".css", encoding="utf-8").read()
        m = re.search(r"@media \(prefers-color-scheme: light\)\{\n:root\{([^}]*)\}", css)
        self.assertIsNotNone(m)
        got = re.search(r"--bg:#([0-9A-F]{6})", m.group(1)).group(1)
        self.assertNotEqual(got, payload["tokens"]["bg"], "别名幕 --bg 必须不同于主幕")


if __name__ == "__main__":
    unittest.main()
