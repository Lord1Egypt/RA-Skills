# Java Demo证据

给定ZIP的7个主动示例为SubscriptionOpen、SubscriptionQuery、MultiperiodQuery、BillQuery、MultiperiodClose、BillRefund、BillRefundQuery。当前额外保留bill/stop及短信日志，共9个主动接口；通用Controller没有五类通知的完整业务实现。

RsaUtils实际SHA256WithRSA；签名注释SHA1有误。HTTP使用JSON POST和data对象，响应data排序验签；Controller读取resp_data原文验签。RSA工具在Java21.0.6/SunJCE、Fastjson1.2.62、Hutool5.8.27离线探针下验证了排序/null行为及PKCS1加密。未执行原示例生产main。

各语言新实现不能继承这些缺陷：encrypt异常返回明文；Controller验签失败仍返回RECV_ORD_ID；调用示例只打印验签结果；开通B+32位UUID共33位超文档32。原HttpClientUtils.java第92–93行的三参数httpPost(url,headers,json)把headers传成null，导致丢头，不可沿用。Java资源目录含凭据字段，不进入Skill/Demo，不试用。

两个trx DTO实际camelCase，迁移字段表snake_case，期数/日期注释也不同；Java示例不等于开通接口的正式字段定义。当前各语言 Demo及Skill生成代码均不实现这两个额外字段，此处仅记录旧示例差异。POM名字adapay不证明订阅PHP SDK存在。原HTTP默认TLS行为不应被其他斗拱SDK的证书问题替代描述。

本页描述给定原Java ZIP。新独立Java Demo完整9方法、双头、通知及JDK 8/11/17/21验证见[Java接入](java-integration.md)，不把新增实现当成官方新增传输证据。
