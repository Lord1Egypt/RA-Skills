import json
import tempfile
import unittest
from pathlib import Path

import sys

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT))

from novelforge_engine.context import build_context
from novelforge_engine.io import read_frontmatter, sha256_file
from novelforge_engine.retcon import (
    RetconError,
    begin_retcon,
    commit_retcon,
    preview_retcon,
    resume_retcon,
    retcon_status,
    rollback_retcon,
    verify_retcon,
    register_retcon,
)
from novelforge_engine.review import apply_review
from novelforge_engine.settlement import apply_settlement
from novelforge_engine.state import init_project, transition_chapter


def _body_path(root, chapter):
    return Path(root) / "chapters" / (chapter + ".md")


def _settle_chapter(root, chapter, text, facts):
    root = Path(root)
    (root / "blueprints" / (chapter + ".md")).write_text(
        "---\nid: {}\nphase: scene\ndependencies: {{}}\n---\n# Scene\n".format(chapter),
        encoding="utf-8",
    )
    transition_chapter(root, chapter, "BLUEPRINT_VALID")
    build_context(root, chapter)
    body = _body_path(root, chapter)
    body.write_text(text, encoding="utf-8")
    transition_chapter(root, chapter, "DRAFTED")
    digest = sha256_file(body)
    for kind in ("text", "engine"):
        apply_review(root, {"chapter": chapter, "kind": kind, "source_hash": digest, "result": "PASS"})
    apply_settlement(root, {"chapter": chapter, "source_hash": digest, "facts": facts})


def _rebuild_gates(root, chapter):
    root = Path(root)
    transition_chapter(root, chapter, "BLUEPRINT_VALID")
    build_context(root, chapter)
    transition_chapter(root, chapter, "DRAFTED")
    digest = sha256_file(_body_path(root, chapter))
    for kind in ("text", "engine"):
        apply_review(root, {"chapter": chapter, "kind": kind, "source_hash": digest, "result": "PASS"})
    return digest


