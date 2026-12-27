# 数据管理流水线契约（DM Pipeline Contract）

> **状态**：2026-11-11 定；2026-12-24 补回落盘（此前被 `ct-datacheck/SKILL.md` §7、`ct-datacheck/workbench/README.md` 与 CHANGELOG 引用，文件缺失）。
> **归属**：`ct-base` 单一真源；`ct-sdtm` / `ct-datacheck` / `ct-adam` 只引用不自创口径。
> **配套契约**：Gate 状态语义见 `gate_semantics.md`；统一结果契约见 `check_result_contract.md`（S1 `CheckResult`）；跨技能血缘见 `lineage_contract.md` v1.0；Web 共享上下文见 `../workbench/ct-ctx/README.md`。

## 1. 核心模型：两道 Gate 横切，不是流水线第三站

`ct-datacheck` 是**横切守门员**，在 `ct-sdtm` 与 `ct-adam` 两次转换之后各跑一次核查；它**不做任何数据转换**，只「查问题 + 出报告」。因此流水线是「两个转换站 + 两道横切 Gate」，而非「SDTM → dataCheck → ADaM 三站串联」。

```
原始数据 / CRF
      │
      ▼
  ct-sdtm（标准化：CRF → SDTM，产出 out/sdtm）
      │
      ▼
  ┌───────────────────────────────────────┐
  │ Gate 1 · ct-datacheck（横切核查）      │  ← SDTM 单域语义规则归属 ct-sdtm
  │ 放行判据：qc_issues.csv 无 Error 级    │
  └───────────────────────────────────────┘
      │ 通过
      ▼
  ct-adam（分析化：SDTM → ADaM，产出 out/adam）
      │
      ▼
  ┌───────────────────────────────────────┐
  │ Gate 2 · ct-datacheck（横切核查）      │  ← ADaM 派生契约归属 ct-adam
  │ 放行判据：qc_issues.csv 无 Error 级    │
  └───────────────────────────────────────┘
      │ 通过（洁净数据入口）
      ▼
  ct-analysis / ct-tlf / ct-csr → ct-submission
```

## 2. 三技能职责边界与交接物

| 技能 | 生命周期阶段 | 职责 | 主要产物 | 上游 | 下游 |
|---|---|---|---|---|---|
| `ct-sdtm` | ⑤ 数据管理·转换侧 | 标准化：按 SDTMIG v3.4 做 CRF→SDTM 映射，受控术语校验 | `out/sdtm/sdtm_<domain>.csv`、`sdtm_issues.csv`、可选 `.xpt` + `define.xml`；`ct-sdtm-lineage-bundle.json` | `ct-ecrf`（映射规范） | `ct-datacheck`（Gate 1） |
| `ct-datacheck` | ⑤ 数据管理·质控（横切） | 守住两道 Gate：只查问题、出报告，不改数据 | `qc_issues.csv`、`lineage.json`、`audit_trail.json`、核查报告 | `ct-sdtm`（Gate 1 输入）、`ct-adam`（Gate 2 输入） | `ct-adam`（Gate 1 放行）、`ct-analysis` / `ct-tlf`（Gate 2 放行） |
| `ct-adam` | ⑤ 数据管理·分析化 | 分析化：按 ADaMIG 从 SDTM 推导 ADSL/ADAE/ADLB 等 | `out/adam/*.csv`、可选 `.xpt` + `define.xml`；`lineage.json` | `ct-sdtm`（经 Gate 1 放行） | `ct-datacheck`（Gate 2）→ `ct-analysis` / `ct-tlf` / `ct-csr` |

**规则分配纪律**：SDTM 单域语义规则在 `ct-sdtm`，ADaM 派生契约在 `ct-adam`；`ct-datacheck` 只承载通用数据质量与跨域一致性规则（含 DC.301 ADaM↔TLF 一致性核查），三者职责不重叠。

## 3. Gate 放行判据

| Gate | 触发时机 | 放行判据 | 阻断行为 |
|---|---|---|---|
| Gate 1 | `ct-sdtm` 产出 `out/sdtm` 后 | `qc_issues.csv` 无 `Error` 级；`finding_class=gap` 的启发式发现须人工判读 | 不放行则不得进入 `ct-adam` |
| Gate 2 | `ct-adam` 产出 `out/adam` 后 | `qc_issues.csv` 无 `Error` 级；洁净数据入口 | 不放行则不得进入 `ct-analysis` / `ct-tlf` |

- Gate 状态语义统一遵循 `gate_semantics.md`：`PASS` / `REVIEW` / `BLOCK` / `STALE`，退出码 0/1/2（`STALE` 不占退出码）。
- `PASS` 仅表示「本 Gate 要求的字段完整性与无 Error 级问题」，不表示数据质量或统计结论的最终裁决。
- `finding_class=gap` 不自动放行、不静默丢弃，须人工判读并留痕。

## 4. 上下文与血缘交接

- **血缘**：`ct-sdtm` 产出 `ct-sdtm-lineage-bundle.json`（CRF→SDTM 边）、`ct-adam` 用 `metadata_lineage.py --emit` 产出 SDTM→ADAM→TFL 图，`ct-datacheck` 的 `lineage.json` 与 `audit_trail.json` 通过 `lineageDigest` 互引；格式统一遵循 `lineage_contract.md` v1.0，bundle 仅含元数据、**禁止写入受试者级取值**。
- **统一结果**：跨 Gate 的机器可读交接使用 `check_result_contract.md` S1 `CheckResult`（`status` / `issues` / `artifacts` / `metadata`），`to_gate()` 映射 Gate 状态；`ct-datacheck` 放行后导出 S1.1 `gate_result.json`（`schema=ct-gate-result/1.0`，由 `CheckResult.to_gate_result()` / `write_gate_result()` 生成），供下游消费并同步到 `ct-ctx` `pipeline:gate1` / `pipeline:gate2`。
- **Web 共享上下文**：`*.ct.medstatstar.com` 各工作台通过 ct-ctx v1 共享只读流水线元数据键（`pipeline:study` / `pipeline:gate1` / `pipeline:gate2` / `pipeline:artifacts`），键约定见 `../workbench/ct-ctx/README.md`；**只传元数据索引，受试者真实值只留本地**。

## 5. 数据档位与红线

- 三个技能均为 **B 档涉密技能（network: none / egress: none）**，默认本地处理、不联网。
- 受试者级保密数据默认本地；云端仅限已脱敏数据显式 opt-in，元数据（lineageDigest、context 键）恒带。
- 放行判据与血缘 bundle 不得外泄受试者原始值、实验室数值或 AE 描述。

## 6. 版本

- `contract_version`: **1.0**（2026-11-11 定口径，2026-12-24 补回文档）。
- 口径变更须升版本并在 `ct-base/CHANGELOG.md` 登记，同时通知 `ct-sdtm` / `ct-datacheck` / `ct-adam` 三技能同步 §7。
