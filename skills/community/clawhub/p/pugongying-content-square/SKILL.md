---
name: pugongying-content-square
display_name: 小红书蒲公英广场
display_name_en: PuGongYing Square & Blogger Search
description: "小红书蒲公英只读技能：支持「内容广场」8 大榜单商业笔记快照，以及「找博主（笔记博主广场）」关键词/多维筛选选号与筛选字典查询；服务种草选题、达人筛选、报价对标与投放灵感。触发词：蒲公英、内容广场、找博主、笔记博主广场、达人选号、博主筛选、产品种草、客资收集、种草直达、电商热门、商业笔记、爆款选题、pugongying、pgy。不是小红书全站笔记搜索，不登录不发布不编造数据。需在 www.guaikei.com 开通 GUAIKEI_API_TOKEN（第三方付费服务，按量 / 包月，包月单次最多 10 条）。抖音、快手不要用本技能。"
description_zh: "只读拉取小红书蒲公英内容广场 8 榜商业笔记快照，以及笔记博主广场多维找博主与筛选字典；需 GUAIKEI_API_TOKEN，可用 --dry-run 免 Key 先验参。"
description_en: "Read-only Xiaohongshu Pugongying Content Square (8 boards) + Note Blogger Square search & filter dictionaries. Needs GUAIKEI_API_TOKEN; --dry-run works without a key."
examples_zh:
  - "产品种草里美妆个护最近什么笔记在跑？"
  - "小红书热门美食类目只要视频，拉一页样例"
  - "客资收集家居家装发现页，看近 7 日按阅读率"
  - "蒲公英找美妆护肤类目、粉丝 1-5 万、按互动排序的博主"
  - "找近 30 天有直播、笔记和直播都能合作、场均销售额 5000 以上的达人"
  - "找北京的美食博主，粉丝 1 万以上且北京/福建粉丝占比高"
  - "查一下蒲公英找博主里二十大人群有哪些户外相关标签"
examples_en:
  - "What notes are running in product-seeding for beauty & personal care?"
  - "Hot board food category, video only—pull a page of samples"
  - "Lead-gen home & décor on Discover, last 7 days sorted by read rate"
  - "Find beauty & skincare bloggers on Pugongying with 10k-50k fans sorted by engagement"
  - "Find bloggers who support both note and live deals with avg live GMV >= 5000"
  - "Find Beijing food bloggers with >= 10k fans and fans located in Beijing or Fujian"
summary: 蒲公英内容广场 8 榜商业笔记 + 笔记博主广场多维找博主与筛选字典只读技能
license: MIT
version: 1.1.0
author: "GUAIKEI"
metadata:
  openclaw:
    primaryEnv: GUAIKEI_API_TOKEN
    homepage: https://www.guaikei.com
    emoji: "🌼"
    requires:
      bins:
        - node
      env:
        - GUAIKEI_API_TOKEN
    envVars:
      - name: GUAIKEI_API_TOKEN
        required: true
        description: >-
          在 www.guaikei.com 开通的 API TOKEN，第三方付费服务：按量 / 包月（内容广场、找博主包月单次均最多 10 条；筛选字典同步查询不扣费）
      - name: GUAIKEI_ENABLE_LOG
        required: false
        description: 可选。设为 1 时将成功与空结果 JSON 写入系统临时目录（与 --save 等效），默认不落盘。
  tags:
    - "蒲公英"
    - "内容广场"
    - "找博主"
    - "笔记博主广场"
    - "达人选号"
    - "小红书"
    - "产品种草"
    - "客资收集"
    - "种草直达"
    - "商业笔记"
    - "爆款选题"
    - "对标笔记"
    - "pugongying"
    - "pgy"
    - "xiaohongshu"
examples:
  - '内容广场·产品种草美妆个护 → node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10'
  - '内容广场·小红书热门美食视频 → node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 1 --category "内容类目#美食" --note-type 2 --limit 10'
  - '内容广场·客资收集家居发现页 → node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 5 --industry "家居家装" --placement 1 --limit 10'
  - '内容广场·免 Key 先验参 → node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10'
  - '找博主·先查筛选字典 → node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key content_tags --search "美妆"'
  - '找博主·关键词搜笔记 → node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --keyword "咖啡" --limit 10'
  - '找博主·类目+粉丝+互动排序 → node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美妆,面部保养,面部清洁" --fans-count "10000:50000" --column mEngagementNum --limit 10'
  - '找博主·直播带货+笔记直播均可合作 → node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --live-count "1:10" --avg-viewer "1000:" --avg-gmv "5000:" --note-and-live --column avgAgmv90d --limit 10'
  - '找博主·地域+粉丝地域 → node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美食" --location "北京,东城区" --fans-location "北京,福建" --fans-count "10000:" --limit 10'
  - '找博主·免 Key 先验参 → node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --dry-run --keyword "咖啡" --limit 10'
