# 数据契约

面向**中文长篇网络小说**设计。不追求兼容古典小说——目标单一，字段才能贴紧网文的真实结构。

- 校验入口：`scripts/validate.py`；字段以当前脚本与数据实例为准
- 当前 `schema_version` 固定为 **`2.0`**（`validate.py` 硬校验，不是文档版本号）
- 本文档只描述字段语义，不记录会漂移的资产数量
- 表格「必填」列的 `✓` 为必填，`—` 为可选

**章节索引**：顶层结构 → 读者向派生字段 → meta → volumes → realms（境界体系）→ entities（含 power_history）→ relations → chapters → foreshadows → knowledge → places → concepts → 校验规则。空间与地图（`spatial_relations` / `map_layout`）单独成文，见 `references/schema-spatial.md`。

**题材差异**：玄幻/仙侠的 `realms` 必填；都市/悬疑可为空数组。但 `chapters` 和 `foreshadows` 对所有网文类型都必填——**没有伏笔的长篇网文不存在**，只是埋得深浅不同。

**字段演进要点**：`events` 已由 `chapters` 替代；`volumes` / `realms` / `chapters` / `foreshadows` / `knowledge` 为当前顶层字段。

***

## 顶层结构

```jsonc
{
  "meta":        { /* 元信息 */ },
  "volumes":     [ /* 分卷 */ ],
  "realms":      [ /* 境界 / 修为等级链 */ ],
  "entities":    [ /* 人物 / 势力 / 器物 / 异兽 */ ],
  "relations":   [ /* 实体之间的关系 */ ],
  "chapters":    [ /* 逐章摘要，全量覆盖 */ ],
  "foreshadows": [ /* 伏笔台账 */ ],
  "knowledge":   [ /* 三界认知：谁知道什么 */ ],
  "places":      [ /* 地点，支持层级 */ ],
  "spatial_relations": [ /* 空间关系，可选；每条带原文证据 */ ],
  "map_layout":  { /* 2D 示意坐标，可选；人工/自动近似摆放，非经纬度、非证据 */ },
  "concepts":    [ /* 世界观 / 金手指 / 功法 / 品阶 */ ]
}
```

***

## 投影派生字段（可选）

`data.json` 仍是唯一事实源；下面四个字段由脚本在生成产物时注入，
**不是作者手写字段，也不进入** **`validate.py`** **的原始数据校验**。

| 字段             | 生成者                                    | 说明                                                                                             |
| -------------- | -------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `anomalies`    | `na_anomaly_rules.build_anomalies`        | 疑点索引；对象结构见下方「疑点对象」                                                                           |
| `_anomalyMeta` | `anomalies.py` / `build.py --with-anomalies` | 疑点统计、阈值、live 章、规则错误等；短样本另有 `disabled_reason`                                                   |
| `_mapLevels`   | `na_map_levels.compute_map_levels`        | 地图 M0–M4 分级；按层给 `direction_constraints`                                                        |
| `_reader`      | `na_cutoff.reader_meta`                   | `cutoff_ch / analyzed_ch / chapter_max / total_chapters / analysis_complete / is_spoiler_safe` |

**按章截断**：`filter_data(data, cutoff, redact_text=True)` 返回 UI 投影，只保留
`first_ch <= cutoff` 的实体/地点/关系/概念/境界、`truth_ch/reader_known_ch <= cutoff`
的认知记录、`plant_ch <= cutoff` 的伏笔（未来 `payoff_ch` 置 null）、
`first_ch <= cutoff` 的地图节点/区域/路线/stamp，以及证据章不晚于 cutoff 的疑点。

文字同样按进度裁：`entities / places / concepts / realms` 上的
`desc_safe` / `attrs_safe`（到 `first_ch` 为止可知）或 `desc_by_ch` / `attrs_by_ch`
（章号 → 该章可知文本）优先于全书视角的 `desc` / `attrs`；`lore_by_ch` 只保留已读章。
老数据只有全书简介时保留原文并写 `_text_safety.desc = "unbounded"`，UI 必须标
「简介含全书信息」；`redact_text="strict"` 则直接隐藏这类文字。
所以 `desc` 写成「后被用作阵眼」这类回收期口吻、又没给 `desc_safe`，读者从 `first_ch` 起就会读到
后面才发生的事——`validate.py` 对此报「剧透」警告，修法是补 `desc_safe` / `desc_by_ch`，或把真相写进 `lore_by_ch`（按章裁掉未来部分）。实体没有 `note` 字段，写进去不会渲染。
投影还会对可见地点做祖先闭包，补进来的节点带 `_structure_only=true` 且无文字，
保证 `parent` 不悬空、路径能落到 L1。

