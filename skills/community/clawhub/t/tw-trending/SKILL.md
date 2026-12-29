---
name: tw-trending
slug: tw-trending
displayName: X/Twitter 趋势榜采集
version: 1.0.0
description: X/Twitter（Twitter）趋势榜采集工具。当用户想知道 X/Twitter 上现在什么话题最热、有哪些趋势/热搜话题，需要采集趋势名称、说明、分类/领域、帖文数文案，导出 CSV（Excel 直开），或提到"推特趋势/Twitter热搜/X趋势榜/推特热门话题/推特上在讨论什么"时使用本 skill。无需输入链接或关键词。走浏览器插件端采集（需采集节点已登录 X/Twitter 且被管理端设为「采集境外/境外专属」）。**1 点数/页（约 20 条/页，最多 2 页/40 条），按实采条数退差，零结果全额返还。**
---

# X/Twitter 趋势榜 Skill（tw-trending）

## AI 调用来源参数（必填）

所有会访问后端 API 的命令必须携带 `--skill-name tw-trending` 和 `--ai-entry <AI工具标识>`（例如 `claude-code`、`codex`、`workbuddy`）。IP 无需传递，由服务端自动获取。首次缺参会告警放行，第二次起拒绝。

示例：`node cli.js quota --skill-name tw-trending --ai-entry claude-code`。

封装「小红书能力平台」（FastAPI，`/api/v1`）的 CLI：提交页数 → 派发给已登录 X/Twitter 且设为境外专属的采集节点（插件端 `sites/twitter.js` 打开 `x.com/explore` 滚动采集）→ 导出 CSV（Excel 直开）。

- **能采什么**：趋势名称（`trend_name`）、说明（`description`）、分类/领域（`domain`）、帖文数文案（`posts_count_text`）、原始数据（`raw_json`）。
- **计费方式**：1 点数/页（每页约 20 条，最多 2 页/40 条），按实采条数退差；零结果全额返还。
- **★ 依赖境外采集节点**：任务只会派给管理端节点页点过「采集境外」的节点，且该节点的浏览器需已登录 X/Twitter。
- **不支持**：指定关键词搜索（用 `tw-search`）、地区/语言切换（跟随节点账号的 X/Twitter 地区设置）；趋势为实时数据，每次任务重新采集。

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
- **AI agent / 非交互环境**：stdout JSON 的 `message`（主动 `pay` 时是 `qr_markdown` / `qr_image` / `qr_file`）携带二维码图片（Markdown data URI）与本地文件路径，可转述给用户或提供充值页地址 `{服务地址}/recharge.html`。
- **主动充值**：`node cli.js pay --yuan 50 --skill-name tw-trending --ai-entry <ai-entry>`（默认 10 元；可加 `--channel alipay` 或 `--channel wechat`）。
- **不想自动充值**：设环境变量 `XHS_NO_AUTO_PAY=1`。
- 换算：**1 元 = 10 点**。

## 收费价格

- **点数换算：0.1 元 = 1 点数。**
- **每页 1 点数 = 0.1 元**（每页约 20 条，最多 2 页/40 条）；按实采条数退差。

## 参数（提交前必读）

| 参数 | 取值 | 默认 |
|---|---|---|
| `--pages` | 采集页数，整数 1~2（最多 40 条） | 1 |
| `--wait` | 等待任务跑完再返回（默认超时 300s） | 关 |
| `--force` | 已失效（后端无去重，重提即新任务） | 关 |

- 无需 `--url` / `--keyword`，本能力不接受链接参数。
- 实际下发目标条数 `target_count = pages × 20`（插件单次上限 50 条）。

## 前置条件

- **Node.js ≥ 18**（使用内置 fetch，零 npm 依赖）。
- 首次使用先 `register --link` 或 `login --link`，成功后 token 自动保存。
- 配置文件在 `~/.xhs-platform/config.json`，可用 `XHS_CONFIG_PATH` 覆盖。
- 后端地址默认 `https://st.aidata366.com`，可用 `config set base-url <url>` 或单次 `--base-url` 覆盖。
- **⚠️ 采集节点要求**：管理端节点页设为「采集境外」，插件在线，浏览器已登录 X/Twitter。

