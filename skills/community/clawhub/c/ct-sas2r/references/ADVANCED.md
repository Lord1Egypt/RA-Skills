# 技术实现与命令参考（ct-sas2r）

> 本文件承接 `SKILL.md` 外移的全部技术细节：脚本清单、命令参数、后端载荷、增强资产与竞品对标。面向开发者与维护者，不随 README 对外披露。

### 执行位置判定（2026-11-30）

- **后端 action**（确定性计算，权威副本在 `ct-r-backend/src/r_engine/sas2r/lib/`）：`plan` / `catalog` / `inventory` / `macro_scan` / `equivalence_check` / `dataset_validate` / `xpt_define_crosscheck` / `divergence_align` / `format_to_metacore` / `report_to_rtables` / `orchestrate_domains` / `validate_code` / `adjudicate` / `triage`，以及 2026-11-30 迁入的 `cross_dataset_check` / `macro_complexity` / `proc_ast_extract` / `sas_dependency_graph` / `tlf_artifact_audit` / `tlf_block_audit`。本地已无 `scripts/` 目录，计算脚本仅存于服务端源码真源（2026-11-30 清理遗留冒烟测试器）。
- **保留本地 CLI 的例外**：`contract_integrity.py`（action 名 `check_contract`）检查「兄弟叶子技能目录 + SKILL.md 迁移契约」，依赖本机 `skills/` 目录树，云端 R 后端无该目录，保留本地；另 6 个开发/构建/审计工具——`devtools/build_thin_links.py` / `devtools/build_transitional_workbench.py` / `devtools/check_rules_sync.py` / `devtools/check_evidence_rules.py` / `devtools/r_locate.R` / `wb_ui_check.py` 类——属开发期资产，既非运行时计算也非网页前端，保留本地由维护者/智能体调用。
- **网页可直调 vs 需智能体**：单文件入参的 `validate_code` / `triage` 已在工作台提供按钮（上传后经 `/api/proxy` → 服务器 R 后端）；`adjudicate` 需要整个证据目录（`--dir`），网页上传通道只支持单文件，改由智能体经服务器后端执行——工作台「查看裁定命令与证据阶梯」按钮提供命令模板。
- **部署边界**：本地 `ct-r-backend/src/r_engine/sas2r/lib/` 是源码真源；工作台 `/api/proxy` 实际指向公网网关 `https://ct.medstatstar.com/backend/r/run`。新增/更新 action 后必须另行部署到线上 R 后端才会生效，本地改源码不自动生效。
- **客户端单一真源（2026-11-30）**：全技能只有 `adapters/v2_client.py` 一份发信实现。网页端 `workbench/server.py`、Agent 端 `adapters/backend_actions.py`、兼容层 `adapters/coze_client.py` 全部 import/委托这一份——端点默认值、V2 信封拼装、鉴权与解析逻辑集中单点维护，杜绝多副本漂移。`workbench/v2_client.py` 旧副本已移除。两种使用形态（网页 / Agent 对话）调用同一后端、同一契约。

## 1. 参考与脚本清单

### 方法论与契约

| 文件 | 用途 |
|---|---|
| `references/sas_r_equivalence_catalog.md` | SAS↔R 算法等价目录，人读真源之一 |
| `references/validation_sop.md` | IQ/OQ/PQ、renv、双重编程验证 SOP |
| `references/migration_playbook.md` | 分阶段迁移手册 |
| `references/conversion_contract.md` | Tier 0/1/2 契约与数值分歧 §5（权威完整版） |
| `references/coze_frontend_backend.md` | 历史设计基线 v2；旧链路已停用，仅作追溯 |

### R 脚本

