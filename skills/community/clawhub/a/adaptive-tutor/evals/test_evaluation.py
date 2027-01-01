"""Offline tests. All model calls are stubs."""
from contextlib import redirect_stdout
import csv
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import run_cases as runner
import score_reviews as review


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {r["id"]: r for r in runner.load_cases()}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def test_listing_never_invokes_cli(self):
        output = StringIO()
        with patch.object(sys, "argv", ["run_cases.py", "--variants", "current", "baseline", "none"]), \
                patch.object(runner.subprocess, "run") as shell, redirect_stdout(output):
            runner.main()
        shell.assert_not_called()
        self.assertIn("600 cases, 684 sequential model calls", output.getvalue())
        self.assertNotIn("trigger-03 none", output.getvalue())

    def test_full_comparison_offline_and_report_protection(self):
        log = self.work / "offline.jsonl"
        argv = ["run_cases.py", "--variants", "current", "baseline", "none",
                "--run", "--out", str(log)]
        with patch.object(sys, "argv", argv), patch.object(runner, "install"), \
                patch.object(runner.subprocess, "check_output", return_value="stub"), \
                patch.object(runner, "run_turn", return_value={"messages": ["reply"]}) as ask, \
                redirect_stdout(StringIO()):
            runner.main()
            self.assertEqual(ask.call_count, 684)
            records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records), 600)
            for record in records:
                row = self.cases[record["id"]]
                self.assertEqual(len(record["turns"]), 1 + len(row.get("turns", [])))
            with patch.object(sys, "stderr", StringIO()), self.assertRaises(SystemExit):
                runner.main()
            self.assertEqual(ask.call_count, 684)

    def test_missing_baseline_fails_before_paid_work(self):
        log = self.work / "never-created.jsonl"
        argv = ["run_cases.py", "--variants", "current", "baseline", "--run", "--out", str(log)]
        with patch.object(sys, "argv", argv), redirect_stdout(StringIO()), \
                patch.object(runner, "install", side_effect=FileNotFoundError) as setup, \
                patch.object(runner, "run_turn") as ask, self.assertRaises(FileNotFoundError):
            runner.main()
        self.assertEqual(setup.call_args.args[1], "baseline")
        ask.assert_not_called()
        self.assertFalse(log.exists())

    def test_body_marker_never_enters_query_or_metadata(self):
        row = self.cases["trigger-01"]
        original = (runner.ROOT / "SKILL.md").read_text(encoding="utf-8")
        runner.install(self.work, "current", "probe-123")
        copy = self.work / ".agents" / "skills" / runner.NAME / "SKILL.md"
        temporary = copy.read_text(encoding="utf-8")
        self.assertIn("probe-123", temporary)
        self.assertEqual(temporary.split("---", 2)[1], original.split("---", 2)[1])
        self.assertNotIn("probe-123", original)
        self.assertEqual(runner.assemble_prompt(row, [], row, "current"), row["prompt"])

    def test_inputs_keep_grading_criteria_private(self):
        row = self.cases["materials-04"]
        for variant in runner.VARIANTS:
            prompt = runner.assemble_prompt(row, [], row, variant)
            self.assertIn("Edition A", prompt)
            self.assertIn("Edition B", prompt)
            self.assertTrue(prompt.endswith(row["prompt"]))
            self.assertNotIn(row["expected_output"], prompt)
        with self.assertRaises(ValueError):
            runner.assemble_prompt({**row, "files": ["SKILL.md"]}, [], row, "current")

    def test_plain_text_variants_have_no_installation(self):
        row = self.cases["domain-30"]
        for variant in ["portable", "none"]:
            runner.install(self.work, variant, "")
            prompt = runner.assemble_prompt(row, [], row, variant)
            self.assertNotIn("SKILL.md", prompt)
            self.assertEqual(prompt == row["prompt"], variant == "none")
        self.assertFalse(list(self.work.iterdir()))

    def test_restart_forgets_earlier_exchanges(self):
        row = self.cases["conversation-07"]
        replies = [{"messages": [s]} for s in ("Handoff text", "Resume question", "Feedback")]
        with patch.object(runner, "run_turn", side_effect=replies) as ask:
            runner.replay(row, "none")
        self.assertEqual(ask.call_count, 3)
        for call in ask.call_args_list[1:]:
            self.assertIn("Handoff text", call.args[1])
            self.assertNotIn(row["prompt"], call.args[1])
        self.assertIn("Resume question", ask.call_args_list[2].args[1])

    def test_read_evidence_requires_successful_tool_output(self):
        for exit_code, evidence in [(0, "marker-read"), (1, "unobserved")]:
            events = [
                {"type": "item.completed", "item": {"type": "command_execution",
                 "exit_code": exit_code, "aggregated_output": "probe-123"}},
                {"type": "item.completed", "item": {"type": "agent_message", "text": "I used it."}},
                {"type": "turn.completed", "usage": {"output_tokens": 4}},
            ]
            result = subprocess.CompletedProcess([], 0, stdout="\n".join(map(json.dumps, events)))
            with patch.object(runner.subprocess, "run", return_value=result):
                turn = runner.run_turn(self.work, "quiz me", "probe-123")
                self.assertEqual(turn["load_evidence"], evidence)
        result.returncode = 1
        with patch.object(runner.subprocess, "run", return_value=result), self.assertRaises(RuntimeError):
            runner.run_turn(self.work, "quiz me", "probe-123")

    def test_weighting_omissions_and_flags(self):
        row = dict.fromkeys(review.WEIGHTS, "NA")
        row.update(id="basic-01", important="yes", critical="no", accuracy="4", intent="2")
        self.assertEqual(sum(review.WEIGHTS.values()), 100)
        self.assertEqual(review.score(row), 81.25)
        for bad in [{"accuracy": "NA"}, {"intent": ""}, {"clarity": "5"}, {"critical": ""}]:
            with self.assertRaises(ValueError):
                review.score({**row, **bad})

    def test_review_sheet_excludes_triggers_and_surfaces_critical_failures(self):
        log = self.work / "sample.jsonl"
        cases = {k: v for k, v in self.cases.items() if v["category"] != "trigger"}
        log.write_text("\n".join(json.dumps({"id": key, "variant": "current", "turns": [{}]})
                                 for key in ["trigger-01", "feedback-01"]), encoding="utf-8")
        out = StringIO()
        with redirect_stdout(out):
            review.worksheet(log, cases)
            with self.assertRaises(FileExistsError):
                review.worksheet(log, cases)
            sheet = log.with_suffix(".csv")
            with sheet.open(encoding="utf-8-sig", newline="") as stream:
                row, = csv.DictReader(stream)
            self.assertEqual(row["id"], "feedback-01")
            row.update(dict.fromkeys(review.WEIGHTS, "4"), important="yes", critical="yes")
            with sheet.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=review.FIELDS)
                writer.writeheader()
                writer.writerow(row)
            review.summarize(sheet, cases)
        self.assertIn("1/180 reviewed", out.getvalue())
        self.assertIn("Critical failure or important case below 80: feedback-01", out.getvalue())


if __name__ == "__main__":
    unittest.main()
