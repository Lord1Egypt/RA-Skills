# ct-adam 规则级推导精度报告模板

> 用途：人读版精度报告骨架。生成源：`tests/poc_derivation_precision.py` 写 `var/derivation_precision_report.md`。  
> 配套 SOP：`ct-base/references/specs/CT-ct-adam-证据生成实施SOP_2026-12-04.md` §4 / §7。  
> 纪律：内部证据，不进发布包（§16.11 / §16.12）；真实语义分歧如实登记，不从分母静默剔除。

- seed: `<20261204>` · cases/unit: `<40>`
- 真值（A2/A3）：`references/adam_rule_contracts.yaml`（32 规则 / 11 人写期望值，零 PII）
- 真值（A1）：CDISC Pilot01 ADaM golden XPT（ADSL / ADVS）——**R 重递交包，外部基准，非 SAS 结果**（§0.1）
- 方法：四轴分族证据（§1.5.5）+ 本地确定性引擎逐格 + 契约语义保持变体 + 删行扰动；零 LLM / 零联网（§22.7）
- A1 门槛（§1.5.3）：`samples ≥ 40` 且 `failures = 0` 且 `accuracy = 1.0` 且 Wilson LCB ≥ 0.85；A3 夹具永不 high；A4 逐格复现 LCB 只报不作门槛

## contract_rules leg（A2）

| 单元 | 轴 | 样本 | accuracy | failures | Wilson LCB | 依赖状态 | tier | 真值 |
|---|---|---|---|---|---|---|---|---|
| `<RULE_ID>` | `<A2>` | `<40>` | `<1.0>` | `<0>` | `<0.9124>` | `<VERIFIED>` | `<high>` | contract |

## boundary_cases（A3 · 永不参与 tier 晋升）

| 单元 | 轴 | 样本 | accuracy | failures | Wilson LCB | tier | 说明 |
|---|---|---|---|---|---|---|---|
| `<BC_ID>` | `<A3>` | `<40>` | `<1.0>` | `<0>` | `<0.9124>` | `<fixture_conformance>` | 人写期望值只证明符合规范意图，不证明真实精度（§1.5.4-4） |

## golden leg（A1）

| 单元 | 轴 | 样本 | accuracy | failures | Wilson LCB | 依赖状态 | tier | 真值 |
|---|---|---|---|---|---|---|---|---|
| `<ADSL|ADVS>.<VAR>` | `<A1>` | `<40>` | `<1.0>` | `<0>` | `<0.9124>` | `<NONE|VERIFIED>` | `<high>` | golden XPT（R 重递交包） |

## 「100% 一致」适用边界（§1.5.7 · 强制）

- 允许：『A1 轴 N 案例观测 100% 一致，LCB=x』；禁止：『映射准确率 100%』或『与 SAS 100% 一致』。
- A1 通过**不证明**与 SAS 等价，也**不证明**合规；A2 契约符合性 ≠ 真实数据精度。
- A3 夹具固定 `fixture_conformance`，与 high 分开结算；跨轴阈值不得互引。
- A4 复现轴条件触发（须有历史 SAS ADaM 程序或自建独立实现），LCB 只报不作门槛。

## 删行扰动（§5.3）

- drop_10%：accuracy=`<1.0>` · `<PASS|REVIEW>`
- drop_25%：accuracy=`<1.0>` · `<PASS|REVIEW>`
- drop_50%：accuracy=`<1.0>` · `<PASS|REVIEW>`

## 失败归因（S5 三类，强制）

| 类别 | 本轮命中 | 说明 |
|---|---|---|
| harness 伪差 | `<有/无>` | `<SEQ 归一 / 人群对齐 / 聚合评估等>` |
| 真实语义分歧 | `<有/无>` | `<AGEGR1 切点 / TRTEDT 口径 / BASE 基线口径等，逐条列 accuracy>` |
| 引擎缺陷 | `<有/无>` | `<同一语义同一口径下的真实值错误；需授权修引擎并重跑>` |

> 凡 `medium` / `not_applicable` 单元必须在本节或快照 `evidence.known_divergence` 写明原因；无原因即为口径分裂，验收不通过。

## 汇总

```json
{
  "total_units": "<N>",
  "high": "<N>",
  "medium": "<N>",
  "not_applicable": "<N>",
  "perturb_all_pass": "<true|false>"
}
```

## 规则注册表覆盖缺口（如实披露）

- `DERIVATION_RULES` 实测 `<105>` 条（上游 SOP §2.2 写 57 条为旧值）
- 本轮契约证据覆盖 `<32 规则 + 11 边界用例>`；未覆盖 `<84>` 条
- 未覆盖规则不得标 high；按 P2 增量对照原则只给新增/变更规则补 boundary_case

> 内部证据，不进发布包（§16.11 / §16.12）。`sample_tier=legacy` 的单元不享受免逐条复核。
