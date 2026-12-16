---
name: xhs-caption
slug: xhs-koubo
displayName: 小红薯口播文案提取
version: 1.0.1
description: 小红薯视频口播文案提取工具。当用户需要拿到小红薯视频笔记里「说的话」——口播稿、字幕文字、讲解内容，把视频转成带时间戳的分段文案与纯文本全文，或提到"小红薯文案提取/小红薯口播/视频转文字/把这条笔记的话扒下来"时使用本 skill。做法是读笔记页的视频直链做语音识别，输出时间戳分段 + 全文，可导出 CSV（Excel 直开）。只支持视频笔记（图文笔记没有音轨），单条上限 120 分钟。收费服务（5 分钟 = 1 点数，注册送 10 点）。
---

# 小红薯口播文案提取 Skill（xhs-caption）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name xhs-caption` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name xhs-caption --ai-entry claude-code`。

封装「小红薯能力平台」（FastAPI，`/api/v1`）的 CLI，供 AI agent 调用：提交小红薯**视频**笔记链接 → 平台调度内网浏览器节点打开笔记页，从页面 SSR 里取 `video.media.stream` 的视频直链（H.264 + AAC 混流 mp4）→ 交给语音识别服务转写成文字。批量提交，结果直接导出 CSV（BOM 头，Excel 直开不乱码）。

- **能拿到什么**：该视频**从头到尾说出来的话**，切成带毫秒时间戳的句子（`segments`）＋ 拼接后的纯文本全文（`caption_text`），外加笔记标题、作者昵称、时长、实际计费分钟数。
- **适用场景**：竞品口播拆解、爆款文案复盘、视频内容转稿二次创作、批量看达人都讲了什么、把长视频转成可检索的文字。
- **关键前提（务必先跟用户讲清）**：小红薯 Web 端**不下发字幕**（2026-11-19 实测：笔记详情对象里没有任何 subtitle / caption / asr / vtt 字段，播放器 `textTracks=0`、页面无 `<track>`），所以这里的文字是**语音识别结果**，不是官方字幕。同音字、专有名词、人名品牌名可能识别错，标点由模型补，不保证与口播逐字一致。要"原封不动的官方字幕"这种需求本 skill 满足不了。
- **省心机制**：批量提（单次 1~50 条）、按真实时长扣费、失败全额返还点数、Agent 友好（stdout 纯 JSON + 统一退出码）。
- **不是采集互动数**。要点赞/评论/收藏/播放量请用小红薯数据采集类 skill；要评论正文用评论采集 skill；要主页作品列表用 `xhs-user-profile`。
- 客户端是零依赖 CLI（Node ≥ 18，无需 `npm install`），取直链与转写全部在服务端 / 采集节点完成。

## ⚠️ 前置校验：这条笔记是「视频」还是「图文」

小红薯**图文笔记和视频笔记的链接形态完全一样**（都是 `/explore/<24位笔记ID>`），光看链接判不出类型；类型只存在于页面数据里。图文笔记没有音轨，提不出文案，提交了也是白等一趟。所以**提交前先校验**，按下面三层来：

| 层 | 判据 | 结论 |
|---|---|---|
| ① 链接层（本地、必过） | 域名 ∈ `xiaohongshu.com`；路径是 `/explore/<24hex>` 或 `/discovery/item/<24hex>`；**必须带 `?xsec_token=`** | 不满足直接拒收（不发请求、不扣费）。缺 token 的笔记页一定跳 `/404?error_code=300031`「当前笔记暂时无法浏览」，白跑一趟 |
| ② 页面层（真正的类型判定） | 页面 SSR 里 `window.__INITIAL_STATE__.note.noteDetailMap[<笔记ID>].note` 的 **`note.type`**：`"video"` = 视频；`"normal"` = 图文。辅证：`note.video.media.stream` 有/无；`note.video.capa.duration`（秒）> 0 | `video` → 可提文案；`normal` → 直接告知"图文笔记没有音轨" |
| ③ 服务端 + 采集节点（兜底复核） | 节点打开笔记页后按同一个 `note.type` 再判一次；图文回 `fail_kind=not_video` + 明确文案，**不扣点** | 即使前面漏判，也不会被扣费，且用户看到的是「这是图文笔记（不是视频），没有音轨，提不出口播文案；本条未扣点、不计费」 |

