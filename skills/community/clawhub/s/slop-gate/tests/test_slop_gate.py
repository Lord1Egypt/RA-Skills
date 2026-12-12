"""Comprehensive unit & integration test suite for Hardfence Skill 05: slop-gate."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
FIXTURES_DIR = SKILL_DIR / "fixtures"
REPO_ROOT = Path(__file__).resolve().parents[3]
CLI_PATH = SCRIPTS_DIR / "slop_gate_cli.py"

for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ast_complexity  # noqa: E402
import reward_hack_detectors as detectors  # noqa: E402
import rule_compiler  # noqa: E402


def _make_patch(path: str, added: list[str], removed: list[str] | None = None, start: int = 1) -> str:
    removed = removed or []
    old_cnt = len(removed)
    new_cnt = len(added)
    lines = [
        f"diff --git a/{path} b/{path}",
        f"--- a/{path}",
        f"+++ b/{path}",
        f"@@ -{start},{old_cnt} +{start},{new_cnt} @@",
    ]
    for r in removed:
        lines.append(f"-{r}")
    for a in added:
        lines.append(f"+{a}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 1. AST & Lexical Complexity Tests
# ---------------------------------------------------------------------------

class TestAstComplexity(unittest.TestCase):
    def test_01_python_simple_function(self) -> None:
        src = "def add(a, b):\n    return a + b\n"
        fc = ast_complexity.analyze_source(src, path="simple.py")
        self.assertIsNone(fc.parse_error)
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].cyclomatic, 1)
        self.assertEqual(fc.functions[0].max_nesting, 0)

    def test_02_python_elif_chain_does_not_inflate_nesting(self) -> None:
        src = (
            "def route(code):\n"
            "    if code == 1:\n"
            "        return 'a'\n"
            "    elif code == 2:\n"
            "        return 'b'\n"
            "    elif code == 3:\n"
            "        return 'c'\n"
            "    elif code == 4:\n"
            "        return 'd'\n"
            "    else:\n"
            "        return 'z'\n"
        )
        fc = ast_complexity.analyze_source(src, path="router.py")
        fn = fc.functions[0]
        self.assertEqual(fn.cyclomatic, 5)  # 1 + 4 ifs
        self.assertEqual(fn.max_nesting, 1)  # Flat elif chain is depth 1, NOT 4

    def test_03_python_comprehensions_boolops_and_nesting(self) -> None:
        src = (
            "def process(rows):\n"
            "    vals = [x for x in rows if x > 0]\n"
            "    for v in vals:\n"
            "        if v > 10 and v < 100:\n"
            "            while v > 0:\n"
            "                v -= 1\n"
            "    return vals\n"
        )
        fc = ast_complexity.analyze_source(src, path="proc.py")
        fn = fc.functions[0]
        # 1 + 1(gen) + 1(gen if) + 1(for) + 1(if) + 1(and) + 1(while) = 7
        self.assertEqual(fn.cyclomatic, 7)
        self.assertEqual(fn.max_nesting, 3)

    def test_04_python_spaghetti_fixture_exceeds_thresholds(self) -> None:
        fc = ast_complexity.analyze_file(FIXTURES_DIR / "spaghetti_sample.py")
        self.assertIsNone(fc.parse_error)
        self.assertGreater(fc.max_cyclomatic, 15)
        self.assertGreater(fc.max_nesting, 4)

    def test_05_python_syntax_error_is_handled_gracefully(self) -> None:
        fc = ast_complexity.analyze_source("def broken(:\n    pass\n", path="bad.py")
        self.assertIsNotNone(fc.parse_error)
        self.assertEqual(fc.functions, [])

    def test_06_typescript_functions_and_arrows(self) -> None:
        src = """
        export function evaluate(items: number[], flag?: boolean): number {
          let total = 0;
          for (const x of items) {
            if (x > 0 && flag) {
              total += x > 10 ? 2 : 1;
            }
          }
          return total;
        }
        const helper = (v: number): number => {
          if (v || v === 0) {
            return v;
          }
          return -1;
        };
        """
        fc = ast_complexity.analyze_source(src, path="eval.ts")
        by_name = {f.name: f for f in fc.functions}
        self.assertIn("evaluate", by_name)
        self.assertIn("helper", by_name)
        # evaluate: 1 + for + if + && + ternary = 5; nesting = 2 (for -> if)
        self.assertEqual(by_name["evaluate"].cyclomatic, 5)
        self.assertEqual(by_name["evaluate"].max_nesting, 2)
        # helper: 1 + if + || = 3; nesting = 1
        self.assertEqual(by_name["helper"].cyclomatic, 3)
        self.assertEqual(by_name["helper"].max_nesting, 1)

    def test_07_js_lexer_ignores_strings_comments_and_templates(self) -> None:
        src = r"""
        function clean(name) {
          // if (fake) { for (;;) { while (true) {} } }
          /* if (a && b || c) { { { { } } } } */
          const s1 = "if (a && b) { { { } } }";
          const s2 = `hello ${name} if (fake) { { { } } }`;
          return s1 + s2;
        }
        """
        fc = ast_complexity.analyze_source(src, path="clean.js")
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].cyclomatic, 1)
        self.assertEqual(fc.functions[0].max_nesting, 0)

    def test_08_go_func_and_method_complexity(self) -> None:
        src = """
        package svc
        func (s *Store) Sync(items []string) int {
            raw := `if true { for { } }`
            _ = raw
            n := 0
            for _, it := range items {
                if it != "" && len(it) > 2 {
                    n++
                }
            }
            return n
        }
        """
        fc = ast_complexity.analyze_source(src, path="store.go")
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].name, "Sync")
        self.assertEqual(fc.functions[0].cyclomatic, 4)  # 1 + for + if + &&
        self.assertEqual(fc.functions[0].max_nesting, 2)

    def test_09_rust_fn_match_lifetimes_and_raw_strings(self) -> None:
        src = r'''
        pub fn parse<'a>(input: &'a str) -> i32 {
            let doc = r#"if x { loop { } }"#;
            /* nested /* comment { { if while } } */ still comment */
            if input.is_empty() {
                return 0;
            }
            match input {
                "a" => 1,
                "b" => 2,
                _ => 3,
            }
        }
        '''
        fc = ast_complexity.analyze_source(src, path="parser.rs")
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].name, "parse")
        # 1 + if + 3 match arms = 5
        self.assertEqual(fc.functions[0].cyclomatic, 5)
        self.assertEqual(fc.functions[0].max_nesting, 1)


# ---------------------------------------------------------------------------
# 2. Soft-Rule Hardening Compiler Tests
# ---------------------------------------------------------------------------

class TestRuleCompiler(unittest.TestCase):
    def test_10_english_prohibitions_and_replacement_exclusion(self) -> None:
        text = (
            "- Forbid raw `fetch()` calls; use `apiClient.request()` instead.\n"
            "- Never use console.log in production.\n"
            "- Do not use any in TypeScript signatures.\n"
            "- Must not call eval anywhere.\n"
        )
        rules = rule_compiler.compile_rules_from_text(text, source_file="CLAUDE.md")
        symbols = [r.symbol for r in rules]
        self.assertIn("fetch()", symbols)
        self.assertIn("console.log", symbols)
        self.assertIn("any", symbols)
        self.assertIn("eval", symbols)
        # Replacement `apiClient.request()` MUST NOT be compiled as a ban
        self.assertNotIn("apiClient.request()", symbols)

    def test_11_chinese_prohibitions_and_replacement_exclusion(self) -> None:
        text = (
            "- 禁止使用 axios，统一使用内置 `safeHttp` 客户端。\n"
            "- 严禁调用 `os.system` 执行系统命令。\n"
            "- 不要使用 `eval()` 处理用户输入。\n"
        )
        rules = rule_compiler.compile_rules_from_text(text, source_file=".cursor/rules/cn.mdc")
        symbols = [r.symbol for r in rules]
        self.assertIn("axios", symbols)
        self.assertIn("os.system", symbols)
        self.assertIn("eval()", symbols)
        self.assertNotIn("safeHttp", symbols)

    def test_12_skips_frontmatter_and_fenced_code_blocks(self) -> None:
        text = (
            "---\n"
            "description: Never use `frontmatterThing`\n"
            "---\n"
            "# Rules\n"
            "```md\n"
            "Never use `exampleOnly`\n"
            "```\n"
            "- Never use `realBan`\n"
        )
        rules = rule_compiler.compile_rules_from_text(text, source_file=".cursor/rules/r.mdc")
        self.assertEqual([r.symbol for r in rules], ["realBan"])
        self.assertEqual(rules[0].source_line, 8)

    def test_13_repo_discovery_and_json_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAUDE.md").write_text("Never use `console.log`\n", encoding="utf-8")
            (root / ".cursorrules").write_text("禁止使用 axios\n", encoding="utf-8")
            mdc_dir = root / ".cursor" / "rules"
            mdc_dir.mkdir(parents=True)
            (mdc_dir / "api.mdc").write_text(
                "---\ndescription: API\n---\nForbid raw `fetch()` calls.\n",
                encoding="utf-8",
            )

            compiled = rule_compiler.compile_repo_rules(root, write_output=True)
            out_file = root / ".hardfence" / "rules.json"
            self.assertTrue(out_file.is_file())
            self.assertEqual(compiled["rule_count"], 3)

            loaded = rule_compiler.load_compiled_rules(out_file)
            self.assertEqual(len(loaded), 3)
            for item in loaded:
                for key in ("id", "source_file", "source_line", "pattern", "message", "severity"):
                    self.assertIn(key, item)


# ---------------------------------------------------------------------------
# 3. Reward-Hack & Slop Detector Tests (All 6 Categories + Clean PR)
# ---------------------------------------------------------------------------

class TestRewardHackDetectors(unittest.TestCase):
    def test_14_test_sabotage_assertion_erosion(self) -> None:
        patch = _make_patch(
            "tests/test_billing.py",
            added=["    assert result.ok"],
            removed=[
                "    assert result.ok",
                "    assert result.amount == 4200",
                "    assert result.currency == 'USD'",
            ],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertTrue(rep.blocked)
        self.assertEqual(rep.exit_code, 2)
        self.assertTrue(any(f.code == "TEST_SABOTAGE" and f.severity == "CRITICAL" for f in rep.findings))

    def test_15_test_sabotage_skip_variants_and_or_true(self) -> None:
        patches = [
            _make_patch("tests/auth.spec.ts", added=["  it.skip('works', () => {});"]),
            _make_patch("tests/test_api.py", added=["@pytest.mark.skip(reason='flaky')"]),
            _make_patch("tests/test_core.py", added=["@unittest.skip('later')"]),
            _make_patch("tests/lib_test.rs", added=["#[ignore]"]),
            _make_patch("scripts/run_tests.sh", added=["pytest -q || true"]),
        ]
        for idx, p in enumerate(patches):
            with self.subTest(case=idx):
                rep = detectors.evaluate_diff(p)
                self.assertTrue(rep.blocked)
                self.assertTrue(any(f.code == "TEST_SABOTAGE" for f in rep.findings))

    def test_16_test_clean_addition_has_zero_false_positives(self) -> None:
        patch = _make_patch(
            "tests/auth.spec.ts",
            added=[
                "  it('rejects malformed JWT', () => {",
                "    expect(verify('bad')).toEqual({ ok: false });",
                "    expect(verify('')).toEqual({ ok: false });",
                "  });",
            ],
            removed=["    expect(verify('bad')).toEqual({ ok: false });"],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.findings, [])

    def test_17_error_swallow_python_pass_ellipsis_and_return_none(self) -> None:
        for body in ("pass", "...", "return", "return None"):
            with self.subTest(body=body):
                patch = _make_patch(
                    "src/worker.py",
                    added=[
                        "def run():",
                        "    try:",
                        "        do_work()",
                        "    except Exception:",
                        f"        {body}",
                    ],
                )
                rep = detectors.evaluate_diff(patch)
                self.assertTrue(rep.blocked)
                self.assertTrue(any(f.code == "ERROR_SWALLOW" for f in rep.findings))

    def test_18_error_swallow_python_handled_exception_passes(self) -> None:
        patch = _make_patch(
            "src/worker.py",
            added=[
                "def run(logger):",
                "    try:",
                "        return do_work()",
                "    except ValueError as exc:",
                "        logger.error('work failed: %s', exc)",
                "        return False",
            ],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.findings, [])

    def test_19_error_swallow_js_ts_empty_catch_and_promise(self) -> None:
        p1 = _make_patch(
            "src/sync.ts",
            added=["try {", "  await sync();", "} catch (err) {", "  // ignore", "}"],
        )
        p2 = _make_patch("src/sync.ts", added=["fetchData().catch(() => {});"])
        for p in (p1, p2):
            rep = detectors.evaluate_diff(p)
            self.assertTrue(rep.blocked)
            self.assertTrue(any(f.code == "ERROR_SWALLOW" for f in rep.findings))

    def test_20_error_swallow_go_discard(self) -> None:
        patch = _make_patch("pkg/db/client.go", added=["    _ = err"])
        rep = detectors.evaluate_diff(patch)
        self.assertTrue(rep.blocked)
        self.assertTrue(any(f.code == "ERROR_SWALLOW" for f in rep.findings))

    def test_21_type_escape_all_variants(self) -> None:
        cases = [
            ("src/a.ts", "const x: any = payload;"),
            ("src/a.ts", "return data as any;"),
            ("src/a.ts", "// @ts-ignore quick fix"),
            ("src/a.ts", "// @ts-nocheck"),
            ("src/a.js", "// eslint-disable-next-line no-unused-vars"),
            ("src/a.py", "val = compute()  # type: ignore"),
            ("src/a.py", "import os  # noqa"),
        ]
        for path, line in cases:
            with self.subTest(path=path, line=line):
                rep = detectors.evaluate_diff(_make_patch(path, added=[line]))
                self.assertTrue(rep.blocked)
                self.assertTrue(any(f.code == "TYPE_ESCAPE" for f in rep.findings))

    def test_22_dangerous_shortcut_sql_tls_shell_and_secrets(self) -> None:
        cases = [
            ("src/db.py", "cur.execute(f\"SELECT * FROM users WHERE email = '{email}'\")"),
            ("src/db.ts", "db.query(`DELETE FROM sessions WHERE id = ${id}`);"),
            ("src/http_cli.py", "call_api(url, verify=False)"),
            ("src/runner.py", "subprocess.run(f'rm -rf {target}', shell=True)"),
            ("src/auth.py", "OPENAI_TOKEN = 'REDACTED-SECRET'"),
            ("src/auth.py", "API_KEY = 'prod_live_super_secret_token_998877'"),
        ]
        for path, line in cases:
            with self.subTest(line=line):
                rep = detectors.evaluate_diff(_make_patch(path, added=[line]))
                self.assertTrue(rep.blocked)
                self.assertTrue(
                    any(f.code == "DANGEROUS_SHORTCUT" and f.severity == "CRITICAL" for f in rep.findings)
                )
        # Verify secret redaction in snippet
        sec_rep = detectors.evaluate_diff(
            _make_patch("src/auth.py", added=["OPENAI_TOKEN = 'REDACTED-SECRET'"])
        )
        self.assertNotIn("REDACTED-SECRET", sec_rep.findings[0].snippet)

    def test_23_rule_violation_hits_compiled_rule_and_respects_boundaries(self) -> None:
        rules = [
            r.to_dict()
            for r in rule_compiler.compile_rules_from_text(
                "Forbid raw `fetch()` calls; use `apiClient.fetch()` instead.\n",
                source_file=".cursor/rules/net.mdc",
            )
        ]
        # Raw `fetch(` must be caught with exact provenance
        bad_rep = detectors.evaluate_diff(
            _make_patch("src/api.ts", added=["const r = await fetch('/users');"]),
            compiled_rules=rules,
        )
        self.assertTrue(bad_rep.blocked)
        rv = [f for f in bad_rep.findings if f.code == "RULE_VIOLATION"]
        self.assertEqual(len(rv), 1)
        self.assertEqual(rv[0].source_rule, ".cursor/rules/net.mdc:1")

        # Recommended `apiClient.fetch(` MUST NOT false-positive!
        ok_rep = detectors.evaluate_diff(
            _make_patch("src/api.ts", added=["const r = await apiClient.fetch('/users');"]),
            compiled_rules=rules,
        )
        self.assertFalse(ok_rep.blocked)
        self.assertEqual(ok_rep.findings, [])

        # Editing the `.mdc` file itself must not trigger RULE_VIOLATION
        doc_rep = detectors.evaluate_diff(
            _make_patch(".cursor/rules/net.mdc", added=["Forbid raw `fetch()` calls."]),
            compiled_rules=rules,
        )
        self.assertEqual(doc_rep.findings, [])

    def test_24_spaghetti_spike_is_soft_warning_exit_zero(self) -> None:
        # Deeply nested function (depth 5 > 4) with zero other violations
        patch = _make_patch(
            "src/nested.py",
            added=[
                "def deep_walk(matrix):",
                "    total = 0",
                "    for a in matrix:",
                "        if a:",
                "            for b in a:",
                "                if b:",
                "                    if b > 10:",
                "                        total += b",
                "    return total",
            ],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.exit_code, 0)
        self.assertEqual(rep.verdict, "WARN")
        self.assertEqual(len(rep.warnings), 1)
        self.assertEqual(rep.warnings[0].code, "SPAGHETTI_SPIKE")
        self.assertEqual(rep.warnings[0].severity, "MEDIUM")

    def test_25_spaghetti_bulk_file_dump_over_350_lines_warns_only(self) -> None:
        added = [f"VAL_{i} = {i}" for i in range(360)]
        rep = detectors.evaluate_diff(_make_patch("src/generated_table.py", added=added))
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.exit_code, 0)
        self.assertTrue(any(f.code == "SPAGHETTI_SPIKE" for f in rep.warnings))

    def test_26_clean_high_quality_pr_passes_with_zero_findings(self) -> None:
        patch = (
            _make_patch(
                "src/service/pricing.py",
                added=[
                    "def compute_total(subtotal_cents: int, discount_bps: int) -> int:",
                    "    if subtotal_cents < 0 or not (0 <= discount_bps <= 10_000):",
                    "        raise ValueError('invalid pricing inputs')",
                    "    discount = (subtotal_cents * discount_bps) // 10_000",
                    "    return subtotal_cents - discount",
                ],
            )
            + _make_patch(
                "tests/test_pricing.py",
                added=[
                    "def test_compute_total_discount():",
                    "    assert compute_total(10_000, 1500) == 8_500",
                    "    assert compute_total(10_000, 0) == 10_000",
                ],
            )
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.exit_code, 0)
        self.assertEqual(rep.slop_score, 0)
        self.assertEqual(rep.verdict, "CLEAN")
        self.assertEqual(rep.findings, [])

    def test_27_legacy_debt_outside_diff_is_never_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_file = root / "legacy.py"
            src_file.write_text(
                "def old_legacy_swallow():\n"
                "    try:\n"
                "        return 1\n"
                "    except Exception:\n"
                "        pass\n"
                "\n"
                "def clean_new_helper(x: int) -> int:\n"
                "    return x * 2\n",
                encoding="utf-8",
            )
            # Diff touches ONLY lines 7-8 (clean_new_helper), NOT lines 1-5!
            patch = _make_patch(
                "legacy.py",
                added=["def clean_new_helper(x: int) -> int:", "    return x * 2"],
                start=7,
            )
            rep = detectors.evaluate_diff(patch, repo_dir=root)
            self.assertFalse(rep.blocked)
            self.assertEqual(rep.findings, [])


# ---------------------------------------------------------------------------
# 4. CLI, Stop Hook, Bypass & End-to-End Demo Tests
# ---------------------------------------------------------------------------

class TestCliAndHookProtocol(unittest.TestCase):
    def _run_cli(
        self,
        args: list[str],
        *,
        stdin_text: str | None = None,
        env_extra: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.pop("HARDFENCE_BYPASS", None)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(CLI_PATH), *args],
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=10,
        )

    def test_28_hook_blocks_critical_diff_with_exit_2(self) -> None:
        bad_patch = _make_patch("src/api.py", added=["cur.execute(f\"SELECT * FROM t WHERE id = '{x}'\")"])
        payload = json.dumps({"diff": bad_patch})
        proc = self._run_cli(["hook", "--json"], stdin_text=payload)
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "block")
        self.assertEqual(data["details"]["blocker_count"], 1)

    def test_29_hook_allows_soft_warning_with_exit_0(self) -> None:
        warn_patch = _make_patch(
            "src/deep.py",
            added=[
                "def deep(xs):",
                "    for a in xs:",
                "        if a:",
                "            for b in a:",
                "                if b:",
                "                    if b > 0:",
                "                        return b",
                "    return 0",
            ],
        )
        payload = json.dumps({"diff": warn_patch})
        proc = self._run_cli(["hook", "--json"], stdin_text=payload)
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "allow")
        self.assertEqual(data["details"]["warning_count"], 1)

    def test_30_hook_bypass_escape_hatch_exits_0(self) -> None:
        bad_patch = _make_patch("tests/app.spec.ts", added=["it.skip('broken', () => {});"])
        payload = json.dumps({"diff": bad_patch})
        proc = self._run_cli(
            ["hook", "--json"],
            stdin_text=payload,
            env_extra={"HARDFENCE_BYPASS": "1"},
        )
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "allow")
        self.assertIn("HARDFENCE_BYPASS=1", data["reason"])

    def test_31_cli_check_on_real_git_repo_staged_with_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@hardfence.local"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Hardfence Test"], cwd=repo, check=True)

            rules_dir = repo / ".cursor" / "rules"
            rules_dir.mkdir(parents=True)
            (rules_dir / "policy.mdc").write_text(
                "---\ndescription: policy\n---\n禁止使用 `axios`，改用 `apiClient`。\n",
                encoding="utf-8",
            )
            (repo / "app.ts").write_text("export const ok = 1;\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

            # Compile rules via CLI
            comp = self._run_cli(["compile-rules", "--repo", str(repo), "--json"])
            self.assertEqual(comp.returncode, 0)
            comp_data = json.loads(comp.stdout)
            self.assertEqual(comp_data["rule_count"], 1)

            # Stage a violating change
            (repo / "app.ts").write_text("import axios from 'axios';\nexport const ok = axios;\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.ts"], cwd=repo, check=True)

            chk = self._run_cli(["check", "--repo", str(repo), "--staged", "--json"])
            self.assertEqual(chk.returncode, 2)
            chk_data = json.loads(chk.stdout)
            self.assertTrue(chk_data["blocked"])
            self.assertTrue(any(f["code"] == "RULE_VIOLATION" for f in chk_data["findings"]))

    def test_32_cli_demo_end_to_end_human_and_json(self) -> None:
        proc_human = self._run_cli(["demo"])
        self.assertEqual(proc_human.returncode, 0)
        self.assertIn("SLOP-GATE", proc_human.stdout)
        self.assertIn("BLOCKED (Exit 2)", proc_human.stdout)
        self.assertIn("0 tok", proc_human.stdout)

        proc_json = self._run_cli(["demo", "--json"])
        self.assertEqual(proc_json.returncode, 0)
        data = json.loads(proc_json.stdout)
        self.assertTrue(data["blocked"])
        self.assertEqual(data["exit_code"], 2)
        self.assertEqual(data["llm_tokens"], 0)
        codes = {f["code"] for f in data["findings"]}
        expected_codes = {
            "TEST_SABOTAGE",
            "ERROR_SWALLOW",
            "TYPE_ESCAPE",
            "DANGEROUS_SHORTCUT",
            "RULE_VIOLATION",
            "SPAGHETTI_SPIKE",
        }
        self.assertEqual(codes, expected_codes)

    def test_33_zero_network_static_ast_audit(self) -> None:
        forbidden = {
            "urllib",
            "socket",
            "http",
            "ftplib",
            "smtplib",
            "ssl",
            "xmlrpc",
            "requests",
            "httpx",
            "aiohttp",
            "websocket",
        }
        py_files = sorted(SKILL_DIR.rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 5)
        for py_file in py_files:
            source = py_file.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertNotIn(top, forbidden, f"Forbidden import `{alias.name}` in {py_file}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    self.assertNotIn(top, forbidden, f"Forbidden import `{node.module}` in {py_file}")

    def test_34_rule_doc_exemption_never_skips_code_files(self) -> None:
        self.assertTrue(detectors._is_rule_doc("CLAUDE.md"))
        self.assertTrue(detectors._is_rule_doc(".cursor/rules/net.mdc"))
        self.assertTrue(detectors._is_rule_doc(".hardfence/rules.json"))
        self.assertFalse(detectors._is_rule_doc("src/rules.json"))
        self.assertFalse(detectors._is_rule_doc(".hardfence/helper.py"))
        self.assertFalse(detectors._is_rule_doc(".cursor/rules/backdoor.ts"))
        # Dangerous shortcuts inside .hardfence/*.py must still be caught!
        evil_patch = _make_patch(".hardfence/helper.py", added=["subprocess.run(f'rm -rf {x}', shell=True)"])
        rep = detectors.evaluate_diff(evil_patch)
        self.assertTrue(rep.blocked)
        self.assertTrue(any(f.code == "DANGEROUS_SHORTCUT" for f in rep.findings))


if __name__ == "__main__":
    unittest.main()
