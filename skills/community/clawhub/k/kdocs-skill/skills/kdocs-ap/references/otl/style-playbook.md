# OTL 成稿样式细则（调研 / 方案 / 行研）

> **何时打开**：**已有 `file_id` 且 Phase 1 正文已落盘**后必读（报告/方案/调研等 otl 成稿 Phase 2）。

> 可选先读下文「Phase 1 Markdown 契约」供主 Skill / drive 写 MD。块字段以 `references/otl/node.md` 为准。

本文是 **Phase 2（块版式）** 细则，**不含**离线渲染脚本；Agent 用 `otl.block_insert` / `block_update` / `block_delete` 落实。Phase 1 的 Markdown 写入由主 Skill 转交 **kdocs-drive** 完成，本子 Skill 不负责新建文档。

---

## Phase 2 必做清单（调研 / 报告 / 方案）

| # | 块 / 效果 | 何时 | 操作要点 |
|---|-----------|------|----------|
| 1 | 文首 **`highLightBlock`**（蓝） | 每次成稿 | `title` 后 `index: 1` 插入；emoji **🎯**；见下文「结论块」 |
| 2 | **`blockQuote`** 口径 | 结论块之后 | 资料来源、统计区间、基准日（一句话） |
| 3 | **`hr`** | 结论区与正文之间 | 分隔「读结论」与「读章节」 |
| 4 | **`column`（稳定分栏）** | 调研/报告/方案长文 **MUST** | 正文 **≥1 组** 分栏；**栏数**由场景定（见「稳定分栏」、`references/otl/node.md`） |
| 5 | **已有正文/表设色** | Phase 2 **必做** | `block_update` 改 Phase 1 的 `paragraph` / 表内 `paragraph`；见「已有正文与表格设色」 |
| 6 | **正文点睛（容器）** | 骨架之后 | `blockQuote` / 章内高亮；见「正文点睛预算」 |
| 7 | 保留 Phase 1 **管道表** | 已有 `table` | **勿删勿重搓** |

**验收**：文首 **highLightBlock + blockQuote + hr**；**≥1 组** 正文 `column`（`block_query` 可见 `type: "column"`）；**≥3 个正文 `paragraph`**（非高亮块内）含 `bold` 或 `fontColor`；**≥1 张 MD 表**内 **≥2 格** 有字色/格底。  
**反模式（视为未完成）**：字色/强调**只**出现在 Phase 2 **新 insert** 的高亮块或分栏里，Phase 1 段落与表仍为纯黑。

---

## Phase 1 Markdown 契约（与产品对齐）

撰写 Phase 1 时在 **kdocs-drive** 按下列结构写 MD；本子 Skill 只处理已落盘正文。

下列结构便于 Phase 2 对照插入。

1. `# 文档标题`
2. **第一个 `##` 必须是 `## 结论`**（不要用「一、执行摘要」顶替）；下接 **4–8 条** `-` 要点：**加粗关键词 + 冒号 + 叙述**（含数据）
3. `>` 一行口径/时间（没有则 Phase 2 补 `blockQuote`）
4. `## 一、…` 起正式章节；**章节标题不加 emoji**
5. 每个 `###` 下先 **≥2 段**分析（背景→判断→含义），再考虑表
6. **每张管道表前**至少一段：为何用表、读表看什么
7. 正文对比：优先 **一张管道表**；需并排叙述时用两个 `###` 小节，留给 Phase 2 做 `column`（该节**不要再插第二张表**）

**禁止**（除非用户要日报形态）：三栏 KPI 渠道卡、文末 🔴🟡 待办清单、章节 emoji、一节一表铺满。

**富块外壳 ≤ 50%**（表行数 + 高亮/分栏容器折合篇幅；高亮与分栏**内部文字算正文**）。

---

## 调研报告：块地图（Phase 1 + Phase 2）

