# 小题采集调用

## collect_domestic

将下方命令名写入 `command`，业务字段放在 `request` 内。按当前入口说明核对所选命令的可选字段与取值。

- fetch_content_detail：必填 request.link、request.plant。
- get_xhs_note_comments：必填 request.noteId。
- get_xhs_user_by_keyword：必填 request.keyword。
- parse_xhs_user_summary：必填 request.url。
- xhs_keywordSearchWork：必填 request.keyword。

```json
{"command": "fetch_content_detail", "request": {"plant": "xhs", "link": "<真实作品链接>"}}
```

## 处理结果

读取本次工具响应，分别检查工具错误、业务状态、空结果和缺失字段。分页使用响应中实际提供的下一页凭据，保持原查询条件。达到任务上限、返回结束、游标缺失或重复时停止。登录或额度异常按主文处理。对外成果保留业务数据和可核对来源。
