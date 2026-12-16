# HTML 日报导出

“查看更多”直接展示第 21 条到已获取结果末尾；上下文丢失时明确说明需要重新查询，不能假装读取了缓存。HTML 首次包含前 20 条；查看更多后按需生成包含全部已获取条目的 HTML。不得为了渲染重复取数。

可直接由宿主生成 HTML；若有 Python 3.8+，可用包内离线渲染器，无需第三方 Python 包：

```bash
python3 scripts/gen_xhs_html.py --input_json /path/to/query-cache.json --top 20 --output /path/to/小红书每日爆款笔记_分类_YYYYMMDD_HHmmss.html
```

输入文件由 Agent 显式将 MCP 响应映射后写入，不是原始响应自动落盘。内部缓存结构为：

```json
{
  "rank_date": "YYYY-MM-DD",
  "category": "实际查询分类",
  "queried_at": "实际查询时间，含时区",
  "updated_at": null,
  "articles": [
    {
      "rank": 1,
      "title": "工具返回的标题",
      "note_url": "https://example.com/note",
      "author": "工具返回的作者",
      "author_url": null,
      "fans": null,
      "metrics": {
        "interactions": {"total": 0, "added": null},
        "likes": {"total": null, "added": null},
        "comments": {"total": null, "added": null},
        "collects": {"total": null, "added": null},
        "shares": {"total": null, "added": null}
      }
    }
  ]
}
```

这是 Skill 的内部导出格式，不是 MCP 的请求或响应 schema。字段取实际值；没有返回的值保留 null，不能复制示例填充。缓存可留在任务临时目录，无需作为附件交付。文件缺失或无效时渲染器直接报错，绝不联网回退。HTML 保留原顺序、标题、链接和数值，支持浏览器打印/另存 PDF；不承诺未经验证的图片或 PDF 导出效果。


字段来源见 [命令说明](mcp-tools.md)，结果完整性见 [输出与异常](output-and-errors.md)。
