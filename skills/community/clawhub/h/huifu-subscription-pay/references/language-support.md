# 订阅支付语言与方法映射

先按业务目标选接口，再选用项目对应语言。独立 Demo 覆盖 9 个主动接口的 23 个业务场景及 5 类后台推送，每类推送有成功、业务失败和验签失败三个场景。使用 Skill 生成项目时可直接按协议实现，无需下载 Demo 或安装其他语言运行时。

| 语言 | 运行环境和接入说明 | 单期已扣款示例，在对应 Demo 根目录执行 |
| --- | --- | --- |
| Java | [Java 接入](java-integration.md)，Java 8 基线，验证 JDK 8/11/17/21 | `bin/run.sh BillQueryDemo --scenario paid` |
| PHP | [PHP 接入](php-integration.md) | `php demo/BillQueryDemo.php --scenario paid` |
| Python | [Python 接入](python-integration.md) | `python demo/bill_query_demo.py --scenario paid` |
| Go | Go 1.22+，每个接口一个命令包 | `go run ./demo/bill-query --scenario paid` |
| C# | .NET 10 SDK，文件应用引用 `util/SubscriptionUtil.csproj` | `dotnet run --file demo/BillQueryDemo.cs -- --scenario paid` |
| Node.js | Node.js 22+，CommonJS | `node demo/BillQueryDemo.js --scenario paid` |

## 方法映射

方法名是项目适配层约定。路径、字段及条件以各业务页为准。原 Java 包有 [7 个直接调用证据](java-demo-evidence.md)，独立 Demo 为按资料实现的示例，不能据此推断存在官方 SDK。

| 接口页 | Java / PHP / Node.js | Python | Go / C# |
| --- | --- | --- | --- |
| subscription-open | openSubscription | open_subscription | OpenSubscription |
| subscription-query | querySubscription | query_subscription | QuerySubscription |
| multiperiod-query | queryMultiperiod | query_multiperiod | QueryMultiperiod |
| bill-query | queryBill | query_bill | QueryBill |
| subscription-stop | stopSubscription | stop_subscription | StopSubscription |
| bill-stop | stopBill | stop_bill | StopBill |
| refund | refund | refund | Refund |
| refund-query | queryRefund | query_refund | QueryRefund |
| sms-send-record | recordSms | record_sms | RecordSms |

## Go、C# 和 Node.js 接入

三个版本只依赖各自运行时和标准库。请求示例与业务分支写在对应的 `demo` 文件，公共签验、请求校验和 HTTP 放在 `util`。Go 和 C# 构建时嵌入 `api_data`，Node.js 按模块相对路径读取。

| 语言 | 请求及验签后取值 | 接收推送 |
| --- | --- | --- |
| Go | `data, err := client.QueryBill(request)`。先检查错误，再从 `data["wait_charge_amt"]` 读取字符串。用 `json.Decoder.UseNumber` 保留数字原文 | `demo.ProcessAsynResult(respData, sign, business)`，回调为 `func(util.Data) bool` |
| C# | `var data = await client.QueryBill(request)`。用 `data.Text("wait_charge_amt")` 取字符串，用 `JsonElement.GetRawText()` 保留裸数字 | `await CommonAsynDemo.ProcessAsynResult(respData, sign, business)`，回调为 `Func<JsonElement, Task<bool>>` |
| Node.js | `const data = await client.queryBill(request)`。直接读 `data.wait_charge_amt`。按 `JSON.parse` 的 `context.source` 构造精确数字对象，禁止使用已舍入的数值 | `await processAsynResult(form, business)`，等待业务函数明确返回 `true` |

将示例参数换成 `--list` 可查看场景。默认使用临时密钥离线演练。真实请求需显式提供 `--live --request /private/request_data.json`，文件内的 `data` 完整替换离线参数。开通可从 `projectNo`、`templateId` 补入未提供的项目和模板号。敏感明文放顶层 `sensitive`，密文放 `data`，同名字段不得并存。

短信发送由商户业务系统负责。确认实际发送成功后，按[短信日志接口](sms-send-record.md)的 8 个请求字段上报，`status` 填 `S`。生成代码时无需本地回执编号，也不要增加额外的业务必填参数。手机号可由 `sensitive.user_mobile_rsa` 传入供客户端加密，或在 `data.user_mobile_rsa` 提供已有密文。

## 共同规则

- 采用[签验传输](protocol-and-crypto.md)和[默认来源头](shared-request-header-policy.md)。请求金额、日期和流水保留字符串。默认发送 `jpt-x-skill-source: hfss/1.1.1`，`jpt-x-skill-huifu_id` 取同次外层 `sys_id` 原值。
- 使用[固定规范化向量](canonical-json-vectors.md)核对 UTF-8 字节。同步验签后保留完整解析数据，不执行字段表校验、金额转换或请求一致性检查。单期账单待核销金额缺失或 null 时保留未知。
- [后台推送](notify-transport.md)按表单解码一次的原字符串验签。业务方法负责[状态、身份、金额、幂等和持久化](state-and-idempotency.md)，处理成功后才能返回 ACK。开通和退款的交易异步传输仍待确认，先通过查询补偿。
- 业务文件带 Demo，通知带 Asyn，工具带 Util。维护测试与合成向量由仓库单独保存。示例不包含数据库。在线资料见[来源索引](source-index.md)。
