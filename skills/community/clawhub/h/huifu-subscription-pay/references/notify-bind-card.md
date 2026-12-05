# 回调推送-绑卡成功结果通知

正文编号：11。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

推送类型：`BindCard`。

后台推送与custom_notify_url交易异步分开配置。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| push | msg_type | 消息类型 | 变长20位String | 必填 | BindCard | T93/R1 |
| push | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T93/R2 |
| push | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T93/R3 |
| push | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T93/R4 |
| push | req_date | 请求日期 | 定长8位String | 必填 |  | T93/R5 |
| push | bind_card_mask | 扣款账户的掩码 | 变长256位String | 必填 |  | T93/R6 |
| push | bank_name | 银行名称 | 变长256位String | 必填 |  | T93/R7 |
| push | bind_card_time | 绑卡时间 | 定长14位String | 必填 | yyyyMMddHHmmss | T93/R8 |
| push | bind_status | 绑卡状态 | 定长1位String | 必填 | S：成功 | T93/R9 |
| push | pc_id | 缴费类目 | 变长32位String | 非必填 |  | T93/R10 |
| push | card_name | 绑卡人名称 | 变长256位String | 非必填 |  | T93/R11 |
| push | card_mobile_mask | 绑卡手机号掩码 | 变长32位String | 非必填 |  | T93/R12 |
| push | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T93/R13 |
| push | user_no | 用户编号 | 变长20位String | 必填 |  | T93/R14 |
| push | multi_period_name | 多期账单名称 | 变长50位String | 必填 |  | T93/R15 |
| push | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T93/R16 |
| push | remark | 备注 | 变长256位String | 非必填 |  | T93/R17 |
| push | multi_period_info_details | 多期账单明细列表 | List<MultiPeriodInfoDetailDTO> | 非必填 | 无限期账单为空<br>有期数账单有 | T93/R18 |
| push | multi_period_info_details[].bill_no | 账单编号 | 变长128位String | 非必填 | 必须唯一 | T93/R20 |
| push | multi_period_info_details[].bill_status | 账单状态 | 变长20位String | 非必填 | 账单状态（WAIT_CONFIRM \| WAIT_RELEASE-待出账；WAIT_CHARGE-待核销；PORTION_CHARGE-部分核销；ALREADY_CHARGE-已核销；STOP-已终止） | T93/R21 |
| push | multi_period_info_details[].bill_amt | 账单金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T93/R22 |
| push | multi_period_info_details[].bill_release_date | 出账日 | 定长8位String | 必填 | yyyyMMdd | T93/R23 |
| push | multi_period_info_details[].payment_due_date | 扣款日 | 定长8位String | 必填 | yyyyMMdd | T93/R24 |
| push | multi_period_info_details[].bill_end_date | 扣款截止日期 | 定长8位String | 必填 | yyyyMMdd<br>针对个人的扣款 | T93/R25 |
| push | multi_period_info_details[].bill_remark | 账单说明 | 变长200位String | 非必填 | 备注 | T93/R26 |

## 正文说明

- 功能：针对个人用户的绑卡成功推送，多期账单生成接口与扣款账户变更接口都会推送（P90）
- 响应的返回值：RECV_ORD_ID开头的字符串（P91）

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
