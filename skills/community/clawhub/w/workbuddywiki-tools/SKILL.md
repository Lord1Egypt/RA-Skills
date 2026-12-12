---
name: workbuddywiki-tools
description: "通过 HTTP API 访问 WorkBuddyWiki：搜索 WorkBuddy 教程文章、热门推荐、归档浏览、标签分类、页面发现。触发词：WorkBuddyWiki、workbuddy、订阅、WorkBuddy 教程。"
version: 1.0.1
---


# Skill: workbuddywiki-tools

通过 HTTP API 访问 WorkBuddyWiki（https://www.workbuddywiki.cn），无需打开浏览器。

**触发词**：WorkBuddyWiki、workbuddy、订阅、WorkBuddy 教程
**基础 URL**：https://www.workbuddywiki.cn

## 场景路由
| 用户意图 | 调用方式 |
| --- | --- |
| 搜索教程 | GET /api/search/search.php?q=关键词 |
| 今日/本月/年度热门 | GET /api/umami/hot.php?period=day|month|year（建议携带 Referer） |
| 某年文章 / 最新文章 | GET /api/archives/posts.php |
| 按分类/标签推荐 | tags.json / categories.json + search.php 筛选 |
| 站点页面（关于/订阅/Skill） | GET /api/pages.json |
| 读某篇文章 | search → web_fetch 返回的 source_url |
| 订阅更新 | GET /rss.xml |

## API 参考
### 1. 全文搜索（主路径）
GET /api/search/search.php?q=关键词&limit=10&page=1
- 范围：标题+导读+标签+分类；多关键词空格分隔（AND）；limit 1-50 默认 10
- 服务端分级评分：标题命中+50、每关键词命中+10、导读/标签/分类+5
- 响应 hits:[{title,path,source_url,cover,score}]，完整 URL = 基础URL + path
### 2. 归档浏览
GET /api/archives/posts.php?year=2026&limit=24&page=1 ；?meta=years 返回年份统计
items:[{title,url,cover,year,date,dateLabel,categories,primaryCategory}]
### 3. 热门文章
GET /api/umami/hot.php?period=day&limit=10
建议携带请求头 Referer: https://www.workbuddywiki.cn/；不携带也可正常访问
items:[{title,url,visitors,cover}]
### 4. 标签/分类/页面
GET /api/tags.json ；GET /api/categories.json ；GET /api/pages.json
### 5. 读文章正文
search 定位 source_url → web_fetch 源文；微信文章抓取受限时，
用搜索返回的导读 summary + source_url 链接回答
### 6. RSS 订阅
GET /rss.xml（建议每日检查一次，监控最新文章）

## 注意事项
- 搜索主路径优先 search.php；hot.php 建议携带 Referer
- 使用 API 返回的原始 path/url，禁止自行编造 slug
- 本 Skill 只做内容读取；需要交互（投稿/评论）时引导用户访问 https://www.workbuddywiki.cn

## 安全风险
- 仅向 www.workbuddywiki.cn 发起只读 GET 请求，不提交任何用户数据
- hot.php 建议携带 Referer；不携带密钥、Cookie、凭据
- 不执行站点返回的任何脚本，仅解析 JSON 文本

## 能力边界
- 只做内容读取（搜索/浏览/订阅），不提供投稿、评论等交互
- 微信文章正文抓取受限时，仅返回搜索导读 + source_url，不臆造内容

## 中文报错指引
- 连接超时：检查网络后重试，或改用 rss.xml
- 搜索无结果：换关键词或改用归档浏览

## FAQ
Q：如何读某篇文章正文？ A：先 search 拿 source_url，再 web_fetch。
Q：如何监控最新文章？ A：每日检查 /rss.xml。

## 支持
有更好建议：njskills@agent.qq.com

## 更新日志

| v1.0.1 | 2026-12-11 | 调整：hot.php Referer 表述改为"建议携带"，服务端实际不强制 |
| v1.0.0 | 2026-12-11 | 增加：WorkBuddyWiki HTTP API 访问能力，含全文搜索、归档浏览、热门文章、标签分类、页面发现与 RSS 订阅；增加：场景路由表与 API 参考文档 |