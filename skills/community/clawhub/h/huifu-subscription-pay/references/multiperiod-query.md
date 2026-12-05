# 多期账单查询接口

正文编号：3。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

路径：`/kac-institutepay-ser/api/multiperiod/query`。

Java/PHP方法：`queryMultiperiod`；Python使用对应snake_case方法（见语言接入）。传输证据：java。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T51/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T51/R2 |
| request | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T51/R3 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T51/R6 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T51/R7 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T51/R8 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T51/R9 |
| response | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T51/R10 |
| response | user_no | 用户编号 | 变长20位String | 必填 |  | T51/R11 |
| response | multi_period_name | 多期账单名称 | 变长50位String | 必填 |  | T51/R12 |
| response | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T51/R13 |
| response | multi_period_status | 多期账单状态 | 变长20位String | 必填 | 多期账单状态（PROCESS-进行中；STOP-已终止；FINISH-已完成） | T51/R14 |
| response | multi_period_total_amt | 多期账单总金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T51/R15 |
| response | size | 多期账单明细条数 | 定长8位String | 必填 |  | T51/R16 |
| response | remark | 多期账单说明 | 变长200位String | 非必填 | 备注 | T51/R17 |
| response | bind_status | 扣款账户绑卡状态 | 定长1位String | 非必填 | Y：成功； 为空未绑卡 | T51/R18 |
| response | bind_card_mask | 扣款账户的掩码 | 变长256位String | 非必填 | 为空未绑卡 | T51/R19 |
| response | bank_name | 银行名称 | 变长256位String | 非必填 |  | T51/R20 |
| response | multi_period_info_details | 多期账单明细列表 | List<MultiPeriodInfoDetailDTO> | 必填 |  | T51/R21 |
| response | multi_period_info_details[].bill_no | 账单编号 | 变长128位String | 非必填 | 必须唯一 | T51/R23 |
| response | multi_period_info_details[].bill_status | 账单状态 | 变长20位String | 非必填 | 账单状态<br>（WAIT_CONFIRM \| WAIT_RELEASE-待出账；WAIT_CHARGE-待核销；ALREADY_CHARGE-已核销；STOP-已终止；REFUND-已退款） | T51/R24 |
| response | multi_period_info_details[].bill_amt | 账单金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T51/R25 |
| response | multi_period_info_details[].bill_release_date | 出账日 | 定长8位String | 必填 | yyyyMMdd | T51/R26 |
| response | multi_period_info_details[].payment_due_date | 扣款日 | 定长8位String | 必填 | yyyyMMdd | T51/R27 |
| response | multi_period_info_details[].bill_end_date | 扣款截止日期 | 定长8位String | 必填 | yyyyMMdd<br>针对个人的扣款 | T51/R28 |
| response | multi_period_info_details[].bill_remark | 账单说明 | 变长200位String | 非必填 | 备注 | T51/R29 |
| response | multi_period_info_details[].multi_period_num | 期数编号 | 变长256位String | 非必填 | 第几期 | T51/R30 |

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
