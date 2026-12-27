# ct-adam 实施模板目录

> 用途：ct-adam 实施 SOP（`ct-base/references/specs/CT-ct-adam-证据生成实施SOP_2026-12-04.md`）配套模板。
> 纪律：模板是正式实施件，落 `templates/`；实际证据仍只落 `var/`（双 ignore 排除）。
> 不升版、不发布、不推送；改 SKILL.md 或生产代码须用户明确授权。
> 本目录共 **32 件模板 + 1 份索引（README）**：基础 7 件（第一轮）+ 扩展 19 件（A–F 六组）+ P0/P1 补齐 6 件（G 组）。

## 一、基础模板（7 件 · 证据生成输入/输出）

| 文件 | 用途 | 配套真源 / 校验入口 |
|---|---|---|
| `spec_template.yaml` | 数据集 Spec 模板：字段裁剪 / `colmap` / `params` | `spec/adam_spec_sample.yaml`、`spec/adam_spec_tcm.yaml`；`python scripts/spec_drive.py --spec templates/spec_template.yaml --validate` |
| `rule_contract_template.yaml` | 业务规则契约模板（人写验收规则） | `references/adam_rule_contracts.yaml`；`python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --self-test` |
| `boundary_case_template.yaml` | 边界用例模板：最小 SDTM 输入 → 人写期望派生值；含 A3 口径变更反例（P4，永不 high） | 同上；新增用例后跑 `tests/run_sop_poc.py` |
| `derivation_rule_template.py` | `DERIVATION_RULES` 新增条目模板（K1 伪代码中间层） | `scripts/pseudocode.py`；语义须与 `scripts/adam_build.py` 一致 |
| `evidence_schema.json` | 精度证据快照 JSON Schema **v1.1**（四轴 `axis` / `dependencies` / `dependency_status` / `fixture_conformance`） | `ct-base` §1.5.3 / §1.5.5 / §1.5.7；产物由 `poc_derivation_precision.py` 生成，runner 做实例校验 |
| `precision_report_template.md` | 精度报告人读版骨架（A1/A2/A3 分轴 + 依赖 + 扰动 + 覆盖缺口 + 归因 + 100% 适用边界） | `var/derivation_precision_report.md` |
| `sop_checklist_template.md` | SOP 试运行验收检查表骨架 | `var/sop_run_report.md` |

## 二、A 组 · 证据链配套缺件（3 件 · P0）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `golden_fixture_registry_template.yaml` | 外部真值夹具登记（路径 / 版本 / 兼容变量白名单 / 口径排除项） | 实施 SOP §2；`poc_derivation_precision.py::SDTM_DIR / GOLD_DIR` |
| `known_divergence_template.json` | 三类归因中的「真实语义分歧」登记卡，回写 `evidence.notes.known_divergence[]` | 实施 SOP §6；`evidence_schema.json` definitions.unit |
| `incremental_change_template.md` | 105 条规则覆盖缺口的增量变更单与重跑决策 | 实施 SOP §7 / §8（P2 增量对照） |

## 三、B 组 · 研究上下文与 SAP 口径（4 件 · P1）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `study_context_candidate_template.md` | 七类派生参数候选卡（证据链接 / PENDING / score 免责） | SKILL.md §3.7、§22.23；`scripts/study_context.py` |
| `spec_candidate_template.json` | `--emit-spec-params` 候选规格参数结构 | `scripts/study_context.py::emit_spec_params` |
| `expected_cases_template.json` | §22.31 人写死边界病例逐人预期（零 PII、禁反推） | §22.31；`QC 前静态扫 CL-005` |
| `qc_trace_tree_template.json` | §22.12 Trace Tree（AI-201 Appendix D schema），ADSL 先行 | `ct-base/references/qc_ai201_deep_analysis.md` |

## 四、C 组 · AI 治理与调用留痕（2 件 · P1）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `ai_suggestion_template.json` | AI 建议裁决清单（target/suggestion/basis，强制 PENDING + REOPENED 历史） | `scripts/ai_suggestion_adjudicate.py`；§22.5 |
| `ai_call_audit_template.json` | ALCOA+ AI 调用审计事件（含 modelVersion/promptRef/ardCrossCheck） | `ct-base/assets/audit_event.schema.json`；§22.33 |

## 五、D 组 · 血缘与跨技能交接（3 件 · P1）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `lineage_bundle_template.json` | `*-lineage-bundle.json` 交接格式（四层节点 ID + 有向边） | `ct-base/references/lineage_contract.md` v1.0 §3 |
| `tfl_template_map_template.json` | 非标准参数名 → 标准 TFL 模板槽位只读映射 | lineage_contract §3.1；`metadata_lineage.py --tfl-template-map` |
| `lineage_change_todo_template.md` | `--diff` 变更概览 + 影响传播 + 待办（owner 待分配 / PENDING） | `metadata_lineage.py --diff`；K6 |

