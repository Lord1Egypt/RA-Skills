# ct-adam 增量变更单（实施 SOP §7 / §8 · P2 增量对照）

> 用途：每新增/修改一条 `DERIVATION_RULES` 或契约用例时填写，作为「是否需要全量重跑」的唯一决策记录。
> 纪律：只登记不改历史真值；改 `var/derivation_precision_*` 只能由 `tests/poc_derivation_precision.py` 写。
> 当前覆盖基线：`DERIVATION_RULES` 实测 105 条；本轮证据覆盖 32 规则 + 11 边界用例，未覆盖 84 条。

## 1. 变更标识

| 项 | 内容 |
|---|---|
| 变更单号 | `<CHG-YYYYMMDD-NN>` |
| 日期 / 发起人 | `<YYYY-MM-DD>` / `<actor id>` |
| 变更类型 | `<新增规则 / 新增边界用例 / 改契约 expect / 改引擎 / 改门槛 / 改夹具>` |
| 关联 SOP 章节 | `<ct-base §x.x / 专属 SOP §x>` |
| 是否涉及发布物 | `<否（默认）/ 是 → 须用户授权，本单不得放行>` |

## 2. 变更内容

| 项 | 内容 |
|---|---|
| 影响规则 ID | `<rule_id>（对应 scripts/pseudocode.py::DERIVATION_RULES）` |
| 新增/修改的 boundary_case | `<case id>；expect 必须人写、零 PII，禁止 golden 反推（§22.19）` |
| 新增/修改的 spec 字段 | `<fields / colmap / params>` |
| SAP / 标准依据 | `<ADaMIG v1.1 §x / SAP §x / rule_registry ID；无引用标 ⚠️ 官方核实>` |
| 语义变体 seed | `20261204（固定，不得为凑样本改 seed）` |

## 3. 影响传播

| 项 | 内容 |
|---|---|
| 受影响 (数据集,变量) 单元 | `<ADSL.SAFFL, ADVS.AVAL, ...>` |
| 下游 TFL 消费者 | `<TFL:ARD:...；用 metadata_lineage.py --impact 生成>` |
| 覆盖缺口变化 | 变更前未覆盖 `<N>` → 变更后 `<M>`（须附 `var/derivation_precision_stats.json#coverage`） |
| 已知口径分歧 | `<引用 known_divergence 登记卡 ID；无则写 无>` |

## 4. 重跑决策

| 项 | 内容 |
|---|---|
| 增量重跑 | `<tests/run_sop_poc.py --legs contract --cases 40>`（只跑受影响单元） |
| 入库前全量重跑 | **必须** `<tests/run_sop_poc.py --clean>`，不得跳过 |
| 确定性复核 | 两次三件套 MD5 逐字节一致：`<md5_1>` / `<md5_2>` |
| 反假绿复核 | 篡改一条 expect → `evaluate_boundary` 判 FAIL：`<PASS/FAIL>` |
| 验收结论 | `<PASS / FAIL → 归因后重跑，不得静默改判据>` |

## 5. 红线确认

- [ ] 未升版、未发布、未推送；未改 SKILL.md 与生产代码（引擎变更须用户显式授权）
- [ ] 证据只落 `var/`，双 ignore 排除；`tests/` 与 `var/` 不进发布包
- [ ] `tier ↔ high_eligible` 双向一致；medium/not_applicable 均有归因说明
- [ ] 历史真值与已归档证据未被覆盖（append-only 原则）
