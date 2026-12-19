# 转换契约（Conversion Contract）

> 本文件是 ct-sas2r 对**各类 SAS 输入物**的分层处理协议：判定主轴、Tier 定义、路由总表、逐类转换规则、验收证据与跨类红线。对应 SKILL.md 原子单元 U2/U3/U4。
> 配套：sas_r_equivalence_catalog.md（算法映射）、validation_sop.md（验证）、migration_playbook.md（迁移编排）。

---

## 0. 分层协议总览

### 0.1 判定主轴
直接性**不取决于文件后缀，而取决于**：输入是「声明式数据 / 纯计算」还是「含隐式意图的命令式代码」。越靠前者越能直接返回，越靠后者越要人工。

### 0.2 Tier 定义
| Tier | 含义 | 自主度 |
|---|---|---|
| **Tier 0** | 直接转换并返回（高置信） | 技能自主产出候选 + 等价证据，可直接 accept |
| **Tier 1** | 辅助转换（AI 起草，需人工复核） | 出草稿 + 差异清单，须人工 accept |
| **Tier 2** | 必须人工介入（意图恢复） | 先恢复 spec 交 HITL 裁定，后再实现 |

### 0.3 输入 → Tier 路由总表
| 输入类型 | Tier | 目标 R 产物 | 强制证据 |
|---|---|---|---|
| 数据集 `.sas7bdat` / `.xpt` | 0 | tibble / 回写 XPT | 读取无损 + 标签/格式挂载核对 |
| 函数（SAS 函数 / `PROC FCMP`） | 0 | `.R` 函数 + 单测 | 单元测试通过 |
| 简单确定性 PROC（SORT/TRANSPOSE/MEANS） | 0 | dplyr/tidyr 脚本 | 行数/汇总比对 |
| 统计 PROC（MIXED/PHREG/GLM/LIFETEST） | 0* | mmrm/survival/lm/ggsurvfit 脚本 | equivalence_check.R 报告 |
| 复杂 DATA step | 1 | dplyr/data.table 草稿 | 差异清单 + 人工 accept |
| 格式/标签/CT（`PROC FORMAT`） | 1 | metacore 元数据 + factor | CT 一致性 + 标签核对 |
| TLF（REPORT/TABULATE/SGPLOT） | 1 | rtables/tern/ggplot2 + RTF | TLF diff checklist |
| 宏 `%macro` | 2 | 恢复后 spec + R 包函数 | HITL 裁定记录 |

> \* 统计 PROC 算"直接转换"，但**必须**过 `equivalence_check.R`——默认值分歧（ties/收敛/自由度）可能改变结论。

### 0.4 路由决策规则
1. 输入是「数据文件 / 纯函数 / 确定性转换 / 标准统计模型且默认值已对齐」→ **Tier 0**。
2. 输入是「多步命令式逻辑 / 报表版式 / 元数据+显示」且能模式匹配但需核对 → **Tier 1**。
3. 输入是「宏 / 隐式业务规则 / 无文档逻辑」→ **Tier 2**。
4. 任何歧义 → 即停，交 HITL（ct-base §22.1），禁止 AI 猜测填补。

### 0.5 跨类红线（适用所有 Tier）
- 即便 Tier 0 直接返回，也必须过 `equivalence_check.R` 出具等价证据（**核心数值分歧，11 类，详见 §5**）。
- 共享资产（等价映射、验证脚本）统一引用 ct-base，不在本技能重复维护。
- 受控术语以 **CDISC CT 官方发布**为真相源，不是 SAS 格式。

---

## 1. Tier 0 直接转换（逐类细则）

### 1.1 数据集 `.sas7bdat` / `.xpt`
- **R1 读取**：`haven::read_sas()` / `xportr::read_xpt()` → tibble，**无损**。
- **R2 属性保留**：变量标签 / 格式名存为 `label`/`format.sas` 属性，不得静默丢弃。
- **R3 回写**：导出提交物用 `xportr` 生成合规 XPT（带标签/类型/格式）。
- **R4 类型映射**：SAS 数值/字符/日期 → R 对应类型；日期用 `Date`，注意 1960 原点（见 §4 红线）。
- **R5 缺失保留**：28 态（`.`/`.A`–`.Z`）经 `haven` 读入为带标记的 `NA`，保留语义。
- **验收**：读取行数/变量数一致；回写 XPT 经 `xpt_define_crosscheck.R` + 主流校验工具 通过。
- **返回产物**：`.rds`（内部）/ 回写 `.xpt`（提交）。

