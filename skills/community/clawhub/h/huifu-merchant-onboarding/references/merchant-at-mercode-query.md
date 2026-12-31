# 商户AT商户号查询

[汇付接口文档](https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_atshhcx.md) · 官网更新 2026-11-16 · 快照 2026-12-24

`POST /v2/merchant/busi/mercode/query`，JSON。完整 22 条路径及来源摘要见[渠道与子账户字段目录](merchant-account-complete-field-catalog.md)中同名章节。代码任务联读[渠道 SDK 矩阵](merchant-channel-sdk-matrix.md)。

## 查询银联或网联下的渠道商户号

商户已成功入驻支付宝或微信时使用。外层 `sys_id` 为渠道商或直连商户的汇付 ID。业务请求只含五个必填字符串。

| 字段 | 取值 |
| --- | --- |
| `huifu_id` | 目标商户汇付 ID |
| `req_date`、`req_seq_id` | 请求日期 yyyyMMdd 和请求流水 |
| `pay_way` | A 支付宝，W 微信。响应中出现的 U 云闪付不能作为请求枚举 |
| `fee_type` | 费率类型，见字段目录中的微信业务开通类型链接。SDK 专属类未声明，必须用同名扩展补齐 |

## 验签后逐项读取

先检查 `resp_code`、`resp_desc`，再读取可选 `data.mer_reg_info_list`。同一商户可有多条渠道记录，按 `channel_type`（U 银联，N 网联）和 `bank_channel_no` 区分，渠道号为空表示汇付渠道。不要默认取第一条。

- `huifu_id` 是汇付商户号，`sub_mer_id` 与 `sub_mer_name` 是入驻返回的二级商户号和名称，`bank_mer_code` 是该渠道下的真实子商户号。保留原字符串。
- 列表说明及示例指向 JSON 数组字符串，表格类型列为空、长度列写了 String，[需要官方确认] 正式类型和长度。字符串解析一次，若 SDK 已解成数组则直接遍历。拒绝畸形项，列表缺失不推断未入驻。
- 示例项的 `product_id` 未列入正式响应子表，不能设为必填。无异步表。修改入驻资料另见[AT 修改](merchant-at-modify.md)。
