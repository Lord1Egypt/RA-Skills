# 商户 AT 与抖音配置 SDK

按 Java 3.0.41、PHP 2.0.31、Python 2.0.28 的锁定源码核对。初始化及同步响应解包见[公共 SDK 矩阵](shared-server-sdk-matrix.md)，字段按[渠道目录](merchant-account-complete-field-catalog.md)对应章节。四个接口均为 HTTPS POST JSON。走 SDK 签名与验签，沿用[请求头规则](shared-request-header-policy.md)，关闭调试输出。

## AT 专属 Request

Java 包为 `com.huifu.bspay.sdk.opps.core.request`，PHP 命名空间为 `BsPaySdk\request`，Python 使用下表模块中的同名类。

| 目标 | 类和 Python 模块 | 声明字段 | 其余正式请求字段 |
| --- | --- | --- | --- |
| [修改入驻信息](merchant-at-modify.md) | `V2MerchantBusiAtModifyRequest` · `dg_sdk.request.v2_merchant_busi_at_modify_request` | `req_seq_id`、`req_date`、`at_reg_list` | 选填 `busi_async_return_url`、`ali_mer_logo` |
| [查渠道商户号](merchant-at-mercode-query.md) | `V2MerchantBusiMercodeQueryRequest` · `dg_sdk.request.v2_merchant_busi_mercode_query_request` | `huifu_id`、`req_date`、`req_seq_id`、`pay_way` | 必填 `fee_type` |

Java、PHP 用 setter 逐项赋值并用 `setExtendInfo` 补表中其余字段，Python 给实例属性赋值后 `.post(extend_infos)`。扩展使用原始键名，提交前拒绝与声明字段重名。尤其不能漏掉查询的 `fee_type`。AT 列表先按原子页核对编码。

## 抖音通用入口

锁定三语言 SDK 未找到两条抖音路由的专属类或常量。按接口构造业务参数映射，保持原始字段名和大小写。

| 目标 | Java 功能码 | PHP funcCode | Python 路径 |
| --- | --- | --- | --- |
| [新增](merchant-douyin-config.md) | `v2.merchant.busi.dyconfig` | `v2/merchant/busi/dyconfig` | `/v2/merchant/busi/dyconfig` |
| [查询](merchant-douyin-config-query.md) | `v2.merchant.busi.dyconfig.query` | `v2/merchant/busi/dyconfig/query` | `/v2/merchant/busi/dyconfig/query` |

Java 调用 `BasePayClient.request(params, funcCode, false)`，PHP 调用 `BsPayClient::postRequest(['funcCode' => $funcCode, 'params' => $params])`，Python 调用 `dg_sdk.DGTools.request_post(path, params)`。通用入口仍须核对请求字段、响应签名和实际业务状态。离线源码核验不证明渠道权限或网关已开通。
