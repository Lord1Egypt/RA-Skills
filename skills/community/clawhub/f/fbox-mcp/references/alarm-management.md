# 报警管理工具详细参考

> 参数都放在 `args` 对象里，名称首字母小写，例如 `{"args":{"boxNo":"300000000001","limit":50}}`。返回字段也是首字母小写，值为 `null` 的字段不返回。

## 报警生命周期

```
正常运行 → [条件触发] → Triggered(报警中)
                         ├→ [用户确认] → Confirmed(已确认)
                         └→ [条件恢复] → Recovered(已恢复)
```

| 状态 | 含义 |
|------|------|
| Triggered | 报警已触发，等待处理 |
| Confirmed | 已被操作员确认知晓 |
| Recovered | 触发条件已恢复正常 |

---

## get_alarm_define_list

获取设备上配置的报警规则（仅返回已启用的）。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |
| skipCount | int | 否 | 跳过的条数，默认 0 |
| maxResultCount | int | 否 | 最多返回的条数，默认 1000。超过时用 `skipCount` 翻页 |

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | 报警定义 ID |
| code | int | 报警编码 |
| name | string? | 报警名称 |
| alarmMsg | string? | 报警内容模板 |
| memo | string? | 备注 |
| condition1 / condition2 | enum | 触发条件：Eq(==) / Neq(!=) / Gt(>) / Gte(>=) / Lt(<) / Lte(<=) |
| operand1 / operand2 | double | 比较值 |
| condMethod | enum | 组合方式：None / And / Or |
| disabled | bool | 是否禁用。只返回已启用的，所以都是 false |

---

## get_current_alarm_list

获取设备当前正在触发的报警，包括已确认但还没恢复的。已恢复的不返回，要查用 `get_alarm_history_list`。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | 报警实例 ID |
| code | int | 报警编码 |
| name | string? | 报警名称 |
| alarmMsg | string? | 报警内容 |
| alarmState | enum | Triggered / Confirmed |
| lastTriggeredTime | DateTime? | 最后触发时间（UTC） |
| lastRecoveredTime | DateTime? | 最后恢复时间（UTC） |
| valueOnLastEvent | object? | 最后触发/恢复时的值 |
| dataType | enum | 值的数据类型 |
| memo | string? | 备注 |

---

## confirm_current_alarm

确认指定报警，表示操作员已知晓。确认不会消除报警，只是标记状态。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| alarmName | string? | 是 | 报警名称（需精确匹配 get_current_alarm_list 返回的 `name`） |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**操作流程：** 先调用 `get_current_alarm_list` 获取报警列表展示给用户 → 用户指定要确认的报警 → 使用报警的 `name` 字段调用本工具。

---

## get_alarm_history_list

查询报警历史记录。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| alarmName | string? | 否 | 报警名称过滤（支持模糊包含匹配），不填查询全部 |
| beginTime | DateTime? | 否 | 开始时间（UTC），默认 7 天前 |
| endTime | DateTime? | 否 | 结束时间（UTC），默认当前时间 |
| limit | ushort? | 否 | 最多返回的条数，默认 20，最大 100。数据更多时，返回时间段里最新的几条（按时间从早到晚） |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| t | long | 时间戳（UTC 毫秒） |
| i | long | 报警定义 ID |
| a | enum | Trigger（触发）/ Confirm（确认）/ Recover（恢复） |
| n | string? | 报警编码 |
| rn | string? | 报警名称 |
| m | string? | 报警内容 |
| v | object? | 报警值 |

时间参数为 UTC，先调用 `utc_now` 获取服务器时间来计算范围。结果以表格形式展示，时间转北京时间。