一次性产出独立副本：`python "<SKILL_DIR>/scripts/project.py" --book "output/{书名}" --cutoff 50`
（投影 + 祖先闭包 + 文本策略 + coverage 重算 + 自动 validate）。

这是**前端投影**，不替代服务端鉴权；真正不发布未来内容时应用 `project.py` 生成静态副本。

**疑点对象**（每条必须有 `id`；除 `rule_error` 这类规则自身报错外，至少一条 `evidence`）：

```jsonc
{
  "id": "an_fs_001",
  "kind": "foreshadow_unresolved",
  "kind_cn": "伏笔未回收",
  "severity": "info",          // high / warning / info
  "confidence": "high",        // high / medium / low
  "title": "抽髓丸：第 20 章埋下，第 73 章后未再提",
  "detail": "沉默 427 章，超过当前阈值 75 章",
  "chapter_range": [20, 73],
  "entities": ["f_chousuiwan"],
  "evidence": [
    {"coordinate": "ch20:p8", "quote": "……"},
    {"coordinate": "ch73", "quote": "第 73 章后未再出现"}
  ],
  "reader_note": "可能是作者有意留白；读者自行判断",
  "verified": false,
  "silent_chapters": 427
}
```

坐标口径：源数据有段落坐标时用 `chN[:pM]`；当前 `chapters` 只有摘要、没有段落表，
规则引擎会退化为 `chN` 章节级证据。**不允许伪造** **`pM`。** 无证据的条目不会进入索引，`rule_error`（规则自身报错）除外——它本来就没有原文证据。

**写法只有两种**：`chN` 或 `chN:pM`，不写 `chN:M`（缺 `p`）。`pM` 指该章第 M 个非空段落，口径与 `seek.py` 一致；书目录下有 `chapters/` 时，`validate.py` 会核对段落号是否越界，并把 `quote` 与该章原文逐字比对（去空白后包含即可），对不上给「证据」警告。

原文证据统一是对象 `{"coordinate": "chN[:pM]", "quote": "原文片段"}`：`quote` 逐字摘录同一段原文，≤120 字、不含换行。关系（`relations[].evidence`）必填数组；伏笔的 `plant_evidence` / `payoff_evidence` 是单个对象或 `null`；空间关系仍用 `{ "ch": 12, "quote": "…" }`（见 `references/schema-spatial.md`）。

***

## meta

| 字段               | 类型     | 必填     | 说明                                      |
| ---------------- | ------ | ------ | --------------------------------------- |
| `schema_version` | string | ✓      | 固定 `2.0`；其它值直接校验失败                        |
| `title`          | string | ✓      | 书名                                      |
| `author`         | string | ✓      | 作者                                      |
| `genre`          | string | ✓      | 题材：`玄幻` `仙侠` `都市` `悬疑` `历史` `言情` `名著` … |
| `platform`       | string | — | 首发平台：`起点` `番茄` `晋江` `七猫` `其他`           |
| `status`         | enum   | — | `连载中` / `完结` / `太监`                     |
| `source_file`    | string | — | 源文件名（不含路径）                              |
| `chars`          | int    | ✓      | **已分析部分**正文字数（= 已切章节字数）                 |
| `chars_full`     | int    | — | 源文件全文去空白字数；找不到源文件时与 `chars` 相同          |
| `chapters`       | int    | ✓      | 总章数                                     |
| `analyzed_at`    | string | ✓      | ISO 8601 UTC                            |
| `model`          | string | ✓      | 抽取方式标记；当前由执行 agent 原生抽取，固定 `"manual"`   |
| `cost_cny`       | number | — | 兼容字段；当前固定 `0`，不参与分析                     |
| `elapsed_sec`    | int    | — | 耗时（秒）                                   |
| `coverage`       | object | ✓      | `{ chapters_done, chapters_skipped }`   |
| `note`           | string | — | 备注                                      |

**网文特有**：`genre` 和 `platform` 不是装饰。番茄读者要"3 章 1 小爽"，起点可以"前 50 万字铺伏笔"——**节奏评分标准必须按平台区分**，这两个字段是判定基准。

***

## volumes

```json
[{ "id": "v1", "name": "青云宗", "ch_start": 1, "ch_end": 120, "summary": "主角入门至筑基" }]
```

