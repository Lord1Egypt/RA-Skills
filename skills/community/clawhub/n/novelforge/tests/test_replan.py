import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import sys
SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from novelforge_engine.blueprint import diff_blueprints, validate_blueprint_document
from novelforge_engine.context import build_context
from novelforge_engine.io import read_frontmatter, sha256_file
from novelforge_engine.pipeline import advance_pipeline
from novelforge_engine.replan import ReplanError, run
from novelforge_engine.state import init_project, read_chapter_state, transition_chapter


def _blueprint(chapter, phase="scene", dependencies=None, extra=None):
    doc = {
        "id": chapter,
        "phase": phase,
        "dependencies": dependencies or {"entities": [], "hooks": [], "relations": [], "events": []},
    }
    if extra:
        doc.update(extra)
    return doc


def _write(path, value):
    if path.suffix == ".md":
        from novelforge_engine.io import write_frontmatter_atomic

        meta = value[0] if isinstance(value, tuple) else value
        body = value[1] if isinstance(value, tuple) else ""
        write_frontmatter_atomic(path, meta, body)
    else:
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def _lock_chapter(root, chapter, blueprint):
    _write(root / "blueprints" / (chapter + ".json"), blueprint)
    transition_chapter(root, chapter, "BLUEPRINT_VALID")
    return build_context(root, chapter)


def _settle_chapter(root, chapter, blueprint):
    _write(root / "blueprints" / (chapter + ".json"), blueprint)
    body = root / "chapters" / (chapter + ".md")
    body.write_text("A short chapter body with enough words.\n", encoding="utf-8")
    body_hash = hashlib.sha256(body.read_bytes()).hexdigest()
    (root / ".novelforge" / "reviews" / (chapter + "-text.json")).write_text(
        json.dumps({"chapter": chapter, "kind": "text", "source_hash": body_hash, "result": "PASS", "checks": []}),
        encoding="utf-8",
    )
    (root / ".novelforge" / "reviews" / (chapter + "-engine.json")).write_text(
        json.dumps({"chapter": chapter, "kind": "engine", "source_hash": body_hash, "result": "PASS", "checks": []}),
        encoding="utf-8",
    )
    (root / ".novelforge" / "settlements" / (chapter + ".json")).write_text(
        json.dumps({"schema": 1, "chapter": chapter, "source_hash": body_hash, "facts": []}),
        encoding="utf-8",
    )
    result = advance_pipeline(root, chapter)
    assert result["state"] == "DELIVERABLE", result


class BlueprintDiffTests(unittest.TestCase):
    def test_diff_reports_fields_dependencies_and_scenes(self):
        old = _blueprint("v01-c01", dependencies={"entities": ["a"], "hooks": [], "relations": [], "events": []})
        new = _blueprint(
            "v01-c01",
            phase="choice",
            dependencies={"entities": ["b"], "hooks": [], "relations": [], "events": ["e"]},
            extra={"scenes": [{"id": "s1"}]},
        )
        diff = diff_blueprints(old, new)
        self.assertTrue(diff["changed"])
        self.assertIn("phase", diff["changed_fields"])
        self.assertEqual(diff["dependencies"]["added"], {"entities": ["b"], "events": ["e"]})
        self.assertEqual(diff["dependencies"]["removed"], {"entities": ["a"]})
        self.assertEqual(diff["scenes"]["added"], ["s1"])

    def test_diff_identical_is_empty(self):
        doc = _blueprint("v01-c01")
        self.assertFalse(diff_blueprints(doc, dict(doc))["changed"])


