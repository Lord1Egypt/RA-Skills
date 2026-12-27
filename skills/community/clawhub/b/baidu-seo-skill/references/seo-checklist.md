# SEO 诊断规则全集 + 逐条修复代码

`baidu-seo-cli check` 的依据，对齐 spider 侧《HTML 搜索发现与收录 Skill-spider 侧依赖字段搜集》与《自有产品推送通路说明》。

每条规则输出格式：

```json
{"rule": "<id>", "severity": "P0|P1|P2", "desc": "<问题>", "fix": "<改法>", "impact": "<影响>"}
```

**用法**：`check` 报出 `rule` 后，在下面对应小节找到「改法」，直接抄代码。所有改动都只落在 `<head>` 里，除了 iframe 那条要动正文。

---

## P0 — 不修就进不了收录

### title

- **要求**：`<head><title>` 存在、非空、去空白后 ≤32 个汉字（64 字节）。
- **常见踩坑**：`Untitled`、`未命名`、`index`、纯文件名（`index.html`）都算不合格；多页面应用各页 title 不能完全一样。
- **改法**：

```html
<title>房贷计算器 - 等额本息/等额本金在线计算</title>
```

- **怎么定文案**：`页面核心功能 + 一个差异化说明`。拿不准就问用户：「这个页面一句话是干什么的？给两个关键词就行。」
- **影响**：只改 `<head>`，不动功能。

### description

- **要求**：`<meta name="description">` 存在、非空、≤200 字，别和 title 完全重复。
- **改法**：

```html
<meta name="description" content="在线房贷计算器，支持等额本息与等额本金两种还款方式，输入贷款金额、年限、利率即可查看每月月供与总利息。">
```

- **建议写法**：`做什么 + 输入什么 + 输出什么 + 免费/无需注册` 这类信任点。
- **影响**：只新增 meta。

### dateUpdate（发布/更新时间）

- **要求**：`<meta name="dateUpdate" content="YYYY-MM-DD">`，也接受 `YYYY-MM-DD HH:MM:SS` 或 ISO8601。
- **改法**：

```html
<meta name="dateUpdate" content="2026-12-21">
```

- **每次实质更新页面内容时同步改这里**，它会影响排序与展现。
- **影响**：只新增 meta。

### iframe 嵌套正文（收录杀手）

- **要求**：正文不能整块塞进 `<iframe>`。搜索引擎基本不索引 iframe 内的文字，摘要会变空。
- **判定**：iframe 宽高 > 60% 视口，或 style 带 `width:100%;height:100%` → 视为正文嵌套；广告位、评论挂件这类小 iframe 放行。
- **改法（按代价从低到高）**：
  1. iframe 外补一段等价的静态说明文字（`<noscript>` 不算，必须在正常 DOM 里）；
  2. 用 fetch + innerHTML 把内容物化到同页；
  3. 改成服务端渲染。
- **影响**：动 DOM，**必须回归功能**。改之前先跟用户说清「这块要动结构，可能要重新测一遍」。

### robots / noindex

- **要求**：不能有 `<meta name="robots" content="noindex">` 或 `content="none"`。
- **改法**：

```html
<meta name="robots" content="index,follow">
```

或者直接删掉这条 meta（默认就是 index,follow）。
- **影响**：只改 meta，但这是「为什么搜不到」最常见的原因之一，优先查。

---

## P1 — 影响质量分与展现

### canonical

- **要求**：`<link rel="canonical" href="...">` 指向本页规范 URL（无冗余参数、全小写）。
- **改法**：

```html
<link rel="canonical" href="https://your.site/app.html">
```

- **影响**：只新增 link。

### URL 规范（看线上地址，不改代码）

- 无冗余追踪参数（`utm_*` 按业务定，能删则删）；
- 路径全小写，同目录不要出现只差大小写的两个地址；
- **Skill 侧只提示，不自动改线上路由**。要改就是服务端 301。

### 结构化数据（JSON-LD）

- **期望类型**：工具类 `WebApplication` / `SoftwareApplication`；兜底 `WebPage`。
- **必填**：`name`、`url`；推荐：`description`、`applicationCategory`、`operatingSystem`、`datePublished` / `dateModified`。
- **改法（插在 `</head>` 前）**：

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "WebApplication",
  "name": "房贷计算器",
  "url": "https://your.site/app.html",
  "description": "在线计算等额本息与等额本金月供",
  "applicationCategory": "FinanceApplication",
  "operatingSystem": "Web",
  "datePublished": "2026-12-21",
  "dateModified": "2026-12-21"
}
</script>
```

- **影响**：新增 script，不影响功能。JSON 必须合法（少个引号整段失效），写完用 `python -c "import json;json.load(open(...))"` 之类验一下。

### viewport / 移动适配

- **改法**：

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
```

### sitemap 可发现性

- 多页面应用建议根路径放 `sitemap.xml` 并在 `robots.txt` 里声明。
- 但**本技能上报走的是显式子链清单**（`links --out`），不依赖 sitemap 文件；这里只是建议补齐，别把它当成上报前提。

---

## P2 — 建议项（不影响能不能收录，影响体验与判断）

- `<html lang="zh-CN">` 声明；
- `<meta charset="utf-8">` 在前 1024 字节内；
- 图片都有 `alt`；
- 外链 `rel` 属性合理（`noopener`、必要时 `nofollow`）；
- **首屏有真实文本**：纯 JS 渲染的空壳页会被判 `content.thin`。重要子链请用 `<a href>` 落地，别只靠 JS 跳转。

---

## 一页搞定的最小可收录 head

不确定要改哪些时，把 head 改成这个样子（字段按实际页面替换）：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>房贷计算器 - 等额本息/等额本金在线计算</title>
  <meta name="description" content="在线房贷计算器，输入金额、年限、利率即可查看月供与总利息。">
  <meta name="dateUpdate" content="2026-12-21">
  <meta name="robots" content="index,follow">
  <link rel="canonical" href="https://your.site/app.html">
  <script type="application/ld+json">
  {"@context":"https://schema.org","@type":"WebApplication","name":"房贷计算器","url":"https://your.site/app.html"}
  </script>
</head>
<body>
  <h1>房贷计算器</h1>
  <p>输入贷款金额、贷款年限与年利率，立即计算等额本息与等额本金的每月月供、总利息与还款总额。</p>
</body>
</html>
```

## 改完怎么验

```bash
<CLI> check --file app/index.html --json     # 期望 summary 里 P0/P1 为 0
curl -sI https://your.site/app.html | head -1 # 期望 HTTP/2 200
```

## 输出示例

```json
{
  "file": "app/index.html",
  "title": "房贷计算器",
  "issues": [
    {"rule": "title.missing", "severity": "P0", "desc": "缺少 title 标签，影响搜索收录",
     "fix": "补充 title 为「房贷计算器」", "impact": "会更新页面头部，不影响现有功能"}
  ],
  "summary": {"P0": 2, "P1": 1, "P2": 0}
}
```
