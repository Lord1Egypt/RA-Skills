#!/usr/bin/env python3
"""Tests for win_back_reactivator.py.

Expected values below are hand-computed from the sample CSVs (see the
comments in each test). If a sample changes, these numbers must be recomputed
by hand, not copied from the script's output.
"""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import win_back_reactivator as wb

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
CLINIC = os.path.join(ROOT, "samples", "clinic-customers.csv")
CLEANING = os.path.join(ROOT, "samples", "cleaning-customers.csv")
TRADES = os.path.join(ROOT, "samples", "trades-customers.csv")
AS_OF = date(2026, 11, 12)
BUSINESS = "Bright Smile Dental"


def load(path):
    return wb.load_csv(path)


def run_collect(path, as_of=AS_OF, business=BUSINESS, offer=None, cap=50):
    customers, problems = load(path)
    return wb.collect(customers, problems, as_of, business, offer, cap), \
        problems


def make_customer(**overrides):
    base = {
        "customer_id": "X1", "name": "Test Person", "first_name": "Test",
        "service": "check-up", "last_purchase_date":
            AS_OF - timedelta(days=100),
        "total_spent": 500, "total_orders": 2, "channel": "email",
        "left_reason": "drifted", "last_contact_at": None, "contacts": 0,
        "opted_out": False,
    }
    base.update(overrides)
    return base


class TestDateParsing(unittest.TestCase):
    def test_iso_and_variants(self):
        self.assertEqual(wb.parse_date("2026-08-10"), date(2026, 8, 10))
        self.assertEqual(wb.parse_date("2026/08/10"), date(2026, 8, 10))
        self.assertEqual(wb.parse_date("10/08/2026"), date(2026, 8, 10))
        self.assertEqual(wb.parse_date("10 Aug 2026"), date(2026, 8, 10))
        self.assertIsNone(wb.parse_date(""))
        with self.assertRaises(ValueError):
            wb.parse_date("not-a-date")

    def test_fixture_date_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["date_cases"]:
            if case["parsed"] is None:
                with self.assertRaises(ValueError):
                    wb.parse_date(case["raw"])
            else:
                self.assertEqual(
                    wb.parse_date(case["raw"]).isoformat(), case["parsed"],
                    case["raw"])


class TestValueParsing(unittest.TestCase):
    def test_left_reason(self):
        self.assertEqual(wb.parse_left_reason(""), "drifted")
        self.assertEqual(wb.parse_left_reason("drifted"), "drifted")
        self.assertEqual(wb.parse_left_reason("bad experience"),
                         "bad_experience")
        self.assertEqual(wb.parse_left_reason("moved away"), "moved")
        self.assertEqual(wb.parse_left_reason("price"), "price")
        with self.assertRaises(ValueError):
            wb.parse_left_reason("banned for life")

    def test_channel(self):
        self.assertEqual(wb.parse_channel(""), "email")
        self.assertEqual(wb.parse_channel("sms"), "sms")
        self.assertEqual(wb.parse_channel("whatsapp"), "sms")
        with self.assertRaises(ValueError):
            wb.parse_channel("carrier pigeon")

    def test_round_half_up(self):
        self.assertEqual(wb._round_half_up(0.4), 0)
        self.assertEqual(wb._round_half_up(0.5), 1)
        self.assertEqual(wb._round_half_up(2.5), 3)
        self.assertEqual(wb._round_half_up(343.375), 343)


class TestScore(unittest.TestCase):
    def test_fixture_score_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["score_cases"]:
            customer = make_customer(
                last_purchase_date=AS_OF - timedelta(days=case["lapsed_days"]),
                total_orders=case["orders"], total_spent=case["spent"])
            self.assertEqual(wb.score(customer, AS_OF), case["expect"],
                             case["label"])

    def test_score_ignores_left_reason(self):
        drifted = wb.score(make_customer(left_reason="drifted"), AS_OF)
        price = wb.score(make_customer(left_reason="price"), AS_OF)
        self.assertEqual(drifted, price)


