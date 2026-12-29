# -*- coding: utf-8 -*-
"""datasheet_gate.py CLI 门禁回归（P0-3 黄金向量 / 元数据 Section-Table / 最终状态对 spec）。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "scripts", "datasheet_gate.py")


def run_cli(args):
    return subprocess.run([sys.executable, SCRIPT] + args, capture_output=True, text=True, encoding="utf-8")


class TestDatasheetGate(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _w(self, name, obj):
        p = os.path.join(self.tmpdir, name)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        return p

    def test_selftest_passes(self):
        r = run_cli(["--selftest"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_golden_crc_and_mask_block_wrong(self):
        # CRC-8("123456789") = 0xF4
        good = self._w("good.json", {"vectors": [{
            "id": "v1", "type": "crc", "section": "7.2", "source": "datasheet Table 12",
            "input": {"snapshot": list(b"123456789"), "crc": {"poly": 7, "init": 0}},
            "expected": 0xF4,
        }]})
        r = run_cli(["golden", "--vectors", good, "--strict"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(json.loads(r.stdout)["pass"])

        # 6-channel bitmap mask 0x77: writing 0xFF sets reserved/unused bits -> rc=1 even without --strict
        bad = self._w("bad.json", {"vectors": [{
            "id": "bm", "type": "bitmap-mask", "section": "8.1", "source": "reg table",
            "input": {"value": "0xFF", "mask": "0x77"}, "expected": "0x77",
        }]})
        rb = run_cli(["golden", "--vectors", bad])
        self.assertEqual(rb.returncode, 1, rb.stdout)
        self.assertFalse(json.loads(rb.stdout)["pass"])

    def test_golden_unverified_source_strict_only(self):
        v = self._w("nosrc.json", {"vectors": [{
            "id": "v2", "type": "adc", "source": "", "section": "",
            "input": {"vin": 1.0, "vref": 3.3, "bits": 12}, "expected": 1241,
        }]})
        d = run_cli(["golden", "--vectors", v])
        self.assertEqual(d.returncode, 0, d.stdout)  # default rc=0 with unverifiedItems>0 -> must read JSON
        self.assertEqual(json.loads(d.stdout)["summary"]["unverifiedItems"], 1)
        s = run_cli(["golden", "--vectors", v, "--strict"])
        self.assertEqual(s.returncode, 1, s.stdout)

    def test_metadata_missing_section_table_unverified(self):
        m = self._w("meta.json", {"registers": [{
            "name": "CTRL", "address": "0x00",
            "fields": [{"name": "EN", "offset": 0, "width": 1, "access": "RW", "resetValue": 0}],
            "reserved": "0xFFFFFFFE", "writeSemantics": "直写", "readSemantics": "普通读", "evidence": "p.10",
            "section": "", "table": "T1",
        }]})
        r = run_cli(["check-metadata", "--meta", m, "--strict"])
        self.assertEqual(r.returncode, 1)
        self.assertTrue(json.loads(r.stdout)["unverified"])

    def test_final_state_brr_and_timer_and_missing_readback(self):
        spec = self._w("spec.json", {"expectations": [
            {"id": "baud", "category": "baud", "target": "USART baud", "brrTarget": "USART1_BRR",
             "pclk": 72000000, "expected": 115200, "tolerancePct": 0.1, "source": "RM S25"},
            {"id": "tim", "category": "timer", "target": "TIM2 freq", "pscTarget": "TIM2_PSC", "arrTarget": "TIM2_ARR",
             "pclk": 72000000, "expected": 1000, "tolerancePct": 0.1, "source": "RM S27"},
        ]})
        snap_ok = self._w("snap_ok.json", {"registers": {"USART1_BRR": 625, "TIM2_PSC": 71, "TIM2_ARR": 999}})
        r = run_cli(["final-state", "--snapshot", snap_ok, "--spec", spec, "--strict"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(json.loads(r.stdout)["pass"])

        # BRR wrong (372 -> USARTDIV=23.25 -> 193548 baud, far from 115200)
        snap_bad = self._w("snap_bad.json", {"registers": {"USART1_BRR": 372, "TIM2_PSC": 71, "TIM2_ARR": 999}})
        rb = run_cli(["final-state", "--snapshot", snap_bad, "--spec", spec])
        self.assertEqual(rb.returncode, 1, rb.stdout)
        self.assertTrue(json.loads(rb.stdout)["mismatches"])

        # missing readback -> unverified (default rc 0, strict rc 1), never auto-pass
        snap_missing = self._w("snap_m.json", {"registers": {"USART1_BRR": 625}})
        um = run_cli(["final-state", "--snapshot", snap_missing, "--spec", spec])
        us = run_cli(["final-state", "--snapshot", snap_missing, "--spec", spec, "--strict"])
        self.assertEqual(um.returncode, 0)
        self.assertEqual(json.loads(um.stdout)["summary"]["unverifiedItems"], 1)
        self.assertEqual(us.returncode, 1)

    def test_templates_and_bad_json_exit_codes(self):
        for kind in ("crc-scope", "bitmap-mask", "addr-change"):
            r = run_cli(["unverified-template", "--kind", kind])
            self.assertEqual(r.returncode, 0)
            j = json.loads(r.stdout)
            self.assertIn("reason", j)
        r_bad = run_cli(["golden", "--vectors", os.path.join(self.tmpdir, "missing.json")])
        self.assertEqual(r_bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
