# AGENTS.md — ct-adam v0.9.9（B 档 · 输入涉密）

> 本技能为 **B 档涉密技能**，按 ct-base/BASE.md §4 例外：**正文纯中文、不发布、不做双语 README**（仅中文 README_zh-CN.md）。对外发布技能的 AGENTS.md 英文正文规则在此不适用。

## 技能概述 / Overview

`ct-adam`：将合规 SDTM 推导为分析就绪的 ADaM 数据集（ADSL/BDS/OCCDS/ADTTE），含基线、变化、分析标志等推导变量，全链路可追溯。本地执行，保密数据不向不可控第三方外传。 / `ct-adam`: derives analysis-ready ADaM datasets from compliant SDTM locally; confidential data is not transferred to any uncontrollable third party.

---

## 核心规则 / Core Rules（继承 ct-base 全库通用 + B 档强化）

### 1. 档位与安全红线 / Tier & Security
- **B 档**：处理受试者级保密数据，**默认 `network: none`**，绝不把保密输入发往任何外部服务。
- 默认 SAFE PREVIEW（dry-run）：生成 R 代码仅展示、不执行，除非显式 `--yes` / `-y`。

### 2. 代码执行 / Code Execution
- 复用 `scripts/r_libs.py` 的 `run_r(code, confirmed=False)`：OFF by default，opt-in 执行。
- 所有文件路径经 `r_libs._SAFE_PATH_RE` 白名单校验，杜绝注入 / RCE。
- 输出经 `sanitize_output()` 去除本地绝对路径、截断超长。

### 3. 环境检测 / Environment
- R ≥ 4.1.0（经 `find_rscript()` 检测）；Python 经 Anaconda。
- 核心 R 包：`admiral` / `metacore` / `metatools` / `xportr` / `haven`（默认仅打印安装命令，显式 `--install` 才装）。

### 4. 复用底座 / Reuse from base
- 共享件已 vendored 到本技能 `scripts/`（r_libs.py、i18n.py）与 `references/`（language_policy.md、report_template.md），自包含运行，无需 ct-base。
- 权威规范见 `ct-base/BASE.md` §1.5 / §9 / §10。

### 5. 原子任务单元 / Units
- 见 `references/units.md`（U1–U6 + 质量治理 Q1–Q8，附 Python 引擎落地状态表：U2 / U3 / U6-XPT / U6-Define-XML / U4 主引擎 ✅）。agent 串联时按「上游 ct-sdtm → 本技能 → ct-analysis / ct-tlf / ct-csr」顺序。
- U3 的基线语义（ABLFL / BASE / CHG / PCHG）以 `references/baseline-extraction.md` PART A §1–§4 为规范来源，改动推导规则须同步该文件。

### 5.5 能力脚本地图 / Script Map（SDD 三件套 + 派生脚本）
- **主引擎**：`adam_build.py`（U2/U3 确定性推导）· `adrs_derive.py`（RECIST 1.1 肿瘤应答）· `adtte_derive.py`（U4 时间-事件，独立 CLI）· `xport_export.py`（U6 XPT v5/v8）。
- **SDD 三件套**（人审 Spec / Pseudocode / Contract，不审代码）：`spec_drive.py`（声明式规格 + `--emit-pseudocode`，K1）· `pseudocode.py`（中间表示注册表，单一真源）· `rule_contract.py`（业务规则契约验收，K2）。
- **路由与血缘**：`llm_fallback.py`（确定性优先 / LLM 受控兜底路由，K3）· `metadata_lineage.py`（变量级血缘图 + 变更影响传播，K4；本轮 P2-2 变量节点挂接 主流校验工具 规则索引）。
- **质量门控与合规（I-1~I-4）**：`p21_check.py`（P0-1/P0-2 主流校验工具 校验 + Data Fitness Score）· `define_xml.py`（P1-1 Define-XML v2.1 导出）· `sdtm_preflight.py`（P1-2 SDTM 输入预检）· `study_report.py`（P1-3 研究级验收报告）· `build_rule_registry.py`（P2-1 统一规则注册表）· 规则库治理脚本（P3，开发期工具，不随技能包发布）。
- 版本历史单一真源：`CHANGELOG.md`（SKILL.md §11 只留指针与缺口清单）。

### 5.6 合规校验与 B 档纪律 / Compliance & B-tier Discipline

- **主流校验工具 规则为本地静态只读快照**：`references/pinnacle21_validation_rules/*.json`（复制自 主流校验工具 / CDISC CORE，ADaM 456 / SDTM 566 / Define-XML 167 条），与运行时确定性引擎解耦，保证离线可跑、同输入同输出。
- **CDISC CORE 仅开发期交叉验证**：与 CORE 的一致/分歧/未裁定三分区由维护方在开发期登记；CORE 未安装时框架测试自动 skip，**CORE 比对绝不进入运行时路径**（B 档不联网纪律）。
- **诚实披露覆盖率**：主流校验工具 七类检查器中 T1（本地可判定：missing-entity / null-check / flag-domain / flag-consistency / duplicate / varname-format）已执行；T2–T3（label-length 等需外部元数据的）未执行，验收报告明确列出已执行/未执行，不藏覆盖率。

### 6. 版本基线 / Version Baseline
- ADaMIG **v1.1 主用**（v1.3 已发布）；Define-XML **v2.1**（`def:Subclass` 区分 BDS / OCCDS）。

---

### 7. 交互与 Triage 合规 / Interaction & Triage Compliance
- 本技能为**显式调用型数据处理技能**：由 ct-advisor 路由，或用户直接点名能力 + 具体子意图（如「映射此 SDTM」「跑这份 TLF」）调用。按 ct-base §5.2，显式调用即 Simple/Complex 明确态，**不需澄清菜单**；遵循 AGENTS.md §6（菜单非互斥基线，本技能无交互式菜单）。 / This skill is an explicit-invocation data-processing skill: invoked via ct-advisor routing or by the user naming a capability + specific sub-intent. Per ct-base §5.2, explicit invocation is already a Simple/Complex explicit state - no clarification menu needed; follows AGENTS.md §6 (non-exclusive menu baseline; this skill has no interactive menu).
- 若未来增加对话式澄清菜单 / 交互式 CLI，须先 triage（§5.2）：Simple 直接给结果、Vague 走 grill-me 逐分支追问，不替用户拍板。 / If a conversational clarification menu / interactive CLI is added later, triage first (§5.2): Simple -> direct result, Vague -> grill-me branch-by-branch probing; never decide for the user.

## 依赖 / Dependencies

### R（核心）
```
admiral, metacore, metatools, xportr, haven
# 专科扩展（按需）：admiralonco / admiralneuro / admiralvaccine / admiralpeds / admiralmetabolic / admiralophtha
```

### Python（默认推导引擎）
```
标准库即可（scripts/adam_build.py 仅用 os / sys / csv / re / datetime / argparse）
```
- `build_adsl()`（U2）与 `build_bds()`（U3：ADAE/ADLB/ADVS）均为零依赖确定性纯函数，回归测试见 `tests/test_adam.py`。