class ReplanPreviewConfirmTests(unittest.TestCase):
    def test_preview_lists_diff_and_impact_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            original = _blueprint("v01-c01")
            _lock_chapter(root, "v01-c01", original)
            before_blueprint = (root / "blueprints" / "v01-c01.json").read_bytes()
            before_state = (root / ".novelforge" / "state" / "chapters" / "v01-c01.json").read_bytes()
            proposed = _blueprint("v01-c01", phase="choice")

            result = run(root, "preview", {"chapter": "v01-c01", "blueprint": proposed})
            self.assertEqual(result["status"], "OK")
            self.assertFalse(result["requires_rewrite"])
            self.assertEqual(result["diff"]["changed_fields"]["phase"], {"before": "scene", "after": "choice"})
            self.assertEqual(result["impact"]["blueprints"], ["v01-c01"])
            self.assertEqual(result["impact"]["contexts"], ["v01-c01"])
            self.assertEqual(result["impact"]["rewrite"], [])
            self.assertTrue(result["preview_hash"])
            self.assertEqual((root / "blueprints" / "v01-c01.json").read_bytes(), before_blueprint)
            self.assertEqual((root / ".novelforge" / "state" / "chapters" / "v01-c01.json").read_bytes(), before_state)

    def test_confirm_applies_and_selectively_invalidates_only_affected_chapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _lock_chapter(root, "v01-c01", _blueprint("v01-c01"))
            _lock_chapter(root, "v01-c02", _blueprint("v01-c02"))
            b_ctx_before = (root / ".novelforge" / "context" / "v01-c02.json").read_bytes()
            b_state_before = (root / ".novelforge" / "state" / "chapters" / "v01-c02.json").read_bytes()

            proposed = _blueprint("v01-c01", phase="choice")
            preview = run(root, "preview", {"chapter": "v01-c01", "blueprint": proposed})
            result = run(root, "confirm", {"chapter": "v01-c01", "blueprint": proposed, "preview_hash": preview["preview_hash"]})
            self.assertEqual(result["status"], "APPLIED")
            self.assertEqual(result["invalidated"]["blueprints"], ["v01-c01"])
            self.assertEqual(result["invalidated"]["contexts"], ["v01-c01"])
            self.assertEqual(result["invalidated"]["chapters"], ["v01-c01"])

            written = json.loads((root / "blueprints" / "v01-c01.json").read_text(encoding="utf-8"))
            self.assertEqual(written["phase"], "choice")
            self.assertEqual(read_chapter_state(root, "v01-c01")["status"], "PLANNED")
            stale_ctx = json.loads((root / ".novelforge" / "context" / "v01-c01.json").read_text(encoding="utf-8"))
            self.assertEqual(stale_ctx["status"], "STALE")

            # Unaffected chapter keeps its state and context byte-for-byte.
            self.assertEqual(read_chapter_state(root, "v01-c02")["status"], "CONTEXT_LOCKED")
            self.assertEqual((root / ".novelforge" / "context" / "v01-c02.json").read_bytes(), b_ctx_before)
            self.assertEqual((root / ".novelforge" / "state" / "chapters" / "v01-c02.json").read_bytes(), b_state_before)

    def test_confirm_rejects_stale_preview_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _lock_chapter(root, "v01-c01", _blueprint("v01-c01"))
            before = (root / "blueprints" / "v01-c01.json").read_bytes()
            proposed = _blueprint("v01-c01", phase="choice")
            result = run(root, "confirm", {"chapter": "v01-c01", "blueprint": proposed, "preview_hash": "0" * 64})
            self.assertEqual(result["status"], "PREVIEW_MISMATCH")
            self.assertEqual((root / "blueprints" / "v01-c01.json").read_bytes(), before)
            self.assertEqual(read_chapter_state(root, "v01-c01")["status"], "CONTEXT_LOCKED")

    def test_confirm_without_changes_is_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            doc = _blueprint("v01-c01")
            _lock_chapter(root, "v01-c01", doc)
            preview = run(root, "preview", {"chapter": "v01-c01", "blueprint": doc})
            self.assertEqual(preview["status"], "NO_CHANGES")
            result = run(root, "confirm", {"chapter": "v01-c01", "blueprint": doc})
            self.assertEqual(result["status"], "NO_CHANGES")
            self.assertEqual(read_chapter_state(root, "v01-c01")["status"], "CONTEXT_LOCKED")

    def test_settled_chapter_outline_change_routes_to_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _settle_chapter(root, "v01-c01", _blueprint("v01-c01"))
            before_blueprint = (root / "blueprints" / "v01-c01.json").read_bytes()
            before_state = (root / ".novelforge" / "state" / "chapters" / "v01-c01.json").read_bytes()
            before_settlement = (root / ".novelforge" / "settlements" / "v01-c01.json").read_bytes()
            proposed = _blueprint("v01-c01", phase="choice")

            preview = run(root, "preview", {"chapter": "v01-c01", "blueprint": proposed})
            self.assertEqual(preview["status"], "REQUIRES_REWRITE")
            self.assertTrue(preview["requires_rewrite"])
            self.assertEqual(preview["impact"]["rewrite"], ["v01-c01"])
            self.assertEqual(preview["impact"]["blueprints"], [])

            result = run(root, "confirm", {"chapter": "v01-c01", "blueprint": proposed})
            self.assertEqual(result["status"], "REQUIRES_REWRITE")
            self.assertEqual((root / "blueprints" / "v01-c01.json").read_bytes(), before_blueprint)
            self.assertEqual((root / ".novelforge" / "state" / "chapters" / "v01-c01.json").read_bytes(), before_state)
            self.assertEqual((root / ".novelforge" / "settlements" / "v01-c01.json").read_bytes(), before_settlement)

    def test_batch_preview_and_confirm_handles_multiple_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _lock_chapter(root, "v01-c01", _blueprint("v01-c01"))
            _lock_chapter(root, "v01-c02", _blueprint("v01-c02"))
            changes = {
                "v01-c01": _blueprint("v01-c01", phase="choice"),
                "v01-c02": _blueprint("v01-c02", phase="reveal"),
            }
            preview = run(root, "preview", {"chapters": changes})
            self.assertEqual(preview["status"], "OK")
            self.assertEqual(preview["impact"]["blueprints"], ["v01-c01", "v01-c02"])
            result = run(root, "confirm", {"chapters": changes, "preview_hash": preview["preview_hash"]})
            self.assertEqual(result["status"], "APPLIED")
            self.assertEqual(result["invalidated"]["chapters"], ["v01-c01", "v01-c02"])
            self.assertEqual(read_chapter_state(root, "v01-c01")["status"], "PLANNED")
            self.assertEqual(read_chapter_state(root, "v01-c02")["status"], "PLANNED")

    def test_markdown_blueprint_body_is_preserved_on_confirm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            doc = _blueprint("v01-c01")
            bp_path = root / "blueprints" / "v01-c01.md"
            from novelforge_engine.io import write_frontmatter_atomic

            write_frontmatter_atomic(bp_path, doc, "Original planning notes.\n")
            transition_chapter(root, "v01-c01", "BLUEPRINT_VALID")
            build_context(root, "v01-c01")
            proposed = _blueprint("v01-c01", phase="choice")
            result = run(root, "confirm", {"chapter": "v01-c01", "blueprint": proposed})
            self.assertEqual(result["status"], "APPLIED")
            meta, body = read_frontmatter(bp_path)
            self.assertEqual(meta["phase"], "choice")
            self.assertIn("Original planning notes.", body)
            stale_ctx = json.loads((root / ".novelforge" / "context" / "v01-c01.json").read_text(encoding="utf-8"))
            self.assertEqual(stale_ctx["status"], "STALE")

    def test_unknown_action_and_invalid_data_raise(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            with self.assertRaises(ReplanError):
                run(root, "delete", {"chapter": "v01-c01", "blueprint": _blueprint("v01-c01")})
            with self.assertRaises(ReplanError):
                run(root, "preview", {"chapter": "../escape", "blueprint": _blueprint("v01-c01")})
            with self.assertRaises(ReplanError):
                run(root, "preview", {"chapter": "v01-c01", "blueprint": {"id": "wrong", "phase": "scene", "dependencies": {}}})
            bad = _blueprint("v01-c01")
            bad["dependencies"]["unknown"] = []
            with self.assertRaises(ReplanError):
                run(root, "preview", {"chapter": "v01-c01", "blueprint": bad})


class CharacterArcContextTests(unittest.TestCase):
    def _char(self, root, meta):
        from novelforge_engine.io import write_frontmatter_atomic

        path = root / "characters" / (meta["id"] + ".md")
        write_frontmatter_atomic(path, meta, "# Character\n")
        return path

    def _character(self, **overrides):
        meta = {
            "id": "char.lead",
            "type": "character",
            "name": "Lead",
            "goal": "Find the truth",
            "arc_plan": {
                "goal": "Find the truth",
                "turning_point": "Choose honesty over safety",
                "cost": "Lose the mentor",
                "ending": "Trusted witness",
                "chapters": ["v01-c01", "v01-c02", "v01-c03"],
            },
            "arc_actual": {
                "goal": "Find the truth",
                "turning_point": "",
                "cost": "",
                "ending": "",
            },
            "personality": {
                "core_temperament": "Guarded",
                "current_flaw": "Distrust",
                "arc_direction": "distrust→trust",
                "resistance": 0.5,
                "pressure_log": [],
            },
        }
        meta.update(overrides)
        return meta

    def _project_with_char(self, root, character):
        init_project(root)
        self._char(root, character)
        blueprint = _blueprint("v01-c01", dependencies={"entities": [character["id"]], "hooks": [], "relations": [], "events": []})
        (root / "blueprints" / "v01-c01.json").write_text(json.dumps(blueprint), encoding="utf-8")
        transition_chapter(root, "v01-c01", "BLUEPRINT_VALID")
        return build_context(root, "v01-c01")

    def test_context_carries_plan_actual_and_deviation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            character = self._character()
            character["personality"]["pressure_log"] = [
                {"chapter": "v01-c01", "event": "Betrayed", "weight": 0.45, "toward": "trust→distrust"},
                {"chapter": "v01-c02", "event": "Doubted", "weight": 0.05, "toward": "trust→distrust"},
                {"chapter": "v01-c02", "event": "Held back", "weight": 0.3, "toward": "unrelated"},
                {"chapter": "v01-c04", "event": "Observed", "weight": 0.0, "toward": "unrelated"},
            ]
            ticket = self._project_with_char(root, character)
            review = ticket["character_arcs"]["char.lead"]
            self.assertEqual(review["plan"]["turning_point"], "Choose honesty over safety")
            self.assertEqual(review["plan"]["chapters"], ["v01-c01", "v01-c02", "v01-c03"])
            self.assertEqual(review["actual"]["pressure_total"], 0.5)
            self.assertTrue(review["actual"]["resistance_reached"])
            self.assertEqual(review["actual"]["chapters"], ["v01-c01", "v01-c02", "v01-c04"])
            reasons = {(d["field"], d["reason"]) for d in review["deviation"]}
            self.assertIn(("turning_point", "resistance reached without recorded turning point"), reasons)
            self.assertIn(("chapters", "planned beat overdue"), reasons)
            self.assertIn(("chapters", "beat outside planned chapters"), reasons)
            self.assertTrue(review["has_deviation"])
            self.assertEqual(ticket["payload"]["entities"][0]["_arc_review"], review)

    def test_next_chapter_context_carries_settled_arc_deviation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            character = self._character(
                arc_actual={
                    "goal": "Find the truth",
                    "turning_point": "Choose honesty over safety",
                    "cost": "Lose the mentor",
                    "ending": "Reclusive survivor",
                },
                personality={
                    "core_temperament": "Guarded",
                    "current_flaw": "Softens",
                    "arc_direction": "distrust→trust",
                    "resistance": 0.5,
                    "pressure_log": [
                        {"chapter": "v01-c01", "event": "Trusted ally", "weight": 0.6, "toward": "distrust→trust"}
                    ],
                },
            )
            self._char(root, character)
            for chapter in ("v01-c01", "v01-c02"):
                bp = _blueprint(chapter, dependencies={"entities": ["char.lead"], "hooks": [], "relations": [], "events": []})
                (root / "blueprints" / (chapter + ".json")).write_text(json.dumps(bp), encoding="utf-8")
                transition_chapter(root, chapter, "BLUEPRINT_VALID")
            ticket = build_context(root, "v01-c02")
            review = ticket["character_arcs"]["char.lead"]
            self.assertTrue(review["actual"]["resistance_reached"])
            fields = {d["field"] for d in review["deviation"]}
            self.assertIn("ending", fields)
            self.assertNotIn("turning_point", fields)
            # Planned chapters c02/c03 have not been passed yet: no overdue deviation.
            self.assertNotIn("planned beat overdue", {d["reason"] for d in review["deviation"]})

    def test_aligned_character_has_no_deviation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            character = self._character(
                arc_plan={"goal": "Find the truth", "turning_point": "Reveal", "cost": "Exile", "ending": "Witness", "chapters": ["v01-c01"]},
                arc_actual={"goal": "Find the truth", "turning_point": "Reveal", "cost": "Exile", "ending": "Witness"},
                personality={
                    "core_temperament": "Guarded",
                    "current_flaw": "None",
                    "arc_direction": "distrust→trust",
                    "resistance": 0.5,
                    "pressure_log": [{"chapter": "v01-c01", "event": "Step", "weight": 0.2, "toward": "distrust→trust"}],
                },
            )
            ticket = self._project_with_char(root, character)
            review = ticket["character_arcs"]["char.lead"]
            self.assertEqual(review["deviation"], [])
            self.assertFalse(review["has_deviation"])

    def test_non_character_dependencies_have_no_arc_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            from novelforge_engine.io import write_frontmatter_atomic

            write_frontmatter_atomic(root / "hooks" / "hook.a.md", {"id": "hook.a", "type": "hook"}, "body")
            bp = _blueprint("v01-c01", dependencies={"entities": [], "hooks": ["hook.a"], "relations": [], "events": []})
            (root / "blueprints" / "v01-c01.json").write_text(json.dumps(bp), encoding="utf-8")
            transition_chapter(root, "v01-c01", "BLUEPRINT_VALID")
            ticket = build_context(root, "v01-c01")
            self.assertEqual(ticket["character_arcs"], {})
            self.assertNotIn("_arc_review", ticket["payload"]["hooks"][0])


if __name__ == "__main__":
    unittest.main()
