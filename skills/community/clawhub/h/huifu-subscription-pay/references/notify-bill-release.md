# 回调推送-账单出账通知 (可选)

正文编号：13。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

推送类型：`BillRelease`。

后台推送与custom_notify_url交易异步分开配置。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| push | msg_type | 消息类型 | 变长20位String | 必填 | BillRelease | T109/R1 |
| push | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T109/R2 |
| push | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T109/R3 |
| push | req_seq_id | 订单编号 | 变长128位String | 必填 |  | T109/R4 |
| push | req_date | 订单编号日期 | 定长8位String | 必填 |  | T109/R5 |
| push | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T109/R6 |
| push | user_no | 用户编号 | 变长20位String | 必填 |  | T109/R7 |
| push | bill_no | 账单编号 | 变长128位String | 非必填 | 必须唯一 | T109/R8 |
| push | bill_status | 账单状态 | 变长20位String | 非必填 | 账单状态（WAIT_CONFIRM \| WAIT_RELEASE-待出账；WAIT_CHARGE-待核销；PORTION_CHARGE-部分核销；ALREADY_CHARGE-已核销；STOP-已终止） | T109/R9 |
| push | bill_amt | 账单金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T109/R10 |
| push | bill_release_date | 出账日 | 定长8位String | 必填 | yyyyMMdd | T109/R11 |
| push | payment_due_date | 扣款日 | 定长8位String | 必填 | yyyyMMdd | T109/R12 |
| push | bill_end_date | 扣款截止日期 | 定长8位String | 必填 | yyyyMMdd<br>针对个人的扣款 | T109/R13 |
| push | bill_remark | 账单说明 | 变长200位String | 非必填 | 备注 | T109/R14 |
| push | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T109/R15 |

## 正文说明

- 功能：针对存量绑卡不限期数账单，账单出账会提前一个月告知账单编号bill_no（P104）
- 无限期账单出账逻辑：第一次的，连续出两期，第一期如为当前时间状态为WAIT_CHARGE，否则为WAIT_RELEASE（P105）
- 。 然后 每期都会提前一个月出账的，连续出账的状态为WAIT_RELEASE（P106）
- 响应的返回值：RECV_ORD_ID开头的字符串（P107）

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