class RetconTests(unittest.TestCase):
    def _two_chapter_project(self, root):
        init_project(root)
        _settle_chapter(
            root,
            "v01-c01",
            "A chooses.\n",
            [
                {"id": "event.a", "type": "event", "summary": "A chooses."},
                {"id": "h1", "type": "hook", "summary": "old hook"},
            ],
        )
        _settle_chapter(
            root,
            "v01-c02",
            "B follows.\n",
            [{"id": "event.b", "type": "event", "summary": "B follows."}],
        )

    def _patch(self, old, new):
        return "<<<< 1-1\n{}\n====\n{}\n>>>>".format(old, new)

    def test_full_retcon_isolated_rebuild_commit_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._two_chapter_project(root)
            patch = self._patch("A chooses.", "A refuses.")
            preview = preview_retcon(root, "v01-c01", patch_text=patch)
            self.assertEqual(preview["affected_chapters"], ["v01-c01", "v01-c02"])
            self.assertTrue(preview["confirm"])
            # Preview never mutates the real project.
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A chooses.\n")

            with self.assertRaises(RetconError):
                begin_retcon(root, "v01-c01", patch_text=patch, confirm="wrong")
            self.assertFalse((root / ".novelforge" / "retcons").exists())

            started = begin_retcon(root, "v01-c01", patch_text=patch, confirm=preview["confirm"])
            rid = started["id"]
            work = Path(started["work_root"])
            # Real project untouched, isolated copy patched and invalidated.
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A chooses.\n")
            self.assertEqual(_body_path(work, "v01-c01").read_text(encoding="utf-8"), "A refuses.\n")
            self.assertTrue((work / "hooks" / "h1.md").is_file())
            for chapter in ("v01-c01", "v01-c02"):
                state = json.loads(
                    (work / ".novelforge" / "state" / "chapters" / (chapter + ".json")).read_text(encoding="utf-8")
                )
                self.assertEqual(state["status"], "PLANNED")

            # Unfinished rebuild cannot be verified or committed.
            with self.assertRaises(RetconError):
                verify_retcon(root, rid)
            with self.assertRaises(RetconError):
                commit_retcon(root, rid)

            _rebuild_gates(work, "v01-c01")
            new_c01 = {
                "chapter": "v01-c01",
                "source_hash": sha256_file(_body_path(work, "v01-c01")),
                "facts": [{"id": "event.a", "type": "event", "summary": "A refuses."}],
            }
            step = resume_retcon(root, rid, settlement=new_c01)
            self.assertEqual(step["completed"], ["v01-c01"])
            self.assertEqual(step["next_chapter"], "v01-c02")
            # Dropped old hook page is removed during isolated rebuild.
            self.assertFalse((work / "hooks" / "h1.md").exists())

            _rebuild_gates(work, "v01-c02")
            new_c02 = {
                "chapter": "v01-c02",
                "source_hash": sha256_file(_body_path(work, "v01-c02")),
                "facts": [{"id": "event.b", "type": "event", "summary": "B follows."}],
            }
            done = resume_retcon(root, rid, settlement=new_c02)
            self.assertEqual(done["status"], "REBUILT")
            self.assertEqual(done["completed"], ["v01-c01", "v01-c02"])
            # Repeating recovery does not re-settle or duplicate facts.
            ledger_before = (work / ".novelforge" / "settlements" / "v01-c01.json").read_bytes()
            again = resume_retcon(root, rid, settlement=new_c01)
            self.assertEqual(again["status"], "REBUILT")
            self.assertEqual(
                (work / ".novelforge" / "settlements" / "v01-c01.json").read_bytes(), ledger_before
            )
            self.assertEqual(len(list((work / "timeline").glob("event.a.md"))), 1)

            verified = verify_retcon(root, rid)
            self.assertEqual(verified["status"], "VERIFIED")
            committed = commit_retcon(root, rid)
            self.assertEqual(committed["status"], "COMMITTED")
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A refuses.\n")
            self.assertFalse((root / "hooks" / "h1.md").exists())
            meta, _ = read_frontmatter(root / "timeline" / "event.a.md")
            self.assertEqual(meta.get("summary"), "A refuses.")
            self.assertEqual(retcon_status(root, rid)["status"], "COMMITTED")

            rolled = rollback_retcon(root, rid)
            self.assertEqual(rolled["status"], "ROLLED_BACK")
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A chooses.\n")
            self.assertTrue((root / "hooks" / "h1.md").is_file())
            meta, _ = read_frontmatter(root / "timeline" / "event.a.md")
            self.assertEqual(meta.get("summary"), "A chooses.")
            # Idempotent repeat rollback leaves the restored project unchanged.
            repeat = rollback_retcon(root, rid)
            self.assertTrue(repeat["idempotent"])
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A chooses.\n")

    def test_old_fact_remaining_blocks_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._two_chapter_project(root)
            patch = self._patch("A chooses.", "A refuses.")
            started = begin_retcon(
                root,
                "v01-c01",
                patch_text=patch,
                confirm=preview_retcon(root, "v01-c01", patch_text=patch)["confirm"],
            )
            rid = started["id"]
            work = Path(started["work_root"])
            _rebuild_gates(work, "v01-c01")
            # Re-settle c01 dropping h1, then tamper to simulate a lingering old fact page.
            resume_retcon(
                root,
                rid,
                settlement={
                    "chapter": "v01-c01",
                    "source_hash": sha256_file(_body_path(work, "v01-c01")),
                    "facts": [{"id": "event.a", "type": "event", "summary": "A refuses."}],
                },
            )
            _rebuild_gates(work, "v01-c02")
            resume_retcon(
                root,
                rid,
                settlement={
                    "chapter": "v01-c02",
                    "source_hash": sha256_file(_body_path(work, "v01-c02")),
                    "facts": [{"id": "event.b", "type": "event", "summary": "B follows."}],
                },
            )
            (work / "hooks" / "h1.md").write_text(
                "---\nid: h1\ntype: hook\n_source_chapter: v01-c01\n_source_body_hash: {}\n---\nold\n".format(
                    sha256_file(Path(root / "chapters" / "v01-c01.md"))
                ),
                encoding="utf-8",
            )
            with self.assertRaises(RetconError):
                verify_retcon(root, rid)
            with self.assertRaises(RetconError):
                commit_retcon(root, rid)
            # Rollback before commit leaves the real project untouched.
            rollback_retcon(root, rid)
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A chooses.\n")

    def _commit_ready_retcon(self, root):
        patch = self._patch("A chooses.", "A refuses.")
        started = begin_retcon(
            root,
            "v01-c01",
            patch_text=patch,
            confirm=preview_retcon(root, "v01-c01", patch_text=patch)["confirm"],
        )
        rid = started["id"]
        work = Path(started["work_root"])
        _rebuild_gates(work, "v01-c01")
        resume_retcon(
            root,
            rid,
            settlement={
                "chapter": "v01-c01",
                "source_hash": sha256_file(_body_path(work, "v01-c01")),
                "facts": [{"id": "event.a", "type": "event", "summary": "A refuses."}],
            },
        )
        _rebuild_gates(work, "v01-c02")
        resume_retcon(
            root,
            rid,
            settlement={
                "chapter": "v01-c02",
                "source_hash": sha256_file(_body_path(work, "v01-c02")),
                "facts": [{"id": "event.b", "type": "event", "summary": "B follows."}],
            },
        )
        verify_retcon(root, rid)
        return rid, work

    def _project_bytes(self, root):
        root = Path(root)
        snapshot = {}
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(root).as_posix()
            if relative == ".novelforge/audit.jsonl":
                continue
            if relative.startswith(".novelforge/retcons/") or relative.startswith(".novelforge/locks/"):
                continue
            snapshot[relative] = path.read_bytes()
        return snapshot

    def test_committed_retcon_rejects_verify_and_resume_but_rolls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._two_chapter_project(root)
            rid, _work = self._commit_ready_retcon(root)
            committed = commit_retcon(root, rid)
            self.assertEqual(committed["status"], "COMMITTED")
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A refuses.\n")

            with self.assertRaises(RetconError):
                verify_retcon(root, rid)
            with self.assertRaises(RetconError):
                resume_retcon(root, rid)
            # Rejected calls must not demote the committed state.
            self.assertEqual(retcon_status(root, rid)["status"], "COMMITTED")

            rolled = rollback_retcon(root, rid)
            self.assertEqual(rolled["status"], "ROLLED_BACK")
            self.assertEqual(_body_path(root, "v01-c01").read_text(encoding="utf-8"), "A chooses.\n")
            self.assertTrue((root / "hooks" / "h1.md").is_file())
            meta, _ = read_frontmatter(root / "timeline" / "event.a.md")
            self.assertEqual(meta.get("summary"), "A chooses.")

    def test_commit_second_write_failure_still_rolls_back_to_original(self):
        from unittest import mock

        import novelforge_engine.retcon as retcon_module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._two_chapter_project(root)
            before = self._project_bytes(root)
            rid, _work = self._commit_ready_retcon(root)
            real_write = retcon_module.write_bytes_atomic
            calls = {"count": 0}

            def flaky_write(path, data):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError("simulated write failure")
                return real_write(path, data)

            with mock.patch.object(retcon_module, "write_bytes_atomic", side_effect=flaky_write):
                with self.assertRaises((RetconError, OSError)):
                    commit_retcon(root, rid)
            self.assertGreaterEqual(calls["count"], 2)

            rolled = rollback_retcon(root, rid)
            self.assertEqual(rolled["status"], "ROLLED_BACK")
            self.assertEqual(self._project_bytes(root), before)

    def test_missing_history_baseline_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _body_path(root, "v01-c01").write_text("draft\n", encoding="utf-8")
            with self.assertRaises(RetconError):
                preview_retcon(root, "v01-c01", new_text="new\n")

    def test_register_retcon_sets_args_func(self):
        import argparse

        parser = argparse.ArgumentParser()
        sub = parser.add_subparsers(dest="command")
        register_retcon(sub)
        args = parser.parse_args(["retcon", "preview", "/tmp/p", "v01-c01", "--text", "new"])
        self.assertEqual(args.retcon_command, "preview")
        self.assertTrue(callable(args.func))
        start = parser.parse_args(
            ["retcon", "start", "/tmp/p", "v01-c01", "--text", "new", "--confirm", "abc"]
        )
        self.assertTrue(callable(start.func))
        resume = parser.parse_args(["retcon", "resume", "/tmp/p", "retcon-x"])
        self.assertTrue(callable(resume.func))

    def test_retcon_uses_natural_and_book_chapter_ordering_and_cleans_up_failed_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _settle_chapter(root, "v01-c9", "nine.\n", [])
            _settle_chapter(root, "v01-c10", "ten.\n", [])
            preview = preview_retcon(root, "v01-c9", new_text="NINE.\n")
            self.assertEqual(preview["affected_chapters"], ["v01-c9", "v01-c10"])

            bad_patch = "<<<< 1-1\nWRONG\n====\nNEW\n>>>>"
            bad_preview = preview_retcon(root, "v01-c9", patch_text=bad_patch)
            with self.assertRaises(RetconError):
                begin_retcon(root, "v01-c9", patch_text=bad_patch, confirm=bad_preview["confirm"])
            retcons_dir = root / ".novelforge" / "retcons"
            self.assertEqual(list(retcons_dir.iterdir()) if retcons_dir.exists() else [], [])

            # book.json custom order overrides natural order
            (root / ".novelforge" / "state" / "book.json").write_text(
                json.dumps({"phase": "创作", "chapters": ["v01-c10", "v01-c9"], "group": 5, "reviews": {}, "events": []}),
                encoding="utf-8",
            )
            custom_preview = preview_retcon(root, "v01-c10", new_text="TEN.\n")
            self.assertEqual(custom_preview["affected_chapters"], ["v01-c10", "v01-c9"])

    def test_retcon_clears_old_markdown_proposals_in_work_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _settle_chapter(root, "v01-c01", "old text.\n", [{"id": "h1", "type": "hook", "summary": "old"}])
            (root / "reviews").mkdir(exist_ok=True)
            (root / "settlements").mkdir(exist_ok=True)
            for rel in ("reviews/v01-c01-text.md", "reviews/v01-c01-engine.md", "settlements/v01-c01.md"):
                (root / rel).write_text("---\nresult: PASS\nfacts: []\n---\n", encoding="utf-8")
            prev = preview_retcon(root, "v01-c01", new_text="new text.\n")
            started = begin_retcon(root, "v01-c01", new_text="new text.\n", confirm=prev["confirm"])
            work = Path(started["work_root"])
            for rel in ("reviews/v01-c01-text.md", "reviews/v01-c01-engine.md", "settlements/v01-c01.md"):
                self.assertFalse((work / rel).exists(), f"stale proposal remained in work: {rel}")
                self.assertTrue((root / rel).exists(), f"real project proposal was deleted: {rel}")


if __name__ == "__main__":
    unittest.main()
