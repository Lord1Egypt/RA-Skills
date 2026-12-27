"""Exercise local storyboard revisions with isolated synthetic inputs only.

Run with unittest or this file. Set VLOG_TEST_BROWSER to a local Chromium
executable to include the optional offline Playwright exercise.
"""
import copy
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = next(ROOT / folder / "review_board.py" for folder in ("scripts", "tools")
              if (ROOT / folder / "review_board.py").is_file())
spec = importlib.util.spec_from_file_location("board", SCRIPT)
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


def changes(plan):
    return {"schema": "vlog-review/1", "base": board.fingerprint(plan),
            "beats": [dict(id=b["id"], selected=list(b["selected"]), narration=b["narration"])
                      for b in plan["beats"]]}


class BoardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.input = self.root / "input.json"
        self.dest = self.root / "review"
        # Metadata-only fixtures. Actual preview playback is exercised separately.
        for name in ("A.mp4", "dry.wav", "mix.mp4"):
            (self.root / name).write_bytes(b"sample")
        (self.root / "still.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="60">'
            '<rect width="100" height="60" fill="green"/></svg>', encoding="utf-8")
        self.clip = dict(id="X", home="S1", asset_id="A", kind="video", visual="走进长廊",
                         source="A.mp4", source_in=5, source_out=11, speed=2,
                         preview="mix.mp4",
                         audio_source=dict(asset_id="A", source_in=1, source_out=4, speed=1))
        self.plan = dict(project="演示", edition="合成片", version="r1", beats=[
            dict(id="S1", chapter="到达", title="进门", narration="我到了。", sound="保留招呼", selected=["X"]),
            dict(id="S2", chapter="游览", title="风景", narration="", sound="无声", selected=[]),
            dict(id="S3", chapter="游览", title="合影", narration="一起合个影。", selected=["Y"])],
            candidates=[self.clip, dict(id="Y", home="S3", asset_id="B", kind="photo",
                                       source="still.svg", duration=3, visual="合照")])

    def load(self):
        self.input.write_text(json.dumps(self.plan), encoding="utf-8")
        return board.load_plan(self.input)

    def test_source_preserved_and_old_feedback_round_trip(self):
        plan = self.load()
        feedback = changes(plan)
        board.write_bundle(plan, self.dest)
        saved = board.load_plan(self.dest / "分镜选材.json")
        self.assertEqual(saved, plan)
        self.assertEqual(6, sum(map(board.clip_seconds, saved["candidates"])))
        page = (self.dest / "index.html").read_text(encoding="utf-8")
        model = json.loads(page.split('<script id="plan" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(feedback["base"], model["base"])
        self.assertEqual(self.clip["audio_source"], model["clips"][0]["audio_source"])
        self.assertEqual("../mix.mp4", model["clips"][0]["src"])
        self.assertIn("独立原声 A 0:01.0–0:04.0", (self.dest / "分镜脚本.md").read_text(encoding="utf-8"))
        board.apply_choices(saved, feedback)
        self.assertEqual(plan, saved)

    def test_reassign_and_review_without_overwriting_speech(self):
        plan = self.load()
        feedback = changes(plan)
        feedback["beats"][0].update(selected=[], review_required=False)
        feedback["beats"][1].update(selected=["X"], narration="试试这句。")
        board.apply_choices(plan, feedback)
        self.assertEqual([True, True, False], [bool(row.get("review_required")) for row in plan["beats"]])
        self.assertEqual("我到了。", plan["beats"][0]["narration"])
        self.assertEqual("试试这句。", plan["beats"][1]["narration"])
        self.assertEqual(2, board.script_text(plan).count("**待复核**"))
        self.assertEqual(self.clip["audio_source"], plan["candidates"][0]["audio_source"])
        self.assertRaises(ValueError, board.apply_choices, plan, feedback)

    def test_reorder_and_narration(self):
        plan = self.load()
        plan["beats"][0]["selected"].append("Y")
        plan["beats"][2]["selected"].clear()
        feedback = changes(plan)
        feedback["beats"][0]["selected"].reverse()
        feedback["beats"][2]["narration"] = "新的一句。"
        board.apply_choices(plan, feedback)
        self.assertEqual([True, False, True], [bool(row.get("review_required")) for row in plan["beats"]])

    def test_invalid_feedback_is_atomic(self):
        plan = self.load()
        before = copy.deepcopy(plan)
        feedback = changes(plan)
        feedback["beats"][0]["narration"] = "改了"
        feedback["beats"][-1]["narration"] = 5
        self.assertRaises(ValueError, board.apply_choices, plan, feedback)
        self.assertEqual(plan, before)

    def test_independent_asset_and_pre_encoded_preview(self):
        self.clip.update(preview_speed=1,
                         audio_source=dict(asset_id="Z", source="dry.wav", source_in=0, source_out=3))
        plan = self.load()
        board.write_bundle(plan, self.dest)
        self.assertEqual(plan, board.load_plan(self.dest / "分镜选材.json"))
        page = (self.dest / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("dry.wav", page)
        model = json.loads(page.split('<script id="plan" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(1, model["clips"][0]["speed"])

    def test_bad_sources_and_timing(self):
        base = copy.deepcopy(self.clip)
        for values in [dict(preview=""), dict(preview="A.mp4"), dict(preview_speed=0),
                       dict(audio_source=True), dict(audio_source=dict(asset_id="Z", source_in=0, source_out=3)),
                       dict(audio_source=dict(asset_id="A", source="dry.wav", source_in=0, source_out=3)),
                       dict(audio_source=dict(asset_id="A", source_in=0, source_out=3.09)),
                       dict(audio_source=dict(asset_id="A", source_in=0, source_out=3, speed=0)),
                       dict(audio_source=dict(asset_id="A", source_in=0, source_out=3, speed=True))]:
            with self.subTest(values=values):
                self.clip.update(base)
                self.clip.pop("preview_speed", None)
                self.clip.update(values)
                self.assertRaises(ValueError, self.load)
        self.clip.update(base)
        self.clip["audio_source"]["source_out"] += .08
        self.load()

    def test_no_preview_needed_for_legacy_same_take(self):
        self.clip.pop("audio_source")
        self.clip.pop("preview")
        board.write_bundle(self.load(), self.dest)
        self.assertNotIn("独立原声", (self.dest / "分镜脚本.md").read_text(encoding="utf-8"))

    @unittest.skipUnless(os.environ.get("VLOG_TEST_BROWSER"), "optional offline Playwright test")
    def test_offline_ui(self):
        from playwright.sync_api import sync_playwright
        plan = self.load()
        board.write_bundle(plan, self.dest)
        with sync_playwright() as api:
            browser = api.chromium.launch(executable_path=os.environ["VLOG_TEST_BROWSER"], headless=True)
            try:
                page = browser.new_page(offline=True, viewport={"width": 390, "height": 844})
                errors = []
                page.on("pageerror", lambda msg: errors.append(str(msg)))
                page.set_default_timeout(6500)
                page.goto((self.dest / "index.html").as_uri())
                self.assertEqual(0, page.evaluate("document.documentElement.scrollWidth-innerWidth"))
                self.assertIn("0:06.0", page.locator("#summary").inner_text())
                self.assertEqual(0, page.locator(".review:visible").count())
                page.locator(".strip button.land").click()
                self.assertIn("一起合个影。", page.locator("#take").inner_text())
                page.locator("#close").click()
                page.locator('[data-beat="S1"] summary').click()
                page.locator('select[data-clip="X"]').select_option("S2")
                self.assertEqual(2, page.locator(".review:visible").count())
                self.assertEqual("我到了。", page.locator("#voice-S1").input_value())
                page.locator("#voice-S2").fill("页面改稿。")
                page.reload()
                self.assertEqual("页面改稿。", page.locator("#voice-S2").input_value())
                self.assertEqual(0, page.evaluate("document.documentElement.scrollWidth-innerWidth"))
                feedback = page.evaluate("packed()")
                board.apply_choices(plan, feedback)
                self.assertEqual(board.script_text(plan), page.evaluate("currentScript()"))
                self.assertEqual([], errors)
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