> **核对视图口径（2026-12-06 新增 · §21 语义层吸收）**：迁移前后的人工核对统一用
> ct-base 共享语义层 `dataset_viewer.py`，不再各写脚本：
> - **三行表头**同屏核对 Name / Label / Format（对应 R2 属性保留的目视验证）；
> - **缺失码分列计数** `._ < . < .A…< .Z`（对应 R5/R8 的 28 态不塌缩要求）；
> - **格式化值 ↔ 原始值切换**：日期型先看格式化值确认业务含义，再用 `--raw` 核对 SAS 存储数值
>   （对应 R4 的 1960 原点约定）；
> - **WHERE 子集 fail-closed**：按受试者/访视筛选时语法错直接报错，不静默漏筛。
>
> ```bash
> python scripts/dataset_viewer.py preview --input input.xpt --cols USUBJID,AVAL,ADTFMT --raw
> ```
> 本条只统一**查看口径**，不改 R1–R5 转换规则本身。

### 1.2 函数（SAS 函数 / `PROC FCMP`）
- **R1 纯计算函数**（数学/字符串/哈希）→ R `base`/`stringr` 1:1 映射，命名对齐。
- **R2 带 SAS 语义的函数**（日期 1960 原点、舍入 half-away）→ **必须套 `rounding_normalize.R` 垫片**，禁止裸用 R 默认。
- **R3 `PROC FCMP` 自定义函数** → 转 R 函数 + 单测；输入/输出契约显式声明。
- **R4 向量化**：SAS 函数多逐行，R 原生向量化，等价但实现不同，需在单测中确认逐元素一致。
- **验收**：`testthat` 单测通过（含边界与缺失值用例）。
- **返回产物**：`.R` 函数文件 + 单测。

### 1.3 简单确定性 PROC（SORT / TRANSPOSE / MEANS）
- **R1 SORT** → `dplyr::arrange()`（`by` + `desc()` 映射 `descending`）。
- **R2 TRANSPOSE** → `tidyr::pivot_longer()` / `pivot_wider()`（注意 id/var/value 对应、行列转置方向）。
- **R3 MEANS（简单汇总）** → `dplyr::summarise()` / `skimr`。
- **R4 确定性**：无随机、无默认算法分歧，结果可复现，直接 accept。
- **验收**：行数 / 汇总值比对一致（`equivalence_check.R` 基础比对）。
- **返回产物**：`.R` 脚本。

### 1.4 统计 PROC（MIXED / PHREG / GLM / LIFETEST）`0*`
- **R1 MIXED（MMRM）** → `mmrm`（点对点复刻 PROC MIXED）。
- **R2 PHREG（Cox）** → `survival::coxph`。
- **R3 GLM / LOGISTIC** → `lm` / `glm(family=binomial)` + `emmeans`（边际均值/OR）。
- **R4 LIFETEST（KM）** → `survival` + `ggsurvfit`（含 risk table、p 值）。
- **R5 默认值对齐**（关键）：`ties`（Efron/Breslow）须与 SAS 一致并登记；收敛判据/自由度/链接函数（logit/probit）一致；在分析规范（SAP）登记选项。
- **R6 输出结构化**：估计值 / SE / p 值 / CI 提取为命名表。
- **验收**：**必过 `equivalence_check.R`**（容差内一致；超容差即差异归因并登记 SAP 选项）。
- **返回产物**：`.R` 分析脚本 + 结果表 + 等价报告。

---

## 2. Tier 1 辅助转换（逐类细则）

### 2.1 复杂 DATA step
- **R1 多步 `retain`/`by` group/数组循环** → `dplyr`（`group_by` + 累积 `mutate`）或 `data.table`（按引用更新、`shift`）。
- **R2 逻辑保真**：逐块比对中间结果，不得只比终态。
- **R3 隐式排序/去重**（`NODUPKEY` 等）→ 显式 `distinct()` / `arrange()`。
- **R4 宏变量/条件分支** → 参数化函数，避免全局状态。
- **验收**：草稿 + 差异清单（中间步骤比对）+ 人工 accept。
- **返回产物**：`.R` 草稿 + 差异清单。

