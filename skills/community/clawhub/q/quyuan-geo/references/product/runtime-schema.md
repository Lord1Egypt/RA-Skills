# 运行时参数核验

来源为生产连接器 1.0.0 的工具参数速查，不包含完整 JSON Schema。本次包不携带旧版 HTML 的 1.0.1 输入 Schema，避免旧枚举、必填项或上限拦截新版调用。逐工具参数见 @references/product/tools.md。

- 调用前使用 当前已授权的趣猿 GEO MCP 工具的实际输入定义，核对必填、嵌套对象、枚举、长度、数量及分支约束；无需在 Skill 中用 Python 或 CLI 重新建立 MCP 连接。
- 优先沿用业务响应中的 target、targets、quoteArguments、nextCall.arguments、draftsArguments、saveArguments、publicationArticle。仅修改用户已确认的业务配置，保留引用字段、对象归属及最新版本。确认后的提交参数原样使用。
- ID 和 requestKey 按当前工具定义及返回原样传递，不因旧指南标为 UUID 而拒绝新版字符串标识；也不自行猜造标识。
- 未公布的嵌套字段不能靠本速查表推导。无运行时定义且没有完整可用返回参数时，停在该步骤说明缺少的信息；不得试错提交付费任务。
- 服务端拒绝参数或目标引用过期时刷新对应能力/对象。目标、采样、内容或费用有变化，展示变化并按本 Skill 的确认要求重新确认和报价，不静默降级。
