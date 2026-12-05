# 来源、许可与独立维护

本技能由周鹏独立整理，结合公开技能的方法与项目排障经验，用中文重新组织为自包含工作流工程指南。不代表n8n或社区作者背书，不替代目标版本的官方schema和运行证据。

- [n8n官方技能](https://github.com/n8n-io/skills)：参考生命周期、节点配置、数据流、错误和验证主题；Apache-2.0，n8n GmbH及贡献者。附[许可副本](license-n8n-official.txt)。
- [社区n8n技能](https://github.com/czlonkowski/n8n-skills)：参考架构模式、原生节点优先、表达式、MCP能力发现及验证分层方法；MIT，Romuald Członkowski及贡献者。附[许可副本](license-n8n-community.txt)。
- 本项目经验仅保留通用失败模式与验证方法。脚本与示例为本项目编写；未打包社区执行钩子、原始公司工作流、密钥、内部地址、设备目录或业务期限。

核验日期2026-10-26，固定提交见[来源提交记录](../assets/source-records.json)。本项目原创内容采用MIT；第三方权利及许可仍由原作者保留。

## 目标版本资料

- [n8n表达式与数据节点](https://docs.n8n.io/code/expressions/)
- [Respond to Webhook](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.respondtowebhook/)
- [n8n Code节点](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/)
- [n8n Data Tables](https://docs.n8n.io/data/data-tables/)
- [WorkBuddy技能结构与元数据](https://open.workbuddy.cn/en/docs/skill)

这些外部链接供查证，不是安装或运行本技能的前置依赖。文档更新后以实际实例版本证据重新核对。


2026-11-13补充：按上述官方HTTP Request、Code与Webhook文档复核1.2.0经验整理；仅迁移通用测试方法，不移植FastGPT节点schema、公司接口或share协议。此次未验证目标实例节点schema或实际执行。