两条容易踩的错判：

- **不要用 `imageList.length` 判图文**：视频笔记也带 1 张封面图，长度非 0。只认 `note.type`。
- **不要用"链接里有没有 video"判**：小红薯链接里根本没有 video 字样（那是抖音/快手的形态）。

### 怎么执行前置校验（AI 照此操作）

**方式一：CLI 探测（推荐，一条命令）**

```bash
node cli.js check --url "<笔记链接>" --skill-name xhs-caption --ai-entry <ai-entry>
# 多条: --url 可重复, 或 --file urls.txt (每行一条, 忽略空行与 # 注释)
```

输出（stdout 纯 JSON）：

```json
{"ok":true,"data":{"total":2,"video_count":1,"image_count":1,"unavailable_count":0,"unknown_count":0,
 "items":[{"url":"https://www.xiaohongshu.com/explore/6a...?xsec_token=...","note_id":"6a...",
           "state":"video","is_video":true,"reason":""},
          {"url":"https://www.xiaohongshu.com/explore/6a...?xsec_token=...","note_id":"6a...",
           "state":"image","is_video":false,"reason":"这是图文笔记，没有音轨"}]}}
```

`state` 含义与处置：

| state | 含义 | AI 该做什么 |
|---|---|---|
| `video` | 视频笔记，可提取 | 进 `submit` |
| `image` | 图文笔记，无音轨 | 告知用户"这是图文笔记，提不出文案"，不要提交 |
| `unavailable` | 笔记不可见（删了/私密/token 失效） | 告知用户重新从浏览器地址栏或 App 分享复制完整链接 |
| `unknown` | 探测被登录墙/风控拦下，判不出 | **放行**（交给采集节点复核）。`submit` 前探测遇到 unknown 会自动放行并在 stderr 打 warn |

探测器只读页面 HTML 里的 SSR 类型字段，不做任何写操作、不消耗点数。若某个环境里探测始终 `unknown`（小红薯会对非浏览器指纹直接 302 到登录页），跳过探测直接 `submit` 即可 —— 服务端与采集节点还会再判一次，图文笔记不会扣费。

**方式二：AI 自己在浏览器里核对（探测 unknown 时用）**

有浏览器能力的 AI（如带浏览器控制的 agent）可以：打开该链接 → 判断页面上是否是视频播放器（存在 `<video>` 元素 / 有播放按钮 / 时长条），或直接读 `window.__INITIAL_STATE__.note.noteDetailMap[<笔记ID>].note.type`。`type === "video"` 才是视频。

**方式三：信任服务端**

不想校验就直接 `submit`：图文 / 不可见 / 超时长都会在**扣费前**失败并写明原因，点数不受影响，只是白等一会儿。

> 兜底开关：`submit --no-precheck` 跳过第 ② 层探测（用于探测被风控拦截、但用户确认是视频的场景）。

> 图文笔记的失败文案是固定人话：`这是图文笔记（不是视频），没有音轨，提不出口播文案；本条未扣点、不计费`（`fail_kind=not_video`）。它按**业务侧失败**归档，不会写成「执行异常: …」，所以看到这条**不是系统故障**、不用重试；视频笔记拿不到音轨时是另一句「视频笔记未下发可用音轨直链（可能已私密或被风控拦截）；本条未扣点、不计费」（`fail_kind=unavailable`）。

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name xhs-caption --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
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
- **单条视频上限 120 分钟**（超过直接拒收，不扣费）。120 分钟刚好 24 点。
- **按真实时长扣费**：提交时不预扣，节点取得视频时长后、开始转写前按条扣费；余额不足的条目标记失败并提示充值，其他条目继续，充值后重新提交失败链接。
- **失败不花钱**：超时长、图文笔记、笔记已删/私密等扣费前失败均不扣点；扣费后取流失败、识别失败等服务侧失败按该条实扣点数全额返还。
- 注册即送 **10 免费点数**（约可提 50 分钟视频）；充值或大量购买可享优惠，请联系客服 **18722121663** 洽谈。

