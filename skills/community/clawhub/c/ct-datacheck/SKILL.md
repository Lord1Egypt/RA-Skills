---
slug: ct-datacheck
displayName: Clinical Trial Data QC / 临床试验数据质控专家
name: ct-datacheck
cn_name: 临床试验数据质控专家
version: 0.7.0
required_commands: [python]
summary: 在本地读取申办方保密数据集（SDTM/ADaM/raw），执行编辑检查、一致性/合理性核查与 CDISC 合规校验，产出带规则编号的 issue 清单与 QC 报告；另设 CRA 面向监查支持模式（SDV 清单/SDR 九环节/SAE 24h 时效/LPLV）与 CDE 44 号（2026）E4/E8 合规核查清单（设备来源域元数据存在性/审计追踪周期评审）。数据不向不可控第三方外传。
license: MIT
description: "Runs configurable edit/consistency/plausibility and CDISC compliance checks (missing/range/uniqueness/logic/date/CT, single-domain rule IDs DC.001–DC.009 + cross-domain DC.101–DC.110) on local sponsor confidential datasets (SDTM/ADaM/raw), producing a rule-ID-tagged issue list and QC report; plus a CRA-facing monitoring support mode (SDV checklist / SDR nine-stage review / SAE 24h timeliness / LPLV) and a CDE Guideline No.44 (2026) E4/E8 compliance checklist (device-sourced domain metadata presence / audit-trail periodic review). Defaults to a deterministic, zero-dependency, tested Python engine, with an optional sdtmchecks R engine. Data is not transferred to any uncontrollable third party. / 在本地读取申办方保密数据集（SDTM/ADaM/raw），执行编辑检查、一致性/合理性核查与 CDISC 合规校验，产出带规则编号的 issue 清单与 QC 报告；另设 CRA 面向监查支持模式（SDV 清单/SDR 九环节/SAE 24h 时效/LPLV）与 CDE 44 号（2026）E4/E8 合规核查清单（设备来源域元数据存在性/审计追踪周期评审）。数据不向不可控第三方外传。"
triggers:
  - "edit check"
  - "clinical trial data check"
  - "SDTM validation"
  - "ADaM validation"
  - "CDISC compliance check"
  - "QC report"
  - "数据质控"
  - "数据核查"
  - "临床试验 质控"
  - "SDTM 校验"
  - "ADaM 校验"
  - "CDISC 合规校验"
  - "QC 报告"
metadata:
  openclaw: { emoji: "🔍" }
  authors: ["medstatstar", "phoe-zip"]
  license: "MIT"
  tags: [clinical-trial, data-quality, edit-check, CDISC, QC, local-only, confidential]
  homepage: "https://github.com/medstatstar/ct-datacheck"
permissions:
  scope: "user-space-only"
  network: "none"
  network_note: "B 档涉密技能（输入含受试者级保密数据）：默认 network: none。规则库（内置通用规则 + CG-ID/CORE-ID 风格编号）随技能内置、离线更新，不向任何不可控外部服务发送数据。安装 R 包须经用户显式 --install 且只在本地 CRAN 镜像进行。"
  filesystem: "reads user-provided datasets (SDTM/ADaM/raw) and optional custom rule config from the current working directory; writes issue list (.csv) and QC report to a user-specified output directory; otherwise read-only"
  data: "local-only — confidential subject-level data is processed entirely on the local machine and never transmitted"

---
<!-- AUTO_UPGRADE_INDEX_POINTER -->
> **自动升级资产索引**：`references/INDEX.md` 登记了本技能由每日情报→自动改进流水线落盘的本地资产（方法学参考、核查清单、竞品基准）。处理相关任务时，**先按 INDEX.md 的「触发场景」列匹配并按需加载对应资产**；不要把索引当装饰性目录。索引由 `ct-update/scripts/asset_index.py sync` 自动维护；本指针一次性写入，不随落盘改动。

# Clinical Trial Data QC

> **🛡️ B 档红线（输入涉密）**：本技能处理**受试者级保密数据**，全程本地处理、不向不可控第三方外传；默认 `network: none`。
>
> **✅ 真实实现（v0.6.0）**：默认用**确定性 Python 核查引擎**（`scripts/datacheck_build.py`，零依赖、可复现、含回归测试 `tests/`），执行可配置检查规则（DC.001–DC.009 单域 + DC.101–DC.110 跨域），每条 issue 带规则编号 + 严重级 + 定位 + 标准出处（LINEAGE / 主流校验工具 映射）。DC.008（零方差）与 DC.009（完全重复）为新增规则，统一覆盖原 ct-statrev DI001/DI002 的检查职责。另含两个只读子模式：`--monitor-mode`（CRA 监查支持）与 `--cde44-checklist`（CDE 44 号 E4/E8 合规清单）。
>
> **🆕 v0.7.0（2026-12-06）：二进制 SAS 数据集直读**。U1 此前**声明**支持 `sas7bdat/xpt` 但实现只读 CSV（标称≠真实）。现接 ct-base 共享语义层 `scripts/dataset_viewer.py`，`--data` 可直接吃 `.xpt` / `.v8xpt` / `.sas7bdat`（单文件或整个目录，可与 CSV 混合）；CSV 路径保持零依赖，缺 `pyreadstat` 时**明确报错不静默**。核查前需要「看数据」（变量 Label/Format、按受试者/参数/访视筛选、缺失码分列）时，用同一语义层：`python scripts/dataset_viewer.py preview --input dm.xpt --where "..." --cols ...`。

