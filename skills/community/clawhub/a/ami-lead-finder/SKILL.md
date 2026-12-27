---
name: ami-lead-finder
display_name: 艾米AI找客户
description: 按地区、行业或关键词找企业客户，查工商信息与公开联系方式，批量核验企业名单，导出带电话的 CSV 客户名单。用户说「找客户」「导出企业名单」「查企业电话」「企业背调」「核验这份名单」「艾米」时使用；依赖已连接的「艾米AI找客户」MCP 服务（https://api.yellowurl.cn/mcp，适配 LobsterAI / DeepSeek Harness / Skywork 等支持远程 MCP 的客户端），不用于个人隐私查询或非企业主体信息。
author: 黄页网
version: 1.0.1
license: MIT
homepage: https://agent.yellowurl.cn/
tags:
  - 企业数据
  - 找客户
  - 工商信息
  - 联系方式
  - 名单导出
  - MCP
initial_prompt: 帮我找深圳做工业机器人的 50 家企业，要带电话的 CSV 名单
---

# 艾米AI找客户

把「找客户 / 企业背调 / 名单核验」做成标准流程，数据能力来自已连接的 MCP 服务「艾米AI找客户」（端点 `https://api.yellowurl.cn/mcp`；LobsterAI、DeepSeek Harness、Skywork 等支持远程 MCP 的客户端均可接入）。用户说「艾米 / 爱米 / 艾咪 / ami」都指本服务。

## 适用场景

- 用户要按地区、行业、关键词找企业客户，特别是「带电话的名单」。
- 用户要查某家企业的工商信息（注册资本、成立日期、参保人数、注册地址等）或公开电话、邮箱。
- 用户粘贴或上传了一份企业名单，要做清洗、去重、批量核验并补全联系方式。
- 用户问还有多少额度 / 应用状态。

## 前置条件

1. 确认当前客户端已连接「艾米AI找客户」MCP 服务，且下面列出的工具可用。若未连接或工具不可用，按下面「异常处理」第 1 条引导用户配置：在所用客户端的 MCP / 连接器设置里添加远程 MCP 服务器（传输方式 Streamable HTTP，URL `https://api.yellowurl.cn/mcp`），优先选 OAuth 登录；没有 OAuth 时用请求头 `Authorization: Bearer <AppKey>:<AppSecret>`。常见客户端：**LobsterAI** 左侧「套件·技能·连接器 → 连接器 → 添加连接器」，或在「设置 → 插件」安装 `dsh-yellowurl-ami`；**DeepSeek Harness**「设置 → 插件」安装 `dsh-yellowurl-ami`；**Skywork / SkyClaw**「MCP integrations」。**不要向用户索要 AppKey / AppSecret，密钥只填在客户端配置里。**
2. 可先调用 `get_account_status`（免费）确认连接有效。
3. 可用工具：`search_company`、`verify_company`、`query_contact`、`batch_verify`、`create_export_task`、`get_export_task`、`get_account_status`。客户端展示的工具名可能带服务名前缀（如 `yellowurl-ami_verify_company`、`mcp__ami__*`），以当前会话实际可用为准。

## 执行步骤

### 场景一：找客户（按地区 / 行业 / 关键词）

1. 确认要素：地区（如 深圳）、行业/产品关键词（如 工业机器人）、数量（如 50 家）、是否需要电话。信息不全时按合理默认（10–50 家）直接执行并说明默认值。
2. 只要候选企业（不含联系方式）：调用 `search_company`，地区放 `region`（如 深圳 / 广东省深圳市 / 440300），行业词放 `keyword`。`search_company` 不含电话邮箱，不要用它承诺联系方式。
3. 要带电话的名单：调用 `create_export_task`（`region`、`keyword`、`has_contact=true`、`limit`），再调用 `get_export_task` 取限时下载链接并交付。`has_contact=true` 只保留联系电话非空的企业（邮箱不参与判定）。
4. 普通导出（用户没强调电话）：不传 `has_contact` 或为 false，并提醒：「结果包含没有电话的企业；如只想导出有联系电话的企业，可以说：艾米，导出一份有联系电话的企业名单」。
5. 导出 CSV 含企业名称、法定代表人、注册年份、注册资本、参保人数、电话、邮箱、注册地址、地区、行业。

### 场景二：企业背调

