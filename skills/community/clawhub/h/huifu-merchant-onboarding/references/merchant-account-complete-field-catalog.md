# 商户渠道与子账户配置完整字段目录

来源日期：2026-12-24。共6个接口、265条完整字段路径。基础目录及其历史锁独立保留。

## 目录

- 使用规则
- 覆盖摘要
- 微信支付宝入驻信息修改
- 商户AT商户号查询
- 抖音商户配置
- 抖音商户配置查询
- 子账户开通配置
- 修改子账户配置

## 使用规则

字段身份为接口＋方向＋完整路径，不能按叶字段名去重。类型、长度和Y/N/C为空时保留未知；C按条件必填。String(JSON)逐层编码/解码，数组标记不是wire字段名。官网表与示例冲突须联读原子参考；本目录不将示例修成合同。

AT 与抖音四接口采集于 2026-12-24。子账户两接口沿用 2026-11-09 快照。渠道配置的条件、列表编码冲突及未公布的通知协议见对应原子页。示例中的密钥和标识已脱敏。

## 覆盖摘要

| 接口 | 字段路径 | 根表 | 嵌套表 |
| --- | --- | --- | --- |
| 微信支付宝入驻信息修改 | 63 | 5 | 2 |
| 商户AT商户号查询 | 22 | 4 | 1 |
| 抖音商户配置 | 31 | 6 | 1 |
| 抖音商户配置查询 | 19 | 4 | 2 |
| 子账户开通配置 | 66 | 4 | 4 |
| 修改子账户配置 | 64 | 4 | 4 |

## 微信支付宝入驻信息修改

- 官方来源：<https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_atmodify.md>
- SHA-256：`e7dff8dbfdb07011514de12c1f265f1c1992a159cdab94f322599ce1ee44d3b1`