| 脚本 | 用途与参数 |
|---|---|
| `ct-r-backend/lib/xpt_define_crosscheck.R` | XPT + Define-XML + 规范 / 受控术语交叉核对；可选接校验工具解析 `report.xml`，未安装时跑本地代理规则集 DS001 / VAR001-004 / DEFINE001-002 / SPEC001 / CT001 |
| `ct-r-backend/lib/format_cntout_to_metacore.R` | PROC FORMAT CNTOUT → metacore 受控术语 |
| `ct-r-backend/lib/report_to_rtables.R` | PROC REPORT → rtables 表壳 + 实时建表 + 生成脚本 |
| `ct-r-backend/lib/dataset_validator.R` | Tier 0 数据集读入审计：无损读入、标签/格式属性保留、类型映射、28 态缺失保留；`--ref` 复用 `ct-r-backend/lib/equivalence_check.R` |
| `ct-r-backend/lib/divergence_helpers.R` | `survival_ties_align` / `sas_missing_map` / `sas_date_to_r` / `sas_row_sum` / `sas_row_mean` / `sas_row_sd` / `sas_row_var`；SAS 单值 std/var=0 已对齐；收敛·自由度属 SAP 登记项不脚本化 |
| `ct-r-backend/lib/inventory.R` | U1 组合盘点：制品类型 / 宏库计数 / NONMEM 标记 |
| `ct-r-backend/lib/macro_scan.R` | U6 静态扫描：宏签名、参数、被调用宏、调用图 |
| `ct-r-backend/lib/macro_complexity.R` | U6 R1b 复杂度分级：`confidence=1−score/15`，HIGH≥0.75 规则候选 / MED 0.50–0.75 需 HITL / LOW<0.50 全量 HITL；只产候选清单不产 R 代码 |
| `ct-r-backend/lib/proc_ast_extract.R` | U3 PROC 语句结构化抽取：VAR/BY/CLASS/WEIGHT/OUTPUT/TYPES/WAYS → CSV/JSON；不判等价、不产 R 代码 |
| `ct-r-backend/lib/tlf_artifact_audit.R` | U5/U7 TLF 文件级闸门：RTF 宽表 / PDF %%EOF / PNG IEND / listing 132 列，零行检出 |
| `ct-r-backend/lib/orchestrate_domains.R` | U8 分域编排：`--plan` 规划 / `--run` 跨域核验聚合 / `--demo`；读 `config/domain_orchestration.json` |
| `ct-r-backend/lib/validation_bundle.R` | U5 可追溯证据打包：sessionInfo + 各验证产物清单 |
| `devtools/r_locate.R` | 打印解析到的 Rscript 路径 |
| `ct-r-backend/lib/rounding_normalize.R` | 委托 `sas2r::sas_round`，包缺失时内置回退；`--demo` 6/6 含 1.005 |
| `ct-r-backend/lib/equivalence_check.R` | 委托 `sas2r::compare_datasets` strict profile，输出 CSV 列不变；`--profile strict|lenient` |
| `ct-r-backend/lib/equivalence_check_strict_meta.R` | 严格增强版：`--profile strict_meta` = 1e-8 绝对容差（对标 PROC COMPARE `criterion=1e-8`）+ 列结构闸门；默认 strict/lenient 行为不变 |
| `ct-r-backend/lib/tlf_block_audit.R` | 方法输出块内容级检查，配 `references/cdisc_method_output_specs.md`（39 个方法清单）：test_result / type3_tests / ls_means / survival_table 等 |
| `ct-r-backend/lib/cross_dataset_check.R` | ADSL↔ADaM 同名列一致性：`--adsl <csv> --adam <csv> --keys USUBJID --cols AGE,SEX,RACE` |
| `ct-r-backend/lib/sas_dependency_graph.R` | `%include` / `%macro` / libref / 数据集读写扫描，输出 `execution_order` 与环检测；优先委托 `sas_preflight`，输出 JSON |
| `ct-r-backend/lib/provenance_chain.R` | 哈希链审计：每次验证 append 到 `ledger.jsonl`；`--verify` 检测篡改/断链/分叉；`--record` 自动计算文件 SHA256 |
| `ct-r-backend/lib/delivery_verdict.R` | 四态裁定器：读证据目录裁定 blocked/needs_review/migration_ready/validated；E0–E5 + revision(SAS 源 SHA256) 绑定；只降级不自动升级；validated 须外部 signoff.json 双签；输出 validation_dossier.md；`--demo` 6 场景 |
| `ct-r-backend/lib/divergence_triage.R` | 双模式分诊：explained/accepted/deviation；非临床产 business_rule_recovery.md，临床 deviation 升级 HITL；保守签名，无 `.*` 兜底；`--demo` |
| `ct-r-backend/lib/code_validator.R` | 零模型静态验证：SAS 模式查结构配平/依赖/分歧触发信号（复用 evidence_rules 的 `source_signal`）；R 模式查禁止项 / allowlist 越界 / SAS 语义痕迹 / 括号配平；不执行、不读参考输出、不下等价结论；输出 code_validation.json + 兼容四态闸门的 preflight.json / review.json；`--demo` 5 场景 |