class TestTiers(unittest.TestCase):
    def test_fixture_tier_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["tier_cases"]:
            customer = make_customer(
                last_purchase_date=AS_OF - timedelta(days=case["lapsed_days"]),
                contacts=case.get("contacts", 0))
            if "last_contact_days_ago" in case:
                customer["last_contact_at"] = (
                    AS_OF - timedelta(days=case["last_contact_days_ago"]))
            self.assertEqual(wb.tier(customer, AS_OF), case["expect"],
                             case["label"])

    def test_opted_out_and_moved(self):
        self.assertEqual(
            wb.tier(make_customer(opted_out=True), AS_OF), "DO NOT CONTACT")
        self.assertEqual(
            wb.tier(make_customer(left_reason="moved"), AS_OF),
            "DO NOT CONTACT")

    def test_bad_experience_goes_to_recovery(self):
        customer = make_customer(left_reason="bad_experience")
        self.assertEqual(wb.tier(customer, AS_OF), "RECOVERY")
        # Even a recent purchase with a bad experience is recovery, not active.
        customer = make_customer(left_reason="bad_experience",
                                 last_purchase_date=AS_OF - timedelta(days=20))
        self.assertEqual(wb.tier(customer, AS_OF), "RECOVERY")

    def test_follow_up_without_contact_date_waits(self):
        customer = make_customer(contacts=1, last_contact_at=None)
        self.assertEqual(wb.tier(customer, AS_OF), "WAIT")

    def test_future_purchase_is_active(self):
        customer = make_customer(
            last_purchase_date=AS_OF + timedelta(days=3))
        self.assertEqual(wb.tier(customer, AS_OF), "ACTIVE")


class TestLoadCsv(unittest.TestCase):
    def _write(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8")
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_clinic_load_counts_and_problems(self):
        customers, problems = load(CLINIC)
        self.assertEqual(len(customers), 16)
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("duplicate" in p for p in problems))
        self.assertTrue(any("not-a-date" in p for p in problems))

    def test_header_case_insensitive(self):
        path = self._write(
            "Customer_ID,Name,Service,Last_Purchase_Date\n"
            "A,Test Person,check-up,2026-08-10\n")
        customers, _ = load(path)
        self.assertEqual(len(customers), 1)
        self.assertEqual(customers[0]["first_name"], "Test")

    def test_missing_required_column(self):
        path = self._write("customer_id,name\nA,Test\n")
        with self.assertRaises(wb.WinBackError):
            load(path)

    def test_bad_reason_skipped(self):
        path = self._write(
            "customer_id,name,service,last_purchase_date,left_reason\n"
            "A,Test Person,check-up,2026-08-10,banned for life\n"
            "B,Test Person,check-up,2026-08-10,drifted\n")
        customers, problems = load(path)
        self.assertEqual(len(customers), 1)
        self.assertEqual(len(problems), 1)

    def test_negative_spent_skipped(self):
        path = self._write(
            "customer_id,name,service,last_purchase_date,total_spent\n"
            "A,Test Person,check-up,2026-08-10,-50\n"
            "B,Test Person,check-up,2026-08-10,100\n")
        customers, problems = load(path)
        self.assertEqual(len(customers), 1)

    def test_empty_file_rejected(self):
        path = self._write("customer_id,name,service,last_purchase_date\n")
        with self.assertRaises(wb.WinBackError):
            load(path)

    def test_missing_file(self):
        with self.assertRaises(wb.WinBackError):
            load("/nonexistent/customers.csv")


