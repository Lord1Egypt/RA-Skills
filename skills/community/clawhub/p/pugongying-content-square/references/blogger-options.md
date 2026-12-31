# 找博主（笔记博主广场）与筛选字典参数手册

对应蒲公英「找博主 → **笔记博主广场**」公开选号筛选。

> **当前不支持**：直播博主广场、智能找K助手，以及依赖品牌账号关系的筛选项（近期合作品牌、剔除已合作博主、剔除已邀约博主、商单合作过、意向行业匹配、按相似博主找号、买手天团）。

---

## 一、筛选字典查询（`blogger-filters-cli.js`）

树形筛选项会随运营变动，调用 `blogger-search-cli.js` 前建议先查字典，将返回的 `items[].value`（或 `industry_first` / `industry_second`）原样填入。同步查询、**不扣费**，但须配置 `GUAIKEI_API_TOKEN`。

- `--key` / `-k`：字典键，支持逗号分隔多个；省略查全部（体量较大，建议指定 `--key` + `--search`）
- `--search` / `-q`：按关键词本地过滤候选值
- `--limit` / `-l`：每个键最多返回的候选条数（1–500，默认 50）
- `--raw`：输出接口原始树结构（不展开不截断，慎用于 `areas` / `industry_crowd`）

### 12 个可用字典键与填值格式

| 字典键 (`--key`) | 页面名称 | 对应找博主 flag | JSON 字段 | 填值格式要求 |
| --- | --- | --- | --- | --- |
| `content_tags` | 博主类目 | `--content-tag` | `blogger.content_tag` | 一级或二级类目裸名（如 `"美妆"`、`"面部保养"`） |
| `personal_tags` | 博主人设 | `--personal-tags` | `blogger.personal_tags` | 一/二/三级人设标签裸名 |
| `feature_tags` | 擅长内容 | `--feature-tags` | `blogger.feature_tags` | 一/二级擅长内容裸名 |
| `content_theme` | 内容题材 | `--content-theme` | `blogger.content_theme` | **仅支持一级**内容题材名称 |
| `audience20` | 二十大人群 | `--audience20` | `blogger.audience20` | 一级填裸名；二级须写成 `"一级 一级-二级"`（如 `"自在户外 自在户外-挑战极限者"`） |
| `note_scenes` | 笔记类目 | `--note-scene` | `blogger.note_scene` | 须填含根节点的**空格全路径**（如 `"汽车 购车 选车攻略"`） |
| `consumer_behavior` | 预估消费行为 | `--consumer-behavior` | `blogger.consumer_behavior` | 须填含根节点的**空格全路径** |
| `industry_crowd` | 行业特色画像 | `--industry-crowd` | `blogger.industry_crowd` | 须填最深层叶子的**纯数字 ID** |
| `areas` | 博主地域 | `--location` | `blogger.location` | 省/市/区县裸地名（勿带「省」字，按字典原名填） |
| `fans_areas` | 粉丝地域 | `--fans-location` | `fans.location` | 省/市裸地名（**不支持区县**） |
| `industry_tags` | 行业推荐博主 | `--industry-first` / `--industry-second` | `flags.industry_first` / `industry_second` | 传二级行业时必须同时传一级行业 |
| `activities` | 热门活动 | `--activity-codes` | `flags.activity_codes` | 填活动对应的 `code` |

---

## 二、找博主顶层参数（`blogger-search-cli.js`）

| flag | JSON 字段 | 类型 | 规则与说明 |
| --- | --- | --- | --- |
| `--keyword` / `-k` | `keyword` | string | 搜索词（≤50 字）；留空表示只按筛选条件查 |
| `--search-type` | `search_type` | int | `1`=搜笔记（默认）；`0`=搜昵称 |
| `--column` | `column` | string | 排序字段，见下表 34 个固定键，默认 `comprehensiverank` |
| `--sort` / `-s` | `sort` | string | `desc`=降序（默认）；`asc`=升序 |
| `--limit` / `-l` | `limit` | int | `1–1000`；省略时包月默认/最多 **10** 条、按量默认 **20** 条（每页 20 条） |
| `--id` | `id` | string | 续查已创建任务的 36 位 uuid；不可与业务参数混用。续查信封的 `request` 只有 `command` 和 `id` |
| `--max-wait` | `max_wait` | int | 本次命令最长等待 `10–900` 秒，默认 `120`；到时返回 `TIMEOUT` 与 `request.id`。首次创建请求最多占 20 秒，设为 10–19 秒且网络卡住时总耗时可能到约 20 秒。可与 `--id` 同用 |

### 34 个固定排序字段 (`--column`)

**综合 / 账号**
- `comprehensiverank` 智能排序（默认）
- `fansCount` 粉丝数（结果字段看 `fans_num`）
- `price` 全部报价（图文/视频报价综合）
- `picturePrice` 图文报价
- `videoPrice` 视频报价
- `pictureReadCost` 图文预估阅读单价
- `videoReadCost` 视频预估阅读单价
- `inviteReply48hNumRatio` 邀约 48h 回复率

