---
name: b-caption
slug: b-koubo
displayName: B站口播文案提取
version: 1.0.0
description: B站视频口播文案提取工具。当用户需要拿到B站视频里「说的话」——口播稿、字幕文字、UP主讲解内容，把视频转成带时间戳的分段文案与纯文本全文，或提到"B站文案提取/口播文案/视频转文字/字幕提取/字幕下载/语音转文字/把这条B站视频的话扒下来"时使用本 skill。作者上传了字幕（含AI字幕）时优先直接取字幕，没有字幕才做语音识别；输出时间戳分段 + 全文，可导出 CSV（Excel 直开）。只支持 UP主 投稿视频（番剧/课程不支持），单条上限 120 分钟。收费服务（5 分钟 = 1 点数，注册送 10 点）。
---

# B站口播文案提取 Skill（b-caption）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name b-caption` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name b-caption --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI，供 AI agent 调用：提交B站视频链接 → 平台调度内网浏览器节点打开视频页 → 先找作者字幕（CC / AI 字幕），没有字幕就把音频交给语音识别服务。批量提交，结果直接导出 CSV（BOM 头，Excel 直开不乱码）。

- **能拿到什么**：该视频**从头到尾说出来的话**，切成带毫秒时间戳的句子（`segments`）＋ 拼接后的纯文本全文（`caption_text`），外加视频标题、作者昵称、时长、实际计费分钟数，以及内容来源 `source_type`（`subtitle` = 平台字幕，`asr` = 语音识别）。
- **两条路怎么选（务必讲清）**：
  - 作者传了字幕或B站出了 AI 字幕 → 直接取，**秒级返回，文字与视频字幕完全一致**（`source_type="subtitle"`）。
  - 没字幕 → 走语音识别，同音字/专有名词可能出错（`source_type="asr"`）。
  - 字幕**需要节点浏览器处于 B站登录态**，未登录时拿不到 AI 字幕，会自动退到语音识别（不报错，只是慢一点）。
  - 实测热门视频字幕覆盖约 6/10（2026-11-16），所以同一条 API 两种来源都可能出现，交付时按 `source_type` 说明文字来路。
- **省心机制**：批量提（单次 1~50 条）、按真实时长扣费、失败全额返还点数（详见「计费规则提示」）、Agent 友好（stdout 纯 JSON + 统一退出码）。
- **不是采集互动数**。要点赞/评论/播放量请用 `b-collect`；要评论正文用 `b-comments`；要 UP主投稿列表用 `b-profile`。
- 客户端是零依赖 CLI（Node ≥ 18，无需 `npm install`），取源与转写全部在服务端完成。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name b-caption --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- **长视频动态扣费注意**：提交阶段不预扣，因此执行中才发现余额不足时不会触发提交接口的自动建单；条目会显示所需点数、当前余额和充值提示。请用 `pay` 或充值页付款后重新提交失败链接，同批其他条目不受影响。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

注册或使用过程中遇到任何问题（注册失败、点数充值、识别结果异常、批量采购等），请引导用户联系客服：

- **客服微信**（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- **客服电话**：**18722121663**

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **按视频时长计费：5 分钟 = 1 点数，不足 5 分钟按 1 点算**（例：1 分钟视频 1 点，6 分钟视频 2 点，20 分钟视频 4 点）。
- **字幕路径也按同样的时长口径计费**（取字幕不额外收费，也不会更便宜）。
- **单条视频上限 120 分钟**（超过直接拒收，不扣费）。120 分钟刚好 24 点。
- **按真实时长扣费**：提交时不预扣，节点取得视频时长后、获取字幕或开始识别前按条扣费；余额不足的条目标记失败并提示充值，其他条目继续，充值后重新提交失败链接。
- **失败不花钱**：超时长、番剧/课程、稿件已删/私密等扣费前失败均不扣点；扣费后取不到音频、识别失败等服务侧失败按该条实扣点数全额返还。
- 注册即送 **10 免费点数**；充值或大量购买可享优惠，请联系客服 **18722121663** 洽谈。

## ⚠️ 链接要求（重要，提交前必读）

**本 skill 只接受 B站 UP主 投稿视频链接**，客户端提交前会做本地预检（域名白名单 + 路径格式），不通过直接报错、不扣费；服务端还会再校验一次。

