#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for stats_chart.py (stdlib only, temp files inside tests/)."""
import atexit
import io
import json
import math
import os
import shutil
import stat
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import stats_chart as sc


def _cleanup_tmp():
    # 清理 tests/ 下本次及历史遗留的所有 _ut_ 目录（Windows 文件锁/扫描瞬时占用时退避重试）
    import stat as _stat
    for _attempt in range(20):
        names = [d for d in os.listdir(HERE) if d.startswith("_ut_") and os.path.isdir(os.path.join(HERE, d))]
        if not names:
            return
        for nm in names:
            d = os.path.join(HERE, nm)
            def _onerr(func, p, _e):
                try:
                    os.chmod(p, _stat.S_IWRITE)
                    func(p)
                except OSError:
                    pass
            try:
                shutil.rmtree(d, onerror=_onerr)
            except OSError:
                pass
        if not any(d.startswith("_ut_") for d in os.listdir(HERE)):
            return
        time.sleep(0.2)


_TMP_ROOT = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(_cleanup_tmp)


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = sc.main(argv)
    return code, out.getvalue(), err.getvalue()


class StatsChartTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="st_", dir=_TMP_ROOT)

    def _csv(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def test_demo_clean_and_en_no_chinese(self):
        for lang in ("zh", "en"):
            c, out, _ = run_cli(["--demo", "--lang", lang])
            self.assertEqual(c, 0, out)
            self.assertIn("SVG", out)
            if lang == "en":
                self.assertNotRegex(out, r"[一-龥]")

    def test_group_sd_and_svg_errorbars_xml_valid(self):
        # group A: 10,12,14 -> mean 12, SD = sqrt(8/3)? sample stdev of (10,12,14) = sqrt(4)=2.0
        p = self._csv("g.csv", "grp,val\nA,10\nA,12\nA,14\nB,20\nB,22\nB,24\n")
        svgp = os.path.join(self.dir, "out", "chart.svg")
        c, out, _ = run_cli([p, "--group", "grp", "--value", "val", "--svg-out", svgp, "--target", "15", "--title", "A & B <test>", "--lang", "en"])
        self.assertEqual(c, 0, out)
        self.assertNotRegex(out, r"[一-龥]")
        self.assertTrue(os.path.isfile(svgp))
        raw = open(svgp, encoding="utf-8").read()
        root = ET.fromstring(raw)  # raises if invalid XML (e.g. unescaped & or < in title)
        self.assertTrue(raw.startswith("<svg"))
        self.assertIn("A &amp; B &lt;test&gt;", raw)
        # 2 bars (rect for bars + 1 background rect = 3 rects)
        rects = root.findall("{http://www.w3.org/2000/svg}rect")
        self.assertEqual(len(rects), 3, len(rects))
        # json summary check of computed SD = 2.0
        cj, outj, _ = run_cli([p, "--group", "grp", "--value", "val", "--format", "json", "--lang", "en"])
        d = json.loads(outj)
        self.assertAlmostEqual(d["rows"][0]["mean"], 12.0)
        self.assertAlmostEqual(d["rows"][0]["sd"], 2.0)
        self.assertEqual(d["rows"][0]["n"], 3)

    def test_line_mode_and_skipped_rows_warn(self):
        p = self._csv("line.csv", "time,v\n0,1.0\n1,bad\n2,3.0\n3,5.0\n")
        c, out, _ = run_cli([p, "--kind", "line", "--value", "v", "--strict", "--lang", "en"])
        self.assertEqual(c, 1, out)  # --strict turns skipped-row WARN into rc=1
        self.assertIn("STATS_SKIPPED_ROWS", out)
        self.assertIn("n", out)
        # without --strict returns 0
        self.assertEqual(run_cli([p, "--kind", "line", "--value", "v"])[0], 0)

    def test_input_errors_rc2_no_traceback(self):
        self.assertEqual(run_cli([os.path.join(self.dir, "none.csv")])[0], 2)
        bad = self._csv("bad.csv", "name,val\na,xx\nb,yy\n")
        c, _o, err = run_cli([bad, "--lang", "en"])
        self.assertEqual(c, 2)
        self.assertIn("[ERROR]", err)
        self.assertNotIn("Traceback", err)

    def test_no_svg_written_without_svg_out(self):
        p = self._csv("g2.csv", "grp,val\nA,1\nA,3\n")
        cwd_before = set(os.listdir(os.getcwd()))
        c, out, _ = run_cli([p, "--group", "grp", "--value", "val", "--lang", "en"])
        self.assertEqual(c, 0, out)
        self.assertFalse(any(f.endswith(".svg") for f in os.listdir(os.getcwd()) if f not in cwd_before))


if __name__ == "__main__":
    unittest.main(verbosity=2)
