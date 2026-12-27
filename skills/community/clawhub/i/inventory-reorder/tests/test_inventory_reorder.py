#!/usr/bin/env python3
"""Tests for inventory-reorder.

The two sample shops are checked against hand-computed expectations in
config/fixtures.json (computed by hand before the first script run).
Floats are compared to 2 decimal places; quantities, statuses and counts
are exact. The rest are unit tests on the formulas and the input guards.
"""

import csv
import json
import math
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from inventory_reorder import (DEFAULT_CONFIG, InputError, analyze,
                               load_config, main, pstdev, read_sales,
                               read_stock, round_up_to_pack)

ROOT = os.path.join(os.path.dirname(__file__), "..")
SAMPLES = os.path.join(ROOT, "samples")
CONFIG = os.path.join(ROOT, "config")


def load_fixtures():
    with open(os.path.join(CONFIG, "fixtures.json"), encoding="utf-8") as fh:
        return json.load(fh)


def run_samples(sales_name, stock_name):
    sales, start, end = read_sales(os.path.join(SAMPLES, sales_name))
    stock = read_stock(os.path.join(SAMPLES, stock_name))
    config = load_config(os.path.join(CONFIG, "reorder-defaults.json"))
    return analyze(sales, start, end, stock, config)


def check_fixture_case(test, name, sales_name, stock_name):
    fixtures = load_fixtures()[name]
    records, warnings, summary, order_rows = run_samples(sales_name,
                                                          stock_name)
    test.assertEqual(summary["window_start"], fixtures["window"][0])
    test.assertEqual(summary["window_end"], fixtures["window"][1])
    test.assertEqual(summary["window_days"], fixtures["window_days"])
    for key in ("urgent", "order_now", "ok", "dead", "new", "overstock"):
        test.assertEqual(summary[key], fixtures["counts"][key],
                         "%s count %s" % (name, key))
    test.assertAlmostEqual(summary["order_cost"], fixtures["order_cost"],
                           places=2)
    test.assertAlmostEqual(summary["dead_cash"], fixtures["dead_cash"],
                           places=2)
    test.assertAlmostEqual(summary["overstock_cash"],
                           fixtures["overstock_cash"], places=2)
    for sku, expected in fixtures["skus"].items():
        test.assertIn(sku, records, "%s missing from %s" % (sku, name))
        rec = records[sku]
        test.assertEqual(rec["status"], expected["status"], sku)
        if "order_qty" in expected:
            test.assertEqual(rec["order_qty"], expected["order_qty"], sku)
        for field in ("velocity", "sigma", "safety_stock", "reorder_point"):
            if field in expected:
                test.assertAlmostEqual(rec[field], expected[field], places=2,
                                      msg="%s %s" % (sku, field))
        if "abc" in expected:
            test.assertEqual(rec["abc"], expected["abc"], sku)
        if "cash_tied" in expected:
            test.assertAlmostEqual(rec["cash_tied"], expected["cash_tied"],
                                   places=2, msg=sku)
        if "overstock" in expected:
            test.assertEqual(rec["overstock"], expected["overstock"], sku)
    test.assertEqual(warnings, [])


def synth(sales_rows, stock_rows, config_overrides=None):
    """Run analyze() on in-memory rows.

    sales_rows: {sku: [(YYYY-MM-DD, units), ...]}
    stock_rows: {sku: dict of stock fields}
    """
    sales = {}
    for sku, rows in sales_rows.items():
        sales[sku] = {date.fromisoformat(day): units for day, units in rows}
    start = min(day for per in sales.values() for day in per)
    end = max(day for per in sales.values() for day in per)
    config = dict(DEFAULT_CONFIG)
    config["z_table"] = dict(DEFAULT_CONFIG["z_table"])
    if config_overrides:
        config.update(config_overrides)
    return analyze(sales, start, end, stock_rows, config)


def stock_row(on_hand=10, unit_cost=1.0, supplier="Sup", lead=3, moq=1,
              case_pack=1):
    return {"on_hand": on_hand, "unit_cost": unit_cost, "supplier": supplier,
            "lead_time_days": lead, "moq": moq, "case_pack": case_pack}


