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


if __name__ == "__main__":
    unittest.main()
