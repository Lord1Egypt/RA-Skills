# 运行时参数核验

来源为生产连接器 1.0.0 的工具参数速查，不包含完整 JSON Schema。本次包不携带旧版 HTML 的 1.0.1 输入 Schema，避免旧枚举、必填项或上限拦截新版调用。逐工具参数见 @references/article/tools.md。

- 调用前使用 当前已授权的趣猿 GEO MCP 工具的实际输入定义，核对必填、嵌套对象、枚举、长度、数量及分支约束；无需在 Skill 中用 Python 或 CLI 重新建立 MCP 连接。
- 优先沿用业务响应中的 target、targets、quoteArguments、nextCall.arguments、draftsArguments、saveArguments、publicationArticle。仅修改用户已确认的业务配置，保留引用字段、对象归属及最新版本。确认后的提交参数原样使用。
- ID 和 requestKey 按当前工具定义及返回原样传递，不因旧指南标为 UUID 而拒绝新版字符串标识；也不自行猜造标识。
- 未公布的嵌套字段不能靠本速查表推导。无运行时定义且没有完整可用返回参数时，停在该步骤说明缺少的信息；不得试错提交付费任务。
- 服务端拒绝参数或目标引用过期时刷新对应能力/对象。目标、采样、内容或费用有变化，展示变化并按本 Skill 的确认要求重新确认和报价，不静默降级。

## 保存表单时续办

1. 对原会话读取当前 revision，使用 patch 更新实际改动。数组整项替换。仅在原样采用完整回填时传 config。收到 configuration_conflict 时按返回原因调整；revision_conflict 时重读原会话并核对用户授权。
2. 收到 input_required，读取 interaction.fields 和 interaction.resume。仅向用户展示需要确认的字段；带 lookup 时先取选项，展示 label、回传 value。用本轮已确认的具体值填入指定 path，有歧义或发生变化才追问。整数保持数值类型，数组路径中的数字表示下标。若交互返回 200 而用户已确认 2000 字，先核实变更。
3. 以 resume.arguments 为基础，缺少时用同一次原调用参数。path 为整个 config 时传已确认的完整对象；path 指向子字段时保留其余已确认配置及引用。整表与子字段同时出现时，先合并整表再写子字段。工具入参保持对象类型，按返回的 resume.tool 在原会话续办。若有 resume.then，仅在前一步成功且符合本次授权时按 resultFields 传递结果。
4. 相同会话、版本、字段和值已确认并正确续办一次后，若仍收到相同请求，调用 get_article_session 复查原会话。核对保存版本与实际配置；未保存时保留待写表单，说明卡住的字段或步骤，结束本轮保存。不要重复问相同问题、制造 ID、另建会话或提前报价。真正的版本冲突按协议重读并合并。
