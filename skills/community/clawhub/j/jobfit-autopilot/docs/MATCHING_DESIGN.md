# 第二阶段匹配与优化设计

## 1. 两种分数的输入边界

| 分数 | 读取的数据 | 允许因简历改写而变化？ |
| --- | --- | --- |
| `candidate_job_fit_score` | 结构化 JD + Candidate Profile | 不允许 |
| `resume_fit_score` | Candidate Profile 中已证实的能力 + 当前版本简历 | 允许 |

Candidate Fit 将每个 JD 核心能力标记为 `matched`、`partial_match`、`no_evidence` 或 `explicitly_missing`。`no_evidence` 表示 Profile 未证明，不是候选人不会；它不会被算成已匹配，也不会被说成明确缺失。

当前确定性权重为：技术能力覆盖 70%、学历 15%、目标方向 10%、相关项目事实 5%。被旧规则识别为 D 级的预训练/CV/Infra 等不主动投递方向，不会因为通用 Python 或 AI 关键词获得方向分或项目加分。

## 2. Resume Presentation Fit

先使用 Candidate Fit 中已经成立的 `matched` 和 `partial_match` 事实作为“可呈现能力池”，再检查当前简历是否出现该能力或对应项目事实。覆盖率决定基础 Resume Fit；将“基础/无证据”的能力写成“熟练/精通/专家/主导”会扣分并进入 `overemphasized_content`。

`resume_optimization_potential` 是保守范围：只根据当前遗漏的真实证据估算，并把单次表达改善上限限定为 30 分，不把它当成承诺分数。

## 3. 防夸大约束

优化器只从 Profile 已验证 evidence 生成建议：

- `emphasize`：把已有项目事实写得更具体；
- `reorder`：把已有且相关的项目前置；
- `keep`：明确要求保留“基础”等真实等级；
- `weaken`：删除或降级超过证据的表达。

优化器不产生新项目、技能、实习、指标或能力等级。所有建议均包含 `evidence_from_profile`，便于人工审阅。

## 4. 历史可追溯

`analyses` 保存 Profile/Resume 的 version 和 SHA-256 hash，而不是 Candidate Profile 或整份简历快照。`parent_analysis_id` 将同一 JD 的再次分析连接成链路；重新分析会返回两种分数的差值。只改 Resume 时，`profile_hash` 与 Candidate Fit 应保持不变。