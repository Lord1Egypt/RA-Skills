#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bom_check.py 回归测试（纯标准库 unittest）。"""
import atexit
import io
import shutil
import stat
import time
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))



def _cleanup_test_tmp():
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


_TEST_TMP_DIR = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(_cleanup_test_tmp)
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bom_check as bc  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_bom.md")


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = bc.main(argv)
    return rc, out.getvalue(), err.getvalue()


class BomCheckTest(unittest.TestCase):
    def setUp(self):
        # 整个测试进程共用一个 tests/ 下的临时目录（进程退出时带重试统一清理，不写系统临时目录）
        self.dir = _TEST_TMP_DIR

    def tearDown(self):
        pass  # 统一在进程退出时清理（避免 Windows 文件句柄瞬时占用导致逐用例静默残留）

    def _write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def test_received_full_and_model_token_match(self):
        bom = self._write("bom_r.csv", "模块,单价,数量,是否必须\nSTM32 主控板,80,1,是\nDHT22 温湿度传感器,30,2,是\nOLED 显示屏,20,1,否\n")
        rec = self._write("rec_ok.csv", "name,qty\nSTM32 主控板,1\nDHT22,2\nOLED 显示屏,1\n")
        rc, out, err = run_main([bom, "--received", rec, "--format", "json", "--lang", "en"])
        self.assertEqual(rc, 0, out + err)
        d = json.loads(out)
        self.assertEqual(d["results"][0]["received"]["coreShortCount"], 0)
        self.assertIn("RECEIPT_OK", out)

    def test_received_core_short_fail_and_optional_warn(self):
        bom = self._write("bom_s.csv", "模块,单价,数量,是否必须\nSTM32 主控板,80,1,是\nDHT22 温湿度传感器,30,2,是\nOLED 显示屏,20,1,否\n")
        rec_core = self._write("rec_core.csv", "name,qty\nSTM32 主控板,1\nDHT22,1\nOLED 显示屏,1\n")
        rc, out, _ = run_main([bom, "--received", rec_core, "--format", "json"])
        self.assertEqual(rc, 1, out)
        d = json.loads(out)
        self.assertEqual(d["results"][0]["received"]["coreShortCount"], 1)
        self.assertIn("RECEIPT_CORE_SHORT", out)
        rec_opt = self._write("rec_opt.csv", "name,qty\nSTM32 主控板,1\nDHT22,2\n")
        rc2, out2, _ = run_main([bom, "--received", rec_opt, "--format", "json"])
        self.assertEqual(rc2, 0, out2)
        self.assertIn("RECEIPT_OPTIONAL_SHORT", out2)
        self.assertNotIn("RECEIPT_CORE_SHORT", out2)
        rc3, _, _ = run_main([bom, "--received", rec_opt, "--strict"])
        self.assertEqual(rc3, 1)

    def test_received_parse_empty_warn_and_missing_rc2(self):
        bom = self._write("bom_e.csv", "模块,单价,数量\nSTM32 主控板,80,1\n")
        empty = self._write("rec_empty.csv", "foo,bar\na,b\n")
        rc, out, _ = run_main([bom, "--received", empty])
        self.assertEqual(rc, 0, out)
        self.assertIn("RECEIPT_PARSE_EMPTY", out)
        rc2, _o, err = run_main([bom, "--received", os.path.join(self.dir, "no_such.csv")])
        self.assertEqual(rc2, 2)
        self.assertNotIn("Traceback", err)

    def test_demo_core_within_budget(self):
        # demo: 核心 low = 12+12+10+5 = 39, high = 18+20+15+10 = 63；全量 high = 63+14 = 77 <150
        rc, out, err = run_main(["--demo", "--lang", "zh"])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("39.0–63.0", out)
        self.assertIn("FAIL 0", out)
        en_demo = os.path.join(ROOT, "examples", "demo_bom_en.md")
        if os.path.isfile(en_demo):
            rc_e, out_e, err_e = run_main(["--demo", "--lang", "en", "--budget", "35"])
            self.assertEqual(rc_e, 0, out_e + err_e)
            self.assertIn("Core required range: $11.0-19.0", out_e)
            self.assertNotRegex(out_e, r"[一-龥]")

    def test_csv_and_budget_hard_fail(self):
        p = os.path.join(self.dir, "bom.csv")
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            f.write("模块,单价,数量,是否必须\nSTM32 主控板,80,1,是\n温度传感器,50,2,是\n")
        rc, out, _ = run_main([p, "--budget", "150"])
        self.assertEqual(rc, 1)  # 核心 low = 80+100 = 180 > 150
        self.assertIn("OVER_BUDGET", out)

    def test_budget_warn_not_fail_by_default(self):
        p = os.path.join(self.dir, "warn.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("| 模块 | 单价低 | 单价高 | 是否必须 |\n| 主控 MCU | 40 | 50 | 是 |\n| 传感器 | 20 | 30 | 是 |\n| 电源 | 10 | 15 | 是 |\n| 显示屏 | 80 | 100 | 否 |\n")
        rc, out, _ = run_main([p, "--budget", "110"])
        self.assertEqual(rc, 0)
        self.assertIn("BUDGET_TIGHT", out)
        rc_s, _, _ = run_main([p, "--budget", "110", "--strict"])
        self.assertEqual(rc_s, 1)

    def test_bad_row_price_fails_gracefully(self):
        p = os.path.join(self.dir, "badrow.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("名称,单价\n主控 MCU,20\n传感器,待定\n电源,10\n")
        rc, out, _ = run_main([p])
        self.assertEqual(rc, 1)
        self.assertIn("PRICE_INVALID", out)
        self.assertNotIn("Traceback", out)

    def test_error_inputs_rc2(self):
        rc, _o, e = run_main([os.path.join(self.dir, "none.md")])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", e)
        p = os.path.join(self.dir, "no_price.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("| 名称 | 型号 |\n| a | b |\n")
        rc, _o, e = run_main([p])
        self.assertEqual(rc, 2)
        rc, _o, _e = run_main(["--budget", "-5"])
        self.assertEqual(rc, 2)

    def test_json_out(self):
        outp = os.path.join(self.dir, "o.json")
        rc, _o, _e = run_main(["--demo", "--lang", "en", "--format", "json", "--out", outp])
        self.assertEqual(rc, 0)
        with open(outp, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["summary"]["fail"], 0)


    def test_negative_price_and_nan_qty_caught(self):
        p = os.path.join(self.dir, "neg.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("名称,单价,数量\n主控 MCU,20,1\n传感器,-5,1\n电源,−8,1\n显示屏,10,nan\n")
        rc, out, _ = run_main([p, "--lang", "zh"])
        self.assertEqual(rc, 1)
        self.assertIn("PRICE_INVALID", out)
        # 三项非法行均未计入合计：只有 MCU 20 元计入
        self.assertIn("核心必需区间: ¥20.0–20.0", out)
        # JSON 行数只统计有效行
        d = bc.evaluate(p, 100, "zh")
        self.assertEqual(d["rows"], 1)

    def test_cell_range_price_and_swap_warn(self):
        p = os.path.join(self.dir, "range.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("模块,单价,数量\n**主控 MCU**,12~15,2\n传感器,5,1\n电源,10,1\n")
        d = bc.evaluate(p, 200, "zh")
        # MCU 区间 (12,15)*2 = 24~30，加传感器 5、电源 10 → 39~45
        self.assertEqual(d["coreRange"], [39.0, 45.0], d)
        p2 = os.path.join(self.dir, "swap.csv")
        with open(p2, "w", encoding="utf-8") as f:
            f.write("模块,单价低,单价高,数量\n主控 MCU,30,10,1\n传感器,5,6,1\n电源,10,12,1\n")
        rc, out, _ = run_main([p2, "--lang", "zh"])
        self.assertEqual(rc, 0, out)
        self.assertIn("PRICE_SWAPPED", out)
        self.assertIn("25.0", out)  # 交换后 MCU 10 + 传感 5 + 电源 10 = 核心低合计 25

    def test_reuse_inventory_offsets_budget(self):
        bom = os.path.join(self.dir, "bom.csv")
        inv = os.path.join(self.dir, "inv.csv")
        with open(bom, "w", encoding="utf-8") as f:
            f.write("模块,单价,数量,是否必须\nSTM32F103C8T6 开发板,35,1,是\nDHT22 温湿度传感器,20,2,是\n稳压电源模块,10,1,是\n")
        with open(inv, "w", encoding="utf-8") as f:
            f.write("名称,数量\nSTM32F103C8T6 最小系统板,1\nDHT22 温湿度传感器,1\n")
        rc0, out0, _ = run_main([bom, "--budget", "40", "--lang", "zh"])
        self.assertEqual(rc0, 1)  # 未抵扣核心 35+40+10=85 > 40
        self.assertIn("OVER_BUDGET", out0)
        rc1, out1, _ = run_main([bom, "--budget", "45", "--reuse", inv, "--lang", "zh"])
        # 抵扣后：MCU 0 + DHT22 1*20 + 电源 10 = 30 核心低；全量上限 20+10=30 → 45 预算可过
        self.assertEqual(rc1, 0, out1)
        self.assertIn("REUSE_DEDUCT", out1)
        d = bc.evaluate(bom, 45, "zh", reuse=inv)
        self.assertEqual(d["netCoreRange"], [30.0, 30.0], d)
        self.assertEqual(d["coreRange"], [85.0, 85.0])  # 毛区间保持原值

    def test_supply_ma_power_checks(self):
        p = os.path.join(self.dir, "power.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("模块,单价,电流(mA),数量,是否必须\n主控 MCU,20,80,1,是\n电机驱动,30,400,1,是\n")
        self.assertIn("POWER_OK", run_main([p, "--supply-ma", "1000", "--lang", "zh"])[1])
        self.assertIn("POWER_OK", run_main([p, "--supply-ma", "600", "--lang", "zh"])[1])  # 480/600 恰为 80%，不算裕量不足
        rc_t, out_t, _ = run_main([p, "--supply-ma", "550", "--lang", "zh"])
        self.assertEqual(rc_t, 0)
        self.assertIn("POWER_TIGHT", out_t)
        rc_o, out_o, _ = run_main([p, "--supply-ma", "450", "--lang", "zh"])
        self.assertEqual(rc_o, 1)
        self.assertIn("POWER_OVER", out_o)
        p2 = os.path.join(self.dir, "power_part.csv")
        with open(p2, "w", encoding="utf-8") as f:
            f.write("模块,单价,电流(mA),数量\n主控 MCU,20,80,1\n外设模块,10,,1\n电源,10,20,1\n")
        rc_p, out_p, _ = run_main([p2, "--supply-ma", "1000", "--lang", "zh"])
        self.assertEqual(rc_p, 0)
        self.assertIn("POWER_PARTIAL", out_p)
        self.assertEqual(run_main([p, "--supply-ma", "-1"])[0], 2)
        self.assertEqual(run_main([p, "--budget", "nan"])[0], 2)

    def test_new_flags_english_clean(self):
        bom = os.path.join(self.dir, "bom_en.csv")
        inv = os.path.join(self.dir, "inv_en.csv")
        with open(bom, "w", encoding="utf-8") as f:
            f.write("Item,Price,Current(mA),Qty,Required\nESP32-S3 board,10,80,1,Yes\nBME280 sensor,4,2,1,Yes\n5V supply,6,20,1,Yes\n")
        with open(inv, "w", encoding="utf-8") as f:
            f.write("Name,Qty\nESP32-S3 dev board,1\nBME280 sensor module,1\n")
        rc, out, err = run_main([bom, "--lang", "en", "--budget", "20", "--reuse", inv, "--supply-ma", "500"])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("REUSE_DEDUCT", out)
        self.assertIn("Net purchase range after reuse", out)
        self.assertNotRegex(out, r"[一-龥]")
        self.assertNotIn("、", out)
        self.assertNotIn("×", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
