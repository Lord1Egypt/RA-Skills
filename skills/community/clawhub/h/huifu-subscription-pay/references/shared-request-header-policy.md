# 订阅支付请求头策略

所有9个主动接口统一附加来源头和系统标识头，包括开通、各类查询、终止、退款和短信日志。生成任何语言的接入代码时，都在公共HTTP请求链路设置这两个头，不能依赖调用方逐接口手动补头。

```http
Content-Type: application/json; charset=UTF-8
jpt-x-skill-source: hfss/1.1.1
jpt-x-skill-huifu_id: <本次请求外层sys_id的原值>
```

`jpt-x-skill-huifu_id`严格取同一次请求的外层公共参数`sys_id`（环境变量 appId），与JSON信封值完全相同。保留大小写和前导零，不做trim或数字转换；不取data中的字段、project_no、product_id或通知huifu_id。无独立环境变量/覆盖配置，不能用固定示例ID。头名保留下划线。sys_id为空、超过32字节、含控制字符/非ASCII或首尾空白时在发送前报错，不截断、不编码替换。此头同样是项目约定，不作为原文新增业务字段。

`hfss`表示订阅Skill来源，版本跟随`huifu-subscription-pay`。这是用户明确要求的项目统一来源约定，默认启用；不依赖KAC原始文档是否列出该自定义头。不要借用支付的hfps或商户进件的hfms作为订阅默认标识。

先读取显式的来源配置，Go 和 C# 使用 `SkillSource`，Python 使用 `skill_source`，其他语言使用 `skillSource`。未提供时使用随包 `api_data/version_data.json` 生成默认值。正常使用无需配置任何来源变量即可携带`hfss/1.1.1`。程序参数未设置才用默认值；显式空串、控制字符、非ASCII或首尾空白直接报错，不忽略错误配置。

显式配置的来源头按约定值原样透传，不改大小写、不追加sys_id、不重复追加默认值。多个Skill参与而业务需要组合来源时，通过显式配置传入约定的组合值；不要根据仓库里安装了哪些Skill自动拼接。HTTP请求只包含一个来源头。

两个头名仅属于HTTP Header，不新增到外层JSON信封或data，不参与业务签名；原有公共sys_id仍保留在信封。两个追踪头不替代SDK版本。当前Demo是独立KAC实现，不伪造其他产品官方SDK的sdk_version或jpt-sdk_version。平台推送、浏览器回跳及通知ACK沿用各自协议，不要求远端带这两个追踪头。

公共客户端在发送前校验来源和系统标识，统一从同一份信封构造请求头。Go 用 net/http，C# 用 HttpClient，Node.js 用 node:https。自定义传输必须完整发送这两个头，禁止遗漏、覆盖或大小写不同的重复头。

版本元数据由仓库manifest生成并随Demo打包，运行时不读取仓库维护目录。升级时同步默认标识、Skill规范与版本元数据，通过一致性检查及全部9接口的HTTP请求实测。

Demo沿用原Java配置名：huifuId用于核对通知中的预期商户身份，和出站头取值无关；出站系统标识始终使用appId对应的公共sys_id。不新增来源或系统标识头的环境变量。

仅使用Skill生成独立项目时，在项目内生成版本常量或本地配置，默认值仍为`hfss/1.1.1`。上述路径是可选Demo布局，不是Skill包自带文件；不要求运行时存在维护者manifest。需要文件时可生成`{"skill":"huifu-subscription-pay","version":"1.1.1","source_prefix":"hfss"}`，由公共配置层拼出默认头。

Skill 及六种语言 Demo 的当前版本为 `1.1.1`，默认来源为 `hfss/1.1.1`。来源配置的显式覆盖只影响来源头，不影响系统标识头取值。
