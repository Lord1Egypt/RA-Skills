# 多客户端接入

模板中的服务名是 `zzb-desktop-agent`。默认地址为 `https://jingflowapi.zzbtool.com/zzbrelay/agent-relay/mcp`。如果小尊宝复制出的 URL 不同，以自己的客户端为准。以下模板**选一个**，合并配置时保留已有服务，不要覆盖整个配置文件。

| 客户端 | 模板 | 如何填写鉴权 |
| --- | --- | --- |
| Cursor 等支持远程 HTTP 的客户端 | `mcp.json` | 在私有 MCP 设置中，将占位符替换为复制出的 `headers.Authorization` 原值。若通过表单添加，选择 HTTP，分别填写 URL 和请求头。 |
| Claude Code | `mcp.claude-code.json` | 使用 HTTP 配置；让启动 Claude Code 的进程获得环境变量 `ZZB_MCP_DEVICE_TOKEN`。模板从该变量读取请求头。 |
| Codex | `mcp.codex.toml` | 把服务段合并进用户的 `.codex/config.toml`，并向 Codex 进程提供同名环境变量。模板映射原始 `Authorization` 头，不使用 Bearer 模式。 |
| DeepSeek 的 MCP 宿主 | `mcp.deepseek.json` | 按示例包的 JSON 结构提供；不同宿主格式可能不同。若支持自定义 Header，在私有设置中替换占位符；若不支持远程 HTTP 或请求头，此模板不能直接使用。 |

`.env.example` 只是变量名示例，不会自动载入。不要给凭证额外加 `Bearer ` 前缀。配置后重载 MCP 连接；更改进程环境变量时需重启对应 AI 客户端。若凭证已轮换，重新复制并更新私有配置。

**本机模式**：仅限 AI 调用方能访问小尊宝所在电脑的回环地址时使用。将 URL 改为 `http://127.0.0.1:<实际监听端口>/v1/mcp`，鉴权头改用本机桥对应的会员 Token，不使用云端设备凭证。

**排查**：连不上先核对地址、请求头和中继连接状态；能列店但不能查商品，再到小尊宝核对店铺登录及商品管理功能包。不要发送含凭证的配置截图。
