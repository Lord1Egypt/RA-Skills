---
name: web-distill-kit
description: "把网页内容完整蒸馏萃取为干净 Markdown 并可产出结构化萃取卡。主路用 Jina Reader（r.jina.ai，免费，自动渲染 JS），降级路 markitdown/内置网页抓取。适合：复杂/动态/需登录外网而打不开的页面、批量网页萃取、公众号/知乎/小红书等分享页转干净正文。触发场景：用户要求'蒸馏这个网页''网页转Markdown''抓取并萃取页面内容'（批量或复杂页面时优先用本 skill）。"
description_zh: "网页内容蒸馏萃取（Jina Reader 主路，批量+动态页）"
description_en: "Distill web pages into clean Markdown via Jina Reader with fallbacks"
version: 1.0.0
author: dzz-777
display_name: "网页蒸馏器"
display_name_en: "Web Distiller"
examples_zh:
  - "蒸馏这个网页，转成干净的 Markdown"
  - "把这篇公众号文章抓下来萃取正文，去掉广告和导航"
  - "批量蒸馏这 5 个链接，每个出一页内容摘要"
examples_en:
  - "Distill this web page into clean Markdown"
  - "Grab this article and extract the body text without ads or navigation"
  - "Batch-distill these 5 links with a one-page summary each"
allowed-tools: Read,Write,Bash,Glob,Grep,WebFetch,DeferExecuteTool
triggers:
  - 蒸馏这个网页
  - 网页蒸馏
  - 网页转Markdown
  - 批量抓取网页
  - 萃取页面内容
metadata:
  notes: "简单单页直接用内置 WebFetch 即可，不必启动本 skill；本 skill 价值在动态页渲染、批量、正文净化。"
---

# 网页蒸馏器（Web Distiller）

把网页变成**干净正文 Markdown**（去广告/导航/评论噪音），并可续接萃取成卡。

## 路由（按页面难度选路，2026-10-26 实测校准）

| 页面类型 | 用哪条路 |
|---|---|
| 静态文章页（博客/新闻/文档） | **路 1：trafilatura 本地净化**（主路） |
| 公众号/知乎/普通资讯页 | **路 1**（直接抓+净化） |
| JS 渲染的动态页、SPA、需点击加载 | **路 2：playwright 本地无头渲染**（本机已装 playwright-cli skill） |
| 批量（≥5 页） | 路 1 + 批量脚本（纯本地无限速） |
| 以上全失败 | 路 3 降级链 |

> ⚠️ Jina Reader（r.jina.ai）在本机网络实测 SSL 被重置（2026-10-26），仅作最后备选，不作主路。

## 路 1：trafilatura 本地净化（主路，已装好）

```python
# 环境变量 PY=python3   # 用本机任一 Python 3 环境;WorkBuddy 用户可用内置环境
import trafilatura
html = trafilatura.fetch_url(url)                       # 抓取
md = trafilatura.extract(html, output_format="markdown",
                         include_links=True, include_tables=True)  # 净化成 Markdown
```

要点：
- 纯本地运行：去广告/导航/评论噪音，保留标题/正文/表格/链接
- 中文页面净化效果好；无外部服务依赖、无限速
- 批量：循环调用即可，失败页记入索引继续下一页

## 路 2：playwright 本地渲染（JS 页）

页面 trafilatura 抓不到正文或正文明显残缺（SPA 动态加载）时：
调 playwright-cli skill 无头打开页面 → 等渲染完成 → 存 HTML → 交给 trafilatura 净化。

## 路 3：降级链（按序尝试）

1. `markitdown "<url>"`（本地已装 markitdown-skill）
2. 内置 WebFetch 工具（摘要式，拿全文用它 `-`）
3. `curl https://r.jina.ai/<url>`（本网络可能被重置，失败即止，不重试）
3. 仍失败 → 告知用户页面不可达（登录墙/反爬），如实说明，不编造内容

## 萃取成卡（可选续接）

拿到干净 Markdown 后，按需产出萃取卡：

- **事实与判断分离**：页面里说的 = 事实层；我的归纳 = 判断层
- 记录：标题/作者/发布日期/URL/抓取日期（信源可溯）
- 存疑内容标 `[?]`；广告软文属性要标注（影响 confidence）
- 用户要推 ima 时：`create_media` → COS → `add_knowledge`，**推前必须确认**

## 产出物规范

- 单页：`<当前任务目录>/网页正文_标题.md`
- 批量：任务夹下 `pages/` 存原始正文 + 一份 `索引.md`（URL↔文件↔一句话摘要）
- 成品卡放任务夹根目录

## 边界与诚实声明

- 主路全本地运行，无限速无配额；仅部分海外站点受本机网络可达性影响
- 登录墙/付费墙页面无法绕过——不装能绕
- 抓取内容版权归原站，仅个人学习蒸馏用
