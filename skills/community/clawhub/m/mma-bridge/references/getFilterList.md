# getFilterList API

## 描述

获取当前实例可用的筛选条件（收藏 / 日期 / 结果类型 / 流星雨）与排序选项。返回的 `order.value[].command` 就是 `getDataList` 的 `orderBy` 参数，`order.value[].sort` 是该排序方式的默认方向。

## 命令

```bash
mma post --method getFilterList
```

无请求参数，`--data-file` 可以省略（省略等价于 `{}`）。

## 请求参数

无。

## 响应格式

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "isCollect": {
      "value": [0, 1],
      "description": "可以筛选是否是收藏（星标）的结果。单选。",
      "filterMode": "single",
      "canEmpty": true
    },
    "date": {
      "value": [
        {
          "timeShow": "2025-12-09",
          "time": 1733721600000,
          "targetCount": 42,
          "lastTime": "4小时30分钟"
        }
      ],
      "description": "可以筛选的日期列表。单选。",
      "filterMode": "single",
      "canEmpty": true
    },
    "type": {
      "value": [
        {
          "label": "流星",
          "labelen": "meteor",
          "count": 30,
          "command": "0",
          "settingKey": "showMeteor"
        },
        {
          "label": "飞机/卫星/火箭",
          "labelen": "plane/satellite/rocket",
          "count": 8,
          "command": "1",
          "settingKey": "showPlane"
        }
      ],
      "description": "可以筛选的结果类型列表。多选。",
      "filterMode": "multiple",
      "canEmpty": true
    },
    "meteorShower": {
      "value": [
        {
          "designation": "Geminids",
          "designationCN": "双子座流星雨",
          "count": 15,
          "IAUNo": "4"
        }
      ],
      "description": "结果所归属的流星雨，或者说某颗流星的辐射点来自特定的流星雨。可多选。",
      "filterMode": "multiple",
      "canEmpty": true
    },
    "order": {
      "value": [
        {
          "command": 0,
          "label": "按所在时间",
          "labelen": "by Time",
          "title": "",
          "titleen": "",
          "sort": "ASC"
        },
        {
          "command": 1,
          "label": "按置信度",
          "labelen": "by Confidence",
          "title": "",
          "titleen": "",
          "sort": "DESC"
        },
        {
          "command": 2,
          "label": "按流星长度",
          "labelen": "by Screen Length",
          "title": "根据屏幕像素坐标计算",
          "titleen": "Calculated based on screen pixel coordinates",
          "sort": "DESC"
        },
        {
          "command": 3,
          "label": "按流星数量",
          "labelen": "by Meteor Count",
          "title": "",
          "titleen": "",
          "sort": "DESC"
        },
        {
          "command": 4,
          "label": "按持续时间",
          "labelen": "by Duration",
          "title": "",
          "titleen": "",
          "sort": "DESC"
        },
        {
          "command": 5,
          "label": "按亮度",
          "labelen": "by Brightness",
          "title": "目标相对背景的亮度",
          "titleen": "Target brightness relative to background",
          "sort": "DESC"
        },
        {
          "command": 6,
          "label": "按观赏性",
          "labelen": "by Aesthetic",
          "title": "综合亮度和长度的指标",
          "titleen": "Indicators combining brightness and length",
          "sort": "DESC"
        },
        {
          "command": 7,
          "label": "按检出顺序",
          "labelen": "by Detection Order",
          "title": "按写入数据库的时间排序（从早到晚）",
          "titleen": "Sort by DB insertion time (earliest first)",
          "sort": "ASC"
        }
      ],
      "description": "结果排序方式。单选。",
      "canEmpty": true
    },
    "summary": "这个接口返回了可用的筛选条件，以及可用的排序条件，具体请查看每个字段的介绍。",
    "msg": "查询成功",
    "suggested_actions": ["getDataList"]
  }
}
```

## 响应字段说明

- `success` (布尔值): 表示请求是否成功
- `message` (字符串): 状态消息
- `data` (对象): 包含实际信息
  - `isCollect` (对象): 收藏筛选选项
    - `value` (数组): 可选值，固定为 `[0, 1]`
    - `description` (字符串): 选项说明
    - `filterMode` (字符串): `"single"` 单选
    - `canEmpty` (布尔值): 是否允许为空
  - `date` (对象): 日期筛选选项
    - `value` (数组): 可选日期列表（视频分析模式或尚未产生日期分组时可能为空数组）
      - `timeShow` (字符串): 显示的日期，格式 `yyyy-MM-dd`，作为 `getDataList.date` 传入
      - `time` (整数): 该日期分组对应的查询值（`actionGroupID`），不是该日 00:00:00 的时间戳
      - `targetCount` (整数): 当天的结果数量
      - `lastTime` (字符串): 当天启动检测的持续时长，如 `"4小时30分钟"`
    - `description` / `filterMode` / `canEmpty` 同上
  - `type` (对象): 结果类型筛选选项
    - `value` (数组): 可选类型列表。**示例只列 2 项**；实际普通模式 3 项（command `"0"`–`"2"`）、开启 debug 模式 7 项（`"0"`–`"6"`）、mode=4 时 4 项（`"0"`–`"3"`）
      - `label` (字符串): 类型中文名称
      - `labelen` (字符串): 类型英文名称
      - `count` (整数): 该类型下的结果数量
      - `command` (**字符串**): 用于查询的具体值，`"0"` 流星 / `"1"` 飞机/卫星/火箭 / `"2"` 红色精灵 / `"3"` 闪电 / `"4"` 丢弃的结果 / `"5"` 虫子 / `"6"` 其他。★ 传给 `getDataList.type` 前**必须转成数字**（如 `Number(command)`），`getDataList.type` 只接受整数数组
      - `settingKey` (字符串): 该类型对应的界面开关配置项
    - `description` / `filterMode`（`"multiple"` 多选）/ `canEmpty` 同上
  - `meteorShower` (对象): 流星雨筛选选项
    - `value` (数组): 可选流星雨列表
      - `designation` (字符串): 流星雨英文名
      - `designationCN` (字符串): 流星雨中文名
      - `count` (整数): 该流星雨下的结果数量
      - `IAUNo` (字符串): 国际流星组织编号，作为 `getDataList.meteorShower` 数组元素传入
    - `description` / `filterMode`（`"multiple"`）/ `canEmpty` 同上
  - `order` (对象): 排序选项
    - `value` (数组): 可选排序方式列表
      - `command` (整数): **0–7**，作为 `getDataList.orderBy` 传入（7 = 按检出顺序，即写入数据库时间从早到晚）
      - `label` (字符串): 排序方式中文名称
      - `labelen` (字符串): 排序方式英文名称
      - `title` / `titleen` (字符串): 补充说明，可能为空字符串
      - `sort` (字符串): 该排序方式的默认方向，`"ASC"` 或 `"DESC"`
    - `description` (字符串): 排序描述
    - `canEmpty` (布尔值): 是否允许为空
  - `summary` (字符串): 接口摘要
  - `msg` (字符串): 状态消息，"查询成功"
  - `suggested_actions` (数组): 建议的后续操作，`["getDataList"]`

## 错误码

| code | 触发条件 |
|---|---|
| `INTERNAL_ERROR` | 未预期异常（如刷新筛选统计失败） |

## 注意事项

1. 本接口无参数；`--data-file` 可省略
2. **mode=4（图片序列分析）时 `order.value` 不包含 4–6**（持续时间 / 亮度 / 观赏性），只有 0–3 与 7
3. 将 `order.value[].command` 原样作为 `getDataList.orderBy`（`order.command` 是**整数** 0–7），`sort` 可沿用该排序默认方向，也可显式传 `ASC`/`DESC`
4. ★ `type.value[].command` 是**字符串**（`"0"`–`"6"`），传给 `getDataList.type` 前必须用 `Number()` 转成数字；`getDataList.type` 只接受 0–6 的整数数组，直接照抄字符串会返回 `INVALID_PARAMS`
5. `type` / `meteorShower` / `isCollect` / `date` 都是可选的筛选条件，不传表示不筛选