网文以"卷"为结构单位，卷纲是作者的核心资产。没有 `volumes`，节奏分析只能按全书平均，看不出"某一卷开始水了"。

***

## realms（境界体系）· 网文核心

```json
[
  { "id": "r_qi", "name": "练气", "order": 1,
    "stages": ["一层","二层","三层","四层","五层","六层","七层","八层","九层"],
    "first_ch": 1, "desc": "引气入体，共九层" },
  { "id": "r_zhuji", "name": "筑基", "order": 2,
    "stages": ["初期","中期","后期"], "first_ch": 45, "desc": "筑就道基" }
]
```

| 字段                           | 类型              | 必填     | 说明                                             |
| ---------------------------- | --------------- | ------ | ---------------------------------------------- |
| `id`                         | string          | ✓      | `r_` 前缀                                        |
| `name`                       | string          | ✓      | 境界名                                            |
| `order`                      | int             | ✓      | **严格递增的序数**，从 1 开始，决定强弱                        |
| `stages`                     | string\[]       | ✓      | 小阶段，可为空数组                                      |
| `first_ch`                   | int             | — | 名字首次出现的章号；不是「体系建立章」，也不能晚于下一境界                  |
| `desc`                       | string          | — | 全书视角说明；投影时优先用 `desc_safe` / `desc_by_ch`       |
| `desc_safe` / `attrs_safe`   | string / object | — | 到 `first_ch` 为止读者可知的说明                         |
| `desc_by_ch` / `attrs_by_ch` | object          | — | 章号 → 该章可知文本，投影时取 ≤ cutoff 的最大章                 |
| `kind`                       | enum            | — | `realm`（默认）/ `technique_tier`（功法层级，甘特图换色并显示标注） |
| `parallel`                   | string\[]       | — | `kind=technique_tier` 时并列的功法名（如 `象甲功`）         |

**为什么必须是独立表**：`order` 是「有序链」。放进无序的 `concepts` 里，后面每次比较都要写特例。境界是网文战力的唯一标尺，必须一等公民。

**都市/悬疑类**：`realms: []`，此时 `power_history` 也留空，战力对比退化为"势力对比"。

### ⚠ 境界体系必须全局定义，禁止逐批各自建立

这是用真实文本踩出来的坑，写进规范：

**逐批抽取会系统性毁掉境界数据。** 每批只看 10 章，看不到体系全貌；各批 `order` 独立编号，合并后必然错乱。实测《凡人修仙传》前 100 章，10 个批次里 9 个 `realms` 为空，剩下 1 个建了「筑基 order:1」——**把筑基排成了最低境界**，且 105 个实体`power_history` 全空，境界甘特图完全空白。

正确做法是两步，**而且第一步要在分批抽取之前**：

| 步骤          | 工具                                              | 产出                                                         |
| ----------- | ----------------------------------------------- | ---------------------------------------------------------- |
| 1. 全文扫描并定序   | `scripts/realms.py --book "<书目录>" write`       | `realms.json`：`order` 已按常见体系排好，merge 可直接读；另有 `realms.candidate.json` 存扫描统计（境界词次数 / 首现章 / 命中句）供核对 |
| 2. merge 注入 | `scripts/merge.py`                              | 权威定义覆盖批次数据，`power_history` 由实在原文的节点注入                        |

扫描早于抽取，是为了让每批的 `power_history.realm` 从一开始就用同一套 id——批次各自建表正是上一条说的那个坑。

`realms.json` 由扫描器自动排出，所以有三处**必须自己判断**：

- `order` 取的是「常见境界序列」（炼气 → 筑基 → 结丹 → 元婴…）的位次，**不是首现章**——多数书的境界词第 1 章就全出现了，按首现排会把化神排第一。书里若有表外叫法，对着 `realms.candidate.json` 的权重和命中句核一遍再改。
- `stages` 一律留空。不同书的分层方式不同（九层 / 初中后 / 不分），自动填等于给出看似权威的错误。要分层就看候选里的 `layer_max` 手补。
- `desc` 与 `power_history` 也留空：前者得读原文写，后者要逐节点核原文。

`realms.json` 已存在时 `write` 不覆盖（人工改过的不能被扫描结果盖掉），要按本次扫描重建加 `--force`；没命中境界词则**不产出文件**，`realms` 保持 `[]`。

`realms.json` 结构：