| 顺序 | 内容 | Phase 1（MD） | Phase 2（块 API） |
|------|------|----------------|-------------------|
| 0 | 标题 | `# …` | — |
| 1 | 核心结论 | `## 结论` + 列表 | **insert** 蓝 `highLightBlock`（从列表提炼）；**delete** 重复的 `## 结论` 及紧随列表块 |
| 2 | 口径 | `>` | 若无则 **insert** `blockQuote` |
| 3 | 分隔 | — | **insert** `hr` |
| 4 | 演进/时间线 | `## 一、…` + 叙述 + **管道表** | 保留 MD 表 |
| 5 | 机制/对照 | `## 二、…` + 叙述；**优先**管道表 **或** 多个 `###`（供分栏） | 该节**无表**时 **insert** 分栏（**首选落点**）；有表时在其他无表章补 **1 组** |
| 6 | 边界/风险 | `## 三、…` + 叙述 | **优先** 原段落 `#C21C13` / `#DB7800`；必要时再 **insert** 橙块 |
| 7 | 竞品/建议 | `##` + 段落 + 适量表 | 章间 **insert** `hr`；关键判断 **insert** `blockQuote` |

---

## 已有正文与表格设色（MUST）

Phase 1 已写入的 `heading` / `paragraph` / `table` **保留块 id**；Phase 2 用 **`otl.block_update`**（`operation: update_content`）改**已有**块，不要为设色再 insert 重复段落。

| 对象 | 最低要求 | 做法 |
|------|----------|------|
| 正文 **`paragraph`** | **≥3 个** | 从 `block_query` 取 `id`（`doc` 下、`heading` 后，**排除**文首蓝块/已删结论段内）；给关键词 `bold: true`，数字/日期/术语加 `color.fontColor`（`#116AF0`、`#078654`、`#C21C13`、`#DB7800`、`#757575`） |
| **MD 管道表** | **≥1 张表、≥2 单元格** | 定位 `table` → `tableRow` → `tableCell` → 内层 `paragraph` 的 **blockId**；仅改该格 `text` 的 `attrs`（涨跌字色、告警格底） |
| 风险/红线句 | **≥1 处** | 落在**原叙述段**上色；勿只把同样文字复制进新高亮块 |

示例（段落，只替换 `content` 里的 `text` 数组）：

```json
{
  "operation": "update_content",
  "blockId": "<PARAGRAPH_ID_FROM_QUERY>",
  "content": [
    { "type": "text", "content": "2025-10 Pro 档位 ", "attrs": {} },
    { "type": "text", "content": "向个人开放", "attrs": { "bold": true, "color": { "fontColor": "#078654" } } },
    { "type": "text", "content": "。", "attrs": {} }
  ]
}
```

表单元格：对该格内 `paragraph` 的 **blockId** 同样 `update_content`；变差 `#C21C13`，变好 `#078654`，留意格底 `#FBF5B3` / `#F7C7D3`（见下节）。

---

## 稳定分栏（调研 / 报告 / 方案 MUST）

长文成稿（非快速草稿）**MUST** 在正文章节 **至少 1 组** `column`。**栏数与列宽**由本轮内容定（`references/otl/node.md`：`columnItem` **1–10** 个；宽度百分比之和合理即可），例如并列两点用 2 列、SWOT 用 4 列。JSON 见「分栏示例」。

| 情况 | 做法 |
|------|------|
| 机制/对照节 **无** 该节大管道表 | 在该 `##` 下 **insert** 分栏（栏数匹配对比维度，如 2 方对照 / 4 象限） |
| 该节 **已有** 对照管道表 | **勿**在同节再插分栏；在「边界/机会」「路线/建议」等**另一无大表**章节补 **1 组** 分栏 |
| 并列方案 / 用户分群 / MECE | 选 **2–4 列**（或更多，不超过 10）；`columnItem.backgroundColor` 同类信息同色 |

Phase 1 若已用多个 `###` 写并列论点，Phase 2 可 **insert** 分栏并将要点收成各列短段（`block_insert` 于该 `##` 标题后），避免与外侧段落完全重复。

**禁止**：全文只有表、**0 组** `column`；为插分栏删掉已有 MD 表。

---

## 正文点睛（容器；在已有块设色之后）

常见失误：只 **insert** 文首蓝块、分栏、文末高亮，**从不** `block_update` 正文与表 → 版式未完成。