### Python / 配置 / 测试

| 文件 | 用途 |
|---|---|
| `devtools/check_rules_sync.py` | 规则库 11 条与两处定稿 md 表一致性机检 |
| `devtools/check_evidence_rules.py` | evidence_rules.yml/json 一致 / id 唯一 / 必填字段 / 正则可编译；PyYAML 缺失为 PARTIAL 非 FAIL |
| `ct-r-backend/lib/contract_integrity.py` | U8 枢纽契约机检：5 域契约齐全 / 叶子技能存在 / verify 脚本可达 / UI handoff 完整 / 无重复 slug；`--demo` 绿/断双场景 |
| `config/rules/divergences.yml` | 11 类数值分歧机器可读规则库，只读派生自 §6 |
| `config/rules/evidence_rules.yml` / `.json` | 13 条实证规则单一真源，含 `source_signal` 源码级触发正则 |
| `config/allowlist.json` | required = haven/xml2；optional = metacore/rtables/tfrmt/magrittr/jsonlite；ecosystem = pharmaverse |
| `config/domain_orchestration.json` | U8 机器可读分发表，兼 U2 等价目录结构化后端 |
| `tests/golden_cases/run_golden.py` | 9 项全链路 golden case：舍入边界 / 等价 CSV 契约 / 规则库 / 依赖图 / LLM 方言 |

**R 运行时可配置 / 自适应**：解析优先级为环境变量 `CT_SAS2R_RSCRIPT` → `config/allowlist.json` 的 `r_runtime`（文档默认）→ `r_runtime_candidates` 顺序探测 → R 自带 `R.home("bin")` → PATH 裸 `Rscript`。发布 / 跨机无需改脚本，只改 env 或 allowlist。

## 2. 后端调用示例

唯一调用形态：客户端发 v2 信封到 R 后端 `POST /run`，R 后端经 `CT_PY_BACKEND_ENDPOINT`（默认 `http://127.0.0.1:5001/run`）转调 Python 后端的 `ct-sas2r` 方言；密钥只在服务端 `meta.llm_config` 内存态传递。

```bash
curl -sS -X POST https://ct.medstatstar.com/backend/r/run \
  -H 'Content-Type: application/json' \
  -d '{"v":2,"skill":"ct-sas2r","op":"analyze",
       "meta":{"query_origin":"sha256:...","llm_config":{"provider":"...","model":"..."}},
       "body":{"action":"translate","data":{"sas_source":"proc sort data=a; by id; run;","locale":"zh"}}}'
```

`llm_config` 放 `meta`（Py 后端读）或 `body.params`（R 代理读，二者等价）。无可用模型时后端返回 `engine=unavailable` + `llm_error` 的规则回退结果，不得冒充大模型结论；判断只看 `engine` 字段，不看 HTTP 状态码。

## 3. 跨技能协作与工作台