1. **支持的链接形态**：
   - `https://www.bilibili.com/video/BV1xxxxxxxxx`（BV 号直链，最常用）
   - `https://www.bilibili.com/video/av12345678`（av 号直链也认）
   - `https://b23.tv/xxxxxx`（App 分享短链，**直接提交即可**，采集节点浏览器打开后自动跳转还原）

2. **不要提交的链接**：
   - `https://www.bilibili.com/bangumi/play/ep...`、`https://www.bilibili.com/cheese/...`（**番剧 / 课程等 PGC 内容不在支持范围**）
   - `https://space.bilibili.com/<mid>`（UP主主页 → 用 `b-profile`；想一次提某人所有视频的文案，先 `b-profile` 拿列表再逐条提）
   - 收藏夹 / 合集（`/list/`、`/medialist/`）→ 换成单条 `/video/<BV号>`
   - 直播间、动态页

3. **分P视频只采第 1P**（`?p=` 参数目前不生效）。要其他分P，请提交该分P对应的独立链接或后续告知客服。

4. 批量场景中只要有一条不合规，本 skill 会拒绝整批提交并列出问题条目（不会部分扣费）。

> agent 工作流提示：用户丢一条 `b23.tv` 短链直接提交即可，不要自己猜 BV 号；番剧链接要直说"番剧不在支持范围"，别硬提。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：所有接口都需要 token，10 免费点数在注册成功后发放到账号。
- 首次使用需先 `register --link`（注册即送 10 点数；用户手机微信扫码/点链接在网页完成，页面自带图形+短信验证码）或 `login --link`（已有账号）。成功后 token 自动保存，后续调用免输。
- **配置文件（含 token）存放于用户级目录 `~/.xhs-platform/config.json`**（升级/重装 skill 不丢配置；与小红书、抖音、快手、B站系列 skill 共用同一账号体系）。可用环境变量 `XHS_CONFIG_PATH` 覆盖（测试隔离用）。
- **安全策略：登录和注册（发短信）每次都强制图形验证码**，终端无法展示，所以一律走 `--link` 微信扫码/链接方式。
- 后端服务地址默认 `http://st.aidata366.com`，可用 `node cli.js config set base-url <url>` 修改，或单次加 `--base-url <url>` 覆盖。
- **⚠️ 安全提示（重要）**：默认服务地址是**明文 http**，token 会在公网明文传输。客户端每次请求都会在 stderr 提示。请知悉该风险；如环境允许，建议通过 `config set base-url https://...` 切换到 https 服务地址（需服务端已配好证书）。
- 所有命令支持全局参数 `--token <token>`（临时覆盖配置文件中的 token）。
- `~/.xhs-platform/config.json` 含 token，**不要泄露、不要提交 git**。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<业务码>,"message":"..."}`。直接解析 stdout 即可。
- 交互提示、轮询进度一律走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败（重新 login）；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

### version — 查看版本与安装信息

```bash
node cli.js version
```

```json
{"ok":true,"data":{"name":"b-caption","version":"1.0.0","capability":"b_caption"}}
```

### register — 注册（注册即送 10 点数）

```bash
node cli.js register --link --skill-name b-caption --ai-entry <ai-entry>
node cli.js register --check --access-token "<上一步下发的串>" --skill-name b-caption --ai-entry <ai-entry>
```

`register --link` 的 stdout 返回 `qr_url` / `register_url` / `access_token`。**agent 必须把注册引导原样发给用户**（stderr 里也给出了同样话术，可直接复制）：

```text
需要先注册账号（注册即送 10 免费点数；不注册不登录没有点数，无法采集）。请用手机微信扫码或打开链接注册：

注册方式（二选一）
二维码图片：<qr_url>
注册链接：<register_url>
access_token（注册后校验用）：<access_token>
微信扫码/注册完成后告诉我一声，我会执行校验并保存凭证，然后继续之前的操作：
（注册/使用中如遇问题，请拨打客服电话 18722121663）
```

用户说「注册完成」后执行 `register --check --access-token "<access_token>"`：
- 成功：token 自动保存，返回 `quota_balance: 10`，继续之前的操作。
- `LOGIN_PENDING`：用户还没完成注册，提醒后再试。
- `LOGIN_EXPIRED`：会话过期（10 分钟）或已使用，重新执行 `register --link`。

### login — 登录

```bash
node cli.js login --link --skill-name b-caption --ai-entry <ai-entry>
node cli.js login --check --access-token "<上一步下发的串>" --skill-name b-caption --ai-entry <ai-entry>
```

引导话术同 register（把"注册"换成"登录"）。成功后 token 自动保存。

### quota — 查询点数

```bash
node cli.js quota --skill-name b-caption --ai-entry <ai-entry>
```

```json
{"ok":true,"data":{"quota":10,...}}
```

### logout — 登出（切换账号）

```bash
node cli.js logout --skill-name b-caption --ai-entry <ai-entry>
```

### submit — 提交提取任务

```bash
node cli.js submit --url "https://www.bilibili.com/video/BV1BJsV6PEek" --skill-name b-caption --ai-entry <ai-entry> \
                   --url "https://b23.tv/xxxxxx"
