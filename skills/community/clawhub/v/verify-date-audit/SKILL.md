---
name: verify-date-audit
version: "1.1.0"
homepage: https://github.com/z-Zihan/awesome-skills
allowed-tools: Read, Grep, Glob, Bash(python3:*)
description: >
  巡检内容仓库里带日期的「事实核验」标记（如「最后核验：2026-12-01」/
  "Last verified 2026-12-01"），按天数分级报告陈旧项：超过 warn 阈值列入关注、
  超过 fail 阈值判失败（退出码 1），可另出 Markdown 报告。适合维护「事实会过
  时」的内容仓库（教程、文档、AI 知识库），把「核验会悄悄过期」变成可调度的
  巡检项。Audits date-stamped verification markers in a content repo and
  grades staleness (warn / fail thresholds, optional Markdown report).
  触发词：核验日期巡检, 核验过期, 事实过时检查, verify dates, staleness audit,
  哪些内容该重新核验, 核验账龄。
---

# verify-date-audit — 核验日期巡检

## 语言规则

**检测用户使用的语言，全程使用同一语言输出。**

---

# 中文版

## 核心用途

维护「事实会过时」的内容仓库（AI 教程、模型动态、产品文档）时，常见做法是给关键事实标注「最后核验：YYYY-MM-DD」。问题是这些日期会**悄悄过期**——没有任何机制提醒。本 skill 把它变成可调度巡检：扫出所有带日期的核验标记，按账龄分级（warn / fail），并给出最老条目排行，让「重新核验」变成有清单、可安排的工作。

已在真实知识仓库（102 个 Markdown、54 条核验记录）上首跑即发现 25 条超期项（最老 112 天），直接产出再核验排期。

## 适用场景与触发条件

- 内容仓库有「最后核验」类日期标注，需要定期巡检哪些该重验；
- 发布/盘点前，想确认没有「上一次核验还是半年前」的事实混在交付里；
- 新增日期标注规范后，检查存量覆盖情况。

**不触发**：没有日期标注机制的仓库（跑一遍会得到 0 条，可先用它确认现状）。

## 输入

- 必要：`--root` 仓库路径。
- 可选：`--patterns` 标记词（默认「最后核验,Last verified,最后核验日期」，逗号分隔）；`--glob` 文件模式（默认 *.md）；`--warn-days`（默认 14）/`--fail-days`（默认 30）两道阈值；`--exclude-prefix` 跳过特定前缀的行（如 `- `，用于把「参考资料条目的核验日期」从「文章级核验注记」里分离——两者重验节奏不同）；`--out` 可选 Markdown 报告。

## 执行步骤

1. `python3 scripts/verify_audit.py --root <仓库路径> --warn-days 14 --fail-days 30 [--out report.md]`
2. 读输出：每文件条目数与最老账龄排行 + WARN/FAIL 明细（文件:行号、日期、账龄、原文片段）。
3. 对 FAIL 项安排重新核验：按事实类别排期（模型版本/价格类先验，原理类后验），核验完更新日期。
4. 把巡检挂进周期任务（如每周一次），报告落盘便于对比趋势。

## 输出

- stdout：统计行（扫描文件数 / 命中条数 / warn / fail）、每文件账龄排行、WARN 与 FAIL 明细、VERDICT 行。
- `--out`：同内容的 Markdown 报告（便于归档与趋势对比）。
- 退出码：0 = 无超过 fail 阈值的条目；1 = 有（需安排重验）；2 = 用法/IO 错误。

## 异常处理与限制

- 标记词与日期必须在同一行（按行匹配）；跨行写法会漏。
- 日期解析用 ISO 格式（YYYY-MM-DD）；其它格式（「2026年12月」）不识别。
- 脚本只读；`--out` 写到指定路径，不动仓库内容。
- 日期新不等于事实对：账龄巡检只是「该重新核验」的调度信号，不判断内容现在是否正确。
- 同一仓库里不同类型的核验记录节奏不同：文章级注记（核对当下事实）应月度级重验，参考资料条目的核验日期（论文内容不变，核验的是「引用是否仍准确」）可以季度级——用 `--exclude-prefix` 分开跑，避免资料行的账龄淹没真正要紧的文章注记。

## 验收标准

- 对一个含「最后核验」日期标注的真实仓库，能列出全部条目并按账龄分级；老条目触发退出码 1。
- 对无该机制的仓库，输出 0 条并退出 0（可当现状确认工具）。

---

# English

## Purpose

Content repos that annotate facts with verification dates drift silently. This skill turns re-verification into a schedulable audit: extract every date-stamped marker from Markdown files, grade staleness (WARN beyond --warn-days, FAIL beyond --fail-days), rank oldest entries per file, and optionally write a Markdown report. First run on a real repo (102 files, 54 entries) surfaced 25 overdue items (oldest 112 days).

## Steps

Run with `--root`, thresholds, optional `--out`. Read the per-file ranking and WARN/FAIL details, schedule re-verification by fact category (model versions/prices first, principles later), and hook the audit into a periodic task. Exit 0 clean, 1 stale beyond fail threshold, 2 usage error.

Limits: marker and date must share a line; ISO dates only; read-only except the optional report; a fresh date does not prove the fact is still true — this schedules re-verification, it does not validate content.
