# Release workflow 适配与验收

按[发布流程](../references/release-flow.md)选择工作流，再核对本项目的构建入口、平台、产物和签名配置。

1. 按实际路径和脚本适配缓存、安装、构建和资产 glob。PR 只读，可信发布 job 按需注入写令牌与签名凭据。
2. 检查测试和构建 job 从同一 tag 取版本，并检出同一源码提交。required checks 包含应用承诺的测试。
3. 核对清单与实际资产、签名和摘要。稳定版与预发布的 channel 分别测试。
4. 验证草稿重跑、拒绝覆盖公开版本、旧版补发和预发布的 Latest 指向，以及缺文件、错误哈希和测试失败；随后按[发布验收](../references/release-flow.md#下载说明与发布验收)核对正文、实际下载和升级，记录待验环境。

多应用 release hub、immutable releases 和原生模块交叉架构按项目真实约束适配。已有可用的 workflow 可以沿用。

涉及包型、更新缓存、资产 readiness 或 winget 时，按[发布流程](../references/release-flow.md)选择对应检查。交付引用实际入口和验证结果，复用已有项目记录。