### 2.2 格式 / 标签 / 受控术语（`PROC FORMAT` / `LABEL` / CDISC CT）
- **R1 读取保留属性**：`haven::read_sas()` 后保留 `label`/`format.sas` 属性，不得静默丢弃。
- **R2 格式目录交换**：不依赖二进制 `.sas7bcat`；要求 SAS 侧先 `PROC FORMAT CNTOUT=` 导出为数据集/CSV，R 侧读入作解码映射（或要求用户提供 CNTOUT/AFMSG）；无则标 HITL。
- **R3 value format ↔ 解码映射 / factor**：纯解码映射（如 `1="Male"`）存 `metacore` CT 表、上报时 join，不污染分析数据；需分类语义才显式 `factor(., levels=...)`，**绝不字母序**。
- **R4 informat ↔ readr col_types**：外部原始数据按输入模式读取，转 `readr::col_factor` / 显式解析函数。
- **R5 picture format ↔ 格式化函数**：自定义数值/日期显示转 `sprintf` / `scales::label_*` / `format()`，逐模式登记映射表。
- **R6 受控术语以 CDISC CT 为真相源**：取自 CDISC Library 官方发布（JSON/Excel），`metacore::import_ct` 载入，`metamaR`/主流校验工具 校验合法值；R 的 format 仅为显示。
- **R7 写回挂载**：导出 XPT 时 `xportr` 重新挂载变量标签与（支持的）格式，使产物呈 SAS 兼容形态。
- **R8 缺失 28 态保留**：`.`/`.A`–`.Z` 不能塌缩为单一 `NA`，须保留为独立类别或文档化映射。
- **R9 非双射/范围格式 → HITL**：范围（如 `1–10="Low"`）、多义解码、重叠码值须显式切点逻辑，禁止朴素查表。
- **验收**：逐变量标签一致；回写 XPT 经 `xpt_define_crosscheck.R` 结构核对；全部取值在 CT 允许集内。
- **返回产物**：`metacore` 元数据 + factor 化数据 + 解码映射表 CSV + XPT（如为提交）+ 核对报告。

### 2.3 TLF（表格 / Listing / 图）
- **R1 布局模型映射**：REPORT 的 `GROUP`/`ORDER`/`ACROSS`/`COMPUTE`/`BREAK` → `rtables`：`rtable()` + `split_rows_by()`/`split_cols_by()` + `summarize_rowgroups()` + 自定义 `analyze()`/`afun`（**NEST 是概念等价物**）；TABULATE 的 `(row)*(col)` → 行/列拆分或 `gtsummary::tbl_cross`/`tbl_summary`。
- **R2 分母/参考人群显式化**：SAS 常在 `COMPUTE` 块算分母；R 侧用 `admiral`/`tern` 内嵌 count/detype 语义辅助函数**显式复刻**，绝不静默重算。
- **R3 标题/脚注/页眉映射**：ODS `TITLE`/`BYLINE`/`FOOTNOTE` → `rtables` `title()`/`subtitle()`/`footer()`/`fnotes()`；脚注编号保留。
- **R4 交通信号灯 / 条件着色**：REPORT `CALL DEFINE` / style → `tfrmt::apply_conditions` 或 `flextable`/`officer` 后置格式，规则编码为可审阅命名列表。
- **R5 RTF 保真**：提交目标仍为 RTF/PDF，用 `tfrmt` 控制字体/边框/列宽/分页；要 docx 用 `officer`。
- **R6 图形 SGPLOT ↔ ggplot2**：scatter/line/box/vbar/hbar → `ggplot2` geoms 1:1；KM（LIFETEST）→ `ggsurvfit::ggsurvfit()` + `add_risktable()` + `add_pvalue()`（`ties=` 须与 SAS 一致）；森林图 → `forestploter`（RTF）或 `ggplot2` + `geom_pointrange`；SGTEMPLATE 样式 → `ggplot2` theme（通常 Tier 1 复审视觉）。
- **R7 分页/换页差异**：ODS 与 RTF 引擎分页行为常不同 → 标记预期差异、文档化，不静默"修复"。
- **验收（TLF diff checklist）**：数值过 `equivalence_check.R`；版式与 SAS 原件 diff：
  - [ ] 单元格计数、顺序、分母一致
  - [ ] 脚注/标题文本与编号一致
  - [ ] 分页/换页位置（记录差异）
  - [ ] 图形坐标轴/图例/risk table 一致
  - [ ] 条件着色规则一致
  - 产出"TLF 差异清单"交人工 accept。
