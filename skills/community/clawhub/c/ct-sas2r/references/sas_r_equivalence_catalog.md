# SAS↔R 算法等价目录（SAS↔R Equivalence Catalog）

> 全 CT 族唯一的 SAS↔R 算法映射权威来源。新增方法请在此登记，并标注默认值分歧与验证方式。配套 conversion_contract.md（输入路由）、validation_sop.md（验证）。

---

## 1. PROC / 功能 → R 包映射

| SAS | R（包/函数） | 等价度 | 备注 |
|---|---|---|---|
| PROC MIXED（MMRM） | `mmrm` | 高（点对点复刻） | 少数真正对标 PROC MIXED 的包 |
| PROC PHREG（Cox） | `survival::coxph` | 高 | ties 须显式一致（Efron/Breslow） |
| PROC GLM / REG | `lm` + `emmeans` | 高 | 交互/边际均值用 emmeans |
| PROC LOGISTIC | `glm(family=binomial)` + `emmeans` | 高 |  odds/OR 用 emmeans 取 |
| PROC LIFETEST（KM） | `survival` + `ggsurvfit` | 高 | 含 risk table、p 值 |
| PROC TTEST | `t.test` | 高 | 方差齐性选项对齐 |
| PROC FREQ | `fisher.test` / `chisq.test` | 高 | 确切检验选项对齐 |
| PROC UNIVARIATE | `summary` / `describe`(Hmisc) | 中 | 分位数算法略有差异 |
| PROC MEANS | `dplyr::summarise` / `skimr` | 高 | 简单汇总直接对标 |
| PROC SORT | `dplyr::arrange` | 高 | by + descending 映射；**ties 稳定性差异：SAS EQUALS/NOEQUALS（SORTEQUALS 可站点覆盖，THREADS 下不稳定）vs R 稳定排序 — 见 SKILL §6.1** |
| PROC TRANSPOSE | `tidyr::pivot_longer/ wider` | 高 | 长/宽互换 |
| PROC SQL | `dbplyr` / `sqldf` / `dplyr` | 高 | 复杂 join 优先 dplyr；**ORDER BY ties 不确定（无 EQUALS 概念），R 稳定排序 — 仅全序键可逐格比对，见 SKILL §6.1** |
| PROC REPORT / TABULATE | `rtables` + `tern` | 中-高 | 声明式 NEST 对标；复杂 COMPUTE 需复核 |
| PROC SGPLOT 等 | `ggplot2` + `ggsurvfit` | 高 | 图形语法 1:1 |
| PROC FORMAT | `metacore` 元数据 + `factor` | 中 | R 无原生 format，见 conversion_contract §1 |
| PROC IMPORT/EXPORT | `readr` / `haven` | 高 | XPT 用 `xportr` |
| 群体药代 NONMEM | `nlmixr2` / `rxode2` | 中（范式转换） | **单独评估、单独试点** |
| PROC COMPARE（数据集 QC） | `diffdf` | 高 | R 对应 SAS PROC COMPARE，变量/取值级 diff，双编 QC 核心 |
| PROC ANOVA / GLM（SS 类型） | `car::Anova(type=3)` / `aov` | 中-高 | SAS 默认 Type III；R `aov` 默认 Type I，须显式 `car::Anova(type=3)` |
| PROC GLIMMIX（广义混合） | `glmmTMB` / `lme4`+`emmeans` | 中 | 含随机效应的广义模型；优化器/链接函数须对齐 |
| PROC GENMOD（广义线性/GEE） | `glm` / `geepack::geeglm` | 高 | GEE 用 `geeglm`；聚集相关结构须对齐 |
| PROC FREQ（CMH / 分层） | `vcdExtra::CMHtest` / `mantelhaen.test` | 中 | 连续性校正 / 精确 vs 渐近默认不同，须登记 |
| PROC NPAR1WAY（非参） | `coin`（exact/asymptotic） | 中 | 精确 vs 渐近 p 值、连续性校正默认不同 |
| PROC FACTOR / PRINCOMP | `psych::fa` / `prcomp` / `factanal` | 中 | 提取/旋转算法与收敛默认需核对 |
| ADaM 数据集构建 | `admiral`（ADaM in R 资产库） | 高 | 模块化派生函数，替换 sponsor 自定义宏库 |
| SDTM 映射 | `sdtm.oak` + `metatools` | 中-高 | 声明式 raw→SDTM；`metatools` 做变量/CT/排序核对 |
| 分组序贯设计（GSD） | `gsDesign` / `rpact` | 中 | O'Brien-Fleming/Pocock 边界小数位可能分歧 |
| Table 1（基线表） | `tableone` / `gtsummary` | 高 | 连续+分类变量一次性汇总 |
| 贝叶斯 / 自适应设计 | `brms` / `rstan` / `gsDesign` / `rpact` | 高（R 领先） | SAS 受限，R 强项 |
| RTF / DOCX 表格输出 | `r2rtf` / `gt` / `flextable` / `tplyr` | 高 | CSR 级版式；`tplyr` 用稳定 rounding 消浮点差异 |
| PROC TABULATE / REPORT（ARD 汇总） | `cardx`（CDISC ARD 标准输出） | 中-高 | 源码来源 pharmaverse-tutorials §25–27：把汇总结果输出为符合 CDISC ARD 的结构；与 `rtables`/`tern` 互补 |
| FDA safety 汇总（AE/实验室） | `cardinal`（pharmaverse FDA safety 工作流） | 中-高 | 源码来源 pharmaverse-tutorials §30–31；`cardx` 产出 ARD → `cardinal` 组装 safety 图表 |
| SDTM 域级校验（补充） | `sdtmchecks` | 中-高 | 源码来源 pharmaverse-tutorials §11；与 `metatools`/`sdtm.oak` 组成 SDTM 三件套 |

