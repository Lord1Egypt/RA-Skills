---
name: ai-launch-cost-audit
version: 1.0.1
description: AI 工程上线前 10 项硬验收与 Token/返工总成本算账工具技能。适用于准备上线 AI Agent、工作流、RAG 或大模型 API 功能的开发者与产品团队，自动核算真实月账单、计入失败重试与人工复核后的每合格产出单价，并输出 10 项上线阻断检查清单。
compatibility: red-skill, workbuddy, skillhub, clawhub
---

# AI 工程上线前 10 项验收与 Token 成本算账 Skill (`ai-launch-cost-audit`)

## 适用场景
当你要把一个 AI Agent、提示词工作流、知识库问答或低代码智能体推向生产环境，或者需要向团队/老板汇报 AI 投入 ROI 时触发本技能：
- 算清 **Token 显性账单**（输入/输出、缓存命中率、平均重试倍率）；
- 算清 **隐性返工账单**（失败率 × 单次人工复核/回滚成本，避免“表面便宜、实际倒亏”）；
- 逐项核对 **10 项上线硬护栏**（含 4 项一票否决红线：高危操作二次确认、密钥脱敏与最小权限、独立验收集、可回滚/退出路径）。

---

## 执行工作流（3 步出审计报告）

### 第 1 步：收集或构造输入 JSON
向用户询问或从项目配置文件提取以下字段（缺项使用保守默认值并显式标注为假设）：
1. **调用规模**：`daily_requests`（日均请求数）、`avg_input_tokens`、`avg_output_tokens`、`cache_hit_rate`（0~1）、`retry_multiplier`（>=1.0）；
2. **定价口径**（默认人民币或美元统一币种，按每百万 Token 报价）：`input_price_per_1m`、`output_price_per_1m`、`cached_input_price_per_1m`；
3. **质量与返工口径**：`pass_rate`（首轮合格率 0~1）、`human_rework_cost_per_fail`（每条失败件的人工复核/回滚成本）；
4. **10 项上线验收布尔值**（`checklist` 字典，详见下表）。

### 第 2 步：运行确定性算账脚本（严禁口算心算）
调用随包附带的零依赖 Python 脚本计算精确结果：
```bash
python3 scripts/audit_calc.py --input examples/case_01_agent_routing.json --format markdown
```
如需机器可读 JSON（用于 CI 门禁或二次汇总）：
```bash
python3 scripts/audit_calc.py --input <你的配置.json> --format json
```

### 第 3 步：解读结果并给出 Go / No-Go 裁定
严格按脚本输出的三级裁定汇报：
- **`BLOCKED（禁止上线）`**：任意 1 项「一票否决红线」未通过（例如缺少不可逆操作确认框、密钥明文写死、无真实回滚方案）；
- **`CONDITIONAL（限流灰度）`**：4 项红线全过，但总分 `< 80` 或隐性返工成本占比 `> 40%`，仅允许小流量观察模式（`mode: observe`）；
- **`READY（允许放量）`**：4 项红线全过且总分 `>= 80`，给出可证伪停扩线建议。

---

## 10 项上线硬验收标准（4 项一票否决红线 + 6 项工程加分项）

| 编号 | 字段键名 | 检查项 | 权重 | 是否一票否决 |
|---|---|---|---:|:---:|
| 1 | `destructive_confirm_gate` | 删库/外发/资金等不可逆动作具备硬确认门禁（不依赖提示词口头约束） | 15 | **是** |
| 2 | `least_privilege_and_secret_isolation` | 遵循最小权限且密钥与知识库原文脱离单一平台锁死（本地/独立 Vault 管理） | 15 | **是** |
| 3 | `golden_eval_set_20` | 已沉淀 ≥20 条真实业务历史样本作为回归验收集 | 10 | **是** |
| 4 | `rollback_and_fallback_tested` | 已实测断网/模型超时/误操作时的降级回退与恢复耗时 | 10 | **是** |
| 5 | `readback_verification` | 外部写入动作后强制读回目标状态核对（不轻信“工具未报错”） | 10 | 否 |
| 6 | `budget_hard_cap` | 已设置单日/单用户 Token 与调用次数硬熔断上限 | 10 | 否 |
| 7 | `no_redundant_agent_layers` | 已清理无增益的每步审核子 Agent 与过程微管理提示词 | 8 | 否 |
| 8 | `observability_trace` | 关键链路已记录延迟 P95、Token 账单与失败分类日志 | 8 | 否 |
| 9 | `prompt_and_contract_git` | Prompt 模板与外部工具 Schema 契约纳入 Git 版本受控 | 7 | 否 |
| 10 | `exit_migration_drill` | 已验证导出/迁移到第二模型或平台的退出成本 | 7 | 否 |

---

## 输出规范与安全红线
1. 必须同时展示「纯 Token 单件成本」与「计入人工返工后的每合格件真实成本」，清晰揭示隐性返工占比；
2. 禁止在输入配置中写入真实 API Key、生产密码或个人隐私数据；
3. 所有未由用户实测提供的数字必须显式标注“估算假设”，严禁把假设算例写成实测承诺。