---

# 小红书蒲公英广场（内容广场 + 找博主）

只读拉取小红书蒲公英两大公开能力，输出统一 JSON 信封（`assets/output_envelope.schema.json`）：

1. **内容广场**（`content-square-cli.js`）：「学内容 → 创意灵感 → **内容广场**」8 大榜单商业笔记快照。**不是**小红书全站关键词搜索。
2. **找博主**（`blogger-search-cli.js` + `blogger-filters-cli.js`）：「找博主 → **笔记博主广场**」按关键词与多维条件选号，并提供筛选字典同步查询。

> **第三方付费**：GUAIKEI API（`www.guaikei.com`，自备 `GUAIKEI_API_TOKEN`）。技能免费；数据按量 / 包月。内容广场与找博主**包月单次均最多 10 条**，按量最多 **1000** 条（找博主按量默认 20 条、每页 20 条；筛选字典同步查询不扣费）。`--dry-run` **免 Key** 可先验参。开通 → https://www.guaikei.com 。

## 1. 执行前置

1. **绝对路径**：`node "{baseDir}/scripts/pugongying/<脚本>.js" …`。`{baseDir}` 为 OpenClaw/ClawHub 官方占位符（含本 `SKILL.md` 的目录）；须解析为绝对路径，禁止原样拼进命令。
2. 真拉取（含查筛选字典）须配置 `GUAIKEI_API_TOKEN`；未配置 → `AUTH_REQUIRED`。可先 `--dry-run`。
3. **一次一条命令**，等结束；禁止并发同参。内容广场与找博主单次默认最多等 120 秒，可用 `--max-wait <秒>` 调整（10–900）。首次创建任务的请求最多会占用 20 秒，`--max-wait` 小于 20 且网络卡住时，总耗时可能到约 20 秒。宿主命令超时更短时，把 `--max-wait` 设得比它至少小 10 秒，并保证宿主超时不少于 30 秒。
4. 榜单或筛选条件不清先追问（[ask.md](references/ask.md)）。
5. **找博主树形筛选先查字典**：涉及博主类目、博主人设、擅长内容、内容题材、二十大人群、笔记类目、预估消费行为、行业特色画像、地域、行业推荐、热门活动时，**先跑 `blogger-filters-cli.js --key <键> --search <词>`** 取准确值再跑找博主。错别字常返回空列表且按量套餐下请求成功仍按 1 页计费。
6. Windows：中文用双引号传统 flag。勿把 `--json-args` 当 PowerShell 兜底。
7. `--version` / `--doctor` / `--dry-run` 三个脚本均可用；本地 `npm test` 自检。`--doctor` 只检查 Node、TOKEN 格式和接口 HTTPS 可达，通过不代表 TOKEN 有效、余额充足或已开通接口权限。

## 2. 选哪个命令

| 场景 | 命令 | 备注 |
| --- | --- | --- |
| 某营销诉求/榜单下什么商业笔记在跑 | `content-square-cli.js` | 8 大榜单；对标种草/客资/电商笔记 |
| 选达人、筛报价/粉丝/互动/人设/地域/直播数据 | `blogger-search-cli.js` | 笔记博主广场；支持搜笔记/搜昵称 + 7 组筛选 |
| 查找博主树形筛选项的准确取值/路径/ID/活动码 | `blogger-filters-cli.js` | 同步查询、不扣费；强烈建议加 `--key` 和 `--search` |

**不用**：写文案不查数；小红书全站搜笔记；需要蒲公英登录态、发邀约/建商单；直播博主广场/智能找K助手；平台是抖音/快手。

## 3. 常用命令

### 内容广场（商业笔记 8 大榜单）

```bash
# 基础与免 Key 验参
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 1 --category "内容类目#美食" --note-type 2 --limit 10
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10

# 叠加筛选示例（NO_MATCH 时先去掉 theme/placement，只留 type+industry）
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --placement 1 --note-type 2 --theme "测评类" --limit 10
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 5 --industry "家居家装" --content-type 1 --time 7 --sort 3 --limit 10
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 3 --industry "彩妆/香水/美妆工具" --marketing-target 3 --note-type 1 --sort 9 --limit 10
```

八榜：`1` 小红书热门 · `2` 产品种草 · `3` 电商推广 · `4` 蒲公英合作 · `5` 客资收集 · `6` 电商热门 · `7` 种草直达 · `8` 应用推广。枚举 → [options.md](references/options.md)。

### 找博主 · 先查筛选字典（不扣费）

