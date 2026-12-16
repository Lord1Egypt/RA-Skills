---
name: wb-search
slug: wb-keyword-search
displayName: 微博关键词搜索采集
version: 1.0.0
description: 微博关键词搜索采集工具。当用户需要按关键词搜索微博并采集结果列表——微博正文、转发数/评论数/点赞数、作者昵称、发布时间、微博链接，并按微博类型（全部/原创/关注人/认证用户/媒体/观点/网友讨论）、排序（综合/热门/实时）、起止日期筛选，导出搜索结果 CSV（Excel 直开），或提到"微博搜索/搜微博/关键词采集/搜索结果导出/选题/竞品微博列表"时使用本 skill。适合内容选题调研、竞品监测、达人初筛、品类微博盘点等场景。**一页（20 条）= 1 点数；预扣按请求量、结算按实采量退差；零结果或失败全额返还（注册送 10 点）。**
---

# 微博关键词搜索采集 Skill（wb-search）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name wb-search` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name wb-search --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI，供 AI agent 调用：提交关键词 + 采集条数（可选类型/排序/起止日期）→ 平台调度内网浏览器节点打开 `s.weibo.com` 搜索页逐页解析 SSR 卡片 → 拿到微博列表（正文、作者、发布时间、转发/评论/点赞三项计数、微博链接）。结果可直接导出 CSV（BOM 头，Excel 直开不乱码）。

- **能采什么**：微博正文（`text`；2026-12-10 起 `title` 列已去掉——此前它与正文完全重复）、作者昵称与 ID、发布时间（`create_time`）、**转发数（`share_count`）、评论数（`comment_count`）、点赞数（`like_count`）**（三项都由搜索页直出，无需逐条补采）、微博 ID（`post_id`）与 bid、原帖链接；2026-12-10 新增：发布来源/设备（`publish_source`，如「来自 iPhone 17 Pro Max」）、签到地点（`checkin_location`，此前会混在正文末尾，现已从正文剔除）；转发微博带 `is_repost` / `reposted_post_id`（搜索页只能拿到原帖 bid）/ `reposted_author_id` / `reposted_author_nickname` / `reposted_text`。同时修复了较早微博（页面显示为「2025年08月16日 07:00」或「2025-08-02 07:47」）发布时间解析为空的问题。
- **搜索页的限制**：微博搜索页没有 JSON 接口，只能读页面卡片。IP 属地、是否长微博、配图数、话题标签、视频时长与播放量页面不显示，搜索采不到（需要这些字段请用 `wb-collect` 逐条采主帖）。
- **筛选维度**：关键词（`--keyword`）、采集条数（`--count`，1~500）、微博类型（`--type`）、排序（`--sort`）、起止日期（`--start-date` / `--end-date`）。
- **省心机制**：预扣按请求量、结算按实采量自动退差、零结果/失败全额返还、Agent 友好（stdout 纯 JSON + 统一退出码）。
- 客户端是零依赖 CLI（Node ≥ 18，无需 `npm install`），全部采集逻辑在后端完成。

## 点数不足怎么办（自动扫码充值）

跑命令时如果点数不够，CLI **不会直接报错退出**，而是自己建一张充值单、把二维码打在终端里：

```
点数不足，已自动创建充值单 RO2611051712281481f36de19
金额 10.00 元 → 100 点（支付宝）
<二维码色块>
[pay] 已支付
已到账：+100 点，继续执行原命令
```

- **在终端里跑**：手机支付宝/微信对着终端扫码 → 付完点数自动到账 → 原命令自动重跑，不用手动再来一遍。
- **AI agent / 非交互环境**（管道、重定向、AI IDE 内）：CLI 不阻塞等待，stdout JSON 的 `message`（主动执行 `pay` 命令时是返回的 `qr_markdown` / `qr_image` / `qr_file` 字段）里会直接携带二维码图片（Markdown 图片语法，data URI）与本地二维码文件路径。**AI 必须把二维码直接渲染在对话里给用户看**：原样输出 message 中的 Markdown 图片（`![充值二维码](data:image/...)`），用户在 WorkBuddy / Trae 等 AI 工具的对话界面里即可看到二维码并扫码；若界面无法渲染 data URI 图片，把 message 里的本地二维码文件路径交给用户打开，或给充值页地址 `{服务地址}/recharge.html`。付款后点数自动到账，重跑原命令即可。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name wb-search --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题，请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **一页（20 条）0.1 元**（每 1 点数抵扣一页；预扣按请求量、结算按实采量退差）。
- 注册即送 **10 免费点数**；点数不足时提示用户充值。
- 充值或大量购买可享优惠，请联系客服 **18722121663** 洽谈。

