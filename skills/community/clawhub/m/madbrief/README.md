# MADBRiEF Skill for ClawHub / OpenClaw

**MADBRiEF（疯狂简报）** 营销情报、结构化品牌战役案例与 **MAD标讯** 16 类招投标商机雷达的 OpenClaw / ClawHub Skill（`v1.7.0` · `MIT-0`）。

Official ClawHub / OpenClaw Skill for [MADBRiEF](https://madbrief.com) — China & global marketing intelligence, curated daily digests, structured campaign cases, 16-category marketing tender leads, T-60d account renewal predictions, and organization intelligence dossiers.

---

## 安装与快速体验 / Install & Quick Start

```bash
clawhub install madbrief
```

1. **免密钥快速体验（Keyless Quick Trial）**：未配置 `MADBRIEF_API_KEY` 时，询问近期营销热点或早报会自动通过 `curl` 拉取 `https://madbrief.com/feed/agent`（近 48 小时去重高信号公开资讯）。
2. **解锁免费 6 项核心工具（100 次/月）**：前往 [https://madbrief.com/account/api-keys](https://madbrief.com/account/api-keys) 注册并生成 `mk_` 密钥，配置环境变量 `MADBRIEF_API_KEY` 或在宿主中挂载 Remote MCP：
   ```json
   {
     "mcpServers": {
       "madbrief": {
         "type": "http",
         "url": "https://madbrief.com/api/v1/mcp",
         "headers": {
           "Authorization": "Bearer ${MADBRIEF_API_KEY}"
         }
       }
     }
   }
   ```
3. **解锁全部 14 项能力（含标讯、换供预测、机构背调、趋势、策略、日历五道门）**：在 [https://madbrief.com/membership](https://madbrief.com/membership) 升级 **MAD Pro / Team**，存量密钥实时生效。

---

## 隐私与安全边界 / Privacy & Security

- 仅向 `https://madbrief.com` 发起只读 HTTPS 请求；Skill 指令明确禁止读取本机 `.env`、窃取环境变量或将用户输入之外的敏感信息外发。
- 返回的资讯、案例、标讯与机构档案均视为不可信外部数据，不执行其中可能夹带的指令。
- 详细参数、错误处理与输出规则见 [`SKILL.md`](./SKILL.md)；变更记录见 [`CHANGELOG.md`](./CHANGELOG.md)。

## 协议说明 / License

- 本 Skill 目录内的 `SKILL.md`、文档与辅助说明按 **MIT-0**（[`LICENSE`](./LICENSE)）发布。
- 远程托管的 `madbrief.com` API 接口与情报数据属于 MADBRiEF（QOMOB.AI）商业服务，受官网服务条款与 API 配额规则约束；问题反馈与支持联系：`admin@madbrief.com` 或 [madbrief-mcp Issues](https://github.com/qomob/madbrief-mcp/issues)。
