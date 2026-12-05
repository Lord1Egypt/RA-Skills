# 跨互动能力

命令族：`interaction`

用途：互动监听事件、任务奖励、互动脚本、点赞、奖励消息、邀请海报、问答 webhook。

执行前必须先运行：

```bash
<CLI> interaction --help
```

help 描述：Manage cross-cutting live interaction APIs

## 直接子命令

- `interaction event`: Manage interaction listener events
- `interaction favor`: Send likes for a viewer
- `interaction invite-poster`: Manage invite poster interaction helpers
- `interaction reward`: Send a reward message
- `interaction script`: Manage pseudo-live disk video interaction scripts
- `interaction subscribe`: Manage session interaction subscriptions
- `interaction task-reward`: Manage task reward activities
- `interaction teacher-answer`: Send a teacher answer to a student question
- `interaction webhook`: Manage student question webhook

## 场次互动监听订阅

`interaction subscribe` 保存的是长期订阅：从下一次开播起，每个场次自动挂载，下课结束本场监听并回调，订阅配置本身保留。`interaction event` 则是按墙钟的开始、结束时间监听一次。

```bash
# 频道级订阅：只在这个频道开播时挂载
<CLI> interaction subscribe save --room-id <频道ID> --task-list '[{"type":"loginCount"}]' --user-done-callback https://example.com/callback --force

# 不带 --room-id 是账号级订阅：账号下任意频道开播都会挂载一份，确认提示里会说明
<CLI> interaction subscribe save --task-list '[{"type":"loginPv"}]' --user-done-callback https://example.com/callback --force

# 带 --subscribe-id 是更新已保存的订阅
<CLI> interaction subscribe save --subscribe-id <订阅ID> --room-id <频道ID> --task-list '[{"type":"loginCount"}]' --user-done-callback https://example.com/callback --force

# 查询：带 --room-id 返回该频道的频道级订阅加账号级订阅（每条带 scope），不带只返回账号级
<CLI> interaction subscribe list --room-id <频道ID> -o json
<CLI> interaction subscribe list -o json

# 查询进行中的监听：--room-id 必填，不带 --session-id 默认查当前上课场次
<CLI> interaction subscribe running --room-id <频道ID> -o json
<CLI> interaction subscribe running --room-id <频道ID> --session-id <场次ID> -o json

# 删除订阅：带 --room-id 只删频道级订阅，不带 --room-id 只删账号级订阅，两者互不影响
<CLI> interaction subscribe remove --room-id <频道ID> --subscribe-ids <订阅ID1>,<订阅ID2> --force
<CLI> interaction subscribe remove --subscribe-ids <订阅ID> --force
```

- `--user-done-callback` 必填，须为 http 或 https 地址，服务端以 form-data 向它 POST 结果。
- `--task-list` 是 JSON 数组，每项的 `type` 取：`onlineTime`、`signCount`、`likesCount`、`speakCount`、`customCount`、`loginDays`（观众达标时回调）；`loginCount`、`loginPv`、`loginList`、`taskEndTimeOnline`（本场下课、监听结束时回调）；`parent`（用嵌套的 `taskList` 组合子任务）。每种类型另有必填字段，以接口文档为准。
- 删除时 `--room-id` 决定删除范围：传入删频道级、不传删账号级；若当前正在上课会先结束本场对应监听再删除订阅配置。

## 使用规则

- 需要输出给用户或后续处理时，优先加 `-o json` 或 `--output json`，但必须以 help 是否支持为准。
- 写入、删除、推送、启停、导入、批量处理类子命令必须先确认；命令支持 `--force` 时，只有用户明确授权才使用。
- 参数名、短参数和必填项必须从最深层 `--help` 获取，不要从本文件猜测。
