# Bug 类检查清单

| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| 授权缺失 | 是否按 auth()->id() 限定？是否用 Policy/Gate？ | critical |
| 批量赋值 | 是否用 $request->all() 直传 create()？ | critical |
| SQL 注入 | whereRaw/selectRaw 是否有字符串拼接？ | critical |
| XSS | Blade 中是否有 {!! !!}？ | critical |
| N+1 查询 | 循环中是否访问未预加载的关联？ | critical |
| 密码与加密 | 是否用 Hash::make()？是否有 MD5/SHA1？ | critical |
| 队列幂等性 | Job 是否有 #[Tries]？ | high |
| 事务与竞态 | 多步写操作是否在事务中？ | high |
| 迁移安全 | 新增列是否有默认值？ | high |
| 动态模型属性 | 是否动态赋值非数据库字段？ | medium |

## 支付回调

| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| notify 路由注册 | 生产是否注册 notify 路由？`routes/api.php` 中是否用 `env !== production` 限制？ | critical |
| mock 路由隔离 | mock 回调是否仅 `testing` 注册？生产可达即为无验签 | critical |
| 验签恒真 | `verifyNotify` 是否恒返回 `verified = true`？ | critical |
| 金额服务端比对 | `amount_in_cents` 是否与订单金额比对？不得信任请求体 | critical |
| 幂等 | 同一 `order_no` 重复回调是否重复入账？ | high |
| 未知订单 | 未知 `order_no` 是否返回 FAIL 而非抛异常？ | high |
| 并发安全 | 回调处理是否在事务内 + `lockForUpdate`？ | high |

## Mock 网关

| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| 生产网关显式配置 | `PAYMENT_GATEWAY` 是否显式设为真实网关，而非依赖 config 默认 `mock`？ | critical |
| 工厂守卫 | `PaymentGatewayFactory::make()` 在 `allow_mock=false` 时是否仍返回 Mock？ | critical |
| 紧急开关 | `ALLOW_MOCK_PAYMENT` 是否为 false？ | critical |
| 守卫覆盖 | 除 `WalletController::deposit` 外，是否有调用 `PaymentGatewayInterface` 但无守卫的入口？ | high |
| 金额缺省 | `MockPaymentGateway::verifyNotify` 是否有 `?? 默认值` 掩盖缺失字段？ | medium |

## API 版本一致

| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| 前后缀一致 | 前端调用路径与后端路由前缀是否一致（`/api/v1`）？ | high |
| 路径差集 | 列出「前端有、后端无」路径，逐条决策：补建 / 删调用 / 改映射 / 保留迭代 | high |
| 反向差集 | 「后端有、前端未用」的 v1 路由是否属前端未迁移能力？ | medium |
| Scribe 一致 | 文档路径是否与 `route:list` 实际路由一一对应？声明了但无路由即过期 | medium |
| 路径映射层 | 契约登记表是否含路径映射，而非仅类型绑定？ | medium |

## 数据库与状态机
| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| 数据库字段一致性 | with()/select() 引用的字段是否在对应表中存在？ | critical |
| 状态机完整性 | 业务状态流转是否覆盖所有合法前置状态？ | high |

## 前后端契约
| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| 前后端数据格式契约 | 时间戳/日期/金额等字段的格式在前后端是否一致？ | high |
| 公开接口误加认证 | 商品详情附属数据（评论/评价）是否需要登录？ | high |
| PATH_MAP 完整性 | 前端所有 request 调用路径是否都在 PATH_MAP 中有映射？ | high |
