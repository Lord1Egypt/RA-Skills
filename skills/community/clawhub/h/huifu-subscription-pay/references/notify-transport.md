# 通知传输和ACK

后台配置推送支持BindCard、AutomaticDeduction、BillRelease、InPreRefund、IcsAutoRefund。根据给定Java Controller接收表单resp_data和sign；先验证resp_data原文，再解析msg_type并路由业务处理，不执行通知字段表校验。正文要求HTTP200且返回RECV_ORD_ID开头文本；只在事务持久化/幂等处理成功后返回。

第1项开通和第9项退款的custom_notify_url与后台推送配置分开。两类交易异步业务字段已给出，信封/验签原文/ACK/重试未明确。Demo不实现这些未确认的接收端点，字段表仅供参考，不执行必填、类型或长度校验，状态通过查询补偿；不能套后台resp_data实现后声称协议已确认。正式实现可在官方补齐后增加专用适配。

前端page_ret_url回跳只展示提示/触发后端查单，不确认绑卡和扣款。正文缺失的“支付结果通知”不推导msg_type。Demo拒绝未知msg_type且不ACK；应用若需隔离留存，由既有业务服务处理，不更新业务成功。错误签名、项目/原单冲突、业务处理失败无成功ACK。

商户指引另有部分版本绑卡推送缺失 `msg_type` 的说明。遇到此类报文或扣款预通知 `InPrePay`，见[高频问题第 4 项](faq.md#4-同一个地址收到多种回调怎样识别消息)。

重复接收已持久化消息可重复ACK。没有可匹配原单/稳定关联键的消息进入pending队列，补齐订单后重放。重放逐条隔离失败：一条关联冲突保留pending并报告消息摘要，不阻断其他正常消息，不把失败吞掉当成功。是否ACK与业务是否确认分别记录。官方重试时长/次数未提供，不硬编码为官方保证。

示例入口为各AsynDemo及CommonAsynDemo，工具AsynNotifyUtil不包含数据库。业务处理函数必须由调用方提供，明确返回true后才生成ACK；默认不提供真实业务成功处理器。HTTP框架在成功后返回200及ACK文本，异常走非成功响应。相同原文的ACK后缀相同仅用于稳定确认，不代表已经实现幂等。