## 筛选参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--keyword` | 搜索关键词（≤64 字符；**不是链接**，传链接会被拒） | 必填 |
| `--count` | 1~500，想采集的条数 | 50 |
| `--type` | `typeall`=全部 / `ori`=原创 / `atten`=关注人 / `vip`=认证用户 / `category_4`=媒体 / `viewpoint`=观点 / `discuss`=网友讨论 | `typeall` |
| `--sort` | `default`=综合 / `hot`=热门 / `realtime`=实时 | `default` |
| `--start-date` / `--end-date` | `YYYY-MM-DD`，起止日期（含当天） | 不限 |

- 类型/排序传了白名单外的值**不会报错，会回落到默认值**（与服务端一致），所以提交前请确认取值拼写。
- 日期必须是 `YYYY-MM-DD` 且为合法日期；开始日期不能晚于结束日期，否则直接拒绝（不扣费）。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：所有接口都需要 token，10 免费点数在注册成功后发放到账号。
- 首次使用需先 `register --link`（注册即送 10 点数）或 `login --link`（已有账号），成功后 token 自动保存。
- **配置文件（含 token）存放于用户级目录 `~/.xhs-platform/config.json`**（与小红书/抖音/快手/B站系列 skill 共用同一账号体系）。可用环境变量 `XHS_CONFIG_PATH` 覆盖。
- **安全策略：登录和注册（发短信）每次都强制图形验证码**，终端无法展示，一律走 `--link` 微信扫码/链接方式。
- 后端服务地址默认 `http://st.aidata366.com`，可用 `node cli.js config set base-url <url>` 修改，或单次加 `--base-url <url>` 覆盖。
- **⚠️ 安全提示**：默认服务地址是**明文 http**，token 会在公网明文传输；如环境允许建议切 https。
- `~/.xhs-platform/config.json` 含 token，**不要泄露、不要提交 git**。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<业务码>,"message":"..."}`。
- 交互提示、轮询进度一律走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

### version

```bash
node cli.js version
```

```json
{"ok":true,"data":{"name":"wb-search","version":"1.0.0","capability":"wb_search"}}
```

### register / login / quota / logout / config

与 `wb-collect` skill 完全一致（同一账号体系、同一配置文件），此处不再赘述：

```bash
node cli.js register --link --skill-name wb-search --ai-entry <ai-entry>
node cli.js register --check --access-token "<串>" --skill-name wb-search --ai-entry <ai-entry>
node cli.js login --link --skill-name wb-search --ai-entry <ai-entry>
node cli.js login --check --access-token "<串>" --skill-name wb-search --ai-entry <ai-entry>
node cli.js quota --skill-name wb-search --ai-entry <ai-entry>
node cli.js logout --skill-name wb-search --ai-entry <ai-entry>
node cli.js config set base-url http://127.0.0.1:8084
node cli.js config show
```

`register --link` 的 stderr 会给出可直接复制给用户的注册引导话术，**agent 必须原样发给用户**。

### submit — 提交搜索采集任务

```bash
node cli.js submit --keyword "法拉利" --skill-name wb-search --ai-entry <ai-entry>
node cli.js submit --keyword "法拉利" --count 100 --wait --skill-name wb-search --ai-entry <ai-entry>
node cli.js submit --keyword "法拉利" --type ori --sort hot --wait --skill-name wb-search --ai-entry <ai-entry>
node cli.js submit --keyword "法拉利" --start-date 2026-10-01 --end-date 2026-10-29 --wait --skill-name wb-search --ai-entry <ai-entry>
node cli.js submit --keyword "法拉利" --force --skill-name wb-search --ai-entry <ai-entry>      # --force 已失效，直接重提即可
```

- 每任务 1 个关键词。
- 幂等键按参数派生（仅审计留痕）；后端不做去重，同参数重试也会新建任务并扣点。
- 提交前会读一次价格并在 stderr 透出预估点数。

输出示例（不带 `--wait`）：

```json
{"ok":true,"data":{"task_id":"t_20261029_67c73013","total":1,"valid_count":1,"invalid_count":0,
 "charged":5,"quota_balance":5,"status":"pending","estimated_points":5,"price_per_unit":5}}
