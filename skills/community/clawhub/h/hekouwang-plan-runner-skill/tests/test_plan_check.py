#!/usr/bin/env python3
"""plan_check.py 标准库 unittest 测试：覆盖正例、负例、边界、JSON 契约、stdin 与只读保证。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "scripts" / "plan_check.py"
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import plan_check  # noqa: E402


def build_review_md(rows, details, archived=None, with_prompt=True, prompt_body="") -> str:
    lines = [
        "# 测试计划",
        "",
        "| 项 | 内容 |",
        "|---|---|",
        "| 级别 | M |",
        "| 状态 | 待审核 |",
        "",
        "## 目标与边界",
        "- 版本号固定 0.2.1，不上传安装包。",
        "",
        "## 任务与审核总表",
        "",
        "| ID | 审核项 | 状态 | 待选门禁 | 依赖 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['id']} | {r['title']} | {r['status']} | {r.get('gate', '无')} | {r.get('deps', '无')} |")
    lines += ["", "## 审核项详情", ""]
    for d in details:
        lines.append(f"### {d['id']} {d['title']}")
        lines.append("")
        for body_line in d["body"]:
            lines.append(body_line)
        lines.append("")
    if archived is not None:
        lines += ["## 暂缓与已否决存档", ""]
        for d in archived:
            lines.append(f"### {d['id']} {d['title']}")
            lines.append("")
            for body_line in d["body"]:
                lines.append(body_line)
            lines.append("")
    if with_prompt:
        lines += [
            "## Agent 执行 Prompt",
            "> 来源 Plan：本文件 · Prompt 生成时间：2026-12-22 12:00 · 执行模式：单 Agent",
            "",
            "```text",
            prompt_body or "执行已批准任务",
            "```",
            "",
        ]
    return "\n".join(lines)


def base_fixture():
    rows = [
        {"id": "W-01", "title": "显示双架构哈希", "status": "已批准"},
        {"id": "W-02", "title": "修死链", "status": "待审核", "gate": "待选：A 删除/B 挂载"},
    ]
    details = [
        {"id": "W-01", "title": "显示双架构哈希", "body": ["- 改动/动作：在下载卡渲染 SHA。", "- 涉及：`apps/site/src/DownloadSection.svelte`", "- 验证：npm test"]},
        {"id": "W-02", "title": "修死链", "body": ["- 改动/动作：移除死链。", "- 涉及：`apps/site/src/content/zh.ts`", "- 验证：npm test"]},
    ]
    return rows, details


def run_cli(args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPT)] + args, capture_output=True, text=True, cwd=cwd)


class ReviewModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write_and_refresh(self, md: str, name: str = "plan.md") -> Path:
        p = self.dir / name
        p.write_text(md, encoding="utf-8")
        r = run_cli(["refresh-hash", str(p), "--json"])
        self.assertEqual(r.returncode, 0, f"refresh-hash 应成功：{r.stdout}\n{r.stderr}")
        return p

    def check_codes(self, p: Path):
        r = run_cli(["check", str(p), "--json"])
        self.assertIn(r.returncode, (0, 1), r.stderr)
        payload = json.loads(r.stdout)
        return payload, [f for f in payload["findings"] if f["severity"] == "error"]

    def test_valid_baseline_and_check_is_readonly(self):
        rows, details = base_fixture()
        md = build_review_md(rows, details, prompt_body="执行 W-01")
        p = self.write_and_refresh(md)
        before_bytes = p.read_bytes()
        before_stat = p.stat()
        payload, errors = self.check_codes(p)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["summary"]["errors"], 0)
        self.assertEqual(errors, [])
        self.assertEqual(p.read_bytes(), before_bytes)
        self.assertEqual(p.stat().st_mtime_ns, before_stat.st_mtime_ns)
        self.assertEqual(payload["summary"]["files_checked"], 1)

    def test_without_prompt_is_valid(self):
        rows, details = base_fixture()
        rows[0]["status"] = "待审核"
        rows[0]["gate"] = "无"
        md = build_review_md(rows, details, with_prompt=False)
        p = self.dir / "no_prompt.md"
        p.write_text(md, encoding="utf-8")
        payload, errors = self.check_codes(p)
        self.assertTrue(payload["ok"], errors)

    def rich_body(self, files_lines):
        return [
            "> **核心方向**：一句话说清目标与推荐做法。",
            "",
            "#### 背景与问题",
            "",
            "- 现状要点一。",
            "- 现状要点二。",
            "",
            "#### 方案对比",
            "",
            "| 对比项 | 方案 A | 方案 B |",
            "|---|---|---|",
            "| 做法 | 短语说明 | 短语说明 |",
            "| 取舍 | 优点与代价 | 优点与代价 |",
            "",
            "#### 改动要点",
            "",
            "- **改动范围**：分条说明做法。",
            "- **边界约束**：不放宽安全门禁。",
            "",
            "#### 涉及文件",
            "",
            *files_lines,
            "",
            "#### 验证与验收",
            "",
            "- **执行命令**：`npm test`",
            "- **验收要点**：关键交互可用。",
        ]

    def test_rich_detail_layout_passes_and_extracts_grouped_files(self):
        rows = [
            {"id": "SB-01", "title": "调整侧栏入口", "status": "待审核", "gate": "待选：方案 A / 方案 B"},
            {"id": "SB-02", "title": "支持隐藏根目录", "status": "待审核", "deps": "SB-01"},
        ]
        details = [
            {
                "id": "SB-01",
                "title": "调整侧栏入口",
                "body": self.rich_body([
                    "- 涉及：界面 — `packages/ui/src/Sidebar.svelte`、`packages/ui/src/reader.css`",
                    "- 涉及：测试 — `apps/web/e2e/sidebar.spec.ts`",
                ]),
            },
            {
                "id": "SB-02",
                "title": "支持隐藏根目录",
                "body": self.rich_body([
                    "- 涉及：原生 — `apps/shell/src-tauri/src/lib.rs`",
                    "- 涉及：测试 — `apps/shell/src-tauri/src/lib.rs`",
                ]),
            },
        ]
        md = build_review_md(rows, details, with_prompt=False)
        p = self.dir / "rich.md"
        p.write_text(md, encoding="utf-8")
        payload, errors = self.check_codes(p)
        self.assertTrue(payload["ok"], errors)

        analysis = plan_check.PlanAnalysis(md, str(p)).run()
        self.assertEqual(
            analysis.tasks["SB-01"].files,
            {"packages/ui/src/Sidebar.svelte", "packages/ui/src/reader.css", "apps/web/e2e/sidebar.spec.ts"},
        )

    def test_grouped_involve_lines_enforce_pr008_and_allow_with_deps(self):
        rows = [
            {"id": "W-01", "title": "甲", "status": "已批准"},
            {"id": "W-02", "title": "乙", "status": "已批准"},
        ]
        details = [
            {
                "id": "W-01",
                "title": "甲",
                "body": self.rich_body([
                    "- 涉及：界面 — `a/ui.svelte`、`shared/x.ts`",
                    "- 涉及：测试 — `tests/a.test.ts`",
                ]),
            },
            {
                "id": "W-02",
                "title": "乙",
                "body": self.rich_body([
                    "- 涉及：适配 — `b/adapt.ts`",
                    "- 涉及：共享 — `shared/x.ts`",
                ]),
            },
        ]
        p = self.dir / "conflict.md"
        p.write_text(build_review_md(rows, details, with_prompt=False), encoding="utf-8")
        _, errors = self.check_codes(p)
        self.assertIn("PR008", {e["code"] for e in errors})

        rows[1]["deps"] = "W-01"
        p2 = self.dir / "ordered.md"
        p2.write_text(build_review_md(rows, details, with_prompt=False), encoding="utf-8")
        payload, errors = self.check_codes(p2)
        self.assertTrue(payload["ok"], errors)

    def test_record_lines_without_bold_are_excluded_from_hash_but_bold_fails_pr009(self):
        rows = [{"id": "W-01", "title": "改配置", "status": "已批准"}]
        body = self.rich_body(["- 涉及：`src/config.ts`"])
        md = build_review_md(rows, [{"id": "W-01", "title": "改配置", "body": body}], prompt_body="执行 W-01")
        p = self.write_and_refresh(md, name="hash_records.md")

        on_disk = p.read_text(encoding="utf-8")
        p.write_text(on_disk.replace("#### 验证与验收\n", "#### 验证与验收\n\n#### 补充说明\n- 验证记录：2026-12-23 npm test 通过\n", 1), encoding="utf-8")
        payload, errors = self.check_codes(p)
        self.assertTrue(payload["ok"], f"纯前缀验证记录与四级标题不应破坏哈希：{errors}")

        done_rows = [{"id": "W-01", "title": "改配置", "status": "已完成"}]
        bad_done_md = build_review_md(done_rows, [{"id": "W-01", "title": "改配置", "body": [*body, "- **验证记录**：2026-12-23 npm test 通过"]}], with_prompt=False)
        bad_p = self.dir / "bold_record.md"
        bad_p.write_text(bad_done_md, encoding="utf-8")
        _, bad_errors = self.check_codes(bad_p)
        self.assertIn("PR009", {e["code"] for e in bad_errors})

        ok_done_md = build_review_md(done_rows, [{"id": "W-01", "title": "改配置", "body": [*body, "- 验证记录：2026-12-23 npm test 通过"]}], with_prompt=False)
        ok_p = self.dir / "plain_record.md"
        ok_p.write_text(ok_done_md, encoding="utf-8")
        payload_ok, ok_errors = self.check_codes(ok_p)
        self.assertTrue(payload_ok["ok"], ok_errors)

    def test_rich_detail_still_rejects_status_line_and_h3_drift(self):
        rows, details = base_fixture()
        details[0]["body"] = [
            "#### 改动要点",
            "- 改动/动作：调整。",
            "- 状态：已批准",
            "- 涉及：`a.ts`",
        ]
        md = build_review_md(rows, details, with_prompt=False)
        md = md.replace("### W-02 修死链", "### W-02 改过的标题")
        p = self.dir / "bad_rich.md"
        p.write_text(md, encoding="utf-8")
        _, errors = self.check_codes(p)
        codes = {e["code"] for e in errors}
        self.assertIn("PR003", codes)
        self.assertIn("PR007", codes)

    def test_invalid_status_with_parentheses(self):
        rows, details = base_fixture()
        rows[0]["status"] = "已批准（封面不做）"
        md = build_review_md(rows, details, with_prompt=False)
        p = self.dir / "bad_status.md"
        p.write_text(md, encoding="utf-8")
        payload, errors = self.check_codes(p)
        self.assertFalse(payload["ok"])
        self.assertIn("PR002", {e["code"] for e in errors})

    def test_header_status_with_task_id_and_duplicate_section_status(self):
        rows, details = base_fixture()
        md = build_review_md(rows, details, with_prompt=False)
        md = md.replace("| 状态 | 待审核 |", "| 状态 | W-01 已批准，其余待审核 |")
        md = md.replace("- 改动/动作：在下载卡渲染 SHA。", "- 审核状态：已批准\n- 改动/动作：在下载卡渲染 SHA。")
        p = self.dir / "multi_status.md"
        p.write_text(md, encoding="utf-8")
        _, errors = self.check_codes(p)
        codes = {e["code"] for e in errors}
        self.assertIn("PR002", codes)
        self.assertIn("PR003", codes)

    def test_duplicate_id_and_orphan_and_missing_detail_and_title_drift(self):
        rows, details = base_fixture()
        rows.append({"id": "W-01", "title": "重复项", "status": "待审核"})
        details.append({"id": "W-99", "title": "孤儿", "body": ["- 改动/动作：x"]})
        details[1]["title"] = "标题被改了"  # 与总表不一致
        rows.pop(1)  # W-02 缺详情（另一个 W-01 重复行先触发 PR003）
        md = build_review_md(rows, details, with_prompt=False)
        p = self.dir / "correspondence.md"
        p.write_text(md, encoding="utf-8")
        _, errors = self.check_codes(p)
        codes = [e["code"] for e in errors]
        self.assertIn("PR003", codes)
        self.assertIn("PR007", codes)

    def test_archive_placement_and_max_lines(self):
        rows, details = base_fixture()
        rows.append({"id": "C-05", "title": "暂缓项", "status": "暂缓"})
        rows.append({"id": "O-02", "title": "否决项", "status": "已否决"})
        details.append({"id": "C-05", "title": "暂缓项", "body": ["- 决定记录：本次不做"]})  # 错放在活跃区
        archive = [{"id": "O-02", "title": "否决项", "body": [f"- 第{i}行" for i in range(6)]}]  # 超 4 行
        md = build_review_md(rows, details, archived=archive, with_prompt=False)
        p = self.dir / "archive.md"
        p.write_text(md, encoding="utf-8")
        _, errors = self.check_codes(p)
        pr007_msgs = [e["message"] for e in errors if e["code"] == "PR007"]
        self.assertGreaterEqual(len(pr007_msgs), 2)
        self.assertTrue(any("暂缓与已否决存档" in m for m in pr007_msgs))
        self.assertTrue(any("上限 4 行" in m for m in pr007_msgs))

        # 合规存档通过
        details = [d for d in details if d["id"] != "C-05"]
        archive = [
            {"id": "C-05", "title": "暂缓项", "body": ["- 决定记录：2026-12-22 用户决定本次暂缓"]},
            {"id": "O-02", "title": "否决项", "body": ["- 决定记录：2026-12-22 用户否决", "- 边界：维持邮件附 DMG"]},
        ]
        md_ok = build_review_md(rows, details, archived=archive, with_prompt=False)
        p_ok = self.dir / "archive_ok.md"
        p_ok.write_text(md_ok, encoding="utf-8")
        payload, errors = self.check_codes(p_ok)
        self.assertTrue(payload["ok"], errors)

    def test_unresolved_gate_blocks_approval(self):
        rows, details = base_fixture()
        rows[1]["status"] = "已批准"  # 门禁仍是 待选：A/B
        md = build_review_md(rows, details, prompt_body="执行 W-01 W-02")
        p = self.dir / "unresolved.md"
        p.write_text(md, encoding="utf-8")
        # refresh-hash 在非哈希检查阶段就应拒绝且不改文件
        before = p.read_bytes()
        r = run_cli(["refresh-hash", str(p)])
        self.assertEqual(r.returncode, 1)
        self.assertEqual(p.read_bytes(), before)
        _, errors = self.check_codes(p)
        self.assertIn("PR005", {e["code"] for e in errors})

        # 收敛门禁后通过
        rows[1]["gate"] = "已选定：A"
        md_ok = build_review_md(rows, details, prompt_body="执行 W-01 W-02")
        p_ok = self.write_and_refresh(md_ok, "resolved.md")
        payload, errors = self.check_codes(p_ok)
        self.assertTrue(payload["ok"], errors)

    def test_snapshot_phrases_rejected(self):
        rows, details = base_fixture()
        rows[0]["status"] = "待审核"
        md = build_review_md(rows, details, with_prompt=False)
        md = md.replace("## 目标与边界", "## 目标与边界\n- 如果你不想一次审完 18 项，可以按下面三批回复。")
        p = self.dir / "counts.md"
        p.write_text(md, encoding="utf-8")
        _, errors = self.check_codes(p)
        pr006 = [e for e in errors if e["code"] == "PR006"]
        self.assertGreaterEqual(len(pr006), 2)

    def test_file_conflict_and_dependency_and_glob_exemption(self):
        rows, details = base_fixture()
        details[0]["body"][1] = "- 涉及：`apps/site/src/config.ts`"
        details[1] = {"id": "W-02", "title": "改配置源", "body": ["- 改动/动作：改 config。", "- 涉及：`apps/site/src/config.ts`"], "title_override": None}
        rows[1] = {"id": "W-02", "title": "改配置源", "status": "已批准"}
        # 修正 detail title 与 row title 一致
        details[1]["title"] = "改配置源"
        md = build_review_md(rows, details, prompt_body="执行 W-01 W-02")
        p = self.dir / "conflict.md"
        p.write_text(md, encoding="utf-8")
        _, errors = self.check_codes(p)
        self.assertIn("PR008", {e["code"] for e in errors})

        # 声明依赖顺序后不再冲突（refresh 因 hash 旧报 PR004 忽略）
        rows[1]["deps"] = "W-01"
        md_dep = build_review_md(rows, details, prompt_body="执行 W-01 W-02")
        p_dep = self.write_and_refresh(md_dep, "dep_ok.md")
        payload, errors = self.check_codes(p_dep)
        self.assertTrue(payload["ok"], errors)

        # 通配符路径不触发文件冲突
        details[0]["body"][1] = "- 涉及：`apps/site/**/*.ts`"
        details[1]["body"][1] = "- 涉及：`apps/site/**/*.ts`"
        md_glob = build_review_md(rows, details, prompt_body="执行 W-01 W-02")
        p_glob = self.write_and_refresh(md_glob, "glob_ok.md")
        payload, errors = self.check_codes(p_glob)
        self.assertTrue(payload["ok"], errors)

    def test_transitive_dependency_and_cycle_detection(self):
        # A 与 C 写同一文件，A -> B -> C 传递依赖应视为有先后顺序
        rows = [
            {"id": "T-01", "title": "甲", "status": "已批准", "deps": "T-02"},
            {"id": "T-02", "title": "乙", "status": "已批准", "deps": "T-03"},
            {"id": "T-03", "title": "丙", "status": "已批准"},
        ]
        details = [
            {"id": "T-01", "title": "甲", "body": ["- 改动/动作：甲。", "- 涉及：`src/shared.ts`", "- 验证：npm test"]},
            {"id": "T-02", "title": "乙", "body": ["- 改动/动作：乙。", "- 涉及：`src/b.ts`", "- 验证：npm test"]},
            {"id": "T-03", "title": "丙", "body": ["- 改动/动作：丙。", "- 涉及：`src/shared.ts`", "- 验证：npm test"]},
        ]
        p = self.write_and_refresh(build_review_md(rows, details, prompt_body="执行 T-01、T-02、T-03"), "transitive.md")
        payload, errors = self.check_codes(p)
        self.assertTrue(payload["ok"], errors)

        # 依赖环应触发 PR010 报错
        cyclic_rows = [
            {"id": "T-01", "title": "甲", "status": "待审核", "deps": "T-02"},
            {"id": "T-02", "title": "乙", "status": "待审核", "deps": "T-01"},
        ]
        cyclic_details = [details[0], details[1]]
        p2 = self.dir / "cycle.md"
        p2.write_text(build_review_md(cyclic_rows, cyclic_details, with_prompt=False), encoding="utf-8")
        _, errors2 = self.check_codes(p2)
        self.assertIn("PR010", {e["code"] for e in errors2})

    def test_completed_requires_verification_and_does_not_invalidate_prompt_hash(self):
        rows, details = base_fixture()
        md = build_review_md(rows, details, prompt_body="执行 W-01")
        p = self.write_and_refresh(md)

        # 标已完成但无验证记录 -> PR009
        no_ev = p.read_text(encoding="utf-8").replace("| W-01 | 显示双架构哈希 | 已批准 |", "| W-01 | 显示双架构哈希 | 已完成 |")
        p_no = self.dir / "no_ev.md"
        p_no.write_text(no_ev, encoding="utf-8")
        _, errors = self.check_codes(p_no)
        self.assertIn("PR009", {e["code"] for e in errors})

        # 写入验证记录并改为已完成 -> 契约哈希不变，Prompt 不过期，不触发 PR004
        done = p.read_text(encoding="utf-8").replace("| W-01 | 显示双架构哈希 | 已批准 |", "| W-01 | 显示双架构哈希 | 已完成 |")
        done = done.replace("- 验证：npm test", "- 验证：npm test\n- 验证记录：2026-12-22 实跑通过（17 tests）", 1)
        p_done = self.dir / "done.md"
        p_done.write_text(done, encoding="utf-8")
        payload, errors = self.check_codes(p_done)
        self.assertTrue(payload["ok"], [e for e in errors])

    def test_contract_change_or_prompt_hand_edit_triggers_pr004_and_refresh_flow(self):
        rows, details = base_fixture()
        p = self.write_and_refresh(build_review_md(rows, details, prompt_body="执行 W-01"))

        # 手改 Prompt 正文一个字 -> PR004
        edited = p.read_text(encoding="utf-8").replace("执行 W-01", "执行 W-01 与 W-02")
        p.write_text(edited, encoding="utf-8")
        _, errors = self.check_codes(p)
        self.assertIn("PR004", {e["code"] for e in errors})

        # 契约改动 -> PR004；且漏掉新批准任务 ID 时 refresh-hash 拒绝写入
        rows[1]["status"] = "已批准"
        rows[1]["gate"] = "已选定：A"
        missing_in_prompt = build_review_md(rows, details, prompt_body="只执行 W-01")
        p.write_text(missing_in_prompt, encoding="utf-8")
        before = p.read_bytes()
        r_refuse = run_cli(["refresh-hash", str(p), "--json"])
        self.assertEqual(r_refuse.returncode, 1)
        self.assertEqual(p.read_bytes(), before)
        self.assertIn("PR011", {f["code"] for f in json.loads(r_refuse.stdout)["findings"]})

        # 整段重写 Prompt 覆盖全部已批准任务后 -> refresh-hash 成功，再 check 通过
        full_prompt = build_review_md(rows, details, prompt_body="本次仅执行已批准项：W-01、W-02。未批准项不做。")
        p.write_text(full_prompt, encoding="utf-8")
        self.assertEqual(run_cli(["refresh-hash", str(p)]).returncode, 0)
        payload, errors = self.check_codes(p)
        self.assertTrue(payload["ok"], errors)

    def test_crlf_preserved_on_refresh(self):
        rows, details = base_fixture()
        md = build_review_md(rows, details, prompt_body="执行 W-01").replace("\n", "\r\n") + "\r\n"
        p = self.dir / "crlf.md"
        p.write_bytes(md.encode("utf-8"))
        r = run_cli(["refresh-hash", str(p)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = p.read_bytes()
        self.assertIn(b"\r\n", data)
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))


class ChecklistModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def base_checklist(self) -> str:
        return "\n".join([
            "# 常规事项",
            "",
            "| 项 | 内容 |",
            "|---|---|",
            "| 级别 | M |",
            "| 状态 | 执行中 |",
            "",
            "## 目标与边界",
            "- 只做 X。",
            "",
            "## 执行清单（阶段 4）",
            "- [x] 1. 已完成阶段 — 标准",
            "  - 涉及：`src/a.ts`",
            "  - 验证：npm test",
            "- [~] 2. 进行中阶段 — 标准",
            "  - 涉及：`src/b.ts`",
            "  - 依赖：1",
            "  - 验证：npm test",
            "- [ ] 3. 未开始阶段 — 标准",
            "  - 涉及：`src/c.ts`",
            "  - 验证：npm run build",
            "",
            "## Agent 执行 Prompt",
            "> 来源 Plan：本文件",
            "",
            "```text",
            "执行任务 2 和任务 3（2、3 见执行清单）",
            "```",
            "",
        ])

    def test_checklist_valid_and_pr009(self):
        p = self.dir / "cl.md"
        p.write_text(self.base_checklist(), encoding="utf-8")
        self.assertEqual(run_cli(["refresh-hash", str(p)]).returncode, 0)
        r = run_cli(["check", str(p), "--json"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)["summary"]["errors"], 0)

        # 把未完成项改成 [x] 但验证仍是「待执行」
        bad = self.base_checklist().replace("- [ ] 3. 未开始阶段 — 标准", "- [x] 3. 未开始阶段 — 标准").replace("  - 验证：npm run build", "  - 验证：待执行")
        p_bad = self.dir / "cl_bad.md"
        p_bad.write_text(bad, encoding="utf-8")
        payload = json.loads(run_cli(["check", str(p_bad), "--json"]).stdout)
        self.assertIn("PR009", {f["code"] for f in payload["findings"] if f["severity"] == "error"})

    def test_nested_checkbox_and_warning_file_conflict(self):
        text = self.base_checklist().replace("  - 涉及：`src/b.ts`", "  - 涉及：`src/a.ts`\n  - [ ] 子任务不应嵌套")
        p = self.dir / "cl_nested.md"
        p.write_text(text, encoding="utf-8")
        payload = json.loads(run_cli(["check", str(p), "--json"]).stdout)
        codes = {f["code"] for f in payload["findings"] if f["severity"] == "error"}
        self.assertIn("PR003", codes)

        # 仅文件冲突在常规模式为 warning，不影响退出码 0（补上 PR004 刷新后验证）
        t2 = self.base_checklist().replace("  - 涉及：`src/c.ts`", "  - 涉及：`src/a.ts`")
        p2 = self.dir / "cl_conflict.md"
        p2.write_text(t2, encoding="utf-8")
        run_cli(["refresh-hash", str(p2)])
        r2 = run_cli(["check", str(p2), "--json"])
        payload2 = json.loads(r2.stdout)
        self.assertEqual(r2.returncode, 0, r2.stdout)
        self.assertEqual(payload2["summary"]["errors"], 0)
        self.assertGreaterEqual(payload2["summary"]["warnings"], 1)


class CliAndOverviewTests(unittest.TestCase):
    def test_stdin_json_contract_and_bad_path_exit_2(self):
        rows = [{"id": "A-1", "title": "事项甲", "status": "待审核"}]
        details = [{"id": "A-1", "title": "事项甲", "body": ["- 改动/动作：做甲。"]}]
        md = build_review_md(rows, details, with_prompt=False)
        r = subprocess.run([sys.executable, str(SCRIPT), "check", "-", "--json"], input=md, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(set(["ok", "summary", "findings"]).issubset(data.keys()), True)
        self.assertIn("files_checked", data["summary"])

        r2 = run_cli(["check", "/nonexistent/plan/xyz.md"])
        self.assertEqual(r2.returncode, 2)

    def test_directory_overview_broken_and_valid_link(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / ".plan-runner"
            plans = root / "plans"
            plans.mkdir(parents=True)
            rows = [{"id": "A-1", "title": "事项甲", "status": "待审核"}]
            details = [{"id": "A-1", "title": "事项甲", "body": ["- 改动/动作：做甲。"]}]
            (plans / "2026-12-22-demo.md").write_text(build_review_md(rows, details, with_prompt=False), encoding="utf-8")
            ov = root / "OVERVIEW.md"
            ov.write_text("| 里程碑 | 状态 | 过程文件 |\n|---|---|---|\n| M1 | 待批准 | [计划](plans/2026-12-22-missing.md) |\n", encoding="utf-8")
            r = run_cli(["check", str(root), "--json"])
            self.assertEqual(r.returncode, 1)
            data = json.loads(r.stdout)
            self.assertIn("PR010", {f["code"] for f in data["findings"] if f["severity"] == "error"})

            ov.write_text("| 里程碑 | 状态 | 过程文件 |\n|---|---|---|\n| M1 | 待批准 | [计划](plans/2026-12-22-demo.md) |\n", encoding="utf-8")
            r2 = run_cli(["check", str(root), "--json"])
            self.assertEqual(r2.returncode, 0, r2.stdout)
            self.assertEqual(json.loads(r2.stdout)["summary"]["files_checked"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
