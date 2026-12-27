#!/usr/bin/env python3
"""Tests for testimonial_collector.py.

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

import testimonial_collector as tc

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
CLINIC = os.path.join(ROOT, "samples", "clinic-customers.csv")
CLEANING = os.path.join(ROOT, "samples", "cleaning-customers.csv")
TRADES = os.path.join(ROOT, "samples", "trades-customers.csv")
AS_OF = date(2026, 11, 12)
BUSINESS = "Bright Smile Dental"
LINK = "https://g.page/bright-smile/review"


def load(path):
    return tc.load_csv(path)


def run_collect(path, as_of=AS_OF, business=BUSINESS, link=LINK):
    customers, problems = load(path)
    return tc.collect(customers, problems, as_of, business, link), problems


def make_customer(**overrides):
    base = {
        "customer_id": "X1", "name": "Test Person", "first_name": "Test",
        "service": "check-up", "service_date": AS_OF - timedelta(days=5),
        "email": "", "phone": "", "channel": "email",
        "satisfaction": "unknown", "last_asked_at": None, "asked_count": 0,
        "opted_out": False, "review_left": False,
    }
    base.update(overrides)
    return base


class TestDateParsing(unittest.TestCase):
    def test_iso_and_variants(self):
        self.assertEqual(tc.parse_date("2026-11-09"), date(2026, 11, 9))
        self.assertEqual(tc.parse_date("2026/11/09"), date(2026, 11, 9))
        self.assertEqual(tc.parse_date("09/11/2026"), date(2026, 11, 9))
        self.assertEqual(tc.parse_date("09 Nov 2026"), date(2026, 11, 9))
        self.assertIsNone(tc.parse_date(""))
        with self.assertRaises(ValueError):
            tc.parse_date("not-a-date")

    def test_fixture_date_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["date_cases"]:
            if case["parsed"] is None:
                with self.assertRaises(ValueError):
                    tc.parse_date(case["raw"])
            else:
                self.assertEqual(
                    tc.parse_date(case["raw"]).isoformat(), case["parsed"],
                    case["raw"])


class TestValueParsing(unittest.TestCase):
    def test_satisfaction(self):
        self.assertEqual(tc.parse_satisfaction("happy"), "happy")
        self.assertEqual(tc.parse_satisfaction("5"), "happy")
        self.assertEqual(tc.parse_satisfaction("neutral"), "neutral")
        self.assertEqual(tc.parse_satisfaction("3"), "neutral")
        self.assertEqual(tc.parse_satisfaction("unhappy"), "unhappy")
        self.assertEqual(tc.parse_satisfaction("1"), "unhappy")
        self.assertEqual(tc.parse_satisfaction(""), "unknown")
        with self.assertRaises(ValueError):
            tc.parse_satisfaction("furious")

    def test_channel(self):
        self.assertEqual(tc.parse_channel(""), "email")
        self.assertEqual(tc.parse_channel("email"), "email")
        self.assertEqual(tc.parse_channel("sms"), "sms")
        self.assertEqual(tc.parse_channel("whatsapp"), "sms")
        with self.assertRaises(ValueError):
            tc.parse_channel("carrier pigeon")

    def test_bool(self):
        self.assertTrue(tc._parse_bool("1"))
        self.assertTrue(tc._parse_bool("yes"))
        self.assertFalse(tc._parse_bool(""))
        self.assertFalse(tc._parse_bool("0"))
        with self.assertRaises(ValueError):
            tc._parse_bool("maybe")


class TestTiers(unittest.TestCase):
    def test_fixture_tier_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["tier_cases"]:
            customer = make_customer(
                service_date=AS_OF - timedelta(days=case["age_days"]),
                asked_count=case["asked"])
            if "last_asked_days_ago" in case:
                customer["last_asked_at"] = (
                    AS_OF - timedelta(days=case["last_asked_days_ago"]))
            self.assertEqual(tc.tier(customer, AS_OF), case["expect"],
                             case["label"])

    def test_opted_out_and_review_left(self):
        self.assertEqual(
            tc.tier(make_customer(opted_out=True), AS_OF), "DO NOT ASK")
        self.assertEqual(
            tc.tier(make_customer(review_left=True), AS_OF), "DONE")

    def test_unhappy_goes_to_recovery_not_ask(self):
        customer = make_customer(satisfaction="unhappy")
        self.assertEqual(tc.tier(customer, AS_OF), "RECOVERY")
        # Even a happy-looking recent service must not jump the queue.
        customer = make_customer(satisfaction="unhappy",
                                 service_date=AS_OF - timedelta(days=2))
        self.assertEqual(tc.tier(customer, AS_OF), "RECOVERY")

    def test_future_service_date_waits(self):
        customer = make_customer(
            service_date=AS_OF + timedelta(days=3))
        self.assertEqual(tc.tier(customer, AS_OF), "WAIT")

    def test_follow_up_needs_service_within_stale_window(self):
        # Asked once, 10 days ago, but the service was 100 days ago:
        # too late to chase with a follow-up.
        customer = make_customer(
            service_date=AS_OF - timedelta(days=100), asked_count=1,
            last_asked_at=AS_OF - timedelta(days=10))
        self.assertEqual(tc.tier(customer, AS_OF), "WAIT")


class TestReadinessScore(unittest.TestCase):
    def test_score_falls_with_age(self):
        self.assertEqual(
            tc.readiness_score(make_customer(
                service_date=AS_OF - timedelta(days=2)), AS_OF), 100)
        self.assertEqual(
            tc.readiness_score(make_customer(
                service_date=AS_OF - timedelta(days=16)), AS_OF), 50)
        self.assertEqual(
            tc.readiness_score(make_customer(
                service_date=AS_OF - timedelta(days=30)), AS_OF), 0)

    def test_score_is_zero_outside_window(self):
        self.assertEqual(
            tc.readiness_score(make_customer(
                service_date=AS_OF - timedelta(days=1)), AS_OF), 0)
        self.assertEqual(
            tc.readiness_score(make_customer(
                service_date=AS_OF - timedelta(days=31)), AS_OF), 0)

    def test_score_ignores_satisfaction(self):
        happy = tc.readiness_score(make_customer(satisfaction="happy"), AS_OF)
        unhappy = tc.readiness_score(make_customer(satisfaction="unhappy"),
                                     AS_OF)
        self.assertEqual(happy, unhappy)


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
        self.assertEqual(len(customers), 12)
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("duplicate" in p for p in problems))
        self.assertTrue(any("not-a-date" in p for p in problems))

    def test_header_case_insensitive(self):
        path = self._write(
            "Customer_ID,Name,Service,Service_Date\n"
            "A,Test Person,check-up,2026-11-09\n")
        customers, _ = load(path)
        self.assertEqual(len(customers), 1)
        self.assertEqual(customers[0]["first_name"], "Test")

    def test_missing_required_column(self):
        path = self._write("customer_id,name\nA,Test\n")
        with self.assertRaises(tc.CollectorError):
            load(path)

    def test_bad_satisfaction_skipped(self):
        path = self._write(
            "customer_id,name,service,service_date,satisfaction\n"
            "A,Test Person,check-up,2026-11-09,furious\n"
            "B,Test Person,check-up,2026-11-09,happy\n")
        customers, problems = load(path)
        self.assertEqual(len(customers), 1)
        self.assertEqual(len(problems), 1)

    def test_empty_file_rejected(self):
        path = self._write("customer_id,name,service,service_date\n")
        with self.assertRaises(tc.CollectorError):
            load(path)

    def test_missing_file(self):
        with self.assertRaises(tc.CollectorError):
            load("/nonexistent/customers.csv")


class TestClinicPlan(unittest.TestCase):
    """Hand-computed expectations for samples/clinic-customers.csv."""

    def setUp(self):
        self.result, _ = run_collect(CLINIC)

    def test_counts(self):
        counts = self.result["counts"]
        self.assertEqual(counts["ASK NOW"], 4)
        self.assertEqual(counts["FOLLOW UP"], 1)
        self.assertEqual(counts["WAIT"], 2)
        self.assertEqual(counts["RECOVERY"], 1)
        self.assertEqual(counts["DONE"], 2)
        self.assertEqual(counts["TOO LATE"], 1)
        self.assertEqual(counts["DO NOT ASK"], 1)
        self.assertEqual(self.result["customers_total"], 12)

    def test_to_ask_and_expected_reviews(self):
        self.assertEqual(self.result["to_ask"], 5)
        self.assertEqual(self.result["expected_reviews_low"], 1)
        self.assertEqual(self.result["expected_reviews_high"], 4)

    def test_ask_now_order_is_score_descending(self):
        names = [item["name"] for item in self.result["ask_now"]]
        self.assertEqual(names, ["Ayesha Rahman", "Carla Mendes",
                                 "Bilal Hossain", "Karen Doyle"])
        scores = [item["score"] for item in self.result["ask_now"]]
        self.assertEqual(scores, [100, 96, 82, 71])
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_follow_up_member(self):
        self.assertEqual([item["name"] for item in self.result["follow_up"]],
                         ["Emma Wilson"])

    def test_recovery_member(self):
        self.assertEqual([item["name"] for item in self.result["recovery"]],
                         ["Grace Liu"])

    def test_draft_names_service_and_link(self):
        draft = self.result["ask_now"][0]["draft"]
        self.assertIn("Ayesha", draft)
        self.assertIn("scale and polish", draft)
        self.assertIn("10 November 2026", draft)
        self.assertIn(LINK, draft)
        self.assertIn(BUSINESS, draft)

    def test_drafts_contain_no_forbidden_content(self):
        for group in ("ask_now", "follow_up", "recovery"):
            for item in self.result[group]:
                draft = item["draft"].lower()
                self.assertNotIn("5 star", draft)
                self.assertNotIn("five star", draft)
                self.assertNotIn("discount", draft)
                self.assertNotIn("voucher", draft)
                self.assertNotIn("free", draft)
                self.assertNotIn("i had a wonderful", draft)
                self.assertNotIn("highly recommend", draft)


class TestCleaningPlan(unittest.TestCase):
    """Hand-computed expectations for samples/cleaning-customers.csv."""

    def setUp(self):
        self.result, _ = run_collect(CLEANING)

    def test_counts(self):
        counts = self.result["counts"]
        self.assertEqual(counts["ASK NOW"], 4)
        self.assertEqual(counts["FOLLOW UP"], 1)
        self.assertEqual(counts["WAIT"], 4)
        self.assertEqual(counts["RECOVERY"], 1)
        self.assertEqual(counts["DONE"], 0)
        self.assertEqual(counts["TOO LATE"], 0)
        self.assertEqual(self.result["to_ask"], 5)
        self.assertEqual(self.result["expected_reviews_low"], 1)
        self.assertEqual(self.result["expected_reviews_high"], 4)

    def test_sms_draft_is_shorter_than_email(self):
        sms = next(item for item in self.result["ask_now"]
                   if item["channel"] == "sms")
        email = next(item for item in self.result["ask_now"]
                     if item["channel"] == "email")
        self.assertLess(len(sms["draft"]), len(email["draft"]))
        self.assertNotIn("\n", sms["draft"])


class TestTradesPlan(unittest.TestCase):
    """Hand-computed expectations for samples/trades-customers.csv."""

    def setUp(self):
        self.result, _ = run_collect(TRADES)

    def test_counts(self):
        counts = self.result["counts"]
        self.assertEqual(counts["ASK NOW"], 6)
        self.assertEqual(counts["FOLLOW UP"], 1)
        self.assertEqual(counts["WAIT"], 2)
        self.assertEqual(counts["RECOVERY"], 1)
        self.assertEqual(counts["DONE"], 1)
        self.assertEqual(counts["TOO LATE"], 0)
        self.assertEqual(counts["DO NOT ASK"], 1)
        self.assertEqual(self.result["to_ask"], 7)
        self.assertEqual(self.result["expected_reviews_low"], 2)
        self.assertEqual(self.result["expected_reviews_high"], 6)

    def test_follow_up_is_helen_marsh(self):
        self.assertEqual(
            [item["name"] for item in self.result["follow_up"]],
            ["Helen Marsh"])
        self.assertEqual(self.result["recovery"][0]["name"], "Julia Adams")


class TestCli(unittest.TestCase):
    SCRIPT = os.path.join(ROOT, "scripts", "testimonial_collector.py")

    def run_cli(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, self.SCRIPT, *args],
            capture_output=True, text=True, cwd=cwd or ROOT)

    def _base(self, sample=CLINIC):
        return [sample, "--business", BUSINESS, "--review-link", LINK,
                "--as-of", "2026-11-12"]

    def test_clinic_plan_stdout(self):
        proc = self.run_cli(*self._base())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("ASK NOW | 4", proc.stdout)
        self.assertIn("Expected reviews", proc.stdout)
        self.assertIn("Ayesha Rahman", proc.stdout)
        self.assertIn("Grace Liu", proc.stdout)

    def test_json_output_is_valid(self):
        proc = self.run_cli(*self._base(), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["customers_total"], 12)
        self.assertEqual(data["to_ask"], 5)
        self.assertEqual(data["counts"]["ASK NOW"], 4)

    def test_out_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "plan.md")
            proc = self.run_cli(*self._base(), "--out", out)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("plan written", proc.stdout)
            with open(out) as handle:
                self.assertIn("Ayesha Rahman", handle.read())

    def test_tracking_writes_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracking = os.path.join(tmp, "tracking.csv")
            proc = self.run_cli(*self._base(), "--tracking", tracking)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("tracking written", proc.stdout)
            with open(tracking, newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 6)  # 4 ask now + 1 follow up + 1 recovery
            self.assertEqual(rows[0]["customer_id"], "C001")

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

    def test_missing_business_or_link(self):
        proc = self.run_cli(CLINIC, "--as-of", "2026-11-12")
        self.assertEqual(proc.returncode, 2)
        proc = self.run_cli(CLINIC, "--business", BUSINESS,
                            "--as-of", "2026-11-12")
        self.assertEqual(proc.returncode, 2)

    def test_missing_file_exits_2(self):
        proc = self.run_cli("/nonexistent/customers.csv",
                            "--business", BUSINESS, "--review-link", LINK)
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