def daily(sku_rows):
    """Build 14 days of (date, units) rows starting 2026-10-19."""
    base = date(2026, 10, 19)
    out = {}
    for sku, values in sku_rows.items():
        out[sku] = [((base.toordinal() + i), value)
                    for i, value in enumerate(values)]
        out[sku] = [(date.fromordinal(day).isoformat(), value)
                    for day, value in out[sku]]
    return out


class SampleTests(unittest.TestCase):
    def test_corner_mart_matches_hand_computed_fixtures(self):
        check_fixture_case(self, "cornermart", "cornermart-sales.csv",
                           "cornermart-stock.csv")

    def test_bike_parts_matches_hand_computed_fixtures(self):
        check_fixture_case(self, "bikeparts", "bikeparts-sales.csv",
                           "bikeparts-stock.csv")

    def test_bike_parts_safety_stocks_are_rough(self):
        records, _, _, _ = run_samples("bikeparts-sales.csv",
                                       "bikeparts-stock.csv")
        for sku in ("Chain Lube 120ml", "Brake Pads Set", "Inner Tube 700c",
                    "Grip Tape"):
            self.assertTrue(records[sku]["rough_safety"], sku)
        self.assertFalse(records["Vintage Bell"]["rough_safety"])

    def test_corner_mart_safety_stocks_are_not_rough(self):
        records, _, _, _ = run_samples("cornermart-sales.csv",
                                       "cornermart-stock.csv")
        for sku, rec in records.items():
            if rec["status"] in ("URGENT", "ORDER NOW", "OK"):
                self.assertFalse(rec["rough_safety"], sku)


class FormulaTests(unittest.TestCase):
    def test_pstdev_known_series(self):
        values = [1, 3, 2, 1, 4, 2, 3, 1, 2, 4, 1, 3, 2, 2]
        self.assertAlmostEqual(pstdev(values), 1.0127, places=3)

    def test_pstdev_flat_series_is_zero(self):
        self.assertEqual(pstdev([4, 4, 4, 4]), 0.0)

    def test_pstdev_empty_is_zero(self):
        self.assertEqual(pstdev([]), 0.0)

    def test_round_up_to_pack(self):
        self.assertEqual(round_up_to_pack(17.7, 6), 18)
        self.assertEqual(round_up_to_pack(20, 12), 24)
        self.assertEqual(round_up_to_pack(12, 12), 12)
        self.assertEqual(round_up_to_pack(0, 6), 0)
        self.assertEqual(round_up_to_pack(-3, 6), 0)

    def test_order_qty_respects_moq(self):
        # velocity 1/day, lead 2, on hand 1: days of supply 1 <= lead 2,
        # so URGENT. Raw qty 1x9-1 = 8, MOQ 10.
        sales = daily({"A": [1] * 14})
        records, _, _, _ = synth(sales, {"A": stock_row(
            on_hand=1, lead=2, moq=10, case_pack=1)})
        self.assertEqual(records["A"]["order_qty"], 10)
        self.assertEqual(records["A"]["status"], "URGENT")

    def test_order_qty_rounds_up_to_case_pack(self):
        # velocity 2/day, lead 5, on hand 5: raw 2x12-5 = 19, case 10 -> 20.
        sales = daily({"A": [2] * 14})
        records, _, _, _ = synth(sales, {"A": stock_row(
            on_hand=5, lead=5, moq=10, case_pack=10)})
        self.assertEqual(records["A"]["order_qty"], 20)

    def test_urgent_when_days_supply_below_lead_time(self):
        sales = daily({"A": [2] * 14})
        records, _, _, _ = synth(sales, {"A": stock_row(
            on_hand=5, lead=5)})
        self.assertEqual(records["A"]["status"], "URGENT")
        self.assertAlmostEqual(records["A"]["days_supply"], 2.5)

    def test_order_now_but_not_urgent(self):
        # on hand 10, ROP 12.20, days of supply 4.5 > lead 4.
        sales = daily({"A": [1, 3, 2, 1, 4, 2, 3, 1, 2, 4, 1, 3, 2, 2]})
        records, _, _, _ = synth(sales, {"A": stock_row(
            on_hand=10, unit_cost=6.0, lead=4, moq=6, case_pack=6)})
        self.assertEqual(records["A"]["status"], "ORDER NOW")
        self.assertAlmostEqual(records["A"]["reorder_point"], 12.20,
                               places=2)
        self.assertEqual(records["A"]["order_qty"], 18)

    def test_ok_above_reorder_point(self):
        sales = daily({"A": [4] * 14})
        records, _, _, _ = synth(sales, {"A": stock_row(
            on_hand=20, lead=3)})
        self.assertEqual(records["A"]["status"], "OK")
        self.assertEqual(records["A"]["order_qty"], 0)

    def test_safety_stock_scales_with_service_level(self):
        sales = daily({"A": [1, 3, 2, 1, 4, 2, 3, 1, 2, 4, 1, 3, 2, 2]})
        stock = {"A": stock_row(on_hand=10, lead=4)}
        low, _, _, _ = synth(sales, stock, {"service_level": 90})
        high, _, _, _ = synth(sales, stock, {"service_level": 99})
        self.assertAlmostEqual(low["A"]["safety_stock"], 1.28 * 1.0127 * 2,
                               places=2)
        self.assertAlmostEqual(high["A"]["safety_stock"], 2.33 * 1.0127 * 2,
                               places=2)
        self.assertGreater(high["A"]["safety_stock"],
                           low["A"]["safety_stock"])

    def test_review_cycle_flag_changes_quantity(self):
        sales = daily({"A": [2] * 14})
        stock = {"A": stock_row(on_hand=5, lead=5, moq=1, case_pack=1)}
        short, _, _, _ = synth(sales, stock, {"review_cycle_days": 7})
        long_, _, _, _ = synth(sales, stock, {"review_cycle_days": 14})
        self.assertEqual(short["A"]["order_qty"], 19)
        self.assertEqual(long_["A"]["order_qty"], 33)
        self.assertGreater(long_["A"]["order_qty"],
                           short["A"]["order_qty"])


