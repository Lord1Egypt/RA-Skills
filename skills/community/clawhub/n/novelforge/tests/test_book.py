import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from novelforge_engine.book import run
from novelforge_engine.state import init_project
from test_retcon import _settle_chapter


def _evidence(chapter):
    if chapter == "v01-c01":
        return "A chooses.\n", [{"id": "event.a", "type": "event", "summary": "A chooses."}]
    return "B follows.\n", [{"id": "event.b", "type": "event", "summary": "B follows."}]


class BookPhaseTests(unittest.TestCase):
    def _in_creation(self, root):
        init_project(root)
        self.assertEqual(run(root, "advance")["phase"], "规划")
        run(root, "plan", {"chapters": ["v01-c01", "v02-c01"], "group": 5})
        self.assertEqual(run(root, "advance")["phase"], "创作")
        for chapter in ("v01-c01", "v02-c01"):
            text, facts = _evidence(chapter)
            _settle_chapter(root, chapter, text, facts)

    def _review(self, root, kind, chapter, **extra):
        data = {"kind": kind, "chapter": chapter, "issues": [], "evidence": "checked"}
        data.update(extra)
        return run(root, "review", data)

    def _to_convergence(self, root):
        self._in_creation(root)
        for chapter in ("v01-c01", "v02-c01"):
            for kind in ("group", "volume"):
                self._review(root, kind, chapter)
        self.assertEqual(run(root, "advance")["phase"], "收束")

    def test_full_flow_project_to_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._in_creation(root)
            for chapter in ("v01-c01", "v02-c01"):
                for kind in ("group", "volume"):
                    result = self._review(root, kind, chapter)
                    self.assertIsInstance(result, dict)
                    self.assertEqual(result["phase"], "创作")
            self.assertEqual(run(root, "advance")["phase"], "收束")

            ending = self._review(
                root,
                "ending",
                "v02-c01",
                main_closed=True,
                characters_checked=True,
            )
            self.assertEqual(ending["phase"], "收束")
            self.assertEqual(run(root, "advance")["phase"], "精修")

            for kind in ("structure", "characters", "pacing", "language"):
                result = self._review(root, kind, "v02-c01")
                self.assertEqual(result["phase"], "精修")
            self.assertEqual(run(root, "advance")["phase"], "定稿")

    def test_advance_requires_plan_before_planning_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            self.assertEqual(run(root, "advance")["phase"], "规划")
            with self.assertRaises(ValueError):
                run(root, "advance")

    def test_plan_requires_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            run(root, "advance")
            with self.assertRaises(ValueError):
                run(root, "plan", {"chapters": [], "group": 5})
            with self.assertRaises(ValueError):
                run(root, "plan", {"group": 5})

    def test_cannot_advance_without_group_and_volume_reviews(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._in_creation(root)
            with self.assertRaises(ValueError):
                run(root, "advance")
            # Only one of the two volume ends reviewed.
            self._review(root, "group", "v01-c01")
            self._review(root, "volume", "v01-c01")
            with self.assertRaises(ValueError):
                run(root, "advance")
            self._review(root, "group", "v02-c01")
            with self.assertRaises(ValueError):
                run(root, "advance")
            self._review(root, "volume", "v02-c01")
            self.assertEqual(run(root, "advance")["phase"], "收束")

    def test_review_before_settlement_or_wrong_phase_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            with self.assertRaises(ValueError):
                self._review(root, "group", "v01-c01")
            run(root, "advance")
            with self.assertRaises(ValueError):
                self._review(root, "volume", "v01-c01")

    def test_review_requires_evidence_and_known_chapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._in_creation(root)
            with self.assertRaises(ValueError):
                run(root, "review", {"kind": "group", "chapter": "v01-c01", "issues": []})
            with self.assertRaises(ValueError):
                self._review(root, "group", "v99-c01")

    def test_ending_review_requires_closure_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._to_convergence(root)
            with self.assertRaises(ValueError):
                self._review(root, "ending", "v02-c01")
            with self.assertRaises(ValueError):
                self._review(root, "ending", "v02-c01", main_closed=True)
            with self.assertRaises(ValueError):
                self._review(root, "ending", "v02-c01", characters_checked=True)
            # Ending review must point at the last chapter, not an earlier one.
            with self.assertRaises(ValueError):
                self._review(
                    root,
                    "ending",
                    "v01-c01",
                    main_closed=True,
                    characters_checked=True,
                )
            with self.assertRaises(ValueError):
                run(root, "advance")

    def test_polish_advance_requires_all_four_reviews(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._to_convergence(root)
            self._review(
                root,
                "ending",
                "v02-c01",
                main_closed=True,
                characters_checked=True,
            )
            self.assertEqual(run(root, "advance")["phase"], "精修")
            for kind in ("structure", "characters", "pacing"):
                self._review(root, kind, "v02-c01")
                with self.assertRaises(ValueError):
                    run(root, "advance")
            # A stale chapter target is rejected.
            with self.assertRaises(ValueError):
                self._review(root, "language", "v01-c01")
            self._review(root, "language", "v02-c01")
            self.assertEqual(run(root, "advance")["phase"], "定稿")

    def test_review_rejected_after_final_phase(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._in_creation(root)
            for chapter in ("v01-c01", "v02-c01"):
                for kind in ("group", "volume"):
                    self._review(root, kind, chapter)
            run(root, "advance")
            self._review(
                root,
                "ending",
                "v02-c01",
                main_closed=True,
                characters_checked=True,
            )
            run(root, "advance")
            for kind in ("structure", "characters", "pacing", "language"):
                self._review(root, kind, "v02-c01")
            run(root, "advance")
            with self.assertRaises(ValueError):
                self._review(root, "structure", "v02-c01")

    def test_unknown_action_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            with self.assertRaises(ValueError):
                run(root, "explode")


if __name__ == "__main__":
    unittest.main()