```json
{
  "realms": [ /* 与上文 realms 同结构 */ ],
  "power_history": {
    "e_hanli": [
      { "ch": 9,  "realm": "r_lianqi", "stage": "一层", "note": "练成第一层", "quote": "ch09" },
      { "ch": 96, "realm": "r_lianqi", "stage": "八层", "note": "可连发火弹术上百次", "quote": "ch96" }
    ]
  }
}
```

**`power_history`** **的每一条都必须能对回原文**，`quote` 记章号；推断出的节点（如"第七层突破未明写，按 ch96 已到八层"）要在 `note` 里说清楚。这是这份数据能否被作者信任的分界线。

**扫描器的判定逻辑**：境界词命中经常是假阳性（"后天""心动""融合"在中文里都是普通词），层级表述（第 X 层 / 重 / 品）才是强信号。若全书只出现层级、不出现标准境界词，说明作者用「功法层数」代替境界名，此时 `realms.name` 用功法对应的通用境界，`stages` 直接装层数，并在 `mapping` 字段写明换算依据。

校验：`python "<SKILL_DIR>/scripts/realms.py" --book "output/<书名>" check realms.json`（相对路径先在书目录里找；`check` 只认 `realms.json`，不要传 `realms.candidate.json`——那是扫描报告，没有 `realms` 键）

***

## entities

```json
{
  "id": "e_linyun",
  "name": "林云",
  "type": "character",
  "group": "青云宗",
  "parent": "e_qingyunzong",
  "aliases": ["云哥", "林师弟"],
  "desc": "……",
  "first_ch": 1,
  "last_ch": null,
  "attrs": { "性格": "谨慎", "金手指": "签到系统" },
  "power_history": [
    { "ch": 1,   "realm": "r_qi",    "stage": "三层", "note": "开局" },
    { "ch": 45,  "realm": "r_zhuji", "stage": "初期", "note": "服筑基丹" }
  ],
  "ranks": ["外门弟子", "内门弟子", "真传弟子"]
}
```

| 字段                           | 类型              | 必填     | 说明                                        |
| ---------------------------- | --------------- | ------ | ----------------------------------------- |
| `id`                         | string          | ✓      | `e_` 前缀，小写+下划线                            |
| `name`                       | string          | ✓      | 正名                                        |
| `type`                       | enum            | ✓      | `character` / `org` / `item` / `creature` |
| `group`                      | string          | ✓      | 阵营，决定节点颜色，建议 ≤ 10 种                       |
| `parent`                     | string          | — | **上级势力**（宗门下的分宗、分宗下的堂口），构成势力树             |
| `aliases`                    | string\[]       | ✓      | 别名（称号、外号、尊称），可为空                          |
| `desc`                       | string          | ✓      | 全书视角简介，≤ 100 字；投影时优先用安全层                  |
| `first_ch`                   | int             | ✓      | 名字/别名首次出现章，不是获得当前身份的章                     |
| `last_ch`                    | int \| null     | — | 最后出现章；`null` 表示仍未退场                       |
| `attrs`                      | object          | — | 全书视角自由键值                                  |
| `desc_safe` / `attrs_safe`   | string / object | — | 到 `first_ch` 为止读者可知的简介/属性                 |
| `desc_by_ch` / `attrs_by_ch` | object          | — | 章号 → 该章可知文本（优先于 `_safe`）                  |
| `lore` / `lore_by_ch`        | object          | — | 全书视角补充设定；投影按章裁掉未来部分                       |
| `power_history`              | array           | — | **战力时间线**，见下                              |
| `ranks`                      | string\[]       | — | 仅 `org`：内部等级（宗主/长老/弟子），由低到高               |

> `aliases` 只装**专称**：本名、道号、外号、只属于这个人的尊称。组织职务与泛称（大长老、太上长老、掌门、族长、师兄、道友、老者、老怪物、冷艳女子、蒙面女子、文姓青年等）不是名字——两个不同角色都可能被这么叫，写进别名会让 `merge.py` 把两人并成一条，所属、境界、关系随之张冠李戴。这类别名不参与并簇，`lint_batch.py` 会报 `entity_alias_generic` 警告，按原文里的专称改写。同一批次里同时出场的两个 id 也不会因共用别名并簇。

### power\_history（战力时间线）

```json
[{ "ch": 1, "realm": "r_qi", "stage": "三层", "note": "开局" }]
```

| 字段      | 说明                            |
| ------- | ----------------------------- |
| `ch`    | 达到该境界的章号，**严格递增**             |
| `realm` | 对应 `realms[].id`              |
| `stage` | 小阶段名，须在对应 `realms[].stages` 内 |
| `note`  | 突破契机（"服筑基丹"）                  |

