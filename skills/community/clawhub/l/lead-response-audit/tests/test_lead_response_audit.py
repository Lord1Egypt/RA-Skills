#!/usr/bin/env python3
"""Tests for lead_response_audit.py.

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
from datetime import datetime, time, timezone, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import lead_response_audit as lra

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
CLINIC = os.path.join(ROOT, "samples", "clinic-leads.csv")
ESTATE = os.path.join(ROOT, "samples", "estate-leads.csv")
TRADES = os.path.join(ROOT, "samples", "trades-leads.csv")
AS_OF = datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)


def load(path, **kwargs):
    tz = kwargs.pop("tz", timezone.utc)
    return lra.load_csv(path, tz)


def run_audit(path, as_of=AS_OF, **kwargs):
    leads, problems = load(path, **kwargs)
    return lra.audit(leads, problems, as_of, **kwargs), problems


class TestTimestampParsing(unittest.TestCase):
    def test_iso_variants(self):
        parsed, aware = lra.parse_timestamp("2026-11-09 09:05")
        self.assertEqual(parsed, datetime(2026, 11, 9, 9, 5))
        self.assertFalse(aware)
        parsed, aware = lra.parse_timestamp("2026-11-09T09:05:00")
        self.assertEqual(parsed, datetime(2026, 11, 9, 9, 5))
        self.assertFalse(aware)

    def test_zulu_and_offset_are_aware(self):
        parsed, aware = lra.parse_timestamp("2026-11-09T09:05:00Z")
        self.assertTrue(aware)
        self.assertEqual(parsed.tzinfo, timezone.utc)
        parsed, aware = lra.parse_timestamp("2026-11-09 09:05:00+06:00")
        self.assertTrue(aware)
        self.assertEqual(parsed.utcoffset(), timedelta(hours=6))

    def test_day_first_and_other_formats(self):
        parsed, aware = lra.parse_timestamp("09/11/2026 09:05")
        self.assertEqual(parsed, datetime(2026, 11, 9, 9, 5))
        self.assertFalse(aware)
        parsed, _ = lra.parse_timestamp("2026/11/09 09:05")
        self.assertEqual(parsed, datetime(2026, 11, 9, 9, 5))
        parsed, _ = lra.parse_timestamp("09 Nov 2026 09:05")
        self.assertEqual(parsed, datetime(2026, 11, 9, 9, 5))

    def test_blank_and_bad(self):
        parsed, aware = lra.parse_timestamp("")
        self.assertIsNone(parsed)
        with self.assertRaises(ValueError):
            lra.parse_timestamp("not-a-date")

    def test_fixture_timestamp_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["timestamp_cases"]:
            if case["aware"] is None:
                with self.assertRaises(ValueError):
                    lra.parse_timestamp(case["raw"])
            else:
                _, aware = lra.parse_timestamp(case["raw"])
                self.assertEqual(aware, case["aware"], case["raw"])


class TestBusinessMinutes(unittest.TestCase):
    def setUp(self):
        self.open = time(9, 0)
        self.close = time(17, 0)
        self.days = frozenset((0, 1, 2, 3, 4))

    def bm(self, start, end):
        return lra.business_minutes(
            datetime.fromisoformat(start), datetime.fromisoformat(end),
            self.open, self.close, self.days)

    def test_fixture_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["business_minutes_cases"]:
            got = lra.business_minutes(
                datetime.fromisoformat(case["start"]),
                datetime.fromisoformat(case["end"]),
                lra.parse_hhmm(case["open"]), lra.parse_hhmm(case["close"]),
                lra.parse_days(case["days"]))
            self.assertEqual(got, case["expected"], case["label"])

    def test_partial_day_boundaries(self):
        # Reply before opening: zero business minutes even though 25 clock min.
        self.assertEqual(self.bm("2026-11-11 08:30", "2026-11-11 08:55"), 0)
        # Reply straddling close: only the in-hours part counts.
        self.assertEqual(self.bm("2026-11-09 16:30", "2026-11-09 17:30"), 30)
        # Reply straddling open: only the after-open part counts.
        self.assertEqual(self.bm("2026-11-09 08:30", "2026-11-09 09:30"), 30)

    def test_saturday_hours(self):
        # Mon-Sat week: Saturday counts.
        got = lra.business_minutes(
            datetime.fromisoformat("2026-11-07 10:00"),
            datetime.fromisoformat("2026-11-07 12:00"),
            self.open, self.close, frozenset((0, 1, 2, 3, 4, 5)))
        self.assertEqual(got, 120)


class TestOptionParsing(unittest.TestCase):
    def test_parse_days(self):
        self.assertEqual(lra.parse_days("mon-fri"), frozenset((0, 1, 2, 3, 4)))
        self.assertEqual(lra.parse_days("mon-sat"), frozenset((0, 1, 2, 3, 4, 5)))
        self.assertEqual(lra.parse_days("everyday"), frozenset(range(7)))
        self.assertEqual(lra.parse_days("mon,wed,fri"), frozenset((0, 2, 4)))
        with self.assertRaises(lra.AuditError):
            lra.parse_days("fri-mon")
        with self.assertRaises(lra.AuditError):
            lra.parse_days("xyz")

    def test_parse_hhmm_and_tz(self):
        self.assertEqual(lra.parse_hhmm("09:00"), time(9, 0))
        with self.assertRaises(lra.AuditError):
            lra.parse_hhmm("9am")
        self.assertEqual(lra.parse_tz("UTC"), timezone.utc)
        self.assertEqual(lra.parse_tz("+06:00"), timezone(timedelta(hours=6)))
        with self.assertRaises(lra.AuditError):
            lra.parse_tz("Dhaka")


class TestLoadCsv(unittest.TestCase):
    def _write(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8")
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_clinic_load_counts_and_problems(self):
        leads, problems = load(CLINIC)
        self.assertEqual(len(leads), 13)
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("duplicate" in p for p in problems))
        self.assertTrue(any("not-a-date" in p for p in problems))

    def test_header_case_insensitive(self):
        path = self._write(
            "Lead_ID,Created_At,First_Response_At\n"
            "A,2026-11-09 09:00,2026-11-09 09:05\n")
        leads, _ = load(path)
        self.assertEqual(len(leads), 1)

    def test_missing_required_column(self):
        path = self._write("lead_id,source\nA,web\n")
        with self.assertRaises(lra.AuditError):
            load(path)

    def test_mixed_naive_and_aware_rejected(self):
        path = self._write(
            "lead_id,created_at,first_response_at\n"
            "A,2026-11-09 09:00,2026-11-09 09:05\n"
            "B,2026-11-09T09:00:00Z,2026-11-09T09:10:00Z\n")
        with self.assertRaises(lra.AuditError):
            load(path)

    def test_aware_timestamps_converted_to_business_tz(self):
        path = self._write(
            "lead_id,created_at,first_response_at\n"
            "A,2026-11-09T09:00:00+06:00,2026-11-09T09:30:00+06:00\n")
        leads, _ = load(path, tz=timezone(timedelta(hours=6)))
        self.assertEqual(leads[0]["created"].utcoffset(), timedelta(hours=6))

    def test_reply_before_created_skipped(self):
        path = self._write(
            "lead_id,created_at,first_response_at\n"
            "A,2026-11-09 10:00,2026-11-09 09:00\n"
            "B,2026-11-09 09:00,2026-11-09 09:05\n")
        leads, problems = load(path)
        self.assertEqual(len(leads), 1)
        self.assertTrue(any("before created_at" in p for p in problems))

    def test_won_values(self):
        path = self._write(
            "lead_id,created_at,first_response_at,won\n"
            "A,2026-11-09 09:00,2026-11-09 09:01,1\n"
            "B,2026-11-09 09:00,2026-11-09 09:01,yes\n"
            "C,2026-11-09 09:00,2026-11-09 09:01,no\n"
            "D,2026-11-09 09:00,2026-11-09 09:01,\n")
        leads, _ = load(path)
        self.assertEqual([lead["won"] for lead in leads],
                         [True, True, False, None])

    def test_empty_file_rejected(self):
        path = self._write("lead_id,created_at\n")
        with self.assertRaises(lra.AuditError):
            load(path)

    def test_missing_file(self):
        with self.assertRaises(lra.AuditError):
            load("/nonexistent/leads.csv")


class TestClinicAudit(unittest.TestCase):
    """Hand-computed expectations for samples/clinic-leads.csv."""

    def setUp(self):
        self.result, _ = run_audit(CLINIC)

    def test_counts(self):
        self.assertEqual(self.result["leads_total"], 13)
        self.assertEqual(self.result["answered"], 11)
        self.assertEqual(self.result["never_answered"], 2)
        self.assertAlmostEqual(self.result["never_share_pct"], 200 / 13)

    def test_clock_stats(self):
        clock = self.result["clock"]
        self.assertEqual(clock["median_minutes"], 45)
        self.assertEqual(clock["p90_minutes"], 1500)
        self.assertAlmostEqual(clock["pct_within_goal"], 300 / 11)
        self.assertAlmostEqual(clock["pct_within_sla"], 600 / 11)
        self.assertAlmostEqual(clock["pct_within_24h"], 900 / 11)

    def test_business_stats(self):
        business = self.result["business"]
        self.assertEqual(business["median_minutes"], 30)
        self.assertEqual(business["p90_minutes"], 90)
        self.assertAlmostEqual(business["pct_within_goal"], 400 / 11)
        self.assertAlmostEqual(business["pct_within_sla"], 900 / 11)
        self.assertAlmostEqual(business["pct_within_24h"], 100.0)

    def test_arrival_split(self):
        arrival = self.result["arrival"]
        self.assertEqual(arrival["in_hours_leads"], 9)
        self.assertEqual(arrival["after_hours_leads"], 4)
        self.assertEqual(arrival["in_hours_median_clock"], 37.5)
        self.assertEqual(arrival["after_hours_median_clock"], 880)
        self.assertEqual(arrival["in_hours_never"], 1)
        self.assertEqual(arrival["after_hours_never"], 1)

    def test_never_list_ages(self):
        never = {item["lead_id"]: item for item in self.result["never_list"]}
        self.assertEqual(sorted(never), ["L007", "L008"])
        self.assertAlmostEqual(never["L007"]["age_days"], 1.9)
        self.assertAlmostEqual(never["L008"]["age_days"], 3.8)

    def test_by_source(self):
        by_source = {row["name"]: row for row in self.result["by_source"]}
        website = by_source["website"]
        self.assertEqual((website["n"], website["answered"], website["never"]),
                         (6, 5, 1))
        self.assertEqual(website["median_business_minutes"], 30)
        self.assertAlmostEqual(website["pct_within_sla"], 80.0)
        google = by_source["google"]
        self.assertEqual(google["median_business_minutes"], 45)
        self.assertAlmostEqual(google["pct_within_sla"], 200 / 3)

    def test_touches(self):
        touches = self.result["touches"]
        self.assertEqual(touches["median"], 1)
        self.assertEqual(touches["one_and_done"], 7)
        self.assertAlmostEqual(touches["one_and_done_pct"], 700 / 11)

    def test_won_by_band(self):
        bands = {b["band"]: b for b in self.result["won_by_band"]}
        self.assertEqual((bands["under 5 min"]["n"], bands["under 5 min"]["won"]),
                         (2, 2))
        self.assertEqual((bands["5 min - 1 hour"]["n"],
                          bands["5 min - 1 hour"]["won"]), (1, 0))
        self.assertEqual(bands["1 - 24 hours"]["n"], 0)
        self.assertTrue(bands["under 5 min"]["small_sample"])

    def test_leak_scenario(self):
        result, _ = run_audit(CLINIC, job_value=250, close_rate=0.25)
        self.assertEqual(result["leak_scenario"]["at_stake"], 125.0)

    def test_verdict_and_fixes(self):
        self.assertEqual(self.result["verdict"], "NEEDS WORK")
        self.assertEqual(len(self.result["fixes"]), 4)


class TestEstateAudit(unittest.TestCase):
    """Hand-computed expectations for samples/estate-leads.csv
    (Mon-Sat 09:00-18:00)."""

    def setUp(self):
        self.result, _ = run_audit(
            ESTATE, open_at=time(9, 0), close_at=time(18, 0),
            weekdays=frozenset((0, 1, 2, 3, 4, 5)))

    def test_counts(self):
        self.assertEqual((self.result["leads_total"], self.result["answered"],
                          self.result["never_answered"]), (16, 13, 3))

    def test_clock_and_business_medians(self):
        self.assertEqual(self.result["clock"]["median_minutes"], 20)
        self.assertAlmostEqual(self.result["clock"]["p90_minutes"], 1160.0)
        self.assertEqual(self.result["business"]["median_minutes"], 12)
        self.assertAlmostEqual(self.result["business"]["p90_minutes"], 294.0)

    def test_owner_split(self):
        by_owner = {row["name"]: row for row in self.result["by_owner"]}
        ana = by_owner["Ana"]
        self.assertEqual((ana["n"], ana["answered"], ana["never"]), (8, 8, 0))
        self.assertEqual(ana["median_business_minutes"], 7.5)
        self.assertAlmostEqual(ana["pct_within_sla"], 100.0)
        ben = by_owner["Ben"]
        self.assertEqual((ben["n"], ben["answered"], ben["never"]), (8, 5, 3))
        self.assertEqual(ben["median_business_minutes"], 150)
        self.assertAlmostEqual(ben["pct_within_sla"], 20.0)

    def test_won_by_band(self):
        bands = {b["band"]: b for b in self.result["won_by_band"]}
        self.assertEqual((bands["under 5 min"]["n"], bands["under 5 min"]["won"]),
                         (3, 3))
        self.assertEqual((bands["5 min - 1 hour"]["n"],
                          bands["5 min - 1 hour"]["won"]), (5, 2))
        self.assertAlmostEqual(bands["5 min - 1 hour"]["win_rate_pct"], 40.0)
        self.assertEqual((bands["1 - 24 hours"]["n"],
                          bands["1 - 24 hours"]["won"]), (5, 0))

    def test_verdict_and_single_fix(self):
        self.assertEqual(self.result["verdict"], "NEEDS WORK")
        self.assertEqual(len(self.result["fixes"]), 1)
        self.assertIn("never got", self.result["fixes"][0])

    def test_touches(self):
        self.assertEqual(self.result["touches"]["median"], 2)
        self.assertEqual(self.result["touches"]["one_and_done"], 5)


class TestTradesAudit(unittest.TestCase):
    """Hand-computed expectations for samples/trades-leads.csv
    (Mon-Fri 08:00-17:00)."""

    def setUp(self):
        self.result, _ = run_audit(
            TRADES, open_at=time(8, 0), close_at=time(17, 0))

    def test_healthy(self):
        self.assertEqual((self.result["leads_total"], self.result["answered"],
                          self.result["never_answered"]), (12, 11, 1))
        self.assertEqual(self.result["business"]["median_minutes"], 10)
        self.assertEqual(self.result["business"]["p90_minutes"], 20)
        self.assertEqual(self.result["verdict"], "HEALTHY")

    def test_leak_and_won_bands(self):
        result, _ = run_audit(
            TRADES, open_at=time(8, 0), close_at=time(17, 0),
            job_value=850, close_rate=0.3)
        self.assertEqual(result["leak_scenario"]["at_stake"], 255.0)
        bands = {b["band"]: b for b in result["won_by_band"]}
        self.assertEqual((bands["under 5 min"]["n"], bands["under 5 min"]["won"]),
                         (3, 3))
        self.assertEqual((bands["5 min - 1 hour"]["n"],
                          bands["5 min - 1 hour"]["won"]), (7, 3))


class TestCli(unittest.TestCase):
    SCRIPT = os.path.join(ROOT, "scripts", "lead_response_audit.py")

    def run_cli(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, self.SCRIPT, *args],
            capture_output=True, text=True, cwd=cwd or ROOT)

    def test_clinic_report_stdout(self):
        proc = self.run_cli(CLINIC, "--as-of", "2026-11-12 12:00")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Verdict: NEEDS WORK", proc.stdout)
        self.assertIn("13 leads, 11 answered, 2 never answered", proc.stdout)
        self.assertIn("L007", proc.stdout)
        self.assertIn("What to fix first", proc.stdout)

    def test_json_output_is_valid(self):
        proc = self.run_cli(CLINIC, "--as-of", "2026-11-12 12:00", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["leads_total"], 13)
        self.assertEqual(data["verdict"], "NEEDS WORK")

    def test_out_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "report.md")
            proc = self.run_cli(CLINIC, "--as-of", "2026-11-12 12:00",
                                "--out", out)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("report written", proc.stdout)
            self.assertTrue(os.path.exists(out))
            with open(out) as handle:
                self.assertIn("NEEDS WORK", handle.read())

    def test_no_files_written_without_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(os.listdir(tmp))
            proc = self.run_cli(CLINIC, "--as-of", "2026-11-12 12:00", cwd=tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(set(os.listdir(tmp)), before)

    def test_missing_file_exits_2(self):
        proc = self.run_cli("/nonexistent/leads.csv")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr)

    def test_job_value_needs_close_rate(self):
        proc = self.run_cli(CLINIC, "--job-value", "250")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr)

    def test_close_after_open_required(self):
        proc = self.run_cli(CLINIC, "--open", "17:00", "--close", "09:00")
        self.assertEqual(proc.returncode, 2)

    def test_no_network_code(self):
        with open(self.SCRIPT) as handle:
            source = handle.read()
        for banned in ("socket", "urllib", "requests", "http.client", "urlopen"):
            self.assertNotIn(banned, source)


if __name__ == "__main__":
    unittest.main()
