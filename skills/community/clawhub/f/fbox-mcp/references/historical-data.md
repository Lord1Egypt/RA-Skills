# 历史数据工具详细参考

> 参数都放在 `args` 对象里，名称首字母小写，例如 `{"args":{"boxNo":"300000000001","itemName":"温度记录","granularity":"Hourly"}}`。返回字段也是首字母小写，值为 `null` 的字段不返回。

## 数据层级

```
设备(boxNo) → 历史数据条目(itemName) → 数据通道(channelName) → 时间序列(t + c)
```

## 采样类型

| 类型 | 说明 |
|------|------|
| Cycle | 按固定时间间隔周期采集 |
| Trigger | 满足特定条件时触发采集 |

---

## get_history_data_define_list

获取设备上配置的历史数据采集条目。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**返回字段（每个条目）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| uid | long | 条目 ID |
| name | string? | 条目名称（后续查询用） |
| period | int | 采样周期（秒） |
| sampleType | enum | Cycle / Trigger |
| channels | list | 数据通道列表 |
| controlDeviceChanged | bool | 控制地址所属的 PLC 设备是否有变更 |
| conditionDeviceChanged | bool | 条件地址所属的 PLC 设备是否有变更 |

**通道字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| uid | long | 通道 ID |
| name | string? | 通道名称 |
| unit | string? | 单位 |
| dataType | enum | 数据类型 |
| devAlias | string? | PLC 设备别名 |
| regName | string? | 寄存器名称 |
| addr | int | 地址 |

---

## get_history_data_list

查询历史数据记录。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| itemName | string? | 是 | 条目名称，要完全一致，否则返回候选 |
| channelName | string? | 否 | 通道名称，不填查询全部通道。填了要完全一致，否则返回候选 |
| granularity | enum | 否 | 数据粒度，默认 Raw |
| beginTime | DateTime? | 否 | 开始时间（UTC），默认 5 天前 |
| endTime | DateTime? | 否 | 结束时间（UTC），默认当前时间 |
| limit | ushort? | 否 | 最多返回的条数，默认 20，最大 100。数据更多时，返回时间段里最新的几条 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

条目和通道的候选只有 `label`，没有 `value`，选中后把 `label` 填到 `itemName` 或 `channelName`。没传条目名称，或条目、通道没有相近名称时，候选最多只有前 5 个，要看全部用 `get_history_data_define_list`。

### 数据粒度（granularity）

| 值 | 说明 | 场景 |
|----|------|------|
| Raw | 原始采样数据（默认） | 查看每条精确记录 |
| Minutely | 按分钟聚合 | 短期趋势 |
| Hourly | 按小时聚合 | 中期趋势 |
| Daily | 按 UTC 的天聚合，也就是北京时间 8:00 到次日 8:00 | 长期趋势 |

非 Raw 粒度使用 First 聚合函数（取每个时间段第一条数据）。

用户按北京时间的自然日看数据时，不要用 Daily，改用 Hourly 再按北京时间分到每一天。每次最多 100 条，时间长要分段查。

**返回结构：**

| 字段 | 类型 | 说明 |
|------|------|------|
| channelNames | string[] | 通道名称列表（表头） |
| rows | list | 数据行列表，按时间从早到晚 |

**行字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| t | long | UTC 毫秒时间戳 |
| c | object[] | 值列表，按索引对应 `channelNames` |

**展示建议：** 以表格呈现，第一列为时间（转北京时间），后续列为各通道值。大时间范围用 `granularity` 降采样获取趋势概览。要看更早的数据，把 `endTime` 往前移。
