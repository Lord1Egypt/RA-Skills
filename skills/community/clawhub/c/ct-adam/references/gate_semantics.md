# 统一 Gate 语义 / Unified Gate Semantics

> **状态**：2026-11-26 新增，规范层。ct- 家族所有门禁（ Gate / 闸门 / gate 命令）的统一退出码与状态语义。
> **来源**：`ozrwayne/rw-research-skill` v0.15.3 的 `rw-claim-audit` / `rw-peer-review` / `rw-journal-submission`（Apache-2.0），引用式提炼。
> **归属**：按 §16.24 属跨技能共用能力，单一真源在 ct-base；叶子技能引用，不自定义退出码。

## 0. 统一退出码（全库强制）

| 退出码 | 状态 | 含义 |
|---|---|---|
| `0` | `PASS` | 本门要求的**字段完整性与可校验性**通过 |
| `1` | `REVIEW` | 信息不足 / 仅摘要 / 需人工判断 |
| `2` | `BLOCK` | 明确冲突、无支持、缺关键字段或授权 |
| — | `STALE` | **独立状态，不占退出码**；来源 / 文稿 / 上游变化后旧结论失效，须重查 |

**PASS 的边界（必须同时宣传）**：PASS 只表示「本门要求的字段齐了」，**不表示**稿件质量、研究设计、统计正确性或可投稿 / 可提交。各门在自己文档里写明 PASS 具体只验证什么，禁止把 PASS 叙述成最终裁决。

## 1. 门禁清单（各自 PASS 的含义不同）

| 门禁 | PASS 只表示 | 不表示 |
|---|---|---|
| `claim_audit` | 每条主张有 locator + 三查通过 | 论证完整 / 可投稿 |
| `citation_audit` | 文内引用与参考文献双向对应 | 来源支持主张 |
| `registration_gate` | 注册 ID / 时间戳 / hash 齐且时序正确 | 综述方法质量 |
| `revision_patch` | hash 与块 ID 匹配，改动在批准范围 | 修改内容正确 |
| `evidence_credentials` | 来源覆盖、依赖、状态、hash 可校验 | 模型解释正确 |
| `review_ledger` | 每条 Finding 已有处置 | 稿件质量通过 |
| `gate_intake`（脱敏） | 决策记录 + 输入白名单通过 | 文件已脱敏完成 |

## 2. 重查纪律

- `gate` 每次重新核验文稿与来源文件，不缓存旧判定。
- 旧记录缺来源快照 → `REVIEW`；文件 hash 变化 → `BLOCK`（或按门规则标 `STALE`）。
- 未验证的字段不能推定通过；`fail loud`——门禁无法保证规则时停止并告知用户，不静默降级。

## 3. 叶子技能接入

- 新增门禁时按本表定义退出码，不自定义 1 / 2 的含义。
- 门禁结果写入产物 JSON（含 status / verdict / reason / timestamp），并在人类可读输出中说明 PASS 的具体边界。
- 既有技能的 `rc=2` 失败关闸（如 ct-protocol 脱敏门 HTTP 428）与本规范一致，不需改状态码。

## 4. 边界

本规范只统一**语义**，不统一各门的具体检查内容；检查内容归各自规范文件（如 `claim_audit.md` / `controlled_vocabulary_audit.md`）。
