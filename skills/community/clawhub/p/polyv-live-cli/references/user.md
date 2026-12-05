# 用户账号设置

命令族：`user`

用途：子账号、组织、默认模板、用户设置、账单、观看日志、MR 并发、短信通知、用户等级、套餐与资源、信息采集表单、直播日历。

执行前必须先运行：

```bash
<CLI> user --help
```

help 描述：Manage user account settings, templates, billing, and logs

## 直接子命令

- `user bill`: Manage user billing details
- `user child`: Manage child accounts
- `user info-collection`: Manage account info collection forms (`list`, `get`, `binding-list`, `submission-list`)
- `user live-calendar`: Manage account live calendar (`list`)
- `user mic-duration`: Get user mic duration
- `user mr-concurrency`: Manage MR concurrency
- `user org`: Manage organizations
- `user package-resource`: Manage account package and resource info (`get`)
- `user setting`: Manage user global settings
- `user sms-send`: Send SMS notification
- `user template`: Manage default user templates
- `user viewer-level`: Manage account viewer levels (`get`)
- `user viewlog`: Manage user watch logs

## 使用规则

- 需要输出给用户或后续处理时，优先加 `-o json` 或 `--output json`，但必须以 help 是否支持为准。
- 写入、删除、推送、启停、导入、批量处理类子命令必须先确认；命令支持 `--force` 时，只有用户明确授权才使用。
- 参数名、短参数和必填项必须从最深层 `--help` 获取，不要从本文件猜测。
- `user package-resource get` 返回多层嵌套对象，table 模式下 `Products`、`Accretionts` 两行是整段 JSON，取值时用 `-o json`。
- `user live-calendar list` 返回按天分组的嵌套列表（`dailyLiveSchedules`），需传 `--start-date`、`--end-date`（`yyyy-MM-dd`，跨度不超过 35 天），查看逐日安排时用 `-o json`。