- **返回产物**：`.R` TLF 生成脚本 + 渲染出的 RTF/PDF/图 + TLF diff checklist + 人工 accept 记录。

---

## 3. Tier 2 必须人工介入（逐类细则）

### 3.1 宏 `%macro`（隐式业务规则恢复）
- **R1 静态扫描**：提取宏签名、参数、被调用宏、注释，建调用图（`ct-r-backend/lib/macro_scan.R`）。
- **R1b 复杂度分级（确定性，零模型调用）**：`scripts/macro_complexity.R` 对每个宏算 `confidence=1−score/15`（条件/循环/宏调用/间接引用/有状态 DATA step 等加权），输出 HIGH≥0.75 / MED 0.50–0.75 / LOW<0.50 三档，对标 041041 Hybrid 宏转换的 ComplexityScorer。**分级只决定 R2 走哪条通道，绝不产出 R 代码、不改变"歧义即停"红线**：HIGH=确定性规则候选（仍须人确认 spec 草稿）；MED=需 HITL 意图恢复（可用快速 spec 模板）；LOW=全量 HITL。
- **R2 意图恢复**：对每个宏写"它实际在算什么 / 为什么这样算"的自然语言说明（分析工作，常是周期最长一块）；HIGH 档可先由确定性规则生成 spec 草稿供人快速确认，MED/LOW 仍按原流程人工分析。
- **R3 规则显式化**：把隐式规则变成 R 侧命名函数 + 单元测试，而非一行行映射。
- **R4 歧义即停**：无法确定意图处列待裁定项交用户确认（ct-base §22.1 HITL），禁止 AI 猜测填补。
- **验收**：恢复 spec 经人确认 + R 包函数（HITL 后）+ 单测。
- **返回产物**：恢复后的 spec + R 包函数。

---

## 4. 验收与等价证据总览
| Tier | 强制等价证据 | 人工动作 |
|---|---|---|
| 0 | `equivalence_check.R` 报告（数据集行数/函数单测/统计 PROC 容差内一致） | 可直接 accept |
| 1 | 差异清单 / TLF diff checklist / CT 一致性 / 标签核对 | 复核后 accept |
| 2 | HITL 裁定记录 + 单测 | 裁定后才实现 |

---

## 5. 跨类红线与共享资产
- **核心数值分歧（11 项，所有 Tier 必须经 `equivalence_check.R` 核验）**：
  | 分歧 | SAS | R | 处理 |
  |---|---|---|---|
  | 舍入 | half away from zero | half to even | `rounding_normalize.R` 包装 |
  | 生存 ties | Efron(默认)/Breslow | 须显式指定一致 | `divergence_helpers.R::survival_ties_align()` 显式化 + SAP 登记选项 |
  | 缺失值 | 28 种（`.`/`.A`–`.Z`） | 单一 `NA` | `divergence_helpers.R::sas_missing_map()` 28 态显式化（不塌缩） |
  | 日期原点 | 1960-01-01 | 1970-01-01 | `divergence_helpers.R::sas_date_to_r()` 转换 |
  | 收敛/自由度 | PROC 默认 | 包默认可能不同 | 对关键模型登记选项并核验（建模决策，不脚本化） |
  | 平方和类型(SS) | GLM/MIXED 默认 Type III | `aov`/`anova` 默认 Type I，`car::Anova` 默认 Type II | 用 `car::Anova(type=3)` 显式指定，SAP 登记选项 |
  | MMRM 协方差/自由度 | PROC MIXED REPEATED（REML + Satterthwaite/KR） | `mmrm` 点对点复刻；`lme4` 默认可能不同 | 优先 `mmrm`（已验证对标）；`lme4`+`emmeans` 须在 SAP 登记 df 方法 |
  | 随机数/种子 | `RANUNI`/`RAND`（特定生成器） | `set.seed`（默认 Mersenne-Twister）算法不同 | need-random 场景登记 `RNGkind()` 与 R 版本；跨语言种子不可重放 |
  | 缺失排序位置 | 排序 NULL 在前 | `NA` 排序在后（`na.last`） | 排序前字符列 `NA→""` 或显式 `na.last=FALSE/TRUE` |
  | 百分位数算法 | PROC UNIVARIATE 默认 PCTLDEF=5 | `quantile()` 默认 type 7（不同） | 显式 `type=2` 对齐 SAS 默认（PCTLDEF=5 ↔ type=2；type=6 对应 PCTLDEF=4；出处 CAMIS `r-sas-summary-stats.html`） |
  | 非参连续性校正/精确-渐近 | CMH 等连续性校正默认不同 | `coin`/`mantelhaen.test` 选项不同 | 在分析规范登记连续性校正与精确/渐近选择 |
