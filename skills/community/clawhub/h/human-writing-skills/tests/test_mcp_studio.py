import json
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

from humanwriting.mcp_server import (
    STUDIO_APP_URI,
    STUDIO_MIME_TYPE,
    _http_handler,
    handle_message,
)
from humanwriting.writing_queue import claim_writing_task, plan_long_form_writing


class McpStudioTests(unittest.TestCase):
    def test_initialize_exposes_resources_and_serves_studio_html(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            init = handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, root)
            self.assertIn("resources", init["result"]["capabilities"])
            listed = handle_message({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}, root)
            resources = listed["result"]["resources"]
            self.assertEqual(len(resources), 1)
            self.assertEqual(resources[0]["uri"], STUDIO_APP_URI)
            self.assertEqual(resources[0]["mimeType"], STUDIO_MIME_TYPE)

            read_res = handle_message(
                {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": STUDIO_APP_URI}},
                root,
            )
            contents = read_res["result"]["contents"]
            self.assertEqual(contents[0]["mimeType"], STUDIO_MIME_TYPE)
            self.assertIn("Human Writing Studio", contents[0]["text"])

            bad_read = handle_message(
                {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "ui://unknown"}},
                root,
            )
            self.assertEqual(bad_read["error"]["code"], -32602)

    def test_open_writing_studio_works_with_empty_arguments_and_profiles(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "chapter-01.md").write_text("她把旧钥匙锁进铁盒。", encoding="utf-8")
            res = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "open_writing_studio", "arguments": {}},
                },
                root,
            )
            result = res["result"]
            self.assertNotIn("isError", result)
            self.assertIn("structuredContent", result)
            self.assertEqual(result["structuredContent"]["active_tab"], "overview")
            self.assertIn("chapter-01.md", result["structuredContent"]["state"]["files"])

            full_names = {
                t["name"]
                for t in handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, root, profile="full")["result"]["tools"]
            }
            agent_names = {
                t["name"]
                for t in handle_message({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}, root, profile="agent")["result"]["tools"]
            }
            core_names = {
                t["name"]
                for t in handle_message({"jsonrpc": "2.0", "id": 4, "method": "tools/list"}, root, profile="core")["result"]["tools"]
            }
            self.assertIn("compile_generation_prompt", full_names)
            self.assertNotIn("compile_generation_prompt", agent_names)
            self.assertIn("plan_long_form_writing", agent_names)
            self.assertIn("open_writing_studio", agent_names)
            self.assertNotIn("plan_long_form_writing", core_names)
            self.assertIn("lint_text", core_names)
            self.assertIn("studio_get_state", core_names)

    def test_studio_config_package_inspection_and_blind_ballots(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "ledger.md").write_text("- Key is in iron box.\n- Pending: unknown caller\n", encoding="utf-8")
            (root / "outline.md").write_text("Chapter 1: courier returns the key.", encoding="utf-8")

            updated = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "studio_update_config",
                        "arguments": {"style": "fiction", "context": "ledger.md", "toggle_allow_rule": "END001"},
                    },
                },
                root,
            )["result"]["structuredContent"]
            self.assertEqual(updated["config"]["style"], "fiction")
            self.assertEqual(updated["config"]["allow"], ["END001"])
            self.assertTrue((root / ".humanwriting.json").is_file())

            # Toggle END001 back off
            toggled = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "studio_update_config", "arguments": {"toggle_allow_rule": "END001"}},
                },
                root,
            )["result"]["structuredContent"]
            self.assertNotIn("allow", toggled["config"])

            plan_long_form_writing(root / "outline.md", root / "book-pkg", style="fiction", target_length=10000, chunk_size=5000)
            claim_writing_task(root / "book-pkg", "outline-check", "checker-1")

            inspected = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "studio_inspect_package", "arguments": {"package_dir": "book-pkg"}},
                },
                root,
            )["result"]["structuredContent"]
            self.assertEqual(inspected["kind"], "writing")
            self.assertEqual(inspected["tasks"][0]["status"], "claimed")
            self.assertIsNotNone(inspected["tasks"][0]["lease_remaining_seconds"])

            # Blind compare & ballot recording
            comp = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "studio_blind_compare",
                        "arguments": {
                            "original_text": "Original text here.",
                            "candidate_text": "Revised text here.",
                            "style": "fiction",
                        },
                    },
                },
                root,
            )["result"]["structuredContent"]
            self.assertNotIn("mapping", comp)
            ballot_res = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "studio_record_ballot",
                        "arguments": {"comparison_id": comp["comparison_id"], "verdict": "A"},
                    },
                },
                root,
            )["result"]["structuredContent"]
            self.assertEqual(ballot_res["tally"]["total"], 1)
            self.assertIn(ballot_res["ballot"]["winner"], {"original", "candidate"})

            escaped = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {"name": "studio_read_file", "arguments": {"path": "../secret.txt"}},
                },
                root,
            )
            self.assertTrue(escaped["result"]["isError"])

    def test_http_serves_studio_html_and_api_rpc(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "draft.md").write_text("Test passage.", encoding="utf-8")
            server = ThreadingHTTPServer(("127.0.0.1", 0), _http_handler(root, None, profile="agent"))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            port = server.server_address[1]
            try:
                with urlopen(f"http://127.0.0.1:{port}/studio", timeout=5) as resp:
                    html = resp.read().decode("utf-8")
                self.assertIn("Human Writing Studio", html)

                payload = json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": "studio_get_state", "arguments": {}},
                    }
                ).encode("utf-8")
                req = Request(
                    f"http://127.0.0.1:{port}/api/rpc",
                    data=payload,
                    headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"},
                    method="POST",
                )
                with urlopen(req, timeout=5) as resp:
                    rpc_res = json.loads(resp.read())
                self.assertIn("draft.md", rpc_res["result"]["structuredContent"]["files"])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_get_writing_guide_works_across_profiles_and_without_skills_dir(self):
        from humanwriting.studio import load_writing_guide

        with TemporaryDirectory() as directory:
            root = Path(directory)
            for profile in ("full", "agent", "core"):
                tool_names = {
                    t["name"]
                    for t in handle_message(
                        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                        root,
                        profile=profile,
                    )["result"]["tools"]
                }
                self.assertIn("get_writing_guide", tool_names)

            guide_res = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "get_writing_guide",
                        "arguments": {"topic": "fiction-craft", "card": "earned-ending"},
                    },
                },
                root,
            )
            payload = json.loads(guide_res["result"]["content"][0]["text"])
            self.assertEqual(payload["topic"], "fiction-craft")
            self.assertEqual(payload["card"], "earned-ending")
            self.assertEqual(payload["source"], "skills")
            self.assertTrue(payload["content"])

            missing_skills_dir = root / "no-such-skills"
            fallback = load_writing_guide("fiction-craft", "earned-ending", skills_dir=missing_skills_dir)
            self.assertEqual(fallback["source"], "bundled-prompts")
            self.assertIn("earned-ending-audit", fallback["content"])

            bad_card = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "get_writing_guide",
                        "arguments": {"topic": "human-writing", "card": "../secret"},
                    },
                },
                root,
            )
            self.assertTrue(bad_card["result"]["isError"])

    def test_check_narrative_anchors_and_opening_anchoring_card_across_profiles(self):
        from humanwriting.studio import load_writing_guide

        with TemporaryDirectory() as directory:
            root = Path(directory)
            for profile in ("full", "agent", "core"):
                tool_names = {
                    t["name"]
                    for t in handle_message(
                        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                        root,
                        profile=profile,
                    )["result"]["tools"]
                }
                self.assertIn("check_narrative_anchors", tool_names)

            sample = (
                "林岚比我小四岁，二十七，在一所医院当护士。身高一米六五，长发及腰，头发是黑的直的，腿也直，从不穿高跟鞋。\n\n"
                "办公室在城东老写字楼的十四层，九点刷脸进门。\n\n"
                "庆功宴那天部门经理带头敬酒，拍着陈默肩膀笑话我。"
            )
            res = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "check_narrative_anchors",
                        "arguments": {"text": sample, "style": "fiction"},
                    },
                },
                root,
            )
            payload = json.loads(res["result"]["content"][0]["text"])
            self.assertEqual(payload["summary"]["total_paragraphs"], 3)
            self.assertEqual(payload["summary"]["flagged_count"], 3)
            self.assertEqual(
                set(payload["summary"]["anchor_rule_ids"]),
                {"ANCHOR001", "ANCHOR002", "ANCHOR003", "FLOW001"},
            )
            self.assertTrue(payload["summary"]["recommended_fixes"])

            card = load_writing_guide("fiction-craft", "opening-anchoring")
            self.assertEqual(card["source"], "skills")
            self.assertIn("我妻子林岚", card["content"])
            fallback = load_writing_guide("fiction-craft", "opening-anchoring", skills_dir=root / "absent")
            self.assertEqual(fallback["source"], "bundled-prompts")
            self.assertIn("opening-anchoring-audit", fallback["content"])

    def test_http_serves_studio_with_query_params_and_frosted_glass_csp_hygiene(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            server = ThreadingHTTPServer(("127.0.0.1", 0), _http_handler(root, None, profile="agent"))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            port = server.server_address[1]
            try:
                with urlopen(f"http://127.0.0.1:{port}/studio?lang=zh&theme=dark&tab=lint", timeout=5) as resp:
                    html = resp.read().decode("utf-8")
                self.assertIn("backdrop-filter", html)
                self.assertIn("check_narrative_anchors", html)
                self.assertNotIn("<script src=", html)
                self.assertNotIn("<link href=", html)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_multilingual_anchor_codes_and_studio_i18n_sectors(self):
        from humanwriting.mcp_server import load_studio_html
        from humanwriting.studio import analyze_narrative_anchors

        en_text = (
            "Clara was twenty-eight, teaching literature at a middle school. Her height was 1.66 meters, "
            "straight black hair, cup C, always wearing flat shoes.\n\n"
            "The office was on the seventeenth floor of an old tower.\n\n"
            "At the annual banquet, the manager led the first toast."
        )
        fr_text = (
            "Camille avait vingt-huit ans et enseignait les lettres dans un collège. Elle mesurait 1,66 mètre, "
            "cheveux noirs et raides, bonnet C, toujours en chaussures plates.\n\n"
            "Le bureau se trouvait au dix-septième étage d'une vieille tour.\n\n"
            "Le soir du banquet annuel, le directeur porta le premier toast."
        )
        for lang, sample in (("en", en_text), ("fr", fr_text)):
            with self.subTest(lang=lang):
                res = analyze_narrative_anchors(sample, style="fiction")
                codes = [p["anchor_code"] for p in res["paragraphs"]]
                self.assertEqual(codes, ["spec_sheet_intro", "bare_setting", "ungrounded_event"])
                self.assertTrue(
                    {"ANCHOR001", "ANCHOR002", "ANCHOR003", "FLOW001"} <= set(res["summary"]["recommended_fix_codes"])
                )
                for para in res["paragraphs"]:
                    self.assertIn("setting_cue_raw", para)
                    self.assertIn("time_cue_raw", para)

        html = load_studio_html()
        for lang_code in ('"zh"', '"en"', '"es"', '"fr"', '"pt"', '"ja"', '"ko"', '"tr"'):
            self.assertIn(lang_code, html)
        for sector_id in (
            "fiction",
            "webnovel",
            "news-report",
            "academic-paper",
            "formal-document",
            "argumentative",
            "self-media",
            "general",
        ):
            self.assertIn(sector_id, html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("<link href=", html)

    def test_check_dialogue_voice_mcp_tool_and_studio_voice_track(self):
        from humanwriting.mcp_server import load_studio_html

        with TemporaryDirectory() as directory:
            root = Path(directory)
            stiff_fr = (
                "Une lueur de doute passa alors que l'air sembla se figer et qu'un instant plus tard elle ne put s'empêcher de soupirer.\n"
                "« Néanmoins, je ne saurais accepter cela aujourd'hui », dit-elle doucement.\n"
                "« Par conséquent, nous manquons de communication ici », répondit-il calmement.\n"
                "« Il convient de garder une attitude parfaitement posée », murmura-t-elle froidement.\n"
                "« Chaque dossier reste fermé jusqu'à lundi matin », dit-il lentement.\n"
                "« Chacun respectera la décision prise ce soir », répondit-elle doucement."
            )
            res = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 91,
                    "method": "tools/call",
                    "params": {
                        "name": "check_dialogue_voice",
                        "arguments": {"text": stiff_fr, "style": "fiction"},
                    },
                },
                root,
                profile="agent",
            )
            payload = json.loads(res["result"]["content"][0]["text"])
            self.assertEqual(payload["summary"]["total_turns"], 5)
            self.assertTrue(payload["summary"]["rewrite_pass_needed"])
            self.assertTrue(
                {"VOICE001", "VOICE002", "VOICE003", "VOICE004"} <= set(payload["summary"]["recommended_fix_codes"])
            )
            self.assertEqual(payload["turns"][0]["voice_code"], "bookish_line")

            lively_zh = (
                "他把水杯搁在桌上：“行呗，你说啥就是啥。”\n"
                "“凭啥呀！等会儿——你把话说清楚！”"
            )
            clean_res = handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 92,
                    "method": "tools/call",
                    "params": {
                        "name": "check_dialogue_voice",
                        "arguments": {"text": lively_zh, "style": "fiction"},
                    },
                },
                root,
                profile="full",
            )
            clean_payload = json.loads(clean_res["result"]["content"][0]["text"])
            self.assertFalse(clean_payload["summary"]["rewrite_pass_needed"])
            self.assertEqual(clean_payload["turns"][0]["voice_code"], "lively_turn")

            html = load_studio_html()
            self.assertIn("check_dialogue_voice", html)
            self.assertIn("viewVoice", html)
            self.assertNotIn("<script src=", html)
            self.assertNotIn("<link href=", html)


if __name__ == "__main__":
    unittest.main()
