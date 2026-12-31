---
name: huifu-subscription-pay
description: "用 Go、C#、Node.js、Java、PHP 或 Python 接入汇付订阅支付，从开通订阅、引导用户授权绑卡，到查询各期账单、上报扣款提醒短信发送日志和处理自动代扣结果。支持按原开通流水查绑卡状态，按多期账单编号获取各期明细，再用单期账单编号调用 query2，读取验签后的账单状态和待核销金额 wait_charge_amt。可关闭订阅、终止单期账单、发起退款并查询退款进度。提供请求签名、敏感字段加密和验签指引，说明如何识别绑卡、出账、代扣、退款及 ICS 自动退款通知，处理重复或乱序推送，并通过查单补齐漏收的结果。附首期短信、周期扣款回调、工行绑卡和退款失败排障问答。"
---

# 汇付订阅支付

用于生成接入代码、核对字段、签名验签、通知幂等和查单补偿。斗拱聚合、托管或余额支付使用 huifu-pay-integration，开户进件使用 huifu-merchant-onboarding。

在线资料：[接口文档](https://docs.qq.com/doc/DU1JGcmRqbFpXT3FQ) · [说明文档](https://docs.qq.com/doc/DT3hkemptUVZMQ01J) · [常见问题](https://docs.qq.com/doc/DSkx2ZHhCdFJSaEJP)。使用方式和来源核验边界见[来源索引](references/source-index.md)。

首先按业务目标选择接口。首次接入读 [业务总览](references/shared-overview.md)；具体字段问题直接读目标页。版权说明见 [资料使用](references/shared-copyright-notice.md)。

| 任务 | 按需读取 |
| --- | --- |
| 订阅开通及授权绑卡 | [开通](references/subscription-open.md)、[差异与前提](references/known-differences.md) |
| 按原开通请求查询 | [用户订阅查询](references/subscription-query.md) |
| 按多期账单编号 `multi_period_no` 查询各期账单 | [多期查询](references/multiperiod-query.md) |
| 单期扣款状态和待核销金额 | 从验签后的业务 data 原样读取 `wait_charge_amt` 字符串，缺失或 null 时保留未知。离线示例按账单场景分别提供非零、零和缺失响应，公共工具不能按路径填金额。[账单查询 query2](references/bill-query.md) |
| 退款失败与自动退款通知、回调配置与联调、开通要素与工行绑卡、400 进线风控查询、D+7 提现，以及查单与短信排障 | [10 个高频问答及其他接入问题](references/faq.md) |
| 解约/取消订阅 | [关闭订阅](references/subscription-stop.md) |
| 只关闭一期 | [账单终止](references/bill-stop.md) |
| 退款与查退款 | [退款](references/refund.md)、[退款查询](references/refund-query.md)、[错误码排查](references/refund-errors.md) |
| 商户短信发送后上送日志 | [短信日志](references/sms-send-record.md) |
| 五类后台推送 | [绑卡](references/notify-bind-card.md)、[代扣](references/notify-deduction.md)、[出账](references/notify-bill-release.md)、[退款](references/notify-refund.md)、[ICS](references/notify-ics-refund.md) |
| 完整DTO/嵌套字段/同名字段差异 | 目标页及[完整目录](references/field-catalog.md)对应方向 |
| Go、C#、Node.js、Java、PHP、Python 代码 | [语言选择与方法映射](references/language-support.md)，Go、C#、Node.js 的入口和回调见该页，其他语言另读对应[Java](references/java-integration.md)/[PHP](references/php-integration.md)/[Python](references/python-integration.md)接入页 |
| 签验或传输排障 | [签验与传输](references/protocol-and-crypto.md)、[Java证据](references/java-demo-evidence.md) |
| 响应金额是裸小数、解析或验签失败 | [响应金额与验签排障](references/response-decimals-and-signatures.md) |
| 来源请求头与版本标识 | [默认请求头策略](references/shared-request-header-policy.md) |
| 重复/乱序通知和查单补偿 | [通知传输](references/notify-transport.md)、[状态与幂等](references/state-and-idempotency.md) |
| 来源与升级 | [来源索引](references/source-index.md)、[版本](references/skill-version-policy.md) |

按用户选择的语言生成代码，语言未知时结合项目技术栈判断；六种语言各有完整独立Demo，Java以Java8为基线并验证JDK 8/11/17/21，原Java示例证据范围见语言选择页。代码生成保留调用方流水、日期、金额、原单定位键和项目身份；非法值报错，不截断或重新生成替代。字段目录中的[]表示数组元素，DTO展示标题不是wire字段。模板管理接口和第15项存量绑卡用户上送不实现；开通使用已有template_id，第13项出账推送和第16项短信日志仍保留。

生成接入示例时，一个接口一个文件，接口文件名带Demo，工具类/文件带Util，通知带Asyn。每个场景在接口文件内展开参数、字段来源、具名调用和实际返回分支，写明用途和下一步。Java每个接口类有public static void main；PHP文件直接运行；Python文件有main及__name__入口，同时支持直接文件与模块启动。Go 按接口拆分命令包，C# 用 .NET 10 文件应用，Node.js 直接运行对应的 JS 文件。公共签验和传输放util，异步公共工具带Asyn（如AsynNotifyUtil/asyn_notify_util），运行协议与版本资料放api_data；测试样例只放test_data，不把运行规则标成测试数据。业务步骤不隐藏在通用分发器或自动填参中。PHP不设src；各语言不保留重复examples层、通用流程或测试夹具作为接入入口。

配置名称沿用原Java包：PRI_KEY、SYS_PUB_KEY、appId、projectNo、templateId、huifuId、host，注意大小写；原包使用常量，当前Demo通过同名环境变量读取，不新增另一套名称。appId对应公共sys_id，huifuId不覆盖sys_id；密钥值是PEM或Base64 DER内容，host是主机名。默认离线，真实请求显式加--live和--request；真实业务参数不使用合成值兜底。

Demo不引入数据库、账本、重放服务或数据库配置。通知工具负责验签和路由，由调用方提供业务处理函数；仅在业务函数明确返回true后生成ACK。生产业务函数负责原单关联、金额、幂等和持久化，不能将离线示例返回true视作完成入账。具体语言入口见语言接入页。

KAC是独立产品协议。使用本 Skill 的 HTTP 传输和签验规则，不套用斗拱SDK、成功码或通知ACK。开通返回agreement_url或resp_code成功不等于绑卡或支付成功。同步响应对data排序验签；后台推送对表单解析后的resp_data原字符串验签；持久化成功后才返回RECV_ORD_ID前缀。

同步响应的裸小数金额需精确解析，按原Java规则验完整data后保留服务端字段及类型，不转换金额或执行返回字段强校验；不要用float/double、验签前改类型或跳过验签。收到成功码但验签失败仍是未可信响应，不能宣称端到端调用成功；排障读取上表的响应金额参考。

所有主动请求默认附加`jpt-x-skill-source: hfss/1.1.1`，由公共请求层统一设置，不能遗漏查询或短信日志等接口。同时必带`jpt-x-skill-huifu_id`，原样取本次外层公共参数`sys_id`，两者必须一致且无独立覆盖配置。显式来源配置按请求头策略原样透传；来源标识仅放HTTP头，不写入data或参与业务签名。

商户在每期扣款前确认短信实际发送成功，再按当期 `bill_no` 上报。短信请求只用接口表中的 8 个字段，保留 `status=S` 校验，不要求本地回执编号。绑卡成功只确认授权，扣款按账单计划执行。退款不自动关闭订阅，单次扣款失败后，仍按多期账单状态和后续扣款结果处理。状态和退款跨通知关联读取状态参考，不能只按账单号永久去重。

开通/退款custom_notify_url交易异步与五类后台推送分开。资料未确定的传输不猜测；按已确认的接口规范实现，并通过查询核实结果，在交付中标出受影响路径。开通按现行开通页生成，旧版 T44/R9 已移除。原Java示例额外发送的两个trx字段均不在 Demo 中提供，不提供扩展或透传入口。不能用已排除的第15项迁移接口字段表补充开通参数。

请求参数按最新文档严格校验；同步响应验签后返回完整解析数据，不执行必填、类型、长度、日期、金额或请求一致性强校验，不强制转换金额。通知与交易异步字段表也不执行强校验；通知入账仍保留签名、项目/原单关联、金额和幂等检查。

本Skill不依赖另一个Skill或原始DOCX才能使用。独立Demo是可选实现参考；没提供Demo时按这里的协议与字段定义生成代码。真实调用需要实际项目配置和对应授权；生成/测试代码使用合成资料，不把示例凭据写入成品。

| 项目 | 口径 |
| --- | --- |
| Skill 版本 | `1.1.1` |
| 覆盖 | 9主动接口、5类推送、开通/退款2类交易异步字段 |
