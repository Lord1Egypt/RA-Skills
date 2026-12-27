---
slug: ct-adam
displayName: Clinical Trial ADaM Builder / 临床试验Adam专家
name: ct-adam
cn_name: 临床试验Adam专家
version: 0.9.9
required_commands: [python]
summary: 将合规 SDTM 推导为分析就绪的 ADaM 数据集（ADSL/BDS/OCCDS/ADTTE），含基线、变化、分析标志等推导变量，全链路可追溯；本地执行，保密数据不向不可控第三方外传。
license: MIT
description: "Derives analysis-ready ADaM datasets (ADSL/BDS/OCCDS/ADTTE) from compliant SDTM, with derivations for baseline / change / analysis flags and full traceability; runs locally, confidential data is not transferred to any uncontrollable third party. / 将合规 SDTM 推导为分析就绪的 ADaM 数据集（ADSL/BDS/OCCDS/ADTTE），含基线、变化、分析标志等推导变量，全链路可追溯；本地执行，保密数据不向不可控第三方外传。"
triggers:
  - "SDTM to ADaM"
  - "clinical trial ADaM"
  - "analysis dataset"
  - "CDISC ADaM"
  - "ADTTE"
  - "ADaM 构建"
  - "分析数据集"
  - "ADSL 构建"
  - "临床试验 分析数据集"
metadata:
  openclaw: { emoji: "📐" }
  authors: ["medstatstar", "phoe-zip"]
  license: "MIT"
  tags: [clinical-trial, CDISC, ADaM, analysis-dataset, admiral, local-only, confidential]
  homepage: "https://github.com/medstatstar/ct-adam"
permissions:
  scope: "user-space-only"
  network: "none"
  network_note: "B 档涉密技能：默认 network: none。安装 R 包须经用户显式 --install 且只在本地 CRAN 镜像进行；不向任何不可控外部服务发送数据。"
  filesystem: "reads compliant SDTM (.csv/.txt/.xpt/.v8xpt/.sas7bdat) from the current working directory; writes compliant .csv / .xpt / traceability metadata to a user-specified output directory; otherwise read-only"
  data: "local-only — subject-level confidential data is processed entirely on the local machine and never transmitted"

---
# Clinical Trial ADaM Builder

> **🛡️ B 档红线**：本技能处理**受试者级保密数据**，本地处理、不向不可控第三方外传；默认 `network: none`。
>
> **✅ 真实实现（v0.9.0）**：默认用**确定性 Python 推导引擎**（`scripts/adam_build.py`，零依赖、可复现、含回归基线），从 SDTM 推导标准 **ADSL（U2）** 与 **ADAE / ADLB / ADVS（U3，OCCDS + BDS）**。可选 admiral R 引擎见 `scripts/templates/adam_basic.R`（需安装 admiral，提供专科扩展与严格 CDISC 校验）。

> **🔁 跨轮连续性**：家族标准见 `ct-base/references/continuity.md`（模式 A 轻量）。多轮构建 / 修订下，前轮的 SDTM 输入、输出目录、已产数据集与 spec 版本必须可定位。

每次操作后**回显对象块**：

```
## 当前对象：input=<sdtm_dir> | output=<out/adam> | datasets=<ADSL,ADLB> | spec=<adam_spec*.yaml> | issues=<N>
```

追问时 LLM **必须读取对话中最近一个对象块，只改变化字段**（如只补一个数据集），其余原样继承。

## Language

