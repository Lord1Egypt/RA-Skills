# 抖音商户配置查询

[汇付接口文档](https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_dyshpzcx.md) · 官网更新 2026-09-17 · 快照 2026-12-24

`POST /v2/merchant/busi/dyconfig/query`，JSON。完整 19 条路径及来源摘要见[渠道与子账户字段目录](merchant-account-complete-field-catalog.md)中同名章节。代码任务联读[渠道 SDK 矩阵](merchant-channel-sdk-matrix.md)。

## 读取已配置的 APPID

适用于已开通网页应用或小程序支付的商户。可用于新增前核查、异步结果缺失和部分成功后的核对。需要新增时读[抖音商户配置](merchant-douyin-config.md)。

- 外层 `sys_id` 为渠道商或总部商户汇付 ID。业务层必填 `req_seq_id`、`req_date`（yyyyMMdd）、`huifu_id`，可选 `bank_channel_no`。文档将前两项描述为原请求流水和日期，沿用调用方提供的原值。首次查询无原流水时如何取值 [需要官方确认]，不擅自生成替代值。
- 表内 `huifu_id` 说明固定 18 位，与示例长度存在冲突，保留原始商户号并确认。请求不传 APPID、密钥、`apply_no` 或通知地址。

## 验签后读取两层列表

检查 `resp_code`、`resp_desc`。可选 `data.dy_config_bo_list` 定义为 Object，说明为 jsonArray，示例却是 JSON 数组字符串，[需要官方确认] 实际编码。若为字符串只解析一次，已是列表则直接读取。拒绝无效结构，缺失列表不等于确认没有配置。

1. 每条按 `bank_channel_no` 区分渠道。可选 `dy_applet_app_id`、`dy_web_app_id` 是返回字段，长度 32，不能放宽新增请求的长度 20。
2. 继续读取项内可选 `dy_config_list`（Object，说明为 jsonArray，示例为数组）。每项必填 `config_type` 和 `config_value`。保留同类型的多个值，不能按类型覆盖。
3. 查询返回 `1` 为小程序，`2` 为网页应用。新增通知恰好是 `01` 网页应用、`02` 小程序。按来源分别映射，禁止直接转数字合并。查询结果没有 `config_stat`，也不返回密钥。
