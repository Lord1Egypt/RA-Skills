# 错误码、限额、计费

来源：https://platform.moss.cn/docs/errors-and-limits/error-codes 、 `.../limits` 、 `.../models/moss-live-1.1` （以线上为准）

## 通用 HTTP 错误（建连/普通接口）

| HTTP | type / code | 含义 | 处理 |
|---|---|---|---|
| 400 | `invalid_request_error` | 参数或结构错误 | 对照文档改请求体 |
| 400 | `missing_required_field` | 缺必填字段 | 补字段 |
| 400 | `invalid_field_value` / `invalid_range` | 取值非法 / 越界 | 按取值范围改 |
| 400 | `unsupported_response_format` / `unsupported_feature_for_model` | 输出格式或能力不支持 | 换格式或换模型 |
| 400 / 403 | `invalid_url` / `url_not_allowed` | URL 非法或被安全规则拒（禁 localhost/回环/私网） | 换公网可访问地址 |
| 401 | `authentication_error` | 鉴权失败 | 查 `Authorization: Bearer` |
| 403 | `permission_error` | Key 缺失/无效/权限不足/安全策略拦截 | 用普通 HTTP 接口（如 `GET /v1/models`）验证 Key |
| 402 | `billing_error` / `insufficient_credits` | 余额不足 | 控制台充值，别重试 |
| 429 | `rate_limit_error` / `rate_limit_exceeded` | 频率超限 | 退避后重试 |
| 429 | `concurrency_limit_exceeded` | 并发超限 | 复用连接 |
| 404 / 409 | `not_found_error` / `conflict_error` | 资源不存在 / 冲突 | 核对 ID |
| 403 | `safety_guardrail_blocked` | 安全策略拦截 | 调整内容，别换 Key 绕 |
| 5xx | `internal` / `upstream` / `service` / `timeout` | 服务端异常 | 指数退避重试 |

错误结构：

```json
{"error":{"message":"错误说明","type":"错误类型","param":null,"code":"错误码"}}
```

## MOSS-Live 专属协议错误（`error` 事件里的 code）

| code | 原因 | 处理 | 别做 |
|---|---|---|---|
| `invalid_public_request` | 事件名/字段/类型不符；或 `session.update` 一次提交指令 > 16000 字符；或沙箱请求字段位置/类型错 | 逐字段核对；长指令拆 `session.instructions.append` | 别原样重试 |
| `memory_scope_requires_user` | 用了 `memory_scope=user` 但连接 URL 没带稳定 `user` | URL 加 `&user=<稳定ID>`（URL 编码） | 别临时换 user |
| `memory_scope_immutable` / `invalid_memory_scope` | 想中途改记忆范围 | 恢复会话时沿用原设置，要换就新建会话 | 别在 update 里改 |
| `session_option_mismatch` / `invalid_session_option` | 重连时创建选项与原来不一致 | 重连沿用原 session_id + 相同 user + 原选项 | 别改参数硬重连 |
| `invalid_content` / `content_too_long` | append 内容为空或单次 > 2000 Unicode 字符 | 长结果先摘要 | 别分段塞满 |
| `invalid_delegation_id` / `unknown_delegation_id` | 委派 ID 与当前会话不匹配，或已被回收（每会话最多 32 条） | 核对 ID；会话级上下文用 null | 别用旧 ID 硬发 |
| `invalid_status` | commentary.status 不是 completed/in_progress/failed | 改正枚举 | — |
| `instructions_full` | 会话指令累计到 16000 字符 | 整理指令或新建会话 | 别再 append |
| `unknown_call_id` | 工具续答的 call_id 不存在/未确认 | 复用已完成调用的结果 | 别重复提交 |
| `invalid_event_id` / `event_id_conflict` | event_id 不是字符串、超 256 字节（沙箱 128），或同 ID 不同载荷 | 缩短并保证同 ID 同载荷 | 别复用 ID 改内容 |
| `delegation_terminal` | 委派已结束还继续发进度 | 停止 append | — |
| `delegation_cancel_failed` | 取消失败 | 查 `session.delegation.updated` 的 status=cancelled；client 模式还需确认执行器真停了 | 别当真任务已停 |
| `delegation_unavailable` | 未开 `delegation.type=server` 或环境未开放沙箱 | 检查创建选项 | — |
| `files_unavailable` / `files_attach_failed` | 沙箱文件关联不可用/失败（上传≠关联；任务运行中不能加文件） | 检查租户归属、数量大小、是否有任务在跑 | 别重复关联 |
| `delegation_submit_failed` | 任务提交失败且结果不确定 | **先 `session.delegation.list` 查**再决定重提 | 别直接重复提交 |
| `presentation_capacity` | 待播报结果过多 | 保留已完成结果稍后重试 | 别丢结果重发 |
| `unknown_response` | 目标回复不存在/已结束/已取消 | 核对 run_id 或 event_id | — |
| `response_queue_full` | 排队请求达 8 条 | 取消旧请求或等播完 | 别连发 |
| `invalid_response_request` | call_ids / speech / instructions 互斥冲突或长度越界 | 三选一 | — |
| `invalid_item` / `unknown_item` / `item_limit` | 历史条目格式错 / 不存在 / 已达 2000 条 | 核对 item_id | — |
| `unsupported_control` | 当前部署不支持该输出控制（如调语速） | 整条请求不生效，去掉该项 | 别重试同一项 |

