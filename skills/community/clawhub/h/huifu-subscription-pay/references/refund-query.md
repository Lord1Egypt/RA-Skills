# 退款查询接口

正文编号：10。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

路径：`/kac-institutepay-ser/api/refund/query`。

Java/PHP方法：`queryRefund`；Python使用对应snake_case方法（见语言接入）。传输证据：java。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T84/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T84/R2 |
| request | refund_seq_id | 退款请求流水号 | 变长128位String | 必填 |  | T84/R3 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T84/R5 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T84/R6 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T84/R7 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T84/R8 |
| response | project_no | 项目编号 | 变长20位String | 必填 |  | T84/R9 |
| response | trans_stat | 交易状态 | 变长30位String | 必填 | S：成功 P:处理中、F：失败，交易状态以此字段为准。示例值：S<br>支付是否成功，仅参考这个字段 | T84/R10 |
| response | org_req_seq_id | 原请求流水号 | 变长128位String | 非必填 |  | T84/R11 |
| response | org_req_date | 原请求日期 | 定长8位String | 非必填 | 请求格式：yyyyMMdd | T84/R12 |
| response | refund_amt | 退款金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T84/R13 |
| response | bill_no | 账单编号 | 变长1024位String | 非必填 | 如有多个;号隔开 | T84/R14 |
| response | user_no | 用户编号 | 变长20位String | 非必填 | 用户编号 | T84/R15 |
| response | remark | 说明备注 | 变长200位String | 非必填 | 备注(车牌号码) | T84/R16 |

退款排障联读 [错误码表](refund-errors.md)，保留原始resp_code与resp_desc，重复错误码不能唯一确定原因。

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
