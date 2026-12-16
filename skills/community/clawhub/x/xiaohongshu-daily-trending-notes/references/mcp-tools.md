# 小红书每日爆款榜单命令

调用前必须先通过 [日期检查](recipes.md#调用前日期检查)，不能为了确认是否更新而调用。成功查询即使返回空列表也会消耗额度。

榜单使用小题 MCP 命令 `get_xhs_daily_rank`。已验证的业务参数如下，两个字段均必填：

| 参数 | 已验证类型与格式 | 示例 |
| --- | --- | --- |
| `rankDate` | 字符串，YYYY-MM-DD | `2026-12-07` |
| `category` | 分类名称字符串 | `综合全部` |

宿主直接暴露同名工具时使用其 schema；通过 `ai-tool-center` 分类入口暴露时，调用 **`collect_domestic`**，将命令放入 `command`，两个业务参数放入 `request`。已验证的调用：

```json
{
  "command": "get_xhs_daily_rank",
  "request": {"rankDate": "2026-12-07", "category": "综合全部"}
}
```

这不是 Shell 命令。不要虚构 CLI、HTTP 代理或 MCP 地址，不使用本地脚本代替 MCP 取数。工具响应就是查询结果，不会自动生成同名本地 JSON 文件。

已验证成功响应为 `code=200`、`success=true`，笔记数组位于 `data.list`，`data.summary` 可以为空对象。优先读取 MCP 的 `structuredContent`；只有文本响应时解析相应 JSON。MCP 返回 `isError=true`、明确业务失败或结构异常时，不能当作成功空榜。一次成功查询已返回 50 条；不额外传入未经验证的 `source`、`top_n` 或分页字段。宿主实时 schema 如有变化，以实际定义为准并更新适配。

请求日期保留在查询上下文中；`publicTime` 是笔记发布时间，不能当作榜单数据日期。没有返回数据更新时间时，不自行填写。接口没有提供总量或分页协议时，只称“本次返回 50 条”，不称平台全部笔记。


## 字段映射

`data.list` 中每条记录映射到 HTML 内部格式如下，原始字段大小写和拼写保持不变：

| 内部字段 | 实际返回字段 |
| --- | --- |
| `rank` | 数组顺序从 1 开始编号；有明确原始排名时优先保留 |
| `title` / `note_url` | `title` / `photoJumpUrl` |
| `author` / `author_url` / `fans` | `userName` / `userJumpUrl` / `fans` |
| `metrics.interactions.total` / `added` | `anaAdd.interactiveCount` / `anaAdd.addInteractiveount` |
| `metrics.likes.total` / `added` | `anaAdd.useLikeCount` / `anaAdd.addLikeCount` |
| `metrics.comments.total` / `added` | `anaAdd.useCommentCount` / `anaAdd.addCommentCount` |
| `metrics.collects.total` / `added` | `anaAdd.collectedCount` / `anaAdd.addCollectedCunt` |
| `metrics.shares.total` / `added` | `anaAdd.useShareCount` / `anaAdd.addShareCount` |

`desc`、`coverUrl`、`userHeadUrl`、`publicTime` 也可能返回。字段为空或未返回时保持未知；`w+` 为接口的近似展示值，保留原值，做比较时说明近似口径，不伪装成精确原始计数。


## 能力边界

仅查询分类日榜；关键词用于匹配分类，不是关键词全文搜索。当前已验证调用没有请求侧条数、排序或分页字段，不传 `page`、`count`、`cursor` 等未确认参数。保留响应顺序，不按累计指标重排。不能仅凭榜单生成平台全量数据、精确曝光量、点击率、转化率或未来流量预测。