**日常笔记表现**
- `accumCommonImpMedinNum30d` 曝光中位数（日常）
- `accumPicCommonImpMedinNum30d` 图文曝光中位数（日常）
- `accumVideoCommonImpMedinNum30d` 视频曝光中位数（日常）
- `clickNum` 阅读中位数（日常）
- `pictureClickMidNum` 图文阅读中位数（日常）
- `videoClickMidNum` 视频阅读中位数（日常）
- `mEngagementNum` 互动中位数（日常）
- `pictureInterMidNum` 图文互动中位数（日常）
- `videoInterMidNum` 视频互动中位数（日常）
- `thousandLikePercent30` 千赞笔记比例
- `pictureThousandLikePercent30` 图文千赞比例
- `videoThousandLikePercent30` 视频千赞比例
- `hundredLikePercent30` 百赞笔记比例
- `pictureHundredLikePercent30` 图文百赞比例
- `videoHundredLikePercent30` 视频百赞比例
- `videoFinishRate` 视频完播率

**合作笔记表现**
- `accumCoopImpMedinNum30d` 曝光中位数（合作）
- `readMidCoop30` 阅读中位数（合作）
- `interMidCoop30` 互动中位数（合作）
- `mCpuvNum30d` 外溢进店中位数（合作）

**粉丝质量 / 直播**
- `fans30GrowthRate` 粉丝量变化幅度（近 30 日增速）
- `fansActiveIn28dLv` 活跃粉丝占比
- `fansEngageNum30dLv` 互动粉丝占比
- `kliveCnt30d` 近 30 天直播场次
- `avgLiveViewerNum` 场均观播人数
- `avgAgmv90d` 场均销售额（近 90 日口径）

---

## 三、通用筛选规则与区间格式

- **数组类**：最多 **30** 项，单项 **≤64** 字；传统 flag 支持逗号分隔（如 `--content-tag "美妆,面部保养"`）或重复传参（`--note-scene "A B" --note-scene "C D"`）。
- **禁止占位符**：不限条件直接省略该参数，**不要**传 `"全部"` 或 `"不限"`。
- **区间类**：传统 flag 用 `min:max`、`min:` 或 `:max`（双端非负也可写 `min-max`），例如 `10000:50000`、`10000:`、`:50000`；`--json-args` 写 `{"min":x,"max":y}`。`min` 与 `max` 不可同时为空且 `max ≥ min`，非负（≤ 1e12）。
- **百分比区间**（`--thousand-like`、`--reply-48h`）：按 `0–100` 填写（如 `20:40` 表示 20%–40%，`80:` 表示 ≥80%）。

---

## 四、7 组筛选参数明细

### 1. 营销目标 (`goal`)

`--market-target` / `goal.market_target`（仅下列 8 个固定值）：

| 分组 | 取值 | 含义 |
| --- | --- | --- |
| 曝光 | `estimateAllCpm` | 曝光表现 · 成本（近 30 日合作笔记 CPM 对比同行优秀） |
| 曝光 | `mAccumImpNum` | 曝光表现 · 规模（近 30 日合作笔记曝光量对比同行优秀） |
| 曝光 | `readCost` | 阅读表现 · 成本（近 30 日合作笔记 CPV 对比同行优秀） |
| 曝光 | `mValidRawReadFeedNum` | 阅读表现 · 规模（近 30 日合作笔记阅读量对比同行优秀） |
| 种草 | `estimateEngageCost` | 互动表现 · 成本（近 30 日合作笔记 CPE 对比同行优秀） |
| 种草 | `mEngagementNum90d` | 互动表现 · 规模（近 30 日合作笔记互动量对比同行优秀） |
| 转化 | `estimateCpuv` | 外溢进店 · 成本（跨域合作站外进店成本对比同行优秀） |
| 转化 | `mCpuvNum` | 外溢进店 · 规模 |

### 2. 博主画像 (`blogger`)

- 字典类数组：`--content-tag`、`--personal-tags`、`--feature-tags`、`--content-theme`、`--audience20`、`--note-scene`、`--consumer-behavior`、`--industry-crowd`、`--location`（见第一节字典表）
- `--gender` / `blogger.gender`：`男` / `女`（不限勿传）
- `--signed` / `blogger.signed`：`0`=个人博主；`1`=机构博主（不限勿传）

### 3. 粉丝画像 (`fans`)

