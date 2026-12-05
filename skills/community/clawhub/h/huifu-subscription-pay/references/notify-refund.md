# 回调推送-退款结果通知

正文编号：14。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

推送类型：`InPreRefund`。

后台推送与custom_notify_url交易异步分开配置。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| push | msg_type | 消息类型 | 变长20位String | 必填 | InPreRefund | T116/R1 |
| push | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T116/R2 |
| push | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T116/R3 |
| push | req_seq_id | 订单编号 | 变长128位String | 必填 |  | T116/R4 |
| push | req_date | 订单编号日期 | 定长8位String | 必填 |  | T116/R5 |
| push | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T116/R6 |
| push | user_no | 用户编号 | 变长20位String | 必填 |  | T116/R7 |
| push | pc_id | 缴费类目 | 变长32位String | 非必填 |  | T116/R8 |
| push | pay_status | 支付标识 | 定长1位String | 必填 | S：支付成功 | T116/R9 |
| push | pay_amt | 退款金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T116/R10 |
| push | org_trans_type | 原交易交易类型 | 变长32位String | 非必填 | 3013：银行转账大额<br>WITHHOLD_PAY：代扣 D_MICROPAY：数币反扫   A_MICROPAY： 支付宝反扫   T_MICROPAY： 微信反扫  U_MICROPAY： 云闪付反扫  T_MINIAPP：微信小程序   T_JSAPI：微信公众号   A_JSAPI： 支付宝JS  A_NATIVE：支付宝正扫  U_NATIVE：银联正扫  U_JSAPI：银联JS  OTHER_PAY:其他 | T116/R11 |
| push | org_pay_method | 原交易支付方式 | 变长32位String | 非必填 | trans_type为OTHER_PAY有效 | T116/R12 |
| push | finish_time | 退款完成时间 | 定长14位String | 必填 | yyyyMMddHHmmss | T116/R13 |
| push | remark | 备注 | 变长256位String | 非必填 |  | T116/R14 |
| push | ics_refund_flag | 是否自动退款 | 定长1位String | 非必填 | 1:ics字段退款 | T116/R15 |
| push | org_hf_seq_id | 原支付全局流水号 | 变长256位String | 非必填 |  | T116/R16 |
| push | hf_seq_id | 退款全局流水号 | 变长256位String | 非必填 |  | T116/R17 |
| push | bill_infos | 多期账单明细列表 | List<object> | 必填 |  | T116/R18 |
| push | bill_infos[].multi_period_name | 多期账单名称 | 变长50位String | 非必填 |  | T116/R20 |
| push | bill_infos[].multi_period_no | 多期账单编号 | 变长128位String | 非必填 |  | T116/R21 |
| push | bill_infos[].multi_period_num | 多期账单期号 | 变长20位String | 非必填 |  | T116/R22 |
| push | bill_infos[].bill_no | 账单编号 | 变长128位String | 非必填 |  | T116/R23 |
| push | bill_infos[].bill_amt | 账单金额 | 变长14位String | 非必填 | 大于0，保留2位小数 | T116/R24 |

## 正文说明

- 功能：针对客户的支付进行退款的通知，只有成功的通知（P113）
- 响应的返回值：RECV_ORD_ID开头的字符串（P114）

退款排障联读 [错误码表](refund-errors.md)，保留原始resp_code与resp_desc，重复错误码不能唯一确定原因。

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
