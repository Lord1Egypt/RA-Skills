# 微信支付宝入驻信息修改

[汇付接口文档](https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_atmodify.md) · 官网更新 2024-09-01 · 快照 2026-12-24

`POST /v2/merchant/busi/at/modify`，JSON。完整 63 条路径及来源摘要见[渠道与子账户字段目录](merchant-account-complete-field-catalog.md)中同名章节。代码任务联读[渠道 SDK 矩阵](merchant-channel-sdk-matrix.md)。

## 已入驻记录的批量修改

仅用于已成功入驻微信或支付宝的商户。需要补开业务时走[业务开通修改](merchant-onboarding-business-open-modify.md)。需要查渠道子商户号时走[AT 商户号查询](merchant-at-mercode-query.md)。

- 信封 `sys_id` 按渠道商或直连商户身份填写。业务 `data` 必填 `req_seq_id`、`req_date`（yyyyMMdd）、`at_reg_list`。单次最多 10 条。批量拆分时为每批分配独立流水，保留原业务关联。
- 每项必填商户 `huifu_id`、`product_id`、`fee_type`、`pay_way`（A 支付宝，W 微信）。外层产品号不能替代项内产品号。`pay_channel_id` 指定子渠道，省略时修改当前使用的入驻记录。
- 两个渠道都支持修改 `short_name`、`service_phone` 和结算卡资料。改地址 `mer_addr` 同传 `province_code`、`city_code`、`district_code`。证照类型 `business_license_type` 和 `license_code` 成对提交。
- 微信的 `service_codes` 是项内 JSON 数组字符串，先编码它。支付宝的 `cls_id`、`alipay_account`、`indirect_level` 及联系人信息按表核对。两渠道 `contact_type` 枚举不同。费率类型、MCC、地区和间联等级按目录对应说明中的官方链接取值。
- `data.ali_mer_logo` 在列表外，使用 F524 文件标识。仅支付宝、汇付自有渠道支持，不区分费率类型。不能以图片 URL 或原始文件内容代替。

## 结果和通知

先验签并检查 `resp_code` 和 `resp_desc`。同步和异步的 `data.at_reg_resp_list` 都是 JSON 数组字符串，必填性未标。按商户、产品、费率、支付通道和子渠道逐项关联，读取 `status`（S 成功，F 失败）及 `status_desc`。单独判断同步 `mer_logo_status` 和 `mer_logo_status_desc`，不得用批次受理结果覆盖逐项结果或 LOGO 结果。

选填 `busi_async_return_url`，为空不推送。异步业务体另有 `req_seq_id`、`req_date`，按原请求和明细幂等处理。通知外层、验签原文、ACK 与重试策略未公布，保留适配点。

## [需要官方确认]

- 请求表将 `data.at_reg_list` 标为 String、说明为 jsonArray，专属 SDK 声明字符串，示例却直接放数组。按表准备单次序列化的候选值，实际发送前核对项目约定，不自动换编码重试。响应示例内层引号未转义，不能直接复制。
- 支付宝的至少一项条件写为 `business_license` 与 `legal_cert_no`，表内只有 `license_code` 和 `business_license_type` 等字段。不可自行创造或替换键名。`contact_type` 长度 10 与 `LEGAL_PERSON` 示例也有冲突，不截断。
