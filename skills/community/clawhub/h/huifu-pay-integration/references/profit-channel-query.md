# 服务商分润月/日汇总数据查询

官方来源：<https://paas.huifu.com/partners/api/doc/fz/api_fz_fws_cx.md>。官网更新时间：2026-09-09。本地快照：2026-11-22。

`POST /v2/profit/channel/query`

服务商查自身月/日分润时，huifu_id 取渠道号或一级代理商号。req_seq_id 当天唯一，req_date 使用北京时间 yyyyMMdd。file_type=M 使用起止月份 yyyyMM，默认上月。file_type=D 使用起止日期 yyyyMMdd，默认昨日。两类条件仅对应所选模式，各自跨度最多 365 天。页码从 1 开始，默认每页 50，最大 100。

月数据次月 2 日 15:00 后可查，日数据次日 15:00 后可查。汇付可能重算，差异按原口径重查。按 file_type 读取 profit_month_list 或 profit_date_list。月表字段为 total_amt，日表原文为 totla_amt。官网将旧 download_url 标为下线迁移项，新接入通过分润明细查询/下载接口取得文件。

列表编码存在资料冲突。正式类型是 Array，说明写 jsonArray 格式字符串，返回示例展示原生数组。先完成 SDK 验签，再按实际类型处理：数组直接读取，字符串仅解码一次并验证结果为数组，其他类型进入异常处理。保留原报文用于验签，生产编码待官方确认。

使用官方通用 SDK。Java 调用 `BasePayClient.request(params, "v2.profit.channel.query", false)`。PHP 向 BsPayClient 实例的 postRequest 传入 funcCode 为 `v2/profit/channel/query` 的参数数组和 params。Python 调用 `DGTools.request_post("/v2/profit/channel/query", payload)`。 完整 57 条字段路径见 `payment-extension-complete-field-catalog.md` 的“服务商分润月/日汇总数据查询”。请求头与验签见 `payment-extension-sdk-matrix.md`。
