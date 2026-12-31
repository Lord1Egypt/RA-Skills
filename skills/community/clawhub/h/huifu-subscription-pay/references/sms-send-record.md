# 收款短信发送日志接收接口

正文编号：16。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

路径：`/kac-institutepay-ser/api/contract/sms/send/record`。

Java/PHP方法：`recordSms`；Python使用对应snake_case方法（见语言接入）。传输证据：same-product-inference。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | Y | req_date+req_seq_id全局唯一 | T173/R1 |
| request | req_date | 请求日期 | 定长8位String | Y | 请求格式：yyyyMMdd | T173/R2 |
| request | bill_no | 账单编号 | 变长128位String | Y |  | T173/R3 |
| request | send_time | 发送时间 | 变长14位String | Y | yyyyMMddHHMMSS | T173/R4 |
| request | user_mobile_rsa | 用户手机号 | 变长2048位String | Y | 需要密文传输，使用汇付RSA公钥加密(加密前64位，加密后最长2048位） | T173/R5 |
| request | sms_notification_type | 短信通知类型 | 变长1位String | Y | 1:首次扣费通知，2:扣费预通知 | T173/R6 |
| request | status | 发送状态 | 变长1位String | Y | S:成功 | T173/R7 |
| request | msg_body | 短信内容 | 变长1024位String | Y | 必要包含商户名称或简称，已经扣款金额 | T173/R8 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T173/R12 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T173/R13 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T173/R14 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T173/R15 |

## 正文说明

- 关键接口：每期billNo都需要推送短信日志，否则不会扣款（P169）
- 本接口只是接收短信日志，真实短信发送给消费者是需要商户发，汇付不会发短信给消费者（P170）
- 账单的扣款时间是在账单产生的时候就固定了，不是由本接口触发的。（P171）
- 短信内容：必要包含商户名称或简称，已经扣款金额（P172）

商户业务系统确认短信实际发送成功后，按当期账单上报，`status` 填 `S`。只校验接口表中的 8 个请求字段，不要求提供本地回执编号。每期扣款前发送提醒并按当期 bill_no 上送日志。上报成功只说明日志已受理。[短信与上报时序](faq.md)

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