- 各 CT 技能末尾加「迁移契约」小节，声明「SAS 来源形态 → R 等价输出」映射，重活交本枢纽；入口由 ct-advisor 识别迁移意图后转入。
- 薄连接采用「机制下沉、内容上收」：`ct-base/workbench/wb-thinlink.js` 由叶子工作台挂载，只做 SAS 来源检测 / 入口提示 / 深链回流；单一真源为本契约 + `domain_orchestration.json` 的 `ui_handoff`，由 `devtools/build_thin_links.py` 生成 manifest。
- B 档工作台搭载 `wb-deid-gate.js`（逐字节复制、MD5 一致），以 `WBDeidGate.init({terms, onMapping, onBlock})` 启用；「脱敏与出域闸门」视图承载词表配置 / 占位符映射 / 模拟出域 fail-closed 验证，无 opt-out。
- 共享资产不复制：`r_consortium_pilot_ref`、`define_xml_kit`、`r_libs.py`、`i18n.py`；校验工具为外部工具，经 `ct-r-backend/lib/xpt_define_crosscheck.R` 调用。

## 4. CDISC 官方资产增强（2026-11-29）

基于 CDISC 官方快照提炼原则，不照搬代码：等价核验 strict_meta 档、方法输出块核验（39 方法清单）、跨数据集一致性检查。三者均为可选增强，不改变四态交付与 E0–E5 证据阶梯。

## 5. 领域知识包与诊断角色（2026-11-29）

- `domain_skills/` 下 6 个按需加载包（行对齐 / 缺失排序 / 统计默认值 / 宏执行 / 原生图形 / tidyverse 风格），由 `domain_skills/INDEX.md` 定义 `flag → 包 + priority`；静态扫描产 flags 后按 priority 降序加载，`priority=100` 包须在写 R 代码前加载；与 `divergences.yml` 冲突以 divergences 为准。
- `references/diagnostic_roles.md` 定义两个咨询层角色（preflight-diagnosis / report-diagnosis），结构化 JSON 输出契约；五分类：sas_source / configuration / missing_resource / suspected_tool_bug / undetermined；不因比对失败建议改 SAS，疑似工具缺陷用合成数据提 issue；诊断不改四态交付，只作 HITL 输入。
- `references/catalog_addendum_20261129.md` 补入箱线图分位数 / 图形内重算 / format 截断等 5 类分歧。
- `ct-regress/scripts/rule_effectiveness.py` 读 provenance/compare 按 rule_id 统计修正成功率与相对基线 lift；属相关性归因，不替代统计结论。

## 6. 竞品差异化护城河

| 护城河 | 竞品状况 | 可执行资产 |
|---|---|---|
| 监管级验证递交全链 | 竞品声明不作 validation sign-off | `ct-r-backend/lib/delivery_verdict.R` 四态 + E0–E5 + revision 绑定；validated 须外部双签 |
| CT 生态枢纽 U8 | 单体翻译器，无跨技能编排 | `ct-r-backend/lib/contract_integrity.py`：5 域契约机检，实测 5/5 全绿 |
| 双交付模式 | 纯临床 | `ct-r-backend/lib/divergence_triage.R`：explained/accepted/deviation 分诊 + 业务规则恢复 |
| 机器可读规则库 | 规则硬编码在 prompt | `evidence_rules.yml/.json` + 一致性机检 |
| 实证回测闭环 | 无 held-out set | `rule_effectiveness.py`：按 rule_id 统计 lift |

规则库为派生真源：先改 `references/sas2r_benchmark_rules.md` / `catalog_addendum_20261129.md`，再同步 yml/json 并跑机检。`rule_effectiveness.py` 归 ct-regress，本技能只持规则库与裁定/分诊/契约机检。

## 7. 代码级验证入口

`ct-r-backend/lib/code_validator.R` 补上「把一段代码丢进去直接判定可不可信」的入口，在拿到 SAS 参考输出之前即可用。SAS 源预检：结构配平（`%macro/%mend`、DATA/PROC↔RUN/QUIT）、依赖（`%include`/libref）、分歧触发预判（STDY/D01/BLOCK/FREQ）。R 翻译后静态审查：禁止调用（install.packages / setwd / readline）、包 allowlist 闸门、SAS 语义痕迹（base `round()`/`quantile()` 默认、`sort`/`order` 无 `na.last`、merge hygiene、boxplot hinges）、括号配平。输出接入四态闸门 E0；实测真实 SAS 样本 → needs_review，preflight.json 被 delivery_verdict 正确消费。
