# 监控点工具详细参考

> 参数都放在 `args` 对象里，名称首字母小写，例如 `{"args":{"boxNo":"300000000001","groupName":"默认组","name":"温度"}}`。返回字段也是首字母小写，值为 `null` 的字段不返回。

## 数据层级

```
用户 → 设备(boxNo) → 监控点分组(groupName) → 监控点(name) → 值(value)
```

操作监控点需逐级定位，名称写错或不完整时，每一级都会返回 `code` 300 和候选。分组和监控点的候选只有 `label`，没有 `value`，选中后把 `label` 填到对应参数。没传名称或没有相近名称时，候选最多只有前 5 个，要看全部用 `get_user_box_dmon_group_list` 和 `get_user_box_dmon_list`。

---

## get_user_box_dmon_group_list

获取设备下所有监控点分组。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | 分组 ID |
| name | string | 分组名称 |
| count | int | 该分组下监控点数量 |

---

## get_user_box_dmon_list

获取指定分组下的所有监控点。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| groupName | string? | 是 | 分组名称，要完全一致，否则返回候选 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**返回字段（每个监控点）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | 监控点 ID |
| name | string | 监控点名称 |
| grpId | long | 所属分组 ID |
| grpName | string | 所属分组名称 |
| dataType | enum | 数据类型：Bit / UInt16 / Int16 / Bcd16 / Hex16 / Binary16 / UInt32 / Int32 / Bcd32 / Hex32 / Binary32 / Single / UInt64 / Int64 / Bcd64 / Hex64 / Binary64 / Double / String |
| unit | string? | 单位（℃、V、A、rpm 等） |
| privilege | enum | 读写权限：Read / Write / ReadWrite |
| intDigits | int | 整数位数 |
| fracDigits | int | 小数位数 |
| deadValue | float | 死区值 |
| memo | string? | 备注 |
| devAlias | string? | PLC 设备别名 |
| station | int | PLC 站号 |
| regName | string? | 寄存器名称 |
| addr | int | 地址 |
| subAddr | int | 子地址 |
| addrDesc | string? | 地址描述 |
| executeOnEdge | bool | 是否开启边缘运算 |

---

## get_user_box_dmon_info

获取单个监控点的详细配置信息。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| groupName | string? | 是 | 分组名称 |
| name | string? | 是 | 监控点名称，要完全一致，否则返回候选 |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**返回：** 同 get_user_box_dmon_list 中的监控点字段。

---

## get_user_box_dmon_value

读取监控点的当前实时值。

**参数：** 同 get_user_box_dmon_info

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | 监控点 ID |
| name | string? | 监控点名称 |
| dataType | enum | 数据类型 |
| value | object? | 当前值（Bit 返回数字 0 或 1，数值→number，String→string） |
| status | enum | 状态：Normal / NoValue / Timeout / Error / SocketError / FdsError / Unfinished |
| timestamp | DateTime? | 值更新时间（UTC） |
| boxId | long | 设备 ID |
| connState | enum | 设备连接状态 |
| connStateTimestamp | DateTime? | 设备上线时间（UTC） |

**注意：** 先看 `status` 是否为 Normal，不是 Normal 时 `value` 可能无意义。还要看 `connState` 和 `timestamp`：设备离线时 `status` 也可能是 Normal，这时 `value` 是离线前的旧值，展示时要说明。

---

## write_user_box_dmon_value

向监控点写入新值。**直接影响现场设备运行状态。**

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| groupName | string? | 是 | 分组名称 |
| name | string? | 是 | 监控点名称 |
| value | string | **是** | 写入值（字符串形式，Bit 传 "true"/"false" 或 "1"/"0"，数值传数字字符串，Hex 类型传十六进制，Binary 类型传二进制）。会按监控点的小数位数和换算设置处理，见下面的"写入值怎么处理"，写之前要让用户确认数值 |
| confirmed | bool | 执行写入时必填 | 用户确认后传 true。不传或 false 时不写入，返回 `code` 403 "需要用户二次确认" |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

### 写入值怎么处理

服务端先按监控点的小数位数（`fracDigits`）和运算类型处理 `value`，再写到 PLC。数值取舍时不会报错：

| 运算类型 | 整数和 BCD 类型 | Single、Double |
|------|------|------|
| 无 | 乘以 10 的 `fracDigits` 次方，还有小数就取整。例如写 12.5：`fracDigits` 为 1 时，PLC 里是 125；为 0 时是 13 | 保留 `fracDigits` 位小数。例如写 12.5：`fracDigits` 为 0 时，PLC 里是 13 |
| 比例转换、缩放 | 按设置反算成 PLC 里的值，再取整 | 按设置反算成 PLC 里的值，再保留 `fracDigits` 位小数 |

- `executeOnEdge` 为 true 的点，服务端不做上面的处理，把数值直接发给设备
- 超出监控点允许的范围时不写入，返回 `code` 400
- 工具不返回运算类型，不能只凭 `fracDigits` 断定 PLC 里会是多少。写入前把当前值、目标值和 `fracDigits` 一起给用户确认，写入后再读一次核对

**安全要求：**
1. 监控点 `privilege` 必须包含 Write 权限
2. `confirmed` 必须显式设为 `true`
3. 只有在线设备才能写入
4. **写入前必须先读取当前值展示给用户，获得明确确认后才执行**
