# addResult API

## 描述

手动添加一条分析结果。对应 App 内的「添加结果」对话框（统一结果编辑器 `ChangeTargetTypeDialog.vue` 的 create 模式），按当前 App 的 `mode` 分两个分支：

- **视频模式（mode=1）**：给定时间范围 + 识别框 → 组装与对话框完全相同的 `Meteor:` 数据，**直接走 `handleStdMsg` 管线**（截帧 `captureImage` / 生成输出名 / actionGroup / sortkey / 用户过滤规则全部复用），返回新插入行 id；
- **图片模式（mode=4）**：给定图片 id + 识别框 → 调 `addPhotoResultManually` 插入；该图片**已有结果时会先删旧再插入**（`replaced:true`，与对话框编辑语义一致，旧结果不进回收站）。

其他 mode → `MODE_NOT_ALLOWED`。

## 命令

```bash
mma post --method addResult --data-file <filePath>
```

## 请求参数（视频模式，mode=1）

```json
{
  "startTime": 12345,
  "endTime": 15000,
  "targets": [
    { "type": 0, "pt1": [100, 200], "pt2": [180, 260] }
  ]
}
```

## 请求参数（图片模式，mode=4）

```json
{
  "imageId": "img-uuid",
  "targets": [
    { "type": 0, "pt1": [100, 200], "pt2": [180, 260] }
  ]
}
```

| 参数名 | 类型 | 视频模式 | 图片模式 | 说明 |
|--------|------|----------|----------|------|
| startTime | 整数毫秒（≥0）或 `HH:MM:SS.mmm` | **必需** | **不允许** | 结果开始时间 |
| endTime | 整数毫秒（≥0）或 `HH:MM:SS.mmm` | **必需** | **不允许** | 结果结束时间；要求 `startTime ≤ endTime` |
| imageId | 字符串 | **不允许** | **必需** | 图片列表（`getCurrentInfo.imageList`）中的 id |
| targets | 数组 1–50 | **必需** | **必需** | 要添加的识别框列表 |

`targets[]` 元素（两种模式相同）：

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| type | 整数 0–6 | **是** | 0 流星 / 1 飞机·卫星·火箭 / 2 精灵·喷流 / 3 闪电 / 4 丢弃 / 5 虫子 / 6 其他 |
| pt1 | `[number, number]` | **是** | 入点坐标；有限、≥0，且 ≤ 画幅 |
| pt2 | `[number, number]` | **是** | 出点坐标；规则同 `pt1` |

- `uuid` 由服务端注入，不要传；出现未知字段 / 另一模式的字段 → `INVALID_PARAMS`。
- **画幅来源**：视频模式取 `getCurrentInfo` 的 `videoMetaData.width/height`；图片模式取图片实际尺寸（`$method.getImageSize`）。
- **视频时长容差**：若已知 `videoMetaData.duration`，要求 `endTime ≤ duration × 1000 + 1000`（允许 1 秒容差，避免浮点/最后一帧误差）。
- 视频模式必须先加载视频（`path` 与 `videoMetaData.width/height` 有效），否则 `MODE_NOT_ALLOWED`。

## 示例

```bash
# 视频模式：在 12.345s–15.000s 之间添加 1 个流星框
echo '{"startTime":"00:00:12.345","endTime":"00:00:15.000","targets":[{"type":0,"pt1":[100,200],"pt2":[180,260]}]}' > data.json
mma post --method addResult --data-file data.json

# 图片模式：给图片 img-uuid 添加 1 个框
echo '{"imageId":"img-uuid","targets":[{"type":0,"pt1":[100,200],"pt2":[180,260]}]}' > data.json
mma post --method addResult --data-file data.json
```

## 响应格式

### 视频模式成功

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "1769618931207054146177863687894316",
    "mode": 1,
    "inserted": true,
    "target": [
      {
        "pt1": [100, 200],
        "pt2": [180, 260],
        "score": "1.00",
        "class": 0,
        "id": "target-uuid",
        "category": "METEOR",
        "relative_brightness": 1,
        "aesthetic_score": 1,
        "duration": 2.655,
        "fix_duration": 2.655
      }
    ],
    "start_time": "00:00:12.345",
    "end_time": "00:00:15.000",
    "msg": "数据添加成功",
    "summary": "已按视频模式手动添加 1 条结果（与界面「添加结果」对话框走同一 handleStdMsg 管线）",
    "suggested_actions": ["getDataDetail"]
  }
}
```

### 视频模式：被自动过滤器留存（用户规则命中，已入库）

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "1769618931207054146177863687894316",
    "mode": 1,
    "inserted": true,
    "filtered": true,
    "filterState": 1,
    "reason": "FILTERED_BY_SETTINGS",
    "msg": "结果未进入结果栏：被自动过滤器留存",
    "summary": "结果命中了用户自定义自动过滤器，已写入「被过滤的结果」分类；它不会出现在正常结果列表 / 导出 / 上报里，可通过 getDataList / getDataDetail 带 withFiltered: true 回看或恢复",
    "suggested_actions": []
  }
}
```

这条结果**确实写了一行**（`filterState: 1`），只是不在正常结果口径里。`suggested_actions` 故意为空：
直接 `getDataDetail` 会返回 `NOT_FOUND`，要回看必须带 `withFiltered: true`。

### 视频模式：分类未启用出口（不入库，无法回看）

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "mode": 1,
    "inserted": false,
    "reason": "FILTERED_BY_SETTINGS",
    "msg": "结果未插入：被分类设置过滤（分类未启用），未入库",
    "summary": "该结果的类型未启用，按分类设置被直接丢弃、不会入库，因此也无法回看或恢复",
    "suggested_actions": []
  }
}
```

### 视频模式：被自动过滤器直接删除（不入库，无法恢复）

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "mode": 1,
    "inserted": false,
    "reason": "FILTERED_BY_SETTINGS",
    "msg": "结果未插入：被自动过滤器直接删除，未入库",
    "summary": "该结果命中了设置为「直接删除」的自动过滤器，不会保存到「被过滤的结果」，也无法回看或恢复",
    "suggested_actions": []
  }
}
```

