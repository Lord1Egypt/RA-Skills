import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import arc_examine  # noqa: E402

PASS_CASE = ROOT / "examples" / "pass-case.json"
REFUSAL_CASE = ROOT / "examples" / "refusal-case.json"


def run_checker(bundle_path: Path) -> tuple[int, dict]:
    """Call the checker in-process, capturing its exit code and JSON.

    In-process calls keep the tests free of subprocess execution while
    asserting the same contract the command line exposes: the return
    code is the process exit code, and stdout carries the JSON
    result.
    """
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = arc_examine.main([str(bundle_path), "--format", "json"])
    return code, json.loads(stdout.getvalue())


class ArcExamineTests(unittest.TestCase):
    def test_pass_case_is_sufficient(self):
        code, result = run_checker(PASS_CASE)
        self.assertEqual(code, 0)
        self.assertEqual(result["verdict"], "sufficient_for_examination")
        self.assertTrue(all(check["verdict"] == "pass" for check in result["checks"]))

    def test_refusal_case_names_missing_witnesses(self):
        code, result = run_checker(REFUSAL_CASE)
        self.assertEqual(code, 2)
        self.assertEqual(result["verdict"], "refused")
        self.assertTrue(all(check["verdict"] == "refused" for check in result["checks"]))
        self.assertTrue(all(check["missing_witnesses"] for check in result["checks"]))

    def test_hash_mismatch_refuses(self):
        bundle = json.loads(PASS_CASE.read_text(encoding="utf-8"))
        bundle = copy.deepcopy(bundle)
        bundle["evidence"][0]["sha256"] = "0" * 64
        with tempfile.TemporaryDirectory(dir=ROOT / "examples") as tmp:
            path = Path(tmp) / "case.json"
            # Keep the evidence path resolvable by copying the bundle beside the example evidence tree shape.
            (Path(tmp) / "evidence").mkdir()
            (Path(tmp) / "evidence" / "pass-ledger.txt").write_bytes((ROOT / "examples" / "evidence" / "pass-ledger.txt").read_bytes())
            path.write_text(json.dumps(bundle), encoding="utf-8")
            code, result = run_checker(path)
        self.assertEqual(code, 2)
        evidence_check = result["checks"][0]
        self.assertEqual(evidence_check["verdict"], "refused")
        self.assertTrue(any("does not match" in finding for finding in evidence_check["findings"]))

    def test_path_escape_refuses(self):
        bundle = json.loads(PASS_CASE.read_text(encoding="utf-8"))
        bundle = copy.deepcopy(bundle)
        bundle["evidence"][0]["path"] = "../outside.txt"
        bundle["evidence"][0].pop("sha256", None)
        with tempfile.TemporaryDirectory(dir=ROOT / "examples") as tmp:
            path = Path(tmp) / "case.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            code, result = run_checker(path)
        self.assertEqual(code, 2)
        self.assertTrue(any("escapes" in finding for finding in result["checks"][0]["findings"]))

    def test_malformed_json_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = arc_examine.main([str(path)])
        self.assertEqual(code, 1)
        self.assertIn("cannot read bundle", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