**会话参数错误**：服务端先返回 `error`，再以 WebSocket **1008 / Invalid session option** 关闭 → 读 `session.updated.data.error` 修参数，不要原样重连。

**沙箱任务失败**要分开看：`error` 事件是请求错误（只影响该请求），`session.delegation.updated` 的 `data.status=failed` 才是任务执行失败。failed 是任务状态不是错误码；失败无原因时展示「任务执行失败」并保留 session_id / task_id / event_id 供排查。

## 限额

| 项 | 值 |
|---|---|
| 并发连接 | 每用户 3 条（WebSocket + WebRTC 合计，按模型计） |
| 单连接时长 | 60 分钟（3600 秒），从 `session_attached` 起算；返回更短上限时以返回为准 |
| 主动挂断等待 | 最多 5 秒等最终回执 |
| 待机阈值 | 5–60 秒可配 |
| 指令 | `persona.prompt` ≤ 8000；`instructions` 累计 ≤ 16000；单次 append ≤ 2000 |
| 工具 | ≤ 128 个，名称 ≤ 64 字符，字母/下划线开头 |
| 主动播报排队 | ≤ 8 条 |
| 委派记录 | 每会话 ≤ 32 条 |
| 手动历史条目 | ≤ 2000 条 |
| 图片（工具结果内联） | JPEG/PNG/GIF base64 data URL，最多 4 张，每张解码后 ≤ 8 MiB |

平台容量满时，即使你没有活跃会话也可能开不了新会话。

## 计费（价格会变，动真钱前先看模型页）

| 项 | 单价 | 说明 |
|---|---|---|
| 活跃语音 | ¥0.25 / 分钟 | 有待机机制时，只有非待机时长按活跃计 |
| 活跃视频 | ¥0.40 / 分钟 | 视频协商成功并开启即计时，即使没传画面 |
| 语音待机 | ¥0.05 / 分钟 | 活跃价的 20% |
| 视频待机 | ¥0.08 / 分钟 | 活跃价的 20% |
| WebSearch | ¥0.02 / 次 | 按成功调用，含空结果 |

- 1 元 = 20 积分；实际扣除以积分账单为准。
- 限免期（如 MOSS-Live 1.1 上线期的限时免费）不冻结额度、预占 ¥0、扣 0 积分，但**结束时间写在模型页顶部公告**，不要假设长期免费。
- 计时从 `session_attached` 开始，到服务端收到有效 `session.close` 或连接结束时停止；停表后的清理等待不计费。
- 达到 60 分钟服务端自动结束，无需 `session.close`；继续对话要重新连接。

## 用量回执

```json
{"action":"session.closed","data":{"session_id":"session_abc","usage":{"audio_duration_ms":33838,"video_duration_ms":0,"web_search_count":0}}}
```

- 收到就存盘记账。断网/强退可能收不到回执 —— **未收到不要把用量记成 0**。
- 挂断时未完成的搜索直接取消，不等待；收尾前没送达的用量不补计。
- 重复的 `session.close` 不会重复停表或结算。

## 实测记录（2026-12-21，v1.0.1）

用一个有效 Key 跑 `scripts/ws_smoke.py` 时踩到的三个点：

1. **`GET /v1/models` 返回 200 只说明 Key 有效，不代表 MOSS-Live 可用。** 该列表里**没有** `moss-live-1.1`（实时交互模型不在普通模型清单里），不要据此判定模型不存在。
2. **`moss-live-1.1` 建连返回 `HTTP 500` + `{"error":{"message":"billing error","type":"internal_error","code":"internal_server_error"}}`**：这是账户积分/额度的计费预检，**不是鉴权错误**。此时换 host（`api.moss.cn`）、加浏览器 UA 都无效；处理方式是去控制台看积分与限免状态，充值或领额度后重试。限免期内也可能因账户零余额而预检失败。
3. **不要用 `moss-vl-realtime-1.0` 代替验证。** 它和 `/v1/realtime` 不是同一套事件协议：向它发 `attach_session` 会被以 `1002 invalid control event` 关闭连接。

结论：`billing error` 出现时，脚本、Key、域名都没有问题，先把账户额度解决再跑。
