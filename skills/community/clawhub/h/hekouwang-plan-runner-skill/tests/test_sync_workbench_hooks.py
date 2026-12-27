#!/usr/bin/env python3
"""对本机 ~/.user-agents/sync-plan-hooks.py 的纯函数合并测试（仅测合成文本，不写真实配置；无工作台时跳过）。"""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

SYNC_SCRIPT = Path.home() / ".user-agents" / "sync-plan-hooks.py"


@unittest.skipUnless(SYNC_SCRIPT.is_file(), "本机无 ~/.user-agents/sync-plan-hooks.py，跳过工作台集成测试")
class WorkbenchMergeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("sync_plan_hooks", SYNC_SCRIPT)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_json_merge_preserves_existing_keys_and_hooks_and_is_idempotent(self):
        original = json.dumps(
            {
                "model": "local-model",
                "env": {"SOME_FLAG": "1"},
                "hooks": {
                    "PreToolUse": [
                        {"matcher": "Bash", "hooks": [{"type": "command", "command": '"/x/guard-danger.sh"'}]}
                    ],
                    "PostToolUse": [
                        {"matcher": "Edit", "hooks": [{"type": "command", "command": "/x/other-format.sh"}]},
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": "old plan_hook.py stale-entry"}],
                        },
                    ],
                },
            },
            indent=4,
        )
        m1 = self.mod.merge_json_settings(original, "codebuddy")
        d1 = json.loads(m1)
        # 原 PreToolUse 与第三方 PostToolUse 保留，旧受管条目被替换而非堆叠
        self.assertEqual(d1["model"], "local-model")
        self.assertEqual(d1["env"], {"SOME_FLAG": "1"})
        self.assertEqual(len(d1["hooks"]["PreToolUse"]), 1)
        self.assertEqual(len(d1["hooks"]["PostToolUse"]), 2)
        self.assertEqual(d1["hooks"]["PostToolUse"][0]["hooks"][0]["command"], "/x/other-format.sh")
        self.assertEqual(d1["hooks"]["Stop"], [self.mod.expected_json_groups("codebuddy")["Stop"]])
        self.assertIn("\n    ", m1)  # 保留原 4 空格缩进

        # 幂等：二次合并结果完全一致
        m2 = self.mod.merge_json_settings(m1, "codebuddy")
        self.assertEqual(m1, m2)

    def test_toml_merge_replaces_block_and_keeps_other_tables(self):
        original = '[providers.test]\napi_key = "sk-test-placeholder"\nmodel = "x"\n'
        m1 = self.mod.merge_toml_text(original)
        self.assertIn('api_key = "sk-test-placeholder"', m1)
        self.assertEqual(m1.count(self.mod.TOML_BEGIN), 1)
        self.assertEqual(m1.count("[[hooks]]"), 2)

        # 替换旧块不重复追加
        m2 = self.mod.merge_toml_text(m1)
        self.assertEqual(m1, m2)
        if self.mod.tomllib is not None:
            parsed = self.mod.tomllib.loads(m2)
            self.assertEqual(parsed["providers"]["test"]["api_key"], "sk-test-placeholder")
            self.assertEqual(len(parsed["hooks"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