### 请求信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.sys_id` | `request.sys_id` | `—（直接 JSON 路径）` | 系统号 | `String` | `32` | `Y` | 已确认 | 渠道商/商户的huifu_id ；（1）当主体为渠道商时，此字段填写渠道商huifu_id；（2）当主体为直连商户时，此字段填写商户huifu_id |
| `request.product_id` | `request.product_id` | `—（直接 JSON 路径）` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：MCS |
| `request.sign` | `request.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `request.data` | `request.data` | `—（直接 JSON 路径）` | 数据 | `Json` | `—` | `Y` | N/A：结构字段长度 | 业务请求参数，具体值参考API文档 |

### 同步响应信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.sign` | `response.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `response.data` | `response.data` | `—（直接 JSON 路径）` | 响应内容体 | `Json` | `—` | `N` | N/A：结构字段长度 | 业务返回参数 |

### 请求 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.data.req_seq_id` | `request.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |
| `request.data.req_date` | `request.data.req_date` | `—（直接 JSON 路径）` | 请求日期 | `String` | `8` | `Y` | 已确认 | 格式：yyyyMMdd；示例值：20220903 |
| `request.data.busi_async_return_url` | `request.data.busi_async_return_url` | `—（直接 JSON 路径）` | 业务开通结果异步消息接收地址 | `String` | `128` | `N` | 已确认 | 示例值：http://service.example.com/to/path。为空不推送消息。 |
| `request.data.at_reg_list[]` | `request.data.at_reg_list` | `—（String(JSON Array) 容器）` | AT信息修改列表 | `String` | `—` | `Y` | [需要官方确认] 表与示例编码不一致 | 单次最多10条，jsonArray格式 |
| `request.data.at_reg_list[].huifu_id` | `request.data.at_reg_list` | `$[].huifu_id` | 商户汇付ID | `String` | `18` | `Y` | 已确认 | 支付宝、微信入驻成功才支持修改。示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].product_id` | `request.data.at_reg_list` | `$[].product_id` | 产品号 | `String` | `32` | `Y` | 已确认 | 示例值：MCS |
| `request.data.at_reg_list[].fee_type` | `request.data.at_reg_list` | `$[].fee_type` | 业务开通类型 | `String` | `2` | `Y` | 已确认 | 参见《[微信业务开通类型](http://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e5%be%ae%e4%bf%a1%e4%b8%9a%e5%8a%a1%e5%bc%80%e9%80%9a%e7%b1%bb%e5%9e%8b)（官网原始地址为非 HTTPS，不得静默改写）》说明。示例值：01 |
| `request.data.at_reg_list[].pay_way` | `request.data.at_reg_list` | `$[].pay_way` | 支付通道 | `String` | `1` | `Y` | 已确认 | A：支付宝，W：微信；示例值：A |
| `request.data.at_reg_list[].pay_channel_id` | `request.data.at_reg_list` | `$[].pay_channel_id` | 子渠道号 | `String` | `32` | `N` | 已确认 | 银行渠道号。传值时对指定记录进行配置，不传值时默认配置当前使用的AT入驻记录；示例值：JP00001 |
| `request.data.at_reg_list[].short_name` | `request.data.at_reg_list` | `$[].short_name` | 经营简称 | `String` | `64` | `N` | 已确认 | 新简称；支付宝微信均支持修改；示例值：盈盈超市 |
| `request.data.at_reg_list[].service_phone` | `request.data.at_reg_list` | `$[].service_phone` | 客服电话 | `String` | `32` | `N` | 已确认 | 新客户电话。支付宝微信均支持修改；示例值：95588 |
| `request.data.at_reg_list[].mer_name` | `request.data.at_reg_list` | `$[].mer_name` | 商户名称 | `String` | `128` | `N` | 已确认 | 该名称是公司主体全称，微信绑定公众号时会对主体一致性校验；示例值：上海汇付支付有限公司 |
| `request.data.at_reg_list[].business_license_type` | `request.data.at_reg_list` | `$[].business_license_type` | 营业执照类型 | `String` | `32` | `N` | 已确认 | NATIONAL_LEGAL:营业执照,；NATIONAL_LEGAL_MERGE:营业执照(多证合一),；INST_RGST_CTF:事业单位法人证书；IDENTITY_CARD:个人身份证；支付宝微信均支持修改，与license_code需同时出现；示例值：NATIONAL_LEGAL_MERGE |
| `request.data.at_reg_list[].license_code` | `request.data.at_reg_list` | `$[].license_code` | 商户营业执照号 | `String` | `32` | `N` | [需要官方确认] business_license 未列入表内 | 商户证件编号（企业或者个体工商户提供营业执照，事业单位提供事证号，小微商户提供身份证号）；注：支付宝微信均支持修改，若修改支付宝信息business_license 与 legal_cert_no 两字段至少上送一个。；示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].legal_cert_no` | `request.data.at_reg_list` | `$[].legal_cert_no` | 法人身份证号 | `String` | `32` | `N` | [需要官方确认] business_license 未列入表内 | 注：支付宝支持修改，business_license 与legal_cert_no两字段至少上送一个。；示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].cls_id` | `request.data.at_reg_list` | `$[].cls_id` | 行业分类 | `String` | `10` | `N` | 已确认 | 参见[行业分类MCC说明](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_zfbmcc)，支付宝支持修改；示例值：5411 |
| `request.data.at_reg_list[].service_codes[]` | `request.data.at_reg_list` | `$[].service_codes（String(JSON Array) 容器）` | 申请服务 | `String` | `100` | `N` | 已确认 | jsonArray格式。微信支持修改；微信枚举值(JSAPI:JSAPI支付,APPLET:小程序支付,MICROPAY:付款码支付, APP:app支付,MWEB:H5支付,PAP:委托代扣支付,AUTH:授权平台代扣支付)； 示例值：[\"JSAPI\",\"APPLET\",\"MICROPAY\"]。默认值为:[\"JSAPI\",\"APPLET\",\"MICROPAY\"] |
| `request.data.at_reg_list[].settle_card_no` | `request.data.at_reg_list` | `$[].settle_card_no` | 结算卡 | `String` | `32` | `N` | 已确认 | 银行卡号，支付宝微信均支持修改。；示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].settle_card_name` | `request.data.at_reg_list` | `$[].settle_card_name` | 结算卡户名 | `String` | `256` | `N` | 已确认 | 银行卡持卡人姓名，支付宝微信均支持修改。；示例值：上海汇付支付有限公司 |
| `request.data.at_reg_list[].mer_card_bank_branch_name` | `request.data.at_reg_list` | `$[].mer_card_bank_branch_name` | 商户结算卡开卡行支行名称 | `String` | `512` | `N` | 已确认 | 银行开户行，填写支行名称，支付宝微信均支持修改。；示例值：中国工商银行上海市中山北路支行 |
| `request.data.at_reg_list[].alipay_account` | `request.data.at_reg_list` | `$[].alipay_account` | 支付宝登录账号 | `String` | `128` | `N` | 已确认 | 受理商户的支付宝账号（用于关联商户生活号、原服务窗，打通口碑营销活动），支付宝支持修改；示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].contact_type` | `request.data.at_reg_list` | `$[].contact_type` | 联系人类型 | `String` | `10` | `N` | [需要官方确认] 长度与示例冲突 | 微信的枚举值：01-法人,02-实际控制人,03-代理人,00-其他；支付宝的枚举值：LEGAL_PERSON-法人，CONTROLLER-实际控制人，AGENT-代理人，OTHER-其他；示例值：LEGAL_PERSON |
| `request.data.at_reg_list[].contact_name` | `request.data.at_reg_list` | `$[].contact_name` | 联系人姓名 | `String` | `64` | `N` | 已确认 | 支付宝支持修改；示例值：张三 |
| `request.data.at_reg_list[].contact_mobile` | `request.data.at_reg_list` | `$[].contact_mobile` | 联系人手机号 | `String` | `32` | `N` | 已确认 | 支付宝支持修改；示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].contact_email` | `request.data.at_reg_list` | `$[].contact_email` | 联系人邮箱 | `String` | `128` | `N` | 已确认 | 支付宝支持修改；示例值：[官网示例已脱敏] |
| `request.data.at_reg_list[].mer_addr` | `request.data.at_reg_list` | `$[].mer_addr` | 商户地址 | `String` | `240` | `N` | 已确认 | 如需修改地址请一并上送省份编码、城市编码、区县编码；示例值：上海 宜山路700号普天信息产业园2期C5栋 |
| `request.data.at_reg_list[].province_code` | `request.data.at_reg_list` | `$[].province_code` | 省份编码 | `String` | `16` | `N` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm) ；示例值：310000，支付宝微信均支持修改 |
| `request.data.at_reg_list[].city_code` | `request.data.at_reg_list` | `$[].city_code` | 城市编码 | `String` | `16` | `N` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm) ；示例值：310000，支付宝微信均支持修改 |
| `request.data.at_reg_list[].district_code` | `request.data.at_reg_list` | `$[].district_code` | 区县编码 | `String` | `16` | `N` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm) ；示例值：310000，支付宝微信均支持修改 |
| `request.data.at_reg_list[].indirect_level` | `request.data.at_reg_list` | `$[].indirect_level` | 拟申请的间联商户等级 | `String` | `32` | `N` | 已确认 | INDIRECT_LEVEL_M1:M1等级;；INDIRECT_LEVEL_M2:M2等级;；INDIRECT_LEVEL_M3:M3等级;；INDIRECT_LEVEL_M4:M4等级;；不填默认为:INDIRECT_LEVEL_M4；支付宝支持修改，参见[支付宝说明](https://doc.open.alipay.com/docs/doc.htm?docType=1&articleId=106509)；示例值：INDIRECT_LEVEL_M4 |
| `request.data.ali_mer_logo` | `request.data.ali_mer_logo` | `—（直接 JSON 路径）` | 支付成功页商户LOGO图片 | `String` | `36` | `N` | 已确认 | 仅支付宝支持修改，展示在用户支付成功页商户LOGO处。仅支持汇付自有渠道的商户，不区分feetype。文件类型：F524。；示例值：[官网示例已脱敏] |

### 同步响应 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.data.resp_code` | `response.data.resp_code` | `—（直接 JSON 路径）` | 返回码 | `String` | `8` | `Y` | 已确认 | [业务返回码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm#商户进件返回码) |
| `response.data.resp_desc` | `response.data.resp_desc` | `—（直接 JSON 路径）` | 返回描述 | `String` | `512` | `Y` | 已确认 | [业务返回描述](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm#商户进件返回码) |
| `response.data.at_reg_resp_list[]` | `response.data.at_reg_resp_list` | `—（String(JSON Array) 容器）` | AT信息修改列表 | `String` | `—` | `—` | [需要官方确认]：长度/必填 | jsonArray格式 |
| `response.data.at_reg_resp_list[].huifu_id` | `response.data.at_reg_resp_list` | `$[].huifu_id` | 商户汇付Id | `String` | `18` | `Y` | 已确认 | 汇付分配的商户号；示例值：[官网示例已脱敏] |
| `response.data.at_reg_resp_list[].product_id` | `response.data.at_reg_resp_list` | `$[].product_id` | 产品号 | `String` | `32` | `Y` | 已确认 | 固定值产品编号；示例值：YYZY |
| `response.data.at_reg_resp_list[].fee_type` | `response.data.at_reg_resp_list` | `$[].fee_type` | 业务开通类型 | `String` | `2` | `Y` | 已确认 | 参见《[微信业务开通类型](http://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e5%be%ae%e4%bf%a1%e4%b8%9a%e5%8a%a1%e5%bc%80%e9%80%9a%e7%b1%bb%e5%9e%8b)（官网原始地址为非 HTTPS，不得静默改写）》说明。示例值：01 |
| `response.data.at_reg_resp_list[].pay_channel_id` | `response.data.at_reg_resp_list` | `$[].pay_channel_id` | 子渠道号 | `String` | `32` | `N` | 已确认 | 示例值：JP00001 |
| `response.data.at_reg_resp_list[].short_name` | `response.data.at_reg_resp_list` | `$[].short_name` | 经营简称 | `String` | `64` | `N` | 已确认 | 新的经营简称。示例值：丽丽超市 |
| `response.data.at_reg_resp_list[].service_phone` | `response.data.at_reg_resp_list` | `$[].service_phone` | 客服电话 | `String` | `32` | `N` | 已确认 | 新的客户电话。示例值：95688 |
| `response.data.at_reg_resp_list[].pay_way` | `response.data.at_reg_resp_list` | `$[].pay_way` | 支付通道 | `String` | `1` | `Y` | 已确认 | A：支付宝，W：微信；示例值：A |
| `response.data.at_reg_resp_list[].status` | `response.data.at_reg_resp_list` | `$[].status` | 状态 | `String` | `1` | `Y` | 已确认 | S：成功，F：失败；示例值：S |
| `response.data.at_reg_resp_list[].status_desc` | `response.data.at_reg_resp_list` | `$[].status_desc` | 描述 | `String` | `512` | `N` | 已确认 | 状态描述；示例值：成功 |
| `response.data.mer_logo_status` | `response.data.mer_logo_status` | `—（直接 JSON 路径）` | 修改支付宝LOGO状态 | `String` | `1` | `N` | 已确认 | S：成功，F：失败；此状态与其余状态独立。示例值：S |
| `response.data.mer_logo_status_desc` | `response.data.mer_logo_status_desc` | `—（直接 JSON 路径）` | 修改支付宝LOGO状态描述 | `String` | `512` | `N` | 已确认 | 示例值：成功 |

### 业务异步 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `async.data.req_seq_id` | `async.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |
| `async.data.req_date` | `async.data.req_date` | `—（直接 JSON 路径）` | 请求日期 | `String` | `8` | `Y` | 已确认 | 格式：YYYYMMDD；示例值：20220912 |
| `async.data.at_reg_resp_list[]` | `async.data.at_reg_resp_list` | `—（String(JSON Array) 容器）` | AT信息修改列表 | `String` | `—` | `—` | [需要官方确认]：长度/必填 | jsonArray格式 |
| `async.data.at_reg_resp_list[].huifu_id` | `async.data.at_reg_resp_list` | `$[].huifu_id` | 商户汇付Id | `String` | `18` | `Y` | 已确认 | 汇付分配的商户号；示例值：[官网示例已脱敏] |
| `async.data.at_reg_resp_list[].product_id` | `async.data.at_reg_resp_list` | `$[].product_id` | 产品号 | `String` | `32` | `Y` | 已确认 | 固定值产品编号；示例值：YYZY |
| `async.data.at_reg_resp_list[].fee_type` | `async.data.at_reg_resp_list` | `$[].fee_type` | 业务开通类型 | `String` | `2` | `Y` | 已确认 | 参见《[微信业务开通类型](http://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e5%be%ae%e4%bf%a1%e4%b8%9a%e5%8a%a1%e5%bc%80%e9%80%9a%e7%b1%bb%e5%9e%8b)（官网原始地址为非 HTTPS，不得静默改写）》说明。示例值：01 |
| `async.data.at_reg_resp_list[].pay_channel_id` | `async.data.at_reg_resp_list` | `$[].pay_channel_id` | 子渠道号 | `String` | `32` | `N` | 已确认 | 示例值：JP00001 |
| `async.data.at_reg_resp_list[].short_name` | `async.data.at_reg_resp_list` | `$[].short_name` | 经营简称 | `String` | `64` | `N` | 已确认 | 新的经营简称。示例值：丽丽超市 |
| `async.data.at_reg_resp_list[].service_phone` | `async.data.at_reg_resp_list` | `$[].service_phone` | 客服电话 | `String` | `32` | `N` | 已确认 | 新的客户电话。示例值：95688 |
| `async.data.at_reg_resp_list[].pay_way` | `async.data.at_reg_resp_list` | `$[].pay_way` | 支付通道 | `String` | `1` | `Y` | 已确认 | A：支付宝，W：微信；示例值：A |
| `async.data.at_reg_resp_list[].status` | `async.data.at_reg_resp_list` | `$[].status` | 状态 | `String` | `1` | `Y` | 已确认 | S：成功，F：失败；示例值：S |
| `async.data.at_reg_resp_list[].status_desc` | `async.data.at_reg_resp_list` | `$[].status_desc` | 描述 | `String` | `512` | `N` | 已确认 | 状态描述；示例值：成功 |


## 商户AT商户号查询

- 官方来源：<https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_atshhcx.md>
- SHA-256：`e8be6341757c1d98ea0501bd6cca1483bc56fa0026a08983bd9c533be5b87e83`

### 请求信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.sys_id` | `request.sys_id` | `—（直接 JSON 路径）` | 系统号 | `String` | `32` | `Y` | 已确认 | 渠道商/商户的huifu_id ；（1）当主体为渠道商时，此字段填写渠道商huifu_id；（2）当主体为直连商户时，此字段填写商户huifu_id |
| `request.product_id` | `request.product_id` | `—（直接 JSON 路径）` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：MCS |
| `request.sign` | `request.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `request.data` | `request.data` | `—（直接 JSON 路径）` | 数据 | `Json` | `—` | `Y` | N/A：结构字段长度 | 业务请求参数，具体值参考API文档 |

### 同步响应信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.sign` | `response.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `response.data` | `response.data` | `—（直接 JSON 路径）` | 响应内容体 | `Json` | `—` | `N` | N/A：结构字段长度 | 业务返回参数 |

### 请求 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.data.huifu_id` | `request.data.huifu_id` | `—（直接 JSON 路径）` | 汇付ID | `String` | `18` | `Y` | 已确认 | 斗拱分配的商户号；示例值：[官网示例已脱敏] |
| `request.data.req_date` | `request.data.req_date` | `—（直接 JSON 路径）` | 请求日期 | `String` | `8` | `Y` | 已确认 | 格式：yyyyMMdd；示例值：20220903 |
| `request.data.req_seq_id` | `request.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |
| `request.data.pay_way` | `request.data.pay_way` | `—（直接 JSON 路径）` | 入驻通道类型 | `String` | `1` | `Y` | 已确认 | A：支付宝，W：微信；示例值：A |
| `request.data.fee_type` | `request.data.fee_type` | `—（直接 JSON 路径）` | 费率类型 | `String` | `2` | `Y` | 已确认 | 参见《[微信业务开通类型](http://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e5%be%ae%e4%bf%a1%e4%b8%9a%e5%8a%a1%e5%bc%80%e9%80%9a%e7%b1%bb%e5%9e%8b)（官网原始地址为非 HTTPS，不得静默改写）》说明。示例值：01 |

### 同步响应 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.data.resp_code` | `response.data.resp_code` | `—（直接 JSON 路径）` | 业务响应码 | `String` | `8` | `Y` | 已确认 | [业务返回码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm#商户进件返回码) |
| `response.data.resp_desc` | `response.data.resp_desc` | `—（直接 JSON 路径）` | 业务响应信息 | `String` | `512` | `Y` | 已确认 | [业务返回描述](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm#商户进件返回码) |
| `response.data.mer_reg_info_list[]` | `response.data.mer_reg_info_list` | `$[]（示例为 JSON 字符串，验签后按实际类型读取）` | 子商户号信息 | `—` | `String` | `N` | [需要官方确认] 类型与长度错列 | jsonArray字符串 |
| `response.data.mer_reg_info_list[].huifu_id` | `response.data.mer_reg_info_list` | `$[].huifu_id（示例为 JSON 字符串，验签后按实际类型读取）` | 汇付ID | `String` | `18` | `Y` | 已确认 | 汇付分配的商户号；示例值：[官网示例已脱敏] |
| `response.data.mer_reg_info_list[].pay_way` | `response.data.mer_reg_info_list` | `$[].pay_way（示例为 JSON 字符串，验签后按实际类型读取）` | 入驻通道类型 | `String` | `1` | `N` | 已确认 | A：支付宝，W：微信 U：云闪付；示例值：A |
| `response.data.mer_reg_info_list[].fee_type` | `response.data.mer_reg_info_list` | `$[].fee_type（示例为 JSON 字符串，验签后按实际类型读取）` | 费率类型 | `String` | `—` | `N` | [需要官方确认]：长度 | 参见《[微信业务开通类型](http://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e5%be%ae%e4%bf%a1%e4%b8%9a%e5%8a%a1%e5%bc%80%e9%80%9a%e7%b1%bb%e5%9e%8b)（官网原始地址为非 HTTPS，不得静默改写）》说明。示例值：01 |
| `response.data.mer_reg_info_list[].sub_mer_id` | `response.data.mer_reg_info_list` | `$[].sub_mer_id（示例为 JSON 字符串，验签后按实际类型读取）` | 二级商户号 | `String` | `32` | `Y` | 已确认 | 入驻时返回的二级商户号，示例值:[官网示例已脱敏] |
| `response.data.mer_reg_info_list[].sub_mer_name` | `response.data.mer_reg_info_list` | `$[].sub_mer_name（示例为 JSON 字符串，验签后按实际类型读取）` | 二级商户名称 | `String` | `60` | `Y` | 已确认 | 入驻时填写的二级商户名，示例值:快速科技 |
| `response.data.mer_reg_info_list[].bank_channel_no` | `response.data.mer_reg_info_list` | `$[].bank_channel_no（示例为 JSON 字符串，验签后按实际类型读取）` | 真实渠道号 | `String` | `64` | `N` | 已确认 | 真实的渠道号，若为空则为汇付渠道号，示例值:[官网示例已脱敏] |
| `response.data.mer_reg_info_list[].bank_mer_code` | `response.data.mer_reg_info_list` | `$[].bank_mer_code（示例为 JSON 字符串，验签后按实际类型读取）` | 子商户号 | `String` | `32` | `Y` | 已确认 | 渠道号下真实的子商户号，示例值:[官网示例已脱敏] |
| `response.data.mer_reg_info_list[].channel_type` | `response.data.mer_reg_info_list` | `$[].channel_type（示例为 JSON 字符串，验签后按实际类型读取）` | 通道类型 | `String` | `1` | `Y` | 已确认 | U-银联，N-网联，示例值:N |


## 抖音商户配置

- 官方来源：<https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_dyshpz.md>
- SHA-256：`00f351456ec7b3796c385b0bf3eb6ca7ea73632303bcc3a45679b0cc00fc93b0`

### 请求信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.sys_id` | `request.sys_id` | `—（直接 JSON 路径）` | 系统号 | `String` | `32` | `Y` | 已确认 | 渠道商或商户的huifu_id；（1）当主体为渠道商时，此字段填写渠道商huifu_id；（2）当主体为总部商户时，此字段填写商户huifu_id |
| `request.product_id` | `request.product_id` | `—（直接 JSON 路径）` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：YYZY |
| `request.sign` | `request.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `request.data` | `request.data` | `—（直接 JSON 路径）` | 数据 | `Json` | `—` | `Y` | N/A：结构字段长度 | 业务请求参数，具体值参考API文档 |

### 同步响应信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.sign` | `response.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `response.data` | `response.data` | `—（直接 JSON 路径）` | 响应内容体 | `Json` | `—` | `N` | N/A：结构字段长度 | 业务返回参数 |

### 请求 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.data.huifu_id` | `request.data.huifu_id` | `—（直接 JSON 路径）` | 汇付客户Id | `String` | `18` | `Y` | 已确认 | 渠道与一级代理商的直属商户ID |
| `request.data.req_seq_id` | `request.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 请求流水号，同一商户号当天唯一 |
| `request.data.req_date` | `request.data.req_date` | `—（直接 JSON 路径）` | 请求日期 | `String` | `8` | `Y` | 已确认 | 日期格式：yyyyMMdd，以北京时间为准 |
| `request.data.dy_web_app_id` | `request.data.dy_web_app_id` | `—（直接 JSON 路径）` | 抖音网页应用APPID | `String` | `20` | `N` | 已确认 | dy_web_app_id 与 dy_applet_app_id 不能同时为空 |
| `request.data.dy_web_secret` | `request.data.dy_web_secret` | `—（直接 JSON 路径）` | 抖音网页应用APPID对应的秘钥 | `String` | `64` | `N` | 已确认 | 示例值：[官网示例已脱敏] |
| `request.data.dy_applet_app_id` | `request.data.dy_applet_app_id` | `—（直接 JSON 路径）` | 抖音小程序APPID | `String` | `20` | `N` | 已确认 | dy_web_app_id 与 dy_applet_app_id 不能同时为空 |
| `request.data.dy_applet_secret` | `request.data.dy_applet_secret` | `—（直接 JSON 路径）` | 抖音小程序APPID对应的秘钥 | `String` | `64` | `N` | 已确认 | 示例值：[官网示例已脱敏] |
| `request.data.bank_channel_no` | `request.data.bank_channel_no` | `—（直接 JSON 路径）` | 渠道号 | `String` | `32` | `N` | 已确认 | 传值时对指定记录进行配置 |
| `request.data.async_return_url` | `request.data.async_return_url` | `—（直接 JSON 路径）` | 异步消息接收地址 | `String` | `120` | `N` | 已确认 | 为空不推送异步消息 |

### 同步响应 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.data.resp_code` | `response.data.resp_code` | `—（直接 JSON 路径）` | 业务返回码 | `String` | `8` | `Y` | 已确认 | [业务返回码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm#商户进件返回码) |
| `response.data.resp_desc` | `response.data.resp_desc` | `—（直接 JSON 路径）` | 业务返回描述 | `String` | `512` | `Y` | 已确认 | [业务返回描述](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm#商户进件返回码) |
| `response.data.huifu_id` | `response.data.huifu_id` | `—（直接 JSON 路径）` | 汇付商户号 | `String` | `18` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |

### 异步信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `async.resp_code` | `async.resp_code` | `—（直接 JSON 路径）` | 网关返回码 | `String` | `6` | `Y` | 已确认 | 网关返回码 |
| `async.resp_desc` | `async.resp_desc` | `—（直接 JSON 路径）` | 网关返回描述 | `String` | `512` | `Y` | 已确认 | 网关返回描述 |
| `async.sign` | `async.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `512` | `Y` | 已确认 | 签名，对报文整体签名 |
| `async.data` | `async.data` | `—（String(JSON) 容器）` | 业务返回参数 | `String` | `—` | `N` | [需要官方确认]：长度 | JSON |

### 异步 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `async.data.sub_resp_code` | `async.data` | `$.sub_resp_code` | 业务返回码 | `String` | `8` | `Y` | 已确认 | [业务返回码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm) |
| `async.data.sub_resp_desc` | `async.data` | `$.sub_resp_desc` | 业务返回描述 | `String` | `512` | `Y` | 已确认 | [业务返回描述](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm) |
| `async.data.req_seq_id` | `async.data` | `$.req_seq_id` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 原请求流水号；示例值：rQ[官网示例已脱敏] |
| `async.data.req_date` | `async.data` | `$.req_date` | 请求日期 | `String` | `8` | `Y` | 已确认 | 原请求时间YYYYMMDD；示例值：20240123 |
| `async.data.huifu_id` | `async.data` | `$.huifu_id` | 汇付客户号 | `String` | `18` | `Y` | [需要官方确认] 长度与示例冲突 | 固定18位 ,汇付分配的汇付客户号；示例值：[官网示例已脱敏] |
| `async.data.apply_no` | `async.data` | `$.apply_no` | 申请单号 | `String` | `18` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |
| `async.data.result_list[]` | `async.data` | `$.result_list[]` | 抖音配置结果集合 | `Object` | `—` | `N` | N/A：结构字段长度 | jsonArray格式 参考：result_list; |
| `async.data.result_list[].config_type` | `async.data` | `$.result_list[].config_type` | 配置类型 | `String` | `2` | `Y` | 已确认 | 01 -网页应用配置 02-小程序配置 |
| `async.data.result_list[].config_stat` | `async.data` | `$.result_list[].config_stat` | 配置值 | `String` | `1` | `Y` | 已确认 | S-成功,F-失败，B-部分成功；示例值：S |


## 抖音商户配置查询

- 官方来源：<https://paas.huifu.com/partners/api/doc/shgl/shjj/api_shjj_dyshpzcx.md>
- SHA-256：`0d97ada4a0c8312fa9feee9a3230e4eabadfb5280f1f194aece6240498612d63`

### 请求信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.sys_id` | `request.sys_id` | `—（直接 JSON 路径）` | 系统号 | `String` | `32` | `Y` | 已确认 | 渠道商或商户的huifu_id；（1）当主体为渠道商时，此字段填写渠道商huifu_id；（2）当主体为总部商户时，此字段填写商户huifu_id |
| `request.product_id` | `request.product_id` | `—（直接 JSON 路径）` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：YYZY |
| `request.sign` | `request.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `request.data` | `request.data` | `—（直接 JSON 路径）` | 数据 | `Json` | `—` | `Y` | N/A：结构字段长度 | 业务请求参数，具体值参考API文档 |

### 同步响应信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.sign` | `response.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `response.data` | `response.data` | `—（直接 JSON 路径）` | 响应内容体 | `Json` | `—` | `N` | N/A：结构字段长度 | 业务返回参数 |

### 请求 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.data.req_seq_id` | `request.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 原请求流水号；示例值：rQ[官网示例已脱敏] |
| `request.data.req_date` | `request.data.req_date` | `—（直接 JSON 路径）` | 请求时间 | `String` | `8` | `Y` | 已确认 | 原请求时间YYYYMMDD；示例值：20240123 |
| `request.data.huifu_id` | `request.data.huifu_id` | `—（直接 JSON 路径）` | 汇付客户号 | `String` | `18` | `Y` | [需要官方确认] 长度与示例冲突 | 固定18位 ,汇付分配的汇付客户号；示例值：[官网示例已脱敏] |
| `request.data.bank_channel_no` | `request.data.bank_channel_no` | `—（直接 JSON 路径）` | 渠道号 | `String` | `32` | `N` | 已确认 | — |

### 同步响应 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.data.resp_code` | `response.data.resp_code` | `—（直接 JSON 路径）` | 返回码 | `String` | `8` | `Y` | 已确认 | [业务返回码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm) |
| `response.data.resp_desc` | `response.data.resp_desc` | `—（直接 JSON 路径）` | 返回描述 | `String` | `512` | `Y` | 已确认 | [业务返回描述](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm) |
| `response.data.dy_config_bo_list[]` | `response.data.dy_config_bo_list` | `$[]（示例为 JSON 字符串，验签后按实际类型读取）` | 配置信息 | `Object` | `—` | `N` | [需要官方确认] 表与示例编码不一致 | jsonArray格式 |
| `response.data.dy_config_bo_list[].bank_channel_no` | `response.data.dy_config_bo_list` | `$[].bank_channel_no（示例为 JSON 字符串，验签后按实际类型读取）` | 渠道号 | `String` | `32` | `N` | 已确认 | 示例值：JQF00001 |
| `response.data.dy_config_bo_list[].dy_applet_app_id` | `response.data.dy_config_bo_list` | `$[].dy_applet_app_id（示例为 JSON 字符串，验签后按实际类型读取）` | 抖音小程序APPID | `String` | `32` | `N` | 已确认 | 示例值：[官网示例已脱敏] |
| `response.data.dy_config_bo_list[].dy_web_app_id` | `response.data.dy_config_bo_list` | `$[].dy_web_app_id（示例为 JSON 字符串，验签后按实际类型读取）` | 抖音网页应用APPID | `String` | `32` | `N` | 已确认 | 示例值：[官网示例已脱敏] |
| `response.data.dy_config_bo_list[].dy_config_list[]` | `response.data.dy_config_bo_list` | `$[].dy_config_list[]（示例为 JSON 字符串，验签后按实际类型读取）` | 抖音商户配置集合 | `Object` | `—` | `N` | N/A：结构字段长度 | jsonArray格式 |
| `response.data.dy_config_bo_list[].dy_config_list[].config_type` | `response.data.dy_config_bo_list` | `$[].dy_config_list[].config_type（示例为 JSON 字符串，验签后按实际类型读取）` | 配置类型 | `String` | `2` | `Y` | 已确认 | 1-小程序appId， 2-网页应用appId， |
| `response.data.dy_config_bo_list[].dy_config_list[].config_value` | `response.data.dy_config_bo_list` | `$[].dy_config_list[].config_value（示例为 JSON 字符串，验签后按实际类型读取）` | 配置值 | `String` | `256` | `Y` | 已确认 | 对应配置类型参数值 |


## 子账户开通配置

- 官方来源：<https://paas.huifu.com/partners/api/doc/zhgl/api_zhgl_zhpz_kyc.md>
- SHA-256：`b496d1493ed0615115e8972272f0a717289a5feab6206080a62c83615ea9eb8b`

### 请求信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.sys_id` | `request.sys_id` | `—（直接 JSON 路径）` | 系统号 | `String` | `32` | `Y` | 已确认 | 渠道商或商户的huifu_id；（1）当主体为渠道商时，此字段填写渠道商huifu_id；（2）当主体为总部商户时，此字段填写商户huifu_id |
| `request.product_id` | `request.product_id` | `—（直接 JSON 路径）` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：YYZY |
| `request.sign` | `request.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `request.data` | `request.data` | `—（直接 JSON 路径）` | 数据 | `Json` | `—` | `Y` | N/A：结构字段长度 | 业务请求参数，具体值参考API文档 |

### 请求 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.data.req_seq_id` | `request.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 示例值：rQ[官网示例已脱敏] |
| `request.data.req_date` | `request.data.req_date` | `—（直接 JSON 路径）` | 请求日期 | `String` | `8` | `Y` | 已确认 | 格式yyyyMMdd；示例值：20220905 |
| `request.data.huifu_id` | `request.data.huifu_id` | `—（直接 JSON 路径）` | 商户汇付Id | `String` | `18` | `Y` | 已确认 | 商户号；示例值：[官网示例已脱敏] |
| `request.data.upper_huifu_id` | `request.data.upper_huifu_id` | `—（直接 JSON 路径）` | 上级汇付Id | `String` | `18` | `Y` | 已确认 | 上级商户或渠道商；示例值：[官网示例已脱敏] |
| `request.data.acct_type` | `request.data.acct_type` | `—（直接 JSON 路径）` | 子账户类型 | `String` | `2` | `Y` | 已确认 | 02:现金户；示例值：02 |
| `request.data.acct_name` | `request.data.acct_name` | `—（直接 JSON 路径）` | 账户名称 | `String` | `32` | `Y` | 已确认 | 示例值：现金账户 |
| `request.data.card_info` | `request.data.card_info` | `—（String(JSON) 容器）` | 结算卡信息配置 | `String` | `—` | `C` | [需要官方确认]：长度 | 新账户绑定的结算银行账户。jsonObject格式。若结算规则中上送token_no，则card_info不填。 |
| `request.data.card_info.card_type` | `request.data.card_info` | `$.card_type` | 结算账户类型 | `String` | `1` | `Y` | 已确认 | 0：对公账户 1：对私法人账户 2：对私非法人账户；示例值：0；个人商户不支持填写对公账户和对私非法人账户。 |
| `request.data.card_info.card_name` | `request.data.card_info` | `$.card_name` | 结算账户名 | `String` | `128` | `Y` | 已确认 | 结算银行卡对应的户名；示例值：上海汇付支付有限公司；当card_type=0时填写企业名称；当card_type=1时填写法人姓名，对私法人结算银行户名与法人姓名必需一致；当card_type=2时填写非法人姓名 |
| `request.data.card_info.card_no` | `request.data.card_info` | `$.card_no` | 结算账号 | `String` | `32` | `Y` | 已确认 | 结算银行卡号，为避免资金结算失败，请正确填写； 示例值：[官网示例已脱敏]；注意：系统会验证卡号所属银行，请准确填写 |
| `request.data.card_info.prov_id` | `request.data.card_info` | `$.prov_id` | 银行所在省 | `String` | `6` | `Y` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm)；示例值：310000；如修改省市要级联修改 |
| `request.data.card_info.area_id` | `request.data.card_info` | `$.area_id` | 银行所在市 | `String` | `6` | `Y` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm)；示例值：310100；如修改省市要级联修改 |
| `request.data.card_info.bank_code` | `request.data.card_info` | `$.bank_code` | 银行编号 | `String` | `8` | `C` | 已确认 | 当card_type=0时必填，参考： [银行编码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_yhbm) ； 示例值：01020000 |
| `request.data.card_info.branch_code` | `request.data.card_info` | `$.branch_code` | 联行号 | `String` | `12` | `C` | 已确认 | 当card_type=0时必填，参考：[银行支行编码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_yhzhbm)；示例值：102290026507 |
| `request.data.card_info.cert_type` | `request.data.card_info` | `$.cert_type` | 持卡人证件类型 | `String` | `2` | `C` | 已确认 | 参见《[自然人证件类型](https://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e8%87%aa%e7%84%b6%e4%ba%ba%e8%af%81%e4%bb%b6%e7%b1%bb%e5%9e%8b)》 当card_type=0时为空， 当card_type=1或2时必填；示例值：00 |
| `request.data.card_info.cert_no` | `request.data.card_info` | `$.cert_no` | 持卡人证件号码 | `String` | `32` | `N` | 已确认 | 如持卡人证件类型为00：身份证，则填写身份证号码；示例值：[官网示例已脱敏]。**系统会做格式校验** |
| `request.data.card_info.cert_validity_type` | `request.data.card_info` | `$.cert_validity_type` | 持卡人证件有效期类型 | `String` | `1` | `N` | 已确认 | 1:长期有效，0:非长期有效；示例值：0 |
| `request.data.card_info.cert_begin_date` | `request.data.card_info` | `$.cert_begin_date` | 持卡人证件有效期开始 | `String` | `8` | `N` | 已确认 | 日期格式：yyyyMMdd，以北京时间为准；示例值：20220125 |
| `request.data.card_info.cert_end_date` | `request.data.card_info` | `$.cert_end_date` | 持卡人证件有效期截止日期 | `String` | `8` | `C` | 已确认 | 日期格式：yyyyMMdd，以北京时间为准。示例值：20220125，当cert_validity_type=0时必填；当cert_validity_type=1时为空 |
| `request.data.card_info.mp` | `request.data.card_info` | `$.mp` | 结算人手机号 | `String` | `11` | `N` | 已确认 | 需为11位数字；示例值：[官网示例已脱敏] |
| `request.data.card_info.verify_code` | `request.data.card_info` | `$.verify_code` | *验证码* | `String` | `6` | `N` | 已确认 | 结算卡修改需要短信验证码，请先调用[商户短信发送接口](https://paas.huifu.com/open/doc/api/#/shgl/shjj/api_shjj_shdxfs)；示例值：851249 |
| `request.data.card_info.acct_ids` | `request.data.card_info` | `$.acct_ids` | *适用子账户* | `String` | `128` | `N` | 已确认 | 结算卡适用子账户，多个用逗号隔开；示例值：D02348323,D01236743 |
| `request.data.settle_config` | `request.data.settle_config` | `—（String(JSON) 容器）` | 结算规则配置 | `String` | `—` | `N` | [需要官方确认]：长度 | 商户结算规则配置，jsonObject格式 |
| `request.data.settle_config.settle_cycle` | `request.data.settle_config` | `$.settle_cycle` | 结算周期 | `String` | `2` | `Y` | 已确认 | D1：下个自然日到账， T1：下个工作日到账； 示例值：T1 |
| `request.data.settle_config.min_amt` | `request.data.settle_config` | `$.min_amt` | 起结金额 | `String` | `14` | `N` | 已确认 | 起结金额，账户余额大于等于起结金额才会发起结算。不传则不设置起结金额；单位元，需保留小数点后两位，取值范围[0.00，99999999999.99]。；示例值：1000.00 |
| `request.data.settle_config.remained_amt` | `request.data.settle_config` | `$.remained_amt` | 留存金额 | `String` | `14` | `N` | 已确认 | 留存金额，该部分资金不会结算。不传则不设置留存金额；单位元，需保留小数点后两位，取值范围[0.00，99999999999.99]。；示例值：1000.00 |
| `request.data.settle_config.settle_abstract` | `request.data.settle_config` | `$.settle_abstract` | 结算摘要 | `String` | `128` | `N` | 已确认 | 可自定义结算打款备注，支持配置格式化摘要内容，参见[结算配置示例说明](https://paas.huifu.com/open/doc/api/#/jyjs/api_jyjs_pzslsm)；不填默认为空；示例值：汇付商城业务 |
| `request.data.settle_config.out_settle_flag` | `request.data.settle_config` | `$.out_settle_flag` | 手续费外扣标记 | `String` | `1` | `N` | 已确认 | 1:外扣，结算时从out_settle_huifuid账户扣手续费 ；2:内扣，从结算金额中扣手续费，默认为内扣；示例值：2 |
| `request.data.settle_config.out_settle_huifuid` | `request.data.settle_config` | `$.out_settle_huifuid` | 结算手续费外扣商户号 | `String` | `18` | `C` | 已确认 | 填写承担手续费的汇付商户号；当out_settle_flag=1时必填，否则非必填；示例值：[官网示例已脱敏] |
| `request.data.settle_config.out_settle_acct_type` | `request.data.settle_config` | `$.out_settle_acct_type` | 结算手续费外扣账户类型 | `String` | `2` | `N` | 已确认 | 01：基本户（不填默认取值）；05：充值户；09：营销户；示例值：01 |
| `request.data.settle_config.settle_pattern` | `request.data.settle_config` | `$.settle_pattern` | 结算方式 | `String` | `2` | `N` | 已确认 | P0：批次结算，指按照指定结算批次号进行资金结算。不填默认P0；~~P1：定时结算，自定义时间结算是指按照商户指定到账时间进行资金结算。~~；P2:批次定时结算；P0/P2两种结算方式需二选一。示例值：P1 |
| `request.data.settle_config.settle_batch_no` | `request.data.settle_config` | `$.settle_batch_no` | 结算批次号 | `String` | `16` | `N` | 已确认 | 结算方式为P0：批次结算时必填，即将按指定结算批次号进行资金结算；示例值：100；[参见结算批次说明](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_jspc) |
| `request.data.settle_config.is_priority_receipt` | `request.data.settle_config` | `$.is_priority_receipt` | 是否优先到账 | `String` | `1` | `N` | 已确认 | 当settle_pattern=P0时选填，不填默认为N，该值在结算那批次号[0-500]间生效； Y：是，N：否，示例值：Y |
| `request.data.settle_config.settle_time` | `request.data.settle_config` | `$.settle_time` | 自定义结算处理时间 | `String` | `6` | `N` | 已确认 | 当settle_pattern=P1/P2自定义时间结算时必填；注意：00:00到00:30不能指定；到账时间，格式：HHmmss；示例值：103000 |
| `request.data.settle_config.token_no` | `request.data.settle_config` | `$.token_no` | 卡序列号 | `String` | `20` | `N` | 已确认 | 与card_info不可同时传入；示例值：0097387899 |
| `request.data.settle_config.fixed_ratio` | `request.data.settle_config` | `$.fixed_ratio` | 节假日结算手续费率 | `String` | `6` | `C` | 已确认 | settle_cycle为D1时必填。单位%，需保留小数点后两位。取值范围[0.00，100.00]，不收费请填写0.00；settle_cycle=T1时，不生效 ；settle_cycle为D1时，遇节假日按此费率结算 ；示例值：0.05 |
| `request.data.settle_config.constant_amt` | `request.data.settle_config` | `$.constant_amt` | 节假日结算手续费固定金额 | `String` | `15` | `C` | 已确认 | settle_cycle为D1时必填。单位元，需保留小数点后两位。不收费请填写0.00；settle_cycle结算周期为D1时，遇节假日按此费率结算；示例值：1.00 |
| `request.data.settle_config.workday_fixed_ratio` | `request.data.settle_config` | `$.workday_fixed_ratio` | 工作日结算手续费率 | `String` | `6` | `N` | 已确认 | 单位%，需保留小数点后两位。取值范围[0.00，100.00]，不填默认为0.00；示例值：0.05 |
| `request.data.settle_config.workday_constant_amt` | `request.data.settle_config` | `$.workday_constant_amt` | 工作日结算手续费固定金额 | `String` | `15` | `N` | 已确认 | 单位元，需保留小数点后两位。不填默认为0.00；示例值：1.00 |
| `request.data.async_return_url` | `request.data.async_return_url` | `—（直接 JSON 路径）` | 异步请求地址 | `String` | `120` | `N` | 已确认 | 消息接收地址，http或https协议请求，为空时不推送消息 ；示例值：http://service.example.com/to/path |

### 同步响应信封及 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.data` | `response.data` | `—（直接 JSON 路径）` | 交易响应内容体 | `Object` | `—` | `N` | N/A：结构字段长度 | 业务返回参数，jsonObject格式 |
| `response.data.resp_code` | `response.data.resp_code` | `—（直接 JSON 路径）` | 业务响应码 | `String` | `8` | `Y` | 已确认 | [业务响应码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：00000000 |
| `response.data.resp_desc` | `response.data.resp_desc` | `—（直接 JSON 路径）` | 业务响应信息 | `String` | `256` | `Y` | 已确认 | [业务响应信息](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：处理成功 |
| `response.data.huifu_id` | `response.data.huifu_id` | `—（直接 JSON 路径）` | 商户号 | `String` | `18` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |
| `response.data.apply_no` | `response.data.apply_no` | `—（直接 JSON 路径）` | 申请单号 | `String` | `18` | `N` | 已确认 | 汇付返回商户开户业务申请单号；示例值：[官网示例已脱敏] |
| `response.data.acct_id` | `response.data.acct_id` | `—（直接 JSON 路径）` | 子账户号 | `String` | `16` | `N` | 已确认 | 示例值：F00598600 |
| `response.data.token_no` | `response.data.token_no` | `—（直接 JSON 路径）` | 绑卡序列号 | `String` | `20` | `N` | 已确认 | 示例值：10004053462 账号开通成功，结算卡绑定失败，该字段不返回值。；请根据返回的子账户号，通过修改子账户结算信息接口进行重试绑定。 |
| `response.sign` | `response.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `N` | 已确认 | [接口加签验签说明](https://paas.huifu.com/partners/guide/#/api_v2jqyq) |

### 审核异步信封及 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `async.resp_code` | `async.resp_code` | `—（直接 JSON 路径）` | 网关返回码 | `String` | `5` | `Y` | 已确认 | 网关返回码 |
| `async.resp_desc` | `async.resp_desc` | `—（直接 JSON 路径）` | 网关返回描述 | `String` | `512` | `Y` | 已确认 | 网关返回描述 |
| `async.sign` | `async.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `2048` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `async.data` | `async.data` | `—（String(JSON) 容器）` | 交易响应内容体 | `String` | `—` | `N` | [需要官方确认]：长度 | 业务返回参数，jsonObject格式 |
| `async.data.sub_resp_code` | `async.data` | `$.sub_resp_code` | 业务返回码 | `String` | `8` | `Y` | 已确认 | [业务响应码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：00000000 |
| `async.data.sub_resp_desc` | `async.data` | `$.sub_resp_desc` | 业务返回描述 | `String` | `512` | `Y` | 已确认 | [业务响应信息](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：处理成功 |
| `async.data.req_seq_id` | `async.data` | `$.req_seq_id` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 原请求流水号；示例值：[官网示例已脱敏] |
| `async.data.req_date` | `async.data` | `$.req_date` | 请求时间 | `String` | `8` | `Y` | 已确认 | 原请求时间yyyyMMdd；示例值：20221122 |
| `async.data.audit_status` | `async.data` | `$.audit_status` | 审核结果 | `String` | `1` | `Y` | 已确认 | Y：审核通过， N：审核拒绝， F：失败；示例值：S |
| `async.data.audit_desc` | `async.data` | `$.audit_desc` | 审核描述 | `String` | `512` | `N` | 已确认 | 审核结果描述；示例值：审核通过 |
| `async.data.product_id` | `async.data` | `$.product_id` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：MCS |
| `async.data.huifu_id` | `async.data` | `$.huifu_id` | 商户号 | `String` | `18` | `N` | 已确认 | 汇付分配的商户号，示例值：[官网示例已脱敏] |
| `async.data.apply_no` | `async.data` | `$.apply_no` | 申请单号 | `String` | `18` | `N` | 已确认 | 汇付返回商户开户业务申请单号；示例值：[官网示例已脱敏] |
| `async.data.token_no` | `async.data` | `$.token_no` | 卡序列号 | `String` | `20` | `N` | 已确认 | 示例值：10004053462账号开通成功，结算卡绑定失败，该字段不返回值。；请根据返回的子账户号，通过修改子账户结算信息接口进行重试绑定。 |


## 修改子账户配置

- 官方来源：<https://paas.huifu.com/partners/api/doc/zhgl/api_zhgl_xgzh_kyc.md>
- SHA-256：`6c041ff7af41573a97463077062725c6a0ca2815b0d64b64fea6c32e21bd3c05`

### 请求信封

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.sys_id` | `request.sys_id` | `—（直接 JSON 路径）` | 系统号 | `String` | `32` | `Y` | 已确认 | 渠道商或商户的huifu_id；（1）当主体为渠道商时，此字段填写渠道商huifu_id；（2）当主体为总部商户时，此字段填写商户huifu_id |
| `request.product_id` | `request.product_id` | `—（直接 JSON 路径）` | 产品号 | `String` | `32` | `Y` | 已确认 | 汇付分配的产品号，示例值：YYZY |
| `request.sign` | `request.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `request.data` | `request.data` | `—（直接 JSON 路径）` | 数据 | `Json` | `—` | `Y` | N/A：结构字段长度 | 业务请求参数，具体值参考API文档 |

### 请求 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `request.data.req_seq_id` | `request.data.req_seq_id` | `—（直接 JSON 路径）` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 示例值：rQ[官网示例已脱敏] |
| `request.data.req_date` | `request.data.req_date` | `—（直接 JSON 路径）` | 请求日期 | `String` | `8` | `Y` | 已确认 | 格式yyyyMMdd；示例值：20220905 |
| `request.data.huifu_id` | `request.data.huifu_id` | `—（直接 JSON 路径）` | 商户汇付Id | `String` | `18` | `Y` | 已确认 | 商户号；示例值：[官网示例已脱敏] |
| `request.data.upper_huifu_id` | `request.data.upper_huifu_id` | `—（直接 JSON 路径）` | 上级汇付Id | `String` | `18` | `Y` | 已确认 | 上级商户或渠道商；示例值：[官网示例已脱敏] |
| `request.data.acct_id` | `request.data.acct_id` | `—（直接 JSON 路径）` | 子账户号 | `String` | `16` | `Y` | 已确认 | 示例值：F00598600 |
| `request.data.settle_config` | `request.data.settle_config` | `—（String(JSON) 容器）` | 结算规则配置 | `String` | `—` | `Y` | [需要官方确认]：长度 | 商户结算规则配置，jsonObject格式 |
| `request.data.settle_config.settle_status` | `request.data.settle_config` | `$.settle_status` | 状态 | `String` | `2` | `Y` | 已确认 | 1:开通 0:关闭；示例值：1 |
| `request.data.settle_config.settle_cycle` | `request.data.settle_config` | `$.settle_cycle` | 结算周期 | `String` | `2` | `Y` | 已确认 | D1：下个自然日到账， T1：下个工作日到账； 示例值：T1 |
| `request.data.settle_config.min_amt` | `request.data.settle_config` | `$.min_amt` | 起结金额 | `String` | `14` | `N` | 已确认 | 起结金额，账户余额大于等于起结金额才会发起结算。不传则不设置起结金额；单位元，需保留小数点后两位，取值范围[0.00，99999999999.99]。；示例值：1000.00 |
| `request.data.settle_config.remained_amt` | `request.data.settle_config` | `$.remained_amt` | 留存金额 | `String` | `14` | `N` | 已确认 | 留存金额，该部分资金不会结算。不传则不设置留存金额；单位元，需保留小数点后两位，取值范围[0.00，99999999999.99]。；示例值：1000.00 |
| `request.data.settle_config.settle_abstract` | `request.data.settle_config` | `$.settle_abstract` | 结算摘要 | `String` | `128` | `N` | 已确认 | 可自定义结算打款备注，支持配置格式化摘要内容，参见[结算配置示例说明](https://paas.huifu.com/open/doc/api/#/jyjs/api_jyjs_pzslsm)；不填默认为空；示例值：汇付商城业务 |
| `request.data.settle_config.out_settle_flag` | `request.data.settle_config` | `$.out_settle_flag` | 手续费外扣标记 | `String` | `1` | `N` | 已确认 | 1:外扣，结算时从out_settle_huifuid账户扣手续费 ；2:内扣，从结算金额中扣手续费，默认为内扣；示例值：2 |
| `request.data.settle_config.out_settle_huifuid` | `request.data.settle_config` | `$.out_settle_huifuid` | 结算手续费外扣商户号 | `String` | `18` | `C` | 已确认 | 填写承担手续费的汇付商户号；当out_settle_flag=1时必填，否则非必填；示例值：[官网示例已脱敏] |
| `request.data.settle_config.out_settle_acct_type` | `request.data.settle_config` | `$.out_settle_acct_type` | 结算手续费外扣账户类型 | `String` | `2` | `N` | 已确认 | 01：基本户（不填默认取值）；05：充值户；09：营销户；示例值：01 |
| `request.data.settle_config.settle_pattern` | `request.data.settle_config` | `$.settle_pattern` | 结算方式 | `String` | `2` | `N` | 已确认 | P0：批次结算，指按照指定结算批次号进行资金结算。不填默认P0；~~P1：定时结算，自定义时间结算是指按照商户指定到账时间进行资金结算。~~；P2:批次定时结算；两种结算方式需二选一。示例值：P1 |
| `request.data.settle_config.settle_batch_no` | `request.data.settle_config` | `$.settle_batch_no` | 结算批次号 | `String` | `16` | `C` | 已确认 | 结算方式为P0：批次结算时必填，即将按指定结算批次号进行资金结算；示例值：100；[参见结算批次说明](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_jspc) |
| `request.data.settle_config.is_priority_receipt` | `request.data.settle_config` | `$.is_priority_receipt` | 是否优先到账 | `String` | `1` | `N` | 已确认 | 当settle_pattern=P0时选填，不填默认为N，该值在结算那批次号[0-500]间生效； Y：是，N：否，示例值：Y |
| `request.data.settle_config.settle_time` | `request.data.settle_config` | `$.settle_time` | 自定义结算处理时间 | `String` | `6` | `C` | 已确认 | 当settle_pattern=P1/P2自定义时间结算时必填；注意：00:00到00:30不能指定；到账时间，格式：HHmmss；示例值：103000 |
| `request.data.settle_config.token_no` | `request.data.settle_config` | `$.token_no` | 卡序列号 | `String` | `20` | `N` | 已确认 | 与card_info不可同时传入 |
| `request.data.settle_config.fixed_ratio` | `request.data.settle_config` | `$.fixed_ratio` | 节假日结算手续费率 | `String` | `6` | `C` | 已确认 | settle_cycle为D1时必填。单位%，需保留小数点后两位。取值范围[0.00，100.00]，不收费请填写0.00；settle_cycle=T1时，不生效 ；settle_cycle为D1时，遇节假日按此费率结算 ；示例值：0.05 |
| `request.data.settle_config.constant_amt` | `request.data.settle_config` | `$.constant_amt` | 节假日结算手续费固定金额 | `String` | `15` | `C` | 已确认 | settle_cycle为D1时必填。单位元，需保留小数点后两位。不收费请填写0.00；settle_cycle结算周期为D1时，遇节假日按此费率结算；示例值：1.00 |
| `request.data.settle_config.workday_fixed_ratio` | `request.data.settle_config` | `$.workday_fixed_ratio` | 工作日结算手续费率 | `String` | `6` | `N` | 已确认 | 单位%，需保留小数点后两位。取值范围[0.00，100.00]，不填默认为0.00；示例值：0.05 |
| `request.data.settle_config.workday_constant_amt` | `request.data.settle_config` | `$.workday_constant_amt` | 工作日结算手续费固定金额 | `String` | `15` | `N` | 已确认 | 单位元，需保留小数点后两位。不填默认为0.00；示例值：1.00 |
| `request.data.card_info` | `request.data.card_info` | `—（String(JSON) 容器）` | 结算卡信息配置 | `String` | `—` | `C` | [需要官方确认]：长度 | 新账户绑定的结算银行账户。jsonObject格式。若结算规则中上送token_no，则card_info不填。 |
| `request.data.card_info.card_type` | `request.data.card_info` | `$.card_type` | 结算账户类型 | `String` | `1` | `Y` | 已确认 | 0：对公账户 1：对私法人账户 2：对私非法人账户；示例值：0；个人商户不支持填写对公账户和对私非法人账户。 |
| `request.data.card_info.card_name` | `request.data.card_info` | `$.card_name` | 结算账户名 | `String` | `128` | `Y` | 已确认 | 结算银行卡对应的户名；示例值：上海汇付支付有限公司；当card_type=0时填写企业名称；当card_type=1时填写法人姓名，对私法人结算银行户名与法人姓名必需一致；当card_type=2时填写非法人姓名 |
| `request.data.card_info.card_no` | `request.data.card_info` | `$.card_no` | 结算账号 | `String` | `32` | `Y` | 已确认 | 结算银行卡号，为避免资金结算失败，请正确填写； 示例值：[官网示例已脱敏]；注意：系统会验证卡号所属银行，请准确填写 |
| `request.data.card_info.prov_id` | `request.data.card_info` | `$.prov_id` | 银行所在省 | `String` | `6` | `Y` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm)；示例值：310000；如修改省市要级联修改 |
| `request.data.card_info.area_id` | `request.data.card_info` | `$.area_id` | 银行所在市 | `String` | `6` | `Y` | 已确认 | 参考[地区码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_dqbm)；示例值：310100；如修改省市要级联修改 |
| `request.data.card_info.bank_code` | `request.data.card_info` | `$.bank_code` | 银行编号 | `String` | `8` | `C` | 已确认 | 参考： [银行编码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_yhbm) ； 示例值：01020000 ；当card_type=0时必填 |
| `request.data.card_info.branch_code` | `request.data.card_info` | `$.branch_code` | 联行号 | `String` | `12` | `C` | 已确认 | 参考：[银行支行编码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_yhzhbm) 当card_type=0时必填。；示例值：102290026507 |
| `request.data.card_info.cert_type` | `request.data.card_info` | `$.cert_type` | 持卡人证件类型 | `String` | `2` | `C` | 已确认 | 参见《[自然人证件类型](https://paas.huifu.com/open/doc/api/#/api_ggcsbm?id=%e8%87%aa%e7%84%b6%e4%ba%ba%e8%af%81%e4%bb%b6%e7%b1%bb%e5%9e%8b)》 当card_type=0时为空， 当card_type=1或2时必填；示例值：00 |
| `request.data.card_info.cert_no` | `request.data.card_info` | `$.cert_no` | 持卡人证件号码 | `String` | `32` | `N` | 已确认 | 如持卡人证件类型为00：身份证，则填写身份证号码；示例值：[官网示例已脱敏]。**系统会做格式校验** |
| `request.data.card_info.cert_validity_type` | `request.data.card_info` | `$.cert_validity_type` | 持卡人证件有效期类型 | `String` | `1` | `N` | 已确认 | 1:长期有效，0:非长期有效；示例值：0 |
| `request.data.card_info.cert_begin_date` | `request.data.card_info` | `$.cert_begin_date` | 持卡人证件有效期开始 | `String` | `8` | `N` | 已确认 | 日期格式：yyyyMMdd，以北京时间为准；示例值：20220125 |
| `request.data.card_info.cert_end_date` | `request.data.card_info` | `$.cert_end_date` | 持卡人证件有效期开始 | `String` | `8` | `C` | 已确认 | 日期格式：yyyyMMdd，以北京时间为准；示例值：20220125，当cert_validity_type=0时必填；当cert_validity_type=1时为空 |
| `request.data.card_info.mp` | `request.data.card_info` | `$.mp` | 结算人手机号 | `String` | `11` | `N` | 已确认 | 示例值：[官网示例已脱敏] |
| `request.data.card_info.verify_code` | `request.data.card_info` | `$.verify_code` | *验证码* | `String` | `6` | `N` | 已确认 | 结算卡修改需要短信验证码，请先调用[商户短信发送接口](https://paas.huifu.com/open/doc/api/#/shgl/shjj/api_shjj_shdxfs)；示例值：851249 |
| `request.data.card_info.acct_ids` | `request.data.card_info` | `$.acct_ids` | *适用子账户* | `String` | `128` | `N` | 已确认 | 结算卡适用子账户，多个用逗号隔开；示例值：D02348323,D01236743 |
| `request.data.async_return_url` | `request.data.async_return_url` | `—（直接 JSON 路径）` | 异步请求地址 | `String` | `120` | `N` | 已确认 | 格式：http或https协议请求，为空不推送审核消息。；示例值：http://service.example.com/to/path |

### 同步响应信封及 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `response.data` | `response.data` | `—（直接 JSON 路径）` | 交易响应内容体 | `Object` | `—` | `N` | N/A：结构字段长度 | 业务返回参数，jsonObject格式 |
| `response.data.resp_code` | `response.data.resp_code` | `—（直接 JSON 路径）` | 业务响应码 | `String` | `8` | `Y` | 已确认 | [业务响应码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：00000000 |
| `response.data.resp_desc` | `response.data.resp_desc` | `—（直接 JSON 路径）` | 业务响应信息 | `String` | `256` | `Y` | 已确认 | [业务响应信息](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：处理成功 |
| `response.data.huifu_id` | `response.data.huifu_id` | `—（直接 JSON 路径）` | 商户号 | `String` | `18` | `Y` | 已确认 | 示例值：[官网示例已脱敏] |
| `response.data.token_no` | `response.data.token_no` | `—（直接 JSON 路径）` | 绑卡序列号 | `String` | `20` | `N` | 已确认 | 可用于结算与取现；账号开通成功，结算卡绑定失败，该字段不返回值；示例值：10004053462 |
| `response.sign` | `response.sign` | `—（直接 JSON 路径）` | 加签结果 | `String` | `512` | `N` | 已确认 | [接口加签验签说明](https://paas.huifu.com/partners/guide/#/api_v2jqyq) |

### 审核异步信封及 data

| 合同定位路径 | wire路径 | String(JSON)解码后路径 | 中文名 | 类型 | 长度 | 必填 | 确认状态 | 官方说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `async.resp_code` | `async.resp_code` | `—（直接 JSON 路径）` | 网关返回码 | `String` | `5` | `Y` | 已确认 | 网关返回码 |
| `async.resp_desc` | `async.resp_desc` | `—（直接 JSON 路径）` | 网关返回描述 | `String` | `512` | `Y` | 已确认 | 网关返回描述 |
| `async.sign` | `async.sign` | `—（直接 JSON 路径）` | 签名 | `String` | `2048` | `Y` | 已确认 | [接口加签验签说明](https://paas.huifu.com/open/doc/guide/#/api_v2jqyq) |
| `async.data` | `async.data` | `—（String(JSON) 容器）` | 交易响应内容体 | `String` | `—` | `N` | [需要官方确认]：长度 | 业务返回参数，jsonObject格式 |
| `async.data.sub_resp_code` | `async.data` | `$.sub_resp_code` | 业务返回码 | `String` | `8` | `Y` | 已确认 | [业务响应码](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：00000000 |
| `async.data.sub_resp_desc` | `async.data` | `$.sub_resp_desc` | 业务返回描述 | `String` | `512` | `Y` | 已确认 | [业务响应信息](https://paas.huifu.com/open/doc/api/#/csfl/api_csfl_ywm)；示例值：处理成功 |
| `async.data.req_seq_id` | `async.data` | `$.req_seq_id` | 请求流水号 | `String` | `32` | `Y` | 已确认 | 原请求流水号；示例值：rQ[官网示例已脱敏] |
| `async.data.req_date` | `async.data` | `$.req_date` | 请求时间 | `String` | `8` | `Y` | 已确认 | 原请求时间yyyyMMdd；示例值：20221213 |
| `async.data.audit_status` | `async.data` | `$.audit_status` | 审核结果 | `String` | `1` | `Y` | 已确认 | Y：审核通过 N：审核拒绝 F：失败；示例值：Y |
| `async.data.audit_desc` | `async.data` | `$.audit_desc` | 审核描述 | `String` | `512` | `N` | 已确认 | 审核结果描述；示例值：审核通过 |
| `async.data.product_id` | `async.data` | `$.product_id` | 产品编号 | `String` | `32` | `Y` | 已确认 | 汇付产品编号；示例值：YYZY |
| `async.data.huifu_id` | `async.data` | `$.huifu_id` | 汇付客户号 | `String` | `18` | `N` | 已确认 | 商户号；示例值：[官网示例已脱敏] |
| `async.data.apply_no` | `async.data` | `$.apply_no` | 申请单号 | `String` | `18` | `N` | 已确认 | 汇付返回商户开户业务申请单号；示例值：[官网示例已脱敏] |
| `async.data.token_no` | `async.data` | `$.token_no` | 绑卡id | `String` | `20` | `N` | 已确认 | 账号开通成功，结算卡绑定失败，该字段不返回值；示例值：10000093623 |