class TestClinicPlan(unittest.TestCase):
    """Hand-computed expectations for samples/clinic-customers.csv."""

    def setUp(self):
        self.result, _ = run_collect(CLINIC)

    def test_counts(self):
        counts = self.result["counts"]
        self.assertEqual(counts["WIN BACK NOW"], 6)
        self.assertEqual(counts["FOLLOW UP"], 2)
        self.assertEqual(counts["WAIT"], 1)
        self.assertEqual(counts["RECOVERY"], 1)
        self.assertEqual(counts["ACTIVE"], 3)
        self.assertEqual(counts["LET GO"], 2)
        self.assertEqual(counts["DO NOT CONTACT"], 1)
        self.assertEqual(self.result["customers_total"], 16)

    def test_to_contact_and_scenarios(self):
        self.assertEqual(self.result["to_contact"], 8)
        # Average order value of the 8 contacted, spend-weighted:
        # total spent 9050 / total orders 28 = 323.21 -> 323
        self.assertEqual(self.result["avg_order_value"], 323)
        self.assertEqual(self.result["everyone_back_once"], 2584)
        scenarios = {item["rate_percent"]: item
                     for item in self.result["scenarios"]}
        self.assertEqual(scenarios[3]["returners"], 0)
        self.assertEqual(scenarios[3]["revenue"], 0)
        self.assertEqual(scenarios[5]["returners"], 0)
        self.assertEqual(scenarios[5]["revenue"], 0)
        self.assertEqual(scenarios[10]["returners"], 1)
        self.assertEqual(scenarios[10]["revenue"], 323)

    def test_win_back_now_order_is_score_descending(self):
        names = [item["name"] for item in self.result["win_back_now"]]
        self.assertEqual(names, ["Noah Kim", "Ayesha Rahman",
                                 "Carla Mendes", "Olivia Chen",
                                 "Maria Santos", "Bilal Hossain"])
        scores = [item["score"] for item in self.result["win_back_now"]]
        self.assertEqual(scores, [84, 79, 66, 63, 62, 54])
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_follow_up_order_oldest_contact_first(self):
        names = [item["name"] for item in self.result["follow_up"]]
        self.assertEqual(names, ["Peter Cole", "Emma Wilson"])

    def test_recovery_member(self):
        self.assertEqual([item["name"] for item in self.result["recovery"]],
                         ["Iris Chen"])

    def test_touch_one_draft_has_no_offer(self):
        draft = self.result["win_back_now"][0]["draft"]
        self.assertIn("Noah", draft)
        self.assertIn("check-up", draft)
        self.assertIn("01 July 2026", draft)
        self.assertIn(BUSINESS, draft)
        self.assertNotIn("10%", draft)
        self.assertNotIn("discount", draft)
        self.assertNotIn("free", draft)

    def test_price_reason_draft_asks_about_price(self):
        draft = next(item for item in self.result["win_back_now"]
                     if item["name"] == "Noah Kim")["draft"]
        self.assertIn("price was the reason", draft)
        self.assertNotIn("prices are the same", draft)

    def test_drafts_never_fake_urgency(self):
        for group in ("win_back_now", "follow_up", "recovery"):
            for item in self.result[group]:
                draft = item["draft"].lower()
                self.assertNotIn("last chance", draft)
                self.assertNotIn("expires tonight", draft)
                self.assertNotIn("only 1 left", draft)
                self.assertNotIn("act now", draft)


class TestCleaningPlan(unittest.TestCase):
    """Hand-computed expectations for samples/cleaning-customers.csv."""

    def setUp(self):
        self.result, _ = run_collect(CLEANING)

    def test_counts(self):
        counts = self.result["counts"]
        self.assertEqual(counts["WIN BACK NOW"], 5)
        self.assertEqual(counts["FOLLOW UP"], 1)
        self.assertEqual(counts["WAIT"], 0)
        self.assertEqual(counts["RECOVERY"], 1)
        self.assertEqual(counts["ACTIVE"], 3)
        self.assertEqual(counts["LET GO"], 1)
        self.assertEqual(counts["DO NOT CONTACT"], 1)
        self.assertEqual(self.result["to_contact"], 6)
        # Spend-weighted: total spent 4940 / total orders 24 = 205.83 -> 206
        self.assertEqual(self.result["avg_order_value"], 206)
        self.assertEqual(self.result["everyone_back_once"], 1236)

    def test_win_back_now_scores(self):
        scores = [item["score"] for item in self.result["win_back_now"]]
        self.assertEqual(scores, [73, 64, 64, 62, 57])
        names = [item["name"] for item in self.result["win_back_now"]]
        self.assertEqual(names, ["Anna Kowalski", "Tom Harris",
                                 "Omar Farouk", "Sarah Bennett",
                                 "Zoe Adams"])

    def test_recovery_and_follow_up(self):
        self.assertEqual([item["name"] for item in self.result["recovery"]],
                         ["James Lee"])
        self.assertEqual([item["name"] for item in self.result["follow_up"]],
                         ["Mike Ross"])


class TestTradesPlan(unittest.TestCase):
    """Hand-computed expectations for samples/trades-customers.csv."""

    def setUp(self):
        self.result, _ = run_collect(TRADES)

    def test_counts(self):
        counts = self.result["counts"]
        self.assertEqual(counts["WIN BACK NOW"], 5)
        self.assertEqual(counts["FOLLOW UP"], 1)
        self.assertEqual(counts["WAIT"], 0)
        self.assertEqual(counts["RECOVERY"], 1)
        self.assertEqual(counts["ACTIVE"], 3)
        self.assertEqual(counts["LET GO"], 1)
        self.assertEqual(counts["DO NOT CONTACT"], 1)
        self.assertEqual(self.result["to_contact"], 6)
        # Spend-weighted: total spent 11650 / total orders 21 = 554.76 -> 555
        self.assertEqual(self.result["avg_order_value"], 555)
        self.assertEqual(self.result["everyone_back_once"], 3330)

    def test_win_back_now_order(self):
        names = [item["name"] for item in self.result["win_back_now"]]
        self.assertEqual(names, ["Robert King", "Paul Reed",
                                 "Alan Turner", "Susan Wright",
                                 "Ruth Bell"])
        scores = [item["score"] for item in self.result["win_back_now"]]
        self.assertEqual(scores, [79, 71, 66, 59, 58])

    def test_follow_up_is_helen_marsh(self):
        self.assertEqual(
            [item["name"] for item in self.result["follow_up"]],
            ["Helen Marsh"])
        self.assertEqual(self.result["recovery"][0]["name"], "Julia Adams")