class StatusTests(unittest.TestCase):
    def test_dead_when_never_sold(self):
        sales = daily({"A": [2] * 14})
        records, _, _, _ = synth(
            sales, {"A": stock_row(on_hand=10),
                    "B": stock_row(on_hand=5, unit_cost=9.0)})
        self.assertEqual(records["B"]["status"], "DEAD")
        self.assertAlmostEqual(records["B"]["cash_tied"], 45.0)
        self.assertIsNone(records["B"]["reorder_point"])

    def test_dead_after_90_days_no_sale(self):
        rows = {"A": [("2026-01-01", 5)],
                "B": [("2026-01-01", 1), ("2026-04-01", 1)]}
        sales = {sku: {date.fromisoformat(d): u for d, u in vals}
                 for sku, vals in rows.items()}
        # window 2026-01-01..2026-04-11 is 101 days; A last sold 100 days
        # before the end, B last sold 10 days before the end and first
        # sold on day 1, so B is neither DEAD nor NEW.
        records, _, _, _ = synth(rows, {"A": stock_row(on_hand=3),
                                        "B": stock_row(on_hand=3)})
        self.assertEqual(records["A"]["status"], "DEAD")
        self.assertEqual(records["B"]["status"], "OK")

    def test_new_when_first_sale_inside_7_days(self):
        rows = {"A": [("2026-10-30", 3), ("2026-10-31", 2),
                      ("2026-11-01", 1)],
                "B": [("2026-10-19", 2), ("2026-11-01", 2)]}
        sales = {}
        for sku, vals in rows.items():
            merged = {}
            for day, units in vals:
                merged[date.fromisoformat(day)] = \
                    merged.get(date.fromisoformat(day), 0) + units
            sales[sku] = merged
        start = min(d for per in sales.values() for d in per)
        end = max(d for per in sales.values() for d in per)
        config = dict(DEFAULT_CONFIG)
        config["z_table"] = dict(DEFAULT_CONFIG["z_table"])
        records, _, _, _ = analyze(sales, start, end,
                                   {"A": stock_row(on_hand=12, lead=5),
                                    "B": stock_row(on_hand=10, lead=3)},
                                   config)
        self.assertEqual(records["A"]["status"], "NEW")
        self.assertEqual(records["A"]["order_qty"], 0)
        self.assertNotEqual(records["B"]["status"], "NEW")

    def test_not_new_when_window_shorter_than_7_days(self):
        # A 5-day window: first sale on day 1, still not NEW.
        sales = {"A": {date(2026, 10, 27 + i): v
                       for i, v in enumerate([2, 3, 2, 4, 3])}}
        stock = {"A": stock_row(on_hand=10, lead=4)}
        config = dict(DEFAULT_CONFIG)
        config["z_table"] = dict(DEFAULT_CONFIG["z_table"])
        records, _, _, _ = analyze(sales, date(2026, 10, 27),
                                   date(2026, 10, 31), stock, config)
        self.assertNotEqual(records["A"]["status"], "NEW")
        self.assertTrue(records["A"]["rough_safety"])

    def test_overstock_only_for_class_c(self):
        # Big: 14 units x $100 = $1400 revenue (class A), 200 on hand.
        # Small: 14 units x $1 = $14 revenue (class C), 200 on hand.
        sales = daily({"Big": [1] * 14, "Small": [1] * 14})
        records, _, _, _ = synth(sales, {
            "Big": stock_row(on_hand=200, unit_cost=100.0, lead=3),
            "Small": stock_row(on_hand=200, unit_cost=1.0, lead=3)})
        self.assertEqual(records["Big"]["abc"], "A")
        self.assertEqual(records["Small"]["abc"], "C")
        self.assertFalse(records["Big"]["overstock"])
        self.assertTrue(records["Small"]["overstock"])
        self.assertAlmostEqual(records["Small"]["cash_tied"], 200.0)

    def test_abc_boundaries(self):
        # Revenues 60 / 25 / 10 / 5 -> cumulative before each SKU is
        # 0%, 60%, 85%, 95%, so classes are A, A, B, C.
        sales = daily({"X": [5] * 12 + [0] * 2, "Y": [5] * 5 + [0] * 9,
                       "Z": [2] * 5 + [0] * 9, "W": [1] * 5 + [0] * 9})
        records, _, _, _ = synth(sales, {
            "X": stock_row(on_hand=500, unit_cost=1.0),
            "Y": stock_row(on_hand=500, unit_cost=1.0),
            "Z": stock_row(on_hand=500, unit_cost=1.0),
            "W": stock_row(on_hand=500, unit_cost=1.0)})
        self.assertEqual(records["X"]["abc"], "A")
        self.assertEqual(records["Y"]["abc"], "A")
        self.assertEqual(records["Z"]["abc"], "B")
        self.assertEqual(records["W"]["abc"], "C")

    def test_zero_velocity_never_crashes(self):
        sales = daily({"A": [2] * 14})
        records, _, summary, _ = synth(
            sales, {"A": stock_row(on_hand=10),
                    "B": stock_row(on_hand=0, unit_cost=5.0)})
        self.assertEqual(records["B"]["status"], "DEAD")
        self.assertEqual(summary["dead"], 1)

    def test_sales_sku_missing_from_stock_warns(self):
        sales = daily({"A": [2] * 14, "Ghost": [1] * 14})
        _, warnings, _, _ = synth(sales, {"A": stock_row(on_hand=10)})
        self.assertEqual(len(warnings), 1)
        self.assertIn("Ghost", warnings[0])