- **English guide** → [README.md](https://github.com/medstatstar/ct-adam/blob/main/README.md) · **中文指南** → [README_zh-CN.md](https://github.com/medstatstar/ct-adam/blob/main/README_zh-CN.md)
- Bilingual auto-switch: the answer language follows the user's question language (English question → English answer, Chinese question → Chinese answer).

## 1. 定位与档位

- **生命周期阶段**：⑤/⑥（SDTM → ADaM 推导，是 ⑥ 统计分析的直接数据底座）。
- **档位**：**B** —— 处理受试者级保密数据，本地。
- **边界**：`ct-sdtm` 做「标准化」，本技能做「分析化」。你分析 ADaM，不分析 SDTM。

## 2. 安全模型（B 档，最高优先级）

| 行为 | 说明 |
|---|---|
| 本地处理 | SDTM / ADaM 均在用户工作目录与本地 Python/R 环境内；不读用户私人文件除非显式授权 |
| 本地规则库 | 默认 `network: none`；不在线取词 / 不调用外部 LLM |
| 输入校验 | 所有文件路径经白名单正则校验，杜绝注入 / RCE |
| R 包安装 | 默认仅打印 `install.packages()` 命令；显式 `--install` 才在本地 CRAN 镜像下载 |

## 3. 原子任务单元

详见 `references/units.md`（6 个单元：U1 读 SDTM → U2 ADSL → U3 BDS/OCCDS → U4 ADTTE → U5 推导变量 → U6 导出 XPT+可追溯元数据）。每单元登记输入/输出/依赖/AI 自治度/组合接口，并附 Python 引擎的**落地状态表**（U2 / U3 / U6-XPT / U6-Define-XML 已落地；U4 已并入 `adam_build` 主引擎 `--datasets ADTTE` 并新增 `--validate` 钩子串联 P0-1 主流校验工具 校验；U5 的 TRACE/DERIVATION 元数据待补）。

## 3.5 确定性优先边界清单（K3 · 确定性优先 + LLM 受控兜底）

> 源自 PharmaSUG 2026 AI-278 §五核心发现：**第一条 vertical slice 全程未调用 LLM**， 用的就是确定性 Python/pandas Generator——「确定性优先」是正确路线，LLM 只在复杂场景介入。

**原则**：本地确定性引擎覆盖全部已知标准推导；LLM / 专家判断仅作**受控兜底**，须由人工或
受信 agent 显式授权后才执行。ct-adam 是 **B 档涉密技能（network: none）**，任何兜底入口
**绝不发起外部联网调用**，涉密数据不得离域。

**确定性优先（直接走 `adam_build` 引擎，不联网）**：
- 从合规 SDTM 派生标准 ADSL / ADAE / ADLB / ADVS / ADRS（已知变量与推导规则）
- 分析集划分（SAFFL / RANDFL / COMPFL / ITTFL / FASFL / PPSFL）
- 基线选择、BASE / CHG / PCHG、ABLFL（基线唯一性、缺失传播、除零保护）
- 相对研究日 ADY、分析日期 ADT、访视 AVISIT / AVISITN（确定性兜底归窗）
- 治疗期发生 TRTEMFL、首次发生 AOCC\*FL、主分析记录 ANL01FL
- 参数化 PARAM / PARAMCD / PARAMN / AVAL / AVALC 与源列映射 `colmap`
- 规格驱动声明式派生（`spec_drive --derive`）、伪代码中间表示（`--emit-pseudocode`，K1）、 业务规则契约验收（`rule_contract.py`，K2）、XPT 导出（`xport_export.py`，纯本地）

**LLM 适用（须受控兜底 `llm_fallback.request_llm_handoff()`）**：
- 非标准 / 研究专属推导（ADaMIG 与现有引擎均未覆盖）
- 非结构化源（自由文本方案、研究者叙述、需解读为 Spec 的语料）
- SAP / 方案口径歧义或未定义（需统计师 / 医学判定）
- 需外部知识或文献交叉（官方核实、MedDRA 编码、法规更新）
- 跨域复杂逻辑（多数据集联动、复合终点、机构专属定义）

路由判定由 `scripts/llm_fallback.py` 的 `classify_task()` 给出（命中 LLM 触发信号 → `llm`， 否则默认 `deterministic`）。

## 3.6 元数据血缘与变更影响传播（K4 · Metadata Lineage）

> 源自 PharmaSUG 2026 AI-278 §八「Metadata 血缘网络」；**合并原 [D] 可追溯性元数据（P2 → 升 P1）**。

- **血缘图**（`scripts/metadata_lineage.py --emit`）：从 `pseudocode.py` 的 `DERIVATION_RULES` （K1 单一真源）构建变量级有向依赖图 **SDTM 源列 → ADaM 变量 → TFL**（下游消费映射见 `ADAM_TFL_CONSUMERS`），导出 JSON / Markdown 中间表示。
- **变更影响传播**（`--impact` / `--impact-dataset`）：某 SDTM 源列或 ADaM 变量变更后， 沿依赖图做传递闭包，给出受影响的全部 ADaM 变量与下游 TFL——回答「改 X 会影响谁」。
- **上游血缘追溯**（`--upstream`）：某 ADaM 变量由哪些 SDTM 源列 / 中间 ADaM 变量推导—— 回答「这个值怎么来的」，与引擎运行时 `TRACE` 列互补（TRACE 是逐行运行时溯源， 血缘图是静态可计算的变量级依赖网络）。
- 口径以 ADaMIG v1.1 / SAP 官方原文为准（⚠️ 官方核实）。

## 3.7 研究上下文准备（K5 · Study Context Preparation）

> 源自 PharmaSUG 2026 AI-278 §Spec Creator Step 1；落地 ct-adam §22.23（原为「规划」）。

- **语义分块 + 双层检索**（`scripts/study_context.py`）：把 Protocol / SAP 按标题层级切块建索引， 用「标题级匹配 + 内容级检索」定位研究设计、治疗组、分析参数、TEAE 时间窗、基线规则。
- **派生参数抽取**：人群定义 / TEAE 窗 / 基线规则 / 访视窗 / 日期插补 / 治疗组 / 终点七类， 每条候选**带证据链接**（文档 + 标题路径 + 原文片段）。
- **🛡️ 分数纪律**：`match_score` 是**检索匹配度不是准确率**，随结果携带 `score_formula` 与免责声明； 不得作验收阈值（AI-278 Figure 3 的 0.74 因缺计算方法与校准而不可引用——反面教材）。
- **🔴 只产候选**：`status` 恒为 `PENDING`，是否采纳由 `ai_suggestion_adjudicate.py` 人工裁决。
- **B 档适配**：论文用云端嵌入做稠密检索；本模块改为**纯本地确定性词项检索**，不联网。

## 3.8 血缘快照与变更检测（K6 · 跨技能血缘契约）

> 源自 AI-278 §八 Metadata 血缘网络的 Detection / Notification 两功能。

- **快照**（`--snapshot`）：节点 + 边 + **图哈希**（按内容重算）+ append-only 事务日志（`--txn-log`）。
- **离线变更检测**（`--diff OLD NEW`）：论文是企业平台的常驻监控 + 定向告警；本技能无 daemon， 等价改造为「两次快照比对 → 变更概览 + 影响传播 + 待办清单（按严重度排序、owner 待分配、status PENDING）」。 `--fail-on-change` 可作 CI 门禁。
- **⚠️ 哈希一律按内容重算**：仅信文件声明的 hash 会被「改内容不改 hash」绕过（实测已修复）。
- **跨技能血缘契约**（`ct-base/references/lineage_contract.md` v1.0）： 节点 ID `<LAYER>:<DATASET>.<VAR>` 四层规范 + `*-lineage-bundle.json` 交接格式。 `--tfl-consumers <ct-tlf bundle>` 加载**真实 TFL 消费清单**，内置 11 条静态表降为缺省回退—— 打通「改 ADaM 变量 → 影响哪张 TFL」的跨技能断点。

## 4. 技术栈

- **默认引擎（Python，零依赖）**：`scripts/adam_build.py`
  - `build_adsl(dm, ex, ae)` —— **U2 ADSL**：SAFFL/RANDFL/COMPFL/ITTFL/FASFL/PPSFL/AGEGR1/TRT01P/A + 时间线。
  - `build_bds(adsl, ae=None, lb=None, vs=None)` —— **U3 BDS/OCCDS**：返回 `{数据集名: (rows, fields)}`。
    - **ADAE（OCCDS）**：`ASTDT`/`AENDT`/`ADY`/`TRTEMFL`/`ASEV`/`ASEVN`/`AOCCFL`/`AOCCSFL`/`AOCCPFL`/`ANL01FL`，保留 `AESTDTC`/`AEENDTC` 源值供溯源。
    - **ADLB / ADVS（BDS）**：`PARAM`/`PARAMCD`/`PARAMN`/`AVAL`/`AVALC`/`AVISIT`/`AVISITN`/`ADT`/`ADY`/`ABLFL`/`BASE`/`BASEC`/`CHG`/`PCHG`/`ANRIND`/`ANL01FL`/`SRCDOM`/`SRCSEQ`。
  - 均为确定性、可复现、可单测的纯函数（§17.4 Thin/Thick：I/O 薄、领域规则厚）。
- **配置复用（v0.9.9）**：spec 顶层可选 `meta:{study_type,customer,spec_version}`；`build_manifest.json` 带 `specConfig:{path,sha256,...}`；`adam_build.py --rerun` / `spec_drive.py --rerun` 从 manifest 还原上轮口径与规格路径，免重传开关（manifest 缺失即报错，不静默回退）。
- **研究级验收报告（v0.9.9）**：`adam_build.py --validation-report`（须配合 `--validate`）构建后串联 Define-XML 自校验 + `study_report.render()`，产出 `validation_report.md/json`，报告分「自动判定 / 人工判读」两栏；`define.xml` 的 `specVersion` 来自 spec meta（修复了 `--spec` 死参数）。
- **NCA→CDISC PK 域（v0.9.9）**：`scripts/nca_to_xpt.py` 把 `t2_nca_pk.py` 的 NCA 结果导出为 PP.xpt / 可选 ADPC.xpt；列映射见 `references/pk_domain_colmap.md`（⚠️ ADaMIG 官方核实）；**不生成 DM/EX**（属上游 SDTM 层）。`t2_nca_pk.compute_nca()` 新增 CMAXD / EXPRATE / TBQL / R2_ACCEPT / PARTIAL_AUC_*（阈值类参数默认 None，官方核实）。
- **段落级人审（v0.9.9）**：`study_report.render(review_map=...)` 输出「⑦ 段落级来源与人审确认」，未裁决段阻断定稿；`ai_suggestion_adjudicate.py --reopen` 写 REOPENED 历史事件（append-only）恢复 PENDING，历史不覆盖。
- **TFL 标准映射（v0.9.9，契约 §3.1）**：`metadata_lineage.py --emit --tfl-template-map <json>` 挂载只读映射（非标准参数名→标准 TFL 模板槽位），**不改 ADaM 数据集**；`--diff --audit <audit_trail.json>` 交叉引用 ct-datacheck 的 lineageDigest（仅元数据）。
- **可选引擎（R/admiral）**：`scripts/templates/adam_basic.R` —— 需要 admiral 专科扩展（onco/neuro/vaccine）或严格 CDISC 校验时使用，提供 `admiral::derive_*()` 工厂方法。
- **推导语义**：对照 admiral `derive_vars_*` 家族与 ADaMIG v1.1（§3 BDS / §4 OCCDS）；基线规则的规范来源为 `references/baseline-extraction.md` PART A §1–§4；推导规则由回归基线覆盖。

## 5. 使用方式（CLI）

```bash
# 默认执行：从 SDTM 目录推导 ADSL 并写出（默认 --datasets ADSL）
# SDTM 目录支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat（同名多格式 CSV 优先）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam

# 事件级分析数据集：ADAE / ADLB / ADVS（可任意组合）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam --datasets ADSL,ADAE,ADLB,ADVS

# §22.3 可复现性自检：重跑推导并与 out 目录现存 adam_*.csv 逐 cell 比对
#   （检出差异退出码 1；envelope 写 --repro-report 指定路径）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam --datasets ADSL,ADAE,ADVS --repro-check --repro-report repro.json

# §22.3 溯源接线（默认开启）：构建完成即产出 traceability.csv/json（监管可直读溯源汇总）
#   --no-traceability 关闭；同轮自动写出 build_manifest.json（版本 pin + processDefinitionVersion）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam --datasets ADSL,ADVS   # 默认带溯源+manifest

# SAP 口径开关（默认值保持向后兼容；三个开关全部写入 build_manifest.json.buildOptions，
#   repro-check 同步透传——口径不同即视为不同过程定义）
#   --adsl-population        ADSL 受试者集合：ALL（默认=源 DM 全量）/ SAFFL / ITT / FAS / PPS
#   --ae-window-days N       TRTEMFL 上限：AESTDT ≤ 末次给药 + N 天（默认不设上限）
#   --ae-partial-date-impute none（默认=留空不猜）/ day-first（YYYY-MM 补当月 01 日并置 ASTDTF='D'）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam --datasets ADSL,ADAE \
    --adsl-population ITT --ae-partial-date-impute day-first

# §22.3 L5 语义断言集（记录级 A01 / 变量级 A02 / 业务规则级 A03–A10 / 锚点 spot-check）
python scripts/adam_assert.py --dir out/adam --datasets ADSL,ADAE,ADVS \
    --anchor "ADSL.rows==254" --anchor "ADVS.mean(AVAL)==70.5:tol=0.01"

# §22.5 AI 生成建议裁决清单（AI 只产不判：产出强制 PENDING，人工 --adjudicate 裁决）
python scripts/ai_suggestion_adjudicate.py --new ai_suggestions.json \
    --target "ADSL.TRT01P" --suggestion "..." --basis "ADaMIG v1.1 §3.2 + rule_registry ADSL.001"
python scripts/ai_suggestion_adjudicate.py --list ai_suggestions.json \
    --adjudicate SUG-001:APPROVED --note "对照 SAP 确认" --adjudicator "reviewer.manual"

# 仅预览推导概要（受试者数 / 各分析集人数 / 记录数 / PARAMCD 数）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam --datasets ADSL,ADAE --preview

# 仅打印 admiral R 引擎的 R 包安装命令
python scripts/adam_build.py --install

# U6 · 导出 XPT（FDA 递交格式，默认不启用，仅显式调用；纯本地、不联网）
#   --labels 接收 {变量名: 标签} JSON（标签来自 ADaMIG 元数据）；默认 v5
python scripts/xport_export.py --input adam_adsl.csv --output adam_adsl.xpt [--version v5|v8] [--labels labels.json]
# ADaM 日期变量（ADT/ADTM 等）自动写 DATE/DATETIME/TIME format；
# 非 Latin-1 文本显式告警，--strict-encoding 拒绝导出；--no-auto-date / --date-formats 可覆盖

# ADRS · 肿瘤应答派生（RECIST 1.1，纯本地不联网；对标 admiral-adrs 语义）
#   输入 RS 长表 CSV：USUBJID,RSDTC,RSTESTCD,RSORRES（TSUM=靶病灶径和 / NTR=非靶应答 / NEWL=新病灶）
python scripts/adrs_derive.py --rs rs.csv --out adrs.csv [--summary adrs.json] [--confirm-weeks 4]

# U4 · ADTTE 时间-事件派生（已并入 adam_build 主引擎 `--datasets ADTTE`；以下独立 CLI 仍可作兜底，纯本地不联网）
#   OS/PFS/EFS 等终点的 PARAMCD/STARTDT/ADT/ADURN/EVENT/CENSOR 确定性派生；
#   审查规则：事件编码命中 → EVENT=1，否则按最后可用日期审查
python scripts/adtte_derive.py --main adsl.csv --events ds.csv \
    --event-codes "DEATH" --start-var RFSTDTC --date-var DSSTDTC \
    --paramcd OS --param "Overall Survival" --out adtte.csv

# 规格驱动（G/H · 声明式 YAML/JSON 规格：管理数据集规格 + 映射/派生；纯本地不联网）
#   校验规格（--validate）；端到端用规格驱动引擎派生 ADaM（--derive，需 --sdtm）
python scripts/spec_drive.py --spec spec/adam_spec_sample.yaml --validate
python scripts/spec_drive.py --spec spec/adam_spec_sample.yaml --derive \
    --sdtm out/sdtm --out out/adam
#   规格三个键：fields(输出变量白名单) / colmap(源列别名，与引擎默认合并) /
#   params(PARAMCD 白名单，用于增删参数)。JSON 规格同样支持；
#   YAML 优先用 PyYAML，未装则回落内置零依赖解析器（scripts/spec_yaml.py）。

# 推导伪代码中间表示（K1 · PharmaSUG 2026 AI-278：SDD / Pseudocode 中间层）
#   把 adam_build 引擎的推导逻辑编译为可审核 JSON（人可读、独立于 Python/R）；
#   --out 路径以 .md 结尾则输出人读 Markdown。业务/统计人员审 Spec 与 Pseudocode，
#   不审代码（对齐「人审核的是 Spec 不是代码」）。
python scripts/spec_drive.py --spec spec/adam_spec_sample.yaml --emit-pseudocode
python scripts/spec_drive.py --spec spec/adam_spec_sample.yaml --emit-pseudocode --out out/adam_pseudocode.json
python scripts/spec_drive.py --spec spec/adam_spec_sample.yaml --emit-pseudocode --out out/adam_pseudocode.md

# 业务规则契约验收（K2 · PharmaSUG 2026 AI-278 §三：Business Rule Contract）
#   内置边界验收套件：喂最小 SDTM → 跑确定性引擎 → 断言期望派生值；并对派生数据
#   交叉校验声明式规则（分析集取值域 / 基线唯一性 / 缺失传播 / 首次发生唯一等）。
#   业务/统计人员审「契约」而非「代码」。
python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --self-test
python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --self-test --out out/contract_report.json
#   已派生真实数据集的研究级验收（读 adam_*.csv，逐数据集跑对应规则；error 级失败退出码 1）
python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --adam-dir out/adam

# 确定性优先 / LLM 受控兜底（K3 · PharmaSUG 2026 AI-278 §五）
#   把「何时走确定性引擎、何时才需 LLM/专家」显式化为边界清单与受控入口（B 档红线：
#   绝不发起外部联网调用）。
python scripts/llm_fallback.py --classify "从合规 SDTM 派生 ADSL 的安全集与分析集标志"
python scripts/llm_fallback.py --classify "根据研究者自由文本叙述定义一个新的复合终点"
python scripts/llm_fallback.py --manifest

# 元数据血缘 + 变更影响传播（K4 · PharmaSUG 2026 AI-278 §八；合并原 [D] 可追溯性元数据 → P1）
#   从 pseudocode 注册表（单一真源）构建变量级有向依赖图：SDTM 源列 → ADaM 变量 → TFL。
#   与引擎运行时 TRACE 列互补：TRACE 回答「这一行怎么来的」，血缘图回答「改 X 会影响谁」。
#   导出血缘图（默认 JSON；--out 以 .md 结尾输出人读 Markdown）
python scripts/metadata_lineage.py --emit --out out/lineage.json
python scripts/metadata_lineage.py --emit --out out/lineage.md
#   变更影响传播：某 SDTM 源列 / ADaM 变量变更后，哪些 ADaM 变量（及下游 TFL）受影响（传递闭包）
python scripts/metadata_lineage.py --impact "LB.STRESN"          # 例：LB.STRESN → AVAL→BASE→CHG→PCHG→TRACE + 5 TFL
python scripts/metadata_lineage.py --impact "VS.STRESN" --out out/impact_vs.json
python scripts/metadata_lineage.py --impact-dataset ADLB          # 数据集级：展开其全部变量 + 下游
#   上游血缘追溯：某 ADaM 变量由哪些 SDTM 源 / 中间 ADaM 变量推导（对接 [D] TRACE 语义）
python scripts/metadata_lineage.py --upstream "ADLB.CHG" --out out/upstream_chg.json

# 血缘快照 + 离线变更检测（K6 · AI-278 Detection/Notification 的离线等价物）
python scripts/metadata_lineage.py --snapshot --out out/lineage_snap.json --txn-log out/txn.log
python scripts/metadata_lineage.py --diff out/lineage_snap_old.json out/lineage_snap_new.json \
    --out out/change_impact.md --txn-log out/txn.log          # 变更→影响→待办清单
python scripts/metadata_lineage.py --diff a.json b.json --fail-on-change   # CI 门禁（有变更退出码 2）

# 跨技能血缘契约 v1.0：加载 ct-tlf 真实 TFL 消费清单（覆盖内置 11 条静态表）
python ../ct-tlf/scripts/tlf_lineage.py --ard out/ard.json --out out/ct-tlf-lineage-bundle.json
python scripts/metadata_lineage.py --tfl-consumers out/ct-tlf-lineage-bundle.json --emit --out out/lineage.json
python scripts/metadata_lineage.py --tfl-consumers out/ct-tlf-lineage-bundle.json --impact "VS.STRESN"

# 研究上下文准备（K5 · AI-278 Step 1；§22.23 落地）
python scripts/study_context.py --docs protocol.md sap.md --emit-index --out out/study_index.md
python scripts/study_context.py --docs protocol.md sap.md --search "treatment-emergent"
python scripts/study_context.py --docs protocol.md sap.md --extract --out out/study_context.md
python scripts/study_context.py --docs protocol.md sap.md --emit-spec-params --out out/spec_candidates.json
```

# ─────────────────────────────────────────────────────────────
# 质量门控与递交合规（I-1~I-4 · 主流校验工具 校验 / Define-XML / 规则注册表 / 治理）
# 全部纯 Python、零依赖、不联网（B 档红线）；主流校验工具 规则为本地静态只读快照。
# ─────────────────────────────────────────────────────────────

# P0-1 / P0-2 · 主流校验工具 ADaM 校验引擎 + Data Fitness Score
#   七类结构化检查器（missing-entity / null-check / flag-domain / flag-consistency /
#   duplicate / varname-format / label-length；label-length 本地无元数据故不执行），
#   按 FDA/PMDA/NMPA 市场裁剪，输出违规 JSON + 评分（Reject-10/Error-3/Warning-1，
#   单规则封顶 20，A/B/C/D 定级）。--market all 全市场。
python scripts/p21_check.py --adam-dir out/adam --market fda --out out/p21.json python scripts/p21_check.py --adam-dir out/adam --market all --out out/p21_all.json

# Q2 · CDISC CORE 官方规则校验（可选外置轨，v0.5.0 新增）
#   官方开源规则引擎真跑 ADaMIG 规则（仓库自带 605 条开源 AD 规则，规则 ID ADxxxx）。
#   wrapper 纯 stdlib 零硬依赖：CORE 缺失降级 [TBC] + exit 3，不阻断主流程。
#   validate 走本地缓存全程离线（B 档）；联网仅在维护操作 update-cache（密钥经
#   ct-base/config/secrets/dpapi_secret.py 解密注入，不落盘）。
python scripts/core_validate.py --adam-dir out/xpt --define-xml out/define.xml \
    --out out/core_report          # 命中 issue 退出码 2；--check-only 探测可用性

# I-2 · ADTTE 并入主引擎：--validate 钩子串联 P0-1 主流校验工具 校验（Reject 未清零退出码 2）
python scripts/adam_build.py --sdtm out/sdtm --out out/adam --datasets ADSL,ADTTE --validate

# P1-1 · Define-XML v2.1 元数据导出（def:Subclass 区分 BDS/OCCDS；自校验 OD0001/OD0022/DD0006）
python scripts/define_xml.py --adam-dir out/adam --out out/define.xml python scripts/define_xml.py --adam-dir out/adam --out out/define.md   # 人读 Markdown

# P1-2 · SDTM 输入预检（缺失源 / SEQ 唯一 / ISO 日期 / 必填非空；Reject 级阻断退出码 1）
python scripts/sdtm_preflight.py --sdtm out/sdtm python scripts/sdtm_preflight.py --sdtm out/sdtm --out out/preflight.json

# P1-3 · 研究级验收报告（四段式；复用 rule_contract + p21_check；末段 EXECUTION BLOCKER 门控）
python scripts/study_report.py --adam-dir out/adam --out out/study_report.md

# P2-1 · 统一规则注册表（主流校验工具 ADaM 456 条 + 内部契约 30 条 → references/rule_registry.json）
python scripts/build_rule_registry.py --out references/rule_registry.json

# P2-2 · 血缘 × 规则挂接：变量节点挂接 主流校验工具 规则索引（schema 升 1.1）
python scripts/metadata_lineage.py --emit --out out/lineage_p21.json

# P2-3 · TCM 中医扩展包（SYNDTYPE/SYNDSCORE/SYNDEFF/TMHIST/FORMULACD + SYNDCHG）
#   声明见 spec/adam_spec_tcm.yaml；变量参考见 references/tcm-variables.md

# P3 · 规则库治理：规则快照随技能包内置，刷新由维护方在开发期执行（开发期工具不随包发布）


输入 SDTM 目录须含 `sdtm_dm.csv`（必填）；`sdtm_ex.csv` / `sdtm_ae.csv` / `sdtm_lb.csv` / `sdtm_vs.csv` 可选，缺失时对应数据集自动跳过。 输出：`adam_adsl.csv` / `adam_adae.csv` / `adam_adlb.csv` / `adam_advs.csv` / `adam_adtte.csv`。未实现的子集不会阻断其它数据集；可加 `--validate` 在产出后串联 P0-1 主流校验工具 校验（Reject 未清零则退出码 2）。

## 5.9 反向追溯闭环试点（P1 · 淡九流 2026-10-19 情报落地）

> 来源：淡九流《报告里这个数，AI 怎样一路查回源数据？》（2026-10-19）。核心：从 TLF 结果差异沿 TLF→ADaM→SDTM→源记录反向追溯；分子/分母双路径；三类信息（规格/程序/运行时）并存且允许不一致；26 条确定性静态规则先行 + LLM 语义审查在后。

**试点设计（落地为可回放验证夹具）**：

1. **固定资产包**：一张 AE 汇总表 + 固定版本 SAP/规格/程序 + ADSL/ADAE/SDTM + 来源标识（每条记录带 `spec/src/runtime` 三元来源标记）。
2. **注入 5 类预确认错误**：
   - `E1` 分母漏无 AE 受试者（仅从 ADAE 取人，漏掉实际治疗组无 AE 记录者）；
   - `E2` 事件重复计数（去重逻辑缺失）；
   - `E3` 日期边界（治疗期间标志 vs 事件日期跨窗）；
   - `E4` 旧版映射（SDTM→ADaM 沿用过期推导）；
   - `E5` 故意缺失来源关系（某 TLF 数字无法回溯到 SDTM 源记录）。
3. **验收口径**：定位率（5/5 必中）、误报数、人工判读量、断链时是否报「证据不足」（承接 §22.29 缺口显式化）。静态规则（确定性）先行命中不得被 LLM 语义审查静默删除。
4. **双路径回溯**：分子追 TLF 筛选去重→ADAE 资格与治疗期间标志→事件/给药日期→源记录；分母追 TLF 分母程序→ADSL 安全标志与实际治疗组。

## 5.10 SUPP→NSV 影响评估清单（P1 · CDISC 2026 / PharmaSUG DS-354）

> 来源：CDISC 2026 盘点 + PharmaSUG 2026 DS-354。SUPP（QNAM/QVAL 纵向表达）将改为关联数据集中的**列**表达（NSV），支持变量级元数据与数据类型；不是往标准父域随意加变量。影响面：映射规格、元数据、生成程序、下游读取逻辑、既有宏/检查兼容性。

**评估清单（由维护方在开发期登记，先选一个代表性域做对比，不一次性迁移）**：

1. 映射规格：列出当前依赖 SUPP 的域与 QNAM，标注 NSV 列化后的等价变量与元数据。
2. 变量级元数据：SUPP 的 QLABEL/QORIG/QEVAL 须迁移为 NSV 列级元数据。
3. 生成程序：既有的 SUPP 拼接/拆分宏须改写或替换；admiral 等派生路径须验证 NSV 输入。
4. 下游读取：ct-tlf / Define-XML 读取 SUPP 的逻辑须改为读 NSV 关联数据集。
5. 检查兼容：主流校验工具 / 自定义规则对 SUPP 的检查须新增 NSV 等价检查，旧 SUPP 检查标记弃用。

## 5.11 Pharmaverse 全流程审计自动化验收参照（2026-11-02 情报新增 · 源资科技）

> 来源：源资科技《PharmaRUG 直击｜Positron + AI 驱动的统计编程新实践》（2026-03-30）。核心：Pharmaverse 实现 SDTM/ADaM 转换、TLF 生成、全流程审计自动化。

**验收参照**：

1. ADaM 派生（admiral 等）须内置审计追踪，与 ct-datacheck §11.1 验收三件套协同。
2. 转换 + 审计一体，输出可对照 ADaMIG / Define-XML 校验（主流校验工具 等价）。
3. 可复现：同输入同输出，承接 §22.7。

## 6. 测试与验证（§17.2 模拟验证）

- 回归基线由 ct-base 统一维护，技能包内不含测试脚本与 fixture；可用 `ct-synthdata` 生成的合成 ADaM / SDTM 作回归输入（零真实 PII，符合 ct-base §17.5）。
- 回归覆盖范围：ADSL 推导规则（分析集划分、年龄分组、治疗组透传、时间线逻辑）；BDS/OCCDS 推导规则（ABLFL 唯一性、BASE 恒定性、CHG 基线留空、PCHG 除零保护、基线标志优先级、基线不可判定时的缺失传播、TRTEMFL、首次发生标志、日期解析与 ADY 边界）；规格驱动回归（YAML 子集解析器、JSON/YAML 规格加载与校验、按规格字段投影、变量集裁剪、colmap 合并、PARAMCD 白名单）。
- 质量门回归：规则契约、血缘挂接、Define-XML 导出、SDTM 预检、研究级验收报告、规则注册表一致性。
- **五级自检评测口径**：L1 Routing → L2 Code Quality → L3 Execution → L4 Structural Match → L5 Value Match（锚点值抽检 + 浮点容差；`rule_contract.py` 独立契约比对）；L2/L4/L5 门控落地列为待办（见 §11）。

### 6.1 产出核对视图（§21 语义层吸收）

`core_validate.py` 走外部 CDISC CORE 引擎校验 ADaM（引擎自行读 `.xpt`），但**人工核对**（按受试者/参数/访视抽查派生值、核对日期精度）由 ct-base 共享语义层提供（只读查看工具不随本技能包发布），口径见 `references/dataset_review_view.md`。

强制口径：三行表头（Name/Label/Format 同屏）、缺失码分列（`._ < . < .A…< .Z`）、日期先格式化阅读再核 SAS 存储值、WHERE 语法错 fail-closed。**不替代** `core_validate.py` / `rule_contract.py` 的规则与契约校验，二者是「查看 vs 校验」分工。

## 7. 上下游与协作

> 全库统一口径见 `ct-base/references/dm_pipeline_contract.md`（v1.0，2026-11-11 定，2026-12-24 补回落盘）。本技能与 `ct-sdtm`、`ct-datacheck` 构成「两个转换站 + 两道横切 Gate」，非三站串联。

- **上游**：`ct-sdtm`（→ `ct-datacheck` 核查后）。
- **下游**：`ct-analysis`（ARD）、`ct-tlf`（TLF）、`ct-csr`（结果）。
- 是 ⑥⑦ 阶段几乎所有产出的数据源头。

## 8. 溯源与合规（ct- 全库硬规则）

- 输出的每条规范性断言须可溯源到 `references/` 章节或官方条款 / 文号（ADaMIG v1.1、Define-XML v2.1）。
- 无法溯源的断言须显式标记 `⚠️ 官方核实` 并提示用户对照官方原文核实。
- 涉及「现行版本 / 状态 / 截止日」的时效事项，仍须走官方核实。

## 9. 相关技能（ct- 库，agent 直接串联，无中央编排层）

- **同档相邻**：`ct-sdtm`（标准化）、`ct-datacheck`、`ct-analysis`、`ct-tlf`、`ct-csr`、`ct-submission`。
- **下游消费方**：`ct-analysis` / `ct-tlf` / `ct-csr`。
- **权威映射 / 分级**：`ct-base/BASE.md` §1.5 / §9 / §11 / §17。

## 10. 扩展方法论参考（同类开源工具 迁移）

以下方法论文件提取自 同类开源工具资料库（同类开源工具, MIT），补充 ct-adam 的数据清洗、基线表与终点提取能力：

- `references/data-cleaning-checklist.md` — FDA/EMA 就绪数据清洗
- `references/baseline-extraction.md` — 基线特征提取规则
- `references/outcome-extraction.md` — 临床终点提取
- 五级自检评测口径（L1 Routing → L5 Value Match）与 DAG 节点型提示模板由维护方在开发期维护，不随技能包发布

## 11. 升级轨道与遗留缺口

**版本历史（v0.1.0 脚手架 → v0.2.0 真实实现 → v0.3.0 U3 落地 → v0.3.1 U6-XPT → v0.3.2 规格驱动 G+H → v0.3.3/v0.4.0 K1+K2+K3 SDD 三件套 → v0.4.1 K4 血缘 → v0.4.2 文档失真修复 → v0.4.3/0.4.4 评测升级 → v0.4.5 I-1~I-4 质量门控与合规强化 → v0.5.0 Q2 CORE 外置校验轨）**：完整记录见 [CHANGELOG.md](CHANGELOG.md)（单一真源）。

**本轮 I-1~I-4 已补齐的能力**（承接 v0.3.1/v0.4.1 遗留，落地于 v0.4.5）：

- **U4 并入主引擎**：`adam_build.py` 已把 ADTTE 并入主引擎（`--datasets ADTTE` 正常产出），并新增 `--validate` 钩子串联 P0-1 主流校验工具 校验（Reject 未清零退出码 2）；`adtte_derive.py` 保留为独立 CLI 兜底。
- **U6 Define-XML 可追溯元数据导出**：`scripts/define_xml.py`（P1-1）导出 Define-XML v2.1（`def:Subclass` 区分 BDS/OCCDS，自校验 OD0001/OD0022/DD0006）。
- **P0-1/P0-2 主流校验工具 ADaM 校验引擎 + Data Fitness Score**：`scripts/p21_check.py`（七类结构化检查器 + 评分 A/B/C/D），本地静态规则快照。
- **P1-2 SDTM 输入预检 / P1-3 研究级验收报告**：`scripts/sdtm_preflight.py` / `scripts/study_report.py`。
- **P2-1 统一规则注册表 / P2-2 血缘×规则挂接 / P2-3 TCM 扩展 / P3 治理脚本**：`build_rule_registry.py` + `references/rule_registry.json` / `metadata_lineage.py` 的 主流校验工具 索引/ `spec/adam_spec_tcm.yaml` + `references/tcm-variables.md` / `refresh_p21_rules.py`。

**仍待补的缺口**：

- **U5 TRACE/DERIVATION 元数据变量**：当前已有 `SRCDOM`/`SRCSEQ` 溯源列 + 规格驱动输出的 `TRACE` 列 + 构建后自动产出的 `traceability.csv/json` 监管可直读溯源汇总（v0.6.0 接线）；ADaMIG 要求的完整 traceability 变量（如 SRCDOM 扩展到全部 BDS 变量级）待逐域补齐。
- **L2 结构门控**（`--validate-structure`）已落地；**L3/L5 断言集**已由 `adam_assert.py`（v0.6.0）落地：记录级 A01 / 变量级 A02 / 业务规则级 A03–A10 + 锚点 spot-check（蓝本：公开文献五级评测三分类 + 浮点容差经验）；与 AI-201 5 域 13 断言基线的逐域对齐扩充待后续版本。

**版本**：v0.9.8 ｜ **更新**：2026-11-24 ｜ **License**：MIT ｜ **档位**：B（输入涉密）

**v0.9.8 新增（CDISC Pilot01 双份核查驱动的引擎加固，引擎 0.4.0 → 0.5.0）**：
三个 SAP 口径开关（默认值全部向后兼容，均写入 `build_manifest.json.buildOptions` 且 `--repro-check` 同步透传）：
`--adsl-population`（ADSL 受试者集合 = ALL/SAFFL/ITT/FAS/PPS，过滤后为空回退全量并告警）、
`--ae-window-days N`（TRTEMFL 上限 = 末次给药 + N 天，默认不设上限）、
`--ae-partial-date-impute`（none 默认留空不猜 / day-first 对 YYYY-MM 补当月 01 日并置 `ASTDTF='D'`）。
ADAE 变量集新增 `ASTDTF`（插补标志，ADaMIG §4 可追溯性）；伪代码规则、Define-XML 标签、traceability 说明同步。
Pilot01 实锚：ADSL 254（ITT）、ADAE 1191、TRTEMFL=Y 1126、AESER=Y 3 全部对齐 GT，TRTEMFL 逐记录一致 1180/1191。

**v0.9.7 新增（AI-278 二次深读增量）**：`study_context.py`（K5 研究上下文：语义分块 + 双层检索 +
七类派生参数抽取 + 证据链接 + 分数纪律）；`metadata_lineage.py` 增 `--snapshot` / `--diff` / `--txn-log` （K6 离线变更检测与待办生成）；`--tfl-consumers` 接入 ct-base 跨技能血缘契约 v1.0，替换 TFL 硬编码。

---

## AI 生成治理（ct-base §22）

> 本技能受 `ct-base/BASE.md §22`（AI 生成资产治理，2026-10-18 新增）约束。来源依据：`ct-base/references/cdisc2026_ai_challenge.md`。既有 `AI_ADAM_GENERATION_DRAFT.md` 已对齐 §6.9（AI 生成物标识 + 人工确认门）。

| §22 义务 | 适用项 | 本技能状态 |
|---|---|---|
| §22.1 歧义即停 HITL 闸门 | 生成前 gate、禁 AI 补全口径 | 🟢 已对齐——`AI_ADAM_GENERATION_DRAFT.md` 已绑定 §6.9 + §5（出站脱敏）；LLM 只出草稿、须标识 + 人工确认门；`ai_suggestion_adjudicate.py` 把草稿建议落成机器可审裁决清单（AI 产出强制 PENDING，禁止 AI 代判） |
| §22.2 确定性生成 + 固定 seed | 派生 ADaM（确定性） | 🟢 已实现——Python 确定性引擎（同输入同输出，零随机源）；`--repro-check` 重跑 diff 自检闭环验证 |
| §22.3 三层 QC + LINEAGE + 可复现 | 结构/合规/跨域 + 溯源 + 重生成 diff | 🟢 已实现——L2 结构门控（`--validate-structure`）+ L5 语义断言集（`adam_assert.py` A01–A10 + 锚点 spot-check）+ `--repro-check` 逐 cell 重生成 diff + `traceability.py` 构建后自动接线（溯源汇总监管可直读） |
| §22.4 标准工件版本 pin + CT 离线快照 | ADaMIG 版本 pin | 🟢 已落地——`references/adam_version_pin.json`（ADaMIG v1.1 / adamct-2026-09-26 / Define-XML 2.1，对齐 ct-base `artifact_version_pin.schema.json`），构建时写入 `build_manifest.json` |
| §22.5 ALCOA+ 审计 | basis + processDefinitionVersion | 🟢 已对齐——`build_manifest.json` 带 `processDefinitionVersion` 组合指纹（ct-adam@版本\|adamig@\|pin@）；AI 草稿建议落 `basis`（裁决清单强制字段，无 basis 校验报错） |
| §22.6 Control Mode | CM0–CM4 | 🟢 已实现——确定性派生 CM0（引擎直跑）；草稿建议/Phase1 验证结果 CM3（人工确认门）；`llm_fallback.py` 边界清单定义 CM 升降条件 |
| §22.10 独立 QC 操作隔离 + 规格出发 | QC 侧禁访问生产程序/日志；禁照生产代码倒推 | 🟡 规范已对齐——Phase1 验证结果走人工确认门；🔴 引擎层须补：AI QC 路径与生产派生路径的实例隔离（QC 仅见 spec），对齐 PharmaSUG 2026 AI-201 |
| §22.11 结构 + 列级值双层验收 | L1 结构 / L2 列级值 / L3 语义断言 | 🟡 部分——`--validate-structure`（L1）+ `--repro-check` 逐 cell diff（L2）+ `adam_assert.py` A01–A10（L3）三层已存在；🔴 `study_report.py` 须把「列级值匹配率」从内部指标升为验收报告必填项 |
| §22.12 QC Trace Tree 前置 | 生成前四元组审计 | 🔴 规划——AI 派生/QC 代码生成前先出 Trace Tree；**schema 采用 AI-201 附录 D**（variable_name / spec_ref / source_data / logic_steps / edge_cases 含 FLAGGED / ambiguities / verify_criteria / complexity），三步工序：出树即 STOP→人审→从已批准树生成代码且注释回链节点；ADSL（变量复杂度最高）先行试点，与 §22.13 路由联动；深度依据 `ct-base/references/qc_ai201_deep_analysis.md` |
| §22.13 复杂度路由 Decision Router | 按域/规格复杂度分级 | 🟡 立即可用——AI-201 实证 **ADSL 因变量复杂度更高被路由至加强审核**；照搬范式：ADSL/derivation 复杂域默认「AI 生成 + 加强人审」，BDS 类简单域可全自动；**路由特征最小集**：逐变量计数之外必含 LOCF/访视窗/插补规则（AI-201 ADADAS 误路由实证：97.1% 最低却全 AI 路由——阈值须用留出错误集校准）；路由决策写入 `build_manifest.json` |
| §22.14 自动 Code Review SOP 前置 | 生成代码先过 SOP 扫描 | 🔴 规划——入人工审前自动 SOP 扫描（编程规范/数据泄漏/结构完整性），高危一票阻断 |
| §22.18 规格就绪度 Gate | 六项评分 + 退回规格作者 | 🟢 已实现——`spec_drive.readiness_gate()` 六项评分（派生规则显式 / SDTM 源变量 / 边界文档 / 变量元数据 / 人群 flag / 访视时间），任一项缺失拒绝 `--derive` 并退回规格作者（exit 2 + 缺项清单）；与 Define-XML 前置拒绝衔接（§22.18，P1·i） |
| §22.19 读答案即泄漏 | repro-check 禁反推 | 🟢 已实现——`adam_build.repro_check` 显式 CL-005 守卫：推导输入仅来自 SDTM 目录，禁止 `sdtm_dir == out_dir`（答案目录）反推；`out_dir` 仅作只读基线比对，永不读作推导口径（§22.19 P0·f） |
| §22.23 RAG 方案结构化提取 | 方案 PDF → ADaM 派生规则抽取 | 🟡 规划——RAG 优先于独立 LLM（准确率 89.0% vs 62.6%）；覆盖终点/干预/入排/SoA/不良事件/随机化 6 类最低数据集|
| §22.20 SOP 规则基线 + 100% 追溯 | 最小规则集 + 全量追溯 | 🟢 已实现——`adam_assert` 合并 AI-201 附录 B 规则（CL-002 CHG 非空⇒BASE 非空 / CL-003 AOCCFL=Y⇒TRTEMFL=Y，均为 CRIT）与既有 A01–A10；`traceability.py` 派生↔规格（TRACE 列 + SRCDOM/SRCSEQ）覆盖率 100%（§22.20 P1·j） |
| §22.21 失配三类归因 | study_report 定根因 | 🟢 已实现——`study_report.classify_mismatches` / Coze `adam_engine.classify_mismatches` 将每项失配归因规格歧义 / 引擎缺陷 / 数据问题并回流规格作者；均值不失真、双峰按域分层（§22.21 P1·k；生成前 Trace Tree 标记待 §22.12 接入） |
| §22.31 固定预期核对 | 边界病例预期先于程序 | 🔴 规划——依 SAP 人工写死边界病例的逐人预期（`expected_cases.json`），AI 只生成测试用例；QC 前静态扫 CL-005，互比一致 **且** 固定预期双通过才签出（§22.31 P0·k；一手依据 2026-11-17 淡九流 / PharmaSUG AI-201） |
| §22.33 调用留痕 | 模型版本 + 提示词来源 | 🟡 部分——§22.28 四输入白名单已守；`audit_event.schema.json` 已增可选 `modelVersion` / `promptRef` / `ardCrossCheck`，ADaM 派生 AI 调用须填入（§22.33 P1·q） |

**红线**：LLM 自由生成 ADaM 草稿可采纳但须标识 + 人工确认门（§6.9）；绝不让 LLM 直出监管 ADaM 且不经确认（§22.7）。

<!-- auto-improve:IMP-1216-02-doc -->
### ADaM 规格预审与逐变量生命周期（`scripts/adam_spec_precheck.py`）

进入 ADaM 代码生成前先审规格五类缺陷：歧义/不可执行表述（baseline / appropriate / as needed 等）、隐含推导（Derived/Assigned 无描述、Predecessor 未写 源表.变量）、变量名与标识不一致、拼写错误、边界缺失（首/末条选取无 tie-break、未定义缺失值处理）。预审建议须经人工确认后才进入生成；逐变量执行「生成→沙箱执行→错误回馈重生成→QC 检查→通过者并入」，最大尝试次数超限升级给程序员；QC 三项：每受试者记录数、变量类型与长度、缺失/NA 模式。

```bash
python scripts/adam_spec_precheck.py --self-test
python scripts/adam_spec_precheck.py --input adam_spec_rows.json
```
<!-- /auto-improve:IMP-1216-02-doc -->

<!-- auto-improve:IMP-1216-03-doc -->
### 独立 QC 护栏：独立性是设计出来的（`scripts/qc_independence_guard.py`）

AI 辅助 ADaM 生产的 QC 须满足：QC 程序员 ≠ 生产程序员，且 QC 不得复用生产侧脚手架/代码/提示与响应历史；推导程序只允许吃规格与许可源输入（SDTM），参考输出（如已验证 ADSL）只能在比对阶段使用——禁止在推导阶段读参考输出反推分组（否则匹配率不构成独立性证据）；AI 产物必须经 HITL 签收并留版本与审计记录。

```bash
python scripts/qc_independence_guard.py --self-test
python scripts/qc_independence_guard.py --input qc_plan.json
```
<!-- /auto-improve:IMP-1216-03-doc -->

<!-- auto-improve:IMP-1225-02-doc -->
### 规格验证→代码生成→代码整编三阶段治理（scripts/adam_spec_three_stage_gate.py）

把 ADaM 规格到 SAS 代码的 AI 生成拆为三阶段并强制顺序：先规格校验（字段/类型/派生逻辑完整性、歧义清零）并人工确认，再逐变量生成并回写 Excel，最后整编（去重、风格统一、SAS 风格日志）。要求具备 JSON-safe 解析 + fallback、自适应分块防截断、限速与 Excel 回写等控制项；规格未批准或歧义未闭合前禁止进入生成阶段。依据 PharmaSUG 2026 AI-125（验证与生成解耦）。

运行自测：`python scripts/adam_spec_three_stage_gate.py --self-test`
<!-- /auto-improve:IMP-1225-02-doc -->

## 迁移契约（薄挂钩 · 接 ct-sas2r）

- 本技能接受 **SAS 来源输入**（`.sas7bdat` / `.xpt` / PROC / `%macro` / `PROC FORMAT CNTOUT` 等）时，其「SAS 来源形态 → R 等价输出」的**等价层、验证与隐式规则恢复**统一交由枢纽 **ct-sas2r** 处理，本技能不重复实现 SAS→R 翻译。
- **入口约定**：检测到 SAS 源即按 ct-sas2r `references/conversion_contract.md` 的 Tier 0/1/2 路由；本技能负责「领域正确」的 R 产物（见下），ct-sas2r 负责等价证据与回归核验。
- **等价 / 验证对齐**：数值过枢纽侧等价校验脚本；受控术语以 CDISC CT 为真相源；五大分歧（舍入 / ties / 缺失 / 日期原点 / 收敛·自由度）在 ct-sas2r 统一处理。
- **编排**：由 ct-sas2r U8 分域编排驱动本技能完成单域等价迁移并比对。
- **本域 R 产物形态**：ADaM 派生用 `admiral` 的 `derive_vars_*` 逐层对齐（派生逻辑保真）；golden test + 主流校验工具 核验。
- **可执行入口（2026-12-21 落地）**：上述契约此前只有文档声明，现已补成闭环——
  - 枢纽侧桥接入口：SAS 单元 → 枢纽 `try_template` → R 代码 + 模板ID + 证据 + `divergence_notes` 的 JSON（单一真源，不复制模板逻辑）。
  - 本技能侧 `scripts/sas2r_migration_adapter.py`：调桥接 → `code_validator.R --lang r` 静态校验 → 四态报告（blocked / needs_review / migration_ready / validated），并按模板给出 `admiral::derive_vars_*` 对照提示。
  - 用法：`python scripts/sas2r_migration_adapter.py --benchmark P084_adae.sas:61,P026_lb.sas:32 --out-dir out/sas2r_migration`。
  - 边界：等价层由枢纽产出、本技能只做领域校验；静态校验**不等价于**运行时逐格比对，真正等价证据来自桥接回传的 `evidence`（sas_executed / samples / LCB）；闸门拒绝返回 `needs_review`，绝不伪造翻译。
  - **Web 工作台入口（2026-12-21）**：侧栏「校验评分」组新增「迁移核验」视图（`workbench/publish-v2/wb_sas2r_migration.js`）。前端**只发 V2 五键信封**（经主页面 `post()` → `/api/coze` → V2 `/run`），服务端按 `skill=ct-adam` 分发到 `scripts/adam_engine_api.py::adam_sas2r_migrate`，由服务端调枢纽桥接；工作台**零本地计算、零 scripts 直调**（ct-base §6.2.1 硬规则）。展示四态 / evidence / 分歧说明 / R 代码 / admiral 对照提示。未发布（仅本地）。

<!-- auto-improve:IMP-1216-05-doc -->
<!-- auto-improve:IMP-1216-05-doc -->
### ADaM生成质量四分开评估（scripts/adam_fourway_quality_gate.py）

p21_conformance；specified_derivation_correctness；clean_rebuild_semantic_equivalence；workload；four_reports_separated；self_revision_not_proxy_for_correctness。核查清单缺项或命中硬红线闸门时不得通过。

运行自测：`python scripts/adam_fourway_quality_gate.py --self-test`
<!-- /auto-improve:IMP-1216-05-doc -->
<!-- /auto-improve:IMP-1216-05-doc -->