**这个字段能回答三个问题**：

1. 平均多少章升一级（节奏指标）
2. 第 N 章时某人是什么境界（战力对比）
3. 两章之间是否出现**境界倒退**（吃设定）

**名著不用这个字段**——网文的战力体系是核心设定，没它就没有"越级战胜"这种爽点结构。

***

## relations

**8 类封闭枚举**，不随版本变动。

```json
{ "s": "e_linyun", "t": "e_suqing", "type": "mentorship",
  "label": "师徒", "weight": 0.9, "first_ch": 5, "confidence": "high",
  "evidence": [{ "coordinate": "ch05:p12", "quote": "李长老抬手，将他扶了起来" }] }
```

`confidence`（可选，`high` / `medium` / `low`，缺省按 `medium`）**不参与任何校验判定**，
只决定这条断言是否进人工复核队列：证据是间接推断（从称呼、站位猜关系）、或原文只有一句
就下结论的，标 `low`。合并时同一 `(s,t,type)` 取**最差**一档，避免低置信记录被高置信那条吃掉；
不写则不出现在 `data.json` 里，`failures.py stats` 会把它算作「未标注」。

`evidence` 必填且不能是空数组（可多条），元素是 `{coordinate, quote}`：坐标只能写 `chN` 或 `chN:pM`，`quote` 逐字摘录该段原文（≤120 字、不含换行）。`validate.py` 会拒绝纯坐标字符串与多余字段，并在有原文时核对段落号与原文命中。

| type         | 中文 | 判定              |
| ------------ | -- | --------------- |
| `kinship`    | 血亲 | 血缘、宗族           |
| `marriage`   | 婚姻 | 夫妻、道侣、婚约        |
| `romance`    | 情感 | 爱慕、暧昧（不含已成婚/道侣） |
| `service`    | 从属 | 主仆、上下级、门客       |
| `mentorship` | 师承 | 授业、传功           |
| `alliance`   | 同盟 | 结盟、合作、恩义        |
| `conflict`   | 敌对 | 仇怨、对抗、追杀        |
| `social`     | 交游 | 同门、道友、泛交        |

**多关系叠加**：`weight` 最高者画线，其余在详情列出。

**不要往这里塞伏笔或战斗记录**——那会污染这个封闭枚举，跨书对比直接失效。伏笔走 `foreshadows`，战斗见 `chapters[].battles`。

***

## chapters（逐章摘要）· 全量覆盖

```json
{
  "ch": 1,
  "title": "穿越成废物",
  "words": 3200,
  "volume": "v1",
  "summary": "林云穿越到青云宗杂役身上，激活签到系统……",
  "hook": "系统提示：七日內未签到，宿主将彻底死亡",
  "hook_type": "危机",
  "emotion": "压抑",
  "tension": 0.6,
  "new_entities": ["e_linyun", "e_xitong"],
  "new_foreshadows": ["f_yupei"],
  "battles": []
}
```

| 字段                | 类型        | 必填     | 说明                           |
| ----------------- | --------- | ------ | ---------------------------- |
| `ch`              | int       | ✓      | 章号                           |
| `title`           | string    | ✓      | 章节标题（已清洗）                    |
| `words`           | int       | ✓      | 本章字数                         |
| `volume`          | string    | — | 所属卷 id                       |
| `summary`         | string    | ✓      | 摘要，**≤ 80 字**                |
| `hook`            | string    | — | 章末钩子，**≤ 30 字**；无钩子留空        |
| `hook_type`       | enum      | — | `悬念` `反转` `冲突` `危机` `爽点` `无` |
| `emotion`         | enum      | — | `爽` `压抑` `紧张` `温情` `悲` `平`   |
| `tension`         | number    | ✓      | 0–1 情节强度                     |
| `new_entities`    | string\[] | — | 本章首次登场的实体                    |
| `new_foreshadows` | string\[] | — | 本章埋下的新伏笔                     |
| `battles`         | array     | — | 战斗记录，见下                      |

### battles（战斗记录）

```json
[{ "a": "e_linyun", "b": "e_wanghu", "result": "win",
   "gap": 2, "note": "越两个小境界取胜" }]
```

`a` / `b` 必须是 `entities` 里已有的 id，不能是同一个人；旧字段 `s` / `t` 已废弃，校验器会直接拒绝。`gap` = 双方境界 `order` 差（正数表示 a 更强）。**这是检测"战力崩坏"的原始数据**：主角越 5 个境界打赢，要么是爽点设计，要么是崩了，需要作者自己判断。

