# References 索引

`apm-performance-analysis` skill 的参考文档。SKILL.md 已引用这些文档，按需查阅即可。

## 文档清单

| 文件 | 用途 | 何时查阅 |
|------|------|---------|
| `credential_guide.md` | 凭证配置步骤、环境变量、安全强制规则 | 凭证缺失或需引导用户配置时 |
| `interaction_guide.md` | 工具调用交互规范（三种场景）与工具列表展示格式 | 调用工具前确认功能与参数时 |
| `cloud_api_guide.md` | `SendMCPMessage` 接口结构、Endpoint、参数格式、错误码 | **每次**构造调用前 |
| `error_log_guide.md` | 错误日志格式、排错指引、服务角色授权失败处理 | 调用失败或需要排查时 |
| `mobile_compat_guide.md` | 移动端兼容强制规则（禁止创建/删除文件、数据直接处理） | 移动端使用或产出数据展示时 |

## 最小执行路径

```
用户请求
  ├─ 凭证检查（references/credential_guide.md）
  ├─ 连通性验证 ── python scripts/apm_mcp_client.py ping
  ├─ 工具发现 ──── python scripts/apm_mcp_client.py list-tools --output json
  ├─ 交互确认 ──── references/interaction_guide.md
  └─ 工具调用 ──── python scripts/apm_mcp_client.py call-tool --name <name> --args '{...}'
         ├─ 成功 → 解析结果，给出性能分析建议
         └─ 失败 → references/error_log_guide.md 分类应对
```

## 强制约束速查

1. **先确认再调用**：未确认工具功能和参数前不得直接调用
2. **凭证只走环境变量**：禁止硬编码密钥，不使用 `.env` 文件，不在对话中回显明文
3. **密钥不入日志**：错误日志权限 `600`，不记录任何密钥值
4. **移动端零弹窗**：不创建临时文件、不执行删除命令，数据在对话中直接展示
5. **上下文优先**：已有信息优先复用，避免重复询问用户
6. **Region 区分**：客户端 Region 固定 `ap-guangzhou`；查询地域由工具参数 `region` 决定
