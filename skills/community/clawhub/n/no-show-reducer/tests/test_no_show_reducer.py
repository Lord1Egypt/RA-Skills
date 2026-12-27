#!/usr/bin/env python3
"""Tests for no-show-reducer. Every expected value is hand-computed from
the sample CSVs or from small synthetic CSVs built inside the tests."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import no_show_reducer as nsr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "no_show_reducer.py")
SAMPLES = os.path.join(ROOT, "samples")
BUSINESS = "Bright Smile Dental"


def run_cli(csv_path, business=BUSINESS, extra=None):
    cmd = [sys.executable, SCRIPT, csv_path, "--business", business,
           "--as-of", "2026-11-12", "--json"]
    if extra:
        cmd.extend(extra)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError("CLI failed: %s" % proc.stderr)
    return json.loads(proc.stdout)


def load_result(name):
    return run_cli(os.path.join(SAMPLES, name))


def make_row(lead_days=1, confirmed=True, prior=0, first=False, reminders=1):
    appt = datetime(2026, 11, 12, 10, 0)
    return {
        "appointment_id": "X1",
        "customer_name": "Test Person",
        "service": "check-up",
        "appointment_at": appt,
        "booked_at": appt - timedelta(days=lead_days),
        "status": "booked",
        "fee": 100,
        "reminders": reminders,
        "confirmed": confirmed,
        "prior_no_shows": prior,
        "first_visit": first,
    }


def csv_text(rows):
    header = ("appointment_id,customer_name,service,appointment_datetime,"
              "booked_datetime,status,fee,reminders,confirmed,"
              "prior_no_shows,first_visit")
    return header + "\n" + "\n".join(rows) + "\n"


def analyze_text(text, as_of="2026-11-12"):
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as tmp:
        tmp.write(text)
        path = tmp.name
    try:
        rows, problems = nsr.load_bookings(path)
        from datetime import date as _date
        result = nsr.analyze(rows, BUSINESS, _date.fromisoformat(as_of))
        result["problems"] = problems
        return result
    finally:
        os.unlink(path)


class TestClinicSample(unittest.TestCase):
    def setUp(self):
        self.result = load_result("clinic-appointments.csv")

    def test_counts_and_rate(self):
        self.assertEqual(self.result["total_rows"], 20)
        self.assertEqual(self.result["decided"], 16)
        self.assertEqual(self.result["attended"], 11)
        self.assertEqual(self.result["no_shows"], 5)
        self.assertEqual(self.result["cancelled"], 2)
        self.assertEqual(self.result["upcoming"], 2)
        self.assertEqual(self.result["stale_bookings"], 0)
        # 5 / 16 = 31.25 -> 31.2
        self.assertEqual(self.result["no_show_rate"], 31.2)
        self.assertEqual(self.result["verdict"], "LEAKING")

    def test_money(self):
        # No-show fees: 200 + 120 + 120 + 80 + 120 = 640
        self.assertEqual(self.result["lost_revenue"], 640)
        self.assertEqual(self.result["avg_no_show_fee"], 128)
        # 640 x 0.34 = 217.6 -> 218
        self.assertEqual(self.result["recoverable_scenario"], 218)
        self.assertEqual(self.result["no_shows_without_fee"], 0)

    def test_reminder_split(self):
        # Reminded: 11 decided, 1 no-show -> 9.1%
        self.assertEqual(self.result["reminded"]["decided"], 11)
        self.assertEqual(self.result["reminded"]["no_shows"], 1)
        self.assertEqual(self.result["reminded"]["rate"], 9.1)
        # Unreminded: 5 decided, 4 no-shows -> 80.0%
        self.assertEqual(self.result["unreminded"]["decided"], 5)
        self.assertEqual(self.result["unreminded"]["no_shows"], 4)
        self.assertEqual(self.result["unreminded"]["rate"], 80.0)

    def test_service_segments(self):
        by_service = self.result["segments"]["by_service"]
        self.assertEqual(by_service["check-up"]["rate"], 14.3)
        self.assertEqual(by_service["check-up"]["decided"], 7)
        self.assertEqual(by_service["cleaning"]["rate"], 60.0)
        self.assertEqual(by_service["cleaning"]["decided"], 5)
        self.assertEqual(by_service["filling"]["rate"], 25.0)
        self.assertEqual(by_service["filling"]["decided"], 4)

    def test_weekday_segments(self):
        by_day = self.result["segments"]["by_weekday"]
        self.assertEqual(by_day["Tuesday"]["rate"], 25.0)
        self.assertEqual(by_day["Wednesday"]["rate"], 66.7)
        self.assertEqual(by_day["Thursday"]["rate"], 33.3)
        self.assertEqual(by_day["Friday"]["rate"], 33.3)
        # Monday (1) and Saturday (2) are below the segment minimum.
        self.assertNotIn("Monday", by_day)
        self.assertNotIn("Saturday", by_day)

    def test_lead_time_segments(self):
        by_lead = self.result["segments"]["by_lead_time"]
        self.assertEqual(by_lead["0-1 days"]["rate"], 12.5)
        self.assertEqual(by_lead["0-1 days"]["decided"], 8)
        self.assertEqual(by_lead["2-7 days"]["rate"], 50.0)
        self.assertEqual(by_lead["8+ days"]["rate"], 50.0)

    def test_weekly_trend(self):
        trend = self.result["weekly_trend"]
        self.assertEqual(
            [(w["week_of"], w["rate"]) for w in trend],
            [("2026-10-19", 20.0), ("2026-10-26", 50.0), ("2026-11-02", 50.0)],
        )

    def test_repeat_offenders(self):
        offenders = self.result["repeat_offenders"]
        self.assertEqual(len(offenders), 1)
        self.assertEqual(offenders[0]["customer_name"], "Maria Santos")
        self.assertEqual(offenders[0]["no_shows"], 2)
        self.assertEqual(offenders[0]["lost"], 240)
        self.assertEqual(offenders[0]["escalation"], "confirmation-required")

    def test_risk_list_order(self):
        risk = self.result["risk_list"]
        self.assertEqual([r["customer_name"] for r in risk],
                         ["Omar Farouk", "Zoe Adams"])
        self.assertEqual(risk[0]["risk_band"], "HIGH")
        self.assertEqual(risk[0]["risk_score"], 6)
        self.assertIn("not confirmed", risk[0]["reasons"])
        self.assertIn("2 prior no-shows", risk[0]["reasons"])
        self.assertIn("booked 9 days ahead", risk[0]["reasons"])
        self.assertIn("no reminder sent yet", risk[0]["reasons"])
        self.assertEqual(risk[1]["risk_band"], "LOW")
        self.assertEqual(risk[1]["risk_score"], 0)

    def test_follow_ups_only_recent(self):
        # Carla Mendes (Nov 6, 6 days ago) is in; the older no-shows are not.
        follow = self.result["follow_ups"]
        self.assertEqual(len(follow), 1)
        self.assertEqual(follow[0]["customer_name"], "Carla Mendes")
        self.assertIn("No worries at all", follow[0]["draft"])

    def test_policy_is_reminder_timing(self):
        self.assertEqual(self.result["policy"]["key"], "reminder-timing")

    def test_no_problems(self):
        self.assertEqual(self.result["problems"], [])


class TestTradesSample(unittest.TestCase):
    def setUp(self):
        self.result = load_result("trades-appointments.csv")

    def test_counts_and_rate(self):
        # 14 lines, 1 duplicate problem, so 13 rows loaded.
        self.assertEqual(self.result["total_rows"], 13)
        self.assertEqual(self.result["decided"], 10)
        self.assertEqual(self.result["attended"], 8)
        self.assertEqual(self.result["no_shows"], 2)
        self.assertEqual(self.result["no_show_rate"], 20.0)
        self.assertEqual(self.result["verdict"], "LEAKING")

    def test_money(self):
        self.assertEqual(self.result["lost_revenue"], 630)
        self.assertEqual(self.result["avg_no_show_fee"], 315)
        # 630 x 0.34 = 214.2 -> 214
        self.assertEqual(self.result["recoverable_scenario"], 214)

    def test_reminder_rule_does_not_fire(self):
        # Unreminded group has only 3 decided, below the 5 minimum.
        self.assertEqual(self.result["unreminded"]["decided"], 3)
        self.assertEqual(self.result["reminded"]["rate"], 0.0)

    def test_policy_is_long_lead(self):
        # Both no-shows were booked 16 days ahead.
        self.assertEqual(self.result["policy"]["key"], "long-lead")

    def test_service_segments(self):
        by_service = self.result["segments"]["by_service"]
        self.assertEqual(by_service["boiler repair"]["rate"], 25.0)
        self.assertEqual(by_service["leak repair"]["rate"], 33.3)
        self.assertEqual(by_service["drain unblock"]["rate"], 0.0)

    def test_weekly_trend(self):
        trend = self.result["weekly_trend"]
        self.assertEqual(
            [(w["week_of"], w["rate"]) for w in trend],
            [("2026-10-19", 0.0), ("2026-10-26", 33.3), ("2026-11-02", 33.3)],
        )

    def test_no_repeat_offenders(self):
        self.assertEqual(self.result["repeat_offenders"], [])

    def test_follow_up_boundary(self):
        # Alan Turner, Nov 5, exactly 7 days before Nov 12, is included.
        follow = self.result["follow_ups"]
        self.assertEqual(len(follow), 1)
        self.assertEqual(follow[0]["customer_name"], "Alan Turner")

    def test_duplicate_problem(self):
        self.assertEqual(len(self.result["problems"]), 1)
        self.assertIn("duplicate appointment_id T001", self.result["problems"][0])

    def test_risk_list(self):
        risk = self.result["risk_list"]
        self.assertEqual(risk[0]["customer_name"], "Chris Evans")
        self.assertEqual(risk[0]["risk_score"], 6)
        self.assertEqual(risk[0]["risk_band"], "HIGH")
        self.assertEqual(risk[1]["customer_name"], "Nina Ross")
        self.assertEqual(risk[1]["risk_band"], "LOW")


class TestTutorSample(unittest.TestCase):
    def setUp(self):
        self.result = load_result("tutor-appointments.csv")

    def test_counts_and_rate(self):
        self.assertEqual(self.result["total_rows"], 12)
        self.assertEqual(self.result["decided"], 9)
        self.assertEqual(self.result["no_shows"], 1)
        # 1 / 9 = 11.11 -> 11.1
        self.assertEqual(self.result["no_show_rate"], 11.1)
        self.assertEqual(self.result["verdict"], "NEEDS WORK")

    def test_money(self):
        self.assertEqual(self.result["lost_revenue"], 40)
        self.assertEqual(self.result["recoverable_scenario"], 14)

    def test_policy_is_keep_ladder(self):
        self.assertEqual(self.result["policy"]["key"], "keep-ladder")

    def test_weekday_segments_all_folded(self):
        self.assertEqual(self.result["segments"]["by_weekday"], {})

    def test_weekly_trend(self):
        trend = self.result["weekly_trend"]
        self.assertEqual(
            [(w["week_of"], w["rate"]) for w in trend],
            [("2026-10-26", 0.0), ("2026-11-02", 25.0)],
        )

    def test_medium_risk(self):
        risk = self.result["risk_list"]
        self.assertEqual(risk[0]["customer_name"], "Nina Ross")
        self.assertEqual(risk[0]["risk_score"], 3)
        self.assertEqual(risk[0]["risk_band"], "MEDIUM")
        self.assertEqual(risk[1]["risk_band"], "LOW")


class TestFixtures(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            self.fixtures = json.load(handle)

    def test_lead_buckets(self):
        for case in self.fixtures["lead_bucket_cases"]:
            self.assertEqual(
                nsr._lead_bucket(case["lead_days"]), case["bucket"]
            )

    def test_risk_scores(self):
        for case in self.fixtures["risk_cases"]:
            row = make_row(
                lead_days=case["lead_days"],
                confirmed=case["confirmed"],
                prior=case["prior_no_shows"],
                first=case["first_visit"],
                reminders=case["reminders"],
            )
            score, band, _reasons = nsr._risk_score(row)
            self.assertEqual(score, case["score"])
            self.assertEqual(band, case["band"])

    def test_verdict_bands(self):
        for case in self.fixtures["verdict_cases"]:
            rate = case["rate"]
            if rate <= nsr.HEALTHY_MAX:
                verdict = "HEALTHY"
            elif rate <= nsr.LEAKING_MIN:
                verdict = "NEEDS WORK"
            else:
                verdict = "LEAKING"
            self.assertEqual(verdict, case["verdict"])


class TestPolicyRules(unittest.TestCase):
    def _policy(self, rows):
        result = analyze_text(csv_text(rows))
        return result["policy"]["key"]

    def test_deposit_when_leaking_without_pattern(self):
        # 4 no-shows of 12 decided, all reminded, all short lead, no priors.
        rows = []
        for i in range(8):
            rows.append(
                "A%02d,Attended Person,check-up,2026-11-%02d 10:00,"
                "2026-11-%02d,attended,80,1,yes,0,no"
                % (i, 10 - i, 9 - i)
            )
        for i in range(4):
            rows.append(
                "N%02d,No Show Person,check-up,2026-10-%02d 10:00,"
                "2026-10-%02d,no-show,80,1,yes,0,no"
                % (i, 28 - i, 27 - i)
            )
        # 4/12 = 33.3% LEAKING, reminders equal, no repeat, no long lead.
        self.assertEqual(self._policy(rows), "deposit")

    def test_repeat_offenders_rule(self):
        rows = []
        for i in range(8):
            rows.append(
                "A%02d,Attended Person,check-up,2026-11-%02d 10:00,"
                "2026-11-%02d,attended,80,1,yes,0,no"
                % (i, 10 - i, 9 - i)
            )
        # 2 no-shows, both with 2+ prior no-shows.
        rows.append(
            "N01,Repeat Person,check-up,2026-11-08 10:00,2026-11-07,"
            "no-show,80,1,yes,2,no"
        )
        rows.append(
            "N02,Repeat Person,check-up,2026-10-28 10:00,2026-10-27,"
            "no-show,80,1,yes,3,no"
        )
        self.assertEqual(self._policy(rows), "repeat-offenders")


class TestLoadingProblems(unittest.TestCase):
    def test_unknown_status_is_a_problem(self):
        text = csv_text([
            "A1,Person,check-up,2026-11-10 10:00,2026-11-09,maybe,80,1,yes,0,no",
        ])
        result = analyze_text(text)
        self.assertEqual(result["total_rows"], 0)
        self.assertEqual(len(result["problems"]), 1)
        self.assertIn("unknown status", result["problems"][0])

    def test_bad_date_is_a_problem(self):
        text = csv_text([
            "A1,Person,check-up,not-a-date,2026-11-09,attended,80,1,yes,0,no",
        ])
        result = analyze_text(text)
        self.assertEqual(result["total_rows"], 0)
        self.assertIn("unparseable appointment_datetime", result["problems"][0])

    def test_booked_after_appointment_is_a_problem(self):
        text = csv_text([
            "A1,Person,check-up,2026-11-10 10:00,2026-11-11,attended,80,1,yes,0,no",
        ])
        result = analyze_text(text)
        self.assertEqual(result["total_rows"], 0)
        self.assertIn("booked_datetime is after", result["problems"][0])

    def test_stale_booking_counted_not_risked(self):
        text = csv_text([
            "A1,Attended,check-up,2026-11-10 10:00,2026-11-09,attended,80,1,yes,0,no",
            "B1,Stale Person,check-up,2026-11-05 10:00,2026-11-04,booked,80,0,no,0,no",
            "B2,Future Person,check-up,2026-11-14 10:00,2026-11-12,booked,80,0,no,0,no",
        ])
        result = analyze_text(text)
        self.assertEqual(result["stale_bookings"], 1)
        self.assertEqual(result["upcoming"], 1)
        self.assertEqual(result["risk_list"][0]["customer_name"], "Future Person")

    def test_missing_fee_counts_in_rate_not_money(self):
        text = csv_text([
            "A1,Attended,check-up,2026-11-10 10:00,2026-11-09,attended,80,1,yes,0,no",
            "A2,No Show,check-up,2026-11-09 10:00,2026-11-08,no-show,,0,no,0,no",
        ])
        result = analyze_text(text)
        self.assertEqual(result["no_shows"], 1)
        self.assertEqual(result["no_show_rate"], 50.0)
        self.assertEqual(result["lost_revenue"], 0)
        self.assertEqual(result["no_shows_without_fee"], 1)

    def test_missing_file_exits_2(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "/tmp/does-not-exist-xyz.csv",
             "--business", BUSINESS],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)


class TestDrafts(unittest.TestCase):
    def test_drafts_carry_real_data(self):
        row = make_row()
        row["customer_name"] = "Noah Kim"
        confirm = nsr.draft_confirm(row, BUSINESS)
        self.assertIn("Noah", confirm)
        self.assertIn("12 November 2026 at 10:00", confirm)
        self.assertIn("check-up", confirm)
        self.assertIn(BUSINESS, confirm)
        self.assertNotIn("[FILL]", confirm)
        remind = nsr.draft_remind(row, BUSINESS)
        self.assertIn("tomorrow", remind)
        self.assertIn("10:00", remind)
        morning = nsr.draft_morning(row, BUSINESS)
        self.assertIn("good morning", morning)
        follow = nsr.draft_follow_up(row, BUSINESS)
        self.assertIn("No worries at all", follow)
        self.assertNotIn("last chance", follow)
        self.assertNotIn("expires", follow)

    def test_drafts_have_no_fake_urgency(self):
        result = load_result("clinic-appointments.csv")
        banned = ("last chance", "expires tonight", "only 1 left", "act now")
        for item in result["risk_list"]:
            for key in ("confirm_draft", "remind_draft", "morning_draft"):
                for phrase in banned:
                    self.assertNotIn(phrase, item[key].lower())
        for item in result["follow_ups"]:
            for phrase in banned:
                self.assertNotIn(phrase, item["draft"].lower())


class TestSafety(unittest.TestCase):
    def test_no_network_code(self):
        with open(SCRIPT, encoding="utf-8") as handle:
            source = handle.read()
        for token in ("socket", "urllib", "requests", "http.client"):
            self.assertNotIn(token, source)

    def test_no_em_or_en_dashes(self):
        for path in (SCRIPT, __file__):
            with open(path, encoding="utf-8") as handle:
                source = handle.read()
            self.assertNotIn("\u2014", source)
            self.assertNotIn("\u2013", source)

    def test_cli_writes_nothing_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(SAMPLES, "tutor-appointments.csv")
            proc = subprocess.run(
                [sys.executable, SCRIPT, src, "--business", BUSINESS,
                 "--as-of", "2026-11-12"],
                capture_output=True, text=True, cwd=tmp,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(os.listdir(tmp), [])

    def test_out_writes_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(SAMPLES, "clinic-appointments.csv")
            out = os.path.join(tmp, "plan.md")
            proc = subprocess.run(
                [sys.executable, SCRIPT, src, "--business", BUSINESS,
                 "--as-of", "2026-11-12", "--out", out],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0)
            with open(out, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("# No-show audit", text)
            self.assertIn("LEAKING", text)
            self.assertIn("Maria Santos", text)

    def test_version_flag(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "--version"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn(nsr.VERSION, proc.stdout)


if __name__ == "__main__":
    unittest.main()