### 派生指标（不存储，由 viewer / compare 现算）

| 指标    | 计算方式                   | 平台基准              |
| ----- | ---------------------- | ----------------- |
| 章末钩子率 | `hook` 非空章数 / 总章数      | 番茄 ≥ 80%，起点 ≥ 60% |
| 爽点间隔  | 相邻 `emotion=爽` 章号差的中位数 | 番茄 3 章，起点 10 章    |
| 平均章字数 | `words` 均值             | 番茄 4000，起点 6000   |
| 情绪曲线  | 按章号绘制 `emotion` 序列     | —                 |

**这些是产品卖点，不是学术指标。** README 里要直接展示"你的钩子率 62%，番茄基准 80%"。

**非全量分析**：`coverage.chapters_done` 记录**已分析的章数**，`chapters` 数组可以只存关键章。两者不一致时（`len(chapters) < chapters_done`），节奏指标必须标注"不完整"，也不能拿去跨书对比。

***

## foreshadows（伏笔台账）· 网文最痛的痛点

```json
{
  "id": "f_yupei",
  "content": "集市救下的乞丐塞给他一枚刻着云纹的玉佩",
  "plant_ch": 12,
  "plant_evidence": { "coordinate": "ch12:p8", "quote": "乞丐把一枚云纹玉佩塞进他手里" },
  "payoff_ch": 87,
  "payoff_evidence": { "coordinate": "ch87:p3", "quote": "苏清失声道：这是掌门信物" },
  "status": "paid",
  "thread": "身世之谜",
  "importance": 0.85,
  "note": "玉佩是青云宗掌门信物"
}
```

| 字段                | 类型          | 必填     | 说明                                                     |
| ----------------- | ----------- | ------ | ------------------------------------------------------ |
| `id`              | string      | ✓      | `f_` 前缀                                                |
| `content`         | string      | ✓      | 埋了什么，**≤ 50 字**；只写 `plant_ch` 当时读者看得到的东西，回收期的真相放进 `note` |
| `plant_ch`        | int         | ✓      | 埋设章                                                    |
| `plant_evidence`  | object \| null | — | `{coordinate, quote}`；埋设段原文，坐标形如 `ch12:p8`   |
| `payoff_ch`       | int \| null | — | 回收章；未回收为 `null`                                        |
| `payoff_evidence` | object \| null | — | `{coordinate, quote}`；回收段原文，未回收为 `null`            |
| `last_mention_ch` | int \| null | — | 最后一次被提及的章，由 `scripts/mentions.py` 生成                   |
| `keywords`        | string\[]   | — | 指纹词，由 `scripts/mentions.py` 按正文重算并覆盖；手填只作参考 |
| `evergreen`       | bool        | — | 常驻设定：不进 overdue 统计，页面单列「常驻设定」                          |
| `status`          | enum        | ✓ | `planted` / `paid` / `overdue` / `dropped`。**派生字段**，但必须写成快照：缺失或与派生规则不符时校验直接报错，规则见下 |
| `thread`          | string      | — | 所属线索，便于分组查看                                            |
| `importance`      | number      | ✓      | 0–1，影响告警优先级                                            |
| `confidence`      | enum        | — | `high` / `medium` / `low`，缺省按 `medium`；只用于分流人工复核，不参与门禁 |
| `note`            | string      | — | 补充说明                                                   |

**别把回收期写进 `content` / `desc`**：page 只按 `plant_ch` / `first_ch` 截断整条记录，
**不会改写文本**。所以 `content` 写成「后来做了阵眼」「最终揭开是…」这类回收期口吻，
读者在埋设章就会看到结局；实体 `desc` 同理，写成全书视角又没有 `desc_safe` 时，
读者从 `first_ch` 起就会读到后面才发生的事。回收期的真相放 `note`（只参与关键词匹配、不渲染），
或给实体补 `desc_safe` / `desc_by_ch`。`validate.py` 对「后来 / 后被 / 最终 / 结局 / 其实是 / 真相是」
这类措辞报「剧透」警告（有 `desc_safe` 的实体不报）。

### status 判定规则

**`status`** **是派生字段，不是源头数据。** 存储时写入的是快照，校验器会用下面的规则重算并比对，不一致直接报错。

| status    | 条件                                      |
| --------- | --------------------------------------- |
| `paid`    | `payoff_ch` 非空，且与 `plant_ch` 不同         |
| `dropped` | 作者明确放弃（**唯一需要人工标注的状态**）                 |
| `overdue` | `payoff_ch` 为空 **且** `当前章 - 最后提及章 > 阈值` |
| `planted` | 其余情况                                    |

