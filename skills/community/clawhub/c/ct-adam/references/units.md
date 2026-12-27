# ct-adam 原子任务单元（references/units.md）

> 依据 ct-base/BASE.md §6 单元 schema。每单元 5 字段：输入 / 输出 / 依赖 / AI 自治度 / 组合接口。
> AI 自治度：⬛ 全自动 ｜ 🟨 半自动(需确认) ｜ ⬜ 辅助。

| 单元 | 输入 | 输出 | 依赖 | AI 自治度 | 组合接口 |
|---|---|---|---|---|---|
| **U1 读取 SDTM** | 经 ct-sdtm 的合规 SDTM（.xpt） | 源域数据（DM/EX/AE/LB/VS…） | 无 | 🟨 | → U2 |
| **U2 构建 ADSL** | SDTM（DM/EX…） | 受试者水平分析数据集（治疗、人群标志、基线） | U1 | 🟨 | → U3 / U4 |
| **U3 BDS / OCCDS** ✅ | ADSL + SDTM AE/LB/VS | ADAE（OCCDS）/ ADLB / ADVS（BDS），含 PARAM/PARAMCD/AVAL/AVISIT/ABLFL/BASE/CHG/PCHG/ADY/TRTEMFL | U1 / U2 | 🟨 | → ct-analysis / ct-tlf |
| **U4 ADTTE** ✅ | 时间-事件端点 | 生存分析就绪数据集（已并入 `scripts/adam_build.py` 主引擎 `--datasets ADTTE`；新增 `--validate` 钩子串联 P0-1 主流校验工具 校验） | U1 | 🟨 | → ct-analysis |
| **U5 推导变量** | 基线 / 变化值 / 分析标志 / 合并期 | 衍生变量 + 可追溯性（ADaM IG 要求的 traceability） | U2 / U3 / U4 | 🟨 | → U6 |
| **U6 导出 XPT + 可追溯元数据** | 合规 ADaM | .xpt + traceability 元数据 | U5 | 🟨 | → ct-analysis / ct-tlf / ct-csr |

## 落地状态（Python 确定性引擎，`scripts/adam_build.py`）

| 单元 | 状态 | 入口函数 | 回归测试 |
|---|---|---|---|
| U2 ADSL | ✅ v0.2.0 | `build_adsl(dm, ex, ae)` | `tests/test_adam.py::TestAdam` |
| U3 BDS / OCCDS | ✅ v0.3.0 | `build_bds(adsl, ae, lb, vs)` → `build_adae` / `_build_bds_domain` | `tests/test_adam.py::TestBds` |
| U4 ADTTE | ✅ v0.4.5 已并入 `adam_build` 主引擎（`--datasets ADTTE` 正常产出；`--validate` 钩子串联 P0-1 主流校验工具 校验，Reject 未清零退出码 2）；仍保留 `scripts/adtte_derive.py` 独立 CLI 兜底 | `scripts/adam_build.py`（`--datasets ADTTE`）/ `scripts/adtte_derive.py` | `tests/test_adam.py` |
| U5 推导变量 | 🟨 部分（BASE/CHG/PCHG/ABLFL/ADY + SRCDOM/SRCSEQ 溯源列已落地；TRACE/DERIVATION 元数据待补） | 同 U3 | 同 U3 |
| U6 XPT 导出 | ✅ v0.3.1（`xport_export.py`，SAS Transport v5/v8 + `--labels`；2026-12-19 补 ADaM 日期 format 与中文显式告警）；**Define-XML v2.1 元数据导出已落地 v0.4.5**（`scripts/define_xml.py`，`def:Subclass` 区分 BDS/OCCDS，自校验 OD0001/OD0022/DD0006） | `scripts/xport_export.py` / `scripts/define_xml.py` | — |

## 质量治理单元（本轮 I-1~I-4 新增）