---

## 2. 已知数值分歧（必须在 conversion/U3 显式对齐）
> 权威完整版与验收口径见 `conversion_contract.md` §5；本表为速查，与 SKILL.md §6、契约 §5 三处须一致。

| 分歧 | SAS 行为 | R 行为 | 处理 |
|---|---|---|---|
| 舍入 | half away from zero（0.5→1） | half to even（0.5→0） | `ct-r-backend/lib/rounding_normalize.R` 复刻 SAS 语义 |
| 生存 ties | Efron 默认可选 Breslow | `survival` 默认 Efron，须显式 | 在分析规范登记同一选项 |
| 缺失值 | 28 种（`.`,`.A`–`.Z`） | 单一 `NA` | 映射表/文档化；勿静默塌缩 |
| 日期原点 | 1960-01-01 | 1970-01-01（Excel 又不同） | 手工日期代码小心 |
| 收敛/自由度 | PROC 默认 | 包默认可能不同 | 对关键模型登记选项并核验 |
| 平方和类型(SS) | GLM/MIXED 默认 Type III | `aov`/`anova` 默认 Type I，`car::Anova` 默认 Type II | 用 `car::Anova(type=3)` 显式指定，SAP 登记选项 |
| MMRM 协方差/自由度 | PROC MIXED REPEATED（REML + Satterthwaite/KR） | `mmrm` 点对点复刻；`lme4` 默认可能不同 | 优先 `mmrm`（已验证对标）；`lme4`+`emmeans` 须在 SAP 登记 df 方法 |
| 随机数/种子 | `RANUNI`/`RAND`（特定生成器） | `set.seed`（默认 Mersenne-Twister）算法不同 | need-random 场景登记 `RNGkind()` 与 R 版本；跨语言种子不可重放 |
| 缺失排序位置 | 排序 NULL 在前 | `NA` 排序在后（`na.last`） | 排序前字符列 `NA→""` 或显式 `na.last=FALSE/TRUE` |
| 百分位数算法 | PROC UNIVARIATE 默认 PCTLDEF=5 | `quantile()` 默认 type 7（不同） | 显式 `type=2` 对齐 SAS 默认（PCTLDEF=5 ↔ type=2；type=6 对应 PCTLDEF=4；出处 CAMIS `r-sas-summary-stats.html`） |
| 非参连续性校正/精确-渐近 | CMH 等连续性校正默认不同 | `coin`/`mantelhaen.test` 选项不同 | 在分析规范登记连续性校正与精确/渐近选择 |

---

### 2b. SAS 跨行（across）函数语义（新增，源码来源 cycologist/sas-to-r）
> `ct-r-backend/lib/divergence_helpers.R` 提供以下 helper，供 `apply(df, 1, sas_row_*)` 使用：