## 六、E 组 · 交付与合规产物（5 件 · P1）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `xpt_labels_template.json` | XPT 变量标签扁平 map（ADaMIG 元数据，⚠️ 官方核实） | `scripts/xport_export.py --labels` |
| `study_report_template.md` | 四段式研究级验收报告骨架 + 段落级人审 + 列级值匹配率必填 | `scripts/study_report.py`；§22.11 |
| `review_map_template.json` | `{section_id: {origin, review}}` 段落人审映射，PENDING 阻断定稿 | `study_report.render(review_map=...)`；§22.5 |
| `repro_report_template.json` | `--repro-check` diff envelope（逐 cell 比对 + CL-005 守卫） | `scripts/adam_build.py::repro_check`；§22.3 / §22.19 |
| `p21_refresh_log_template.md` | 主流校验工具规则库本地刷新记录（来源 / 条数 / 复核 / 提交） | `scripts/refresh_p21_rules.py`；P3 治理 |

## 七、F 组 · 规划中的专项场景（2 件 · P2）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `traceability_fixture_template.md` | 反向追溯回放夹具（E1–E5 预确认错误 + 双路径 + 验收口径） | SKILL.md §5.9 |
| `supp_nsv_impact_template.md` | SUPP→NSV 五类影响面评估；定稿后写 `references/supp_nsv_impact.md`（当前缺失） | SKILL.md §5.10 |

## 八、G 组 · P0/P1 补齐（6 件 · 本轮新增）

| 文件 | 用途 | 配套真源 |
|---|---|---|
| `p21_rule_entry_template.json` | P21 机构规则条目（source data[] / rule_registry p21_rules[] / 检查器分类三段） | `references/pinnacle21_validation_rules/`、`p21_check.py::classify_rule`、`build_rule_registry.py` |
| `p21_coverage_matrix_template.md` | P21 七类检查器覆盖 + Data Fitness Score + 未执行登记 | `p21_check.py::build_class_index / fitness_score`、`rule_registry.json` |
| `define_var_metadata_template.yaml` | Define-XML v2.1 变量级 ItemDef 覆盖（标签双语 / role / origin / codelist / value_level） | `define_xml_kit.py::_def_*`、`build_define_xml(meta=...)`、`validate_define_xml` |
| `codelist_template.json` | Define-XML CodeList + ValueList（OID 唯一 / CT 提交值 / 值级引用） | `define_xml_kit.py::_parse_codelist / _CT_DECODE`、`adam_version_pin.json` |
| `checkresult_entry_template.json` | CheckResult / Issue 引用型结果契约（Gate 映射 / severity 约束） | `ct-base/references/check_result_contract.md` §16.25 S1、`ct_base_shim.py` |
| `nca_param_map_template.yaml` | NCA→PP/ADPC 参数映射（PARAMCD / 单位类别 / 核心列 / 不猜单位） | `nca_to_xpt.py::_PARAM_MAP`、`pk_domain_colmap.md`、`units.md` |

> 计数口径：基础 7 + A3 + B4 + C2 + D3 + E5 + F2 = 26 件；加本轮 G6 件 = 32 件模板，另有 README 索引 1 份，共 33 个文件。

## 使用约定

1. 复制模板后替换全部 `<...>` 占位符；模板原文不得当证据使用。
2. `expect` 必须是人写期望值（注入式自足真值，零 PII），禁止从目标 golden 反推（§22.19）。
3. 新增规则/用例只登记不改历史真值；改引擎须用户授权并重跑 `tests/run_sop_poc.py`。
4. 精确章节号未核实处标 `⚠️ 官方核实`，不编造引用。
5. 证据产物由唯一规范 harness 生成，模板只定义结构，不替代实测。
6. 所有裁决类字段（`decision` / `status` / `review.status`）AI 只产 `PENDING`，人工裁定。
7. 血缘 bundle 只含元数据，禁止写入任何受试者级取值（lineage_contract §1）。
8. **模板不是 sas2r 式可直出 renderer**（§0.1）：只定义结构，high 表示免逐条复核 + 强制回归；A3 人写夹具永不 high。
9. Pilot01 golden 是 **R 重递交包**（A1 外部基准），不得表述为 SAS 结果；禁止跨轴引用阈值（§1.5.7）。

## 唯一执行入口

```bash
C:/Tools/anaconda3/python.exe tests/run_sop_poc.py --clean
# A4 复现轴（条件触发，独立产物，不进主判据）：
C:/Tools/anaconda3/python.exe tests/poc_sas_reproduction_adam.py
```

验收报告：`var/sop_run_report.md`；精度报告：`var/derivation_precision_report.md`；A4 报告：`var/sas_reproduction_report.md`。
