---
name: tw-collect
slug: tw-collect
displayName: X/Twitter 推文详情采集
version: 1.0.0
description: X/Twitter（Twitter）推文详情采集工具。当用户给出具体推文链接（x.com/<user>/status/<id>、twitter.com/<user>/status/<id>、x.com/i/web/status/<id> 或裸数字 tweet_id），需要采集推文正文、作者昵称/用户名/ID/认证/粉丝数/简介、发布时间、语言、点赞/转推/回复/引用/收藏/浏览数、媒体列表、是否回复/转推、引用推文、可见回复数，导出 CSV（Excel 直开），或提到"X推文详情/Twitter推文采集/推特推文信息/推文正文互动数据"时使用本 skill。走浏览器插件端采集（需采集节点已登录 X/Twitter 且被管理端设为「采集境外/境外专属」）。**1 条链接 = 1 点数；推文不存在/已删除/受保护不返还，节点异常全额返还。**
---

# X/Twitter 推文详情 Skill（tw-collect）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tw-collect` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tw-collect --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交 X/Twitter 推文链接（可批量，单次最多 20 条）→ 派发给已登录 X/Twitter 且设为境外专属的采集节点（插件端 `sites/twitter.js`）→ 导出 CSV（Excel 直开）。

- **能采什么**：推文 ID、规范链接、正文、发布时间、语言、作者（ID/用户名/昵称/是否认证/认证类型/粉丝数/关注数/头像/地区/简介）、点赞/转推/回复/引用/收藏/浏览数、可见回复数、媒体列表（`media_json`）、是否回复/转推、被转推推文（`retweeted_tweet_json`）、引用推文（`quoted_tweet_json`）、原始数据（`raw_json`）。
- **省心机制**：1 条链接 = 1 点、推文不可见不返还、节点异常全额返还、Agent 友好（stdout 纯 JSON + 统一退出码）。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页点过「采集境外」的节点，且该节点的浏览器需已登录 X/Twitter；没有可用境外节点时任务排队，超时后全额返还。
- **不支持**：用户主页作品（用 `tw-user`）、关键词搜索（用 `tw-search`）、趋势榜（用 `tw-trending`）、评论（用 `tw-comments`）；提交前就报错、不扣费。

## 点数不足怎么办（自动扫码充值）

跑命令时如果点数不够，CLI **不会直接报错退出**，而是自己建一张充值单、把二维码打在终端里：

```
点数不足，已自动创建充值单 RO2611051712281481f36de19
金额 10.00 元 → 100 点（支付宝）
<二维码色块>
[pay] 已支付
已到账：+100 点，继续执行原命令
```

- **在终端里跑**：手机支付宝/微信对着终端扫码 → 付完点数自动到账 → 原命令自动重跑。
- **AI agent / 非交互环境**：stdout JSON 的 `message`（主动执行 `pay` 命令时是 `qr_markdown` / `qr_image` / `qr_file` 字段）携带二维码图片（Markdown data URI）与本地二维码文件路径，可转述给用户，或提供充值页地址 `{服务地址}/recharge.html`。付款后点数自动到账，重跑原命令即可。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name tw-collect --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**。

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **1 条链接 0.1 元**（1 条 = 1 点数）。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--url` | 推文链接或裸数字 tweet_id，**可重复传多次**（单次最多 20 条） | — |
| `--file` | 名单文件路径，每行一个链接/ID（`#` 开头视为注释），可与 `--url` 混用 | — |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 单次上限 **20 条**，超了直接报错（不扣费），请拆批。
- 同一推文（x.com / twitter.com / mobile / i/web / 裸 ID）会**自动归一化并去重**，只扣一次。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`（与其它平台 skill 共用账号体系），可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页把该节点设为「采集境外」并保持插件在线，浏览器已登录 X/Twitter。
- **⚠️ 安全提示**：`config.json` 含 token，不要泄露、不要提交 git。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name tw-collect --ai-entry <ai-entry>
node cli.js login --link --skill-name tw-collect --ai-entry <ai-entry>
node cli.js submit --url <推文链接> [--url <链接> ...] [--file 名单.txt] [--wait] --skill-name tw-collect --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name tw-collect --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out tw_collect.csv] --skill-name tw-collect --ai-entry <ai-entry>
node cli.js quota --skill-name tw-collect --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --url https://x.com/elonmusk/status/1234567890123456789 --skill-name tw-collect --ai-entry <ai-entry>

# 批量（单次最多 20 条），并等待完成
node cli.js submit --url https://x.com/elonmusk/status/1234567890123456789 --url https://twitter.com/user/status/9876543210987654321 --wait --skill-name tw-collect --ai-entry <ai-entry>

# 从名单文件读（每行一个，可混用 --url）
node cli.js submit --file 推文名单.txt --wait --skill-name tw-collect --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 推文详情.csv --skill-name tw-collect --ai-entry <ai-entry>
```

