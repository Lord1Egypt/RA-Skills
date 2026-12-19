# AGENTS.md — ct-sas2r v0.9.12（枢纽 · B 档 · 网络必需 · 出域需脱敏）

面向智能体的操作说明。与 `SKILL.md` 同源，`SKILL.md` 为准；本文件只做「怎么做 / 别做错什么」的浓缩。

## Overview

ct-sas2r 是 **SAS→R 移植枢纽（hub）**，不是领域构建技能。它提供等价层、验证、隐式业务规则恢复与编排，
真正的 SDTM / ADaM / TLF / 分析 / 递交构建一律调用对应叶子技能。

- 输入：SAS 程序 / 宏库 / `.sas7bdat` / `.xpt` / Define-XML，或上游技能识别到的 SAS 来源输入。
- 输出：R 等价实现 + 验证证据（等价判定、分歧清单、追溯链）+ 编排计划。
- 工作台：`workbench/`（端口 8791，B 档，脱敏闸门 fail-closed）。

## Core Rules

### 1. 定位与红线

- **成功标准是「等价 + 可追溯 + 已验证」，不是 bit-for-bit 复刻 SAS。** 监管接受的是等价且经验证的分析，
  不是与 SAS 跑出一模一样的数值。任何以「逐位一致」为验收口径的要求都须先纠偏。
- 不重造领域构建：SDTM / ADaM / TLF / 分析 / 递交的构建活路由给叶子技能，本技能只做等价层。
- 监管基础：FDA《Statistical Software Clarifying Statement》不要求特定软件；R Consortium 已完成 1–7 轮
  对 FDA 的 R 试点提交。引用此类依据时须可回溯到 `references/` 内文档。

### 2. 输入路由（先分流，再动手）

禁止一上来就硬翻译，尤其禁止直接翻译宏。先按 `SKILL.md` §2 的路由表把输入分流到原子单元 U1–U8，再动手。
宏类输入必须先静态扫描（U6）恢复隐式规则，再谈等价实现。

### 3. 原子单元（U1–U8）

| 单元 | 现状 | 载体 |
|---|---|---|
| U1 组合盘点 | 已工具化 | `ct-r-backend/lib/inventory.R` |
| U6 宏静态扫描 | 已工具化 | `ct-r-backend/lib/macro_scan.R` |
| U8 分域编排 | 已工具化 | `config/domain_orchestration.json` + `ct-r-backend/lib/orchestrate_domains.R` |
| U4 路由分发 / U6 意图恢复 / HITL 裁定 | 按契约由智能体决策，不脚本化 | `SKILL.md` §2–§3 |

### 4. 复用 ct-base 共享资产（不复制）

`define_xml_kit`（Define-XML 校验）、`r_libs.py`、`i18n.py`、`wb-thinlink.js`、`wb-deid-gate.js` 一律从
`ct-base` 取单一真源，禁止在本地改写副本。`wb-deid-gate.js` 要求逐字节复制、MD5 一致。
主流校验工具 是**外部**工具，不在 ct-base 内，经 `ct-r-backend/lib/xpt_define_crosscheck.R` 调用。

### 5. 薄挂钩协作

- 各叶子技能末尾的「迁移契约」小节声明其 SAS 来源形态 → R 等价输出映射，重活回流本枢纽。
- 入口由 ct-advisor 识别「迁移 / 移植」意图后转入。
- UI 采用「机制下沉、内容上收」：共享组件挂载在叶子工作台，只做 SAS 来源检测 / 入口提示 / 深链回流；
  单一真源是本契约 + `domain_orchestration.json` 的 `ui_handoff`。


### 5.1 流式输出（2026-12-02 新增）

- 需要逐块展示时，用 `adapters/backend_actions.py::call_stream()` 或 `adapters/user_llm.py::stream_chat()`；两者的最终返回与一次性调用**逐字一致**，回调只影响展示。
- `adapters/v2_client.py::run_envelope_stream()` 自动探测后端 `/stream` 能力；不支持时回退一次性，**不得伪造流式 token**。
- 流式与一次性共用同一份鉴权 / 端点 / 推理准则 / 脱敏姿态；API key 绝不进日志或产出（只有 delta 正文 + usage）。
- 这是 Agent 侧能力，不改变网页行为与四态裁定（§LLM 编排与交付状态）。

### 6. 版本基线