## ⚠️ 链接要求（重要，提交前必读）

**本 skill 只接受小红薯视频笔记链接**，客户端提交前会做本地预检（域名白名单 + 路径格式 + `xsec_token`），不通过直接报错、不扣费；服务端还会再校验一次。

1. **支持的链接形态**（三种）：
   - `https://www.xiaohongshu.com/explore/<24位笔记ID>?xsec_token=<token>&xsec_source=pc_search`（浏览器地址栏复制就行，**token 必须带**）
   - `https://www.xiaohongshu.com/discovery/item/<24位笔记ID>?xsec_token=<token>`（旧版网页/App 分享落地页，服务端会跟到 `/explore/<id>`，同样认）
   - `http://xhslink.com/<短码>`（App 分享短链，**直接提交即可**，采集节点浏览器打开后自动跳转、还原出笔记ID与 token）

2. **不要提交的链接**：
   - **不带 `xsec_token` 的笔记链接**：网页端 100% 跳到「当前笔记暂时无法浏览」（`error_code=300031`），客户端会直接拒收。让用户从**浏览器地址栏**或 **App「分享 → 复制链接」**重新拿完整链接。
   - `/user/profile/<用户ID>`（用户主页 → 用 `xhs-user-profile`；想一次提某人所有视频的文案，先拿列表再逐条提）
   - `/search_result?keyword=...`、话题页、直播页
   - 图文笔记（类型判定见上文「前置校验」；没有音轨）

3. 批量场景中只要有一条不合规，本 skill 会拒绝整批提交并列出问题条目（不会部分扣费）。

