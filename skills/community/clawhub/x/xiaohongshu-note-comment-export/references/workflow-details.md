# 执行细则与工具参考

通过主文连接检查后，按任务读取相关小节。文中脚本和素材路径以 Skill 根目录为基准。

## 补充执行条件

### 实际调用的工具

| 用途 | 小题工具中心 中的工具 | 关键参数 |
| --- | --- | --- |
| 从笔记链接读取详情、取得 noteId | `fetch_content_detail` | `request.link`、`request.plant="xhs"`、`request.include_comments=false` |
| 分页读取笔记评论 | `get_xhs_note_comments` | `request.noteId`、`request.sort`；下一页使用 `request.lastCursor` |
| 整理楼中楼 | 提取 `sub_comments`，保留 `target_comment`、数量和子评论游标 | `sub_comment_cursor` 是返回字段；当前无已注册的独立展开工具，不传入一级评论的 `lastCursor` |

具体参数、停止条件与能力变化处理见调用规则。工具名称和参数以当前 Agent 注册的 Schema 为准；不得用浏览器、HTTP 脚本或其他爬虫绕过 MCP。

## 材料与运行条件

直接提供笔记链接并导出本地文件时，无需飞书或钉钉 CLI。

本 Skill 聚焦评论正文与回复关系。按关键词找笔记用 `xiaohongshu-note-search`；回收作品点赞、收藏等指标用 `xt-work-data-collector`。评论接口只提供原始字段，不返回情感、热词统计或地域聚合等分析；本 Skill 不默认进行这些分析、回复评论或写入在线表格。

## 采集调用

采集使用 [小题采集调用](collection-routing.md) 中的入口和字段。对应的命令名用于 `command`，业务字段放入 `request`。