CSV 两段：`# 任务汇总`（`client_id,tweet_id,url,status,collected_count,settle_charged,refunded_diff,fail_reason`）+ `# X/Twitter推文详情明细`（`tweet_id,input_url,url,text,tweet_created_at,lang,author_user_id,author_screen_name,author_nickname,author_verified,author_verified_type,author_followers,author_friends_count,author_avatar,author_location,author_description,like_count,retweet_count,reply_count,quote_count,bookmark_count,view_count,visible_replies,is_reply,in_reply_to_status_id,in_reply_to_user_id,conversation_id,is_retweet,media_count,media_json,retweeted_tweet_json,quoted_tweet_json,raw_json,fetched_at`）。

## 支持的链接

```
https://x.com/elonmusk/status/1234567890123456789   （含 ?s= 等分享参数）
https://twitter.com/elonmusk/status/1234567890123456789
https://mobile.twitter.com/elonmusk/status/1234567890123456789
https://x.com/i/web/status/1234567890123456789
1234567890123456789                                  （裸数字推文 ID）
```

用户主页、搜索页、其它站点链接一律拒绝，**提交前就报错、不扣费**。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name tw-collect --ai-entry <ai-entry>`，报 `1002` 就先 `login --link`。
2. **先单条试水**：`submit --url <一条推文> --wait`，检查 `text` / `author_screen_name` / 互动数是否正常。
3. **确认后批量**：同一批（≤20 条）用多个 `--url` 或 `--file` 提交。
4. **导出**：`export <task_id> --wait --out 推文详情.csv`。
5. **汇报**：说清成功几条、失败几条（哪条推文不可见）、实收多少点。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` / `PARAM_ERROR` | 链接不是 X/Twitter 推文、超过 20 条 | 按提示换链接或拆批；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户在管理端节点页设「采集境外」并确认插件在线；超时全额返还 |
| 任务 `failed` + 未登录 | 采集节点浏览器没登录 X/Twitter | 让用户登录 X/Twitter 后重提；全额返还 |
| 任务 `failed` + `fail_kind=unavailable` | 推文不存在 / 已删除 / 受保护 / 账号被冻结 | 如实告知用户，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 `config show` 里的 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` 重新登录 |
| `3001` | 点数不足 | 告知用户余额与本次所需点数，由用户决定是否充值 |

## 计费规则提示

- **1 条链接 = 1 点数**（0.1 元），实采恒 1 条，无差值可退。
- 推文不存在 / 已删除 / 受保护（`fail_kind=unavailable`）→ **不返还**。
- 节点未登录、境外节点缺失、接口异常、超时 → **全额返还**。

## 红线

- **不要替用户改链接**：贴成用户主页/搜索页时直接报错，不要猜推文 ID。
- **不要承诺「一定能采到」**：推文可能已删除/受保护/账号受限，这类不返还点数。
- **不要用本 skill 采用户作品、搜索、趋势或评论**：分别用 `tw-user`、`tw-search`、`tw-trending`、`tw-comments`。
- **不要把 `text` / `author_description` 整段塞进聊天**：可能很长，按用户要求摘录或给文件。
- **不要把 token 写进日志或聊天记录**。