| 单元 | 输入 | 输出 | 依赖 | 状态 | 入口 |
|---|---|---|---|---|---|
| **Q1 主流校验工具 校验引擎** | 已派生 ADaM（.csv） | 7 类结构化检查违规 + Data Fitness Score（A/B/C/D） | U2/U3/U4 | ✅ v0.4.5 | `scripts/p21_check.py` |
| **Q2 CORE 官方规则校验（v0.5.0 新增）** | ADaM .xpt 目录（可选 define.xml） | CORE JSON/MD 报告 + 规则级 issue（ADxxxx）；CORE 不可用降级 [TBC] + exit 3 | U6 | ✅ v0.5.0 | `scripts/core_validate.py`（可选外置，B 档离线） |
| **Q2 Define-XML v2.1 导出** | 已派生 ADaM + ADaMIG 标签 | Define-XML v2.1（`def:Subclass` 区分 BDS/OCCDS） | U6 | ✅ v0.4.5 | `scripts/define_xml.py` |
| **Q3 SDTM 输入预检** | 原始 SDTM | 缺失源 / SEQ 唯一 / ISO 日期 / 必填非空 阻断式报告 | U1 | ✅ v0.4.5 | `scripts/sdtm_preflight.py` |
| **Q4 研究级验收报告** | ADaM + 契约 + 主流校验工具 结果 | 四段式验收报告（含 EXECUTION BLOCKER 门控） | Q1/Q3 | ✅ v0.4.5 | `scripts/study_report.py` |
| **Q5 统一规则注册表** | 主流校验工具 ADaM.json + 内部契约 | `references/rule_registry.json`（456 主流校验工具 + 30 内部） | — | ✅ v0.4.5 | `scripts/build_rule_registry.py` |
| **Q6 血缘×规则挂接** | 变量级血缘 + 主流校验工具 索引 | 每个变量节点挂接 主流校验工具 规则 code（P2-2） | K4 | ✅ v0.4.5 | `scripts/metadata_lineage.py` |
| **Q7 TCM 扩展包** | 中医专科需求 | `spec/adam_spec_tcm.yaml` + `references/tcm-variables.md` | U3 | ✅ v0.4.5 | spec 声明 |
| **Q8 规则库治理** | 主流校验工具 快照 | 增量刷新 / 审计（默认只打印，不联网） | — | ✅ v0.4.5 | 开发期规则库治理脚本（不随技能包发布） |

> **B 档纪律**：主流校验工具 规则为本地静态只读快照（`references/pinnacle21_validation_rules/*.json`，复制自 主流校验工具 / CDISC CORE，ADaM 456 / SDTM 566 / Define-XML 167 条），与运行时确定性引擎解耦；开发期以 CDISC CORE 作交叉验证仅在框架测试中比对（CORE 未安装则 skip），绝不进入运行时路径。规则覆盖率为诚实披露：T1 已执行 / T2–T3 未执行（需元数据），验收报告不藏覆盖率。

## 设计要点

- **U2 优先包装 `admiral`**：ADaM 推导旗舰，模块化、非黑箱；覆盖 ADSL / BDS / OCCDS / ADTTE。专科扩展（onco/neuro/vaccine…）首版先通用域 + 1 个试点。
- **U3 基线语义单一真源**：ABLFL / BASE / CHG / PCHG 的判定规则以 `references/baseline-extraction.md` PART A §1–§4 为规范来源，代码注释回指该文件，避免规则在代码与文档间漂移。
- **U5 可追溯性**：ADaM 强制要求 `TRACE` / `DERIVATION` 类变量记录来源与推导逻辑，便于监管审阅与审计。
- **U6 Define 适配**：Define-XML v2.1 的 `def:Subclass` 区分 BDS / OCCDS，导出元数据时对齐。

## 开放问题

- therapeutic-area 扩展包（onco/neuro/vaccine…）初始覆盖哪些？建议先通用域（ADSL/BDS/ADTTE）+ 1 个专科试点。
- estimand 框架（ICH E9(R1)）是否纳入首版？
