#!/usr/bin/env python3
"""Tests for dupe-clean. Every expected value is hand-computed from the
sample folder or from small synthetic folders built inside the tests.

Sample construction (so the similarities are hand-computable): the
agreement files are numbered word tokens. v1 is w001-w060 (56 shingles).
v2 is w001-w050 plus x001-x010 (56 shingles, 46 shared with v1, so
Jaccard 46/66 = 0.697). final is w001-w055 plus y001-y005 (56 shingles,
51 shared with v1, so 51/61 = 0.836). The docx is w001-w058 plus z001-z002
(56 shingles, 51 shared with final, so 0.836). The proposals are p001-p055
(51 shingles) and p001-p045 plus q001-q010 (51 shingles, 41 shared, so
41/61 = 0.672). The NDA is n001-n060, sharing nothing with anything.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import dupe_clean as dc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "dupe_clean.py")
SAMPLES = os.path.join(ROOT, "samples", "documents")

# Canonical modification times for the shipped samples (2026, 10:00).
# Keeper selection is newest-by-mtime, and copies/ZIP extraction reset
# mtimes, so every test that scans the samples re-applies these stamps
# on a temp copy instead of trusting the shipped times.
SAMPLE_MTIMES = {
    "nda.txt": (10, 15),
    "service-agreement-v1.txt": (10, 20),
    "proposal-draft.md": (10, 25),
    "service-agreement-v2.txt": (10, 27),
    "invoice-1042-copy.txt": (11, 1),
    "contract-docx.docx": (11, 2),
    "invoice-1042.txt": (11, 3),
    "service-agreement-final.txt": (11, 5),
    "proposal-final.md": (11, 6),
    "notes-short.txt": (11, 10),
    "photo.jpg": (11, 12),
    "report.pdf": (11, 12),
}


def prepare_samples(dest):
    """Copy the shipped samples and stamp the canonical mtimes."""
    shutil.copytree(SAMPLES, dest)
    for name, (month, day) in SAMPLE_MTIMES.items():
        path = os.path.join(dest, name)
        if os.path.exists(path):
            stamp = datetime(2026, month, day, 10, 0).timestamp()
            os.utime(path, (stamp, stamp))
    return dest


def run_cli(folder, extra=None, as_json=True):
    cmd = [sys.executable, SCRIPT, folder]
    if as_json:
        cmd.append("--json")
    if extra:
        cmd.extend(extra)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError("CLI failed: %s" % proc.stderr)
    if as_json:
        return json.loads(proc.stdout)
    return proc.stdout


def words(prefix, start, end):
    return ["%s%03d" % (prefix, i) for i in range(start, end + 1)]


def write_doc(tmp, name, tokens, mtime=None):
    path = os.path.join(tmp, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(" ".join(tokens) + "\n")
    if mtime is not None:
        stamp = datetime(2026, 11, mtime, 10, 0).timestamp()
        os.utime(path, (stamp, stamp))
    return path


class TestSampleFolder(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        samples = prepare_samples(os.path.join(self._tmp.name, "documents"))
        self.result = run_cli(samples)

    def test_counts(self):
        self.assertEqual(self.result["scanned"], 10)
        self.assertEqual(self.result["ignored"], 2)
        self.assertEqual(len(self.result["too_short"]), 1)
        self.assertIn("notes-short.txt", self.result["too_short"][0])
        self.assertEqual(self.result["unreadable"], [])

    def test_exact_group(self):
        exact = self.result["exact_groups"]
        self.assertEqual(len(exact), 1)
        group = exact[0]
        self.assertEqual(group["kind"], "exact")
        self.assertTrue(group["keeper"].endswith("invoice-1042.txt"))
        self.assertEqual(group["keep_reason"], "newest")
        self.assertEqual(group["reclaimable_bytes"], 365)
        members = {os.path.basename(m["path"]): m for m in group["members"]}
        self.assertEqual(members["invoice-1042.txt"]["similarity_to_keeper"], 1.0)
        self.assertEqual(members["invoice-1042-copy.txt"]["similarity_to_keeper"], 1.0)

    def test_near_groups(self):
        near = self.result["near_groups"]
        self.assertEqual(len(near), 2)
        keepers = sorted(os.path.basename(g["keeper"]) for g in near)
        self.assertEqual(keepers, ["proposal-final.md", "service-agreement-final.txt"])
        by_keeper = {os.path.basename(g["keeper"]): g for g in near}

        agreement = by_keeper["service-agreement-final.txt"]
        self.assertEqual(agreement["keep_reason"], "newest")
        members = {os.path.basename(m["path"]): m for m in agreement["members"]}
        self.assertEqual(
            sorted(members),
            ["contract-docx.docx", "service-agreement-final.txt",
             "service-agreement-v1.txt", "service-agreement-v2.txt"],
        )
        # v1 vs final: 51 shared of 61 -> 0.836
        self.assertEqual(members["service-agreement-v1.txt"]["similarity_to_keeper"], 0.836)
        # v2 vs final: 46 shared of 66 -> 0.697
        self.assertEqual(members["service-agreement-v2.txt"]["similarity_to_keeper"], 0.697)
        # docx vs final: 51 shared of 61 -> 0.836
        self.assertEqual(members["contract-docx.docx"]["similarity_to_keeper"], 0.836)
        # Reclaimable: v1 300 + v2 300 + docx 1063
        self.assertEqual(agreement["reclaimable_bytes"], 1663)

        proposal = by_keeper["proposal-final.md"]
        members = {os.path.basename(m["path"]): m for m in proposal["members"]}
        # draft vs final: 41 shared of 61 -> 0.672
        self.assertEqual(members["proposal-draft.md"]["similarity_to_keeper"], 0.672)
        self.assertEqual(proposal["reclaimable_bytes"], 275)

    def test_total_reclaimable(self):
        # 365 exact + 1663 agreement + 275 proposal
        self.assertEqual(self.result["total_reclaimable_bytes"], 2303)

    def test_nda_is_singleton(self):
        grouped = set()
        for group in self.result["exact_groups"] + self.result["near_groups"]:
            for member in group["members"]:
                grouped.add(member["path"])
        self.assertFalse(any(p.endswith("nda.txt") for p in grouped))


class TestFixtures(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            self.fixtures = json.load(handle)

    def test_shingles(self):
        for case in self.fixtures["shingle_cases"]:
            words_list = case["text"].split()
            got = dc._shingles(words_list, size=case["size"])
            self.assertEqual(len(got), case["expected_count"])

    def test_jaccard(self):
        for case in self.fixtures["jaccard_cases"]:
            left = dc._shingles(case["a"])
            right = dc._shingles(case["b"])
            self.assertEqual(dc._jaccard(left, right), case["expected"])


class TestThreshold(unittest.TestCase):
    def test_pair_groups_at_05_not_at_06(self):
        # doc1 w001-w060 (56 shingles); doc2 w001-w045 + x001-x015
        # (56 shingles, 41 shared, union 71) -> 41/71 = 0.577
        with tempfile.TemporaryDirectory() as tmp:
            write_doc(tmp, "doc1.txt", words("w", 1, 60))
            write_doc(tmp, "doc2.txt", words("w", 1, 45) + words("x", 1, 15))
            low = run_cli(tmp, extra=["--threshold", "0.5"])
            self.assertEqual(len(low["near_groups"]), 1)
            high = run_cli(tmp, extra=["--threshold", "0.6"])
            self.assertEqual(len(high["near_groups"]), 0)
            default = run_cli(tmp)
            self.assertEqual(len(default["near_groups"]), 0)

    def test_invalid_threshold_rejected(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, SAMPLES, "--threshold", "1.5"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)


class TestKeeperRules(unittest.TestCase):
    def test_longest_wins_on_same_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Same mtime. file2 is longer (70 words vs 60) and still
            # similar: 46 shared of 76 -> 0.605, above threshold.
            write_doc(tmp, "a.txt",
                      words("w", 1, 60), mtime=5)
            write_doc(tmp, "b.txt",
                      words("w", 1, 50) + words("x", 1, 10)
                      + ["extra"] * 10, mtime=5)
            result = run_cli(tmp)
            self.assertEqual(len(result["near_groups"]), 1)
            group = result["near_groups"][0]
            self.assertTrue(group["keeper"].endswith("b.txt"))
            self.assertEqual(group["keep_reason"], "longest")

    def test_shortest_path_wins_on_full_tie(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Same mtime, same word count, same length, but different
            # content (y-suffix vs z-suffix), so they are near-duplicates
            # and not an exact group. Shared shingles: 51 of 61 -> 0.836.
            write_doc(tmp, "a.txt",
                      words("w", 1, 55) + words("y", 1, 5), mtime=5)
            write_doc(tmp, "longer-name.txt",
                      words("w", 1, 55) + words("z", 1, 5), mtime=5)
            result = run_cli(tmp)
            self.assertEqual(len(result["near_groups"]), 1)
            group = result["near_groups"][0]
            self.assertTrue(group["keeper"].endswith("a.txt"))
            self.assertEqual(group["keep_reason"], "shortest path")


class TestQuarantineRestore(unittest.TestCase):
    def test_quarantine_then_restore_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "docs")
            prepare_samples(src)
            qdir = os.path.join(tmp, "quarantine")
            out = run_cli(src, extra=["--quarantine", qdir])
            # Non-keepers: v1, v2, docx, invoice-copy, proposal-draft = 5.
            self.assertEqual(out["quarantined"], 5)
            receipt_path = out["receipt"]
            with open(receipt_path, encoding="utf-8") as handle:
                receipt = json.load(handle)
            self.assertEqual(len(receipt["moved"]), 5)
            moved_names = sorted(
                os.path.basename(m["original"]) for m in receipt["moved"]
            )
            self.assertEqual(moved_names, [
                "contract-docx.docx", "invoice-1042-copy.txt",
                "proposal-draft.md", "service-agreement-v1.txt",
                "service-agreement-v2.txt",
            ])
            # Keepers must still be in place.
            self.assertTrue(os.path.exists(
                os.path.join(src, "service-agreement-final.txt")))
            self.assertTrue(os.path.exists(
                os.path.join(src, "invoice-1042.txt")))
            self.assertTrue(os.path.exists(
                os.path.join(src, "proposal-final.md")))
            # Non-keepers must be gone from the source folder.
            self.assertFalse(os.path.exists(
                os.path.join(src, "service-agreement-v1.txt")))
            # Restore puts everything back.
            proc = subprocess.run(
                [sys.executable, SCRIPT, "--restore", receipt_path],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertIn("restored 5 file(s)", proc.stdout)
            self.assertTrue(os.path.exists(
                os.path.join(src, "service-agreement-v1.txt")))
            self.assertFalse(os.path.exists(receipt_path))

    def test_quarantine_inside_scanned_folder_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "docs")
            prepare_samples(src)
            proc = subprocess.run(
                [sys.executable, SCRIPT, src, "--quarantine",
                 os.path.join(src, "q")],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("inside the scanned folder", proc.stderr)

    def test_restore_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "docs")
            prepare_samples(src)
            qdir = os.path.join(tmp, "quarantine")
            out = run_cli(src, extra=["--quarantine", qdir])
            # Recreate one original file, then restore must refuse.
            open(os.path.join(src, "service-agreement-v1.txt"), "w").write("new\n")
            proc = subprocess.run(
                [sys.executable, SCRIPT, "--restore", out["receipt"]],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("refusing to overwrite", proc.stderr)

    def test_restore_and_quarantine_together_refused(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, SAMPLES, "--quarantine", "/tmp/q",
             "--restore", "/tmp/r.json"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)


class TestChainingAndCollision(unittest.TestCase):
    def test_chain_groups_through_middle_file(self):
        # A~B 0.697, B~C 0.723, but A~C only 0.577 (below threshold).
        # Union-find still puts all three in one group through B.
        with tempfile.TemporaryDirectory() as tmp:
            write_doc(tmp, "a.txt", words("w", 1, 60))
            write_doc(tmp, "b.txt",
                      words("w", 1, 50) + words("x", 1, 10))
            write_doc(tmp, "c.txt",
                      words("w", 1, 45) + words("x", 1, 10) + words("r", 1, 5))
            result = run_cli(tmp)
            self.assertEqual(len(result["near_groups"]), 1)
            members = sorted(
                os.path.basename(m["path"])
                for m in result["near_groups"][0]["members"]
            )
            self.assertEqual(members, ["a.txt", "b.txt", "c.txt"])

    def test_quarantine_name_collision_gets_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "docs")
            os.makedirs(src)
            write_doc(src, "keeper.txt", words("w", 1, 60), mtime=9)
            write_doc(src, os.path.join("sub1", "dup.txt"),
                      words("w", 1, 55) + words("y", 1, 5), mtime=5)
            write_doc(src, os.path.join("sub2", "dup.txt"),
                      words("w", 1, 55) + words("z", 1, 5), mtime=5)
            qdir = os.path.join(tmp, "q")
            out = run_cli(src, extra=["--quarantine", qdir])
            self.assertEqual(out["quarantined"], 2)
            quarantined = sorted(os.listdir(qdir))
            self.assertIn("dup.txt", quarantined)
            self.assertIn("dup-1.txt", quarantined)
            self.assertIn("receipt.json", quarantined)

    def test_custom_exclude_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_doc(tmp, "top.txt", words("w", 1, 60))
            write_doc(tmp, os.path.join("skipme", "dup.txt"),
                      words("w", 1, 60))
            without = run_cli(tmp)
            self.assertEqual(len(without["exact_groups"]), 1)
            with_flag = run_cli(tmp, extra=["--exclude", "skipme"])
            self.assertEqual(with_flag["scanned"], 1)
            self.assertEqual(with_flag["exact_groups"], [])


class TestDocxAndSkips(unittest.TestCase):
    def test_docx_text_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "docs")
            shutil.copytree(SAMPLES, src)
            result = run_cli(src)
            grouped = set()
            for group in result["near_groups"]:
                for member in group["members"]:
                    grouped.add(os.path.basename(member["path"]))
            self.assertIn("contract-docx.docx", grouped)

    def test_unreadable_docx_listed_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_doc(tmp, "good.txt", words("w", 1, 60))
            bad = os.path.join(tmp, "bad.docx")
            with open(bad, "wb") as handle:
                handle.write(b"this is not a zip file")
            result = run_cli(tmp)
            self.assertEqual(len(result["unreadable"]), 1)
            self.assertTrue(result["unreadable"][0].endswith("bad.docx"))

    def test_excluded_folders_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_doc(tmp, "top.txt", words("w", 1, 60))
            write_doc(tmp, os.path.join("node_modules", "dup.txt"),
                      words("w", 1, 60))
            result = run_cli(tmp)
            # The excluded folder is pruned, so only top.txt is scanned
            # and no group forms (the identical copy is never seen).
            self.assertEqual(result["scanned"], 1)
            self.assertEqual(result["exact_groups"], [])
            self.assertEqual(result["near_groups"], [])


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

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "docs")
            shutil.copytree(SAMPLES, src)
            out = run_cli(src, as_json=False)
            self.assertIn("# Duplicate document report", out)
            self.assertIn("service-agreement-final.txt", out)
            # No new files inside the source folder.
            self.assertEqual(sorted(os.listdir(src)), sorted(os.listdir(SAMPLES)))

    def test_missing_folder_exits_2(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "/tmp/does-not-exist-xyz"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)

    def test_version_flag(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "--version"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn(dc.VERSION, proc.stdout)

    def test_report_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "report.md")
            proc = subprocess.run(
                [sys.executable, SCRIPT, SAMPLES, "--out", out_path],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0)
            with open(out_path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("# Duplicate document report", text)
            self.assertIn("Near duplicates", text)


if __name__ == "__main__":
    unittest.main()