| SAS 函数 | R 默认行为 | SAS 语义 | 处理 |
|---|---|---|---|
| `sum(of x1-xn)` | `sum()` 遇 NA 返回 NA | 忽略 NA；全缺失返回 **0** | `sas_row_sum()`（先滤 NA 再 sum） |
| `mean(of x1-xn)` | `mean(na.rm=FALSE)` 返回 NA | 忽略 NA；全缺失返回缺失 | `sas_row_mean()`（全缺失→NA） |
| `min/max(of x1-xn)` | NA 传播 | 忽略 NA；全缺失返回缺失 | `sas_row_min()` / `sas_row_max()` |
| `std(of x1-xn)` | `sd(5)` 返回 **NA** | 单值非缺失返回 **0**；n−1 分母 | `sas_row_sd()`（n==1→0） |
| `var(of x1-xn)` | `var(5)` 返回 **NA** | 单值非缺失返回 **0**；n−1 分母 | `sas_row_var()`（n==1→0） |
| `n(of x1-xn)` | 无直接对应 | 非缺失个数 | `sas_row_n()` |

> **注意**：SAS 的 `std/var` 单值返回 0 是最容易踩的坑——直接用 R `sd()/var()` 会静默产生 NA，导致整列下游差异。所有跨行统计须显式走上述 helper。

---

## 2c. SAS→R 语义 / 数值口径差异登记（模板库实战，持续追加）

> **维护规则（2026-12-14 用户定稿）**：以后凡在探针 / POC / 文献检索中发现 SAS 与 R 的**语义、默认值、参数化、输出口径差异**，一律追加到本节，写明「SAS 行为 / R 默认 / 对齐方法 / 证据」。不得只写在会话或临时脚本里。新增模板若由差异驱动，须在本节登记后再落地。
>
> **用户侧披露（2026-12-14 定稿）**：凡属「方法相同但输出细节有差异」的情形，转换产物**必须**携带 `divergence_notes` 并在 `r_code` 顶部写 `# 等价性提示[...]` 注释。登记顺序：本节新增条目 → `config/sas_r_divergence_notes.json` 映射 `template_id` → 引擎 `_inject_stats_key` 自动注入。详见 SKILL.md §6.0。

