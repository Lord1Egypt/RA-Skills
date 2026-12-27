#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static + arithmetic acceptance checks for the annual-value-review-expert skill.

Run from anywhere:
    python tests/validate_skill.py
Exit code 0 means every check passed.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS: list[str] = []
FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        CHECKS.append(name)
    else:
        FAILURES.append(f"{name}: {detail}")


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def grade_letter(total: int) -> str:
    if total >= 90:
        return "A"
    if total >= 80:
        return "B"
    if total >= 70:
        return "C"
    if total >= 60:
        return "D"
    return "E"


def load_score_module():
    path = ROOT / "scripts" / "score_summary.py"
    spec = importlib.util.spec_from_file_location("score_summary", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    # 1. Structure and frontmatter
    required = [
        "SKILL.md",
        "README.md",
        "references/interaction-and-scenarios.md",
        "references/role-analysis.md",
        "references/value-mining.md",
        "references/evidence-and-scoring.md",
        "references/summary-templates.md",
        "references/presentation-and-defense.md",
        "assets/fact-sheet.md",
        "assets/defense-prep-card.md",
        "scripts/score_summary.py",
        "tests/acceptance-cases.md",
        "tests/acceptance-results.md",
        "tests/validate_skill.py",
    ]
    missing_files = [rel for rel in required if not (ROOT / rel).is_file()]
    check("required files exist", not missing_files, f"missing={missing_files}")

    skill = read("SKILL.md")
    fm_match = re.match(r"^---\n(.*?)\n---\n", skill, re.S)
    check("SKILL.md has YAML frontmatter", fm_match is not None)
    frontmatter = fm_match.group(1) if fm_match else ""
    check("frontmatter name matches directory", "name: annual-value-review-expert" in frontmatter, frontmatter[:120])
    check("frontmatter has agent_created: true", re.search(r"^agent_created:\s*true\s*$", frontmatter, re.M) is not None)
    check("frontmatter description present", re.search(r"^description:\s*\|", frontmatter, re.M) is not None)
    for trigger in ["年终总结", "年度总结", "述职", "绩效", "晋升答辩", "年度复盘", "年终 PPT"]:
        check(f"description trigger: {trigger}", trigger in frontmatter)

    # 2. Placeholder residue
    text_files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".md", ".py"}]
    marker = "TO" + "DO"  # keep the literal token out of this source file
    todo_files = [str(p.relative_to(ROOT)) for p in text_files if marker in p.read_text(encoding="utf-8")]
    check("no placeholder residue remains", not todo_files, f"files={todo_files}")
    leftovers = [rel for rel in ["scripts/example.py", "references/api_reference.md", "assets/example_asset.txt"] if (ROOT / rel).exists()]
    check("init example files removed", not leftovers, f"leftovers={leftovers}")

    # 3. Every relative file path mentioned in SKILL.md exists
    refs = set(re.findall(r"(?:references|assets|scripts|tests)/[A-Za-z0-9_./-]+\.(?:md|py)", skill))
    broken_refs = sorted(ref for ref in refs if not (ROOT / ref).is_file())
    check("all SKILL.md file references resolve", bool(refs) and not broken_refs, f"refs={len(refs)} broken={broken_refs}")

    # 4. Core rules in SKILL.md
    for term in [
        "八阶段工作流程",
        "模型 A：工作价值五层挖掘模型",
        "模型 B：个人贡献识别模型",
        "模型 C：成果证据链模型",
        "模型 D：年度总结质量评分模型",
        "工作事项 → 原始问题 → 关键行动 → 实际结果 → 业务价值",
        "独立完成", "主导完成", "核心参与", "协助支持", "团队共同完成",
        "已验证", "部分验证", "待补充", "预期成果",
        "七项", "一次最多问 3 个问题", "快速通道", "试写稿",
        "真实性不高于 5 分且总分不高于 59",
        "真实性不高于 14 分且总分不高于 79",
        "个人贡献不高于 8 分且总分不高于 79",
    ]:
        check(f"SKILL rule: {term}", term in skill)

    # 5. Role profiles and template count
    role_text = read("references/role-analysis.md")
    role_codes = ["E", "P", "J", "T", "S", "F", "M", "X", "G"]
    role_headings = re.findall(r"^### 2\.\d ([A-Z]) ", role_text, re.M)
    check("role-analysis covers 9 role families", role_headings == role_codes, f"found={role_headings}")
    for phrase in ["一线执行", "产品经理", "项目经理", "技术研发", "销售", "职能支持", "部门主管", "中高层", "企业高管"]:
        check(f"role family: {phrase}", phrase in role_text)
    for term in ["L1", "L2", "L3", "L4", "L5", "晋升答辩", "年度绩效考核", "直属上级", "HR/评委"]:
        check(f"role modifiers: {term}", term in role_text)

    templates = read("references/summary-templates.md")
    template_blocks: dict[str, str] = {}
    for code in role_codes:
        m = re.search(rf"^### 3\.\d {code} .+?\n(.*?)(?=^### 3\.\d |^## 4\.)", templates, re.M | re.S)
        template_blocks[code] = m.group(1) if m else ""
    missing_blocks = [code for code, block in template_blocks.items() if not block.strip()]
    check("summary-templates has 9 role templates", not missing_blocks, f"missing={missing_blocks}")

    expected_sections = {
        "E": ["年度工作概述", "核心工作成果", "重点项目及个人贡献", "工作中的问题与改进", "个人成长", "下一年度工作计划"],
        "P": ["年度产品目标", "核心产品项目", "关键产品成果", "产品业务价值", "跨部门协作与项目推进", "产品能力和方法论沉淀", "不足与复盘", "下一年度产品规划"],
        "J": ["年度项目目标与范围", "项目组合与交付概况", "关键项目成果与个人贡献", "进度、成本、质量与风险控制", "干系人协同与变更管理", "项目管理方法与资产沉淀", "问题复盘与能力短板", "下一年度项目规划"],
        "T": ["年度技术目标与职责", "核心技术与项目成果", "关键问题解决与技术决策", "系统质量、稳定性与效率改善", "工程效率与可复用能力", "协作、评审与知识沉淀", "不足与复盘", "下一年度技术规划"],
        "S": ["年度销售目标及完成情况", "重点客户和业绩成果", "市场拓展与客户突破", "销售策略和方法沉淀", "问题及不足", "下一年度经营计划"],
        "F": ["年度职能目标与服务对象", "重点任务与交付成果", "效率、成本与服务质量改善", "风险、合规与内控贡献", "机制、流程与能力沉淀", "问题复盘与改进方向", "下一年度工作计划"],
        "M": ["年度经营和管理目标", "团队核心成果", "重点项目与关键决策", "团队管理和人才培养", "资源配置与效率改善", "管理问题与复盘", "下一年度管理规划"],
        "X": ["年度战略目标", "经营指标达成情况", "核心业务成果", "组织能力建设", "重大决策及其影响", "经营问题与风险", "下一年度战略规划"],
        "G": ["年度战略与经营总览", "经营指标与价值创造", "业务组合与增长质量", "组织、人才与治理", "资本配置与重大决策", "风险、合规与外部关系", "经营复盘与教训", "下一年度战略重点"],
    }
    for code, expected in expected_sections.items():
        found = re.findall(r"^\*\*\d+\.\s*(.+?)\*\*\s*$", template_blocks[code], re.M)
        check(f"template {code} sections exact ({len(expected)})", found == expected, f"found={found}")

    # 6. Value mining rules
    value_text = read("references/value-mining.md")
    for term in [
        "五层价值挖掘法", "第 1 层", "第 2 层", "第 3 层", "第 4 层", "第 5 层",
        "业务成果", "效率成果", "项目成果", "管理成果", "能力成果", "风险控制成果",
        "指标定义", "基线值", "实际值", "统计期间", "统计范围", "数据来源", "口径/公式",
        "独立完成", "主导完成", "核心参与", "协助支持", "团队共同完成",
        "签约额、确认收入、回款", "不得编造",
    ]:
        check(f"value-mining term: {term}", term in value_text)

    # 7. Evidence and scoring rules
    evidence_text = read("references/evidence-and-scoring.md")
    for term in [
        "工作事实 → 个人行动 → 实际结果 → 证据支撑 → 价值结论",
        "已验证", "部分验证", "待补充", "预期成果",
        "计划是否写成成果", "团队成果是否归个人", "项目完成是否等同业务价值",
        "是否存在无法验证的数字", "是否夸大收益/因果关系", "是否忽略失败/未完成",
        "成果与个人行动是否缺乏因果",
        "成果真实性（25 分）", "业务价值（25 分）", "个人贡献（20 分）", "逻辑表达（15 分）", "未来规划（15 分）",
        "P0 必补", "P1 增强", "P2 可选",
        "真实性 ≤5", "总分 ≤59", "真实性 ≤14", "总分 ≤79", "个人贡献 ≤8",
        "90–100", "80–89", "70–79", "60–69", "0–59",
    ]:
        check(f"evidence/scoring term: {term}", term in evidence_text)

    # 8. Interaction, presentation, assets
    interaction = read("references/interaction-and-scenarios.md")
    for term in ["模式 1 访谈式", "模式 2 材料分析式", "模式 3 已有总结优化", "速查", "材料读取规则", "复盘五问", "六项能力分析", "快速通道协议"]:
        check(f"interaction term: {term}", term in interaction)

    defense = read("references/presentation-and-defense.md")
    for term in ["封面", "年度工作概览", "目标达成", "核心成果一", "核心成果二", "重点项目案例", "价值分析", "问题复盘", "下一年度计划", "附录", "一页一个结论", "不要把总结全文复制上页", "推荐回答逻辑", "可能追问", "回答风险", "答辩演练流程", "七种回答结构"]:
        check(f"defense term: {term}", term in defense)
    # 12-page table row count
    slide_rows = re.findall(r"^\| (\d{1,2}) \| ", defense, re.M)
    check("presentation has 12-slide default structure", [str(i) for i in range(1, 13)] == slide_rows[:12], f"rows={slide_rows[:14]}")

    fs = read("assets/fact-sheet.md")
    check("fact sheet has 9 fields", all(t in fs for t in ["工作事项", "工作背景", "原始问题", "个人职责", "关键行动", "工作结果", "价值影响", "证据来源", "完成状态"]))
    check("defense prep card exists and has prompts", "三个高危追问" in read("assets/defense-prep-card.md"))

    # 9. Acceptance fixtures and results
    cases = read("tests/acceptance-cases.md")
    for term in ["测试 1：普通员工", "测试 2：产品经理", "测试 3：管理者", "测试 4：销售人员", "测试 5：工作成果不理想的员工"]:
        check(f"acceptance case: {term}", term in cases)

    results = read("tests/acceptance-results.md")
    for term in ["T1 普通员工", "T2 产品经理", "T3 管理者", "T4 销售人员", "T5 工作成果不理想员工", "测试方法", "测试结论与限制"]:
        check(f"acceptance result section: {term}", term in results)
    for criterion in [
        "能否识别岗位和总结场景",
        "能否主动发现工作成果中的价值",
        "能否针对不同岗位差异化追问",
        "能否区分工作量、成果与业务价值",
        "能否发现证据不足的问题",
        "能否避免虚构数据",
        "能否生成逻辑完整、专业可信的总结",
        "能否针对领导追问提供有效答辩准备",
    ]:
        check(f"acceptance criterion: {criterion}", criterion in results)
        check(f"criterion marked pass: {criterion}", bool(re.search(re.escape(criterion) + r" \| 通过", results)))

    score_rows = re.findall(
        r"^\|\s*(T[1-5])\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([A-E])\s*\|",
        results,
        re.M,
    )
    expected_scores = {
        "T1": (16, 10, 15, 12, 10, 63, "D"),
        "T2": (21, 20, 17, 13, 12, 83, "B"),
        "T3": (22, 21, 17, 14, 12, 86, "B"),
        "T4": (22, 20, 17, 13, 13, 85, "B"),
        "T5": (21, 9, 14, 11, 12, 67, "D"),
    }
    parsed: dict[str, tuple[int, ...]] = {}
    for row in score_rows:
        code = row[0]
        nums = tuple(int(x) for x in row[1:7])
        grade = row[7]
        if code not in parsed:
            parsed[code] = nums + (grade,)
    check("score table has five unique cases", set(parsed) == {"T1", "T2", "T3", "T4", "T5"}, f"parsed={sorted(parsed)}")
    for code, expected in expected_scores.items():
        got = parsed.get(code)
        check(f"score row {code} matches expected", got == expected, f"got={got} expected={expected}")
        if got:
            truth, value, contrib, logic, plan, total, grade = got
            check(f"score sum {code}", truth + value + contrib + logic + plan == total, f"{truth}+{value}+{contrib}+{logic}+{plan} != {total}")
            check(f"score grade {code}", grade_letter(total) == grade, f"total={total} grade={grade}")

    # 10. Score calculator behavior
    mod = load_score_module()
    base = mod.score_summary({"truth": 21, "value": 20, "contribution": 17, "logic": 13, "plan": 12})
    check("calculator: base total 83 / B", base["total"] == 83 and base["grade"] == "B" and base["dimension_sum"] == 83)
    plan_flag = mod.score_summary({"truth": 21, "value": 20, "contribution": 17, "logic": 13, "plan": 12}, plan_as_result=True)
    check("calculator: plan-as-result truth<=14 & total<=79", plan_flag["adjusted"]["truth"] == 14 and plan_flag["total"] <= 79, str(plan_flag["total"]))
    fab = mod.score_summary({"truth": 20, "value": 20, "contribution": 17, "logic": 13, "plan": 12}, fabricated=True)
    check("calculator: fabricated truth<=5 & total<=59", fab["adjusted"]["truth"] == 5 and fab["total"] == 59 and fab["grade"] == "E")
    check("calculator: capped total = min(dim sum, cap)", fab["total"] == min(fab["dimension_sum"], fab["overall_cap"]))
    team = mod.score_summary({"truth": 21, "value": 20, "contribution": 17, "logic": 13, "plan": 12}, team_as_individual=True)
    check("calculator: team-as-individual contribution<=8 & total<=79", team["adjusted"]["contribution"] == 8 and team["total"] <= 79)
    perfect = mod.score_summary({"truth": 25, "value": 25, "contribution": 20, "logic": 15, "plan": 15})
    check("calculator: perfect score 100 / A", perfect["total"] == 100 and perfect["grade"] == "A")
    invalid_raised = False
    try:
        mod.score_summary({"truth": 26, "value": 25, "contribution": 20, "logic": 15, "plan": 15})
    except ValueError:
        invalid_raised = True
    check("calculator: invalid score rejected", invalid_raised)

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "score_summary.py"), "--truth", "21", "--value", "20", "--contribution", "17", "--logic", "13", "--plan", "12", "--plan-as-result", "--json"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    cli_ok = False
    try:
        payload = json.loads(proc.stdout)
        cli_ok = proc.returncode == 0 and payload["total"] == 76 and payload["grade"] == "C"
    except (json.JSONDecodeError, KeyError):
        cli_ok = False
    check("calculator CLI JSON works with flags", cli_ok, f"rc={proc.returncode} stdout={proc.stdout[:80]!r} stderr={proc.stderr[:160]!r}")

    # 11. README must document install, trigger, modes, usage
    readme = read("README.md")
    for term in ["安装", "触发", "调用示例", "三种模式", "文件结构", "测试", "卸载", "边界"]:
        check(f"README section/term: {term}", term in readme)
    for mode_phrase in ["访谈式", "材料分析式", "已有总结优化"]:
        check(f"README mode: {mode_phrase}", mode_phrase in readme)

    # Report
    print(f"PASSED: {len(CHECKS)} checks")
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} checks")
        for failure in FAILURES:
            print(f"  - {failure}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