- `--fans-count` / `fans.count`：粉丝量区间（数值，常见档位可自行折算：0.1万～0.5万=`1000:5000`、0.5万～1万=`5000:10000`、1万～10万=`10000:100000`、10万～50万=`100000:500000`、50万～100万=`500000:1000000`、100万以上=`1000000:`）
- `--fans-location` / `fans.location`：粉丝地域裸名（省/市，不含区县，见 `fans_areas`）
- `--fans-age` / `fans.age`：`1`=`<18 占比高` · `2`=`18～24 占比高` · `3`=`25～34 占比高` · `4`=`35～44 占比高` · `5`=`>44 占比高`
- `--fans-gender` / `fans.gender`：`1`=男性占比高 · `2`=女性占比高
- `--fans-marital` / `fans.marital_status`：`0`=未婚 · `1`=已婚
- `--fans-consumption` / `fans.consumption_level`：`0`=低消费 · `1`=中消费 · `2`=高消费
- `--fans-child-age` / `fans.child_age`（数组）：`0`=备孕 · `2`=0-6 月 · `3`=7-12 月 · `4`=1-3 岁 · `5`=4-6 岁 · `6`=7-12 岁 · `7`=孕早期 · `8`=孕晚期
- `--fans-device-price` / `fans.device_price`（数组）：`0-999`、`1000-1999`、`2000-2999`、`3000-3999`、`4000-4999`、`5000-5999`、`6000-6999`、`7000-7999`、`8000+`
- `--fans-device-brand` / `fans.device_brand`（数组）：`苹果`、`华为`、`OPPO`、`VIVO`、`荣耀`、`小米`、`一加`、`魅族`、`中兴`、`联想`

### 4. 日常笔记 (`note`)

- `--note-imp` / `note.imp_median`：曝光中位数（常见档：0.1万～0.5万 / 0.5万～1万 / 1万～5万 / 5万以上）
- `--note-read` / `note.read_median`：阅读中位数
- `--note-inter` / `note.inter_median`：互动中位数（常见档：100～200 / 200～500 / 500～1000 / 1000～2000 / 2000以上）
- `--thousand-like` / `note.thousand_like_percent`：千赞笔记比例（0–100，常见档：10%以下 / 10%～20% / 20%～30% / 30%～40% / 40%以上）
- `--note-type` / `note.note_type`：`1`=图文笔记为主 · `2`=视频笔记为主

### 5. 合作表现 (`coop`)

- 报价与信用：`--pic-price`（图文报价，元）、`--video-price`（视频报价，元）、`--order-count`（近 30 日合作订单数）、`--reply-48h`（邀约 48h 回复率，0–100）
- 传播规模：`--coop-imp`（合作曝光中位数）、`--coop-read`（合作阅读中位数）、`--coop-inter`（合作互动中位数）
- 外溢与成本：`--cpuv`（外溢进店中位数）、`--estimate-cpuv`（预估外溢进店单价）、`--pic-cpm` / `--video-cpm`（预估 CPM）、`--pic-read-price` / `--video-read-price`（预估阅读单价）、`--pic-engage-cost` / `--video-engage-cost`（预估互动单价）
- `--coop-industry` / `coop.industry`（近期合作行业，固定 10 个）：`美妆个护`、`食品饮料`、`母婴`、`3c及电器`、`日用百货`、`服装配饰`、`互联网`、`生活服务`、`家居建材`、`汽车`

### 6. 直播数据 (`live`)

- `--live-count` / `live.live_count`：近 30 天直播场次（常见档：0次 / 1～5次 / 6～10次 / 10次以上）
- `--avg-viewer` / `live.avg_viewer`：场均观播人数
- `--avg-gmv` / `live.avg_gmv`：场均销售额（近 90 日口径）

### 7. 精选博主 / 一键剔除 (`flags`)

- 开关（传 flag 即开启，不传不生效）：
  - `--is-star` 明星
  - `--high-quality` 优质博主
  - `--new-high-quality` 新锐博主
  - `--note-and-live` 笔记+直播均可合作
  - `--exclude-low-active` 剔除低活博主
  - `--exclude-fans-down` 剔除掉粉博主
- 行业推荐博主：`--industry-first` + 可选 `--industry-second`（查 `industry_tags`；传二级必传一级）
- 热门活动：`--activity-codes`（查 `activities` 取 `code`）

---

## 五、返回结果常用字段摘要

结果按 `user_id` 去重保序；空字符串 / 0 / false / 空数组字段可能省略：

- **身份**：`user_id`、`nickname`、`red_id`、`gender`、`location`、`content_tags`、`personal_tags`、`feature_tags`、`trade_type`、`match_note_number`
- **粉丝**：`fans_num`、`fans_30_growth_num`、`fans_30_growth_rate`、`fans_active_in_28d_lv`、`fans_engage_num_30d_lv`
- **报价与成本**：`picture_price`、`video_price`、`lower_price`、`picture_read_cost`、`video_read_cost`、`estimate_picture_cpm`、`estimate_video_cpm`、`estimate_picture_engage_cost`、`estimate_video_engage_cost`、`estimate_cpuv_30d`
- **日常表现**：`accum_common_imp_median_30d`、`click_mid_num`、`inter_mid_num`、`m_engagement_num`、`thousand_like_percent_30`、`hundred_like_percent_30`、`video_finish_rate`
- **合作与直播**：`business_note_count`、`coop_note_num_30d`、`accum_coop_imp_median_30d`、`read_mid_coop_30`、`inter_mid_coop_30`、`invite_reply_48h_ratio`、`klive_cnt_30d`、`avg_live_viewer_num`、`avg_agmv_90d`
- **列表代表笔记**：`note_list[]`（`note_id`、`note_type`、`content_tag`、`image_url`、`feature_tags`、`industry_tags`）
