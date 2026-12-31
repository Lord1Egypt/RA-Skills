import argparse
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import sys
SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from novelforge_engine.context import build_context
from novelforge_engine.io import write_frontmatter_atomic
from novelforge_engine.pipeline import advance_pipeline
from novelforge_engine.planning import register_planning
from novelforge_engine.replan import ReplanError
from novelforge_engine.state import init_project, read_chapter_state, transition_chapter


def _blueprint(chapter, phase="scene", dependencies=None):
    return {
        "id": chapter,
        "phase": phase,
        "dependencies": dependencies or {"entities": [], "hooks": [], "relations": [], "events": []},
    }


def _write_blueprint(root, chapter, blueprint):
    path = root / "blueprints" / (chapter + ".json")
    path.write_text(json.dumps(blueprint, ensure_ascii=False), encoding="utf-8")
    return path


def _lock(root, chapter, blueprint=None):
    _write_blueprint(root, chapter, blueprint or _blueprint(chapter))
    transition_chapter(root, chapter, "BLUEPRINT_VALID")
    return build_context(root, chapter)


def _settle(root, chapter):
    body = root / "chapters" / (chapter + ".md")
    body.write_text("Settled chapter body.\n", encoding="utf-8")
    body_hash = hashlib.sha256(body.read_bytes()).hexdigest()
    for kind in ("text", "engine"):
        review = root / ".novelforge" / "reviews" / "{}-{}.json".format(chapter, kind)
        review.write_text(
            json.dumps({"chapter": chapter, "kind": kind, "source_hash": body_hash, "result": "PASS", "checks": []}),
            encoding="utf-8",
        )
    (root / ".novelforge" / "settlements" / (chapter + ".json")).write_text(
        json.dumps({"schema": 1, "chapter": chapter, "source_hash": body_hash, "facts": []}),
        encoding="utf-8",
    )
    result = advance_pipeline(root, chapter)
    assert result["state"] == "DELIVERABLE", result


def _parser():
    parser = argparse.ArgumentParser(prog="planning-test")
    sub = parser.add_subparsers(dest="command")
    register_planning(sub)
    return parser


def _request(root, name, payload):
    path = root / name
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