## Language

- **English guide** → [README.md](https://github.com/medstatstar/ct-datacheck/blob/main/README.md) · **中文指南** → [README_zh-CN.md](https://github.com/medstatstar/ct-datacheck/blob/main/README_zh-CN.md)
- Bilingual auto-switch: the answer language follows the user's question language (English question → English answer, Chinese question → Chinese answer).

## 1. 定位与档位

- **生命周期阶段**：⑤ 数据管理·质控（与 `ct-sdtm` / `ct-adam` 同阶段，但职责是「核查」而非「转换」）。**边界**：`ct-datacheck` 是**守门员**——在 `ct-sdtm` / `ct-adam` 产出后、`ct-analysis` 之前跑；**不做任何数据转换**，只「查问题 + 出报告」。
- **档位**：**B** —— 输入含受试者级保密数据（B 档输入涉密族中最敏感子类），全程本地，绝不外发。

## 2. 安全模型（B 档，最高优先级）

| 行为 | 说明 |
|---|---|
| 本地处理 | 数据集 / 规则 / 产物均在用户工作目录与本地 Python 环境内；不读用户私人文件除非显式授权 |
| 本地规则库 | 默认 `network: none`；规则库本地内置，不在线取规则；R 包安装默认仅打印命令，显式 `--install` 才在本地 CRAN 镜像下载 |
| 输入校验 | 所有文件路径经白名单正则校验，杜绝注入 / RCE |
| 输出脱敏 | QC 报告默认脱敏（隐藏受试者直接标识符，仅留 USUBJID 伪名）；R 输出经 `sanitize_output()` 去除本地绝对路径 |

## 3. 原子任务单元

详见 `references/units.md`（8 个单元：U1 导入数据集 → U2 编辑检查 → U3 CDISC 合规校验 → U4 合理性核查 → U5 生成 QC 报告 → U6 双编程 reconciliation → U7 监查支持 `--monitor-mode` → U8 CDE 44 清单 `--cde44-checklist`）。每个单元登记输入/输出/依赖/AI 自治度/组合接口，供 agent 按需串联。

### 3.1 方法论参考（v0.4.0 新增，v0.4.1 原文深读升级）

- `references/cave_onc_contradiction_rules.md` — 跨域矛盾检测规则蓝本（CAVE-Onc 原文深读版：111 SHACL shapes 两层架构 / 20 原型 / CORE-主流校验工具 跨域互补性证据 / 错误注入 + 对抗鲁棒性验证协议 / DC.008+ 扩展候选映射）；`references/quality_issue_classification_pipeline.md` — 质控问题文本智能分类管线（四步数据工程；encode-only 微选型证据；空类别补样与可信度门槛）。

### 3.2 AI 自动化 edit-check 模板参考（Beaconcure Verify 借鉴 · 2026-10-12 情报落地）

沉淀四类 AI 检查模板（Format / Reference / Within-Table / Cross-Table）+ ADaM 一致性校验（Table vs ADaM，呼应 DC.101–DC.110）+ 独立 AI 复核与 HITL 元数据校验 + 不可变审计日志（并入 `audit_trail` 思路）；映射建议：Format/Reference 挂 `domain_checks.py`，Within/Cross-Table 由 DC.101–DC.110 扩展承载，ADaM 一致性为 DC.111+ 候选（待立项）。

## 4. 技术栈

- **默认引擎（Python，零依赖）**：`scripts/datacheck_build.py` 实现 9 条单域规则（DC.001–DC.009）+ 10 条跨域规则（DC.101–DC.110）；每条 issue 带规则编号 + 严重级（Error/Warning）+ 定位（subject/domain/variable）。确定性、可复现、可测；`--rules` JSON 可覆盖 `REQUIRED_VARS` / `RANGE_SPECS` 等阈值（申办方 SOP 适配）。
  - DC.001 缺失值 / DC.002 唯一性 / DC.003 范围 / DC.004 日期逻辑 / DC.005 日期格式 / DC.006 参照完整性 / DC.007 受控术语 / **DC.008 零方差 / DC.009 完全重复**
  - 跨域（v0.3.0）：死亡标志一致性（DC.101）· 死亡日期一致性（DC.102）· AE 起止日期一致性（DC.103）· 死亡后记录（DC.104）· EX 剂量（DC.105）· EX 给药与处置一致性（DC.106）· DS 中断与 AE 一致性（DC.107）· DS 处置记录一致性（DC.108）· DM 参考日期与 EX 暴露一致性（DC.109）· SAE 标志一致性（DC.110）
  - 扩展规则（v0.4.0）：CM/DS/SV 域检查 DC.010–DC.018；IQR / z-score 离群 DC.019–DC.020；临床范围 DC.021（成熟度表见 `references/rule_maturity.md`）。
  - 跨域续编（v0.5.1）：DC.111–DC.113（死亡后 CM/SV、AE 早于首次给药）+ 通用数据质量 DC.201–DC.203（空数据集 / 非法字符 / 数值精度）。
  - **ADaM↔TLF 一致性族（v0.6.2）**：DC.301（TLF 声明期望 N/均值 vs ADaM 实际汇总比对），经 `--rules` 的 `TLF_SPEC` 数组驱动；与 ct-adam 的 PK 域**生成**职责不重叠（生成 ≠ 核查）。可用 `--rule-ids DC.301` 单独运行。
- **LINEAGE 与诚实分类（v0.6.0，ct-base §22.3）**：每条 issue 带 `rule_ref`（规则 → 标准出处）与 `finding_class`（data_bug 数据真问题 / gap 启发式需人工判读）；`lineage.json` 导出 cell 级溯源（domain/variable/usubjid → 规则 → 标准出处，含 ruleset digest 与人工复核状态）。
  - **双向联动（v0.6.2，契约 §3.2）**：`lineage.json` 与 `audit_trail.json` 共享 `lineageDigest` 互引摘要；摘要**仅基于规则/域/变量/严重级元数据，不含 cell.value**（受试者真实值只留本地）。ct-adam 可用 `metadata_lineage.py --diff --audit <audit_trail.json>` 交叉查看「数据变→哪些 DC 规则需重跑」。
- **issue 分类辅助（v0.6.2）**：`scripts/issue_classifier.py` + `references/issue_classification_taxonomy.json`（12 一级指标关键词映射）对机构质控问题文本做二级指标候选分类，每条带 `finding_class=gap` + `review.status=PENDING`；**不做本地训练、不联网**，`--emit-prompt` 导出提示词供用户在合规环境自备 LLM 推理，数据出域决策权在用户。
- **ALCOA+ 审计侧车（v0.6.0，ct-base §22.5）**：每次运行按 `ct-base assets/audit_event.schema.json` 追加 `audit_trail.json` 事件（basis / processDefinitionVersion / 输入指纹 sha256 / 输出快照 / controlMode=CM0 确定性校验）。
- **可选引擎（R/sdtmchecks）**：`scripts/templates/datacheck_basic.R` —— 需要 sdtmchecks 域特定校验或 xportr 数据集级检查时使用。
- **统一计算后端本地侧（v0.6.0，ct-base §20.19.5 / §20.19.6）**：`scripts/dc_engine_api.py` 引擎函数化分层（单入口信封，分发数据核查 / 监查支持 / CDE 44 清单 / 规则集浏览 / 规则集摘要五类动作，与 CLI 同源、不联网）；`adapters/coze_client.py` 瘦客户端（五态 `run()` + 本地直通；服务端镜像属 ct-sdtm 的 `adapters/`，不随本技能包发布）。
- **与 ct-statrev 的规则去重**：DC.001–DC.009 是原 DI001–DI007 的单一真相源；ct-statrev 的 `scan_data_integrity` 改为消费本技能 `qc_issues.csv`，仅保留 USUBJID 缺失/重复的跨层检查。

## 5. 使用方式（CLI）

```bash
# 默认执行 / 限定规则 / SOP 阈值覆盖 / 仅预览概要（不写文件）
python scripts/datacheck_build.py --data data/sdtm --out out/qc
python scripts/datacheck_build.py --data data/sdtm --out out/qc --rule-ids DC.001,DC.007
python scripts/datacheck_build.py --data data/sdtm --out out/qc --rules spec/qc_rules.json
python scripts/datacheck_build.py --data data/sdtm --out out/qc --no-lineage --no-audit
# 域级结构自检（DC001–DC008 八面：必填/预期变量、SEQ 唯一、类型、ISO 8601、文本长度、跨域 USUBJID、受控术语）
python scripts/domain_checks.py --data out/sdtm --out out/qc/domain_checks.json --md out/qc/domain_checks.md
```

输出：汇总 `qc_issues.csv`（rule_id / domain / usubjid / variable / severity / finding_class / rule_ref / value / message）。
`domain_checks.py` 另出 JSON / Markdown 报告（DC001–DC008 编号，ERROR 非空即退出码 1）；与 `datacheck_build.py` 互补——**不依赖任何规则配置**，对域数据集本身做结构自检，缺变量元信息时退回内置最小字典并标注跳过项，**绝不猜测**。
LINEAGE / 审计（ct-base §22）：默认另出 `lineage.json`（cell 级溯源 + ruleset digest）与 `audit_trail.json`（ALCOA+ 事件，schema 对齐 `ct-base assets/audit_event.schema.json`）；monitor / checklist 模式运行后同样回写审计事件。

### 5.1 自定义规则 schema 校验与文档导出（升级项 J，纯本地）

- **`--rules` schema 校验**：`--rules` JSON 除既有配置覆盖键（`REQUIRED_VARS` / `RANGE_SPECS` / `CROSS_CFG`）外，可新增 `"rules"` 数组承载 CORE 风格自定义规则对象（`core_id`/`check_type`/`severity`/`standard`/`version`/`substandard`/`rule`）；加载时按 `references/rule_schema.json`（JSON Schema draft-07）逐条校验，字段/类型错误即**退出码 2**（向后兼容纯配置覆盖用法）。
- **独立校验工具**：`python scripts/validate_rules.py --rules spec.json` —— 合法通过（退出 0），非法报错（退出 1），不依赖主流程。
- **`--list-rules` Markdown 文档**：`python scripts/datacheck_build.py --list-rules` 输出全部内置规则（id / name / type / severity / description）；`python scripts/list_rules.py --rules spec.json --out <DIR>` 可写出含自定义规则的 `<DIR>/rules_doc.md`。

### 5.2 监查支持模式（`--monitor-mode` · CRA 面向 · v0.5.0）

CRA 与 DM 看同一份受试者级数据，但产出物不同：DM 要 issue 清单，CRA 要**可执行的核查队列**。`--monitor-mode`（`scripts/monitor_build.py`，只读数据集、不联网、确定性）把数据集转成监查视角产物：

```bash
python scripts/datacheck_build.py --data data/sdtm --monitor-mode --out out/monitor
python scripts/datacheck_build.py --data data/sdtm --monitor-mode --sae-log sae_report_log.csv --as-of 2026-10-17 --out out/monitor
```

| 检查面 | 内容 | 确定性说明 |
|---|---|---|
| **MN.001** SAE 24h 报告时效 | SAE 起病→申办方报告 >24h 记 Error（ICH-GCP E6(R2) 4.11 通行 SOP） | 需 `--sae-log`（USUBJID/AESTDTC/RPTDTC）；缺日志或 RPTDTC 显式记 Warning「无法核查」，**不脑补** |
| **MN.002** SAE 起病日期缺失 | SAE 记录缺 AESTDTC → Error（时效无从谈起） | 纯字段存在性 |
| **MN.003** LPLV | 末例末次访视 = 各受试者末次研究日期最大值（DM.RFENDTC 优先，回退 EX/AE/LB/VS/DS）+ 收口状态（ACTIVE ≤90 天 / LIKELY_CLOSED >90 天） | 部分日期参与比较并标注精度；`--as-of` 固定参考日期保证可复现 |
| **MN.004** SDV 关键字段 | AE/LB/VS/EX 关键字段（AESER/AESTDTC、LBORRES/LBDTC、EXDOSE/EXSTDTC 等）缺失 → 核查队列 `sdv_checklist.csv` | 字段清单写死在 `SDV_CRITICAL_VARS`，可按申办方 SOP 改 |
| **MN.005** SDR 九环节 | 源数据评审九环节报告骨架，可推导项（受试者数/AE 数/SAE 数/LPLV/SDV 待核数）自动填充，人核项标 `manual` | 定位待核项，**不替代 CRA 的源数据核查本身** |

产出：`monitor_issues.csv`（全量 MN issue）、`sdv_checklist.csv`（SDV 核查队列）、`monitor_report.json`、`monitor_report.md`（含九环节）。有 Error 时退出码 1。

**边界（与 DM 质控的分工）**：`--monitor-mode` 只读数据集、只定位待核项，不做任何数据修改；编辑检查/跨域一致性仍走默认 DC 规则流。受众隔离靠子命令，不稀释 DM 定位。

### 5.3 CDE 44 号（2026）E4/E8 合规核查清单（`--cde44-checklist` · v0.6.0）

CDE《药物临床试验计算机化系统和电子数据指导原则》（2026 年第 44 号通告）中由本技能承接的两类要求，落成确定性清单模式（`scripts/checklist_build.py`，只读数据集、不联网），完整映射见 `references/cde44_checklist.md`（通告工程解读以 ct-base `references/cde_44_electronic_data_checklist.md` 为准，提交关键结论前须核对通告原文）：

```bash
python scripts/datacheck_build.py --data data/sdtm --cde44-checklist --audit out/qc/audit_trail.json --out out/cde44
```

| 检查项 | 内容 | 状态语义 |
|---|---|---|
| **C44.E4.1** | 设备来源域（默认 EG/VS/LB/PC/PP，`--device-domains` 可覆盖）元数据承载变量存在性——E4 要求的设备版本/标识/固件/校准信息 | PASS=检出元数据变量；GAP=域在但未检出（finding_class=gap）；N-A=域不存在 |
| **C44.E8.1** | 审计侧车可导出性与字段完整性（`--audit` 指向 audit_trail.json；必填字段子集 + eventId 唯一性） | UNAVAILABLE=未提供（提示先跑 datacheck/monitor）；PASS=齐全且唯一；GAP=缺字段/重复 |
| **C44.E8.2** | 周期性审计追踪评审：≥2 次运行按 issue 数环比检出异常模式 | UNAVAILABLE=<2 次记录；PASS=平稳；WARNING=跃升 >2× 且增量 >5（人工归因） |

产出：`cde44_checklist.csv`（九列明细）/ `cde44_checklist.json` / `cde44_checklist.md`。退出码 0=无 GAP/WARNING；1=存在 GAP/WARNING；2=用法/输入错误。**GAP 不默认不合规**——元数据可能承载于 EDC 元层 / design 域 / TS 参数，清单只定位候选，确认闭环留痕由人工完成。清单运行同样回写审计侧车（action=`run-cde44-checklist`，stepId=U8，CM0）。

### 5.4 统一计算后端（信封入口 + 瘦客户端）

归属 Python 数据管道族，与 ct-sdtm / ct-adam 同一信封族，以 `skill` 字段路由。`scripts/dc_engine_api.py` 引擎函数化分层：单入口分发五类动作（数据核查 / 监查支持 / CDE 44 清单 / 规则集浏览 / 规则集摘要），与技能端判定等价、不联网（错误不回显数据内容）。`adapters/coze_client.py` 瘦客户端：`run()` 五态（remote / mock / unconfigured / blocked / error）+ `run_local()` 本地直通；端点与凭据仅经环境变量注入，离线联调走 mock 模式；横切能力委托 ct-base 共享内核（发布期注入，缺失时授权 fail-closed）。**受试者级保密数据默认本地处理**，云端计算仅限已脱敏数据的显式 opt-in（B 档边界）。服务端镜像属 ct-sdtm 的私有部署目录，整体排除出技能发布包。

## 6. 测试与验证（§17.2 / §17.3）

- 回归基线由 ct-base 统一维护，技能包内不含测试脚本与 fixture；可用 `ct-synthdata` 生成的合成数据集作回归输入（零真实 PII，符合 ct-base §17.5）。
- 回归覆盖范围：规则出处与溯源（含 CORE 运行时解析）、诚实三分类（data_bug / gap）、监查模式 MN.001–MN.005、CDE 44 E4/E8 清单、CDISCPilot01 黄金夹具、引擎入口与直接调用等价性（错误路径不回显数据、rule_ids 与 CLI 口径一致）。
- 引擎入口：单入口分发五类动作，支持 `remote / mock / unconfigured / blocked / error` 五态与本地直通；端点与凭据仅经环境变量注入，离线联调走 mock。

## 7. 上下游与协作

> 全库统一口径见 `ct-base/references/dm_pipeline_contract.md`（v1.0，2026-11-11 定，2026-12-24 补回落盘）。本技能是**横切守门员**，不是流水线第三站。

- **Gate 1**：`ct-sdtm` 产出 `out/sdtm` 后核查，通过后方可进入 `ct-adam`。
- **Gate 2**：`ct-adam` 产出 `out/adam` 后核查，通过后方可进入 `ct-analysis` / `ct-tlf`（洁净数据入口）。
- **下游**：`ct-analysis` / `ct-tlf`；递交前合规校验可被 `ct-submission` 复用。
- **放行判据**：`qc_issues.csv` 无 Error 级；`finding_class=gap` 的启发式发现须人工判读，不自动放行、不静默丢弃。

## 8. 溯源与合规（ct- 全库硬规则）

- 每条核查断言须可溯源到 `references/` 章节或官方规则（SDTMIG v3.4、CORE/主流校验工具 规则 ID）；无法溯源的显式标记 `⚠️ 官方核实`，提示对照官方原文核实，不得当作确定结论；涉「现行版本 / 状态」的时效事项同样走官方核实。

## 9. 跨轮连续性（ct-base `references/continuity.md` · 模式 A 提示态）

本技能默认无状态（单次 CLI 调用独立完成），但 agent 会话存在三类跨轮累积场景：分批投喂多份数据集、多轮修订 `--rules` 阈值 / 规则集、监查模式迭代调整 `--as-of` / SAE 日志。此类场景按 ct-base `references/continuity.md` 模式 A（提示态）执行：

- 每轮执行前先输出**当前设定**回显块（数据集目录与域清单、生效规则集 / `--rule-ids` 过滤、输出目录、`--as-of` 参考日期等），用户确认或修正后再执行；跨轮阈值 / 规则变更按确定性合并处理，不静默覆盖上一轮设定；一次性显式调用（单条指令跑完出报告）不需要回显块。
- 连续性状态只活在当次会话，不写盘、不随产物外发（涉密数据边界不变）。

## 10. 相关技能（ct- 库，agent 直接串联，无中央编排层）

- **同档相邻**：`ct-sdtm`（标准化）、`ct-adam`（ADaM）、`ct-analysis`、`ct-tlf`、`ct-csr`、`ct-submission`；**权威映射 / 分级**：`ct-base/BASE.md` §1.5 / §9。

## 11. P0 升级状态

- **历史版本**（详见 CHANGELOG）：v0.1.1 脚手架（R 占位）→ v0.2.0 确定性 Python 引擎（7 条 DC 规则 + 回归测试，R/sdtmchecks 可选增强）→ v0.3.0 跨域规则族（DC.008/009 覆盖 ct-statrev DI001/DI002 + DC.101–DC.110）→ v0.4.0 方法论参考（CAVE-Onc 蓝本 / 质控分类管线）→ v0.5.0 `--monitor-mode` 监查支持（MN.001–MN.005，17 用例；CRA 执行层并入而非新建技能）。
- **v0.6.0（治理深化 + 合规划块，2026-10-19）**：① ct-base §22 AI 生成资产治理落地——LINEAGE 平行溯源（RULE_PROVENANCE / CORE 运行时解析）、诚实三分类（data_bug / gap / harness）、ALCOA+ 审计侧车（strict schema，CM0）；② 主流校验工具 映射 `references/p21_rule_map.json` 接线（DC/CORE → 主流校验工具 rule ID，exact/related 分级，rule_ref / lineage.source.主流校验工具 / RULESET_DIGEST 纳入）；③ CDE 44 号（2026）E4/E8 清单 `--cde44-checklist`（C44.E4.1 设备元数据 / C44.E8.1 审计侧车完整性 / C44.E8.2 周期评审异常检出）；④ CDISCPilot01 黄金夹具回归（tests/fixtures/ 治理缓存，绝不提交）；⑤ 修复 `_SAFE_PATH_RE` 漏 `~` 拒绝 8.3 短名路径的真实缺陷；⑥ 统一计算后端本地侧预研——引擎函数化信封入口 + 瘦客户端五态 / 本地直通降级（服务端镜像属 ct-sdtm 的 `adapters/`，不随本技能包发布）。后续待补：更多域（CM/DS/SV）的必备变量与 CT 项扩展；DC.008+ 跨域时序/暴露一致性规则（见 §3.1 蓝本）。

**版本**：v0.6.0 ｜ **更新**：2026-10-19 ｜ **License**：MIT ｜ **档位**：B（输入涉密）

---

## 11.1 AI 质控器验收口径（Sci Rep 2026 基准 · 2026-11-02 情报落地）

> 来源：Scientific Reports 2026-10-28《Using artificial intelligence for clinical trial quality assurance in a multi-institutional neurovascular-sparing prostate radiotherapy trial》(10.1038/s41598-026-77716-x)。反直觉实证：单体几何相似极差（Dice 0.446、HD95 14.23 mm），但 14 项重叠/距离/表面指标融合 + 监督分类器，在 27 例留出集达 **敏感度 100%（95% CI 56.6–100%）**、AUROC 0.836（95% CI 0.552–0.949）、6 假阳性 / 0 假阴性。

**纪律（任何 AI/ML 生成的质控器、自动勾画、异常检测能力验收）**：

1. **验收三件套强制**：必须同时报告 ①多指标融合后的判别力（非单指标重构相似度）②留出集敏感度 + 假阳性数 ③95% 置信区间与留出集样本量。禁止以「重构/几何相似度（Dice/HD95）」作为唯一或主要验收指标。
2. **留出集口径**：留出集样本量、正例样本数、假阳性数、假阴性数必须显式写出；CI 过宽（如 0.552–0.949）须注明「小样本泛化性受限」，不得隐去。
3. **量化门槛参考**：敏感度 ≥ 高且假阴性 = 0 为有效基线；假阳性数须配升级路径（自动→人工复核），避免警报疲劳（承接 §22.27）。
4. **与 §22.27 协同**：ML 监测作为确定性规则（CM0）之上的增强层；本验收口径适用于所有「AI 生成的 QC / 勾画 / 检测」能力。

## 11.2 Edit Check 自动生成 + SQL/AI 混合核查（2026-11-02 情报新增 · Lost Attention）

> 来源：Lost Attention《从 Word CRF 到 EDC Spec…》（2026-03-16）+ Clin-Insight 企业版（2026-03）。核心：从自然语言描述（DVP / Word 批注 / 脚注）自动推导 Edit Check 草稿；对难以用简单系统逻辑覆盖的「人工核查」条目，AI 自动判断需 SQL 脚本核查还是 AI 介入，跑批发现异常直接转质疑。

**纪律**：

1. **Edit Check 草稿**：从 DVP / 批注的自然语言推导动态显示、必填校验、跨字段逻辑（Edit Check）草稿，定位为「审核微调」而非「从 0 编写」；强制人工确认环节，禁止自动直写 EDC。
2. **SQL/AI 混合核查**：AI 自动判断核查项该用 SQL 脚本（结构化交叉比对）还是 AI 介入（非结构化 / 模糊文本逻辑）；复杂场景以 SQL 深度交叉比对 + AI 核查双轨。
3. **质疑闭环**：跑批发现的异常数据直接转化为待处理质疑，无缝衔接数据审核与清理；与 §22.27 ML 数据质控增强协同（假阳性率上限 + 升级路径）。
4. **验收**：Edit Check 自动生成覆盖率、人工复核通过率、SQL/AI 分流准确率须可量化；禁止以「生成即正确」为默认假设（承接 ct-statrev §11.1 双指标验收）。

## AI 生成治理（ct-base §22）

> 本技能受 `ct-base/BASE.md §22`（AI 生成资产治理，2026-10-18 新增）约束。来源依据：`ct-base/references/cdisc2026_ai_challenge.md`。本技能是 §22.3（三层 QC + LINEAGE + 可复现）的核心承载。

| §22 义务 | 适用项 | 本技能状态 |
|---|---|---|
| §22.3 三层 QC + LINEAGE + 可复现 | T1 形态 / T2 合规 / T3 跨域 + cell 级溯源 | 🟢 已对齐——单域规则（DC.001–DC.021）+ 跨域规则族（DC.101–DC.110）对应 T2/T3，形态检查（行数/SEQ 唯一/表头）对应 T1；确定性引擎保证可复现；issue 带 `rule_ref`（CORE-* 运行时从缓存解析），`lineage.json` 导出 cell 级溯源（domain/variable/usubjid → 规则 → 标准出处 + ruleset digest + 人工复核状态） |
| §22.3 诚实分类 | data_bug / gap / harness | 🟢 已落地——每条 finding 带 `finding_class`（确定性规则默认 data_bug；IQR/z-score/临床范围等启发式标 gap；harness 类由运行级审计事件承载，不预置规则） |
| §22.1 HITL 闸门 | 独立 AI 复核 + 人工 | 🟢 已部分——§4 已有独立 AI 复核 + Metadata Curator human-in-the-loop |
| §22.5 ALCOA+ 审计 | basis + processDefinitionVersion | 🟢 已落地——`audit_trail.json` 按 `audit_event.schema.json` 追加事件（basis/basisRef/processDefinitionVersion/输入 sha256 快照/controlMode=CM0），测试断言 schema 必填字段与非越界字段 |
| §22.22 DVP 自动测试闭环 | DVP→逻辑核查→测试用例→自动测试 | 🟡 规划——DVP 解析与逻辑核查生成已覆盖；🔴 须补自动测试用例生成 + EDC 自动执行 + 测试报告生成闭环（目标：用例生成+执行↓≥60%、人工↓≥50%、DVP 覆盖率≥95%）|
| §22.27 ML 数据质控增强 | ML 异常模式识别补充确定性规则 | 🔴 规划——部署 ML 监测识别中心效应/数据漂移/系统性录入错误（精神/慢病 RCT 优先）；须预定义假阳性率上限、警报阈值、升级路径|
| §22.6 Control Mode | CM0–CM4 | 🟢 确定性校验步骤按 §22.6 默认 CM0（audit 事件 controlMode 字段） |
| §22.31 固定预期核对 | 边界病例预期预写 + 逐条核对 | 🔴 规划——对编辑检查/跨域规则的边界条件（如 TEAE 窗口含不含第 30 天、分析集边界），复核者须依 SAP **事先**写下逐条固定预期作为端到端断言；生产与 QC 引擎结果互比一致仅为必要条件，不替代固定预期（§22.31 P0·k；操作示例：30 天 TEAE 窗口边界病例，两端同把「≤30」写成「<30」时仅固定预期能报错，源：微信公众号「淡九流」AI赋能统计编程第6期 2026-11-17） |
| §22.32 注册库证据 fail-closed | actual-only + quarantine 留因 | 🔴 规划（ct-registry 已发布，待下版接线）——仅采纳 `type=ACTUAL` 的注册字段，其余隔离并保留原因、禁 impute（§22.32 P1·p） |
| §22.34 CDM 风险分层 + 审计模板 | 三档 + ARD 交叉比对 | 🟡 部分——确定性校验 CM0 已落地；须补三档映射与四项成套留痕（`ardCrossCheck` / 变更 diff / `modelVersion` / `promptRef`）（§22.34 P1·r） |

**红线**：QC 失败项不得静默；确定性校验（同输入同输出）是底线（§22.7）。

<!-- auto-improve:IMP-1217-05-doc -->
### 条款级证据核验：拆条 + 逐条对证据（`scripts/claim_level_verifier.py`）

对 LLM 生成的医疗/试验相关表述，**以 claim 为最小核验单位**（剂量、入排、数值等细节单列），逐条比对证据片段并输出三分类（supported / insufficient / contradicted）与逐条证据出处——不得只给总体通过/不通过。句级判断会掩盖单点错误（100 句单注入错误：条款级敏感度 50%→92%，识别句级漏检的 88%）；判据按目的选择：查明确矛盾用严格判据（precision 优先），查需复核项纳入证据不足/未验证（同类基准 recall 0.480→0.940、precision 1.000→0.839）。

```bash
python scripts/claim_level_verifier.py --self-test
python scripts/claim_level_verifier.py --input cases.json --clause extended --json
```

边界：词项重叠 + 数字一致性属确定性预筛，不替代人工/模型级证据核验；所有结论附证据出处。
<!-- /auto-improve:IMP-1217-05-doc -->

<!-- auto-improve:IMP-1223-03-doc -->
### ICH E6(R3) ALCOA++ 计算机化系统六检查点（scripts/e6r3_csv_governance_check.py）

核查 URS 预期用途、风险相称 CSV/UAT、一人一号最小权限、稽查轨迹不可关闭、变更先评估再上线（为何改/谁批准/如何验证三问）、备份与恢复演练；AI 提取预填与跨系统传输须具备对账校验、授权人复核确认与可追溯留痕。

运行自测：`python scripts/e6r3_csv_governance_check.py --self-test`
<!-- /auto-improve:IMP-1223-03-doc -->

<!-- auto-improve:IMP-1128-05-doc -->
<!-- auto-improve:IMP-1128-05-doc -->
### AI输出草稿定位与原始数据禁改写（scripts/ai_draft_no_raw_rewrite_gate.py）

draft_label；no_raw_rewrite；no_causal_upgrade；source_trace。核查清单缺项或命中硬红线闸门时不得通过。

运行自测：`python scripts/ai_draft_no_raw_rewrite_gate.py --self-test`
<!-- /auto-improve:IMP-1128-05-doc -->
<!-- /auto-improve:IMP-1128-05-doc -->

<!-- auto-improve:IMP-1207-02-doc -->
<!-- auto-improve:IMP-1207-02-doc -->
### AI辅助核查双终点口径与风险警示（scripts/ai_assist_dual_endpoint_check.py）

delay_adjusted_log_time；strict_coding_coverage；generative_precompute_risk_note；evidence_guided_priority。核查清单缺项或命中硬红线闸门时不得通过。

运行自测：`python scripts/ai_assist_dual_endpoint_check.py --self-test`
<!-- /auto-improve:IMP-1207-02-doc -->
<!-- /auto-improve:IMP-1207-02-doc -->

<!-- auto-improve:IMP-1224-02-doc -->
### 十类数据质量问题 × 三层电子化核查（scripts/dq_10class_three_tier_check.py）

覆盖缺失、超范围、逻辑矛盾、超窗、单位/术语不一、SDV 差异、重复、日期错误与 Query 积压；要求录入即时校验、定期批量跨表规则、人工医学复核三层防线，建库期区分 ND/NA 与硬报错/临床警告，锁库前自检；ALCOA+ 下 AI 仅提示异常或起草 Query 草稿，不得直接改库，须授权人员复核签字留痕。

运行自测：`python scripts/dq_10class_three_tier_check.py --self-test`
<!-- /auto-improve:IMP-1224-02-doc -->

<!-- auto-improve:IMP-1225-03-doc -->
### 逐步 CORE 合规闸门（scripts/stepwise_conformance_gate.py）

数据集准备流水线每步产出即过 CDISC CORE 校验：合规裁决唯一归属 CORE，AI 仅执行 procedure 不得自判合规；每条规则钉引到唯一步骤（跨步重复报错）；空检查/跳过不得计为通过，一律计为缺口；单步失败须阻断并向下游传播；AI 修复建议必须人工 accept 后方可回写。依据 CDISC India Day 2026 Pumas-AI ADNCA 实践（17 步 / 92 条规则）。

运行自测：`python scripts/stepwise_conformance_gate.py --self-test`
<!-- /auto-improve:IMP-1225-03-doc -->

<!-- auto-improve:IMP-1209-03-doc -->
### 公共程序复用检查（scripts/code_reuse_check.py）

检测同一函数名跨文件重复实现（`duplicate_implementation`），以及函数体与已验证公共模块高度相似（相似度 ≥0.8）却未 import 该模块的「重写而非复用」（`reinvent_without_reuse`）；输出 `reuse_rate` 复用率与待合并清单。要求优先复用已验证宏/函数而非重写，依据 unnecessary reimplementation 的复用优先原则。

运行自测：`python scripts/code_reuse_check.py --self-test`
<!-- /auto-improve:IMP-1209-03-doc -->