| # | 场景 | SAS 行为 | R 默认 / 差异 | 对齐方法 | 证据 |
|---|---|---|---|---|---|
| 1 | `anydtdte.` informat | 宽度敏感且反直觉：`2024-01-15` + `anydtdte.` 得 23376（丢日）、`anydtdte10.` 缺失、`15-JAN-2024` 错成 15355 | 无通用静态映射 | 判硬障碍交 LLM；勿按格式名硬映射 | `internal/probe_anydt.py` |
| 2 | `%length(&var)` | **数值列返回 12**（内部存储宽度），非位数 | R `nchar()` 无对应语义 | `%substr+%eval+%length` 宏依赖列类型 → 硬障碍拒 | `internal/probe_sub4.py` |
| 3 | `compute before/after _page_; line ...; endcomp;` | ODS 导出**插行**：before 复制数据首行、after 复制数据末行，`_BREAK_='_PAGE_'`；line 文本本身不进数据集 | 无报表引擎对应物 | 显式插 `_PAGE_` 行；多行 line 仍只 1 行 | `probe_by_compute2.py` / `poc_by.py` |
| 4 | `define v / group order=data` | 按**组首次出现顺序**稳定重排（多键=多键字典序） | R 需 `order(match(v,unique(v)),...)` | 非 `order=data` 的 group 仍拒 | `probe_by_group.py` / `probe_bz_group.py` |
| 5 | `style(...)=[...]` / `={...}` | 纯呈现附件，`fontsize=`/`background=`/`font=` 与 PROC 选项同名空间 | matcher 会误判为未知选项 | 括号配平剥离后再扫选项（`strip_patterns`） | `sas_clause_matcher._strip_balanced` |
| 6 | `columns ... tr:;` 名称前缀通配 | 按数据集实际列名展开 | 静态不可解 | 直接拒（否则投影出不存在的列 → 假阳性） | 批次 BZ 覆盖率虚高 764 事件 |
| 7 | PROC MIANALYZE 输出显示 | DF 按 5 位有效数字；`Probt<1e-4` 显示 `<.0001` | R 输出全精度 | 逐格比对用有效数字相对容差 + 阈值特判，不改 R 数值 | `poc_ca.py` |
| 8 | PROC SURVEYMEANS ODS `StdDev` 列 | 实为**总量标准误** = `SE(svytotal)`，不是观测标准差 | 按列名直译为 sd 会错 | 映射 `SE(svytotal)`；CL 用 `t(degf)` | `probe_surveymeans.py` / `poc_cb.py` |
| 9 | PROC PROBIT 标准误 | 用 **observed information**（数值 Hessian 逆） | R `glm` 默认 expected information，系统性偏大约 0.4% | 中心差分 Hessian 求逆 | `probe_probit.py` / `poc_cc.py` |
| 10 | PROC LIFEREG Weibull 形状 | SAS 形状 = `1 / R scale`；尺度 = R scale；尺度/形状 CL 走**对数乘性区间** | R `survreg` scale 参数化不同 | delta method SE；形状 CL 与尺度**同向** `exp(±z·SE_logscale)` | `probe_lifereg.py` / `poc_cd.py` |
| 11 | PROC SURVEYREG / SURVEYLOGISTIC 推断 | SE 含有限样本校正；DenDF=PSU 数−strata 数（不减参数） | R `svyglm` SE 未校正、`df.residual` 减参数 | SE × `sqrt((n−1)/(n−p))`；DenDF 用 `degf(des)` | `poc_cf.py` / `poc_cg.py` |
| 12 | PROC SURVEYFREQ Rao-Scott χ² | 默认一阶：`Q_RS1=Q_P/D`；输出的是**已调整**统计量 | R `svychisq(statistic="Chisq")` 的 statistic 是**未调整 Pearson**，只有 p-value 用 D 调整 | `0.023045/0.173045=0.133176` 闭环；`CHISQ1`（null 比例）的 ODS 表名是 **`ChiSq1`** 不是 `ChiSq`，RS=0.1277 | §20/§21 / `probe_surveyfreq_chisq1.py` |
| 13 | SURVEYFREQ 逐单元格 DEFF 与一阶 D | 单元格/行/列 DEFF 与 R `deff(svymean())` 数值完全一致（1.7336/0.9278/1.6817/0.7600）；但 ODS `_DEFFC_`=0.173045 | NCHS H1.6 公式 `D=[Σ(1−p_rc)d_rc−Σ(1−p_r)d_r−Σ(1−p_c)d_c]/((R−1)(C−1))` 代入 SAS DEFF 得 **2.12**，与 `_DEFFC_` 不符 | 方差估计层对齐已证；卡在 SAS 内部 D 的定义，未拿到公式图前不落地 | §21.1–21.3 / `probe_surveyfreq_deff.py` / NCHS H1.6 第 5 页 |
| 14 | `put(x, percent w.d)`（批次 CL 重开放行） | 三段式数值：\|v·100\|<1000 保留 d 位小数、1000–99999 **省略小数位**（12.345→`1235%`）、≥1e5 压缩 E（1234.5→`123E3%`）；负数会计括号且括号内数字右对齐到 w−2（−0.5→`( 50.0%)`）；正数数字右对齐到 w−1 且 `%` 后补 1 尾随空格（0→`   0.0% `）；缺失居中（前4后3）；舍入 half-away-from-zero | R `sprintf("%.1f")` 恒定保留小数位、`round()` 用 banker's rounding（1234.5→1234）、无会计括号/压缩 E；直接映射系统性错 | `sas_put_percent` helper 完整建模：sas_round + 三段式 + 会计括号 + 压缩 E（signif 3 位去尾零，指数随调整）+ padding；dispatch 由拒改放行 | `internal/pct_width.py`（原始宽度）+ `pct_rules.py`（三段式边界）+ `poc_cl.py`（20 组 × 46 值 940 格 0 差异、SAS 0 ERROR、Wilson LCB 0.9959）|
| 15 | 用户自定义格式 `proc format`（批次 CN 字典入库） | `value` 的输出宽度 = **最长 label 长度**；命中 label 左对齐右补空格，未命中**数值原值右对齐到 w（普通十进制、非科学计数）**、字符左对齐右补空格；缺失数值 `.` 右对齐、字符全空格；`invalue` 未命中置 `_ERROR_`=1 且返回缺失；`range` 区间左闭右开（`low-<a` 即 `<a`）；`picture percpar(prefix="(")` 负值丢负号、宽值丢左括号 | R 无 `proc format` 概念；named vector 索引未命中返回 NA（非原值回退）；`formatC(x,width=w)` / `as.character(1e5)` 走科学计数（`3.5e+04` / `1e+05`）；`format(x,scientific=FALSE)` 又补 `99.000` | `user_format_dict.json` 登记 13 个格式（8 value_num + 4 value_char + 1 range + 1 invalue + 1 picture 拒绝）；`sas_fmt_*` / `sas_infmt_*` helper 内联：命中 `sprintf("%-ws")`，未命中数值 `sprintf("%.15f")` 去尾零后 `formatC(width=w)` 右对齐，字符左对齐；picture 显式拒绝交 LLM | `internal/probe_ufd.py`（SAS 9.4 真值）+ `internal/poc_cn.py`（20 组独立排列 × 4540 格 0 差异、SAS 0 ERROR、Wilson 95% LCB 0.9992）；来源单元 P035/P036/P038/P041/P042/P053/P054/P059/P093 |
| 16 | DATA 步 `by groupformat VAR` + 自定义 format + first./last. + output（批次 CO） | `by groupformat` 按 VAR **格式化后的值**分组（非原始值），first./last. 在格式化组内判定；输出行序按 VAR 原始值排序、SAS 缺失排前；输出值为格式化串；**单行组（缺失单独成组）first 与 last 同为 1，被两个 output 各写一次**；缺失 put(.,salgrp.)=右对齐 `.` 但分组键缺失单独成组 | R 无 groupformat 机制；需显式构造格式化键 `gkey <- sas_fmt_x(var)` 后 duplicated 分组；R 排序默认缺失排后（须 na.last=FALSE）；normalize 的 rep 需 as.integer(first)+as.integer(last) 才复现单行组双写 | `data_groupformat` renderer：排序(na.last=FALSE) → gkey 分组 → grep=first+last → rep(seq_len(n),grep) 复现双写；显示值 trimws(gkey)、缺失置空串（proc export 口径） | SAS 9.4 静默 probe_gfmt.py + poc_gfmt.py 20 组 190 格 0 差异 0 ERROR；renderer r_code 端到端 poc_co_e2e.py 190 格 0 差异 |
| 17 | DATA 步 `.z` 缺失比较 + `input(strip,??yymmdd10.)` 日期派生 + 日期差（批次 CP） | `.z` 是 SAS **最大缺失值**（缺失排序 `.`<`.a`<…<`.z`<任何数值）；`x>.z`/`x>=.z` 等价「x 有效（非缺失）」，对 **0 与 epoch 前负数**同样成立；`input(strip(x),??yymmdd10.)` 合法 ISO/斜杠/无分隔/单-digit 月日→1960-01-01 基准天数，空/非法/部分日期→缺失；`D=A-B+1` 日期差含首尾（同日=1） | R 无缺失值大小序列（只有单个 `NA`）；Date 基准是 1970-01-01（与 SAS 差 3653 天）；`if_else(true=difftime,false=logical)` 类型冲突 | `x>.z`/`x>=.z` 归一化为 `(not missing(x))`（括号包裹避 `_cond` 的 not-and 优先级 bug）→ `!(is.na(x))`；日期由 `sas_input_date` 产出 R Date，比对时减 `as.Date("1960-01-01")` 转 SAS 天数；ADUR 由 pipeline 隐式列 + `if_else` 产出，数值等价 | SAS 9.4 静默 probe_cp_date.py 20 组 0 ERROR（`input(yymmdd10)=23390`、`1959-12-31=-1`、`x>.z` 对 0/-1 成立）；renderer r_code 端到端 poc_cp.py 20 组 60 格 0 差异、Wilson 95% LCB 0.9398；来源单元 P002_adae.sas:10 |
| 18 | DATA 步 SET 多表 `(in=标志)`（批次 CQ） | SET T1 T2(in=x) 是**纵向拼接**（与 MERGE 的横向 in= 完全不同）：T1 每行 x=0、T2 每行 x=1；x 是行来源标志、**默认不进输出**；`if x then var=值` 只对 T2 行生效 | R 无 in= 概念；PUT 拼接 `text='  '||put(x,ufmt.)` 的 UFD miss 回退假设数值输入（字符型 sexn='9' 会 `sprintf("%.15f")` 报错），生产里 ufmt 变量必为数值列 | `bind_rows(mutate(T1,x=0),mutate(T2,x=1))` 显式造标志，`if x then` 交 pipeline 的 if_else，输出前 `select(-any_of(flag))` 剔标志；UFD put 变量保持数值型 | SAS 9.4 静默 probe_cq_setin.py 0 ERROR + poc_cq.py 20 组 408 格 0 差异 LCB 0.9907；来源单元 P041_t-demog.sas:87/117 |

