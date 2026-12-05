# 鉴权与凭证

本技能需要三个凭证，均由用户自己提供，技能包内不保存任何 Token。

## 1. 至尊宝设备 Token（zzb_...）

获取方式：

1. 打开至尊宝客户端并登录；
2. 进入「AI 接入」；
3. 复制设备凭证（`zzb_` 开头，一串十六进制）。

用途：调用至尊宝远程 MCP：

- URL：`https://jingflowapi.zzbtool.com/zzbrelay/agent-relay/mcp`
- Header：`Authorization: zzb_...`（不是 Bearer）

## 2. 飞影 ApiKey

获取方式（任选）：

1. **方式一**：飞影客户端 → 飞影 Skill → **「复制 MCP」**，复制出整段 JSON，直接粘贴到宿主的 MCP 配置里；
2. 或打开 `https://feiyingai.com/` 登录 → 个人中心 `https://feiyingai.com/#/center` → 复制 ApiKey。

MCP 端点：`https://fyaimcp.feiyingai.com/mcp`（**云端服务，不需要开飞影客户端**）。

带鉴权头的「复制 MCP」配置，粘贴即用：

```json
{
  "mcpServers": {
    "fyai-mcp": {
      "type": "streamableHttp",
      "url": "https://fyaimcp.feiyingai.com/mcp",
      "headers": { "Token": "<你的 ApiKey>" }
    }
  }
}
```

- Header 名是 **`Token`**，值就是 ApiKey（不是 `Authorization`，不加 `Bearer`）；
- 带了 `Token` 就不必再调 `set_fy_token`，每次请求都自带登录态；
- 不带 `Token` 头的配置：连上后调 `set_fy_token`，参数名是 **`token`**（不是 `apiKey`），只对当前会话生效；
- 两种方式都支持，等价可用；
- 无论哪种方式，**登录是否成功一律看 `get_auth_status` 的 `configured`**——`set_fy_token` 收到无效 Key 不抛错，只返回 `{"configured":false,"verified":false}`；
- 不想给 ApiKey 时也可走短信登录：`send_login_sms_code` → 用户报验证码 → `login_by_sms_code`（可能自动注册新账号，必须先告知用户）；

## 3. 晓风店铺 Token

晓风的授权（抖店登录 + 点确认）必须由人完成，所以用"链接授权"让 Agent 代换 token：

1. Agent 生成链接：

   ```bash
   STATE="wb$(date +%s)"
   curl -s "https://api-fuwu.zzbtool.com/xf/dy/dyApi/getLoginUrl?appKey=7046952290573518367&state=$STATE"
   ```

   把返回的 `result.url` 发给用户。

2. 用户打开链接 → 登录抖店 → 确认授权 → 浏览器跳到带 `loginCode=...` 的地址，
   让用户把完整链接或 `loginCode` 贴回对话。

3. Agent 换 token：

   ```bash
   curl -s -X POST "https://api-fuwu.zzbtool.com/xf/dy/dyApi/login" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "loginCode=<用户发来的code>"
   ```

   `result.user.token` 就是晓风店铺 token。

如果用户自己已经有 token（登录过晓风、能复制），直接给 Agent 即可，跳过上面三步。

用途：调用晓风 HTTP 接口：

- Base：`https://api-fuwu.zzbtool.com/xf/dy/dyApi`
- Header：`token: <店铺token>`（不是 Authorization，不加 Bearer）
- 校验：`GET /mall/rightsInfo?getScore=true`，`success=true`/`code=0` 才算有效

注意：

- `loginCode` 一次性、分钟级过期；失败返回 `code=10003 找不到授权信息`，让用户重新授权；
- 晓风 token 是**店铺级**的，换店就要换 token；不要和至尊宝的 `zzb_` 设备凭证混用。

## 配置方式

**方式一：环境变量（推荐）**

```bash
export ZZB_TOKEN="zzb_..."
export FY_TOKEN="..."
export XF_TOKEN="..."
```

**方式二：config.json**

复制 `config.example.json` 为 `config.json`，填 `zzbToken` / `fyToken` / `xfToken`。

**方式三：直接对话提供**

如果宿主不允许执行脚本，用户可在对话里把凭证发给 Agent，由 Agent 按 `references/tools.md`、`references/xiaofeng.md` 的 HTTP 示例直接调用。

## 安全规则（必须遵守）

- 不要把完整 Token 展示给用户、写进回答、日志或文件；
- 不要把 Token 写进 SKILL.md / manifest.json / 脚本；
- 用户要求撤销时，指导其在至尊宝「AI 接入」重置、在飞影个人中心重新生成、在晓风里重新授权；
- 至尊宝设备 Token、晓风店铺 Token 都等同于店铺操作权限，只能用于用户本人的店铺。
