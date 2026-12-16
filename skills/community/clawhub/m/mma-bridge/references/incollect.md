# incollect API

## 描述

取消收藏（取消星标）单条或多条流星检测数据。支持 `id`（单条）与 `ids`（批量）两种方式，二者互斥。

## 命令

```bash
mma post --method incollect --data-file <filePath>
```

## 请求参数

### 单条取消收藏

```json
{
  "id": "12345"
}
```

### 批量取消收藏

```json
{
  "ids": ["12345", "12346", "12347"]
}
```

## 参数说明

- `id` (字符串, 可选): 数据的唯一标识符，通过 `getDataList` 获取。用于单条取消收藏。
- `ids` (数组, 可选): 数据的唯一标识符数组，用于批量取消收藏。数组中的每个元素必须是字符串。
- `id` 和 `ids` 参数互斥，不能同时使用，必须提供其中之一。
- 出现未知参数会返回 `INVALID_PARAMS`。

## 示例

```bash
# 取消收藏单条数据
echo '{"id": "12345"}' > data.json
mma post --method incollect --data-file data.json

# 批量取消收藏多条数据
echo '{"ids": ["12345", "12346", "12347"]}' > data.json
mma post --method incollect --data-file data.json

# 指定端口取消收藏数据
echo '{"id": "12345"}' > data.json
mma post --method incollect --port 9000 --data-file data.json
```

## 响应格式

### 单条取消收藏成功

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "12345",
    "msg": "取消收藏成功",
    "summary": "",
    "suggested_actions": []
  }
}
```

> 注意：**单条取消收藏不校验 `id` 是否存在**。`id` 不存在时数据库更新 0 行，接口仍返回 `success:true`。

### 批量取消收藏成功

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "ids": ["12345", "12346", "12347"],
    "uncollectedCount": 3,
    "failedCount": 0,
    "msg": "批量取消收藏完成，成功取消收藏3项，失败0项",
    "summary": "",
    "suggested_actions": []
  }
}
```

### 批量取消收藏（部分失败）

批量取消收藏时会先检查每个 id 对应的数据是否存在；不存在的 id 记入 `errors`，其余项照常处理：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "ids": ["12345", "12346", "12347"],
    "uncollectedCount": 2,
    "failedCount": 1,
    "msg": "批量取消收藏完成，成功取消收藏2项，失败1项",
    "summary": "",
    "suggested_actions": [],
    "errors": [
      {
        "id": "12347",
        "error": "id 不存在"
      }
    ]
  }
}
```

## 响应字段说明

单条取消收藏：

- `id` (字符串): 被取消收藏的数据 ID
- `msg` (字符串): 状态消息，"取消收藏成功"
- `summary` / `suggested_actions`: 固定为空字符串 / 空数组

批量取消收藏：

- `ids` (数组): 请求取消收藏的数据 ID 数组
- `uncollectedCount` (整数): 成功取消收藏的数量
- `failedCount` (整数): 失败的数量
- `msg` (字符串): 批量处理结果摘要
- `summary` / `suggested_actions`: 固定为空字符串 / 空数组
- `errors` (数组, 可选): 仅在有失败项时存在
  - `id` (字符串): 失败的数据 ID
  - `error` (字符串): 失败原因（`id` 不存在时为 `"id 不存在"`）

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | `id`/`ids` 同时提供或都未提供；`id` 不是字符串；`ids` 不是数组/为空/含非字符串元素；包含未知参数 |
| `NO_DATA` | 软件停留在首页（mode=0），没有可查询的数据 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. `id` 或 `ids` 必须通过 `getDataList` 接口获取
2. **单条**取消收藏不校验 id 是否存在（见上方说明）；**批量**取消收藏时存在的 id 正常处理，不存在的记入 `errors`
3. 如果软件处于首页（mode=0），返回 `success:false` + `code:"NO_DATA"`
4. 未收藏的数据再次调用取消收藏接口不会产生错误