| 19 | DATA 步 `SET(where=(cond))` + `by` + `if first.<by>;`（批次 CR） | SET 数据集选项 `where=(cond)` 在**读取时先过滤**，再按 BY 分组判 first.；`cond` 支持 `=` 单值与 `in ('A','B')` 列表，字符比较大小写敏感且忽略尾随空格；`if first.<by>;` 是子集 IF（仅保留每组首行）；输出名 `_prog_` 等下划线开头合法 | R 无数据集选项；`dplyr::filter` 须插在 `arrange(BY)` 与 first 标记**之前**才算 SAS 语义；`_prog_` 等下划线开头标识符在 R 4.6 解析有歧义 | 渲染顺序固定为 `filter(where) -> arrange(BY) -> mutate(group_by+row_number==1) -> filter(first) -> 派生 -> select`；下划线开头输出名局部加 `o` 前缀；where 标识符保留 SAS 源大小写以与 pipeline 的大写派生/select 列一致 | SAS 9.4 静默 probe_cr_first.py 0 ERROR + poc_cr.py 20 组 134 格 0 差异（LCB 0.9721）；来源单元 P086_adtte.sas:59/184 |
| 20 | PROC SURVEYFREQ 加权列联表 + Rao-Scott 一阶卡方（批次 SF） | 默认 `CHISQ` 是一阶 Rao-Scott：Pearson χ² / D；D 由单元格/行/列比例的线性化方差构成，`d_x = Var(p̂_x)/[p̂_x(1-p̂_x)/(n-1)]`，**n = 总观测数**（不是单元格计数）；F 值分母自由度 `DDF = K×(PSU数−strata数)`，K=(R−1)(C−1)；`CHISQ1`/`SECONDORDER` 用 null 比例（ODS 表名 `ChiSq1`），本模板不覆盖 | R `survey::svychisq(statistic="Chisq")` 返回的 statistic 是**未调整 Pearson**，仅 p 值用 `mean(diag(Delta))` 调整；R 无 MODIFIED 开关；`survey::degf(des)` = PSU−strata（不含 K 因子），2×3 表比 SAS 少一半 | 显式手算：`D = [Σ_rc(1-p̂_rc)d_rc − Σ_r(1-p̂_r)d_r − Σ_c(1-p̂_c)d_c]/K`，d 分母用 n−1；`Q_RS1 = Pearson/D`、`p=1-pchisq(Q_RS1,K)`；`F=Q_RS1/K`、`DDF=K*degf(des)`、`pF=1-pf(F,K,DDF)`；`svytable(~row+col,Ntotal=n)` + `chisq.test(correct=FALSE)` 取 Pearson | SAS 9.4 静默 poc_sf.py 20 组 × 8 字段 = 160 格 0 差异、0 ERROR、LCB 0.9766；probe_surveyfreq_enum.R 反推 D 口径（0.1730447 vs SAS 0.173045）；推翻 §21.3/§21.4 的「D=2.12 对不上」结论——那是探针误用单元格计数为分母 |

---

## 3. 验证方法
- **Golden test**：用公开数据集（如 CDISC PILOT、FDA 试点）跑 SAS 结果与 R 结果，登记为基准。
- **Double programming**：独立 R 重算 vs 翻译产物，diff 出"差异归因报告"（`ct-r-backend/lib/equivalence_check.R`）。
- **主流校验工具 交叉核对**：XPT/Define 经 `ct-r-backend/lib/xpt_define_crosscheck.R` 预检 + 主流校验工具 正式校验。
- **数值分歧脚本化对齐**：舍入用 `ct-r-backend/lib/rounding_normalize.R`；ties / 28 态缺失 / 日期原点用 `ct-r-backend/lib/divergence_helpers.R`（`survival_ties_align` / `sas_missing_map` / `sas_date_to_r`）；分位数 `type` 与缺失排序位置（`na.last`）亦可在 `divergence_helpers.R` 增补 helper；SS 类型（`car::Anova(type=3)`）/ MMRM 协方差·自由度（优先 `mmrm`）/ 随机数·种子（`RNGkind`）/ 非参连续性校正属建模决策，在 SAP 登记选项（不脚本化）。
- 详见 `validation_sop.md`。