- **共享资产**（引用 ct-base，不复制）：`r_consortium_pilot_ref`、`define_xml_kit`（Define-XML 校验辅助）、`r_libs.py`、`i18n.py`。主流校验工具 为外部校验工具，不在 ct-base 内。
- **HITL 纪律**：任何歧义/无文档逻辑即停，交人工裁定（ct-base §22.1）。

---

## 6. LLM 协作契约（服务器后端 `dialect=S`）

LLM 不改变 Tier 判定主轴，只在 Tier 0/1/2 内部承担"候选产出 / 静态复核 / 有界修复"三件事。所有调用经 R 后端 `POST /run` 代理到 Python 后端，客户端零 key。

### 6.1 角色与调用时机

| 角色 | `body.action` | 插入点 | 禁止事项 |
|---|---|---|---|
| translator | `translate` | §0.4 路由判定后、产出候选 R 代码时 | 不认证运行时；不跳过 U3 分歧对齐 |
| reviewer | `review` | 候选产出后、`equivalence_check.R` 之前 | 不执行代码；不声称运行时验证 |
| fixer | `fix` | 仅在 reviewer 给出 `evidence_ids` 后 | reference-blind；不改 SAS 源/输入/helper |

`body.data` 必填字段：`sas_source`（唯一真源）、`r_candidate`（review/fix 时）、`evidence_ids`（fix 时）、`locale`。`meta.llm_config` 由服务端注入，不落盘客户端。

### 6.2 源权威硬纪律（prompt + schema 双层）

1. SAS 源唯一真源，注释仅 fallback，不得覆盖代码。
2. reference 输出差异不是缺陷，不得据其修改 R 代码。
3. reviewer 只读静态；fixer 仅按 evidence 修复且对参考输出不可见。
4. 不臆造数据、不声称已运行、不改 SAS 源与输入数据。

违反任一条的 LLM 输出视为无效，落 `needs_review`，不得进入证据阶梯 E2。

### 6.3 输出校验与失败语义

- 三角色输出必须是 JSON 对象；字段缺失按 schema 补默认，非法 verdict 一律收敛到 `needs_review`。
- `engine=llm` 才表示真实模型结论；`engine=unavailable` 是规则回退，**不得**冒充 LLM 证据。
- 预算超限先降级：`downgrade` → `needs_review` 并转人工，不静默重试。

### 6.4 交付四态（与 Tier 正交）

| 态 | 证据阶梯 | 允许动作 |
|---|---|---|
| `blocked` | E0 有 blocking 或 reviewer verdict=blocked | 停，交 HITL |
| `needs_review` | E0–E1（候选 + 静态复核） | 出草稿，须人审 |
| `migration_ready` | E2 通过（单测 + 数值等价） | 进入平行运行 |
| `validated` | E3–E4（双重编程 + 差异归因 + 提交物校验） | 可提交；不替 ct 等价闸下结论 |

证据绑 SAS 源 SHA256；源变更即下游证据失效，态回落 `needs_review`。详见 `SKILL.md` §9 与 `check_result_contract.md` §5。

### 6.5 机器可读规则库

`config/rules/divergences.yml` 是 §5 十一类分歧的只读派生镜像，供 prompt 检索与机检；`SKILL.md` §6、本节 §5 的 markdown 表仍是人读真源，改动须同步三处。`devtools/check_rules_sync.py` 校验一致性。
