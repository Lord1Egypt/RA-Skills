"""Curriculum, catalog, and exercise bank invariants."""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relpath):
    with open(os.path.join(ROOT, relpath), encoding="utf-8") as handle:
        return handle.read()


class TestCurriculumTree(unittest.TestCase):
    def test_twenty_subskills_four_branches(self):
        text = read("references/curriculum-tree.md")
        branches = re.findall(r"^## Branch \d+:", text, re.MULTILINE)
        self.assertEqual(len(branches), 4)
        headings = re.findall(r"^### (\d+)\. ", text, re.MULTILINE)
        self.assertEqual([int(h) for h in headings], list(range(1, 21)))

    def test_academy_facts_present(self):
        text = read("references/curriculum-tree.md")
        self.assertIn("70 percent", text)
        self.assertIn("does not award", text)
        self.assertIn("QS101", text)
        self.assertIn("N8N103", text)


class TestMisconceptionCatalog(unittest.TestCase):
    def test_six_verified_entries_with_sources(self):
        text = read("references/misconception-catalog.md")
        verified, _, _ = text.partition("## Candidates awaiting verification")
        headings = re.findall(r"^## (\d+)\. ", verified, re.MULTILINE)
        self.assertEqual([int(h) for h in headings], [1, 2, 3, 4, 5, 6])
        entries = re.split(r"^## \d+\. ", verified, flags=re.MULTILINE)[1:]
        self.assertEqual(len(entries), 6)
        for entry in entries:
            self.assertIn("Source:", entry)
            self.assertIn("Break it:", entry)
            self.assertIn("Correction:", entry)

    def test_candidates_section_exists_and_is_not_taught(self):
        text = read("references/misconception-catalog.md")
        self.assertIn("## Candidates awaiting verification", text)
        self.assertIn("NOT entries", text)


class TestExerciseBank(unittest.TestCase):
    def test_twenty_exercises_with_full_shape(self):
        numbers = []
        for branch_file in (
            "exercises/branch-1-foundations.md",
            "exercises/branch-2-core-building.md",
            "exercises/branch-3-production-hardening.md",
            "exercises/branch-4-ai-agents.md",
        ):
            text = read(branch_file)
            headings = re.findall(r"^## (\d+)\. ", text, re.MULTILINE)
            numbers.extend(int(h) for h in headings)
            for marker in (
                "Sample input",
                "Expected output",
                "Common wrong output",
                "Diagnosis:",
            ):
                self.assertIn(marker, text, "%s missing %s" % (branch_file, marker))
            self.assertIn("invented example data", text)
        self.assertEqual(sorted(numbers), list(range(1, 21)))

    def test_references_all_exist(self):
        for name in (
            "references/curriculum-tree.md",
            "references/misconception-catalog.md",
            "references/socratic-method.md",
            "references/anki-fsrs-guide.md",
        ):
            self.assertTrue(os.path.exists(os.path.join(ROOT, name)), name)


if __name__ == "__main__":
    unittest.main()
