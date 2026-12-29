# 看板设置 / Dashboard settings

**入口**：在现有「我的 AI」看板右上角打开 **⚙ 设置**。在「界面语言」切换 English 或简体中文。刷新及重启后仍使用同一工作区选定的语言。深色/浅色外观沿用当前浏览器的偏好。项目名称、成员自己的昵称、聊天原文、交付内容与历史记录不会被改写。

**Entry point:** Open **⚙ Settings** on the existing dashboard. Interface language is stored per workspace and applies to all four tabs. Theme remains per browser. Messages, project descriptions, names and notes retain their original language.

## 接入 / Connect
1. 选择 DeepSeek、OpenAI 或自定义 OpenAI 兼容服务，填写显示名、基础地址、首选模型和自己的 API 密钥。预设使用固定官方地址；自定义服务请核对域名。回环测试服务可以不填密钥。密钥仅在保存时从表单发到本机后端；Windows 用当前用户 DPAPI 加密。保存后只返回「已保存」，不显示或导出原密钥。修改地址不能沿用旧密钥。
2. 点「读取模型列表」，才会向该连接发出只读 `GET /models` 请求；若填了首选模型，可核对是否在返回名单中。保存连接本身不产生外部请求。
3. DeepSeek 支持按需读取[官方余额](https://api-docs.deepseek.com/api/get-user-balance/)。界面显示服务返回的币种、金额和查询时间。0 是真实的零，未知不是零。其他服务若未接入可靠的余额接口，明确标记未知。「我的 AI」展示最近一次读取的结果，不是实时订阅统计。查询失败显示未知，可修复网络或密钥后重试。
4. 编辑、替换密钥或删除连接均不会改变已有成员、任务、账本或历史。**设置页不会自动将外部 API 加入聊天室或主管派工**；以下手动 API 群聊路线是唯一允许的执行入口。

Choose **Add connection** to configure DeepSeek, OpenAI, or a custom OpenAI-compatible API. Check the host before supplying a key. Use **List models** to verify the configured model against the provider catalog. DeepSeek offers an explicit balance check; other integrations show **Unknown** rather than inferring money from a subscription or model list. Local Windows key protection is required to store a key. No automatic dispatch, fallback, payment, or recharge. An explicitly enabled API connection can be used in the existing room through the separate manual route below.

## 所需文件 / Deployment
Ship the settings HTML fragment, English copy catalog and Python modules together with the original dashboard. Connections and language stay in `api-connections.sqlite` under the selected runtime home, separate from `crew.sqlite`. Do not publish, export, or commit this runtime database. Use the existing launcher; do not create a second production dashboard.

## 手动 API 群聊 / Manual API chat

- 先填一个服务商目录实际返回的首选模型，点击「启用手动群聊」。默认关闭，启用时不会发模型请求。改地址、密钥或模型会撤销之前的启用许可；删除/停用连接不清除成员和历史。
- 在原「AI 群聊 → 添加 AI → API」，选择该连接加入（不会发请求）。输入文字后，通过输入框的 API 成员下拉框选择这一个成员，按发送，在弹窗核对服务地址、模型和最近余额（未知则明确显示未知），并明确确认单次请求可能消耗这个 API 自己的余额。确认后只发送当前原文，不自动附上历史、项目文件或其他模型的回复。客户端请求最多 512 输出 token；实际用量/计费由服务商决定。
- 只支持 OpenAI-compatible Chat Completions 文本请求。使用 OpenAI 或 DeepSeek 预设，或用户提供的兼容地址；不调用别的模型、不用 Codex 付费余额、不重复重试、不充值、不执行返回的工具调用。模型目录可见不保证推理授权；具体厂商真实调用须由用户自行确认。
- 原 `@所有人`、自由接话和项目自动调度不会调用 API 成员。每次回复完成后重置输入框选择。失败或不确定也不会自动重发；同一个发送 ID 去重。
- **仍受原本地启动总闸、每日和成员次数限制。** 开启 API 不改变预算。如果总闸为 0/已用尽，API 成员灰色。用户必须先单独授权适当的本机次数，再逐条确认。已知 API 余额为零也会暂停；未知额度只有在用户明确接受当前这一次可能的供应商计费后才尝试。没有自动付费回退。

Set a preferred model from the provider catalog, enable manual chat, then open the existing AI Chat, Add AI, API. Select exactly one API member in the composer. Confirm its endpoint, model, quota status and potential provider charge for this single call. Only the text you entered is sent; history and project files are not included. None of @all, autonomous peer discussion or project dispatch invokes an API. Existing total, daily and member launch caps still apply; an exhausted local budget must be authorized separately by the owner. No retries, fallback providers, tool execution, top-ups or silent paid dispatch.
