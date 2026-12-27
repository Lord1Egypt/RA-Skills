# 企雀医美系统-AI助手升级说明

ClawHub 原条目保留 slug `qique-yimei`，本版导入后的 Skill 名称为 `qique-employee`。使用企雀正式员工安装包中的 `2026.11.06.2` 文档。`skill-version.json` 记录两份官方文档的文件大小和 SHA-256。

## 升级已有安装

在原导入位置替换整个 Skill 目录。如果使用方只支持逐文件覆盖，先清除旧目录中的 `config/`、`references/` 和单独保存的旧版静态签名配置，再导入新版文档。让 AI 工具重新加载 Skill 或开启新对话。配套服务暂不可用时，按《安装指南》诊断。禁止回退到旧版静态签名接口。

## 连接企雀

配套服务在 Windows 10/11 64 位上运行，要求 Chrome 120+ 和支持本地 stdio MCP 的 AI 工具。已有配套安装时，按 [安装指南](INSTALL.md) 检查现有服务、连接及员工授权。首次安装或升级配套服务时，从同次发布下载下面两个 ZIP，解压到同一个目录并运行员工包自带的安装器。员工需在 Chrome 登录企雀，由管理员开启「AI MCP操控」。

- [企雀员工 Skill 与本机 MCP 服务](https://media.3lfamily.com/app/qiqueSoftware/qique-employee-skill.zip)
- [企雀 AI 助手 Chrome 扩展与网页控制服务](https://media.3lfamily.com/app/qiqueSoftware/qique-ai-assistant-chrome.zip)
