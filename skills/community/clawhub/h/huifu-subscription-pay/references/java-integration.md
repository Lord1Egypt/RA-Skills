# Java接入

Java8语法/API基线，class major52；验证JDK 8/11/17/21。每个接口类均有public static void main(String[] args)，可从IDE独立启动。Maven Wrapper package构建，主JAR和lib一起运行。签验使用JCA/JCE，HTTP使用HttpClient5 Classic，JSON使用Jackson Core及独立规范化工具；无数据库依赖。需要Java8时不引入Java11才有的java.net.http.HttpClient。

独立Demo结构为src/main/java/com/huifu/subscription/demo/*Demo.java、util/*Util.java、src/main/resources/api_data/*_data.json。9个主动接口各一个Demo文件，共23个显式业务场景；--list列出当前文件的场景。5类通知各一个AsynDemo文件，各有success、business-failed、invalid-signature场景。CommonAsynDemo提供表单回调适配函数，直接启动显示接入说明；不启动内置服务。

```bash
bin/run.sh BillQueryDemo --scenario waiting
bin/run.sh BillQueryDemo --scenario paid
```

无需统一启动器也可直接运行接口main（Windows将classpath分隔符改成分号）：

```bash
java -cp 'target/java-subscription-pay-1.0.0.jar:target/lib/*' com.huifu.subscription.demo.BillQueryDemo --scenario paid
```

默认离线生成临时密钥和合成返回，不访问网关。真实请求显式提供--live --request /private/request_data.json；请求文件含data及必要的sensitive，不回退到合成参数。控制台展示脱敏副本，调用方变量保留完整已验签响应。

账单查询的三个离线场景共用 query2。默认的 waiting 样例扣了 2.00 元，还剩 `"8.00"`；paid 样例返回 `"0.00"`；refunded 样例省略待核销金额。生成 Java 示例时，把模拟数据放在各自的账单场景中。公共签验工具只处理传入的数据；业务代码用 `client.queryBill(requestData)` 返回的 Map 读取 `wait_charge_amt`。[账单查询取值示例](bill-query.md)

配置仅使用原Java包的七个名称：PRI_KEY、SYS_PUB_KEY、appId、projectNo、templateId、huifuId、host。原包为常量，Demo用同名环境变量；.env.example为说明，不自动加载。密钥是内容而非路径；host为主机名，可带端口，自动使用HTTPS。appId原样放公共sys_id。需要project_no/template_id的接口可从实际projectNo/templateId配置补充，调用方显式值优先；其他必填项缺失时报错。

所有请求通过SubscriptionClientUtil统一发送，默认附加jpt-x-skill-source: hfss/1.0.0和jpt-x-skill-huifu_id，后者原样取本次信封sys_id，即appId。huifuId用于通知身份核对，不覆盖此头。可选程序参数skillSource（Python为skill_source）仅覆盖来源标识；不增加环境变量。TransportUtil必须将全部头交给真实HTTP层。见[请求头策略](shared-request-header-policy.md)。

字段与方法见[语言映射](language-support.md)。请求按文档严格校验；金额、日期、流水保持String。对象键按UTF-16递归排序，对象null省略、列表null保留；空对象与空数组区分。敏感字段使用平台公钥RSA PKCS1 v1.5加密，签名使用SHA256WithRSA。完整算法及固定向量见[协议](protocol-and-crypto.md)，不能用默认JSON序列化替代规范化工具。

同步响应以精确十进制表示裸小数，按原Java规范化完整data后验签；不经过float/double。验签成功返回完整解析数据，不执行响应字段表、金额转换或请求一致性强校验。通知先对一次表单解码后的resp_data原字符串验签，后解析和路由；不执行通知字段表校验。

AsynDemo.receive接收业务处理函数，CommonAsynDemo接收框架已经解码的表单。只有业务函数明确返回true才生成RECV_ORD_ID前缀ACK；验签失败、业务异常或返回false均不成功ACK。业务函数负责项目/原单关联、金额、幂等及持久化，Demo不内置数据库或重放服务。离线成功场景仅演示回调顺序，不代表已入账；ACK摘要不能替代业务幂等。实际接入用已有业务服务。

HTTP保留TLS证书和主机校验、超时和响应大小限制；禁止重定向与自动资金重试。custom_notify_url两类交易异步的传输协议未明确，暂不生成接收实现，使用查询补偿。浏览器回跳、ACK及受理成功均不能确认支付成功。

Skill可独立指导代码生成，不要求存在Demo或另一语言运行时。本项目Demo为资料适配示例，不声称官方SDK；原Java包仅7个主动调用证据，当前9接口需区分。本地密码学和HTTPS测试不等于真实网关联调。
