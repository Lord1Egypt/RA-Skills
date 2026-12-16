# deleteGroup API

## 描述

删除单条或多条流星检测数据。支持 `id`（单条）与 `ids`（批量）两种方式，二者互斥。删除操作不可逆。

## 命令

```bash
mma post --method deleteGroup --data-file <filePath>
```

## 请求参数

### 单条删除

```json
{
  "id": "12345"
}
```

### 批量删除

```json
{
  "ids": ["12345", "12346", "12347"]
}
```

## 参数说明

- `id` (字符串, 可选): 数据的唯一标识符，通过 `getDataList` 获取。用于单条删除。
- `ids` (数组, 可选): 数据的唯一标识符数组，用于批量删除。数组中的每个元素必须是字符串。
- `id` 和 `ids` 参数互斥，不能同时使用，必须提供其中之一。
- 出现未知参数会返回 `INVALID_PARAMS`。

## 示例

```bash
# 删除单条数据
echo '{"id": "12345"}' > data.json
mma post --method deleteGroup --data-file data.json

# 批量删除多条数据
echo '{"ids": ["12345", "12346", "12347"]}' > data.json
mma post --method deleteGroup --data-file data.json

# 指定端口删除数据
echo '{"id": "12345"}' > data.json
mma post --method deleteGroup --port 9000 --data-file data.json
```

## 响应格式

### 单条删除成功

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "12345",
    "msg": "删除成功",
    "summary": "",
    "suggested_actions": []
  }
}
```

### 单条删除：id 不存在

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "id 不存在：12345",
  "data": null
}
```

### 批量删除成功

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "ids": ["12345", "12346", "12347"],
    "deletedCount": 3,
    "failedCount": 0,
    "msg": "批量删除完成，成功删除3项，失败0项",
    "summary": "",
    "suggested_actions": []
  }
}
```

### 批量删除（部分失败）

批量删除时即使部分 id 不存在或删除失败，也会继续处理其他项；整体仍是 `success:true`，失败项记入 `errors`：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "ids": ["12345", "12346", "12347"],
    "deletedCount": 2,
    "failedCount": 1,
    "msg": "批量删除完成，成功删除2项，失败1项",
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

单条删除：

- `id` (字符串): 被删除的数据 ID
- `msg` (字符串): 状态消息，"删除成功"
- `summary` / `suggested_actions`: 固定为空字符串 / 空数组

批量删除：

- `ids` (数组): 请求删除的数据 ID 数组
- `deletedCount` (整数): 成功删除的数量
- `failedCount` (整数): 删除失败的数量
- `msg` (字符串): 批量删除结果摘要
- `summary` / `suggested_actions`: 固定为空字符串 / 空数组
- `errors` (数组, 可选): 仅在有失败项时存在
  - `id` (字符串): 失败的数据 ID
  - `error` (字符串): 失败原因（`id` 不存在时为 `"id 不存在"`）

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | `id`/`ids` 同时提供或都未提供；`id` 不是字符串；`ids` 不是数组/为空/含非字符串元素；包含未知参数 |
| `NOT_FOUND` | **单条**删除时 `id` 不存在 |
| `NO_DATA` | 软件停留在首页（mode=0），没有可查询的数据 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. `id` 或 `ids` 必须通过 `getDataList` 接口获取
2. **单条**删除时 `id` 不存在会返回 `success:false` + `code:"NOT_FOUND"`；**批量**删除时不存在的 id 只记入 `errors`，其余项照常删除
3. 如果软件处于首页（mode=0），返回 `success:false` + `code:"NO_DATA"`
4. 删除操作不可逆，请谨慎操作
