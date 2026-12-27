# AGENTS.md — ct-datacheck v0.7.0（B 档 · 输入涉密）

> 本技能为 **B 档涉密技能**（输入含受试者级保密数据），未对外公开发布。SKILL.md 正文按 ct-base/BASE.md §4 豁免英文正文（与 ct-sdtm 等 B 档技能同口径）；面向使用者的中英双语指南见 `README.md` / `README_zh-CN.md`。

## 技能概述 / Overview

`ct-datacheck`：在本地读取申办方保密数据集（SDTM/ADaM/raw，CSV），执行可配置编辑检查（DC.001–DC.009 单域 + DC.101–DC.110 跨域）、域级结构自检与 CDISC 合规校验，产出带规则编号与严重级的 issue 清单与 QC 报告；另设 CRA 面向监查支持模式（SDV 核查清单 / SDR 九环节 / SAE 24h 时效 / LPLV）与 CDE 44 号（2026）E4/E8 合规核查清单（设备来源域元数据存在性 / 审计追踪周期评审）。全程本地处理，数据不向不可控第三方外传。 / `ct-datacheck`: runs configurable edit checks (single-domain DC.001–DC.009 + cross-domain DC.101–DC.110), domain-level structural self-checks and CDISC compliance validation on sponsor confidential datasets (CSV) entirely locally, producing a rule-ID-tagged issue list and QC report; plus a CRA-facing monitoring support mode (SDV checklist / SDR nine-stage review / SAE 24h timeliness / LPLV) and a CDE Guideline No.44 (2026) E4/E8 compliance checklist (device-sourced domain metadata presence / audit-trail periodic review). Data is not transferred to any uncontrollable third party.

---

## 核心规则 / Core Rules（继承 ct-base 全库通用 + B 档强化）

### 1. 档位与安全红线 / Tier & Security
- **B 档（输入涉密 · 受试者级保密数据）**：默认 `network: none`，绝不把保密输入发往任何外部服务（云端 LLM / SaaS / 第三方 API）。
- 规则库（内置通用规则 + CG-ID/CORE-ID 风格编号 + `references/core_rules_cache.json` CORE 缓存）随技能内置、离线更新，不在线取规则。
- 输入文件路径经白名单正则校验，杜绝注入 / RCE；QC 报告默认脱敏（仅留 USUBJID 伪名，隐藏直接标识符）。

### 2. 代码执行 / Code Execution
- 默认引擎 `scripts/datacheck_build.py` 为**确定性 Python（仅标准库）**，同输入同输出、可复现；R/sdtmchecks 为可选增强（`--install` 只打印安装命令，不自动装包）。
- 输出只写用户指定目录；不读用户私人文件除非显式授权。

### 3. 环境检测 / Environment
- Python 经 Anaconda（`C:\Tools\anaconda3\python.exe`）；默认引擎无任何第三方依赖。
- 可选 R 引擎需本机 Rscript + `sdtmchecks` / `xportr` / `haven`（显式 `--install` 才提示安装）。

### 4. 复用底座 / Reuse from base
- 共享件已 vendored 到本技能 `scripts/`（r_libs.py、i18n.py）与 `references/`（language_policy.md、report_template.md），发布包自包含，运行时不依赖 ct-base。
- 权威规范见 `ct-base/BASE.md` §1.5 / §9 / §11。

### 5. 原子任务单元 / Units
- 见 `references/units.md`（U1–U8；U7 为监查支持 `--monitor-mode`，U8 为 CDE 44 E4/E8 合规清单 `--cde44-checklist`）。agent 串联时按「上游 ct-sdtm/ct-adam → 本技能 → ct-analysis/ct-tlf」顺序。

### 6. 版本基线 / Version Baseline
- 合规校验锁 **SDTMIG v3.4**（FDA 2025-03-15 强制）+ **Define-XML v2.1**（推荐）。勿沿用 v3.2。

---

### 7. 交互与 Triage 合规 / Interaction & Triage Compliance
- 本技能为**显式调用型数据处理技能**：由 ct-advisor 路由，或用户直接点名能力 + 具体子意图（如「核查这份 SDTM」「跑一遍编辑检查」）调用。按 ct-base §5.2，显式调用即 Simple/Complex 明确态，**不需澄清菜单**；遵循 AGENTS.md §6（菜单非互斥基线，本技能无交互式菜单）。 / This skill is an explicit-invocation data-processing skill: invoked via ct-advisor routing or by the user naming a capability + specific sub-intent. Per ct-base §5.2, explicit invocation is already a Simple/Complex explicit state - no clarification menu needed; follows AGENTS.md §6 (non-exclusive menu baseline; this skill has no interactive menu).
- 若未来增加对话式澄清菜单 / 交互式 CLI，须先 triage（§5.2）：Simple 直接给结果、Vague 走 grill-me 逐分支追问，不替用户拍板。 / If a conversational clarification menu / interactive CLI is added later, triage first (§5.2): Simple -> direct result, Vague -> grill-me branch-by-branch probing; never decide for the user.

## 依赖 / Dependencies

### Python（默认引擎 · 零依赖）
```
标准库即可（scripts/datacheck_build.py / monitor_build.py / checklist_build.py / domain_checks.py / dc_engine_api.py）
```

### Python（计算后端客户端 · 运行时可选）

```
标准库即可（计算后端瘦客户端；横切内核由发布期注入，缺失时授权 fail-closed）
```

### R（可选引擎）
```
sdtmchecks, xportr, haven
```
