#!/usr/bin/env python3
"""plan_hook.py 与 harness_plan_gate.sh 集成测试（全部使用临时目录，不触碰真实宿主配置）。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
HOOK = SKILL_DIR / "scripts" / "plan_hook.py"
GATE = SKILL_DIR / "scripts" / "harness_plan_gate.sh"
CHECKER = SKILL_DIR / "scripts" / "plan_check.py"

STRICT_TAG_LINE = "<!-- plan-runner: v0.5-strict -->"

HOSTS = ("kimi", "codebuddy", "qwen", "cursor", "grok", "codex")


def make_strict_plan(errors: bool = True) -> str:
    # 用合法模板再注入一处确定的结构错误（孤儿详情小节 PR007），避免依赖 PR004 哈希分支
    body = f"""# 严格测试计划
{STRICT_TAG_LINE}

| 项 | 内容 |
|---|---|
| 级别 | M |
| 状态 | 待批准 |

## 目标与边界
- 只做本计划批准项。

## 任务与审核总表

| ID | 审核项 | 状态 | 待选门禁 | 依赖 |
|---|---|---|---|---|
| W-01 | 事项一 | 待审核 | 无 | 无 |

## 审核项详情

### W-01 事项一
- 问题/目标：测试目标。
- 改动/动作：测试动作。
- 涉及：`src/a.ts`
- 验证：npm test
"""
    if errors:
        body += "\n### W-99 孤儿事项\n- 问题/目标：不在总表里。\n"
    return body


class PlanHookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.runner = self.root / ".plan-runner"
        self.plans = self.runner / "plans"
        self.plans.mkdir(parents=True)
        self.state_dir = self.root / "state"

    def tearDown(self):
        self.tmp.cleanup()

    def write_plan(self, name="2026-12-22-test.md", errors=True) -> Path:
        p = self.plans / name
        p.write_text(make_strict_plan(errors=errors), encoding="utf-8")
        return p

    def call_hook(self, event: str, host: str, payload: dict):
        r = subprocess.run(
            [sys.executable, str(HOOK), event, "--host", host, "--state-dir", str(self.state_dir)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )
        self.assertNotIn("Traceback", r.stderr, f"Hook 抛了未捕获异常: {r.stderr}")
        return r

    @staticmethod
    def is_stop_block(host: str, r: subprocess.CompletedProcess) -> bool:
        if host == "kimi":
            return r.returncode == 2 and "plan-runner 门禁" in r.stderr
        if r.returncode != 0:
            return False
        if not r.stdout.strip():
            return False
        obj = json.loads(r.stdout)
        if host == "qwen":
            return obj.get("decision") == "deny" and "plan-runner 门禁" in obj.get("reason", "")
        if host == "cursor":
            return "plan-runner 门禁" in obj.get("followup_message", "")
        return obj.get("decision") == "block" and "plan-runner 门禁" in obj.get("reason", "")

    def post_payload(self, host: str, path: Path) -> dict:
        base = {"session_id": "s1", "cwd": str(self.root), "hook_event_name": "PostToolUse"}
        if host == "grok":
            return {**base, "toolName": "write", "toolInput": {"file_path": str(path)}}
        if host == "codex":
            return {**base, "tool_name": "apply_patch", "tool_input": {"command": f"*** Update File: {path}\n@@\n-a\n+b\n"}}
        return {**base, "tool_name": "Edit", "tool_input": {"file_path": str(path)}}

    def test_non_strict_plan_never_blocked(self):
        p = self.plans / "legacy.md"
        p.write_text("# 旧格式\n| 状态 | 乱七八糟的写坏内容 |\n", encoding="utf-8")
        for host in HOSTS:
            r = self.call_hook("post", host, self.post_payload(host, p))
            self.assertEqual(r.returncode, 0)
            self.assertEqual(r.stdout.strip(), "")
            s = self.call_hook("stop", host, {"session_id": "s1", "cwd": str(self.root)})
            self.assertFalse(self.is_stop_block(host, s))

    def test_post_feedback_and_stop_block_across_all_six_hosts(self):
        for host in HOSTS:
            with self.subTest(host=host):
                p = self.write_plan(errors=True)
                self.state_dir.mkdir(parents=True, exist_ok=True)
                for f in self.state_dir.glob("*.json"):
                    f.unlink()
                r = self.call_hook("post", host, self.post_payload(host, p))
                self.assertEqual(r.returncode, 0)
                obj = json.loads(r.stdout)
                raw = r.stdout
                self.assertIn("PR007", raw)
                if host == "kimi":
                    self.assertIn("updatedToolOutput", obj["hookSpecificOutput"])
                elif host == "cursor":
                    self.assertIn("additional_context", obj)
                elif host == "codex":
                    self.assertEqual(obj["decision"], "block")
                else:
                    self.assertIn("additionalContext", obj["hookSpecificOutput"])

                s = self.call_hook("stop", host, {"session_id": "s1", "cwd": str(self.root)})
                self.assertTrue(self.is_stop_block(host, s), f"{host} stop 未按协议阻断: rc={s.returncode} out={s.stdout} err={s.stderr}")

                # 修好后 Stop 放行且不输出阻断 JSON
                self.write_plan(errors=False)
                s2 = self.call_hook("stop", host, {"session_id": "s1", "cwd": str(self.root)})
                self.assertEqual(s2.returncode, 0)
                self.assertFalse(self.is_stop_block(host, s2))

    def test_stop_native_loop_guards_allow(self):
        self.write_plan(errors=True)
        self.call_hook("post", "codex", self.post_payload("codex", self.plans / "2026-12-22-test.md"))
        r1 = self.call_hook("stop", "codex", {"session_id": "s1", "cwd": str(self.root), "stop_hook_active": True})
        self.assertEqual(r1.returncode, 0)
        self.assertEqual(r1.stdout.strip(), "")
        r2 = self.call_hook("stop", "cursor", {"session_id": "s2", "cwd": str(self.root), "loop_count": 2})
        self.assertEqual(r2.returncode, 0)
        self.assertFalse(self.is_stop_block("cursor", r2))

    def test_circuit_breaker_releases_after_max_blocks_and_recovers_on_change(self):
        # 让触碰记录先写进去（用有效 post 记录路径，但 hook 的 stop 也会查最近 20 分钟修改的文件）
        p = self.write_plan(errors=True)
        self.call_hook("post", "codebuddy", self.post_payload("codebuddy", p))
        payload = {"session_id": "s1", "cwd": str(self.root)}

        # post 即时反馈占第 1 次；第 1 次 stop 是同一指纹第 2 次，仍拦截
        b1 = self.call_hook("stop", "codebuddy", payload)
        self.assertTrue(self.is_stop_block("codebuddy", b1))

        # 第 3 次同一错误指纹（总次数超过默认上限 2）：熔断放行
        b2 = self.call_hook("stop", "codebuddy", payload)
        self.assertFalse(self.is_stop_block("codebuddy", b2))

        # 第 4 次同一指纹仍然放行（不反复骚扰）
        b3 = self.call_hook("stop", "codebuddy", payload)
        self.assertFalse(self.is_stop_block("codebuddy", b3))

        # 新增一个不同错误（不同错误集合 fingerprint）后重新允许拦截
        text = p.read_text(encoding="utf-8") + "\n### W-98 第二个孤儿\n- 问题/目标：新错误。\n"
        p.write_text(text, encoding="utf-8")
        b4 = self.call_hook("stop", "codebuddy", payload)
        self.assertTrue(self.is_stop_block("codebuddy", b4), "错误集合变化后熔断应重置")

    def test_codex_post_feedback_shares_circuit_breaker(self):
        p = self.write_plan(errors=True)
        p1 = self.call_hook("post", "codex", self.post_payload("codex", p))
        p2 = self.call_hook("post", "codex", self.post_payload("codex", p))
        p3 = self.call_hook("post", "codex", self.post_payload("codex", p))
        self.assertEqual(p1.stdout.count("PR007"), 1)
        self.assertEqual(p2.stdout.count("PR007"), 1)
        self.assertEqual(p3.stdout.strip(), "", "同一错误指纹达到上限后 PostToolUse 不应继续输出阻断")
        s = self.call_hook("stop", "codex", {"session_id": "s1", "cwd": str(self.root)})
        self.assertFalse(self.is_stop_block("codex", s), "PostToolUse 已用满上限时 Stop 不应再阻断")
        # 错误集合变化后恢复反馈/拦截
        p.write_text(p.read_text(encoding="utf-8") + "\n### W-98 第二个孤儿\n- 问题/目标：新错误。\n", encoding="utf-8")
        p4 = self.call_hook("post", "codex", self.post_payload("codex", p))
        self.assertIn("PR007", p4.stdout)

    def test_stop_fallback_catches_recently_touched_strict_plan_without_post(self):
        self.write_plan(errors=True)
        # 没有调用 post（例如子代理或通过 Bash 写入但 payload 未识别路径），但文件刚改过
        r = self.call_hook("stop", "kimi", {"session_id": "fresh", "cwd": str(self.root)})
        self.assertTrue(self.is_stop_block("kimi", r))

    def test_refresh_hash_error_in_hook_gives_hint(self):
        # 构造含过期 PR004 的 strict Plan：先 refresh 成合法，再局部手改 Prompt 正文
        p = self.plans / "hash.md"
        base = make_strict_plan(errors=False)
        prompt_block = (
            "\n## Agent 执行 Prompt\n"
            "> 来源 Plan：hash.md · 契约哈希：" + "0" * 64 + " · Prompt 生成时间：2026-12-22 12:00 · 执行模式：单 Agent\n\n"
            "```text\n执行计划\n```\n"
        )
        p.write_text(base + prompt_block, encoding="utf-8")
        r0 = subprocess.run([sys.executable, str(CHECKER), "refresh-hash", str(p)], capture_output=True, text=True)
        self.assertEqual(r0.returncode, 0, r0.stdout + r0.stderr)
        # 局部手改 Prompt 正文
        p.write_text(p.read_text(encoding="utf-8").replace("执行计划", "执行已修改计划"), encoding="utf-8")

        r = self.call_hook("post", "codex", self.post_payload("codex", p))
        self.assertIn("PR004", r.stdout)
        self.assertIn("refresh-hash", r.stdout)

    def test_relative_patch_path_resolved_against_cwd(self):
        p = self.write_plan(errors=True)
        rel = f".plan-runner/plans/{p.name}"
        payload = {
            "session_id": "s1",
            "cwd": str(self.root),
            "hook_event_name": "PostToolUse",
            "tool_name": "apply_patch",
            "tool_input": {"command": f"*** Update File: {rel}\n"},
        }
        r = self.call_hook("post", "codex", payload)
        self.assertIn("PR007", r.stdout)

    def test_broken_hook_input_fails_open(self):
        r = subprocess.run(
            [sys.executable, str(HOOK), "stop", "--host", "codex", "--state-dir", str(self.state_dir)],
            input="not-json{{{",
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0)

    def test_state_cleanup_only_removes_owned_old_state_files(self):
        p = self.write_plan(errors=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        old = time.time() - 72 * 3600
        own_old = [self.state_dir / f"sess-{i:024x}.json" for i in range(201)]
        own_fresh = self.state_dir / f"sess-{'b' * 24}.json"
        unrelated_old = [self.state_dir / f"notes-{i}.txt" for i in range(5)]
        unrelated_dir = self.state_dir / "keep-dir"
        for f in [*own_old, *unrelated_old]:
            f.write_text("x", encoding="utf-8")
            os.utime(f, (old, old))
        own_fresh.write_text("x", encoding="utf-8")
        unrelated_dir.mkdir()
        os.utime(unrelated_dir, (old, old))

        r = self.call_hook("post", "codex", self.post_payload("codex", p))
        self.assertEqual(r.returncode, 0)

        self.assertEqual([f.name for f in own_old if f.exists()], [], "超过 200 个时应清理 48 小时前的自身旧状态文件")
        self.assertTrue(own_fresh.exists(), "新的自身状态文件不应被清理")
        for f in unrelated_old:
            self.assertTrue(f.exists(), f"无关文件不应被删除: {f.name}")
        self.assertTrue(unrelated_dir.is_dir(), "目录不应被删除")

    def test_state_cleanup_skips_when_only_unrelated_files_are_many(self):
        p = self.write_plan(errors=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        old = time.time() - 72 * 3600
        own_old = self.state_dir / f"sess-{'c' * 24}.json"
        own_old.write_text("x", encoding="utf-8")
        os.utime(own_old, (old, old))
        unrelated_old = []
        for i in range(205):
            f = self.state_dir / f"data-{i}.txt"
            f.write_text("x", encoding="utf-8")
            os.utime(f, (old, old))
            unrelated_old.append(f)

        r = self.call_hook("post", "codex", self.post_payload("codex", p))
        self.assertEqual(r.returncode, 0)

        self.assertTrue(own_old.exists(), "自身状态文件不足 200 个时不触发清理")
        self.assertEqual([f.name for f in unrelated_old if not f.exists()], [])


class HarnessGateTests(unittest.TestCase):
    def test_harness_gate_script_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 1) 无 .plan-runner：跳过 exit 0
            r0 = subprocess.run(["bash", str(GATE), str(root)], capture_output=True, text=True)
            self.assertEqual(r0.returncode, 0)

            # 2) 只有旧格式破损计划 + strict-only：跳过 exit 0
            pr = root / ".plan-runner"
            plans = pr / "plans"
            plans.mkdir(parents=True)
            (plans / "legacy.md").write_text("# 旧格式破损\n无标准表\n", encoding="utf-8")
            r1 = subprocess.run(["bash", str(GATE), str(root)], capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stdout)

            # 3) --all 模式下旧格式计划报错 exit 1
            r2 = subprocess.run(["bash", str(GATE), "--all", str(root)], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 1)

            # 4) 有带 strict 标记且错误的计划：strict-only exit 1
            (plans / "strict.md").write_text(make_strict_plan(errors=True), encoding="utf-8")
            r3 = subprocess.run(["bash", str(GATE), str(root)], capture_output=True, text=True)
            self.assertEqual(r3.returncode, 1)
            self.assertIn("PR007", r3.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
