# 商户分润月/日汇总数据查询

官方来源：<https://paas.huifu.com/partners/api/doc/fz/api_fz_sh_cx.md>。官网更新时间：2026-09-09。本地快照：2026-11-22。

`POST /v2/profit/mer/query`

服务商查直属商户或下级服务商直属商户的分润时，upper_huifu_id 必传，取渠道号或一级代理商号。huifu_id 是可选的目标商户号。req_seq_id 当天唯一，req_date 按北京时间。file_type=M 选择月范围（yyyyMM，默认上月），D 选择日范围（yyyyMMdd，默认昨日），相应跨度最多 365 天。页码默认 1，每页默认 50、最多 100。

月汇总次月 2 日 15:00 后可查，日汇总次日 15:00 后可查。对重算后的数据可再次查询。分别读取 profit_month_list / profit_date_list，两个列表的金额字段都按官方表名 totla_amt 读取。保留上级机构与目标商户的身份字段。官网已标注旧明细下载链接的迁移期限，新接入走分润明细接口。

列表编码存在资料冲突。正式类型是 Array，说明写 jsonArray 格式字符串，返回示例展示原生数组。先完成 SDK 验签，再按实际类型处理：数组直接读取，字符串仅解码一次并验证结果为数组，其他类型进入异常处理。保留原报文用于验签，生产编码待官方确认。

使用官方通用 SDK。Java 调用 `BasePayClient.request(params, "v2.profit.mer.query", false)`。PHP 向 BsPayClient 实例的 postRequest 传入 funcCode 为 `v2/profit/mer/query` 的参数数组和 params。Python 调用 `DGTools.request_post("/v2/profit/mer/query", payload)`。 完整 63 条字段路径见 `payment-extension-complete-field-catalog.md` 的“商户分润月/日汇总数据查询”。请求头与验签见 `payment-extension-sdk-matrix.md`。