**只有明确的回收章才算** **`paid`。** 仅 `last_mention_ch` 更新、没有 `payoff_ch` 的，仍按沉默时长归入 `overdue` 或 `planted`；viewer 会把这类记作「最后提及 · 仅提及」，不会显示成已回收。

**判超期看「沉默时长」，不看「埋了多久」。** 这是伏笔判定的关键修正：

```
span   = 当前章 - plant_ch        埋了多久
silent = 当前章 - last_mention_ch  多久没管它   ← 判定用这个
```

第 7 章埋、第 196 章还在提的主线伏笔（如《凡人修仙传》的神秘小瓶），跨度 190 章但不是遗忘；而第 20 章埋、第 73 章后再没提的支线（抽髓丸），沉默 127 章才是真问题。只按 span 判会把很多仍在推进的主线误判成超期；用 silent 后剩下的才是真该补的。

`last_mention_ch` 由 `scripts/mentions.py` 生成：从伏笔描述里提取实体名作关键词，按稀有度筛掉"韩立"这类满篇都有的名字，再回全文定位每次提及的章号。

**阈值 = max(50, 已分析章数 × 0.15)**。全书分析时「已分析章数」就是总章数：1000 章的书阈值 150 章；120 回的名著阈值 50 回。只拆前 200 章时按 200 算，否则用总章数的 15% 会让所有坑永远不超期。

**这个阈值必须动态**。固定值对短书太松、对长书太紧，告警就没人看了。

**Python 侧必须统一调用** `scripts/na_foreshadow_rules.py` 的阈值和状态派生；`template/viewer.js` 是浏览器运行时，必须同步同一套公式。曾经因为 view 用全书章数、脚本用已分析章数，界面显示 0 条超期而导出文件写 37 条，同一个数据两套结论。

**为什么派生**：如果 `status` 是手写死的，作者每更新一章都要回头改一遍所有伏笔状态，必然漏。派生规则保证"当前章一推进，超期告警自动更新"。

### 这一张表是产品的核心卖点

作者打开报告，第一眼要看到的是"**你有 7 个伏笔超过阈值还没回收**"，而不是一张人物关系图。

图谱是给读者看的，伏笔台账是给作者看的。后者才是付费点。

***

## knowledge（三界认知隔离）

```json
{
  "id": "k_zhuansheng",
  "fact": "林云是穿越者，前世是程序员",
  "truth_ch": 1,
  "reader_known_ch": 1,
  "known_by": [
    { "entity": "e_linyun", "ch": 1 },
    { "entity": "e_suqing", "ch": 156 }
  ]
}
```

| 字段                | 说明             |
| ----------------- | -------------- |
| `truth_ch`        | 客观真相确立的章（作者视角） |
| `reader_known_ch` | 读者何时知道         |
| `known_by`        | 哪些角色在何时知道      |

**用途：检测"配角开天眼"。** 如果某角色在 `ch 30` 说出了 `truth_ch: 1` 但 `known_by` 记录他 `ch 50` 才知道的事，就是剧透穿帮。

这是 P1 功能，但**字段要先定**——后加会要求全量重跑。

***

## places

```json
{ "id": "p_qingniuzhen", "name": "青牛镇", "parent": "p_jingzhou",
  "level": 3, "branch": "continent",
  "desc": "……", "first_ch": 2, "attrs": { "所属": "七玄门" } }
```

网文常见多层级：`大陆 → 区域/州/国 → 城池/山脉/坊市 → 宗门/家族/洞府`。`parent` 链任意深，但**不能成环**。

`places` 只有 `parent` 包含关系，**没有坐标、方位、距离字段**。示意 2D 的布局坐标可以按包含关系随机/自动摆放，只用于叙事导航，不写回 `places`，也不写进 data.json。

### 地理层级 L1–L4

`level` 表示**地理类型**，不是 `parent` 深度；`branch` 表示一级分支。完整口径见 `references/place-taxonomy.md`。