node cli.js submit --file urls.txt --skill-name b-caption --ai-entry <ai-entry>            # 每行一条视频链接, 忽略空行与 # 注释行
node cli.js submit --file urls.txt --wait --timeout 900 --skill-name b-caption --ai-entry <ai-entry>   # 提交后轮询等待终态（推荐）
```

- `--url` 可重复；`--file` 按行读取；二者可混合；总数 1~50 条。
- **耗时**：有字幕的视频通常较快；走语音识别时长视频耗时会随时长增长。用 `--wait` 时建议把 `--timeout` 放到 1800 以上，接近 120 分钟或批量任务建议 3600 以上。
- 每条自动生成递增 client_id；幂等键按链接内容派生（仅审计留痕）；**每次提交都新建任务，节点取得时长后按条扣点**，要重跑拿最新结果直接再提一次。

输出示例（不带 `--wait`）：

```json
{"ok":true,"data":{"task_id":"t_20261116_9f2b7c","total":2,"valid_count":2,"invalid_count":0,"charged":0,"quota_balance":100,"status":"pending"}}
```

### query — 查询任务 / 拉取结果

```bash
node cli.js query <task_id> --skill-name b-caption --ai-entry <ai-entry>
node cli.js query <task_id> --wait --timeout 900 --skill-name b-caption --ai-entry <ai-entry>
```

终态输出示例（字幕命中）：

```json
{"ok":true,"data":{"task_id":"t_20261116_9f2b7c","status":"done","success_count":1,"fail_count":0,
 "items":[{"id":1,"video_url":"https://www.bilibili.com/video/BV1BJsV6PEek","status":"success",
   "result":{"bvid":"BV1BJsV6PEek","title":"这条视频我讲点实话",
             "author_nickname":"某某UP主","duration_ms":70000,"minutes_billed":2,
             "source_type":"subtitle","segment_count":12,"char_count":457,
             "caption_text":"好吧，我这天变装这个赛道我做不下去了...",
             "segments":[{"begin":0,"end":3740,"text":"好吧，我这天变装这个赛道我做不下去了。"}],
             "settle_charged":1,"refunded_diff":0}}]}}
