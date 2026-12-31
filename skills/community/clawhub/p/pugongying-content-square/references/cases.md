# 运行案例（脱敏示意）

每步成本按 `www.guaikei.com` 套餐计费；`--dry-run` / `--doctor` / `--version` 及 `blogger-filters-cli.js` 字典查询**不计费**。内容广场、找博主真拉取按量或包月扣减（按量套餐下找博主空结果但请求成功仍按 1 页计费）。

---

## 内容广场（商业笔记榜单）

### 1. 产品种草 · 美妆个护选题

**用户问法**：「产品种草里美妆个护最近什么笔记在跑？」

```bash
# 先验参（免 Key）
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10
# 真拉取
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10
```

**返回摘要**：`status=success`，约 10 条笔记；向用户摘标题 / 作者 / 互动 / 链接。  
**后续**：筛视频加 `--note-type 2`；发现场域加 `--placement 1`。空结果先去掉附加筛。

### 2. 小红书热门 · 美食视频对标

**用户问法**：「热门榜美食类目只要视频」

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 1 --category "内容类目#美食" --note-type 2 --limit 10
```

**返回摘要**：榜 1 用 `--category`（勿用 `--industry`）。  
**后续**：可换 `所属行业#美妆`；勿传 `#` 二级类目。

### 3. 客资收集 · 家居发现页

**用户问法**：「客资收集家居家装，发现页」

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 5 --industry "家居家装" --placement 1 --limit 10
```

**返回摘要**：`--placement 1` = 发现。  
**后续**：近 7 日 `--time 7`；按阅读率 `--sort 3`；叠加博主合作笔记加 `--content-type 1`。

---

## 找博主（笔记博主广场，以下组合均经采集端实测有结果）

### 4. 按笔记关键词 / 按昵称直接搜博主

**用户问法**：「找写过咖啡笔记的博主」 / 「按昵称搜叫小鹿的博主」

```bash
# 搜笔记关键词（默认 search_type=1）
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --keyword "咖啡" --limit 10

# 搜博主昵称（search_type=0）
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --keyword "小鹿" --search-type 0 --limit 10
```

### 5. 先查字典再按类目 + 粉丝量 + 日常互动选号

**用户问法**：「帮我找美妆/面部保养/面部清洁类目、粉丝 1-5 万、按互动中位数排序的博主」

```bash
# ① 查类目字典确认准确名称（同步不扣费）
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key content_tags --search "美妆"

# ② 免 Key 先验参
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --dry-run \
  --content-tag "美妆,面部保养,面部清洁" --fans-count "10000:50000" \
  --column mEngagementNum --limit 10

# ③ 真拉取
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" \
  --content-tag "美妆,面部保养,面部清洁" --fans-count "10000:50000" \
  --column mEngagementNum --limit 10
```

**返回摘要**：`status=success`，返回博主数组；向用户摘昵称 / 小红书号 / 粉丝数 / 图文视频报价 / 日常与合作互动中位数 / 代表笔记。

### 6. 直播带货数据 + 笔记直播均可合作

**用户问法**：「找近 30 天直播 1-10 场、场均观播 1000+、场均销售额 5000+、且笔记和直播都能合作的博主，按场均销售额排序」

```bash
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" \
  --live-count "1:10" --avg-viewer "1000:" --avg-gmv "5000:" \
  --note-and-live --column avgAgmv90d --limit 10
```

**返回摘要**：侧重看 `klive_cnt_30d`、`avg_live_viewer_num`、`avg_agmv_90d` 及报价字段。

### 7. 复杂树形筛选（二十大人群 + 笔记类目 + 消费行为 + 行业特色画像）

**用户问法**：「找汽车/户外人群、选车攻略笔记类目、预估汽车消费行为、匹配汽车特色画像、粉丝 5000-20 万的博主」

```bash
# ① 先查树形字典取标准复合串 / 空格全路径 / 叶子数字 ID（不扣费）
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key audience20 --search "户外"
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key note_scenes --search "汽车" --limit 20
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key consumer_behavior --search "汽车" --limit 20
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key industry_crowd --search "汽车" --limit 20

# ② 按字典返回值精确拉取（含空格路径建议重复传参）
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" \
  --audience20 "自在户外" --audience20 "自由畅行 自由畅行-都市漫游家" \
  --note-scene "汽车 理性决策" --note-scene "汽车 理性决策 选车攻略 政策" \
  --consumer-behavior "内容行为预估 汽车" \
  --industry-crowd "16864882" \
  --fans-count "5000:200000" --limit 10
```

### 8. 博主地域 + 粉丝地域精准选号

**用户问法**：「找北京（含东城区）的美食博主，粉丝 1 万以上且北京、福建粉丝占比高」

```bash
# 地域填裸地名，勿带「省」字；粉丝地域仅支持省/市（不支持区县）
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" \
  --content-tag "美食" --location "北京,东城区" \
  --fans-location "北京,福建" --fans-count "10000:" --limit 10
```

### 9. 合作传播规模 / 外溢进店 / CPM / 互动单价筛选

**用户问法**：「按合作笔记效果选号：合作曝光 ≥1 万、阅读 ≥3000、互动 ≥200、外溢进店 ≥500 且预估进店单价 ≤50、控制图文/视频 CPM 与互动单价，按合作曝光中位数排序」

```bash
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" \
  --coop-imp "10000:" --coop-read "3000:" --coop-inter "200:" \
  --cpuv "500:" --estimate-cpuv ":50" \
  --pic-cpm ":300" --video-cpm ":400" \
  --pic-engage-cost ":20" --video-engage-cost ":30" \
  --column accumCoopImpMedinNum30d --limit 10
```

---

## 10. 不计费自检

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --doctor
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --version
```

`--doctor` 只检查 Node、TOKEN 格式和接口 HTTPS 可达；通过不代表 TOKEN 有效或余额充足。

完整信封样例：`examples/dry-run.json`、`examples/success.json`、`examples/timeout-resume.json`。