### 正文点睛预算（长文成稿）

在文首三项之后，用 `block_query` 遍历各 `##` 章节，**至少完成下表 5 项中的 4 项**（短文可减为 2 项）：

| 类型 | 数量 | 做法 |
|------|------|------|
| **一句话洞察** | **≥2** | 在关键分析段后 **insert** `blockQuote`（阶段判断、机制结论、读表 takeaway） |
| **章内高亮** | **1–2** | 非文首：蓝块补充「本章核心发现」或橙/粉块「需要关注」（见下节）；**不要**把整章包进高亮 |
| **段落内强调** | 与上节合并计数 | 同上「已有正文」；**不得**仅在高亮块新段里完成 |
| **表内强调** | 与上节合并计数 | 同上「已有表格」 |
| **节间分隔** | **≥2** | 主要 `##` 之间 **insert** `hr`（结论区后的 `hr` 可计入） |

**禁止**：全文仅 **1 个** 非文首 `highLightBlock` 且塞在文末当「需要关注」摘要墙；**禁止**高亮块内整段通体单色字（只给 **关键词/数字** 上色，正文句保持默认黑）。

## 样式选用：重点 vs 需要关注 vs 洞察

按**内容语义**选样式，同一语义全文同色。章节 `heading` **不加 emoji**；emoji 只放在 `highLightBlock.attrs.emoji`。

| 用户 / 文义 | 首选样式 | 次选 | 勿用 |
|-------------|----------|------|------|
| **文首总结论** | 蓝 `highLightBlock` 🎯 | — | 多个文首蓝块 |
| **本章核心发现 / 重点** | 章内蓝 `highLightBlock`（📌，底 **5**）**或** 段内 **bold + `#116AF0` 关键词** | `blockQuote` 一句收束 | 每节都套蓝壳 |
| **机制 / 对照**（无表） | `column` 2/4 列 | 管道表 | 为凑分栏拆表 |
| **口径 / 引述 / 机构观点** | `blockQuote` | 灰字 `#757575` 尾注段 | 占半页引用 |
| **需要关注 / 边界 / 合规红线** | 橙 `highLightBlock` ⚠️（底 **3**）**3–5 条短点**；位置在**对应章节内** | 段首 **bold** + `#DB7800` 或 `#C21C13` | 文末单独「需要关注」待办清单 🔴🟡（日报形态） |
| **风险已恶化 / 负面指标** | 字色 `#C21C13`；表格可用底 `#F7C7D3` | 粉底高亮 **2** | 无依据满屏标红 |
| **改善 / 正向信号** | `#078654`；底 `#C6EADD` 可选 | 绿高亮 **4** | — |
| **次要说明、脚注** | `#757575` | 小号 `fontSize` 13（可选） | 正文整段变灰 |

**「需要关注」落点**：写在 **边界、安全、合规、未解风险** 所在 `##` 节内，紧挨相关段落（先 1–2 段叙述，再橙块或上色段）。若全文仅一处风险，一节内一块橙高亮即可，**不要**复制到文末再贴一遍。

**「重点」落点**：除文首结论外，每个主要 `##` 宜至少有 **一种** 点睛（`blockQuote` 洞察、或段内加粗关键数、或一张表内高亮格）——不是再加一块全字色高亮。

### 章内蓝块（补充发现，非文首）

在某一 `###` 分析写完后 **insert**（emoji **📌**，样式同结论蓝）：

```json
{
  "type": "highLightBlock",
  "attrs": {
    "emoji": "📌",
    "style": { "backgroundColor": 5, "fontColor": 1, "borderColor": "#98C1FF" }
  },
  "content": [
    {
      "type": "paragraph",
      "content": [
        { "type": "text", "content": "本章要点", "attrs": { "bold": true } },
        { "type": "text", "content": "：……一句判断……" }
      ]
    }
  ]
}
```

### 需要关注（橙块，章节内）

