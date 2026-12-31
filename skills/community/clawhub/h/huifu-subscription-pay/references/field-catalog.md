# 订阅支付完整字段目录

由锁定 Word 表格和已确认的接口修订生成。所有路径相对业务data/resp_data；[]表示数组元素。空白必填栏为未知。公共信封见protocol-and-crypto。

## 目录

- [1 开通用户订阅接口](#subscription-open)
- [2 用户订阅查询接口](#subscription-query)
- [3 多期账单查询接口](#multiperiod-query)
- [4 账单查询接口](#bill-query)
- [5 关闭订阅接口(解约\取消订阅)](#subscription-stop)
- [6 账单终止接口(可选)](#bill-stop)
- [9 退款接口](#refund)
- [10 退款查询接口](#refund-query)
- [11 回调推送-绑卡成功结果通知](#notify-bind-card)
- [12 回调推送-自动代扣通知](#notify-deduction)
- [13 回调推送-账单出账通知 (可选)](#notify-bill-release)
- [14 回调推送-退款结果通知](#notify-refund)
- [16 收款短信发送日志接收接口](#sms-send-record)
- [18 ICS自动退款异步推送消息](#notify-ics-refund)

## 公共信封

| 方向 | 参数 | 中文名 | 定义 | 长度 | 必填 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | sys_id | 系统号 | String | 32 | Y | T15/R1 |
| request | product_id | 产品号 | String | 32 | N | T15/R2 |
| request | sign | 加签结果 | String | 512 | Y | T15/R3 |
| request | data | 请求数据 | JSON |  | Y | T15/R4 |
| response | sign | 加签结果 | String | 512 | Y | T18/R1 |
| response | data | 请求数据 | JSON |  | Y | T18/R2 |

<a id="subscription-open"></a>
## 1 开通用户订阅接口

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

2026-12-24 开通请求已移除原表 T44/R9。仅使用上表现行请求字段。绑卡成功后按账单计划处理，扣款结果以验签后的代扣通知或账单查询为准。

## 使用边界

<a id="subscription-query"></a>
## 2 用户订阅查询接口

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T47/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T47/R2 |
| request | org_req_seq_id | 原请求流水号 | 变长128位String | 必填 |  | T47/R3 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T47/R6 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T47/R7 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T47/R8 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T47/R9 |
| response | project_no | 项目编号 | 变长20位String | 必填 | 固定值 | T47/R10 |
| response | user_no | 用户编号 | 变长20位String | 必填 |  | T47/R11 |
| response | multi_period_name | 多期账单名称 | 变长50位String | 必填 |  | T47/R12 |
| response | multi_period_no | 多期账单编号 | 变长128位String | 必填 |  | T47/R13 |
| response | multi_period_status | 多期账单状态 | 变长20位String | 必填 | 多期账单状态（PROCESS-进行中；STOP-已终止；FINISH-已完成） | T47/R14 |
| response | multi_period_total_amt | 多期账单总金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T47/R15 |
| response | size | 多期账单明细条数 | 定长8位String | 必填 |  | T47/R16 |
| response | remark | 多期账单说明 | 变长200位String | 非必填 | 备注 | T47/R17 |
| response | bind_status | 扣款账户绑卡状态 | 定长1位String | 非必填 | S：成功； 为空未绑卡 | T47/R18 |
| response | bind_card_mask | 扣款账户的掩码 | 变长256位String | 非必填 | 为空未绑卡 | T47/R19 |
| response | alias_labels | 协议页面自定义labels | 变长256位String | 未知 | A1:商户名称、A2:期数、A3总金额 | T47/R20 |
| response | bank_name | 银行名称 | 变长256位String | 非必填 |  | T47/R21 |
| response | multi_period_info_details | 多期账单明细列表 | List<MultiPeriodInfoDetailDTO> | 必填 |  | T47/R22 |
| response | multi_period_info_details[].bill_no | 账单编号 | 变长128位String | 非必填 | 必须唯一 | T47/R24 |
| response | multi_period_info_details[].bill_status | 账单状态 | 变长20位String | 非必填 | 账单状态<br>（WAIT_RELEASE-待发布；WAIT_CHARGE-待核销；ALREADY_CHARGE-已核销；REFUND-已退款；STOP-已终止） | T47/R25 |
| response | multi_period_info_details[].bill_amt | 账单金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T47/R26 |
| response | multi_period_info_details[].bill_release_date | 出账日 | 定长8位String | 必填 | yyyyMMdd | T47/R27 |
| response | multi_period_info_details[].payment_due_date | 扣款日 | 定长8位String | 必填 | yyyyMMdd | T47/R28 |
| response | multi_period_info_details[].bill_end_date | 扣款截止日期 | 定长8位String | 必填 | yyyyMMdd<br>针对个人的扣款 | T47/R29 |
| response | multi_period_info_details[].bill_remark | 账单说明 | 变长200位String | 非必填 | 备注 | T47/R30 |

## 使用边界

<a id="multiperiod-query"></a>
## 3 多期账单查询接口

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

<a id="bill-query"></a>
## 4 账单查询接口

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

<a id="subscription-stop"></a>
## 5 关闭订阅接口(解约\取消订阅)

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 | req_date+req_seq_id全局唯一 | T63/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T63/R2 |
| request | multi_period_no | 多期账单编号 | 变长128位String | 必填 | 合同编号 | T63/R3 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 | T63/R6 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T63/R7 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T63/R8 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T63/R9 |
| response | multi_period_no | 多期账单编号 | 变长128位String | 必填 | 合同编号 | T63/R10 |

## 使用边界

<a id="bill-stop"></a>
## 6 账单终止接口(可选)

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

<a id="refund"></a>
## 9 退款接口

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| request | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T80/R1 |
| request | req_date | 请求日期 | 定长8位String | 必填 | 请求格式：yyyyMMdd | T80/R2 |
| request | bill_no | 账单编号 | 变长128位String | 必填 | 合同中的每期编号 | T80/R3 |
| request | refund_amt | 退款金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T80/R4 |
| request | remark | 说明备注 | 变长200位String | 非必填 |  | T80/R5 |
| request | custom_notify_url | 异步通知地址 | 变长512位String | 非必填 | 交易异步通知地址，http或https开头，异步回调报文格式见异步返回参数示例值：https://callback.service.com/xx | T80/R6 |
| response | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功 （支付结果以trans_stat为准） | T80/R9 |
| response | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T80/R10 |
| response | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T80/R11 |
| response | project_no | 项目编号 | 变长20位String | 必填 |  | T80/R12 |
| response | pc_id | 缴费类目 | 变长32位String | 非必填 |  | T80/R13 |
| response | req_date | 请求日期 | 定长8位String | 必填 |  | T80/R14 |
| response | refund_amt | 退款金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T80/R15 |
| response | trans_stat | 交易状态 | 变长30位String | 必填 | S：成功、P：处理中 F：失败，交易状态以此字段为准。示例值：S<br>支付是否成功，仅参考这个字段 | T80/R16 |
| response | custom_notify_url | 异步通知地址 | 变长512位String | 非必填 |  | T80/R17 |
| response | remark | 说明备注 | 变长200位String | 非必填 |  | T80/R18 |
| response | user_no | 用户编号 | 变长20位String | 非必填 |  | T80/R19 |
| async | resp_code | 业务响应码 | 定长8位String | 必填 | 00000000成功<br>00000100 处理中 | T80/R21 |
| async | resp_desc | 业务响应信息 | 变长512位String | 选填 | 返回描述 | T80/R22 |
| async | req_date | 请求日期 | 定长8位String | 必填 |  | T80/R23 |
| async | req_seq_id | 请求流水号 | 变长128位String | 必填 |  | T80/R24 |
| async | project_no | 项目编号 | 变长20位String | 必填 |  | T80/R25 |
| async | bill_no | 账单编号 | 变长32位String | 非必填 |  | T80/R26 |
| async | org_req_seq_id | 原支付请求流水号 | 变长128位String | 非必填 |  | T80/R27 |
| async | org_req_date | 原请求日期 | 定长8位String | 非必填 |  | T80/R28 |
| async | refund_amt | 退款金额 | 变长14位String | 必填 | 大于0，保留2位小数 | T80/R29 |
| async | trans_stat | 交易状态 | 变长30位String | 必填 | S：成功、F：失败，交易状态以此字段为准。示例值：S<br>支付是否成功，仅参考这个字段 | T80/R30 |
| async | remark | 说明备注 | 变长200位String | 非必填 | 备注 | T80/R31 |
| async | user_no | 用户编号 | 变长20位String | 非必填 |  | T80/R32 |

退款排障联读 [错误码表](refund-errors.md)，保留原始resp_code与resp_desc，重复错误码不能唯一确定原因。

## 使用边界

<a id="refund-query"></a>
## 10 退款查询接口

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

<a id="notify-bind-card"></a>
## 11 回调推送-绑卡成功结果通知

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

<a id="notify-deduction"></a>
## 12 回调推送-自动代扣通知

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

<a id="notify-bill-release"></a>
## 13 回调推送-账单出账通知 (可选)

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

<a id="notify-refund"></a>
## 14 回调推送-退款结果通知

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

<a id="sms-send-record"></a>
## 16 收款短信发送日志接收接口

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

<a id="notify-ics-refund"></a>
## 18 ICS自动退款异步推送消息

## 字段

| 方向 | 路径 | 中文名 | 原类型/长度 | 必填原文 | 说明 | 来源 |
| --- | --- | --- | --- | --- | --- | --- |
| push | msg_type | 消息类型 | 变长20位 | 必填 | IcsAutoRefund | T183/R1 |
| push | resp_code | 业务响应码 | 定长8位 | 必填 | 00000000 | T183/R2 |
| push | resp_desc | 业务响应信息 | 变长512位 | 选填 | 返回描述 | T183/R3 |
| push | req_seq_id | 退款流水号 | 变长128位 | 必填 |  | T183/R4 |
| push | req_date | 退款日期 | 定长8位 | 必填 |  | T183/R5 |
| push | hf_req_id | 退款全局流水号 | 变长128位 | 必填 |  | T183/R6 |
| push | org_hf_req_id | 原支付全局流水号 | 变长128位 | 必填 |  | T183/R7 |
| push | org_req_seq_id | 原支付请求流水号 | 变长128位 | 非必填 |  | T183/R8 |
| push | ticket_id | 投诉单编号 | 变长32位 | 必填 |  | T183/R9 |
| push | trans_stat | 退款状态 | 定长1位 | 必填 | S：成功 F：失败 | T183/R10 |
| push | ord_amt | 退款金额 | 变长14位 | 必填 | 保留2位小数 | T183/R11 |
| push | ticket_create_time | 投诉单创建时间 | 变长14位 | 非必填 | yyyyMMddHHmmss | T183/R12 |
| push | mobile_no_mask | 客户手机号 | 定长11位 | 非必填 |  | T183/R13 |
| push | card_no_mask | 客户银行号 | 变长20位 | 非必填 |  | T183/R14 |
| push | user_name | 投诉人名称 | 变长128位 | 非必填 |  | T183/R15 |
| push | huifu_id | 汇付商户号 | 变长19位 | 非必填 |  | T183/R16 |
| push | product_id | 产品号 | 变长19位 | 非必填 |  | T183/R17 |
| push | remark | 备注 | 变长64位 | 必填 | 失败原因 | T183/R18 |
| push | mer_name | 商户名称 | 变长64位 | 非必填 |  | T183/R19 |

## 正文说明

- 功能：需要事先接入的ICS自动退款，才会发通知。这个是第14个接口退款通知接口的消息包含 ICS字段退款消息推送（P181）
- 响应的返回值：RECV_ORD_ID开头的字符串（P182）

退款排障联读 [错误码表](refund-errors.md)，保留原始resp_code与resp_desc，重复错误码不能唯一确定原因。

## 使用边界