```bash
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key content_tags --search "美妆"
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key audience20 --search "户外"
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key industry_crowd --search "汽车" --limit 20
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key activities
```

### 找博主 · 笔记博主广场（以下组合均经实测有结果）

```bash
# 关键词搜笔记（默认 search_type=1） / 按昵称搜博主（search_type=0）
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --keyword "咖啡" --limit 10
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --keyword "小鹿" --search-type 0 --limit 10

# 1) 类目 + 粉丝量区间 + 日常互动中位数排序
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美妆,面部保养,面部清洁" --fans-count "10000:50000" --column mEngagementNum --limit 10

# 2) 直播数据 + 笔记直播均可合作，按场均销售额排序
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --live-count "1:10" --avg-viewer "1000:" --avg-gmv "5000:" --note-and-live --column avgAgmv90d --limit 10

# 3) 树形组合：二十大人群 + 笔记类目全路径 + 消费行为全路径 + 行业特色画像叶子 ID
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --audience20 "自在户外" --audience20 "自由畅行 自由畅行-都市漫游家" --note-scene "汽车 理性决策" --note-scene "汽车 理性决策 选车攻略 政策" --consumer-behavior "内容行为预估 汽车" --industry-crowd "16864882" --fans-count "5000:200000" --limit 10

# 4) 博主地域 + 粉丝地域（裸地名，勿带「省」）+ 美食类目
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美食" --location "北京,东城区" --fans-location "北京,福建" --fans-count "10000:" --limit 10

# 5) 合作传播规模 / 外溢进店 / CPM / 互动单价，按合作曝光中位数排序
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --coop-imp "10000:" --coop-read "3000:" --coop-inter "200:" --cpuv "500:" --estimate-cpuv ":50" --pic-cpm ":300" --video-cpm ":400" --pic-engage-cost ":20" --video-engage-cost ":30" --column accumCoopImpMedinNum30d --limit 10
```

区间用 `min:max`、`min:` 或 `:max`（如 `10000:50000`、`:10000`、`80:`）；百分比（千赞笔记比例、邀约 48h 回复率）按 `0-100` 填写。完整参数、34 个排序字段与 12 组字典规则 → [blogger-options.md](references/blogger-options.md)。

`NO_MATCH` 时先放宽附加筛选（如去掉报价/人设/地域等细筛），只保留核心类目或关键词。

## 4. 输出与错误

- stdout JSON 信封，日志走 stderr；只解析 stdout，不要用 `2>&1` 合并两路输出。内容广场向用户只摘标题/作者/互动/链接；找博主向用户摘昵称/小红书号/粉丝数/类目/报价/日常与合作阅读互动中位数/代表笔记等关键选号字段，勿整份粘贴。
- `AUTH_*` / `PLAN_LIMIT` / `INSUFFICIENT_BALANCE` / `DAILY_LIMIT`：**禁止同参重试**。
- `TIMEOUT` / `NETWORK_ERROR` 且信封有 `request.id`：用 `request.command` 对应的脚本只传 `--id <uuid>` 续查（可加原 `--max-wait`），默认最多 1 次。续查返回的 `request` 只有 `command` 和 `id`，原业务参数以首次信封为准；调小 `--max-wait` 或条数很大时按 [errors.md](references/errors.md) 继续续查。勿改参重做。
- 只要一页样例时省略 `--limit` 或 `--limit 10`（包月最多 10 条），**勿擅自 1000**。
- 退出码 0/1/2/3 与全表 → [errors.md](references/errors.md)。

## 5. 硬性禁止

- 不得把内容广场当成小红书全站关键词搜索。
- 内容广场不得传二级 `#` 行业/类目；找博主不得传「全部」「不限」占位符，不得虚构字典取值。
- 不得假装支持直播博主广场、智能找K助手，或依赖品牌账号私密关系的筛选（近期合作品牌、剔除已合作/已邀约、商单合作过、意向行业匹配、按相似博主找号、买手天团）。
- 不得编造笔记或博主数据；空结果如实说明。
- 不得登录蒲公英或做写操作。

## 6. references

| 时机 | 打开 |
| --- | --- |
| 内容广场枚举/白名单 | [options.md](references/options.md) |
| 找博主 34 排序/7 组筛选/12 字典规则 | [blogger-options.md](references/blogger-options.md) |
| 口语 → 命令与参数路由 | [routing.md](references/routing.md) |
| 运行案例 | [cases.md](references/cases.md) |
| 缺参追问 | [ask.md](references/ask.md) |
| 错误码 | [errors.md](references/errors.md) |
| FAQ | [faq.md](references/faq.md) |
| 信封契约 | [contract.md](references/contract.md) |
| 安全 | [SECURITY.md](SECURITY.md) |