| 字段                           | 类型              | 说明                                                        |
| ---------------------------- | --------------- | --------------------------------------------------------- |
| `level`                      | int 1–4         | L1 大陆/海洋/界面；L2 区域/州/国/内海；L3 城池/山脉/坊市/群岛；L4 宗门/家族/洞府/岛屿/秘境 |
| `branch`                     | enum            | `continent` / `ocean` / `realm`；子地点继承 L1                  |
| `virtual`                    | bool            | 可选。无真实上位地名时使用的分支容器，不是剧情地点；`first_ch` 写 `0`                |
| `map_layer`                  | bool            | 可选。该地点仍是地图层根；地图层计算到这里停止上溯                                 |
| `geo_order`                  | int             | 可选。同层 L1 的阅读顺序，不参与层级判定                                    |
| `desc_safe` / `attrs_safe`   | string / object | 到 `first_ch` 为止可知的描述/属性，投影优先使用                            |
| `desc_by_ch` / `attrs_by_ch` | object          | 章号 → 该章可知文本，投影取 ≤ cutoff 的最大章                             |
| `_structure_only`            | bool            | 派生。投影时为补齐祖先后链加入的节点，只有结构没有文字                               |

**硬规则**：

- 除 L1 外必须有 `parent`；沿 `parent` 上溯必须终止在 `level=1` 的地点。**L1 不能空**。
- `first_ch` 取地名/别名在原文**首次出现**的章，不是条目建立章或详写章；父级 `first_ch` 不得晚于子级。校验器会对此出警告，`mentions.py --book "<书目录>" places` 可反查原文首现章交叉核对。
- 子级 `level` 最多比父级大 1；允许同级嵌套：国下挂州仍是 L2，岛上城池与岛同为 L3，宗门下堂口同为 L4。
- L1 用真实地名，**不追加「大陆」「海域」「秘境」等后缀**；分支由 `branch` 表达。
- 找不到地理上级时，先看所属势力有没有驻地地点（`entities[].attrs` 的 `驻地` / `山门` / `所在地`）：有就挂驻地，没有才挂最近已知 L1/L2。`parent` 只写地点 id，不写 `e_` 实体 id；同一个势力可以同时是 `entities` 里的组织和 `places` 里的驻地节点，二者靠名称与 `attrs.所属` 关联。
- L1 不能是宗门、洞府、殿阁、石室、屋舍这类 L4 结构；它们必须有地理父级，不能兜底成根节点。

***

## spatial\_relations 与 map\_layout（可选）

空间关系、地图成熟度分级、`map_layout` 示意坐标、`spatial.json` 结构与校验规则、禁忌，统一在 `references/schema-spatial.md`；只在拆书产地图或排查地图问题时读，其余流程用不到。

***

## concepts

```json
{ "id": "c_xitong", "kind": "golden_finger", "name": "签到系统",
  "desc": "……", "first_ch": 1,
  "rules": ["每日签到得随机奖励", "连续签到有额外加成"],
  "limits": ["不能签到自己没有的东西"] }
```

`kind` 枚举：

| kind                | 含义    | 例子            |
| ------------------- | ----- | ------------- |
| `worldview`         | 世界规则  | 灵气复苏、位面法则     |
| `golden_finger`     | 金手指   | 签到系统、老爷爷、重生记忆 |
| `technique`         | 功法/技能 | 九转玄功          |
| `item_grade`        | 品阶体系  | 黄玄地天、凡品灵品仙品   |
| `organization_rule` | 组织规则  | 宗门贡献点制度       |
| `prophecy`          | 预言/谶语 | 判词、天命         |

`rules` / `limits` 只对 `golden_finger` 必填——**金手指必须有代价，否则剧情没张力**。这一条能帮作者自查。

***

## 校验规则

1. 所有引用（`relations.s/t`、`chapters.new_entities`、`foreshadows.id` 被引用、`places.parent`、`entities.parent`、`power_history.realm`）必须存在
2. `id` 全局唯一，跨 entities / places / concepts / realms / foreshadows 不重复
3. `relations.type` 必须在 8 类内
4. `weight` / `tension` / `importance` 在 0–1
5. `realms.order` 唯一且从 1 连续递增
6. `power_history[].ch` 严格递增，`stage` 必须在对应 `realms.stages` 内
7. `places.parent` 与 `entities.parent` 各自不能成环
8. `chapters[].ch` 唯一且都落在 1..chapters；全量分析时须覆盖 1..已分析章数，摘要摘录时允许断档（校验器给警告）
9. `foreshadows.payoff_ch` 若存在必须 ≥ `plant_ch`
10. `coverage.chapters_done + chapters_skipped == chapters`

空间关系（`spatial_relations`）与 `map_layout` 的校验规则见 `references/schema-spatial.md` 的「validate 空间规则」（规则标签「空间」）与「validate 地图规则」（规则标签「地图」）。

***