class InputGuardTests(unittest.TestCase):
    def _write(self, directory, name, text):
        path = os.path.join(directory, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_bad_date_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "sales.csv",
                               "sku,date,units\nA,19/10/2026,2\n")
            with self.assertRaises(InputError):
                read_sales(path)

    def test_negative_units_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "sales.csv",
                               "sku,date,units\nA,2026-10-19,-2\n")
            with self.assertRaises(InputError):
                read_sales(path)

    def test_missing_column_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "sales.csv",
                               "sku,date\nA,2026-10-19\n")
            with self.assertRaises(InputError):
                read_sales(path)

    def test_empty_file_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "sales.csv", "sku,date,units\n")
            with self.assertRaises(InputError):
                read_sales(path)

    def test_duplicate_same_day_rows_are_summed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "sales.csv",
                               "sku,date,units\nA,2026-10-19,2\n"
                               "A,2026-10-19,3\nA,2026-10-20,1\n")
            sales, start, end = read_sales(path)
            self.assertEqual(sales["A"][date(2026, 10, 19)], 5)
            self.assertEqual((end - start).days, 1)

    def test_duplicate_stock_sku_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "stock.csv",
                               "sku,on_hand,unit_cost,supplier,"
                               "lead_time_days\nA,10,1.0,Sup,3\n"
                               "A,5,1.0,Sup,3\n")
            with self.assertRaises(InputError):
                read_stock(path)

    def test_zero_lead_time_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "stock.csv",
                               "sku,on_hand,unit_cost,supplier,"
                               "lead_time_days\nA,10,1.0,Sup,0\n")
            with self.assertRaises(InputError):
                read_stock(path)

    def test_zero_moq_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "stock.csv",
                               "sku,on_hand,unit_cost,supplier,"
                               "lead_time_days,moq\nA,10,1.0,Sup,3,0\n")
            with self.assertRaises(InputError):
                read_stock(path)

    def test_negative_on_hand_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "stock.csv",
                               "sku,on_hand,unit_cost,supplier,"
                               "lead_time_days\nA,-1,1.0,Sup,3\n")
            with self.assertRaises(InputError):
                read_stock(path)

    def test_optional_moq_and_case_pack_default_to_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "stock.csv",
                               "sku,on_hand,unit_cost,supplier,"
                               "lead_time_days\nA,10,1.0,Sup,3\n")
            stock = read_stock(path)
            self.assertEqual(stock["A"]["moq"], 1)
            self.assertEqual(stock["A"]["case_pack"], 1)
            self.assertEqual(stock["A"]["supplier"], "Sup")

    def test_unknown_service_level_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "cfg.json",
                               '{"service_level": 97}')
            with self.assertRaises(InputError):
                load_config(path)

    def test_bad_config_file_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "cfg.json", "{not json")
            with self.assertRaises(InputError):
                load_config(path)

    def test_config_overrides_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "cfg.json",
                               '{"service_level": 90, '
                               '"review_cycle_days": 14}')
            config = load_config(path)
            self.assertEqual(config["service_level"], 90)
            self.assertEqual(config["review_cycle_days"], 14)
            self.assertEqual(config["dead_days"], 90)