class TestRunCap(unittest.TestCase):
    def _big_csv(self, count):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8")
        handle.write("customer_id,name,service,last_purchase_date,"
                     "total_spent,total_orders\n")
        for i in range(count):
            handle.write("C%03d,Person %d,check-up,2026-08-10,100,1\n"
                         % (i, i))
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_cap_50_holds_back_the_rest(self):
        path = self._big_csv(60)
        result, _ = run_collect(path, cap=50)
        self.assertEqual(len(result["win_back_now"]), 50)
        self.assertEqual(result["held_back"], 10)
        self.assertEqual(result["to_contact"], 50)

    def test_cap_3_keeps_only_top_three(self):
        path = self._big_csv(5)
        result, _ = run_collect(path, cap=3)
        self.assertEqual(len(result["win_back_now"]), 3)
        self.assertEqual(result["held_back"], 2)


class TestCli(unittest.TestCase):
    SCRIPT = os.path.join(ROOT, "scripts", "win_back_reactivator.py")

    def run_cli(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, self.SCRIPT, *args],
            capture_output=True, text=True, cwd=cwd or ROOT)

    def _base(self, sample=CLINIC):
        return [sample, "--business", BUSINESS, "--as-of", "2026-11-12"]

    def test_clinic_plan_stdout(self):
        proc = self.run_cli(*self._base())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("WIN BACK NOW | 6", proc.stdout)
        self.assertIn("Expected return", proc.stdout)
        self.assertIn("Noah Kim", proc.stdout)
        self.assertIn("Iris Chen", proc.stdout)

    def test_json_output_is_valid(self):
        proc = self.run_cli(*self._base(), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["customers_total"], 16)
        self.assertEqual(data["to_contact"], 8)
        self.assertEqual(data["counts"]["WIN BACK NOW"], 6)

    def test_out_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "plan.md")
            proc = self.run_cli(*self._base(), "--out", out)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("plan written", proc.stdout)
            with open(out) as handle:
                self.assertIn("Noah Kim", handle.read())

    def test_tracking_writes_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracking = os.path.join(tmp, "tracking.csv")
            proc = self.run_cli(*self._base(), "--tracking", tracking)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("tracking written", proc.stdout)
            with open(tracking, newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 9)  # 6 now + 2 follow up + 1 recovery
            self.assertEqual(rows[0]["customer_id"], "D014")

    def test_offer_only_on_follow_up(self):
        proc = self.run_cli(*self._base(), "--json", "--offer",
                            "10% off your next visit this month")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        for item in data["win_back_now"]:
            self.assertNotIn("10% off", item["draft"])
        for item in data["follow_up"]:
            self.assertIn("10% off", item["draft"])

    def test_tracking_refuses_input_file(self):
        proc = self.run_cli(*self._base(), "--tracking", CLINIC)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr)

    def test_no_files_written_without_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(os.listdir(tmp))
            proc = self.run_cli(*self._base(), cwd=tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(set(os.listdir(tmp)), before)

    def test_missing_business(self):
        proc = self.run_cli(CLINIC, "--as-of", "2026-11-12")
        self.assertEqual(proc.returncode, 2)

    def test_cap_zero_rejected(self):
        proc = self.run_cli(*self._base(), "--cap", "0")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr)

    def test_missing_file_exits_2(self):
        proc = self.run_cli("/nonexistent/customers.csv",
                            "--business", BUSINESS)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr)

    def test_no_network_code(self):
        with open(self.SCRIPT) as handle:
            source = handle.read()
        for banned in ("socket", "urllib", "requests", "http.client",
                       "urlopen"):
            self.assertNotIn(banned, source)


if __name__ == "__main__":
    unittest.main()
