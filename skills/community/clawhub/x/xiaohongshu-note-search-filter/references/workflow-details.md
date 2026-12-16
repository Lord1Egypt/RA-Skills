# 执行细则与工具参考

通过主文连接检查后，按任务读取相关小节。文中脚本和素材路径以 Skill 根目录为基准。

## 补充执行条件

### 实际调用的工具

所有平台数据工具均来自 小题工具中心，具体参数及返回检查见 [搜索工具与筛选规则](search-and-filter.md)。

| 用途 | 工具 | 关键参数 |
| --- | --- | --- |
| 按关键词搜索小红书笔记 | `xhs_keywordSearchWork` | `request.keyword`；可配 `noteTime`、`noteType`、`sort`、`page`、`pageSize` |
| 搜索结果缺少筛选必需字段时，按需补详情 | `fetch_content_detail` | `request.link`、`request.plant="xhs"`、`request.include_comments=false` |

工具名称及参数以当前 Agent 实际注册的 Schema 为准。必需搜索工具不可用时停止搜索并报告；不得用浏览器、HTTP 脚本或其他爬虫绕过。用户要求制作或修改本 Skill 时，不执行业务采集，也不索要测试关键词。

## 材料与运行条件

- **写入飞书**：需要安装 `lark-cli`、完成登录，并有目标表格的相应权限。
- **写入钉钉**：需要安装钉钉 CLI `dws`、完成登录，并有目标表格的相应权限。

只要本地链接清单时，无需安装表格 CLI。已要求写表时，会在采集前检查对应 CLI；不可用就先说明问题，由你选择修复后继续，或先采集导出文件。

本 Skill 用关键词发现笔记。已经有作品链接、只想更新点赞收藏等数据时，请使用 `xt-work-data-collector`。这里不默认下载媒体、抓评论正文或做账号诊断。

## 采集调用

采集使用 [小题采集调用](collection-routing.md) 中的入口和字段。对应的命令名用于 `command`，业务字段放入 `request`。
