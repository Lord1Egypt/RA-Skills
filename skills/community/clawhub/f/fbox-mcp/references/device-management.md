# 设备管理工具详细参考

> 参数都放在 `args` 对象里，名称首字母小写，例如 `{"args":{"boxNo":"300000000001"}}`。返回字段也是首字母小写，值为 `null` 的字段不返回。

## get_user_box_stats

获取当前用户的设备统计概览。

**参数：** 无

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| boxCount | int | 设备总数 |
| onlineBoxCount | int | 在线设备数 |
| alarmBoxCount | int | 存在报警的设备数 |
| alarmCount | int | 当前报警总数 |

---

## get_user_box_list

获取用户所有设备，按分组返回。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| onlyOnline | bool? | 否 | 是否仅返回在线设备，不传或 false 时不限制，包含离线设备 |

**返回：** 设备分组列表，每组包含分组 ID（`id`）、组名（`name`）和设备列表（`boxRegs`）。

**设备字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | 设备 ID |
| boxNo | string | 设备序列号（唯一标识，后续操作的关键） |
| alias | string | 设备别名（用户自定义名称） |
| boxType | enum | 型号：Standard / Mini / Lite / Vpn / Lite_T / FLink / FL3 / Lite_New / HMI / Lite_V5 / Q0 / Desktop |
| net | enum | 上网方式：Unknown（没有上报过）/ Ethernet / SecondGen（2G）/ ThirdGen（3G）/ WIFI / FourthGen（4G）/ FiveGen（5G） |
| connState | enum | 连接状态：Online / Offline / TimedOut / Unavailable / Undetermined |
| alarmCount | int | 当前报警数量 |
| owned | bool | 是否自有设备 |
| shared | bool | 是否已分享给他人 |
| given | bool | 是否来自他人分享 |
| ownerUserName | string? | 分享者用户名 |
| allowUpgrade | bool | 是否可固件升级。目前固定返回 false，不能用来判断 |
| softwareVersions | dict? | 固件版本信息 |
| memo | string? | 备注 |

---

## get_user_box_info

获取单个设备的详细信息。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名（支持模糊匹配） |
| onlyOnline | bool? | 否 | 是否要求设备在线，不传时不限制 |

**模糊匹配机制：** 当无法精确匹配时，服务返回 `code` 300 和候选列表，`parameterName` 是 `BoxNo`。AI 应将候选项的 `label`（设备别名）展示给用户选择，然后把选中项的 `value`（设备序列号）填到 `boxNo` 重新调用。

**返回字段：** 同 get_user_box_list 中的设备字段。

---

## get_user_box_diagnostic_log

获取在线设备的详细诊断日志。调用者需要对该设备有远程操作权限，云端需支持设备诊断日志接口。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |
| logType | int | 否 | 0 为 VPN 透传（默认），1 为远程下载。不需要时不传，不能传 `null` |

同时填写 `boxNo` 和 `boxAlias` 会返回错误码 400；本工具强制仅允许在线设备（忽略 `onlyOnline`）。服务端接口既可用 `/api/v2/box/{boxId}/diagnostic/log?logType=...` 按数字 ID 调用，也可用 `/api/v2/box/diagnostic/log?boxNo=<序列号>&logType=...` 按序列号调用；两者都检查该用户对目标设备的远程操作权限。若同时提供路径 `boxId` 和查询 `boxNo`，以路径 ID 为准。MCP 工具先用用户提供的序列号或别名解析在线设备，再通过序列号读取日志。序列号路由返回 HTTP 404 时，改用同一设备的数字 ID 请求原有路由。

**调用参数示例：**

```json
{"args":{"boxNo":"FB001234","logType":0}}
```

**返回：** 成功时 `data` 为原始日志字符串，保留设备时间、级别、诊断码和消息。若 VPN 返回的唯一一行是 `ERROR code=9999 message="NO VPN LOG File"`（可能带时间戳），报告设备没有 VPN 日志文件。遇到设备候选列表时，按 `get_user_box_info` 的选择流程处理。远程下载和未知诊断码按原值展示。

---

## get_user_box_settings

获取设备系统级配置信息。

**参数：** 同 get_user_box_info

**返回：** 配置项列表（每项包含配置类型 `type` 和对应值 `value`），包含：
- IP 地址、子网掩码、网关、DNS
- 固件版本、网络类型
- 双网口信息等

---

## get_user_box_location

获取设备地理位置。

**参数：** 同 get_user_box_info

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| longitude / latitude | double? | 设备上报的经纬度 |
| address | string? | 设备上报的详细地址 |
| locationFetchType | enum | 位置来源：Box（设备自动定位）/ User（人工标注） |
| radius | int? | 设备上报位置的定位半径（米） |
| useLongitude / useLatitude | double? | 用户手动设置的经纬度 |
| useAddress | string? | 用户手动设置的地址 |

根据 `locationFetchType` 决定使用哪组坐标。

---

## get_sim_card_info

获取物联网 SIM 卡信息。一个设备可能有主卡和副卡，返回值为列表。

**参数：** 同 get_user_box_info

**返回字段（每张卡）：**

| 字段 | 类型 | 说明 |
|------|------|------|
| totalDataVolume | double | 本月可用流量（MB） |
| dataUsage | double | 本月已用流量（MB） |
| expireDate | DateTime | 套餐过期时间（UTC） |
| status | string? | 业务状态 |
| deviceStatus | string? | 联网状态 |
| carrier | string? | 运营商 |
| ratePlanName | string? | 套餐名称 |
| iccid | string? | SIM 卡 ICCID |
| imei | string? | IMEI |

---

## get_user_box_plc_list

获取 FBox 盒子连接的 PLC 控制器列表。

**参数：** 同 get_user_box_info

**返回字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | long | PLC 配置记录 ID |
| plcId | int | PLC 驱动编码 |
| plcName | string? | PLC 名称 |
| alias | string? | PLC 别名 |
| type | enum | 通讯方式：Serial（串口）/ Ethernet（以太网） |
| class | enum | 主从类型：Master / Slave / MasterSlave |
| ip | string? | PLC IP（以太网时） |
| port | int | 端口号 |

---

## open_vnc

打开设备的 VNC 远程监控画面。**只能在 FBox 手机 App 里使用。**

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| boxNo | string? | 二选一 | 设备序列号 |
| boxAlias | string? | 二选一 | 设备别名 |

只能打开在线设备（忽略 `onlyOnline`），离线设备返回 `code` 400。

**返回：** 成功时 `data` 为 true，画面在手机 App 里打开。其他客户端（Claude Code、OpenClaw、Claude Desktop、Cursor 等）调用时返回 `code` 400 "客户端不支持"，这时告诉用户到手机 App 里打开，不要重试。
