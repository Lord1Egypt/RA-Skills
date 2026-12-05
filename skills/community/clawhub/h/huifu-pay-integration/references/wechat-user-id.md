# 微信用户标识查询

官方来源：<https://paas.huifu.com/partners/api/doc/smzf/api_wxyhbs.md>。官网更新时间：2025-03-10。本地快照：2026-11-22。

`POST /v2/trade/wxusermark/query`

开通微信支付权限的商户可以在用户付款前扫描付款码，用 auth_code 查询用户标识并关联会员。请求必填 huifu_id、req_date、req_seq_id、auth_code。sub_appid 在字段表标为 N，说明中要求微信 JS/小程序及获取子商户标识时提供。channel_no 仅按自有渠道配置传入。付款码与用户标识应按敏感数据处理。

先验签并检查业务响应码，再将可选的 wx_usermark_response 按 String(JSON Object) 解码，读取其中的 trans_stat（S/F）。open_id 属于商户 appid，sub_open_id 属于子商户 appid，两者均为可选字段。标识查询成功时仍需按业务流程单独发起付款。保留正式字段的下划线拼写。

当业务码为 10000000 时，按 resp_desc 定位缺失字段、长度、格式或枚举。22000000 涉及产品号或产品状态，22000005 涉及商户渠道入驻配置。23000001 表示交易不存在，90000000 表示查询失败，98888888 表示系统错误。仅在需要核查入驻配置时转交进件 Skill。

三语言 SDK 使用专属类 `V2TradeWxusermarkQueryRequest`，Python 模块为 `dg_sdk.request.v2_trade_wxusermark_query_request`。完整 25 条字段路径见 `payment-extension-complete-field-catalog.md` 的“微信用户标识查询”。请求头与验签见 `payment-extension-sdk-matrix.md`。
