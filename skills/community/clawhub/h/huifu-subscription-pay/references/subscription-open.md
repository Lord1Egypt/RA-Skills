# 开通用户订阅接口

正文编号：1。来源：副本-订阅支付API(9.15)，2026-11-15上传版。

路径：`/kac-institutepay-ser/api/subscription/open`。

Java/PHP方法：`openSubscription`；Python使用对应snake_case方法（见语言接入）。传输证据：java。

代码任务联读 [协议](protocol-and-crypto.md)、[语言接入](language-support.md)；状态与条件联读 [差异](known-differences.md)、[状态及幂等](state-and-idempotency.md)。

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长32位String | 必填 | req_date+req_seq_id全局唯一 | T44/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T44/R2 |
| request | project_no | 项目编号 | 变长20位String | 必填 | 固定值（汇付提供，txt文件中有） | T44/R3 |
| request | auth_token | 授权token | 变长32位String | 非必填 | 同一个用户，第二次调用时请填入<br>有效期2小时 | T44/R4 |
| request | multi_period_name | 多期账单名称 | 变长50位String | 非必填 | 非必填，不填写使用模板名称 | T44/R5 |
| request | multi_period_no | 多期账单编号 | 变长128位String | 非必填 | 非必填，不填写自动生成必须唯一<br>合同编号 | T44/R6 |
| request | template_id | 账单模板编号 | 变长32位String | 必填 | 汇付提供，通过控台创建 | T44/R7 |
| request | bind_card_method | 绑卡方式 | 定长1位String | 非必填 | 1:卡号绑卡 2:一键绑卡 | T44/R8 |
| request | deduction_first_force | 绑卡即扣款 | 变长1位String | 非必填 | 传Y，绑卡成功即为第一期立刻出账并直接扣款。凌晨0到6点会扣款失败，风控拦截<br>只有这个字段为Y，立刻扣款才生效 | T44/R9 |
| request | bill_nos | 多期账单列表 | String | 非必填 | 非必填，不填写自动生成必须唯一<br>必须与模板的size保持一致<br>总长度不超过2000个字符;多个以分号隔开; | T44/R10 |
| request | card_name | 绑卡人姓名 | 变长32位String | 必填 |  | T44/R11 |
| request | cert_no_rsa | 绑卡人身份证 | 变长2048位String | 必填 | 需要密文传输，使用平台RSA公钥加密(加密前64位，加密后最长2048位） | T44/R12 |
| request | mobile_no_rsa | 绑卡人手机号 | 变长2048位String | 必填 | 需要密文传输，使用平台RSA公钥加密(加密前64位，加密后最长2048位） | T44/R13 |
| request | card_no_rsa | 绑卡人银行卡号 | 变长2048位String | 非必填 | 需要密文传输，使用平台RSA公钥加密(加密前64位，加密后最长2048位） 卡号绑卡必填 | T44/R14 |
| request | custom_notify_url | 异步通知地址 | 变长512位String | 非必填 | 交易异步通知地址，http或https开头，与回调推送的地址不相关，回调地址需要另外配置 | T44/R15 |
| request | page_ret_url | 绑卡页面跳转地址 | 变长256位String | 非必填 | 必须支持get方式 | T44/R16 |
| request | bank_id | 银行编号 | 变长8位String | 必填 | 参考一键绑卡支持银行列表<br>快捷代扣支持银行 | T44/R17 |
| request | dc_type | 卡类型 | 变长1位String | 非必填 | C = 信用卡，D = 借记卡，S = 准贷记<br>默认为D借记卡 | T44/R18 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T44/R21 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T44/R22 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T44/R23 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T44/R24 |
| response | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T44/R25 |
| response | user_no | 用户编号 | 变长20位String | 必填 |  | T44/R26 |
| response | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T44/R27 |
| response | agreement_url | 协议页面 | 变长256位String | 选填 | 设置协议页面的颜色，可到控台-绑卡授权页设置 | T44/R28 |
| response | auth_token | 授权token | 变长32位String | 必填 |  | T44/R29 |
| async | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T44/R31 |
| async | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T44/R32 |
| async | req_date | 请求日期 | 定长8位String | 必填 |  | T44/R33 |
| async | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T44/R34 |
| async | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T44/R35 |
| async | user_no | 用户编号 | 变长20位String | 必填 |  | T44/R36 |
| async | trans_status | 绑卡状态 | 变长1位String | 选填 | S：绑卡成功 F失败 P：处理中 | T44/R37 |
| async | multi_period_info_details | 多期账单明细列表 | List<MultiPeriodInfoDetailDTO> | 必填 |  | T44/R38 |
| async | multi_period_info_details[].bill_no | 账单编号 | 变长128位String | 必填 | 必须唯一 | T44/R40 |
| async | multi_period_info_details[].bill_amt | 账单金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T44/R41 |
| async | multi_period_info_details[].bill_release_date | 出账日 | 定长8位String | 必填 | yyyyMMdd | T44/R42 |
| async | multi_period_info_details[].payment_due_date | 扣款日 | 定长8位String | 必填 | yyyyMMdd | T44/R43 |
| async | multi_period_info_details[].bill_end_date | 扣款截止日期 | 定长8位String | 必填 | yyyyMMdd<br>针对个人的扣款 | T44/R44 |
| async | multi_period_info_details[].bill_remark | 账单说明 | 变长200位String | 非必填 | 备注 | T44/R45 |

## 正文说明

- 开通订阅支付相当于为消费者创建的一个合同，合同中分为多期账单，每期按照账单模板(控台创建)设置出账时间，扣款开始时间，扣款次数等（P42）

## 使用边界

请求参数按本文档严格校验。同步响应、推送与交易异步字段表仅作资料参考，不作为接收校验条件。同步响应验签后返回解析后的完整data，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。响应码成功不替代业务状态。通知入账仍检查身份关联、金额与幂等，详见状态参考；交易异步传输待确认。退款和停止订阅是不同操作。
