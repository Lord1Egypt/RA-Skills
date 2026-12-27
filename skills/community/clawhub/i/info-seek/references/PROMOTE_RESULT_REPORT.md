# L2 词典 23 词晋升结果报告（回溯重建）

> 版本：v2.7.23 ｜ 执行日：2026-12-15 ｜ 建档：2026-12-19（O-7 审计追溯补齐）
> 来源：本报告为审计追溯缺口补齐而**回溯重建**，内容严格取自 `ROADMAP.md` §1.1 / §3.2 已载结论，
> 非原始执行日志。原始执行脚本 `scripts/l2_pen_test.py` / `scripts/promote_s5.py` 可复核机制。

## 结论

L2-a/b/c/d/e 全链闭环，23 词经人工审批 + `--confirm` 灰度晋升进主词典。

| 项 | 结果 |
|---|---|
| 候选来源 | 900 条基准集筛出 150 条低置信候选 |
| 人工重审 | 31 条无提示接收为 human（finance 8 / sentiment 23），补 19 条无争议 general 凑满 50 条基座（`type-lowconf.jsonl`），与 v7 零重复 |
| L2-b 挖掘 | mine 从错判样本自动挖 24 词（核心域词 10 + 通用维度词 14；对拍证明维度词非噪音） |
| 人工审批 | 24 词逐词审 → 23 approve / 1 reject（china 国别词） |
| L2-d 晋升 | 23 词经 `--confirm` 灰度写入主词典（权重 0.6），finance 83→89 / sentiment 32→49 |
| 验证 | 真实 classify 错判 31→1、低置信 50→20，与影子预测一致（当时 118 PASS，v2.7.23 起 120 PASS） |
| L2-e 回滚 | promote 快照 + `rollback --scope main` 词级可撤销 |

## 验收判据调整（已执行）

原判据「accuracy lift ≥+2pp」在 473 条上不可执行（开 L1 后仅剩 34 条低置信、全为 general、准确率 100% 天花板）。
候选来源改为运行期/基准集低置信样本，主验收改为「误判增量 ≤0（硬门禁）+ 低置信率下降（辅助）」。

## 边界

默认 off，需 `INFOSEEK_LEX_AUTOADAPT=on` 启用；`INFOSEEK_LEX_SHADOW_ONLY` 默认 on。
运行期 cron 自动触发未启用（保持 manual）；新词晋升须经人工审批，不做全自动。

> 完整规划见 `ROADMAP.md` §3.2；机制见 `scripts/l2_pen_test.py`、`scripts/promote_s5.py`。
