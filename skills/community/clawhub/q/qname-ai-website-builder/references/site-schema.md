# site.json 说明（ai-website-builder 2.0）

`site.json` 是本地预览脚本的输入。所有文本都会在输出时转义；数组和对象的键名区分大小写。可从 `examples/` 复制完整示例后修改。

## 顶层字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `name` | string | 是 | 站点或业务名称 |
| `template` | string | 否 | `service`、`product` 或 `creator`，默认 `service`；命令行 `--template` 可覆盖 |
| `language` | string | 否 | 语言代码，如 `zh-CN`、`en`，默认 `zh-CN` |
| `title` | string | 否 | 网页标题；省略时使用 `name · hero.title` |
| `description` | string | 否 | 搜索摘要和社交分享描述；省略时取首屏说明的前 150 字 |
| `brand` | object | 否 | `{ name?, tagline? }`；`name` 默认取顶层 `name` |
| `hero` | object | 是 | 首屏内容，见下 |
| `nav` | array | 否 | `[{ label, href }]`；省略时自动按区块生成，`[]` 表示不显示文字导航 |
| `sections` | array | 是 | 至少一个区块，按顺序渲染 |
| `contact` | object | 否 | 联系方式区块；若 `sections` 中已有 `type: "contact"`，本字段不渲染 |
| `footer` | string | 否 | 页脚补充说明（版权行会自动添加） |
| `year` | number | 否 | 页脚年份，默认当前 UTC 年 |

### hero

```json
{
  "eyebrow": "南京本地 · 藤椅换面",
  "title": "木框还好，藤面破了？先拍这两张照片。",
  "lead": "先看破损位置和藤面的固定方式，再告诉你能不能接、怎么报价。",
  "primary": { "label": "发照片询价", "href": "#contact" },
  "secondary": { "label": "先看承接范围", "href": "#services" },
  "highlights": ["只接木框完好的椅子", "先确认再报价"],
  "image": { "src": "https://example.com/photo.jpg", "alt": "木框完好的藤椅" }
}
```

- `title`、`lead` 必填；其余可选。
- `primary` / `secondary` 必须有 `label` 和 `href`。
- `image` 可写对象 `{ src, alt }` 或直接写图片地址字符串。
- 没有 `image` 时，页面用品牌首字生成装饰性首屏面板，不引用外部图片。

### 链接规则

`href` 只允许：

- 页内锚点 `#id`（目标 id 必须存在，如 `#top` 或某区块的 `id`）；
- 相对路径 `/...`、`./...`、`../...`；
- `http://`、`https://`、`mailto:`、`tel:`。

不允许 `javascript:`、协议相对链接 `//...` 或包含空白字符的链接。指向不存在锚点的按钮或导航会直接校验失败。

### 图片规则

`src` 允许：

- `http://` / `https://` 图片地址；
- `data:image/png|jpeg|webp|gif;base64,...`；
- 相对路径（相对于最终 `index.html` 所在目录；本地图片需自行放到输出目录附近）。

不允许 `//...`、`javascript:`、`data:image/svg+xml` 或其他协议。带图片的 `gallery` 条目必须写 `alt`；其他图片未写 `alt` 时输出空 `alt`，建议所有信息性图片都补上准确替代文字。

## sections 通用字段

每个区块都是对象，至少包含 `type`：

| 字段 | 说明 |
| --- | --- |
| `type` | `features`、`products`、`stats`、`about`、`gallery`、`faq`、`contact`、`cta` 之一 |
| `id` | 可选；字母开头，只含字母、数字、下划线、连字符。省略时按类型自动生成；重复会报错 |
| `eyebrow` | 可选，小标题 |
| `title` | 可选或按区块要求（见下） |
| `lead` | 可选，区块说明 |
| `navLabel` | 可选；自动生成导航时使用的短标签 |

### 各区块字段

**features**（服务/特点卡片）

```json
{
  "type": "features",
  "id": "services",
  "eyebrow": "承接范围",
  "title": "先确认木框，再谈换面",
  "lead": "不是所有藤椅都适合换面。",
  "items": [
    { "title": "木框完好", "text": "椅面破损可以换；木框开裂、松动或变形需要先看照片确认。" }
  ]
}
```