```json
{
  "type": "highLightBlock",
  "attrs": {
    "emoji": "⚠️",
    "style": { "backgroundColor": 3, "fontColor": 5, "borderColor": "#FEC794" }
  },
  "content": [
    {
      "type": "heading",
      "attrs": { "level": 3 },
      "content": [{ "type": "text", "content": "需要关注" }]
    },
    {
      "type": "paragraph",
      "content": [
        { "type": "text", "content": "默认采集", "attrs": { "bold": true } },
        { "type": "text", "content": "：……", "attrs": {} }
      ]
    }
  ]
}
```

块内列表：每条单独 `paragraph`；**仅关键词**可用 `fontColor: "#C21C13"`，叙述句保持默认色。

### 洞察 `blockQuote`（段后一句）

`blockQuote.content` 只放 **IInline**（直接 `text`）；**勿**套 `paragraph`（见 `references/otl/node.md`）。

```json
{
  "type": "blockQuote",
  "attrs": { "align": 1 },
  "content": [
    {
      "type": "text",
      "content": "综合判断：Memory 与搜索历史分工清晰，但企业总闸关闭时全部不写。"
    }
  ]
}
```

插在对应 `paragraph` 之后（`block_insert` 到父块 `doc` 或节内，用 query 的 `index`）。

段落/表单元格 `block_update` 示例见上文 **「已有正文与表格设色」**。

---

## 语义色（只用下表）

### 行内 `text.attrs.color.fontColor`（12 色 hex，`references/otl/node.md` 白名单）

| hex | 语义 | 典型用法 |
|-----|------|----------|
| `#080F17` | 默认黑 | 正文默认 |
| `#C21C13` | 风险/下降 | 环比降、合规红线、🔴 判定 |
| `#DB7800` | 警告/留意 | 🟡 判定、需注意措辞 |
| `#078654` | 成功/上升 | 环比升、正常态 |
| `#0E52D4` | 信息蓝 | 少数 **二级标题** 强调（一篇 ≤1 个 `heading` 设色，可选） |
| `#116AF0` | 活跃蓝 | 结论块内次级强调句 |
| `#757575` | 次要灰 | 表脚说明、注释 |
| `#0080A0` / `#A639D7` / 其余 | 渠道/特殊 | 调研文一般不用；同一篇同类信息 **同色** |

一篇正文 **字色种类宜 2–3 种**；只对文义已表达的涨跌/风险着色，不替用户发明语义。

### 行内 `text.attrs.color.backgroundColor`（单元格/短片段）

仅用于表内告警格或短句底纹，**勿给表头整格写字底色**（会变成字高亮，盖住客户端表头灰底）。

| hex | 语义 |
|-----|------|
| `#F7C7D3` | 🔴 判定格底 |
| `#FBF5B3` | 🟡 留意格底 |
| `#D9EEFB` / `#C6EADD` / `#E6D6F0` | 淡蓝/绿/紫点缀（克制） |

### `highLightBlock.attrs.style`（整数枚举）

| 语义 | `backgroundColor` | `fontColor`（可选） | `borderColor`（hex，可选） |
|------|-------------------|---------------------|----------------------------|
| 结论 / 信息（默认） | **5** 蓝 | **1** 黑 | **`#98C1FF`** |
| 严重 / 立刻看 | **2** 粉 | **3** 红 | `#F2A7A7` |
| 警告 / 边界 | **3** 橙 | **5** 橙 | `#FEC794` |
| 成功 / 正常 | **4** 绿 | **7**–**9** 绿系 | — |

文首结论：**固定** 🎯 + 底 **5** + 边 **`#98C1FF`**。章内第二块只用 **2 或 3**。

### `column` / `columnItem.attrs.backgroundColor`

| 语义 | `columnItem.backgroundColor` | 列宽 |
|------|------------------------------|------|
| 两方对照（**示例** 2 列） | 列底 **5** / **1** 等 | 如各 `"50%"` |
| SWOT / 四象限（**示例** 4 列） | **3** / **7** / **4** / **2** 等 | 如各 `"25%"` |
| 风险 vs 机会（**示例** 2 列） | **2** 粉 / **4** 绿 | 按实需分列宽 |