## 输出规约（重要）

- **stdout 只输出 JSON**：成功 `{"ok":true,"data":{...}}`，失败 `{"ok":false,"code":<码>,"message":"..."}`。
- 交互提示、轮询进度走 **stderr**，不要解析。
- 退出码：`0` 成功；`1` 参数/用法错误；`2` 认证失败；`3` 点数不足；`4` 网络/服务不可达；`5` 其它业务错误。

## 命令清单

```
node cli.js register --link --skill-name tw-trending --ai-entry <ai-entry>
node cli.js login --link --skill-name tw-trending --ai-entry <ai-entry>
node cli.js submit [--pages 1|2] [--wait] --skill-name tw-trending --ai-entry <ai-entry>
node cli.js query <task_id> [--wait] --skill-name tw-trending --ai-entry <ai-entry>
node cli.js export <task_id> [--wait] [--out tw_trending.csv] --skill-name tw-trending --ai-entry <ai-entry>
node cli.js quota --skill-name tw-trending --ai-entry <ai-entry>
node cli.js version
```

### submit

```bash
node cli.js submit --pages 1 --wait --skill-name tw-trending --ai-entry <ai-entry>

# 要尽量多的趋势（2 页，最多 40 条）
node cli.js submit --pages 2 --wait --skill-name tw-trending --ai-entry <ai-entry>
```

### export

```bash
node cli.js export <task_id> --wait --out 趋势榜.csv --skill-name tw-trending --ai-entry <ai-entry>
```

CSV 两段：`# 任务汇总`（`client_id,requested_pages,status,collected_count,settle_charged,refunded_diff,fail_reason`）+ `# X/Twitter趋势榜明细`（`trend_name,description,domain,posts_count_text,raw_json,fetched_at`）。

## 典型工作流（agent 照此执行）

1. **确认登录**：`node cli.js quota --skill-name tw-trending --ai-entry <ai-entry>`。
2. **采 1 页试水**：`submit --pages 1 --wait`，检查趋势条数与内容。
3. **需要更多**：按需 `--pages 2` 重新提交（重提即新任务、重新扣点）。
4. **导出**：`export <task_id> --wait --out 趋势榜.csv`。
5. **汇报**：说清实采条数、实收点数（`settle_charged`）、是否零结果返还，并按用户要求摘录趋势名称。

## 错误处理指引

| 现象 / code | 含义 | 该怎么做 |
|---|---|---|
| `1001` | 页数越界（>2）或传了不支持的参数 | 按提示修正；不会扣费 |
| 任务 `failed` + 无可用节点 | 没有在线且设为「采集境外」的节点 | 提示用户设「采集境外」并确认插件在线；全额返还 |
| 任务 `failed` + 未登录 | 节点浏览器未登录 X/Twitter | 让用户登录后重提；全额返还 |
| `collected_count = 0` | 页面未加载出趋势 / 接口异常 | 已全额返还，可稍后重试或让用户检查节点浏览器是否正常打开 x.com/explore |
| 任务 `failed` + 业务不可用 | 趋势数据不可用（`fail_kind=unavailable`） | 如实告知，**不返还** |
| `NETWORK_ERROR` | 服务不可达 / 超时 | 检查网络与 base_url |
| `1002` | 未登录 / token 失效 | 执行 `login --link` |
| `3001` | 点数不足 | 告知余额与本次所需点数，由用户决定是否充值 |

## 计费规则提示

- **1 点数/页**（每页约 20 条），预扣 `pages × 1`。
- 实采不足目标条数（`pages × 20`）→ 按实采条数折算退差（`refunded_diff`）。
- 零结果 / 节点异常 / 未登录 / 无可用节点 → **全额返还**。
- 趋势业务侧不可用（`unavailable`）→ **不返还**。

## 红线

- **不要承诺「一定能采到」**：趋势是实时数据，受节点所在地区与 X/Twitter 页面状态影响。
- **不要编造趋势**：以导出的 CSV / `result.notes` 为准。
- **要指定关键词请用 `tw-search`**，本 skill 只采探索页趋势榜。
- **不要把 token 写进日志或聊天记录**。
