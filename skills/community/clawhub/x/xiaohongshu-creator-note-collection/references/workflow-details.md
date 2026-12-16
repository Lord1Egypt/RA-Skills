# 执行细则与工具参考

通过主文连接检查后，按任务读取相关小节。文中脚本和素材路径以 Skill 根目录为基准。

## 补充执行条件

分页只有在明确收到结束信号且没有未解决的缺页时才标记“完成”。覆盖范围受平台可见性、接口返回和权限影响；不得把当前结果描述成账号全部历史内容的保证。详细规则见 [字段与 Excel 导出规范](output.md)。

## 材料与运行条件

Excel 优先用宿主表格能力；备用导出脚本只整理本地数据，需已具备 Python 3。

## 小题工具中心调用方式

小红书主页解析、笔记列表和详情查询通过 **`collect_domestic`** 调用，并使用对应的 `command`：

| 任务 | 实际调用方式 | 参数要点 |
| --- | --- | --- |
| 解析主页身份 | `collect_domestic`，`command="parse_xhs_user_summary"` | `request.url` 必填；完整主页链接 |
| 分页读取主页笔记 | `collect_domestic`，`command="get_user_notes"` | `request.userId` 必填；续页参数以当前 Schema 为准 |
| 补取单篇笔记详情 | `collect_domestic`，`command="fetch_content_detail"` | `request.link`、`request.plant` 必填；只查单篇，不用于主页分页 |

执行时按当前 MCP 工具定义和返回结果处理。参数、响应或工具入口变化时，暂停受影响的步骤并按当前定义调整，不猜字段。

详细参数、分页判断和字段映射见 [工具与分页规则](collection.md)。

## 采集调用

采集使用 [小题采集调用](collection-routing.md) 中的入口和字段。对应的命令名用于 `command`，业务字段放入 `request`。