class RegisterPlanningTests(unittest.TestCase):
    def test_register_planning_sets_func_for_preview_and_confirm(self):
        parser = _parser()
        preview_args = parser.parse_args(["replan", "preview", "root", "req.json"])
        confirm_args = parser.parse_args(["replan", "confirm", "root", "req.json", "--preview-hash", "abc"])
        self.assertTrue(callable(preview_args.func))
        self.assertTrue(callable(confirm_args.func))
        self.assertFalse(hasattr(preview_args, "preview_hash"))
        self.assertEqual(confirm_args.preview_hash, "abc")

    def test_preview_func_runs_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            original = _blueprint("v01-c01")
            _lock(root, "v01-c01", original)
            before_bp = (root / "blueprints" / "v01-c01.json").read_bytes()
            before_state = (root / ".novelforge" / "state" / "chapters" / "v01-c01.json").read_bytes()
            req = _request(root, "preview.json", {"chapter": "v01-c01", "blueprint": _blueprint("v01-c01", phase="choice")})

            args = _parser().parse_args(["replan", "preview", str(root), str(req)])
            result = args.func(args)

            self.assertEqual(result["status"], "OK")
            self.assertEqual(result["impact"]["blueprints"], ["v01-c01"])
            self.assertEqual(result["impact"]["contexts"], ["v01-c01"])
            self.assertEqual((root / "blueprints" / "v01-c01.json").read_bytes(), before_bp)
            self.assertEqual((root / ".novelforge" / "state" / "chapters" / "v01-c01.json").read_bytes(), before_state)
            self.assertTrue(result["preview_hash"])

    def test_confirm_func_applies_with_preview_hash_and_invalidates_only_affected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _lock(root, "v01-c01")
            _lock(root, "v01-c02")
            untouched_ctx = (root / ".novelforge" / "context" / "v01-c02.json").read_bytes()
            untouched_state = (root / ".novelforge" / "state" / "chapters" / "v01-c02.json").read_bytes()
            req = _request(root, "change.json", {"chapter": "v01-c01", "blueprint": _blueprint("v01-c01", phase="choice")})

            preview_args = _parser().parse_args(["replan", "preview", str(root), str(req)])
            preview_result = preview_args.func(preview_args)
            confirm_args = _parser().parse_args(
                ["replan", "confirm", str(root), str(req), "--preview-hash", preview_result["preview_hash"]]
            )
            result = confirm_args.func(confirm_args)

            self.assertEqual(result["status"], "APPLIED")
            self.assertEqual(result["invalidated"]["blueprints"], ["v01-c01"])
            self.assertEqual(result["invalidated"]["contexts"], ["v01-c01"])
            self.assertEqual(read_chapter_state(root, "v01-c01")["status"], "PLANNED")
            stale = json.loads((root / ".novelforge" / "context" / "v01-c01.json").read_text(encoding="utf-8"))
            self.assertEqual(stale["status"], "STALE")
            self.assertEqual(read_chapter_state(root, "v01-c02")["status"], "CONTEXT_LOCKED")
            self.assertEqual((root / ".novelforge" / "context" / "v01-c02.json").read_bytes(), untouched_ctx)
            self.assertEqual((root / ".novelforge" / "state" / "chapters" / "v01-c02.json").read_bytes(), untouched_state)

    def test_confirm_rejects_stale_preview_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _lock(root, "v01-c01")
            before = (root / "blueprints" / "v01-c01.json").read_bytes()
            req = _request(root, "change.json", {"chapter": "v01-c01", "blueprint": _blueprint("v01-c01", phase="choice")})

            args = _parser().parse_args(["replan", "confirm", str(root), str(req), "--preview-hash", "0" * 64])
            result = args.func(args)

            self.assertEqual(result["status"], "PREVIEW_MISMATCH")
            self.assertEqual((root / "blueprints" / "v01-c01.json").read_bytes(), before)
            self.assertEqual(read_chapter_state(root, "v01-c01")["status"], "CONTEXT_LOCKED")

    def test_settled_outline_change_routes_to_rewrite_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            _write_blueprint(root, "v01-c01", _blueprint("v01-c01"))
            _settle(root, "v01-c01")
            before_bp = (root / "blueprints" / "v01-c01.json").read_bytes()
            before_settlement = (root / ".novelforge" / "settlements" / "v01-c01.json").read_bytes()
            req = _request(root, "change.json", {"chapter": "v01-c01", "blueprint": _blueprint("v01-c01", phase="choice")})

            args = _parser().parse_args(["replan", "confirm", str(root), str(req)])
            result = args.func(args)

            self.assertEqual(result["status"], "REQUIRES_REWRITE")
            self.assertTrue(result["requires_rewrite"])
            self.assertEqual(result["impact"]["rewrite"], ["v01-c01"])
            self.assertEqual((root / "blueprints" / "v01-c01.json").read_bytes(), before_bp)
            self.assertEqual((root / ".novelforge" / "settlements" / "v01-c01.json").read_bytes(), before_settlement)

    def test_invalid_requests_raise_replan_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            missing = root / "missing.json"
            args = _parser().parse_args(["replan", "preview", str(root), str(missing)])
            with self.assertRaises(ReplanError):
                args.func(args)

            bad_json = root / "bad.json"
            bad_json.write_text("{not json", encoding="utf-8")
            args = _parser().parse_args(["replan", "preview", str(root), str(bad_json)])
            with self.assertRaises(ReplanError):
                args.func(args)

            not_object = root / "list.json"
            not_object.write_text("[]", encoding="utf-8")
            args = _parser().parse_args(["replan", "preview", str(root), str(not_object)])
            with self.assertRaises(ReplanError):
                args.func(args)


class CharacterArcIntoNextChapterTests(unittest.TestCase):
    def _write_character(self, root, meta):
        write_frontmatter_atomic(root / "characters" / (meta["id"] + ".md"), meta, "# Character\n")

    def test_next_chapter_context_receives_settled_arc_deviation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            self._write_character(
                root,
                {
                    "id": "char.lead",
                    "type": "character",
                    "name": "Lead",
                    "goal": "Find the truth",
                    "arc_plan": {
                        "goal": "Find the truth",
                        "turning_point": "Choose honesty over safety",
                        "cost": "Lose the mentor",
                        "ending": "Trusted witness",
                        "chapters": ["v01-c01", "v01-c02"],
                    },
                    "arc_actual": {
                        "goal": "Find the truth",
                        "turning_point": "Choose honesty over safety",
                        "cost": "Lose the mentor",
                        "ending": "Reclusive survivor",
                    },
                    "personality": {
                        "core_temperament": "Guarded",
                        "current_flaw": "Softens",
                        "arc_direction": "distrust→trust",
                        "resistance": 0.5,
                        "pressure_log": [
                            {"chapter": "v01-c01", "event": "Trusted ally", "weight": 0.6, "toward": "distrust→trust"}
                        ],
                    },
                },
            )
            deps = {"entities": ["char.lead"], "hooks": [], "relations": [], "events": []}
            for chapter in ("v01-c01", "v01-c02"):
                _write_blueprint(root, chapter, _blueprint(chapter, dependencies=deps))
                transition_chapter(root, chapter, "BLUEPRINT_VALID")

            ticket = build_context(root, "v01-c02")
            review = ticket["character_arcs"]["char.lead"]
            self.assertTrue(review["actual"]["resistance_reached"])
            self.assertTrue(review["has_deviation"])
            deviation_fields = {item["field"] for item in review["deviation"]}
            self.assertIn("ending", deviation_fields)
            self.assertEqual(review["actual"]["chapters"], ["v01-c01"])
            self.assertEqual(ticket["payload"]["entities"][0]["_arc_review"], review)


if __name__ == "__main__":
    unittest.main()
