# 详细设计模板

> 位置：`docs/design/<功能>-detail.md`。
> 自检：`node "$SKILL_DIR/scripts/detail-check.mjs" docs/design/<功能>-detail.md`。
>
> 设计说明回答“做什么、为什么不做什么”；详细设计回答“具体怎么实现、怎么验证”。
> 详细设计的每个需求都要能在“测试矩阵”里找到对应的测试层级。

## 模块划分与职责

| 模块 | 职责 | 输入 | 输出 | 不负责 |
|---|---|---|---|---|
| `RefundService` | 退款业务规则与状态流转 | 订单、退款请求 | 退款单 | 支付渠道路由 |
| `PaymentGateway` | 渠道调用、签名、超时 | 退款单 | 渠道结果 | 业务规则 |
| `RefundWorker` | 异步重试与对账 | pending 退款单 | 终态 | 用户交互 |

约束：模块间只通过接口/事件通信，不跨层直接改数据库。

## 流程与时序

```text
买家提交 → 校验金额/归属 → 生成退款单(pending) → 调渠道
  ├─ 成功 → 状态 refunded → 发事件 → 更新订单行
  └─ 超时 → 保留 pending → Worker 重试 3 次 → 人工队列
```

关键步骤写清：谁调用、同步还是异步、超时多少、失败后谁兜底。

## 状态机

```text
created → pending → refunded
             ├─ failed → retrying → refunded / manual
             └─ cancelled
```

状态转换表：

| 当前状态 | 事件 | 下一状态 | 约束 |
|---|---|---|---|
| created | 提交 | pending | 金额 ≤ 实付 |
| pending | 渠道成功 | refunded | 幂等键一致 |
| pending | 超时 | retrying | 最多 3 次 |
| retrying | 仍失败 | manual | 通知运营 |

## 数据设计

- 表：`refund(id, order_id, amount_cents, reason, status, idempotency_key, created_at)`
- 索引：`(order_id, status)`、`UNIQUE(idempotency_key)`
- 迁移：`20260101_add_refund.sql`；新增列允许 NULL，回填后加 NOT NULL
- 约束：金额用整数分；软删记录不参与唯一索引

## 接口详细设计

### `POST /api/orders/{id}/refunds`

- 入参：`{ itemIds: string[], reason: string, idempotencyKey: string }`
- 返回 201：`{ id, status, amountCents }`
- 错误：400 参数错、401 未登录、403 非本人订单、409 状态冲突、422 金额超限
- 幂等：`idempotencyKey` 唯一；重复请求返回首次结果，不重复扣款
- 限流：按用户 5 次/分钟

## 错误码表

| 码 | HTTP | 含义 | 用户提示 | 重试 |
|---|---|---|---|---|
| `REFUND_AMOUNT_EXCEEDED` | 422 | 退款金额大于实付 | 退款金额不能超过实付金额 | 否 |
| `ORDER_CLOSED` | 409 | 订单已关闭 | 该订单无法退款 | 否 |
| `CHANNEL_TIMEOUT` | 504 | 渠道超时 | 正在处理，请稍后查看 | 是（幂等重试） |

## 幂等与并发

- 所有写接口要求客户端 `idempotency-key`；服务端 24h 内保存结果
- 状态更新用乐观锁 `WHERE status = expected`
- 同一订单的并发退款用行锁/分布式锁串行化
- 事务边界：创建退款单 + 锁定订单行在同一事务；渠道调用在事务外

## 安全与权限

- 资源级校验：`refund.userId === req.user.sub`，不满足返回 404（不暴露存在性）
- 管理端接口单独角色 `finance`，有审计日志
- 日志不记录完整卡号/手机号/token

## 可观测性

- 日志字段：`requestId`、`orderId`、`refundId`、`status`
- 指标：`refund_created_total`、`refund_success_rate`、`refund_retry_count`
- 告警：成功率 < 99% 连续 10 分钟、manual 队列 > 10

## 测试矩阵（V 模型）

| 需求/设计项 | 单元测试 | 集成测试 | 系统测试 | 验收标准 |
|---|---|---|---|---|
| 金额校验 | `amount > paid` 抛错 | API 返回 422 | 边界值 0/负数/超额 | Given 超额 When 提交 Then 422 + 错误码 |
| 幂等 | 同 key 只生成一次 | 并发两次请求 | 连续点击/重试 | Given 同 key When 重复提交 Then 一条退款单 |
| 超时重试 | Worker 重试计数 | 模拟渠道 504 | 渠道故障演练 | 3 次后进入人工队列 |
| 权限 | 角色判断函数 | 越权返回 404 | 买家访问他人订单 | 不泄露订单存在性 |

## 迁移与回滚

- 迁移：先加可空列 → 回填 → 加约束；生产用 `migrate deploy`；上线前先备份并在副本演练，确认可回滚且由用户显式确认后再执行
- 回滚：功能开关 `refund.partial.enabled`；已生成退款单继续处理
- 数据备份：迁移前快照 `refund` 表

## 风险与未决

- 渠道是否支持部分退款：开发前确认；不支持则降级整单退款
- 凭证存储合规：先用对象存储 30 天过期，法务确认后调整
