# report — 运营报表查询

> 查两套不同的数：账号数据页的**本期增量**用 `report period`；绩效报表页的核心指标、作品排行、粉丝趋势用 `report fetch`。
> 全公司累计总数用 `report overview`。`list-accounts` 的 `overview` 只是当前页每个账号自己的数，不要拿来回答「总视频数 / 总播放量」。
> 需要账号的 `mediaCustomerId` 时，先 `list-accounts --json-out`（参见 `references/list-accounts.md`）。

---

## 常用场景速查

| 用户意图              | 命令                                                                        |
| --------------------- | --------------------------------------------------------------------------- |
| 账号总览 / 总视频数 / 总粉丝 / 总播放 / 图文累计 | `siluzan-cso report overview`                                  |
| 本期阅读数 / 本期获赞数 / 本期粉丝数 | `siluzan-cso report period --content post --days 7`            |
| 本期播放量 / 本期视频获赞 | `siluzan-cso report period --content video --media YouTube`    |
| 某个账号的本期增量    | `siluzan-cso report period --maids <账号ID> --content post`                 |
| 查某账号近期运营数据  | `siluzan-cso report fetch --media <平台> --maids <账号ID>`                  |
| 查整个平台的汇总数据  | `siluzan-cso report fetch --media <平台>`                                   |
| 近 N 天数据           | `siluzan-cso report fetch --media <平台> --days <N>`                        |
| 哪条视频播放最高      | `siluzan-cso report fetch --media <平台> --include works --order play`      |
| 查粉丝趋势（按天/周） | `siluzan-cso report fetch --media <平台> --include fans-trend --method Day` |

---

## 平台名称对照表

| 用户常说       | `--media` 参数值        |
| -------------- | ----------------------- |
| 抖音           | `Douyin`                |
| TikTok         | `TikTokBusinessAccount` |
| YouTube        | `YouTube`               |
| 微信视频号     | `Wechat`                |
| Instagram / IG | `Instagram`             |
| Facebook / FB  | `Facebook`              |
| Twitter / X    | `Twitter`               |
| Kwai / 快手    | `Kwai`                  |

---

## 账号数据：总览累计

对应页面「账号总览」。接口 `GET /query/media-account/v1/getOverviewSummary`。数字是当前数据权限下、当前筛选的全部账号累计，与网页账号列表同一范围。没有日期，不受列表分页影响。

视频和图文同时返回，不要只报视频：

| 块 | 字段 | 页面文案 |
| --- | --- | --- |
| 账号 | `accountCount` / `fansCount` | 账号数 / 总粉丝数 |
| `video` | `count` / `playCount` / `diggCount` / `commentCount` | 总视频数 / 总播放量 / 获赞数 / 总评论数 |
| `post` | `count` / `viewCount` / `diggCount` / `commentCount` | 总帖文数 / 总阅读数 / 获赞数 / 总评论数 |

`playCount` 或 `viewCount` 为 null 时，页面显示 —。Instagram 不计入播放量，YouTube 帖文不计入阅读数。

作品累计和粉丝合计始终在这个接口里。选中 TikTok、YouTube、Facebook、Instagram 其中之一时，同一响应另有该平台账号接口的合计：`platformTotalLike`、`platformViewCount`、`platformVideoCount`、`platformFanCount`、`platformFollowsCount`、`platformMediaCount`。旁边的 `*AccountCount` 是已经同步到的账号数。为 0 时合计是 null，不能当成 0，也不能用 `diggCount` / `playCount` / `videoCount` 代替。全平台、LinkedIn、X 不返回这一组。逐账号仍看 `list-accounts` 的 `overview.platform*`。

```bash
siluzan-cso report overview
siluzan-cso report overview --media YouTube
siluzan-cso report overview --domestic
```

账号列表明细仍用 `list-accounts`。每一行同时有视频字段和帖文字段。

## 账号数据：本期增量

对应页面「本期表现与趋势」。接口 `GET /cso/v1/accountData/GetIncrementalData`。数字是所选日期内的新增，不是历史累计。

```bash
# 默认近 7 天、外贸全部账号，帖文和视频都出
siluzan-cso report period

# 只要帖文口径：本期阅读数、本期获赞数、本期评论数、本期粉丝数
siluzan-cso report period --content post --days 7

# 只要视频口径：本期播放量、本期获赞数
siluzan-cso report period --content video --media YouTube --maids <账号ID>

# 内贸
siluzan-cso report period --media Douyin --content video
siluzan-cso report period --domestic
```

| `--content` | 页面上的名称 | 字段 |
| --- | --- | --- |
| `post` | 本期阅读数 | `newPostViews` |
| `post` | 本期获赞数 | `newPostLike` |
| `post` | 本期评论数 | `newPostComment` |
| `post` | 本期帖文数 | `newPost` |
| `post` | 本期粉丝数 | `newFans` |
| `video` | 本期播放量 | `newPlay` |
| `video` | 本期获赞数 | `newLike` |
| `video` | 本期评论数 | `newComment` |
| `video` | 本期视频数 | `newVideo` |
| `video` | 本期粉丝数 | `newFans` |