> agent 工作流提示：用户常常只丢一句「帮我把这个笔记的文案提出来」并附一条 App 短链或一长串带 `xsec_token` 的链接——直接 `check` 一下类型，`video` 就 `submit`，不要自己改写 URL、不要去掉 token 参数。如果判定是图文笔记，直接告诉用户"图文笔记没有音轨、提不出文案"，别提交。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- **不注册不登录没有任何点数**：所有接口都需要 token，10 免费点数在注册成功后发放到账号。
- 首次使用需先 `register --link`（注册即送 10 点数；用户手机微信扫码/点链接在网页完成，页面自带图形+短信验证码）或 `login --link`（已有账号）。成功后 token 自动保存，后续调用免输。
- **配置文件（含 token）存放于用户级目录 `~/.xhs-platform/config.json`**（升级/重装 skill 不丢配置；与小红薯、抖音、快手、B站系列 skill 共用同一账号体系）。可用环境变量 `XHS_CONFIG_PATH` 覆盖（测试隔离用）。
- **安全策略：登录和注册（发短信）每次都强制图形验证码**，终端无法展示，所以一律走 `--link` 微信扫码/链接方式。
- 后端服务地址默认 `http://st.aidata366.com`，可用 `node cli.js config set base-url <url>` 修改，或单次加 `--base-url <url>` 覆盖。
- **⚠️ 安全提示（重要）**：默认服务地址是**明文 http**，token 会在公网明文传输。客户端每次请求都会在 stderr 提示。请知悉该风险；如环境允许，建议通过 `config set base-url https://...` 切换到 https 服务地址（需服务端已配好证书）。
- 所有命令支持全局参数 `--token <token>`（临时覆盖配置文件中的 token）。
- `~/.xhs-platform/config.json` 含 token，**不要泄露、不要提交 git**。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<业务码>,"message":"..."}`。直接解析 stdout 即可。
- 交互提示、轮询进度一律走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误（含链接校验、前置校验不通过）；`2` 认证失败（重新 login）；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

### version — 查看版本与安装信息

```bash
node cli.js version
```

```json
{"ok":true,"data":{"name":"xhs-caption","version":"1.0.0","capability":"xhs_caption"}}
```

### check — 前置校验（只判视频/图文，不提交、不扣费）

```bash
node cli.js check --url "https://www.xiaohongshu.com/explore/<id>?xsec_token=..." --skill-name xhs-caption --ai-entry <ai-entry>
node cli.js check --file urls.txt --skill-name xhs-caption --ai-entry <ai-entry>
```

见上文「前置校验」。输出 `video_count / image_count / unavailable_count / unknown_count` 与逐条 `state`。

### register — 注册（注册即送 10 点数）

**方式一：扫码/链接注册（唯一方式，用户在手机上完成）**

```bash
node cli.js register --link --skill-name xhs-caption --ai-entry <ai-entry>        # 生成注册二维码/链接
node cli.js register --check --access-token "<上一步下发的串>" --skill-name xhs-caption --ai-entry <ai-entry>   # 用户完成后确认并保存 token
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
node cli.js login --link --skill-name xhs-caption --ai-entry <ai-entry>
node cli.js login --check --access-token "<上一步下发的串>" --skill-name xhs-caption --ai-entry <ai-entry>
```

引导话术同 register（把"注册"换成"登录"）。成功后 token 自动保存。

### quota — 查询点数

```bash
node cli.js quota --skill-name xhs-caption --ai-entry <ai-entry>
```

```json
{"ok":true,"data":{"quota":10,...}}
```

### logout — 登出（切换账号）

```bash
node cli.js logout --skill-name xhs-caption --ai-entry <ai-entry>
```

### submit — 提交提取任务

```bash
node cli.js submit --url "https://www.xiaohongshu.com/explore/<id>?xsec_token=..." --skill-name xhs-caption --ai-entry <ai-entry> \
                   --url "http://xhslink.com/a1B2c3"
node cli.js submit --file urls.txt --skill-name xhs-caption --ai-entry <ai-entry>            # 每行一条, 忽略空行与 # 注释行
node cli.js submit --file urls.txt --wait --timeout 900 --skill-name xhs-caption --ai-entry <ai-entry>   # 提交后轮询等待终态（推荐）
node cli.js submit --file urls.txt --no-precheck --wait ... --skill-name xhs-caption --ai-entry <ai-entry>                                 # 跳过前置探测
```

- `--url` 可重复；`--file` 按行读取；二者可混合；总数 1~50 条。
- 默认会先跑一次前置探测（`check` 那套逻辑），图文/不可见直接拦下，整批不提交、不扣费。
- **转写要时间**：长视频耗时会随时长增长。用 `--wait` 时建议把 `--timeout` 放到 1800 以上，接近 120 分钟或批量任务建议 3600 以上；超时只停止本地等待，可用 `query` 继续查。
- 每条自动生成递增 client_id；幂等键按链接内容派生（仅审计留痕）；**每次提交都新建任务，节点取得时长后按条扣点**，要重跑拿最新结果直接再提一次。

输出示例（不带 `--wait`）：

```json
{"ok":true,"data":{"task_id":"t_20261119_4a1c9e","total":2,"valid_count":2,"invalid_count":0,"charged":0,"quota_balance":100,"status":"pending"}}
```

提交响应的 `charged=0`，因为此时还不知道真实时长；节点取到时长后才逐条扣费。带 `--wait` 时最终输出同 `query` 的完整结果。

### query — 查询任务 / 拉取结果

```bash
node cli.js query <task_id> --skill-name xhs-caption --ai-entry <ai-entry>                          # 查一次
node cli.js query <task_id> --wait --timeout 900 --skill-name xhs-caption --ai-entry <ai-entry>    # 轮询直到终态
```

- `--interval` 轮询间隔秒数（默认 2），`--timeout` 总超时秒数。
- 终态：`done`（全部成功）/ `partial_failed`（部分失败）/ `failed`（全部失败）。

终态输出示例：

```json
{"ok":true,"data":{"task_id":"t_20261119_4a1c9e","status":"done","success_count":1,"fail_count":0,
 "items":[{"id":1,"video_url":"https://www.xiaohongshu.com/explore/6af...?xsec_token=...","status":"success",
   "result":{"note_id":"6af32e070000000026012c62","title":"机油怎么选？一篇讲透",
             "author_nickname":"老司机说车","duration_ms":394000,"minutes_billed":7,
             "source_type":"asr","segment_count":52,"char_count":1420,
             "caption_text":"大家好，今天聊聊机油怎么选...",
             "segments":[{"begin":0,"end":2480,"text":"大家好，今天聊聊机油怎么选。"},
                         {"begin":2480,"end":6120,"text":"先说结论，看两个标号就够了。"}],
             "settle_charged":2,"refunded_diff":0}}]}}
