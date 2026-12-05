# 账单查询接口

正文编号：4。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

路径：`/kac-institutepay-ser/api/bill/query2`。

Java/PHP方法：`queryBill`；Python使用对应snake_case方法（见语言接入）。传输证据：java。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 现行类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T57/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T57/R2 |
| request | bill_no | 账单编号 | 变长32位String | 必填 |  | T57/R3 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T57/R6 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T57/R7 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T57/R8 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T57/R9 |
| response | project_no | 项目编号 | 变长20位String | 必填 |  | T57/R10 |
| response | project_name | 项目名称 | 变长30位String | 必填 |  | T57/R11 |
| response | user_no | 用户编号 | 变长20位String | 非必填 |  | T57/R12 |
| response | user_name | 用户名称 | 变长30位String | 非必填 |  | T57/R13 |
| response | contact_name | 联系人名称 | 变长30位String | 非必填 |  | T57/R14 |
| response | contact_mobile | 联系人手机号 | 变长20位String | 非必填 |  | T57/R15 |
| response | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T57/R16 |
| response | remark | 账单说明 | 变长200位String | 非必填 |  | T57/R17 |
| response | bill_no | 账单编号 | 变长32位String | 必填 |  | T57/R18 |
| response | bill_name | 账单名称 | 变长30位String | 必填 |  | T57/R19 |
| response | bill_amt | 账单金额 | 变长14位String | 必填 |  | T57/R20 |
| response | charge_amt | 已核销金额 | 变长14位String | 必填 |  | T57/R21 |
| response | wait_charge_amt | 待核销金额 | string | 必填 | 读取本次验签通过的响应 data.wait_charge_amt，原样保留金额字符串。缺失或 null 表示金额未知。 | T57/R22 |
| response | status | 单期账单状态 | 变长20位String | 必填 | 状态WAIT_CHARGE-待核销； ALREADY_CHARGE-已扣款；STOP-已终止；REFUND-已退款 | T57/R23 |
| response | charge_user_no | 核销用户编号 | 变长20位String | 非必填 |  | T57/R24 |
| response | template_id | 账单模板编号 | 变长32位String | 非必填 | 模板账单才有值 | T57/R25 |
| response | hf_seq_id | 汇付全局支付流水号 | 变长128位String | 非必填 | 只要完成支付，或退款才有值 | T57/R26 |
| response | charge_begin_date | 核销开始时间 | 变长20位String | 非必填 |  | T57/R27 |
| response | charge_end_date | 核销结束时间 | 变长20位String | 非必填 |  | T57/R28 |

## 正文说明

- 用户查询单期账单是否已经完成扣款（P56）

## 生成代码时如何取待核销金额

向 `POST /kac-institutepay-ser/api/bill/query2` 传入单期 `bill_no`。`query2` 只选择请求路径。验签后，从本次业务响应的 `data.wait_charge_amt` 取值。生成代码时不要按接口名或账单状态赋固定金额，也不要把缺失值补成零。原 Word T57/R22 只记录金额格式。

例如，同一个接口可返回 `"7.35"` 或 `"0.00"`。只有响应明确给出零值才展示零；字段缺失或为 null 时保留未知。支付结果另按验签后的 `status` 判断。

Java Demo 的 `queryBill` 已验签并解包，返回的 Map 就是业务 data。PHP 的 `queryBill` 和 Python 的 `query_bill` 也返回这一层。

生成离线 Demo 时，按账单场景提供模拟响应。同一条 query2 路径下，默认 waiting 示例部分扣款，待核销金额为 `"8.00"`；paid 示例已全额扣款，返回 `"0.00"`；refunded 示例省略该字段。这些值只用于各自的样例，公共签验工具不能根据 URL 填金额。

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