不传 `--content` 时两边都出，获赞和评论会分成「本期帖文…」和「本期视频…」，避免把阅读数和播放量加在一起。

Instagram 的阅读数、播放量接口不返回，这两项是 `—`。某个账号没写到区间最后一天时，`accounts[].syncNote` 会说明停在哪一天。Twitter 不在这组接口里。

`--days` 默认 7，从昨天往回算。`--start` / `--end` 用 `YYYY-MM-DD`，按 UTC 日。

## 绩效报表

`report fetch` 对应绩效报表和作品数据，不是账号数据页的本期卡片。对话里看数用它的 Markdown。要和网页同一套固定版式时，拉数后执行 `report render`，章节和禁止项见 `report-templates/cso-performance-report.md`。

```bash
siluzan-cso report fetch --media TikTokBusinessAccount --maids <账号ID> --json-out ./snap-cso
siluzan-cso report render --data ./cso-performance-report.json --snapshot-dir ./snap-cso
```

## 示例

```bash
# 默认近 30 天，某账号核心指标 + 视频排行
siluzan-cso report fetch --media TikTokBusinessAccount --maids <账号ID>

# 近 7 天
siluzan-cso report fetch --media TikTokBusinessAccount --maids <id> --days 7

# 自定义日期区间
siluzan-cso report fetch --media YouTube --maids <id> --start 2026-01-01 --end 2026-03-31

# 多账号同时查询（同一平台）
siluzan-cso report fetch --media TikTokBusinessAccount --maids <id1> <id2> <id3>

# 不指定账号，查该平台所有账号的汇总
siluzan-cso report fetch --media YouTube --days 30

# 按播放量排序找最佳视频
siluzan-cso report fetch --media TikTokBusinessAccount --include works --order play

# 按周查近 90 天粉丝趋势
siluzan-cso report fetch --media YouTube --days 90 --method Week --include fans-trend
```

---

## `--include` 可查询模块

不传 `--include` 时默认查所有模块：

| 模块名               | 含义                                   |
| -------------------- | -------------------------------------- |
| `operation`          | 核心运营指标（播放、互动、粉丝增量等） |
| `total-fans`         | 当前总粉丝数                           |
| `fans-analysis`      | 粉丝画像                               |
| `works`              | 视频明细（可按播放/点赞/完播排序）     |
| `fans-trend`         | 粉丝趋势                               |
| `new-fans-trend`     | 新增粉丝趋势                           |
| `comment-trend`      | 评论趋势                               |
| `hot-topic`          | 热门话题                               |
| `hot-comment-word`   | 热门评论词云                           |
| `comment-top10`      | Top10 热门评论                         |
| `video-duration`     | 视频时长分布                           |
| `video-distribution` | 视频流量分布                           |
| `homepage-visit`     | 主页访问数据                           |

**`--order` 可选值**（配合 `--include works`）：`play`（播放）/ `digg`（点赞）/ `fullplay`（完播）

---

## `--method` 聚合维度

| 值            | 含义 | 适用场景             |
| ------------- | ---- | -------------------- |
| `Day`（默认） | 按天 | 近 7~30 天细粒度分析 |
| `Week`        | 按周 | 近 2~3 个月趋势      |
| `Moth`        | 按月 | 年度趋势             |

---

## AI 行为规则

1. 用户要看账号总览、总视频数、总粉丝数、总播放量、图文累计，或单平台的账号获赞、频道播放、公开视频、主页获赞、正在关注、账号作品数合计时，用 `report overview`，单平台加上 `--media`。视频和图文都在返回里，不要只报视频。不要把 `list-accounts` 当前页加总。平台合计只看 `platform*` 和对应 `*AccountCount`，不要用 `diggCount` / `playCount` / `videoCount` 代替。逐账号才读 `list-accounts`。
2. 用户说「本期阅读数 / 本期获赞数 / 本期粉丝数 / 本期播放量」时，用 `report period`。帖文加 `--content post`，视频加 `--content video`。不要用 `report overview` 或 `report fetch` 的总粉丝回答。
3. 用户提到具体平台但没有账号 ID 时，先用 `list-accounts --json-out` 落盘获取，再把 `mediaCustomerId` 传给 `--maids`。要对比某一个账号的视频数和帖文数时，读该行 `overview`，不要改用全公司汇总。
4. 用户要的是历史累计（总粉丝、总播放、总阅读、总视频数）时，用 `report overview`，不要调 `report period`。
5. 未指定时间范围时，`report period` 默认近 7 天，`report fetch` 默认近 30 天，并告知用户。
6. 用户要固定版式的绩效报表或可转 PDF 的报告时，按 `report-templates/cso-performance-report.md`：`report fetch --json-out` 之后写只含 `meta` / `narrative` 的 JSON，再 `report render`。模板整份报告在一页里，打印 PDF 也是一页，不手写 HTML。`report download` 只下载网页里已经导出过的 PDF。

---

## 交叉引用

- 获取账号 mediaCustomerId → 参见 `references/list-accounts.md`
