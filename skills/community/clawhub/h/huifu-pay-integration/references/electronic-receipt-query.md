# 电子回单查询

官方来源：<https://paas.huifu.com/partners/api/doc/api_dzhdcx.md>。官网更新时间：2026-11-19。本地快照：2026-11-22。

`POST /v2/trade/payment/getelectronicreceipt`

渠道商或 SaaS 服务商在交易完成后按原交易获取电子回单。huifu_id 必填。按 org_hf_seq_id 或一组 org_req_seq_id、org_req_date、pay_type 定位，至少提供一组。结算场景使用结算流水编号，灵工支付按原文使用电子回单流水号。申请回单不会触发新的支付或出金。

template_type 默认为 1（订单），其余枚举为 2（金额模板）、3（收费模板）、4（退款模板）。类型 1 或 2 时 show_feemat 条件必填；只有金额模板允许使用 is_div 分账模式。payer_name 仅对结算、取现、代发生效。保留官网字段名 show_feemat。通过正式响应的 download_url、viewpdf_url 获取下载或预览。分账模式返回 ZIP，下载链接有效期 3 天；其他模式按原文返回 PDF、下载链接长期有效。回单内容和带授权参数的 URL 不写日志。

三语言 SDK 使用专属类 `V2TradePaymentGetelectronicreceiptRequest`，Python 模块为 `dg_sdk.request.v2_trade_payment_getelectronicreceipt_request`。完整 19 条字段路径见 `payment-extension-complete-field-catalog.md` 的“电子回单查询”。请求头与验签见 `payment-extension-sdk-matrix.md`。