列内只用 **短 `paragraph`**；要点用 **bold 关键词** 起句，避免深层列表嵌套。

---

## `block_insert` 片段（复制后改文案与 index）

### 文首结论块（在 `title` 后插入）

`blockId: "doc"`，`index: 1`（若已有块则按 query 结果调整）。`content` 为数组，含一块：

```json
{
  "type": "highLightBlock",
  "attrs": {
    "emoji": "🎯",
    "style": { "backgroundColor": 5, "fontColor": 1, "borderColor": "#98C1FF" }
  },
  "content": [
    {
      "type": "heading",
      "attrs": { "level": 2 },
      "content": [{ "type": "text", "content": "结论" }]
    },
    {
      "type": "paragraph",
      "content": [
        { "type": "text", "content": "记忆模型", "attrs": { "bold": true } },
        { "type": "text", "content": "：……" }
      ]
    }
  ]
}
```

列表要点：用多条 `paragraph`，每条内「**关键词**」`bold: true` + 叙述 `text`；或单段内 `listAttrs`（`type: 1` 无序），`level: 0`。

### 口径 `blockQuote`（紧接结论块后）

```json
{
  "type": "blockQuote",
  "attrs": { "align": 1 },
  "content": [
    {
      "type": "text",
      "content": "口径：Anthropic 公开帮助文档与 Release Notes，截至 2025-11。",
      "attrs": { "color": { "fontColor": "#757575" } }
    }
  ]
}
```

### 分栏示例（无表节；以下为 2 列，可增减 `columnItem`）

`content` 数组含一个 `column`，下挂若干 `columnItem`：

```json
{
  "type": "column",
  "content": [
    {
      "type": "columnItem",
      "attrs": { "width": "50%", "backgroundColor": 5 },
      "content": [
        { "type": "heading", "attrs": { "level": 3 }, "content": [{ "type": "text", "content": "Memory" }] },
        { "type": "paragraph", "content": [{ "type": "text", "content": "……" }] }
      ]
    },
    {
      "type": "columnItem",
      "attrs": { "width": "50%", "backgroundColor": 1 },
      "content": [
        { "type": "heading", "attrs": { "level": 3 }, "content": [{ "type": "text", "content": "搜索历史" }] },
        { "type": "paragraph", "content": [{ "type": "text", "content": "……" }] }
      ]
    }
  ]
}
```

插入位置：对应 `##` 标题之下、`block_query` 得到的 `index`。

### 表格内设色（保留 MD 表）

对 `tableCell` 内 **`paragraph` 的 blockId**（不是 table 根 id）`update_content`：

- 涨跌数字：`fontColor` `#C21C13` / `#078654`
- 判定格：字色 + 可选 `backgroundColor` `#F7C7D3` / `#FBF5B3`
- 表头：仅 **bold**，不设字底 `backgroundColor`

**勿** `insert_table` 重画整张表。

---

## Phase 2 操作顺序（推荐）

1. `block_query` → 导出正文 `paragraph` / `table` 内段落 **blockId** 列表  
2. **insert** 文首蓝块 → **delete** 重复 `## 结论` 段 → **insert** 口径、`hr`  
3. **block_update**：**≥3** 个正文 `paragraph` + **≥2** 个表单元格（**先于**大面积 insert 容器）  
4. **insert** **≥1 组** `column`（稳定分栏，先于或紧接正文设色）；`blockQuote` 洞察；风险节可橙块（**≤1** 个非文首高亮）  
5. `block_query` 验收（含 **`column`**、正文段/表 `fontColor` 或 `bold`，非仅高亮块内）

---

## 写入后检查

- [ ] 文首蓝结论 + 口径 + `hr`
- [ ] 正文 **≥1 组 `column`**
- [ ] **≥3 个 Phase 1 正文 `paragraph`** 经 `block_update` 有 bold/fontColor（非高亮块内）
- [ ] **≥1 张 MD 表** 内 **≥2 格** 有字色/格底
- [ ] 非文首高亮 **≤2**；色值来自 `references/otl/node.md`
- [ ] 未 doc 级全文覆盖；表未手搓替换