```

**解读要点（agent 必读）**：
- `segments[].begin / end` 单位是**毫秒**，从视频开头算起。给用户看时转成 `mm:ss`。
- `source_type` 必须向用户说明：`subtitle` = 平台字幕（与视频字幕一致）；`asr` = 语音识别（可能有错字）。
- `caption_text` 是分段用换行拼起来的全文；`segments` 在任务接口里最多回传 500 段，**完整数据在导出 CSV**。
- `minutes_billed` 是实际计费分钟数（按视频时长向上取整到分钟），`settle_charged` 是该条按真实时长扣除的点数；动态扣费不再退差，`refunded_diff` 固定为 0，扣费后服务侧失败的返还体现在任务返还总额。
- 失败条目的 `fail_reason` 会写清原因（超 120 分钟 / 稿件不可用 / 取不到音频 / 识别失败）。扣费前失败显示未扣点；扣费后服务侧失败按实扣点数返还；余额不足时提示所需点数、当前余额，充值后重新提交该链接。

### export — 导出 CSV

```bash
node cli.js export <task_id> --wait --out koubo.csv --skill-name b-caption --ai-entry <ai-entry>
```

生成三段式 CSV（BOM 头，Excel 直开不乱码）：

1. **任务汇总**：每条视频一行（标题/作者/时长/计费分钟/来源/分段数/字数/状态）
2. **口播分段明细**：一行一段（`bvid, seq, begin_ms, end_ms, begin, end, text`），适合做逐句对照 / 生成 SRT
3. **口播全文**：每条视频一行纯文本，方便整段复制

### config — 配置管理

```bash
node cli.js config set base-url http://127.0.0.1:8084
node cli.js config show        # token 脱敏显示
```

## 典型工作流（agent 照此执行）

1. 检查链接形态：`/video/BV...`、`/video/av...`、`b23.tv` 短链直接提交；番剧/课程告知不在支持范围；主页链接引导改用 `b-profile`。
2. `node cli.js quota --skill-name b-caption --ai-entry <ai-entry>` — 先查看余额；提交时未知真实时长，执行中会按每条视频实际所需点数扣费，余额不足的条目需充值后重新提交。
3. `node cli.js submit --url <链接> --wait --timeout 900 --skill-name b-caption --ai-entry <ai-entry>` — 一步拿到终态。
4. 解析 stdout JSON：遍历 `data.items`，`status==="success"` 的把 `caption_text` 交给用户；先看 `source_type` 决定要不要提示"识别可能有误"。
5. 用户要文件时：`node cli.js export <task_id> --wait --out 口播文案.csv --skill-name b-caption --ai-entry <ai-entry>`，把 CSV 路径交给用户。

## 错误处理指引

| code | 含义 | agent 下一步 |
|---|---|---|
| 1001 | 参数错误 / **链接校验未通过** | 消息里逐条列出问题链接：番剧/课程说明不支持；主页链接改用 `b-profile`；合集换成单条 BV 链接（退出码 1） |
| 1002 / 1003 | 未登录 / token 失效 | 未注册走 `register --link`（送 10 点数），已有账号走 `login --link`；完成后 `--check`（退出码 2） |
| LOGIN_PENDING / LOGIN_EXPIRED | 用户未完成 / 会话过期 | 提醒用户完成扫码后重试 `--check`，或重新 `--link`（退出码 2） |
| 2003 | 需要图形验证码 | 终端无法完成，统一走 `--link`；仍无法解决拨打客服电话 18722121663 |
| 3001 | 点数不足 | 提示用户扫码充值或拨打 18722121663，不要重试（退出码 3） |
| 3002 | 超单次批量上限 | 拆分为 ≤50 条/批重新提交 |
| 3003 / 3004 | 任务或导出不存在 | 检查 task_id / export_id 是否属于当前账号 |
| 条目 `invalid` | 链接不合法 | 按 fail_reason 提示 |
| `fail_reason` 含"超过 120 分钟" | 视频超时长上限 | 该条未扣点；告知用户时长限制，不要重试同一条 |
| `fail_reason` 含"请先充值" | 执行前余额不足 | 该条未扣点、未提取；充值后重新提交失败链接，同批其他条目不受影响 |
| `fail_reason` 含"不可见或已删除" | 稿件被删/私密/地区限制 | 该条未扣点；不要重试同一条 |
| 任务 `partial_failed` | 部分条目失败 | fail_reason 已透出；扣费前失败不扣点，扣费后服务侧失败按实扣返还，可稍后重提 |
| 4290 | 触发限流 | 稍等后重试（Retry-After） |
| TIMEOUT | 轮询超时 | 任务未结束（长视频转写慢），稍后 `query <task_id>` 再查（退出码 5） |
| NETWORK_ERROR | 网络/服务不可达 | 检查 `config show` 的 base_url（退出码 4） |

## 计费规则提示

- **按视频真实时长**：5 分钟 = 1 点，向上取整（`ceil(毫秒/300000)`），单条上限 120 分钟即 24 点。
- **字幕与语音识别同价**：走字幕不额外收费，也不打折（用户看到的是同一条视频的文案）。
- **提交时不预扣**：节点取得真实时长后、获取字幕或开始识别前按条扣费；余额不足的条目失败并提示充值，其他条目继续，充值后重新提交失败链接。
- **未扣与返还**：超时长、番剧/课程、无在线节点、稿件不可用等扣费前失败不扣点；扣费后取不到音频、音轨抽取失败、语音识别失败、识别结果为空等服务侧失败，按该条实扣点数全额返还。
- 每次提交都是新任务；同一视频重提会重新取字幕/重新转写、重新计费。

## 红线

- 仅采集**公开**视频；不用于任何违法违规用途，不要拿去做侵权搬运。
- 走语音识别时**不要向用户承诺"逐字准确"**；走字幕时可按实说明来源是平台字幕。
- 不要向用户承诺 100% 成功；风控或稿件不可用导致的失败如实透出（fail_reason）。
