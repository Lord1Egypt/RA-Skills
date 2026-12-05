# ICS自动退款异步推送消息

正文编号：18。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

推送类型：`IcsAutoRefund`。

后台推送与custom_notify_url交易异步分开配置。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| push | msg_type | 消息类型 | 变长20位 | 必填 | IcsAutoRefund | T183/R1 |
| push | resp_code | 业务响应码 | 定长8位 | 必填 | 00000000 | T183/R2 |
| push | resp_desc | 业务响应信息 | 变长512位 | 选填 | 返回描述 | T183/R3 |
| push | req_seq_id | 退款流水号 | 变长128位 | 必填 |  | T183/R4 |
| push | req_date | 退款日期 | 定长8位 | 必填 |  | T183/R5 |
| push | hf_req_id | 退款全局流水号 | 变长128位 | 必填 |  | T183/R6 |
| push | org_hf_req_id | 原支付全局流水号 | 变长128位 | 必填 |  | T183/R7 |
| push | org_req_seq_id | 原支付请求流水号 | 变长128位 | 非必填 |  | T183/R8 |
| push | ticket_id | 投诉单编号 | 变长32位 | 必填 |  | T183/R9 |
| push | trans_stat | 退款状态 | 定长1位 | 必填 | S：成功 F：失败 | T183/R10 |
| push | ord_amt | 退款金额 | 变长14位 | 必填 | 保留2位小数 | T183/R11 |
| push | ticket_create_time | 投诉单创建时间 | 变长14位 | 非必填 | yyyyMMddHHmmss | T183/R12 |
| push | mobile_no_mask | 客户手机号 | 定长11位 | 非必填 |  | T183/R13 |
| push | card_no_mask | 客户银行号 | 变长20位 | 非必填 |  | T183/R14 |
| push | user_name | 投诉人名称 | 变长128位 | 非必填 |  | T183/R15 |
| push | huifu_id | 汇付商户号 | 变长19位 | 非必填 |  | T183/R16 |
| push | product_id | 产品号 | 变长19位 | 非必填 |  | T183/R17 |
| push | remark | 备注 | 变长64位 | 必填 | 失败原因 | T183/R18 |
| push | mer_name | 商户名称 | 变长64位 | 非必填 |  | T183/R19 |

## 正文说明

- 功能：需要事先接入的ICS自动退款，才会发通知。这个是第14个接口退款通知接口的消息包含 ICS字段退款消息推送（P181）
- 响应的返回值：RECV_ORD_ID开头的字符串（P182）

退款排障联读 [错误码表](refund-errors.md)，保留原始resp_code与resp_desc，重复错误码不能唯一确定原因。

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
