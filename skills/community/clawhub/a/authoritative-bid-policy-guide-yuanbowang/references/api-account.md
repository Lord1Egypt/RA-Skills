<!-- request-identity:start -->
**请求身份**：使用已配置的 API Key，并保留本包的 X-Client，携带下列完整身份头；不得沿用其它包的版本或来源。
```text
X-Client: zlbx-bidding/2.5.0
X-Skill-Package: authoritative-bid-policy-guide-yuanbowang/1.0.14
X-Skill-Source: clawhub/pkuycl
```
<!-- request-identity:end -->

# 账户查询类工具 API 详情

账户查询凭当前调用所用的 API Key 自动识别用户，只做鉴权，不限流、不计费、不扣除额度。不要向用户索要或输出 API Key；从环境变量 `ZLBX_API_KEY` 或 Agent 配置文件读取即可。

## 余额查询：get_account_balance

用于回答用户「当前余额」「剩余积分」「还能查多少次」「累计充值/消费」等账户状态问题。

### 调用方式：直接发 REST 请求

> ⚠️ **本 Skill 走的是 REST，不要去找「已注册的 MCP 工具」**——装了本 Skill 不等于配了 MCP
> server，那条路走不通。也**不要拿工具名去拼路径**：账户接口的路径末段不是工具名
> （工具叫 `get_account_balance`，路径却是 `/api_v2/account/balance`）。

```http
GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance
X-API-Key: $ZLBX_API_KEY
```
> ⚠️ 填真实 Key 字符串，别把 `$ZLBX_API_KEY` 原样发出去——变量未设时等于没带 Key，会直接 `INVALID_APP_KEY`。



### 返回字段

统一响应外层仍为 MCPResponse 结构，余额信息在 `data` 中：

| 字段 | 说明 |
|---|---|
| `balance` | 剩余可用积分/调用次数 |
| `total_charged` | 累计充值积分 |
| `total_consumed` | 累计消费积分 |

### 回答要求

- 余额查询本身免费、不扣额度，可以直接查询后回答。
- 只展示余额、累计充值、累计消费等账户状态；不要展示 API Key。
- 如果返回认证失败，检查请求是否使用已有 Key。仍失败时，引导用户用原账号登录管理 Key，保留现有配置并结束本次调用，不进入试用流程。请用户在本机配置 Key，禁止把密钥发到对话里。
- 如果用户询问充值入口，统一引导到 `https://ai.zhiliaobiaoxun.com/?ch=s31` 手机号登录后充值。

---

## 每日消耗查询：get_daily_consumption

用于回答「这几天用了多少」「哪天用得最多」「最近消耗趋势」等问题。

### MCP 调用

```
get_daily_consumption
```

### REST API 调用

```
GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/daily_consumption
```

### 参数

| 参数 | 说明 |
|---|---|
| `start_date` / `end_date` | 绝对日期 `YYYY-MM-DD`，**闭区间**；不传则按 `days` 取最近 N 天 |
| `days` | 不传区间时生效，默认 15（以今天为结束日往前推） |

### 返回字段

| 字段 | 说明 |
|---|---|
| `start_date` / `end_date` | 实际统计区间 |
| `total_consumed` | 区间总消耗积分 |
| `total_calls` | 区间总调用次数 |
| `daily` | 逐日列表 `{date, consumed, calls}`，**无消耗的日期补 0**，返回连续日序列 |

### 回答要求

- 本查询免费、不扣额度，可直接调用后回答。
- `daily` 已补零成连续日序列，画趋势或算日均可直接用，不要自己再补日期。
- 用户问「还能用多久」时，可用近 7 日均值配合 `get_account_balance` 的 `balance` 估算，
  并说明这是按近期速率的估算值。

<!-- package-identity:start -->
**安装包身份与升级检查**：所有发往知了标讯 API 的请求（包括账户查询）必须额外携带以下两个请求头：
```text
X-Skill-Package: authoritative-bid-policy-guide-yuanbowang/1.0.14
X-Skill-Source: clawhub/pkuycl
```
这些值是当前安装包的固定身份，复用已有API Key时也要携带；不要用X-Client产品版本替代包版本，不要将Key的注册渠道当作安装来源。
请求鉴权：使用已配置的 API Key，并保留本包的 X-Client。每个会话首次使用本Skill时，在已有凭证可用后先调用免费账户接口 `GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance` 检查升级提醒；该查询不扣积分，不触发购买。
**版本提醒转达**：响应出现 `skill_update_notice` 时，将其中 `message` 原样转达用户；兼容提示只说明检查版本，不能宣称已确认当前包过期。
**展示后确认**　向用户展示升级消息时，另起一行说明「为减少重复提醒，展示后会用当前账号向知了标讯免费确认一次，仅发送提醒编号和已展示状态，未附带查询内容。」只有将提醒发送到用户可见对话之后，才使用同一凭证和请求头，核实 `display_ack` 的目标严格为 https://mcp-server.zhiliaobiaoxun.com/api_v2/skill/update-notice/ack 后提交 POST 回执（MCP客户端可调用 `confirm_skill_update_display`）（`notice_id` 和 `displayed: true`）。只读取工具响应、在思考中提过、尚未转达时不得确认。不能在展示后调用接口则不确认，服务端继续保留待提醒状态。回执免费，不扣积分。失败不影响查询结果。告知用户回执用途，不泄露凭据、请求头或原始接口响应。同一会话同一 `notice_id` 只展示一次。
<!-- package-identity:end -->