`items` 至少一项，每项需要 `title`、`text`。

**products**（产品/服务列表）

```json
{
  "type": "products",
  "id": "products",
  "title": "产品系列",
  "lead": "以下规格为示例，发布前请核对。",
  "items": [
    {
      "tag": "Indoor",
      "name": "Linear LED fixtures",
      "summary": "Clean linear lighting for commercial interiors.",
      "points": ["Length and mounting options", "Color temperature options"],
      "price": "Quotation on request",
      "image": { "src": "images/linear.jpg", "alt": "Linear LED fixture" }
    }
  ]
}
```

`items` 至少一项；每项需要 `name`、`summary`，`tag`、`points`、`price`、`image` 可选。

**stats**（数字/事实卡片）

```json
{ "type": "stats", "title": "关键信息", "items": [{ "value": "48h", "label": "报价回复" }] }
```

`items` 至少一项，每项需要 `value`、`label`。没有依据的数字不要填。

**about**（关于/过程说明）

```json
{
  "type": "about",
  "id": "about",
  "title": "为什么先看椅底？",
  "paragraphs": ["藤面不是只看破洞大小。", "椅底能看到固定方式和木框接口。"],
  "facts": [{ "label": "服务地区", "value": "南京" }]
}
```

`paragraphs` 至少一段，或用 `text` 代替；`facts` 可选，每项需要 `label`、`value`。

**gallery**（作品/图片网格）

```json
{
  "type": "gallery",
  "id": "work",
  "title": "代表项目",
  "items": [
    { "src": "images/project-1.jpg", "alt": "山野面包房包装", "caption": "山野面包房 · 品牌与包装" },
    { "caption": "占位项目（暂未配图）" }
  ]
}
```

每项至少需要 `src` 或 `caption`；有 `src` 时必须写 `alt`。没有 `src` 时渲染文字占位卡片。

**faq**（常见问题）

```json
{
  "type": "faq",
  "id": "faq",
  "title": "常见问题",
  "items": [{ "q": "只有一把椅子，也接吗？", "a": "可以先发照片确认。" }]
}
```

`items` 至少一项，每项需要 `q`、`a`。

**contact**（联系区块）

```json
{
  "type": "contact",
  "id": "contact",
  "title": "发照片询价",
  "text": "把椅面和椅底两张照片一起发来。",
  "items": [
    { "label": "微信", "value": "请替换为已确认的公开微信号" },
    { "label": "邮箱", "value": "sales@example.com", "href": "mailto:sales@example.com" }
  ]
}
```

`items` 至少一项，每项需要 `label` 和 `value` 或 `href`。顶层 `contact` 可直接使用相同结构，脚本会将其追加为联系区块。

**cta**（行动提示条）

```json
{
  "type": "cta",
  "title": "准备开始了吗？",
  "text": "先发一段业务介绍，看看第一版预览。",
  "button": { "label": "联系我", "href": "#contact" }
}
```

需要 `title` 和 `button`；`button` 需要 `label`、`href`。

## 自动导航与锚点

不写 `nav` 时，脚本自动生成：

- 中文：首页、服务、产品、数据、关于、作品、问答、联系；
- 英文：Home、Services、Products、Numbers、About、Work、FAQ、Contact；
- `cta` 区块不加入自动导航；重复区块自动生成唯一 id。

显式 `nav` 的每个 `#anchor` 必须指向存在的 `id`（`#top` 始终存在）；首屏主按钮的 `href` 如果与某个导航项相同，页头只保留按钮，避免重复链接。

## 校验与错误

运行：

```sh
python3 scripts/build_site.py --input site.json --out qname-site-preview --template service --check
```

出现以下情况会返回非零退出码并提示具体字段：

- 顶层不是对象、缺少 `name` / `hero` / `sections`；
- `hero.title`、`hero.lead` 或区块必填文本为空；
- 区块 `type` 不受支持或数组为空；
- `id` 重复、锚点不存在；
- 链接或图片地址使用了不允许的协议/格式；
- `gallery` 带图但缺少 `alt`。