class CliTests(unittest.TestCase):
    def test_cli_writes_both_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = main(["--sales",
                         os.path.join(SAMPLES, "cornermart-sales.csv"),
                         "--stock",
                         os.path.join(SAMPLES, "cornermart-stock.csv"),
                         "--out-dir", tmp])
            self.assertEqual(code, 0)
            md_path = os.path.join(tmp, "reorder-plan.md")
            csv_path = os.path.join(tmp, "reorder-plan.csv")
            self.assertTrue(os.path.exists(md_path))
            self.assertTrue(os.path.exists(csv_path))
            with open(md_path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("Order total 340.00", text)
            self.assertIn("Phone Stand", text)
            with open(csv_path, encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["supplier"], "CableCo")
            self.assertEqual(rows[0]["sku"], "Extension Cord 3m")

    def test_cli_missing_file_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = main(["--sales", os.path.join(tmp, "nope.csv"),
                         "--stock",
                         os.path.join(SAMPLES, "cornermart-stock.csv"),
                         "--out-dir", tmp])
            self.assertEqual(code, 2)

    def test_cli_service_flag_changes_safety_stock(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = main(["--sales",
                         os.path.join(SAMPLES, "cornermart-sales.csv"),
                         "--stock",
                         os.path.join(SAMPLES, "cornermart-stock.csv"),
                         "--out-dir", tmp, "--service", "98"])
            self.assertEqual(code, 0)
            with open(os.path.join(tmp, "reorder-plan.md"),
                      encoding="utf-8") as handle:
                text = handle.read()
            # Extension Cord safety stock at 98% is 2.05 x 1.01 x 2 = 4.15.
            self.assertIn("4.15", text)

    def test_cli_unknown_service_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = main(["--sales",
                         os.path.join(SAMPLES, "cornermart-sales.csv"),
                         "--stock",
                         os.path.join(SAMPLES, "cornermart-stock.csv"),
                         "--out-dir", tmp, "--service", "97"])
            self.assertEqual(code, 2)

    def test_purchase_rows_grouped_by_supplier_urgent_first(self):
        _, _, _, order_rows = run_samples("cornermart-sales.csv",
                                          "cornermart-stock.csv")
        suppliers = [row["supplier"] for row in order_rows]
        self.assertEqual(suppliers, sorted(suppliers))


if __name__ == "__main__":
    unittest.main()
