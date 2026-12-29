---
name: tw-rank
slug: tw-rank
displayName: X/Twitter 账号影响力榜单
version: 1.0.0
description: X/Twitter（Twitter）账号影响力榜单工具。输入一批账号名（screen_name），批量采集账号资料与近期推文，按粉丝量级 + 近期互动 + 认证加权计算影响力排名并输出。当用户要做达人/竞品账号盘点、KOL 对比、企业家/行业账号影响力分析时使用。触发词：推特影响力排名、X 账号对比、KOL 榜单、twitter rank、账号影响力分析。数据走本地 8084 适配层（已登录 X 的采集节点），免登录 token、不扣点数。
---

# X/Twitter 影响力榜单 Skill（tw-rank）

批量采集账号资料与近期推文（适配层内部为每个账号并发一个 tw_user 任务），
按 `score = 粉丝数 + 近期互动×10 + 认证加成 100000` 排序输出影响力排名。

## 前置条件

本地 8084 服务已启动且带 `/api/tw/*` 适配层，至少一个已登录 X/Twitter 的采集节点
在线（管理端已设「境外专属」）。适配层默认仅允许本机调用。

## 使用

```bash
node cli.js --accounts "elonmusk,sama,naval"
node cli.js --accounts "elonmusk,sama,billgates" --tweets-per-account 5
node cli.js --csv rank.csv
```

## 参数

| 参数 | 说明 |
|---|---|
| `--accounts` | 账号列表（screen_name 逗号分隔，最多 20 个）；缺省用内置企业家名单 |
| `--tweets-per-account` | 每人纳入互动统计的最近推文数 1-20，默认 3 |
| `--csv` | 导出 CSV（数组字段 `ranking`） |
| `--base-url` | 本地适配层地址，默认 `http://127.0.0.1:8084`（或 `TWLOCAL_BASE_URL`） |
| `--timeout` | 请求超时秒数，默认 600（多账号串行排队） |

## 输出

`{ok, accounts, ranking:[{rank, screen_name, nickname, followers, verified, tweets:[...], tweets_collected, engagement, score, url}]}`（失败的账号条目带 `ok:false, error`）。

## 与其它包的关系（查重说明）

- 单个账号主页采集请用 `tw-user`；本包是批量编排（N 个 tw_user + 排名）。
- `skills_new/twlocal-*` 的 Python 版本与本包功能重复，本包为 cli.js 正式结构版。
