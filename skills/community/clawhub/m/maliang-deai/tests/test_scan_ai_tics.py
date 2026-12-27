#!/usr/bin/env python3
"""Unit tests for v0.2 multi-domain scanner, Fact-Lock v2, batch/SARIF CLI, and shared rules sync."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fact_diff  # noqa: E402
import scan_ai_tics  # noqa: E402


class TestScannerAndFactLockV2(unittest.TestCase):
    def test_shared_rules_json_synced_with_mcp_server(self):
        canonical = (ROOT / "profiles" / "rules.json").read_text(encoding="utf-8")
        mcp_copy = (ROOT / "mcp-server" / "src" / "rules.json").read_text(encoding="utf-8")
        self.assertEqual(canonical, mcp_copy, "profiles/rules.json and mcp-server/src/rules.json must stay identical")

    def test_golden_parity_scan_and_fact_lock_cases(self):
        fixtures = json.loads((ROOT / "tests" / "fixtures" / "parity_cases.json").read_text(encoding="utf-8"))
        for case in fixtures["scan_cases"]:
            res = scan_ai_tics.scan_text(case["text"])
            self.assertEqual(res["meta"]["lang"], case["expect_lang"], msg=case["id"])
            self.assertEqual(res["meta"]["mode"], case["expect_mode"], msg=case["id"])
            self.assertEqual(res["summary"]["level"], case["expect_level"], msg=case["id"])
            self.assertEqual(res["summary"]["score_direction"], "higher_means_stronger_ai_patterns")

        for case in fixtures["fact_lock_cases"]:
            res = fact_diff.audit_fact_diff(case["original"], case["rewritten"], mode=case["mode"])
            self.assertEqual(res["fact_pass"], case["expect_pass"], msg=case["id"])
            for anchor in case["expect_failed_anchors"]:
                self.assertFalse(res["anchor_checks"][anchor]["passed"], msg=f"{case['id']} -> {anchor}")

    def test_zh_fiction_detail_density_and_dialogue_isolation(self):
        ai_fiction = (
            "“你打算怎么处理这三百两银子？”林沉问。\n\n"
            "“先收好，别让人知道。”周砚答。\n\n"
            "周砚猛地往后退了半步，右手食指死死扣住桌面底下那块暗红的木刺，"
            "指节发白，顺着袖口贴着墙壁外头那道阴影硬生生稳稳停住。"
            "屋里头半点声响也没有，后头那根梁木压着半截灰尘，掌心冰凉。"
            "这一刻，他终于明白，命运的齿轮已经开始转动。"
        )
        res = scan_ai_tics.scan_text(ai_fiction)
        self.assertEqual(res["meta"]["mode"], "fiction")
        p1, p2, p3 = res["paragraphs"]
        self.assertTrue(p1["pure_dialogue"])
        self.assertEqual(p1["level"], "low")
        self.assertEqual(p3["level"], "high")
        self.assertEqual(p1["start_line"], 1)
        self.assertGreater(p3["start_line"], p2["start_line"])
        self.assertGreater(res["summary"]["detail_tic_per_1k"], 10.0)

    def test_reader_fatigue_separate_from_ai_score(self):
        text = "“走吧。”他说。\n\n他皱了皱眉，看了看院子，仿佛想起去年冬天的事，转身进了屋。"
        res = scan_ai_tics.scan_text(text, mode="fiction")
        self.assertEqual(res["summary"]["style_signal_score"], 0)
        self.assertEqual(res["meta"]["confidence"], "low")
        self.assertIsNotNone(res["meta"]["short_text_note"])
        self.assertGreaterEqual(len(res["reader_fatigue_notes"]), 2)

    def test_en_article_and_claude_profile(self):
        text = (
            "In today's fast-paced digital landscape, it is worth noting that tools serve as a "
            "beacon of innovation — a testament to careful design — and a pivotal moment for teams. "
            "It's not just faster, it's genuinely transformative — quietly, deliberately, and meticulously.\n\n"
            "Furthermore, it is not merely a plugin, but a holistic game-changer — at its core, "
            "this robust tapestry of workflows — nestled in modern IDEs — underscores the shift."
        )
        res = scan_ai_tics.scan_text(text, mode="article")
        self.assertEqual(res["meta"]["lang"], "en")
        self.assertGreaterEqual(res["summary"]["style_signal_score"], 55)
        self.assertIn(res["style_profile"]["inferred"], ("claude", "gpt"))

    def test_model_profiles_distinction(self):
        ds_text = (
            "他伸手把抽屉抽出来，翻过来仔细看了两遍，指头在底板敲了一下一下，半天没动也没停。"
            "“你认得这个？”对方没接，这回轮到他沉默了。"
        )
        gm_text = (
            "东侧墙根一片乌黑，西侧铁门泛着暗红，他食指指节敲在门框上，透着一股冷峻和狂暴，"
            "压根不管旁人，干脆利落推开了门。"
        )
        r_ds = scan_ai_tics.scan_text(ds_text, mode="fiction", model="auto")
        r_gm = scan_ai_tics.scan_text(gm_text, mode="fiction", model="auto")
        self.assertEqual(r_ds["style_profile"]["inferred"], "deepseek")
        self.assertEqual(r_gm["style_profile"]["inferred"], "gemini")

    def test_fact_diff_catches_number_and_en_drift(self):
        orig = "“第七天账上余额 42850 元，支出 4285 元。”他核对完 Python 脚本后关掉了窗口。"
        good = "“第七天账上剩 42850 元，花了 4285 元。”他把 Python 脚本核完，顺手关了窗口。"
        bad = "“第七天账上剩 42000 元，花了 4285 元。”他核对完 errtok脚本后关掉了窗口。"

        r_good = fact_diff.audit_fact_diff(orig, good, mode="fiction")
        self.assertTrue(r_good["fact_pass"])
        self.assertTrue(r_good["checks"]["digit_exact"])

        r_bad = fact_diff.audit_fact_diff(orig, bad, mode="fiction")
        self.assertFalse(r_bad["fact_pass"])
        self.assertFalse(r_bad["checks"]["digit_exact"])
        self.assertIn("42850", r_bad["checks"]["missing_numbers"])
        self.assertIn("Python", r_bad["checks"]["missing_english_tokens"])
        self.assertIn("errtok", r_bad["checks"]["added_english_tokens"])

    def test_wall_of_text_entity_filter_and_zh_numerals(self):
        sents = [
            "陈明远走过青石街，买了两串糖葫芦，顺手递给街角卖炭的老汉，两人闲聊起今年冬天的收成。"
            for _ in range(18)
        ]
        wall = "".join(sents)
        res = scan_ai_tics.scan_text(wall, mode="fiction", lang="zh")
        self.assertGreater(res["meta"]["paragraphs"], 1)
        self.assertEqual(res["summary"]["level"], "low")
        spike_terms = [x["term"] for x in res["summary"]["local_repetition_spikes"]]
        self.assertNotIn("陈明远", spike_terms)

        o_zh = "第七天账上余额四万二千八百五十元，支出四千二百八十五元。"
        b_zh = "第七天账上余额四万二千元，支出四千二百八十五元。"
        r_zh = fact_diff.audit_fact_diff(o_zh, b_zh, mode="fiction")
        self.assertFalse(r_zh["fact_pass"])
        self.assertFalse(r_zh["checks"]["digit_exact"])

    def test_en_fiction_slop_cluster(self):
        slop = (
            "The air smelled of ozone and obsidian shadows. Her breath hitched, jaw clenched, "
            "and knuckles white on the rail. A beat passed as silence stretched between them; "
            "something shifted, almost imperceptible, a ghost of a smile unbidden on his lips."
        )
        res = scan_ai_tics.scan_text(slop, mode="fiction", lang="en")
        self.assertGreaterEqual(res["summary"]["style_signal_score"], 40)

    def test_workspace_batch_scan_sarif_and_fail_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "clean.md").write_text("# Notes\n\nWe shipped patch 1.2 after fixing the parser timeout.\n", encoding="utf-8")
            (root / "ai_draft.md").write_text(
                "在当今快速发展的时代，人工智能已经成为各行各业不可或缺的核心抓手。值得注意的是，这不仅是一次升级，更是底层逻辑的重塑。综上所述，未来可期。\n",
                encoding="utf-8",
            )
            ws = scan_ai_tics.scan_workspace(root, glob_pattern="**/*.md")
            self.assertEqual(ws["files_scanned"], 2)
            self.assertEqual(ws["files"][0]["meta"]["file"], "ai_draft.md")
            self.assertGreaterEqual(ws["max_score"], 55)

            sarif = scan_ai_tics.to_sarif(ws["files"])
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 1)
            self.assertEqual(
                sarif["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
                "ai_draft.md",
            )

            # CI gate exit code 2 when max_score >= fail_above
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                rc = scan_ai_tics.main([str(root), "--fail-above", "50", "--format", "json"])
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
