# 分润明细查询/下载

官网更新时间：2026-11-27。本地快照：2026-11-26（洛杉矶时间）。[汇付接口文档](https://paas.huifu.com/partners/api/doc/fz/api_fz_mx_cx.md)

`POST /v2/profit/profitDetail/query`。路径中的 `profitDetail` 保留大写 D。

## 查询条件

渠道商传本渠道的 `channel_id`，并提供 `req_date`、`req_seq_id` 和 `return_method`。起止日期采用北京时间，格式为 `yyyyMMdd`，省略时默认昨日，跨度最多 31 天。当日完成的交易次日 15:00 后可查，历史分润明细可能重算。页码从 1 开始，每页默认 1000 条，上限 1000 条。

按支付方式筛选时，`data.console_pay_types` 传原生 JSON 字符串数组。比如只查签约支付传 `["26"]`，同时查微信支付和签约支付传 `["04", "26"]`。查询全部支付方式时省略该字段。保留代码的前导零。字段表的长度栏为 8，未说明数组项数上限。响应中每条明细的同名字段是单个 `String(8)`，例如 `"26"`。

## 选择返回方式

| `return_method` | 请求与结果处理 |
| --- | --- |
| `"1"` 同步列表 | 在验签后的业务响应中读 `profit_detail_list`。正式表列为 Array，说明写 JSON 数组字符串，返回示例是原生数组。收到数组可直接遍历；收到字符串只解码一次并确认结果为数组。 |
| `"2"` 异步下载 | 请求必传 `notice_url`。同步响应的 `token_no` 为可选 String(32)。异步正式表要求 `resp_code`、`resp_desc`、`token_no`（String(32)）和 `detail_file_download_url`（String(512)）。成功示例省略了文件地址，实际收到地址后再下载。 |

文件通知先按已约定的方式验签，再用 `token_no` 关联原请求并幂等处理。原文未给出完整的异步验签原文、ACK、超时或重试规则。下载链接按敏感临时地址处理。[加签验签指南](https://paas.huifu.com/docs/start/#/api_v2jqyq)

## 明细字段

| `profit_detail_list[]` 中的字段 | 正式定义 | 读取说明 |
| --- | --- | --- |
| `trans_finish_time` | String(23)，必填 | 按北京时间读取，文档格式为 `yyyy-MM-dd HH:mm:ss`。 |
| `trans_direction` | String(2)，必填 | 取值为「正向」或「反向」。 |
| `profit_rate` | String(4)，可选 | 分润分成比例，官方示例为 `"1.00"`。 |
| `is_profit` | String(1)，必填 | 取值为「是」或「否」。 |
| `un_subsidy_amt` | String(32)，可选 | 非补贴支付金额，单位元，保留两位小数。 |

`lables`、`lables_desc` 按官方拼写取值。完整 68 条字段路径见[支付追加接口字段目录](payment-extension-complete-field-catalog.md)。

## SDK 接入

Java 调用 `BasePayClient.request(params, "v2.profit.profitDetail.query", false)`。PHP 向 BsPayClient 实例的 postRequest 传入 funcCode 为 `v2/profit/profitDetail/query` 的参数数组和 params。Python 调用 `DGTools.request_post("/v2/profit/profitDetail/query", payload)`。按语言传入列表或数组，交给 SDK 序列化和签名。[SDK 调用及列表解析示例](payment-extension-sdk-matrix.md)
