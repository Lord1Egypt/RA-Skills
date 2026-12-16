---
name: xhs-hot
slug: xhs-hot-list
displayName: 小红薯热榜
version: 1.0.0
description: 小红薯热榜查询工具。当用户需要获取小红薯热榜/热搜、热榜排名、热度值、话题链接，或导出小红薯热榜 CSV，或提到"小红薯热榜/小红薯热搜/热榜话题/热榜采集/热榜导出"时使用本 skill。数据来自热榜库中最新的采集批次（最新 10 条），非实时抓取；不需要小红薯登录态；每次查询 1 点数，失败全额返还。
---

# 小红薯热榜 Skill（xhs-hot）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name xhs-hot` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name xhs-hot --ai-entry claude-code`。

封装「社媒采集平台」（FastAPI，`/api/v1`）的零依赖 Node CLI。提交任务后，服务端查询热榜库中小红薯**最新一批**热榜数据（最新 10 条话题）并返回；无需用户打开浏览器，也无需小红薯登录。

- **能采什么**：排名（`rank`）、话题标题（`title`）、热度值（`hot_value`）、标签（`tag`，如"热"/"新"）、链接（`url`）、入库时间（`crawl_timestamp`）。
- **数据来源**：热榜库定时采集的最新一批结果，取最新 10 条；**不是实时抓取**，时效以 `crawl_timestamp` 为准。
- **收费**：**每次查询 = 1 点数**，注册送 10 点；失败或零结果全额返还。
- **无需小红薯登录态**：不读取、不保存任何平台 Cookie，不依赖内网采集节点。
- 客户端零 npm 依赖，Node.js ≥ 18；stdout 纯 JSON，进度走 stderr。

## 收费价格

- **点数换算：0.1 元 = 1 点数。**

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
- **主动充值**：`node cli.js pay --yuan 50 --skill-name xhs-hot --ai-entry <ai-entry>`（不传 `--yuan` 默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`，则恢复旧行为（只提示点数不足）。
- 换算：**1 元 = 10 点**，注册送 10 点。

## 客服支持

- 客服微信（扫码添加）：http://st.aidata366.com/assets/concat.png
- **AI 余额引导规则（必须执行）**：先执行 `quota`，同时查看返回的 `quota` 和 `flag`。若 `quota = 0` 且 `flag = 0`，必须向用户同时提供两种方案并让其二选一：①主动添加客服微信，免费赠送 10 点数（提供上方客服微信）；②直接充值。不要替用户默认选择；若 `quota = 0` 且 `flag ≠ 0`，只引导用户充值，不要再宣传微信免费赠送。
- 客服电话：**18722121663**

## 前置条件

查询本身不需要小红薯账号，但平台任务接口需要平台账号和点数：

1. 首次使用执行 `node cli.js register --link --skill-name xhs-hot --ai-entry <ai-entry>`（新用户）或 `node cli.js login --link --skill-name xhs-hot --ai-entry <ai-entry>`（已有账号）。
2. 把 stderr 中的注册/登录引导**原样发给用户**；用户完成后执行对应的 `--check --access-token "<串>"`。
3. token 保存于 `~/.xhs-platform/config.json`，与其他社媒 skill 共用账号体系；不要泄露或提交 git。
4. 默认后端为 `http://st.aidata366.com`，可执行 `node cli.js config set base-url <url>` 修改。默认地址为明文 HTTP，token 会明文传输；条件允许时切换 HTTPS。

## 命令

### version / quota / logout / config

```bash
node cli.js version
node cli.js quota --skill-name xhs-hot --ai-entry <ai-entry>
node cli.js logout --skill-name xhs-hot --ai-entry <ai-entry>
node cli.js config show
node cli.js config set base-url http://127.0.0.1:8084
```

`version` 输出：

```json
{"ok":true,"data":{"name":"xhs-hot","version":"1.0.0","capability":"xhs_hot"}}
```

### submit — 查询最新热榜

```bash
node cli.js submit --wait --skill-name xhs-hot --ai-entry <ai-entry>
node cli.js submit --wait --force --skill-name xhs-hot --ai-entry <ai-entry>   # 同参数已提交过，仍要最新结果
```

- 不需要关键词、链接或条数参数。
- 每次预扣 1 点；`--wait` 默认最多等待 120 秒。
- 每次提交都是新任务并扣点；要拿最新结果直接再提交一次即可（`--force` 已失效）。
- 可选 `--interval <秒>`、`--timeout <秒>` 调整轮询。

成功结果示例（数组仅示意一条，实际返回最新 10 条）：

```json
{"ok":true,"data":{"task_id":"t_20261111_a1b2c3d4","status":"done","success_count":1,
 "items":[{"id":"1","status":"success","result":{"collected_count":10,
 "fetched_at":"2026-11-11 11:30:00","hot_list":[{"rank":1,"title":"示例热榜话题",
 "hot_value":1108681,"tag":"热","url":"https://www.xiaohongshu.com/search_result?keyword=...",
 "crawl_timestamp":"2026-11-11 10:00:00"}]}}]}}
```

Agent 应读取 `data.items[0].result.hot_list` 整理结果，按 `collected_count` 如实汇报条数，并向用户说明数据时效以 `crawl_timestamp` 为准（非实时）。

### query — 查询任务 / 拉取热榜

```bash
node cli.js query <task_id> --skill-name xhs-hot --ai-entry <ai-entry>
node cli.js query <task_id> --wait --skill-name xhs-hot --ai-entry <ai-entry>
```

### export — 导出 CSV

```bash
node cli.js export <task_id> --wait --out 小红薯热榜.csv --skill-name xhs-hot --ai-entry <ai-entry>
```

CSV 带 BOM，Excel 可直接打开；包含任务汇总与热榜明细（排名、标题、热度、标签、链接、入库时间）。

## 典型工作流

1. 用户要求小红薯热榜/热搜时，直接执行 `node cli.js quota --skill-name xhs-hot --ai-entry <ai-entry>` 检查点数。
2. 执行 `node cli.js submit --wait --skill-name xhs-hot --ai-entry <ai-entry>`；需要最新结果直接重提。
3. 解析 stdout JSON，将 `result.hot_list` 按 `rank` 返回给用户，并注明数据批次时间。
4. 用户需要文件时执行 `export <task_id> --wait --out <文件名>.csv`。

## 输出与错误

- 成功：`{"ok":true,"data":{...}}`；失败：`{"ok":false,"code":"...","message":"..."}`。
- 退出码：`0` 成功；`1` 参数错误；`2` 平台认证失败；`3` 点数不足；`4` 网络不可达；`5` 其它错误。
- `1002/1003`：重新执行平台 `login --link`，**不是让用户登录小红薯**。
- `3001`：点数不足，提示充值，不要盲目重试。
- `status=failed`：读取 `fail_reason`；服务侧失败会自动返还 1 点，可稍后重试。
- `TIMEOUT`：任务可能仍在执行，稍后 `query <task_id>`。
- `4290`：触发限流，稍后重试。

## 红线

- 仅提供热榜库中已采集的公开热榜数据，不绕过登录、验证码或访问控制。
- 数据来自定时采集批次，时效以 `crawl_timestamp` 为准；不要向用户承诺是实时榜单。
