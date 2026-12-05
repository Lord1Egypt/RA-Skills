# 账单终止接口(可选)

正文编号：6。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

路径：`/kac-institutepay-ser/api/bill/stop`。

Java/PHP方法：`stopBill`；Python使用对应snake_case方法（见语言接入）。传输证据：same-product-inference。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T68/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T68/R2 |
| request | bill_no | 账单编号 | 变长32位String | 必填 | 合同中的每期编号 | T68/R3 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T68/R6 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T68/R7 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T68/R8 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T68/R9 |
| response | bill_no | 账单编号 | 变长32位String | 必填 |  | T68/R10 |
| response | status | 账单状态<br>(当前状态) | 变长20位String | 必填 | WAIT_CHARGE-待核销；PORTION_CHARGE-部分核销；ALREADY_CHARGE-已核销；STOP-已终止 | T68/R11 |
| response | stop_time | 终止时间 | 定长14位String | 必填 | yyyyMMddHHmmss | T68/R12 |

## 正文说明

- 针对某一期的终止，阻止扣款。已经扣款成功不能关闭（出账才能关闭）（P67）

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
