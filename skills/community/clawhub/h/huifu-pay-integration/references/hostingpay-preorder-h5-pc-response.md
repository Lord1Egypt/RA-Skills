# H5、PC 预下单顶层返回参数

> 本文件覆盖 H5/PC 预下单的同步返回公共参数、同步 `data` 字段，以及异步 `resp_data` 顶层字段。渠道专属响应对象见 `references/hostingpay-preorder-h5-pc-response-channel.md`。

## 目录

- [同步预下单业务字段](#同步返回-data)
- [聚合跳转及微信小程序字段](#同步返回-dataaggr_pre_order_data)
- [异步通知业务字段](#异步返回-resp_data)

## 同步返回公共参数

| 参数 | 中文名 | 类型 | 长度 | 必填 | 说明 |
|------|--------|------|------|------|------|
| `sign` | 签名 | String | 512 | Y | 服务端经 SDK 验签后使用业务响应。[官网响应验签指引](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `data` | 响应内容体 | JSON | - | N | 业务返回参数 |

## 同步返回 `data`

| 参数 | 中文名 | 类型 | 长度 | 必填 | 说明 |
|------|--------|------|------|------|------|
| `resp_code` | 业务响应码 | String | 8 | Y | 见错误码文档；用于排查，不直接代表订单终态 |
| `resp_desc` | 业务响应信息 | String | 128 | Y | 业务返回描述 |
| `req_date` | 请求日期 | String | 8 | Y | 预下单时传入，原样返回 |
| `req_seq_id` | 请求流水号 | String | 64 | Y | 预下单时传入，原样返回 |
| `huifu_id` | 商户号 | String | 32 | Y | 预下单时传入，原样返回 |
| `pre_order_type` | 预下单类型 | String | 1 | Y | H5/PC 固定为 `1` |
| `pre_order_id` | 预下单 ID | String | 64 | Y | 汇付生成的预下单 ID |
| `goods_desc` | 商品描述 | String | 40 | Y | 商品描述 |
| `jump_url` | 支付跳转链接 | String | 256 | Y | 直接跳转该链接即可拉起支付 |
| `usage_type` | 订单类型 | String | 1 | N | `P`=支付，`R`=充值，默认 `P` |
| `trans_type` | 交易类型 | String | 256 | N | 多值时表示收银台可用支付类型 |
| `hosting_data` | 统一收银台扩展参数集合 | String | 2000 | Y | JSON 对象字符串 |
| `aggr_pre_order_data` | 聚合预下单参数集合 | String | 2000 | N | JSON 对象字符串，提供各渠道跳转信息 |
| `current_time` | 系统响应时间 | String | 14 | Y | 格式 `yyyyMMddHHmmss` |
| `time_expire` | 交易失效时间 | String | 14 | Y | 格式 `yyyyMMddHHmmss` |

## 同步返回 `data.hosting_data`

| 参数 | 中文名 | 类型 | 长度 | 必填 | 说明 |
|------|--------|------|------|------|------|
| `project_title` | 项目标题 | String | 64 | Y | 账单页展示标题 |
| `project_id` | 托管项目号 | String | 32 | Y | 商户创建的统一收银台托管项目号 |
| `private_info` | 商户私有信息 | String | 255 | N | 异步通知和主动查询中的 `remark` 原样返回 |
| `callback_url` | 回调地址 | String | 512 | N | 支付成功后跳转回该地址 |
| `request_type` | 请求类型 | String | 1 | C | `P`=PC 页面版，`M`=H5 页面版 |

## 同步返回 `data.aggr_pre_order_data`

先从 SDK 成功响应的业务数据取 `aggr_pre_order_data`；有值才解析为对象。下表是其子字段在解析后的位置。[官方同步返回参数](https://paas.huifu.com/partners/api/doc/cpjs/api_cpjs_hosting.md)

| 参数 | 中文名 | 类型 | 长度 | 必填 | 说明 |
|------|--------|------|------|------|------|
| `alipay_jump_url` | 支付宝跳转链接 | String | 256 | N | 客户端选择支付宝时使用返回的链接 |
| `miniapp_data` | 微信小程序返回集合 | String | 2000 | N | 表中定义为 String，说明为 object 格式。读取该字段后按对象内容解析 |
| `miniapp_data.gh_id` | 小程序原始 ID | String | 64 | N | 微信小程序标识 |
| `miniapp_data.path` | 小程序页面支付路径 | String | 64 | N | 微信小程序支付页面路径 |
| `miniapp_data.scheme_code` | 小程序跳转码 | String | 64 | N | 需要跳转码时使用实际返回值；请求 `need_scheme=N` 时返回空 |

正式 String 报文需要先解码外层，再解码内层 `miniapp_data`。已在应用中解析为对象的值可直接读取。请求中的 `miniapp_data.need_scheme` 与 `seq_id` 属于输入字段。成功预下单的顶层 `jump_url` 仍为必填，普通 H5/PC 可以只用它；渠道回参缺失时按实际可用入口展示。同步响应仍按本表的父子层级读取，聚合跳转集合仅用于同步预下单回参。前端拉起或回跳后按验签通知、查单确认支付终态。

## 异步返回说明


- 只有“成功发起支付”才会收到异步通知。
- 异步通知体核心业务节点为 `resp_data`。
- 接收后仍应按 `hf_seq_id` 做幂等，并结合查询接口做二次确认。

## 异步返回 `resp_data`

| 参数 | 中文名 | 类型 | 长度 | 必填 | 说明 |
|------|--------|------|------|------|------|
| `resp_code` | 业务返回码 | String | 8 | Y | 见错误码文档 |
| `resp_desc` | 业务返回信息 | String | 512 | Y | 业务返回描述 |
| `req_seq_id` | 请求流水号 | String | 64 | Y | 交易时传入，原样返回 |
| `req_date` | 请求时间 | String | 8 | Y | 交易时传入，格式 `yyyyMMdd` |
| `hf_seq_id` | 汇付全局流水号 | String | 40 | N | 汇付全局流水号 |
| `out_trans_id` | 用户账单交易订单号 | String | 64 | N | 用户账单上的交易订单号 |
| `party_order_id` | 用户账单商户订单号 | String | 64 | N | 用户账单上的商户订单号 |
| `huifu_id` | 商户号 | String | 32 | Y | 商户号 |
| `trans_type` | 交易类型 | String | 20 | N | 实际成交的支付渠道类型 |
| `trans_amt` | 交易金额 | String | 12 | N | 单位元 |
| `settlement_amt` | 结算金额 | String | 16 | N | 单位元 |
| `trans_stat` | 交易状态 | String | 1 | N | `S`=成功，`F`=失败 |
| `trans_finish_time` | 汇付侧交易完成时间 | String | 13 | N | 毫秒时间戳；String(13)，示例1791598928000 |
| `end_time` | 支付完成时间 | String | 14 | N | 格式 `yyyyMMddHHmmss` |
| `acct_date` | 入账时间 | String | 8 | N | 格式 `yyyyMMdd` |
| `debit_flag` | 借贷记标识 | String | 1 | N | `D`=借记卡，`C`=信用卡，`Z`=借贷合一卡 |
| `user_huifu_id` | 用户号 | String | 32 | N | 快捷支付时才有值 |
| `wx_user_id` | 微信用户唯一标识码 | String | 128 | N | 微信用户唯一标识码 |
| `wx_response` | 微信返回报文 | Object | 6000 | N | 详见渠道响应文档 |
| `alipay_response` | 支付宝返回报文 | Object | 6000 | N | 详见渠道响应文档 |
| `unionpay_response` | 银联返回报文 | Object | 6000 | N | 详见渠道响应文档 |
| `dy_response` | 抖音返回报文 | String | - | N | JSON 对象字符串；详见渠道响应文档 |
| `is_div` | 是否分账交易 | String | 1 | Y | `1`=分账，`0`=非分账 |
| `acct_split_bunch` | 分账对象 | String | 2048 | N | JSON 对象字符串 |
| `is_delay_acct` | 是否延时交易 | String | 1 | Y | `1`=延迟，`0`=不延迟 |
| `fee_flag` | 手续费扣款标志 | Int | 1 | N | `1`=外扣，`2`=内扣 |
| `fee_amount` | 手续费金额 | String | 16 | N | 单位元 |
| `trans_fee_allowance_info` | 手续费补贴信息 | Object | 6000 | N | 详见渠道响应文档 |
| `remark` | 备注 | String | 45 | N | 原样返回 |
| `bank_code` | 通道返回码 | String | 32 | N | 通道返回码 |
| `bank_message` | 通道返回描述 | String | 200 | N | 通道返回描述 |
| `bank_id` | 收款方银行代号 | String | 8 | N | 快捷、网银交易返回 |
| `bank_extend_param` | 银行扩展信息 | String | - | N | JSON 对象字符串 |
| `fee_formula_infos` | 手续费费率信息 | String | - | N | JSON 数组字符串 |
| `order_type` | 订单类型 | String | 1 | N | `P`=支付，`R`=充值 |
| `devs_id` | 汇付机具号 | String | 32 | Y | 通过汇付报备的机具必传 |
| `request_ip` | 请求 IP | String | 15 | N | 付款方 IP；支付成功后返回 |

## 实现备注

- `jump_url` 是同步返回里最关键的前端拉起字段；拿到之后仍然不能视为支付成功。
- 2026-10-10官网已明确通知 `trans_finish_time:String(13)` 为毫秒时间戳；`end_time:String(14)` 仍为 `yyyyMMddHHmmss`，分别解析。
- 渠道扩展对象很多，回调落库时建议把顶层字段和渠道对象分表或按 JSON 列分开存储。

## 2026-10-25 合单通知

本轮在异步通知新增 `async.resp_data.sub_orders_response` 子单信息，及其分账、手续费、延时和金额结构；完整类型与逐层wire以 `payment-complete-field-catalog.md` 为准。官方子单交易金额字段名为 `sub_trams_amt`，不得擅自改拼写；它和请求的 `sub_trans_amt` 分别建模。新增路径清单见 `hostingpay-preorder-h5-pc.md`。
