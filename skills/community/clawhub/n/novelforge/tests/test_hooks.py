import json
import tempfile
import unittest
from pathlib import Path

import sys

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT))

from novelforge_engine.hooks import HookError, check_hooks

CHAPTERS = ["v01-c01", "v01-c02", "v01-c03", "v01-c04"]


def _hook(hook_id, state, required=None, window=None):
    fact = {"id": hook_id, "type": "hook", "state": state}
    if required is not None:
        fact["required"] = required
    if window is not None:
        fact["window"] = window
    return fact


class CheckHooksTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _settle(self, chapter, facts, status="APPLIED"):
        path = self.root / ".novelforge" / "settlements" / (chapter + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"chapter": chapter, "status": status, "facts": [dict(f) for f in facts]}
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def _chapter(self, chapter, text="雨下了整夜。", facts=()):
        body = self.root / "chapters" / (chapter + ".md")
        body.parent.mkdir(parents=True, exist_ok=True)
        body.write_text(text, encoding="utf-8")
        self._settle(chapter, facts)

    def test_paid_hook_passes(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 2])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "progress")])
        self._chapter(CHAPTERS[2], facts=[_hook("hook.rain", "payoff")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 2]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "progress", "quote": "雨下了整夜。"},
            {"id": "hook.rain", "chapter": CHAPTERS[2], "state": "payoff", "quote": "雨下了整夜。"},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:3], events, closing=True))

    def test_window_accepts_chapter_ids(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [CHAPTERS[0], CHAPTERS[1]])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "payoff")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [CHAPTERS[0], CHAPTERS[1]]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "payoff", "quote": "雨下了整夜。", "window": [0, 1]},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:2], events, closing=True))

    def test_event_without_settlement_fact_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "payoff", "quote": "雨下了整夜。"},
        ]
        self._chapter(CHAPTERS[1], facts=[])
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], events)
        self.assertIn("not recorded in the settlement", str(ctx.exception))

    def test_state_must_match_settlement_fact(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "retire")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "payoff", "quote": "雨下了整夜。"},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], events)
        self.assertIn("disagrees with settlement", str(ctx.exception))

    def test_settlement_hook_missing_from_events_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[
            _hook("hook.rain", "introduce", True, [0, 1]),
            _hook("hook.bell", "introduce", False, [0, 3]),
        ])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("hook.bell", str(ctx.exception))

    def test_first_event_must_be_introduce(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "progress")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "progress", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("must start with introduce", str(ctx.exception))

    def test_terminal_state_cannot_continue(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 2])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "payoff")])
        self._chapter(CHAPTERS[2], facts=[_hook("hook.rain", "progress")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 2]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "payoff", "quote": "雨下了整夜。"},
            {"id": "hook.rain", "chapter": CHAPTERS[2], "state": "progress", "quote": "雨下了整夜。"},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:3], events)
        self.assertIn("cannot move payoff -> progress", str(ctx.exception))

    def test_quote_must_appear_in_chapter_body(self):
        self._chapter(CHAPTERS[0], text="雨下了整夜。", facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "刀落在地上。", "required": True, "window": [0, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("quote not found", str(ctx.exception))

    def test_quote_matching_ignores_line_wrapping(self):
        self._chapter(CHAPTERS[0], text="雨下了\n整夜。", facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了 整夜。", "required": True, "window": [0, 1]},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:1], events))

    def test_events_must_follow_chapter_order(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "progress")])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "introduce", True, [0, 2])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 2]},
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "progress", "quote": "雨下了整夜。"},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], events)
        self.assertIn("chapter order", str(ctx.exception))

    def test_unknown_chapter_is_rejected(self):
        self._chapter(CHAPTERS[0])
        events = [
            {"id": "hook.rain", "chapter": "v09-c09", "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("unknown chapter", str(ctx.exception))

    def test_duplicate_event_in_same_chapter_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "progress", "quote": "雨下了整夜。"},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("more than one event", str(ctx.exception))

    def test_changed_required_or_window_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 2])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "progress")])
        base = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 2]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], base + [
                {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "progress", "quote": "雨下了整夜。", "required": False},
            ])
        self.assertIn("required flag changed", str(ctx.exception))
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], base + [
                {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "progress", "quote": "雨下了整夜。", "window": [0, 1]},
            ])
        self.assertIn("window changed", str(ctx.exception))

    def test_required_hook_cannot_retire(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "retire")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "retire", "quote": "雨下了整夜。"},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], events)
        self.assertIn("cannot retire", str(ctx.exception))

    def test_optional_hook_may_retire(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.bell", "introduce", False, [0, 1])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.bell", "retire")])
        events = [
            {"id": "hook.bell", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": False, "window": [0, 1]},
            {"id": "hook.bell", "chapter": CHAPTERS[1], "state": "retire", "quote": "雨下了整夜。"},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:2], events, closing=True))

    def test_payoff_outside_window_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 1])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "progress")])
        self._chapter(CHAPTERS[2], facts=[_hook("hook.rain", "payoff")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "progress", "quote": "雨下了整夜。"},
            {"id": "hook.rain", "chapter": CHAPTERS[2], "state": "payoff", "quote": "雨下了整夜。"},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:3], events)
        self.assertIn("outside its window", str(ctx.exception))

    def test_bad_window_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [2, 1])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [2, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("is invalid", str(ctx.exception))

    def test_missing_required_or_window_is_rejected(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "window": [0, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("must declare required", str(ctx.exception))
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("requires window", str(ctx.exception))

    def test_closing_blocks_unpaid_required_hook(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.rain", "introduce", True, [0, 3])])
        self._chapter(CHAPTERS[1], facts=[_hook("hook.rain", "progress")])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 3]},
            {"id": "hook.rain", "chapter": CHAPTERS[1], "state": "progress", "quote": "雨下了整夜。"},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:2], events))
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], events, closing=True)
        self.assertIn("not paid off at closing", str(ctx.exception))

    def test_closing_blocks_hook_that_outlived_its_window(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.bell", "introduce", False, [0, 0])])
        self._chapter(CHAPTERS[1], facts=[])
        events = [
            {"id": "hook.bell", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": False, "window": [0, 0]},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:2], events))
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], events, closing=True)
        self.assertIn("missed its payoff window", str(ctx.exception))

    def test_closing_allows_open_optional_hook_inside_window(self):
        self._chapter(CHAPTERS[0], facts=[_hook("hook.bell", "introduce", False, [0, 3])])
        self._chapter(CHAPTERS[1], facts=[])
        events = [
            {"id": "hook.bell", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": False, "window": [0, 3]},
        ]
        self.assertIsNone(check_hooks(self.root, CHAPTERS[:2], events, closing=True))

    def test_unsettled_chapter_is_rejected(self):
        self._chapter(CHAPTERS[0])
        self._settle(CHAPTERS[1], [], status="STALE")
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:2], [])
        self.assertIn("not APPLIED", str(ctx.exception))
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, [CHAPTERS[0], CHAPTERS[2]], [])
        self.assertIn("no settlement", str(ctx.exception))

    def test_missing_body_blocks_evidence(self):
        self._settle(CHAPTERS[0], [_hook("hook.rain", "introduce", True, [0, 1])])
        events = [
            {"id": "hook.rain", "chapter": CHAPTERS[0], "state": "introduce", "quote": "雨下了整夜。", "required": True, "window": [0, 1]},
        ]
        with self.assertRaises(HookError) as ctx:
            check_hooks(self.root, CHAPTERS[:1], events)
        self.assertIn("no body", str(ctx.exception))

    def test_chapters_and_events_are_validated(self):
        with self.assertRaises(HookError):
            check_hooks(self.root, [], [])
        with self.assertRaises(HookError):
            check_hooks(self.root, [CHAPTERS[0], CHAPTERS[0]], [])
        self._chapter(CHAPTERS[0])
        with self.assertRaises(HookError):
            check_hooks(self.root, CHAPTERS[:1], {"id": "hook.rain"})


if __name__ == "__main__":
    unittest.main()
