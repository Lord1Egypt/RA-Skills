# 口语 → 命令与参数路由

## 一、先选命令（按序命中即停）

1. 提到「找博主 / 选号 / 达人筛选 / 报价筛选 / 找美妆博主 / 按粉丝找达人 / 搜博主昵称」（目标是要**博主名单**，哪怕条件带笔记关键词、报价、粉丝）→ `blogger-search-cli.js`
2. 提到「有哪些类目 / 人设 / 二十大人群 / 行业特色画像 / 热门活动 / 筛选字典」→ `blogger-filters-cli.js`
3. 提到「内容广场 / 商业笔记 / 爆款选题 / 对标笔记 / 8 大榜单（小红书热门、产品种草、电商推广、蒲公英合作、客资收集、电商热门、种草直达、应用推广）」（目标是要**具体商业笔记案例**，含榜 4 按创作者报价/粉丝看合作案例笔记）→ `content-square-cli.js`
4. 仅说「蒲公英」未说明要找笔记还是找博主 → 追问（[ask.md](ask.md)）

---

## 二、内容广场（`content-square-cli.js`）

按序命中即停：

1. 提到「小红书热门 / 全平台热门」→ `--type 1`，类目用 `--category`
2. 「产品种草」→ `--type 2`
3. 「电商推广」→ `--type 3`；「商品推广/直播」→ `--marketing-target`
4. 「蒲公英合作 / 合作案例榜」→ `--type 4`
5. 「客资收集 / 留资」→ `--type 5`
6. 「电商热门」→ `--type 6`
7. 「种草直达」→ `--type 7`
8. 「应用推广 / 下载 / 小程序」→ `--type 8` + `--sub-biz-type`
9. 只说「内容广场 / 蒲公英热门」未指榜 → 追问榜单（[ask.md](ask.md)）

### 内容广场筛选项关键词

| 用户说 | 参数 |
| --- | --- |
| 发现 / 推荐流 | `--placement 1` |
| 搜索 | `--placement 2` |
| 视频内流 / 内流 | `--placement 3` |
| 图文 | `--note-type 1` |
| 视频 | `--note-type 2` |
| 博主合作 | `--content-type 1` |
| 用户笔记 / UGC | `--content-type -1` |
| 测评 | `--theme "测评类"` |
| 开箱 | `--theme "开箱"` |
| 近一周 | `--time 7` |
| 按曝光 | `--sort 1` |
| 按阅读率 | `--sort 3` |

行业口语：美妆/护肤优先 `--industry "美妆个护"`（种草类榜）或电商类目 `彩妆/香水/美妆工具` / `美容护肤/美体/精油`；母婴 → `"母婴"`；家居 → `"家居家装"`；零食饮料 → `"食品饮料"`；数码 → `"3C数码"`。

---

## 三、找博主（`blogger-search-cli.js` + `blogger-filters-cli.js`）

涉及树形词（博主类目、人设、擅长内容、题材、二十大人群、笔记类目、消费行为、行业特色画像、地域、行业推荐、热门活动）时，**先跑 `blogger-filters-cli.js --key <键> --search <词>`** 取标准值再组装找博主命令。

### 找博主口语对照

| 用户说 | 参数 |
| --- | --- |
| 搜写过「咖啡」笔记的博主 | `--keyword "咖啡" --search-type 1` |
| 按昵称搜博主 | `--keyword "xxx" --search-type 0` |
| 粉丝 1 万到 5 万 / 10 万以上 | `--fans-count "10000:50000"` / `--fans-count "100000:"` |
| 女性粉丝多 / 25-34 岁粉丝多 | `--fans-gender 2` / `--fans-age 3` |
| 高消费粉丝 / 苹果用户粉丝 | `--fans-consumption 2` / `--fans-device-brand "苹果"` |
| 只要图文博主 / 只要视频博主 | `--note-type 1` / `--note-type 2` |
| 个人博主 / 机构 MCN 博主 | `--signed 0` / `--signed 1` |
| 图文报价 1 千到 1 万 / 视频报价 2 万以内 | `--pic-price "1000:10000"` / `--video-price ":20000"` |
| 48 小时回复率 80% 以上 | `--reply-48h "80:"` |
| 千赞笔记比例 20% 以上 | `--thousand-like "20:"` |
| 最近合作过美妆个护行业 | `--coop-industry "美妆个护"` |
| 只要优质博主 / 新锐博主 / 明星 | `--high-quality` / `--new-high-quality` / `--is-star` |
| 笔记直播都能合作 | `--note-and-live` |
| 剔除低活 / 剔除掉粉 | `--exclude-low-active` / `--exclude-fans-down` |
| 按互动排序 / 按图文报价从低到高 | `--column mEngagementNum --sort desc` / `--column picturePrice --sort asc` |
| 按粉丝增速排序 / 按 48h 回复率排序 | `--column fans30GrowthRate` / `--column inviteReply48hNumRatio` |
| 营销目标看曝光成本 / 种草互动成本 | `--market-target estimateAllCpm` / `--market-target estimateEngageCost` |
