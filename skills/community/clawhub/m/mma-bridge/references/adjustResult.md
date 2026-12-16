# adjustResult API

## 描述

调整单条分析结果里 **target（识别框）** 的类型与入点/出点坐标。对应 App 内的「调整结果」对话框（`ChangeTargetTypeDialog.vue`）。

- 修改 `target.class`（0–6）并同步 `target.category`；
- 可单独修改入点 `pt1` 或出点 `pt2`（也可以两个一起改）；
- 写库方式与界面完全一致：**只调用一次 `$method.update(id, { target })`，不重算 sortkey**（排序键保持原值，列表/星图刷新后才体现变化）；
- 若 App 已做夜空标定（`starMap` 可用），会尽力刷新 `pt1_coordinates` / `pt2_coordinates` / `meteorShower`；**刷新失败不影响成功回包**。

> **时间调整只在界面提供（2026-11-23 起）**：App 的「调整结果」弹窗还能在当前视频 / 缓存内调整该 target 的入点 / 出点时间（确定后同步结果行时间、`fix_duration` 并重新生成轨迹图）。本 API 仍然只改类型与坐标，不接受时间字段；需要改时间请走界面。

## 命令

```bash
mma post --method adjustResult --data-file <filePath>
```

## 请求参数

```json
{
  "id": "abc123",
  "targets": [
    { "targetId": "t_9f31", "type": 0 },
    { "targetId": "t_9f32", "pt1": [100, 200], "pt2": [180, 260] },
    { "index": 2, "type": 1, "pt1": [10, 20], "pt2": [30, 40] }
  ]
}
```

| 参数名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| id | 字符串 | **是** | result id（来自 `getDataList` / `getDataDetail`） |
| targets | 数组 | **是** | 要修改的 target 列表，**1–50** 个 |

`targets[]` 元素：

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| targetId | 字符串 | 二选一（优先） | 匹配结果行 `data.target[].id`；与 `index` 同时给时 **targetId 优先** |
| index | 整数 ≥0 | 二选一 | target 的 0 基下标 |
| type | 整数 0–6 | 否 | 0 流星 / 1 飞机·卫星·火箭 / 2 精灵·喷流 / 3 闪电 / 4 丢弃 / 5 虫子 / 6 其他；写入 `class` 并同步 `category` |
| pt1 | `[number, number]` | 否 | 入点坐标；有限、≥0，且 ≤ 结果画幅（`video_size` 优先，否则 `width`/`height`） |
| pt2 | `[number, number]` | 否 | 出点坐标；规则同 `pt1` |

- 每个元素 **至少**要提供 `type` / `pt1` / `pt2` 之一；未提供的字段保持不变。
- 元素只允许上述 5 个字段；出现未知字段 → `INVALID_PARAMS`。
- `uuid` 由服务端注入，不要传。

## 示例

```bash
# 把 target t_9f31 改成「飞机/卫星/火箭」并调整起止点
echo '{"id":"abc123","targets":[{"targetId":"t_9f31","type":1,"pt1":[100,200],"pt2":[180,260]}]}' > data.json
mma post --method adjustResult --data-file data.json

# 按 index 修改（0 基）
echo '{"id":"abc123","targets":[{"index":0,"pt2":[300,400]}]}' > data.json
mma post --method adjustResult --data-file data.json
```

## 响应格式

成功（`data.target` 为**合成值**：本次修改后的 target 字段 + 回读到的星图坐标字段；已**尽力**刷新星图坐标，未标定/刷新失败时不保证含 `pt1_coordinates`/`pt2_coordinates`/`meteorShower`，也**不代表**库内快照一定已是该值）：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "abc123",
    "updated": ["t_9f31", "t_9f32", 2],
    "target": [
      {
        "id": "t_9f31",
        "class": 1,
        "category": "PLANE/SATELLITE",
        "pt1": [100, 200],
        "pt2": [180, 260],
        "score": "1.00",
        "pt1_coordinates": { "ra": 5.59, "dec": 22.01 },
        "pt2_coordinates": { "ra": 5.62, "dec": 22.04 },
        "meteorShower": []
      }
    ],
    "msg": "数据更新成功",
    "summary": "已更新 1 个目标（不重算排序，列表/星图刷新后生效）",
    "suggested_actions": ["getDataDetail"]
  }
}
```

result 不存在：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "id 不存在：abc123",
  "data": null
}
```

target 不存在：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "targetId 不存在：t_9f99（id：abc123）",
  "data": null
}
```

参数非法（例如坐标超出画幅）：

```json
{
  "success": false,
  "code": "INVALID_PARAMS",
  "message": "参数格式错误：pt1 超出画幅范围（1920×1080）",
  "data": null
}
```

首页无数据：

```json
{
  "success": false,
  "code": "NO_DATA",
  "message": "当前软件只停留在首页（mode=0），没有数据可供查询",
  "data": null
}
```

## 响应字段说明

- `id` (字符串): 被修改的 result id
- `updated` (数组): 实际更新的目标标识，元素为 `targetId`（字符串）或 `index`（整数）
- `target` (数组): 更新后的完整 target 数组
- `msg` (字符串): "数据更新成功"
- `summary` (字符串): 说明本次更新数量，并提示不重算 sortkey
- `suggested_actions` (数组): `["getDataDetail"]`

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `id`/`targets`；`targets` 非 1–50 数组；元素未知字段；缺 `targetId`/`index`；`targetId`/`index` 类型错；没有任何可改字段；`type` 非 0–6 整数；`pt1`/`pt2` 非 `[x,y]` / 非有限 / 负数 / 超出画幅 |
| `NOT_FOUND` | result id 不存在；`targetId` 或 `index` 对应的 target 不存在 |
| `NO_DATA` | App 停留在首页（mode=0） |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. **不重算 sortkey**：与界面「调整结果」对话框一致；排序键保持原值，列表重新读取/刷新后才按旧排序键体现位置变化。
2. 星图坐标是**尽力刷新**：App 已标定才会尝试；刷新失败只记日志，不影响本接口成功回包。成功回包的 `data.target` 是**合成值**（本次修改字段 + 回读到的坐标字段），**不是**纯库内快照：未标定/刷新失败时坐标字段可能缺失，且回包成功不代表库内已立即表现为该值（写库只依赖一次 `update`）。
3. `targetId` 优先于 `index`；两者都给时按 `targetId` 定位，成功回包的 `updated` 也记录 `targetId`。
4. 画幅判定：`video_size`（`[width, height]`）优先，其次结果行的 `width`/`height`；若两处都没有有效画幅则不校验坐标上限（仍要求 ≥0）。
5. 一次请求内所有 target 先全部校验通过才写库；任一失败则整次不写。
6. 界面 UI 的「数据更新成功」提示由 App 自己弹；通过本 API 调用不会额外弹 toast。
