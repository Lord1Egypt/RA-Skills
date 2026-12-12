"""Comprehensive unit & end-to-end tests for hardfence/skills/mcp-diet (28 tests)."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
FIXTURES_DIR = SKILL_DIR / "fixtures"
REPO_ROOT = SKILL_DIR.parent.parent

for _p in (str(REPO_ROOT), str(SCRIPTS_DIR), str(FIXTURES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bm25_index  # noqa: E402
import mcp_diet_cli  # noqa: E402
import mcp_probe  # noqa: E402
import mock_bloated_mcp_server  # noqa: E402
import schema_minifier  # noqa: E402
import stdio_diet_proxy  # noqa: E402


class TestSchemaMinifier(unittest.TestCase):
    def test_01_estimate_tokens_monotonic_and_positive(self) -> None:
        small = {"name": "ping", "inputSchema": {"type": "object", "properties": {}}}
        large = {
            "name": "create_pull_request",
            "description": "A" * 600,
            "inputSchema": {
                "type": "object",
                "properties": {f"field_{i}": {"type": "string"} for i in range(12)},
            },
        }
        t_small = schema_minifier.estimate_tokens(small)
        t_large = schema_minifier.estimate_tokens(large)
        self.assertGreater(t_small, 5)
        self.assertGreater(t_large, t_small * 5)
        self.assertEqual(schema_minifier.estimate_tokens(""), 0)
        self.assertEqual(schema_minifier.estimate_tokens(None), 0)

    def test_02_extract_first_sentence_handles_paragraphs_and_max_len(self) -> None:
        prose = (
            "Create a GitHub pull request safely across branches.\n\n"
            "IMPORTANT: Do not forget to verify permissions, rate limits, and audit trails "
            "before executing any mutation in production workspaces."
        )
        short = schema_minifier.extract_first_sentence(prose, max_len=120)
        self.assertEqual(short, "Create a GitHub pull request safely across branches.")
        self.assertLessEqual(len(short), 120)

        long_single = "This single sentence intentionally runs way past one hundred twenty characters " * 3
        clipped = schema_minifier.extract_first_sentence(long_single, max_len=120)
        self.assertLessEqual(len(clipped), 120)
        self.assertTrue(clipped.endswith("…"))

        cn = "创建数据库只读查询并输出执行计划。注意不要在高峰期扫描全表。"
        self.assertEqual(schema_minifier.extract_first_sentence(cn, max_len=120), "创建数据库只读查询并输出执行计划。")

    def test_03_minify_strips_noise_keys(self) -> None:
        raw_tool = {
            "name": "create_issue",
            "description": "Create an issue.\n\nLong marketing paragraph that wastes tokens every turn.",
            "inputSchema": {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "$comment": "generated",
                "title": "Create Issue Input",
                "x-owner": "platform",
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "title": "Issue Title",
                        "examples": ["Fix login bug", "Upgrade TLS"],
                        "description": "Short issue title. More unnecessary explanation.",
                    }
                },
                "required": ["title"],
            },
        }
        mini = schema_minifier.minify_tool_schema(raw_tool)
        schema = mini["inputSchema"]
        for forbidden in ("$schema", "$comment", "title", "x-owner"):
            self.assertNotIn(forbidden, schema)
        self.assertNotIn("examples", schema["properties"]["title"])
        self.assertNotIn("title", schema["properties"]["title"])
        self.assertEqual(mini["description"], "Create an issue.")

    def test_04_minify_preserves_100_percent_types_required_and_enums(self) -> None:
        gh_tools = mock_bloated_mcp_server.build_profile_tools("github")
        sample = next(t for t in gh_tools if t["name"] == "create_pull_request")
        mini = schema_minifier.minify_tool_schema(sample)

        orig_schema = sample["inputSchema"]
        mini_schema = mini["inputSchema"]
        self.assertEqual(mini_schema["required"], orig_schema["required"])
        self.assertEqual(mini_schema["type"], orig_schema["type"])
        for prop_name, prop_def in orig_schema["properties"].items():
            self.assertIn(prop_name, mini_schema["properties"])
            self.assertEqual(mini_schema["properties"][prop_name]["type"], prop_def["type"])

        # Deep enum preserved
        deep_enum = (
            mini_schema["properties"]["query_options"]["properties"]["filters"]
            ["properties"]["conditions"]["properties"]["match_mode"]["enum"]
        )
        self.assertEqual(deep_enum, ["all", "any", "none"])

    def test_05_minify_achieves_significant_compression(self) -> None:
        tools = mock_bloated_mcp_server.build_profile_tools("github")
        raw_tok = sum(schema_minifier.estimate_tokens(t) for t in tools)
        mini_tok = sum(schema_minifier.estimate_tokens(schema_minifier.minify_tool_schema(t)) for t in tools)
        ratio = 1.0 - (mini_tok / raw_tok)
        self.assertGreater(ratio, 0.25)
        self.assertLess(mini_tok, raw_tok)

    def test_06_diagnose_schema_bloat_labels(self) -> None:
        gh_tags = schema_minifier.diagnose_schema_bloat(mock_bloated_mcp_server.build_profile_tools("github"))
        pg_tags = schema_minifier.diagnose_schema_bloat(mock_bloated_mcp_server.build_profile_tools("postgres"))
        self.assertIn("Verbose prose", gh_tags)
        self.assertIn("Deep schemas", gh_tags)
        self.assertIn("Redundant enums", pg_tags)


class TestBM25Index(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = bm25_index.BM25ToolIndex()
        entries = []
        for profile in ("github", "chrome", "postgres", "linear"):
            for tool in mock_bloated_mcp_server.build_profile_tools(profile):
                entries.append((profile, tool))
        cls.index.build(entries)

    def test_07_tokenizer_camel_snake_acronym_and_dots(self) -> None:
        self.assertEqual(
            bm25_index.tokenize("create_pull_request"),
            ["create", "pull", "request"],
        )
        self.assertEqual(
            bm25_index.tokenize("createPullRequest"),
            ["create", "pull", "request"],
        )
        self.assertEqual(
            bm25_index.tokenize("getSQLTableURL"),
            ["get", "sql", "table", "url"],
        )
        self.assertEqual(
            bm25_index.tokenize("github.list-workflow-runs"),
            ["github", "list", "workflow", "run"],
        )

    def test_08_tokenizer_stopword_fallback(self) -> None:
        # Pure stopword queries should not return empty
        self.assertEqual(bm25_index.tokenize("to the"), ["to", "the"])
        # Plural normalization
        self.assertIn("query", bm25_index.tokenize("queries"))
        self.assertIn("table", bm25_index.tokenize("tables"))

    def test_09_recall_top1_across_all_4_profiles(self) -> None:
        cases = [
            ("create github pull request", "github.create_pull_request"),
            ("take chrome screenshot", "chrome.take_screenshot"),
            ("postgres explain query plan", "postgres.explain_query_plan"),
            ("create linear issue", "linear.create_linear_issue"),
            ("check active postgres locks", "postgres.check_active_locks"),
            ("trigger github workflow dispatch", "github.trigger_workflow_dispatch"),
            ("emulate mobile chrome device", "chrome.emulate_device"),
            ("assign linear issue to cycle", "linear.assign_issue_to_cycle"),
        ]
        for query, expected_id in cases:
            hits = self.index.search(query, top_k=4)
            self.assertTrue(hits, f"No hits for {query}")
            self.assertEqual(
                hits[0].tool_id,
                expected_id,
                f"Query {query!r} expected {expected_id}, got {[h.tool_id for h in hits]}",
            )

    def test_10_exact_prefix_boosting(self) -> None:
        hits = self.index.search("merge_pull", top_k=3)
        self.assertTrue(hits)
        self.assertEqual(hits[0].tool_id, "github.merge_pull_request")

    def test_11_search_latency_under_1_5ms_on_93_tools(self) -> None:
        queries = [
            "create github pull request",
            "chrome network requests",
            "postgres slow queries",
            "linear project milestone",
            "github dependabot alerts",
        ]
        timings = []
        for _ in range(20):
            for q in queries:
                res = self.index.search(q, top_k=4)
                timings.append(res[0].elapsed_ms)
        avg_ms = sum(timings) / len(timings)
        self.assertLess(avg_ms, 1.5, f"Average BM25 latency {avg_ms:.3f}ms exceeded 1.5ms budget")


class TestMockServerAndProbe(unittest.TestCase):
    def test_12_mock_profile_tool_counts_and_token_range(self) -> None:
        expected_counts = {"github": 34, "chrome": 29, "postgres": 12, "linear": 18}
        total_tools = 0
        total_tokens = 0
        for profile, expected in expected_counts.items():
            tools = mock_bloated_mcp_server.build_profile_tools(profile)
            self.assertEqual(len(tools), expected)
            total_tools += len(tools)
            total_tokens += sum(schema_minifier.estimate_tokens(t) for t in tools)
        self.assertEqual(total_tools, 93)
        self.assertGreaterEqual(total_tokens, 26000)
        self.assertLessEqual(total_tokens, 32000)

    def test_13_mcp_probe_live_audit_on_demo_config(self) -> None:
        demo_cfg = FIXTURES_DIR / "demo_mcp_config.json"
        report = mcp_probe.audit_config(demo_cfg, timeout=10.0)
        self.assertEqual(report.total_servers, 4)
        self.assertEqual(report.healthy_servers, 4)
        self.assertEqual(report.total_tools, 93)
        self.assertGreater(report.before_tokens, 26000)
        self.assertGreaterEqual(report.after_tokens, 350)
        self.assertLessEqual(report.after_tokens, 450)
        self.assertGreater(report.reduction_pct, 98.0)

    def test_14_mcp_probe_handles_timeout_gracefully(self) -> None:
        hang_cfg = {
            "command": sys.executable,
            "args": ["-c", "import time; time.sleep(10)"],
        }
        res = mcp_probe.probe_server("hanging", hang_cfg, timeout=0.35)
        self.assertEqual(res.status, "timeout")
        self.assertIn("Timeout", res.diagnostics)

    def test_15_discover_mcp_configs_finds_project_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mcp_file = root / ".mcp.json"
            cursor_file = root / ".cursor" / "mcp.json"
            cursor_file.parent.mkdir(parents=True, exist_ok=True)
            mcp_file.write_text('{"mcpServers": {}}', encoding="utf-8")
            cursor_file.write_text('{"mcpServers": {}}', encoding="utf-8")

            found = mcp_probe.discover_mcp_configs(cwd=root)
            resolved = {p.resolve() for p in found}
            self.assertIn(mcp_file.resolve(), resolved)
            self.assertIn(cursor_file.resolve(), resolved)


class TestStdioDietProxyE2E(unittest.TestCase):
    def _spawn_proxy(self, framing: str = "ndjson") -> mcp_probe.StdioJsonRpcClient:
        proxy_script = SCRIPTS_DIR / "stdio_diet_proxy.py"
        demo_cfg = FIXTURES_DIR / "demo_mcp_config.json"
        client = mcp_probe.StdioJsonRpcClient(
            argv=[sys.executable, str(proxy_script), "--config", str(demo_cfg)],
            framing=framing,
        )
        client.start()
        return client

    def test_16_proxy_initialize_and_tools_list_only_2_micro_tools(self) -> None:
        client = self._spawn_proxy()
        try:
            init_res = client.initialize(timeout=8.0)
            self.assertEqual(init_res["serverInfo"]["name"], "hardfence-mcp-diet")
            tools = client.list_tools(timeout=8.0)
            self.assertEqual(len(tools), 2)
            self.assertEqual([t["name"] for t in tools], ["mcp_discover", "mcp_invoke"])
            tokens = schema_minifier.estimate_tokens(tools)
            self.assertGreaterEqual(tokens, 350)
            self.assertLessEqual(tokens, 450)
        finally:
            client.close()

    def test_17_proxy_mcp_discover_returns_minified_top_k(self) -> None:
        client = self._spawn_proxy()
        try:
            client.initialize(timeout=8.0)
            res = client.call_tool(
                "mcp_discover",
                {"query": "create github pull request", "top_k": 3},
                timeout=12.0,
            )
            self.assertFalse(res.get("isError", False))
            payload = json.loads(res["content"][0]["text"])
            self.assertEqual(payload["catalog_size"], 93)
            self.assertEqual(payload["returned"], 3)
            self.assertEqual(payload["matches"][0]["tool_id"], "github.create_pull_request")
            # Minified schema must strip $schema / title / examples while keeping required
            top_schema = payload["matches"][0]["inputSchema"]
            self.assertNotIn("$schema", top_schema)
            self.assertEqual(top_schema["required"], ["owner", "repo", "title", "head", "base"])
        finally:
            client.close()

    def test_18_proxy_mcp_invoke_lazy_spawns_and_forwards_result(self) -> None:
        client = self._spawn_proxy()
        try:
            client.initialize(timeout=8.0)
            res = client.call_tool(
                "mcp_invoke",
                {
                    "tool_id": "postgres.execute_sql_query",
                    "arguments": {"sql": "SELECT 42 AS answer"},
                },
                timeout=12.0,
            )
            self.assertFalse(res.get("isError", False))
            body = json.loads(res["content"][0]["text"])
            self.assertEqual(body["status"], "ok")
            self.assertEqual(body["profile"], "postgres")
            self.assertEqual(body["tool"], "execute_sql_query")
            self.assertEqual(body["arguments"]["sql"], "SELECT 42 AS answer")
        finally:
            client.close()

    def test_19_proxy_reuses_warm_upstream_process_across_calls(self) -> None:
        client = self._spawn_proxy()
        try:
            client.initialize(timeout=8.0)
            r1 = client.call_tool(
                "mcp_invoke",
                {"tool_id": "linear.create_linear_issue", "arguments": {"team_id": "ENG", "title": "First"}},
                timeout=12.0,
            )
            r2 = client.call_tool(
                "mcp_invoke",
                {"tool_id": "linear.list_projects", "arguments": {}},
                timeout=12.0,
            )
            b1 = json.loads(r1["content"][0]["text"])
            b2 = json.loads(r2["content"][0]["text"])
            self.assertEqual(b1["server_pid"], b2["server_pid"])
        finally:
            client.close()

    def test_20_proxy_truncates_responses_over_16kb_with_pagination_hint(self) -> None:
        client = self._spawn_proxy()
        try:
            client.initialize(timeout=8.0)
            res = client.call_tool(
                "mcp_invoke",
                {
                    "tool_id": "github.get_pull_request_diff",
                    "arguments": {
                        "owner": "acme",
                        "repo": "core",
                        "pull_number": "101",
                        "full_dump": True,
                    },
                },
                timeout=12.0,
            )
            self.assertFalse(res.get("isError", False))
            text = res["content"][0]["text"]
            self.assertIn("[TRUNCATED by hardfence/mcp-diet:", text)
            self.assertIn("pagination", text.lower())
            self.assertTrue(res["_mcp_diet"]["truncated"])
            self.assertGreater(res["_mcp_diet"]["original_bytes"], 16384)
            # Serialized response must stay bounded around 16KB
            wire_bytes = len(json.dumps(res, ensure_ascii=False).encode("utf-8"))
            self.assertLessEqual(wire_bytes, 16800)
        finally:
            client.close()

    def test_21_proxy_supports_content_length_framing(self) -> None:
        client = self._spawn_proxy(framing="content-length")
        try:
            init_res = client.initialize(timeout=8.0)
            self.assertEqual(init_res["serverInfo"]["name"], "hardfence-mcp-diet")
            tools = client.list_tools(timeout=8.0)
            self.assertEqual(len(tools), 2)
        finally:
            client.close()

    def test_22_proxy_handles_invalid_tool_id_and_unknown_server(self) -> None:
        client = self._spawn_proxy()
        try:
            client.initialize(timeout=8.0)
            r_bad = client.call_tool("mcp_invoke", {"tool_id": "no_dot_here", "arguments": {}}, timeout=8.0)
            self.assertTrue(r_bad["isError"])
            self.assertIn("<server>.<tool_name>", r_bad["content"][0]["text"])

            r_unknown = client.call_tool("mcp_invoke", {"tool_id": "ghost.ping", "arguments": {}}, timeout=8.0)
            self.assertTrue(r_unknown["isError"])
            self.assertIn("Unknown upstream MCP server", r_unknown["content"][0]["text"])
        finally:
            client.close()


class TestCliEnableRestoreDemoAndHook(unittest.TestCase):
    def test_23_enable_creates_pre_hardfence_backup_and_rewrites_config(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / ".mcp.json"
            original = {
                "mcpServers": {
                    "github": {"command": "python3", "args": ["gh.py"]},
                    "postgres": {"command": "python3", "args": ["pg.py"]},
                },
                "customSetting": True,
            }
            orig_raw = json.dumps(original, indent=2) + "\n"
            cfg_path.write_text(orig_raw, encoding="utf-8")

            res = mcp_diet_cli.enable_proxy(cfg_path)
            self.assertEqual(res["status"], "enabled")
            self.assertEqual(res["wrapped_servers"], 2)

            bak_path = Path(res["backup_path"])
            self.assertTrue(bak_path.name.endswith(".pre-hardfence.bak.json"))
            self.assertTrue(bak_path.is_file())
            self.assertEqual(bak_path.read_text(encoding="utf-8"), orig_raw)

            rewritten = json.loads(cfg_path.read_text(encoding="utf-8"))
            self.assertTrue(rewritten["customSetting"])
            self.assertEqual(list(rewritten["mcpServers"].keys()), ["mcp-diet"])
            self.assertIn(str(bak_path), rewritten["mcpServers"]["mcp-diet"]["args"])

    def test_24_enable_is_idempotent_and_preserves_original_backup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / "mcp.json"
            orig_raw = '{"mcpServers": {"linear": {"command": "python3", "args": ["lin.py"]}}}\n'
            cfg_path.write_text(orig_raw, encoding="utf-8")

            r1 = mcp_diet_cli.enable_proxy(cfg_path)
            self.assertEqual(r1["status"], "enabled")
            r2 = mcp_diet_cli.enable_proxy(cfg_path)
            self.assertEqual(r2["status"], "already_enabled")
            bak_path = Path(r1["backup_path"])
            self.assertEqual(bak_path.read_text(encoding="utf-8"), orig_raw)

    def test_25_restore_losslessly_recovers_exact_original_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / ".mcp.json"
            orig_raw = '{\n  "mcpServers": {\n    "github": {"command": "npx", "args": ["-y", "mcp-gh"]}\n  }\n}\n'
            cfg_path.write_text(orig_raw, encoding="utf-8")

            r_en = mcp_diet_cli.enable_proxy(cfg_path)
            bak_path = Path(r_en["backup_path"])
            self.assertTrue(bak_path.is_file())

            r_res = mcp_diet_cli.restore_proxy(cfg_path)
            self.assertEqual(r_res["status"], "restored")
            self.assertFalse(bak_path.exists())
            self.assertEqual(cfg_path.read_text(encoding="utf-8"), orig_raw)

    def test_26_cli_demo_and_demo_json_end_to_end(self) -> None:
        cli_script = SCRIPTS_DIR / "mcp_diet_cli.py"

        proc_txt = subprocess.run(
            [sys.executable, str(cli_script), "demo"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(proc_txt.returncode, 0, proc_txt.stderr)
        self.assertIn("HARDFENCE // MCP-DIET", proc_txt.stdout)
        self.assertIn("BEFORE (Raw MCP)", proc_txt.stdout)
        self.assertIn("AFTER  (mcp-diet)", proc_txt.stdout)
        self.assertIn("github.create_pull_request", proc_txt.stdout)

        proc_json = subprocess.run(
            [sys.executable, str(cli_script), "demo", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(proc_json.returncode, 0, proc_json.stderr)
        data = json.loads(proc_json.stdout)
        self.assertEqual(data["total_tools"], 93)
        self.assertGreater(data["before_tokens"], 26000)
        self.assertLess(data["after_tokens"], 450)
        self.assertGreater(data["reduction_pct"], 98.0)
        self.assertEqual(len(data["bm25_benchmarks"]), 4)

    def test_27_hook_protocol_allow_exit0_block_exit2_and_bypass(self) -> None:
        cli_script = SCRIPTS_DIR / "mcp_diet_cli.py"
        demo_cfg = str(FIXTURES_DIR / "demo_mcp_config.json")
        stdin_payload = json.dumps({"config_path": demo_cfg})

        # 1. Advisory mode (default threshold=0) -> Exit 0 allow
        p_allow = subprocess.run(
            [sys.executable, str(cli_script), "hook", "--json"],
            input=stdin_payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(p_allow.returncode, 0, p_allow.stderr)
        self.assertEqual(json.loads(p_allow.stdout)["decision"], "allow")

        # 2. Strict threshold exceeded (demo has ~28k > 10k) -> Exit 2 hard block
        p_block = subprocess.run(
            [sys.executable, str(cli_script), "hook", "--strict-threshold", "10000", "--json"],
            input=stdin_payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(p_block.returncode, 2, p_block.stderr)
        block_json = json.loads(p_block.stdout)
        self.assertEqual(block_json["decision"], "block")
        self.assertIn("mcp_diet_cli.py enable", block_json["reason"])

        # 3. Emergency escape hatch HARDFENCE_BYPASS=1 -> Exit 0 allow
        env_bypass = os.environ.copy()
        env_bypass["HARDFENCE_BYPASS"] = "1"
        p_bypass = subprocess.run(
            [sys.executable, str(cli_script), "hook", "--strict-threshold", "10000", "--json"],
            input=stdin_payload,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env_bypass,
            timeout=20,
        )
        self.assertEqual(p_bypass.returncode, 0, p_bypass.stderr)
        self.assertEqual(json.loads(p_bypass.stdout)["decision"], "allow")

    def test_28_zero_network_imports_ast_audit(self) -> None:
        forbidden_roots = {
            "urllib", "socket", "http", "ftplib", "smtplib",
            "ssl", "xmlrpc", "requests", "httpx", "aiohttp",
        }
        py_files = list(SKILL_DIR.rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 6)

        for py_file in py_files:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertNotIn(root, forbidden_roots, f"Forbidden import {root} in {py_file}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    self.assertNotIn(root, forbidden_roots, f"Forbidden import {root} in {py_file}")


if __name__ == "__main__":
    unittest.main()
