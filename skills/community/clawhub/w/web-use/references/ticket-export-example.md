# 示例：分页工单的每日增量导出

本例以虚构的工单列表演示 API 模式。地址使用保留域名，替换为已获授权的接口后再执行。使用自带的本地测试可验证同一类流程。

## 先核对数据结构

假设 GET 接口接受 offset 和 limit，返回符合条件的总行数 total，以及本页的 rows。前三页依次返回编号 001、002，003、002，004。接口报告五行，按编号合并后得到四张工单。同一编号对应不同内容时应先核实数据源。

```json
{
  "total": 5,
  "rows": [
    {"ticketId": "001", "subject": "示例工单 A", "ticketStatus": "待处理"},
    {"ticketId": "002", "subject": "示例工单 B", "ticketStatus": "已完成"}
  ]
}
```

## 生成独立项目

在技能根目录执行。PY 为已确认的解释器，URL 为获准访问的目标。先查看侦察结果，若命中访问限制则停止。

```bash
"$PY" scripts/probe_site.py "$URL" --out "$WORK/profile.json"
"$PY" scripts/scaffold_export.py "$WORK/ticket-export" --mode api
```

将下列字段合并到生成项目的 config.json。按真实接口更新 system.base_url、system.referer、list.url、认证方式和字段映射。若接口支持稳定排序，可将实际排序参数放入 list.params。

```json
{
  "system": {"base_url": "https://tickets.example.invalid", "referer": "https://tickets.example.invalid/"},
  "source": {"channel": "api", "max_pages": 10000, "delay": 0.5, "timeout": 30},
  "list": {
    "url": "https://tickets.example.invalid/api/tickets",
    "method": "get", "params": {}, "paging": "offset",
    "offset_key": "offset", "limit_key": "limit", "page_size": 2,
    "rows_key": "rows", "total_key": "total"
  },
  "fields": {"id": "ticketId"},
  "output": {"columns": [
    {"key": "ticketId", "title": "编号"},
    {"key": "subject", "title": "标题"},
    {"key": "ticketStatus", "title": "状态"}
  ]}
}
```

## 验证与补漏

在生成的项目目录内执行。样本试写与正式输出使用不同路径。输入编号应为字符串。

```bash
"$PY" export_main.py --check
"$PY" export_main.py --limit 20 --dry-run
"$PY" export_main.py --limit 20 -o sample.xlsx
"$PY" export_main.py --state
"$PY" export_main.py --full
```

首次增量应写入四张不同工单。再次运行时若数据未变，新增为零。即使编号 005 的工单业务日期较早，只要它出现在之后的扫描范围内，核对结果就应显示待补一条。确认来源和范围后运行 `--full --state` 补导。历史状态仅依据成功回读的编号更新。

若目标系统通过异步任务生成报表，请根据公开接口文档适配 web_client.AsyncExportTask。提交前确认操作授权，核对任务归属、完成状态和下载来源。无法区分本人任务时停止下载。