```

带 `--wait` 时最终输出同 `query` 的完整结果（默认超时 600s，节点翻页约 3-5 分钟）。

### query — 查询任务 / 拉取结果

```bash
node cli.js query <task_id> [--wait] [--interval 秒] [--timeout 秒] --skill-name wb-search --ai-entry <ai-entry>
```

终态输出示例：

```json
{"ok":true,"data":{"task_id":"t_20261029_67c73013","status":"done","success_count":1,"fail_count":0,
 "items":[{"id":1,"status":"success",
   "result":{"keyword":"法拉利","requested_count":20,"collected_count":20,
             "settle_charged":5,"refunded_diff":0,
             "videos":[{"post_id":"5359194924384651","bid":"RoPVGioEb",
                        "text":"法拉利官方墨西哥海报这张好啊...",
                        "share_count":"10","comment_count":"15","like_count":"169",
                        "author_nickname":"Leliana19","create_time":"2026-10-28 16:51:00",
                        "is_repost":0,"publish_source":"微博视频号","checkin_location":"上海",
                        "url":"https://weibo.com/1189295834/RoLP34nLp"}]}}]}}
```

**解读要点（agent 必读）**：
- `collected_count` 是实采条数，`settle_charged` 是实收点数，`refunded_diff` 是退差点数 —— **按这三个字段如实向用户汇报**，不要按提交时的预扣数说。
- 三个计数是**字符串**；**空串 = 未采集到**，不是 0。
- 微博搜索页显示的评论总数与实际可采评论条数常有差异（接口会过滤），属正常。

### export — 导出 CSV

```bash
node cli.js export <task_id> --wait --out 微博搜索.csv --skill-name wb-search --ai-entry <ai-entry>
```

两段式 CSV（BOM 头）：任务汇总 + 微博明细（正文/转发·评论·点赞/作者/时间/发布来源/签到地点/转发关系/链接）。

## 典型工作流（agent 照此执行）

1. 与用户确认关键词；如用户还要筛选，确认类型/排序/起止日期。
2. `node cli.js quota --skill-name wb-search --ai-entry <ai-entry>` — 确认点数够（一页 1 点，先估 `ceil(条数/20)`）。
3. `node cli.js submit --keyword "<关键词>" [--count N] [--type T] [--sort S] [--start-date D] [--end-date D] --wait --skill-name wb-search --ai-entry <ai-entry>`。
4. 解析 stdout JSON，把 `result.videos` 整理成表格返回；**按 `collected_count` / `settle_charged` 如实汇报计费**。
5. 用户要文件时 `node cli.js export <task_id> --wait --out <文件名>.csv --skill-name wb-search --ai-entry <ai-entry>`。

## 错误处理指引

| code | 含义 | agent 下一步 |
|---|---|---|
| 1001 | 参数错误（关键词为空/超长、日期格式错、关键词里混了链接） | 修正参数后重提（退出码 1） |
| 1002 / 1003 | 未登录 / token 失效 | 走 `register --link` 或 `login --link`（退出码 2） |
| 2003 | 需要图形验证码 | 统一走 `--link`；仍无法解决拨打 18722121663 |
| 3001 | 点数不足 | 提示充值，不要重试（退出码 3） |
| 3003 / 3004 | 任务或导出不存在 | 检查 task_id 是否属于当前账号 |
| `status=failed` + 零结果 | 关键词无结果或页面异常 | 点数已全额返还，换个关键词重试 |
| 4290 | 触发限流 | 稍后重试 |
| TIMEOUT | 轮询超时 | 稍后 `query <task_id>` 再查（退出码 5） |
| NETWORK_ERROR | 网络/服务不可达 | 检查 base_url（退出码 4） |

## 计费规则提示

- 预扣 = `ceil(请求条数 / 20)` 点；结算按**实采量**退差（零头按一页计）。
- **零结果或失败全额返还**（关键词无结果、页面异常、无在线微博节点、超时、风控拦截）。
- 每次提交都是新任务并扣点：同一内容重提（无论带不带 `--force`）都会重新采集、重新计费。

## 红线

- 仅采集**公开**微博数据；不用于任何违法违规用途。
- 不要向用户承诺 100% 成功；风控导致的失败如实透出。
