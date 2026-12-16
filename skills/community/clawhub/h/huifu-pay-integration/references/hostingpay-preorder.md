# 托管支付预下单

这份文档覆盖 H5/PC、支付宝小程序、微信小程序和抖音直连四类托管预下单场景。

## 目录

- [选择预下单类型](#pre_order_type-对照)
- [通用字段与各场景的 JSON 对象字符串](#通用请求字段)
- [同步返回字段](#通用返回字段)

## 预下单主流程

```text
准备 project_id / notify_url / callback_url
  -> 选择 pre_order_type
  -> 调用 v2/trade/hosting/payment/preorder
  -> 保存 pre_order_id / req_seq_id / req_date
  -> 前端跳转或接入 checkout-js
  -> 回到 hostingpay-async-webhook + hostingpay-query 做服务端最终确认闭环
```

## pre_order_type 对照

| 场景 | pre_order_type |
| --- | --- |
| H5 / PC 网页、动态二维码，或在同一托管预下单中取得微信与支付宝跳转参数 | `1` |
| 支付宝小程序 | `2` |
| 微信小程序 | `3` |
| 抖音直连 | `4` |

## 关键前置条件

| 场景 | 按所选接入方式准备 |
| --- | --- |
| H5 / PC | 控台托管项目、`project_id`、支付方式配置 |
| 支付宝小程序 | 托管支付权限、费率及必填的 `app_data`。需要绑定买家信息时按条件提供 `alipay_data` |
| 微信小程序 | 确定 `miniapp_data.need_scheme`。自有渠道填写已发布的应用 ID `seq_id`，使用汇付微信插件时省略 `seq_id` |
| 抖音直连 | 抖音开放平台应用、`dy_data.sub_appid`、`busi_scene` 和真实客户端 IP |
| 通知和回跳 | 接收支付通知时准备 `notify_url`。页面回跳地址按各场景的字段表配置 |

## 通用请求字段

本页只给预下单选择和关键字段，不是完整 DTO。生成请求、响应或异步通知模型时，必须同时读取 `references/payment-complete-field-catalog.md` 中对应端形态的完整路径合同和一个端形态原子文档。

| 字段 | 说明 |
| --- | --- |
| `huifu_id` | 商户号 |
| `req_date` | 请求日期 |
| `req_seq_id` | 请求流水号 |
| `pre_order_type` | 场景类型 |
| `trans_amt` | 交易金额 |
| `goods_desc` | 商品描述 |
| `notify_url` | 异步通知地址 |
| `fee_split_flag` | 是否交易手续费分摊，新版托管预下单字段，`Y`=分摊、`N`=不分摊 |

三种托管请求在 SDK 边界各将下列字段序列化为 JSON 对象字符串，正式长度均为 2000。对象内声明为 Object 的子字段（例如 `biz_info.payer_check_wx`）随父对象一起编码。

| 预下单场景 | 必填的对象字符串 | 本次官网明确编码的选填对象字符串 | 同步拉起入口 |
| --- | --- | --- | --- |
| H5/PC `1` | `hosting_data` | `biz_info`，聚合跳转场景的 `app_data`、`miniapp_data` | `data.jump_url`，聚合模式另取可选的 `data.aggr_pre_order_data` |
| 支付宝小程序 `2` | `app_data` | `hosting_data`、`biz_info` | `data.jump_url` |
| 微信小程序 `3` | `miniapp_data` | `hosting_data`、`biz_info`、`split_pay_data` | 对 `data.miniapp_data` 解码一次，读取微信拉起参数 |

## 请求头强制约束

- `v2/trade/hosting/payment/preorder` 必须带 `jpt-x-skill-source: <skill_source>`
- 如果当前按 PHP 接入，且请求 `data` 中存在 `huifu_id`，还必须带 `jpt-x-skill-huifu_id: <data.huifu_id>`
- 当前 Skill 包对齐的官方 PHP SDK 主链路在 `MerConfig.skill_source` 已配置时，会自动带 `jpt-x-skill-source`，并在当前请求 `huifu_id` 存在且非空时自动带 `jpt-x-skill-huifu_id`
- 当前 Java SDK 基线也会在请求 `data` 中存在 `huifu_id` 且非空时自动带 `jpt-x-skill-huifu_id: <data.huifu_id>`
- 这两项属于 HTTP 请求头，不属于业务报文 `data`；完整口径以 `references/shared-request-header-policy.md` 为准

## 通用返回字段

| 字段 | 说明 |
| --- | --- |
| `resp_code` | 受理结果 |
| `req_seq_id` | 请求流水号 |
| `req_date` | 请求日期 |
| `pre_order_id` | 预下单标识 |
| `jump_url` | 跳转收银台或拉起支付地址 |

## 协作边界

- 已有 H5/PC 预下单，客户端自选微信或支付宝、需要插件或 Scheme 拉起时，继续使用 H5 Request 和 `pre_order_type=1`。普通收银台使用 `jump_url`，选择聚合跳转时使用 `aggre_scene_type=aggr_pre_order`。字段与 Java/PHP/Python 调用见 [H5/PC 预下单](hostingpay-preorder-h5-pc.md) 和 [客户端聚合跳转](hostingpay-preorder-h5-pc-jump.md)。
- 前端明确使用 checkout-js 组件时读 `references/checkout-js.md`。
- 如果是抖音直连下单，下一步读 `references/hostingpay-preorder-douyin-direct.md`
- 页面回跳只代表前端流程结束，不代表订单最终成功
- 最终状态必须回到服务端闭环：异步通知验签/幂等 + `references/hostingpay-query.md` 查单二次确认或补偿查询

## PHP 路径

托管支付 PHP 支持预下单，默认入口先读：

- `references/hostingpay-php-adapter.md`
- `references/hostingpay-preorder-php-scenarios.md`

如果只是核对补头或签名口径，读取 `references/shared-request-header-policy.md` 与 `references/shared-signing-v2.md`

## 下一步

- 前端嵌入收银台：读 `references/checkout-js.md`
- 服务端最终确认闭环：读 `references/hostingpay-async-webhook.md` 和 `references/hostingpay-query.md`