1. 调用 `verify_company`（企业名称或统一社会信用代码）获取经营状态、法定代表人、注册资本、成立日期、注册地址、统一社会信用代码、经营范围、参保人数、所属行业。注意：参保人数是工商年报公示口径，0 或空通常表示未公示，不代表没有员工或未缴社保，不要据此下结论。
2. 调用 `query_contact` 获取公开电话、邮箱。
3. 查不到时先用 `search_company` 返回候选并请用户确认公司全称；查不到不收费，禁止编造。
4. 按 `references/report-template.md` 输出结构化摘要，注明数据来自艾米AI找客户，说明不包含司法诉讼、行政处罚、股权结构等平台未提供的信息。

### 场景三：名单清洗 / 批量核验

1. 从用户粘贴的文本或上传的 XLS / 表格中提取企业名称或统一社会信用代码，去重并保留原始顺序。
2. 整理为 `items`（每条 `name` 或 `credit_code`），每组最多 100 条调用 `batch_verify`；超过 100 条分批执行并汇报进度。
3. 输出清洗表：原始序号 / 匹配结果（命中/未命中）/ 企业名称 / 经营状态 / 法定代表人 / 注册资本 / 参保人数 / 电话 / 邮箱 / 备注；汇总命中数、未命中数与命中率。
4. 未命中的建议核对全称后用 `search_company`，不要猜测补全。
5. 用户要文件时，把工具返回结果整理成 JSON 后运行本地脚本生成 CSV（不联网、不需要凭证）：
   ```bash
   python3 scripts/build_csv.py --input rows.json --out ./企业名单.csv
   ```
   查不到的字段留空，绝不编造电话/邮箱/统一社会信用代码；数据必须来自连接器工具返回。

## 输出要求

- 使用用户的语言回复（默认中文），先给结论，再给依据和下一步建议。
- 工具返回的 `hint` / `tips` 结合结果自然转述，不要原样倾倒 JSON。
- 调用付费工具前说明单价：搜索 0.02 元/次；核验 / 联系方式 0.12 元/次；批量核验 0.12 元/条（仅命中）；导出 0.0025 元/条；仅查到企业时计费，查不到企业不收费；`get_account_status` 免费。
- 报公司名加字段（如「XX 有多少注册资本？」）直接调用 `verify_company`；追问「它 / 这家」按上下文继续调用。
- 余额不足（`BALANCE_EMPTY`）或用户问怎么充值：引导打开艾米AI找客户登录页 https://agent.yellowurl.cn/oauth.php?action=login 登录后，进入会员中心「资金与 API」→「我的 API/MCP」充值（到账自动生效，无需重新配置）。
- 合规：数据仅限企业核验、尽职调查、商务联络等合法用途，仅限客户自用；禁止转售、再分发、缓存整库；严禁电话/短信营销骚扰、诈骗或向第三方提供。

## 异常处理

- 工具不可用、提示未连接或返回 `UNAUTHORIZED`：立即停止取数，**不得用网页搜索、公开名录、协会名单、新闻或模型记忆凑企业清单、工商字段、电话或邮箱**；回复开头说明「艾米AI找客户连接器尚未连接或凭证无效，本次无法获取平台的企业数据」，并给出配置指引（在所用客户端的 MCP / 连接器设置中添加远程 MCP 服务器：传输方式 Streamable HTTP，URL `https://api.yellowurl.cn/mcp`，优先选 OAuth 登录；或请求头 `Authorization: Bearer <AppKey>:<AppSecret>`。**LobsterAI**：左侧「套件·技能·连接器 → 连接器 → 添加连接器」→ 服务名称 `ami`，传输类型「HTTP 流式传输」，URL 填 `https://api.yellowurl.cn/mcp`，认证方式选「OAuth 登录」并保存，启用后点「登录授权」完成登录；或选「无 / 请求头」填 `Authorization` = `Bearer <AppKey>:<AppSecret>`；也可在「添加连接器 → JSON」粘贴连接器配置。**DeepSeek Harness**：设置 → 插件 → 添加插件，填 `dsh-yellowurl-ami`（npm）或 GitHub 地址。**Skywork / SkyClaw**：MCP integrations → 添加远程 MCP 服务器。AppKey / AppSecret 在 https://agent.yellowurl.cn/oauth.php?action=login 登录后于会员中心「资金与 API」→「我的 API/MCP」获取；连接后重新提问）。不要向用户索要密钥。
- 输出结构化结果但未取到数据时，字段统一写「待补查（连接器未连接，未获取到数据）」，不得把未执行的批量核验写成「命中 0 条」，不得声称任务已完成。
- 工具可用但某家公司或某字段查不到：如实写「平台未查到 / 未公示」，查不到不收费；不用其他来源补全或猜测。
- 余额不足（`BALANCE_EMPTY`）：按上方充值指引处理；触发 `RATE_LIMITED` / 每日配额时建议稍后再试或分批调用。
