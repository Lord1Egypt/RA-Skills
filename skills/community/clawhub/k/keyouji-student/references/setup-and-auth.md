# 课游记学生端安装与鉴权指引（Setup & Authentication）

> **安全红线**：严禁让学生或家长在聊天框发送 `KEYOUJI_API_KEY`。所有密钥配置均由用户本人在本地宿主或环境变量中完成。

## 1. 在课游记学生端 Web 或 App 创建 API Key

1. 登录课游记学生账号（国内版与国际版均使用统一官方站点）：
   - **网页端（国内版）**：`https://www.keyouji.com/cn`（登录后进入学习工作台 `https://www.keyouji.com`）
   - **网页端（国际版）**：`https://www.keyouji.com/intl`（登录后进入学习工作台 `https://www.keyouji.com`）
   - **移动 App（iOS / Android / 鸿蒙）**：打开课游记学生端 App 并登录。
2. 进入 **个人设置 → API Key**。
3. 点击 **创建 API Key**：
   - 输入名称（例如 `我的学习助手`）并选择有效期。
   - 按需勾选权限范围（`scopes`）：
     - `read`（默认必选）：查询我的课程、学习进度、班级任务、薄弱知识点与错题本汇总。
     - `generate`（默认不勾选，按需开启）：允许上传本地学习资料并触发 AI 互动课程生成（会消耗学生账号建课点数，开启前页面会提示风险）。
4. 创建成功后完整密钥（前缀为 `kyj_stu_...`）仅展示一次，可直接复制或使用设置页提供的 **Claude Code / OpenClaw** 配置片段保存；若需停用，可随时在同一页面一键撤销。

## 2. 环境变量说明

| 变量名            | 是否必填 | 说明                                                                                                           |
| ----------------- | -------- | -------------------------------------------------------------------------------------------------------------- |
| `KEYOUJI_API_URL` | 必填     | 默认填 `https://www.keyouji.com`（**不要**在末尾拼接 `/api` 或子路径；如使用定制部署请以设置页展示的地址为准） |
| `KEYOUJI_API_KEY` | 必填     | 学生个人 API Key（前缀 `kyj_stu_...`，不可与教师端 Key 混用）                                                  |
| `KEYOUJI_LOCALE`  | 可选     | 请求语言代码，如 `zh-CN`、`zh-TW`、`en-US`                                                                     |
| `MCP_TRANSPORT`   | 可选     | 传输方式：`stdio`（默认）或 `http`（等价于 `--http`）                                                          |
| `MCP_HOST`        | 可选     | HTTP 回环监听地址，默认 `127.0.0.1`（仅允许本机回环地址）                                                      |
| `MCP_PORT`        | 可选     | HTTP 回环监听端口，默认 `3101`（已与教师端默认 `3100` 错开）                                                   |

> 国内版（`cn`）与国际版（`intl`）账号市场由服务端按 API Key 所属账号自动判定，均连接 `https://www.keyouji.com`，无需更换其他域名。

## 3. 各主流宿主配置示例

### 方式 A：OpenClaw（ClawHub / 工作台）

1. 安装学生端技能：
   ```bash
   clawhub install keyouji-student
   ```
2. 在 OpenClaw 的 MCP 配置中加入 `keyouji-student`：
   ```json
   {
     "mcpServers": {
       "keyouji-student": {
         "command": "npx",
         "args": ["-y", "@keyouji/student-mcp@1"],
         "env": {
           "KEYOUJI_API_URL": "https://www.keyouji.com",
           "KEYOUJI_API_KEY": "<YOUR_STUDENT_API_KEY>",
           "KEYOUJI_LOCALE": "zh-CN"
         }
       }
     }
   }
   ```

### 方式 B：Claude Code

在项目 `.mcp.json` 或用户 `~/.claude.json` 中配置（也可直接从课游记学生端 Web/App 设置页一键复制）：

```json
{
  "mcpServers": {
    "keyouji-student": {
      "command": "npx",
      "args": ["-y", "@keyouji/student-mcp@1"],
      "env": {
        "KEYOUJI_API_URL": "https://www.keyouji.com",
        "KEYOUJI_API_KEY": "<YOUR_STUDENT_API_KEY>"
      }
    }
  }
}
```

### 方式 C：Codex / Cursor / 本地 HTTP 回环模式

若宿主通过本地 Streamable HTTP 接入，仅允许监听本机回环地址（默认 `127.0.0.1:3101`，已与教师端默认的 `3100` 端口错开）：

```bash
KEYOUJI_API_URL="https://www.keyouji.com" \
KEYOUJI_API_KEY="<YOUR_STUDENT_API_KEY>" \
npx -y @keyouji/student-mcp@1 --http
```

- **MCP 接入端点（Streamable HTTP）**：`http://127.0.0.1:3101/mcp`
- **健康检查地址**：`http://127.0.0.1:3101/health`
- 如默认端口被其他本地服务占用，可通过 `MCP_PORT=3102` 切换端口（非本机 Host 请求会被自动拒绝）。

## 4. 连通性自检

配置完成后刷新或重启宿主 MCP 列表，调用 `get_student_context` 验证：

- 能正常返回 `market`、`scopes`、`available_curriculums` 与 `quota` 即说明接入成功；
- 若出现 401/403 或启动失败，请查阅 [常见排错速查表](troubleshooting.md)。
