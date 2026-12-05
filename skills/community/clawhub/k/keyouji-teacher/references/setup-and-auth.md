# 课游记教师端安装与鉴权指引（Setup & Authentication）

> **安全红线**：严禁让教师在聊天框发送 `KEYOUJI_API_KEY`。所有配置均由教师本人在本地客户端或宿主机完成。

## 1. 在课游记教师端创建 API Key

1. 打开课游记官网并登录教师账号：
   - **中国大陆（国内版）**：`https://www.keyouji.com/cn/teachers`（登录后进入教师工作台 `https://www.keyouji.com/teachers`）
   - **海外 / 国际版**：`https://www.keyouji.com/intl/schools`（登录后进入教师工作台 `https://www.keyouji.com/teachers`）
2. 进入右上角 **个人设置 → API Key**。
3. 确认当前所处工作区（个人空间或指定学校空间）后，点击 **创建 API Key**：
   - 填写便于辨识的名称（例如 `OpenClaw 备课助手`）与有效期。
   - 按**最小权限原则**勾选 scopes：
     - `read`（默认必选）：查询班级、学情、教材、课程与资料库。
     - `write`（按需）：课堂加减分、分组、备课保存、推送课程/工具、入班审批。
     - `generate`（按需）：新建 AI 备课课程、目录/课时推荐与触发百宝箱 AI 教学资源异步生成（消耗账号配额）。
     - `destructive`（谨慎勾选）：删除课程/班级/分组/维度/评分项/奖品、移除学生、手动调分、更换灵兽、撤销兑换等高危操作（调用时仍须二次确认并传 `confirm: true`）。
4. 密钥仅在创建成功时完整展示一次（前缀为 `kyj_hgs_...` 或 `kyj_tch_...`），请教师直接复制或点击页面内置的 **Claude Code / OpenClaw** 配置模板保存；如遗失或泄露，可随时在同页面一键撤销。

## 2. 环境变量说明

| 变量名            | 是否必填 | 说明                                                                                                           |
| ----------------- | -------- | -------------------------------------------------------------------------------------------------------------- |
| `KEYOUJI_API_URL` | 必填     | 默认填 `https://www.keyouji.com`（**不要**在末尾加 `/teachers` 或 `/api`；私有化部署请以设置页展示的地址为准） |
| `KEYOUJI_API_KEY` | 必填     | 教师个人 API Key（请以环境变量或本地受保护配置文件存放）                                                       |
| `KEYOUJI_LOCALE`  | 可选     | 请求语言代码，如 `zh-CN`、`zh-TW`、`en-US`                                                                     |
| `MCP_TRANSPORT`   | 可选     | 传输方式：`stdio`（默认）或 `http`（等价于 `--http`）                                                          |
| `MCP_HOST`        | 可选     | HTTP 回环监听地址，默认 `127.0.0.1`（仅允许本机回环地址）                                                      |
| `MCP_PORT`        | 可选     | HTTP 回环监听端口，默认 `3100`                                                                                 |

> 国内版与国际版账号均绑定在 API Key 对应的服务端账号市场与学校合同范围内，无需修改 URL 域名来切换市场。

## 3. 各主流宿主配置示例

### 方式 A：OpenClaw（ClawHub / 工作台）

1. 安装技能：
   ```bash
   clawhub install keyouji-teacher
   ```
2. 在 OpenClaw 的 MCP 配置中添加 `keyouji-teacher` 服务：
   ```json
   {
     "mcpServers": {
       "keyouji-teacher": {
         "command": "npx",
         "args": ["-y", "@keyouji/teacher-mcp@1"],
         "env": {
           "KEYOUJI_API_URL": "https://www.keyouji.com",
           "KEYOUJI_API_KEY": "<YOUR_TEACHER_API_KEY>",
           "KEYOUJI_LOCALE": "zh-CN"
         }
       }
     }
   }
   ```

### 方式 B：Claude Code

在项目 `.mcp.json` 或用户 `~/.claude.json` 中配置（也可直接从课游记教师端设置页一键复制）：

```json
{
  "mcpServers": {
    "keyouji-teacher": {
      "command": "npx",
      "args": ["-y", "@keyouji/teacher-mcp@1"],
      "env": {
        "KEYOUJI_API_URL": "https://www.keyouji.com",
        "KEYOUJI_API_KEY": "<YOUR_TEACHER_API_KEY>"
      }
    }
  }
}
```

### 方式 C：Codex / Cursor / 本地 HTTP 回环模式

若宿主需要通过本地 Streamable HTTP 接入，仅允许监听本机回环地址（默认 `127.0.0.1:3100`）：

```bash
KEYOUJI_API_URL="https://www.keyouji.com" \
KEYOUJI_API_KEY="<YOUR_TEACHER_API_KEY>" \
npx -y @keyouji/teacher-mcp@1 --http
```

- **MCP 接入端点（Streamable HTTP）**：`http://127.0.0.1:3100/mcp`
- **健康检查地址**：`http://127.0.0.1:3100/health`
- 如需更换端口，可设置 `MCP_PORT=3105`（非本机 Host 请求会被自动拒绝）。

## 4. 连通性自检

配置完成后重启或刷新宿主 MCP 列表，执行以下两步验证：

1. 调用 `get_my_info`：确认返回教师账号信息且无 401 错误。
2. 调用 `get_my_context`：核对当前工作区、课程体系与权限范围。

如遇到错误，请直接查阅 [常见排错速查表](troubleshooting.md)。
