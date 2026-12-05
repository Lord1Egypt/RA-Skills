# 工具契约 v2

对用户统一按“基础版次数/专业版次数”计费。billing_unit=generation，charges 的数值就是次数；quota 返回 remaining_times，不返回内部账本 balance。不得将专业版 1 次说成 100 点/100 次，也不按候选数量计算收费次数。Key 的 policy.mode=auto，不另设每日预算；旧 OAuth 预算 policy.unit=generation，上限也是次数。生成完成后重新读取账号与测试限制再报告剩余次数。

工具名可能带宿主前缀，按已连接 Musey 服务的工具描述选择。所有工具不接受 user_id、client_id、group_id 或 Token 参数，身份由本机已保存的 Key 或宿主连接提供，不把密钥写进参数文件。

| 工具 | 参数 | 用途 |
| --- | --- | --- |
| get_capabilities | 无 | 当前账号模型与计划 JSON schema |
| get_account | 无 | 额度、授权与消费策略 |
| validate_plan | plan | 校验完整固定输入，不收费 |
| quote_operation | plan | 产生有效期十分钟的不可变报价，不收费 |
| create_generation | quote_id, idempotency_key | 接受单批生成（付费边界） |
| get_job | operation_id 或 job_id，二者择一 | 状态、billing_status、track_ids、建议查询间隔 |
| list_jobs | cursor?, limit 1–50?, status?, current_connection? | 同账号外部任务找回 |
| list_tracks | cursor?, limit 1–50?, title? | 同账号曲库 |
| get_track | track_id | 作品详情、方案和真实格式 |
| get_asset_download | track_id, format=mp3/wav | 五分钟受限下载地址，保留原导出权益 |

list 的 next_cursor 非空才能继续分页。输入有额外未知字段会拒绝，不静默忽略。候选数 basic 为 1、其他为 2（预期，不保证全部成功），批次数仅 1。

- AUTH_REQUIRED / GRANT_REVOKED：重新连接，保留草稿与原操作 ID。
- INSUFFICIENT_SCOPE：说明用途并重新授权，禁止绕过。
- PLAN_INVALID / UNSUPPORTED_OPERATION：依据 field_errors 或实时 schema 修正，不能循环付费试错。
- APPROVAL_REQUIRED：打开 action_url；待实际审批后使用原 quote、原键重试。
- QUOTE_EXPIRED：生成前重新报价；已有 operation 用 get_job 查询。
- IDEMPOTENCY_CONFLICT：查询错误携带的 operation_id 或 list_jobs，不能换键盲重试。
- BUDGET_EXCEEDED / INSUFFICIENT_QUOTA：停止消费，提供管理连接或正常额度入口，不换账号。
- GENERATION_PAUSED：保留方案，已接受任务仍可查询。
- RATE_LIMITED：尊重 retry_after_seconds，降低查询频率。
- reconciling / reconciliation_required / refund_pending：核对原操作，不宣称失败已退款，不新建替代任务。
- NOT_FOUND：不区分不存在与无权，不尝试枚举其他账号资源。
- TEMPORARILY_UNAVAILABLE：保留上下文，稍后查询；执行请求必须保留原键。

传输 401/403 由宿主连接处理；业务失败出现在工具 isError 和 structuredContent.error。不要把 HTTP 200 当成工具成功。