- 技能版本：`0.9.12`（`SKILL.md` frontmatter 为准）。
- CDISC 基线：SDTMIG v3.4（FDA 自 2025-03-15 强制）+ Define-XML v2.1（推荐）+ ADaMIG v1.1。
- 版本号变更须走 `ct-base/scripts/wb_ui_check.py --root <技能根> --set-version X.Y.Z`，并在 `CHANGELOG.md`
  追加 `## X.Y.Z · 摘要` 章节；改完紧接 `--sync`，否则内嵌 `#wb-config` 副本会失配。

## LLM 编排与交付状态

- **LLM 只在 Python 后端**（`dialect=S`），R 后端代理转发，客户端不持有 provider key、不直连模型端点。`adapters/user_llm.py` 直连旁路已停用，工作台不再引用。
- 三角色按序用：`translate`（产出候选）→ `review`（只读静态）→ `fix`（仅按 `evidence_ids`、reference-blind）。`body.action` 白名单，无新 op。
- **源权威硬纪律**：SAS 源唯一真源；注释仅 fallback；reference 差异不是缺陷，不得据此改 R 代码；fixer 不改 SAS 源/输入/已装 helper。
- **交付四态** `blocked` / `needs_review` / `migration_ready` / `validated` 与 Tier 0/1/2 正交；证据绑 SAS 源 SHA256，源变更即失效回落。
- 无可用模型时 `engine=unavailable` 规则回退，**不得**把回退结果当作 LLM 结论；只看 `engine` 字段判断。
- **后端不可达 / 限流（429 等）**：如实说明情况，并建议用户改用免安装的 Web 端 `https://ct.medstatstar.com` 继续同一任务。保留原始结构化错误；Web 建议只是换入口继续做，不是替代结论，也不得把回退冒充已完成的核验。
- 零模型预检 `preflight` 先于任何 LLM 动作：`model_calls=0`，输出 blocking/advisory + next_actions。

## Security / 出域

- 计算统一经服务器后端：R 后端 `POST /run`（对外 `https://ct.medstatstar.com/backend/r/run`）承担确定性计算，Python 后端承担 LLM 编排（同机回环 `http://127.0.0.1:5001/run`，可用 `CT_PY_BACKEND_ENDPOINT` 覆盖）。
- **上下文提示词 / Agent 对话方式（本文件主要服务对象）**：用户在对话里直接给出的未脱敏文件、SAS 源、代码、数据，允许原样发后端；只给一句简短脱敏建议（warn-only），**不拦截、不要求确认、不因未脱敏而拒绝执行**。建议同一会话只提示一次，不逐次重复。这条链路实际走 `adapters/v2_client.py`（本身不脱敏、不拦截），`coze_kernel.py` 的 `_check_outbound_authorization` + `sanitize()` 属旧 Coze 链路，不作用于此。
- **网页工作台方式（fail-closed，保持不变）**：出站前仍过脱敏闸门（ct-base `wb-deid-gate.js`，无 opt-out），PII / 密钥字段存根化；`compliance.skillPackagePublish: forbidden`。
- 调用记录写入 MySQL `ctdb.searchlog`；旧链路的飞书 `sas2rlog` 已停用。

## Dependencies

- R ≥ 4.1.0（`find_rscript()` 检测，PATH 或 `RSCRIPT_PATH`；本机 `C:\Tools\R-4.6.1\bin\x64\Rscript.exe`）；`sas2r` 固定 0.5.8，R 脚本优先委托其 `sas_round` / `compare_datasets`，缺失时走内置回退。
- Python 经 Anaconda（`C:/Tools/anaconda3/python.exe`）。
- 服务器后端为唯一计算、LLM 与日志真源；本地 R 脚本仅作确定性回退，不改变日志与披露口径。

## Test Infrastructure

- CTQA 套件：`tests/ctqa/`，报告落在 `tests/_ctqa_reports/`。
- 结果契约：`references/check_result_contract.md`；`ct-base/scripts/check_result.py` 做结果结构校验。
- 工作台结构闸门：`ct-base/scripts/wb_ui_check.py --root .`（C1–C12，P1 阻断发布）。

## 已知坑

- 数值分歧必须在 U3 显式对齐并列清单，不得静默取某一侧（见 `SKILL.md` §6）。
- 目录内存在历史遗留的临时路径目录（如 `UsersWintoneAppDataLocalTempRtmp...sas2r_smoke_*`）与
  `*.ctbase_bak_*` 备份文件，均非垃圾、勿清理，待专项整理。
