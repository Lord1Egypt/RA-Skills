# 回调推送-自动代扣通知

正文编号：12。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

推送类型：`AutomaticDeduction`。

后台推送与custom_notify_url交易异步分开配置。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| push | msg_type | 消息类型 | 变长20位String | 必填 | AutomaticDeduction | T100/R1 |
| push | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T100/R2 |
| push | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T100/R3 |
| push | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T100/R4 |
| push | req_date | 请求日期 | 定长8位String | 必填 |  | T100/R5 |
| push | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T100/R6 |
| push | pc_id | 缴费类目 | 变长32位String | 非必填 |  | T100/R7 |
| push | user_no | 用户编号 | 变长20位String | 必填 |  | T100/R8 |
| push | multi_period_name | 多期账单名称 | 变长50位String | 必填 |  | T100/R9 |
| push | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T100/R10 |
| push | multi_period_num | 多期账单期号 | 变长20位String | 非必填 |  | T100/R11 |
| push | bill_no | 账单编号 | 变长128位String | 必填 |  | T100/R12 |
| push | sys_seq_id | 扣款支付流水号 | 变长128位String | 非必填 | 支付流水号 | T100/R13 |
| push | hf_seq_id | 汇付全局支付流水号 | 变长128位String | 非必填 |  | T100/R14 |
| push | trans_finish_time | 支付完成时间 | 变长128位String | 非必填 | 格式：yyyyMMddHHmmss | T100/R15 |
| push | pay_status | 扣款状态 | 定长1位String | 必填 | S：成功  F:失败 | T100/R16 |
| push | pay_amt | 扣款金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T100/R17 |
| push | remark | 备注 | 变长256位String | 非必填 |  | T100/R18 |

## 正文说明

- 功能：只是针对账单的被动扣款成功/失败的推送（P97）
- 响应的返回值：RECV_ORD_ID开头的字符串（P98）

## 支付完成时间

验签后从 `resp_data.trans_finish_time` 读取可选的支付完成时间，例如 `"20261225143005"`。保留原字符串，缺失时仍按正常流程处理，不用通知接收时间填补。扣款结果以 `pay_status` 为准。

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