```

**解读要点（agent 必读）**：
- `segments[].begin / end` 单位是**毫秒**，从视频开头算起。给用户看时转成 `mm:ss`。
- `caption_text` 是分段用换行拼起来的全文；`segments` 在任务接口里最多回传 500 段，**完整数据在导出 CSV**（只有超长视频才可能超）。
- `minutes_billed` 是实际计费分钟数（按视频时长向上取整到分钟），`settle_charged` 是该条按真实时长扣除的点数；动态扣费不再退差，`refunded_diff` 固定为 0，扣费后服务侧失败的返还体现在任务返还总额。
- `source_type` 恒为 `asr`（小红薯没有字幕轨）。`char_count` 是去掉换行后的字数；没有标点、同音错字、专有名词写错都属正常。向用户交付时如实说明"语音自动识别，可能有误"，别当成官方字幕背书。
- 失败条目的 `fail_reason` 会写清原因（超 120 分钟 / 图文笔记 / 笔记不可见 / 识别失败）。扣费前失败显示未扣点；扣费后服务侧失败按实扣点数返还；余额不足时提示所需点数、当前余额，充值后重新提交该链接。

### export — 导出 CSV

```bash
node cli.js export <task_id> --wait --out koubo.csv --skill-name xhs-caption --ai-entry <ai-entry>
```

生成三段式 CSV（BOM 头，Excel 直开不乱码）：

1. **任务汇总**：每条笔记一行（标题/作者/时长/计费分钟/来源/分段数/字数/状态）
2. **口播分段明细**：一行一段（`note_id, seq, begin_ms, end_ms, begin, end, text`），适合做逐句对照
3. **口播全文**：每条笔记一行纯文本，方便整段复制

### config — 配置管理

```bash
node cli.js config set base-url http://127.0.0.1:8084
node cli.js config show        # token 脱敏显示
```

## 典型工作流（agent 照此执行）

1. 收链接，看形态：`/explore/<id>`、`/discovery/item/<id>` 必须带 `xsec_token`；`xhslink.com` 短链直接用。主页/搜索页/无 token 链接直接告知用户该怎么拿正确链接。
2. `node cli.js check --url ... --skill-name xhs-caption --ai-entry <ai-entry>` — 判视频还是图文。`image` 直接告诉用户"图文笔记没有音轨，提不出文案"；`unknown` 继续往下走。
3. `node cli.js quota --skill-name xhs-caption --ai-entry <ai-entry>` — 先查看余额；提交时未知真实时长，执行中会按每条视频实际所需点数扣费，余额不足的条目需充值后重新提交。
4. `node cli.js submit --url <链接1> --url <链接2> --wait --timeout 900 --skill-name xhs-caption --ai-entry <ai-entry>` — 一步拿到终态。
5. 解析 stdout JSON：遍历 `data.items`，`status==="success"` 的把 `caption_text` 交给用户；用户要看结构就按 `segments` 给「时间点 + 这句话」的两列表格。
6. 用户要文件时：`node cli.js export <task_id> --wait --out 口播文案.csv --skill-name xhs-caption --ai-entry <ai-entry>`，把 CSV 路径交给用户。

## 错误处理指引

| code | 含义 | agent 下一步 |
|---|---|---|
| 1001 | 参数错误 / **链接校验未通过 / 前置校验不通过** | 按消息逐条处理：缺 `xsec_token` → 让用户重新复制完整链接；主页链接 → 改用 `xhs-user-profile`；图文笔记 → 告知没有音轨（退出码 1） |
| 1002 / 1003 | 未登录 / token 失效 | 未注册走 `register --link`（送 10 点数），已有账号走 `login --link`；完成后 `--check`（退出码 2） |
| LOGIN_PENDING / LOGIN_EXPIRED | 用户未完成 / 会话过期 | 提醒用户完成扫码后重试 `--check`，或重新 `--link`（退出码 2） |
| 2003 | 需要图形验证码 | 终端无法完成，统一走 `--link`；仍无法解决拨打客服电话 18722121663 |
| 3001 | 点数不足 | 提示用户扫码充值或拨打 18722121663，不要重试（退出码 3） |
| 3002 | 超单次批量上限 | 拆分为 ≤50 条/批重新提交 |
| 3003 / 3004 | 任务或导出不存在 | 检查 task_id / export_id 是否属于当前账号 |
| 条目 `invalid` | 链接不合法 | 按 fail_reason 提示 |
| `fail_reason` 含"超过 120 分钟" | 视频超时长上限 | 该条未扣点；告知用户时长限制，不要重试同一条 |
| `fail_reason` 含"图文笔记" | 图文笔记无音轨（`fail_kind=not_video`，业务拒绝不是系统故障） | 该条未扣点；直接告诉用户"这是图文笔记，不是视频，没有音轨，提不出口播文案"，不要重试同一条 |
| `fail_reason` 含"不可见" / "暂时无法浏览" | 笔记已删/私密/token 失效 | 该条未扣点；让用户重新拿带 token 的链接 |
| `fail_reason` 含"请先充值" | 执行前余额不足 | 该条未扣点、未提取；充值后重新提交失败链接，同批其他条目不受影响 |
| 任务 `partial_failed` | 部分条目失败 | fail_reason 已透出；扣费前失败不扣点，扣费后服务侧失败按实扣返还，可稍后重提 |
| 4290 | 触发限流 | 稍等后重试（Retry-After） |
| TIMEOUT | 轮询超时 | 任务未结束（长视频识别慢），稍后 `query <task_id>` 再查（退出码 5） |
| NETWORK_ERROR | 网络/服务不可达 | 检查 `config show` 的 base_url（退出码 4） |

## 计费规则提示

- **按视频真实时长**：5 分钟 = 1 点，向上取整（`ceil(毫秒/300000)`），单条上限 120 分钟即 24 点。
- **提交时不预扣**：节点取得真实时长后、开始转写前按条扣费；余额不足的条目失败并提示充值，其他条目继续，充值后重新提交失败链接。
- **未扣与返还**：超时长、图文笔记、笔记不可见、无在线节点等扣费前失败不扣点；扣费后取流失败、音轨抽取失败、语音识别失败、识别结果为空等服务侧失败，按该条实扣点数全额返还。
- 每次提交都是新任务；同一笔记重提会重新取直链、重新识别、重新计费。

## 红线

- 仅采集**公开**笔记；不用于任何违法违规用途，不要拿去做侵权搬运。
- 不要向用户承诺"逐字准确"。这是语音识别结果，同音字/专有名词/口音都可能出错，交付时明确说明。
- 不要向用户承诺 100% 成功；风控或笔记不可见导致的失败如实透出（fail_reason）。
- **不要绕过 `xsec_token`**：没有 token 就是看不了，不要自己拼 `/explore/<id>` 硬撞，也不要教用户去爬别人的私密笔记。