命中后行为由每条过滤器规则设置决定：`进入被过滤结果` → 上面的 `inserted:true + filtered:true`（可恢复）；
`直接删除` → 本节的 `inserted:false`（不可恢复），没有 `id`。

★ **三种 filtered / 丢弃结果必须分开处理**：`inserted:true + filtered:true` 表示行在过滤分类里（可回看/恢复）；
`inserted:false` 分两种：分类未启用、或命中了设为「直接删除」的规则 —— 都没有 `id`，不存在回看入口（区别在 `msg` / `summary`）。

### 图片模式成功

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "new-photo-result-id",
    "mode": 4,
    "inserted": true,
    "replaced": false,
    "target": [
      {
        "pt1": [100, 200],
        "pt2": [180, 260],
        "score": "1.00",
        "class": 0,
        "id": "target-uuid",
        "category": "METEOR",
        "relative_brightness": 1,
        "aesthetic_score": 1,
        "duration": 0,
        "fix_duration": 0
      }
    ],
    "msg": "数据添加成功",
    "summary": "已向该图片添加 1 条结果",
    "suggested_actions": ["getDataDetail"]
  }
}
```

图片已有结果时 `replaced` 为 `true`，`msg` 为 `"数据已更新"`。

### 失败示例

当前 mode 不支持：

```json
{
  "success": false,
  "code": "MODE_NOT_ALLOWED",
  "message": "当前状态不支持添加结果：只能在视频分析（mode=1）或图片序列（mode=4）模式下使用",
  "data": null
}
```

图片不存在：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "imageId 不存在：img-uuid",
  "data": null
}
```

参数错误（时间格式）：

```json
{
  "success": false,
  "code": "INVALID_PARAMS",
  "message": "参数格式错误：startTime 必须是整数毫秒（≥0）或 HH:MM:SS.mmm 字符串",
  "data": null
}
```

## 响应字段说明

- `id` (字符串): 新插入结果行的 id（分类未启用出口没有该字段）
- `mode` (整数): 本次分支（1 视频 / 4 图片）
- `inserted` (布尔值): 是否真的写了一行
- `filtered` (布尔值, 可选): `true` = 命中了用户自定义自动过滤器且规则设为「进入被过滤结果」，行在「被过滤的结果」分类里（`filterState:1`，默认列表/导出/上报都不包含）。与 `inserted:false`（分类未启用 / 规则设为「直接删除」，均未入库）是不同结果
- `filterState` (整数, 可选): 过滤行固定为 `1`
- `reason` (字符串, 可选): 三种 filtered / 丢弃结果均为 `"FILTERED_BY_SETTINGS"`，用 `inserted` + `filtered` + `msg` 区分
- `replaced` (布尔值, 仅图片模式): 是否替换了该图片的已有结果
- `target` (数组): 新写入的 target 列表（装饰后的完整字段）；过滤行分支不返回该字段
- `start_time` / `end_time` (字符串, 仅视频模式): 实际写入的时间字符串；过滤行分支不返回
- `msg` / `summary` / `suggested_actions`: 提示信息

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | `targets` 非 1–50 数组 / 元素缺字段或未知字段；`type` 非 0–6 整数；`pt1`/`pt2` 非法或超出画幅；`startTime`/`endTime` 格式非法 / `startTime > endTime` / 超出视频时长（+1s 容差）；视频模式出现 `imageId`；图片模式出现 `startTime`/`endTime`；图片模式缺 `imageId` |
| `MODE_NOT_ALLOWED` | 当前不是 mode=1 / 4；视频模式未加载视频 |
| `NOT_FOUND` | 图片模式 `imageId` 不在 `imageList` 中 |
| `INTERNAL_ERROR` | 未预期异常（图片读取失败、handleStdMsg 未返回插入结果等） |

## 注意事项

1. **视频模式与界面 dialog 完全同管线**：内部构造 `Meteor:` 数据后直接 `await handleStdMsg(...)`，因此 `captureImage`（截帧）、输出名、`actionGroupID`、sortkey、用户自定义过滤规则全部与界面一致。
2. **三种 filtered / 丢弃结果要分开处理**：用户规则命中且设为「进入被过滤结果」→ `success:true` + `data.inserted:true` + `data.filtered:true` + `data.filterState:1` + `data.reason:"FILTERED_BY_SETTINGS"`（行已写入「被过滤的结果」分类，可回看/恢复；默认列表/导出/上报不包含）；规则设为「直接删除」→ `success:true` + `data.inserted:false` + `data.reason:"FILTERED_BY_SETTINGS"`（未入库，无法回看/恢复）；分类未启用出口 → 同样是 `inserted:false`，靠 `msg` / `summary` 区分。
3. **图片模式是编辑语义**：该图片已有结果会先删除旧行（`addDeleteList=false`，不进回收站）再插入新行，`replaced:true`。
4. `startTime`/`endTime` 支持整数毫秒（如 `12345`）或 `HH:MM:SS.mmm`（如 `"00:00:12.345"`）；`HH:MM:SS` 不带毫秒也合法。
5. 一次请求 1–50 个 target；全部校验通过才执行插入。
6. 视频模式需要 App 当前已加载视频（mode=1）；图片模式需要 `imageList` 里存在该 `imageId`（来自 `getCurrentInfo`）。
7. 本接口不会操作「调整结果」对话框，也不会重算已有结果的 sortkey。
