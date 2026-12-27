# 导出

> 异步导出为多种格式及状态轮询

| 命令 | 功能 |
|------|------|
| `wps.export` | 统一导出在线文字文档 |
| `wps.query_export` | 统一查询异步导出结果 |

### wps.export

选择导出格式：

- `docx`：同步完成时返回下载地址，异步时返回普通导出任务（`normal_export`）
- `pdf`：创建 PDF 导出任务
- `ap`：发起 AP 导出流程
- `png` / `jpeg`：导出图片，可通过 `combine_long_pic` 合并为长图

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `format` | string | **是** | 导出格式 |
| `dpi` | number | 否 | 导出图片分辨率，如 96/150/300，仅 format=png/jpeg 生效 |
| `combine_long_pic` | boolean | 否 | 是否合并为长图，仅 format=png/jpeg 生效 |
| `with_checksums` | string | 否 | `format=docx` 时可传，校验算法列表，如 `md5,sha256` |
| `cid` | string | 否 | `format=docx` 时可传，分享链接 ID |
| `from_page` | number | 否 | PDF、PNG、JPEG 可传，起始页码 |
| `to_page` | number | 否 | PDF、PNG、JPEG 可传，结束页码 |
| `client_id` | string | 否 | 导出时可选的客户端标识 |
| `password` | string | 否 | PDF、PNG、JPEG 可传，源文档密码 |
| `store_type` | string | 否 | PDF、PNG、JPEG 可传，如 `ks3`、`cloud` |
| `multipage` | number | 否 | `format=pdf` 时可传 |
| `opt_frame` | boolean | 否 | `format=pdf` 时可传 |
| `export_open_password` | string | 否 | `format=pdf` 时可传，导出 PDF 打开密码 |
| `export_modify_password` | string | 否 | `format=pdf` 时可传，导出 PDF 修改密码 |
| `name` | string | 否 | 仅用于 AP，不含后缀。省略时命名为「导出文档」 |

**调用示例**

```bash
#`format=docx` 导出 DOCX
kdocs-cli wps.export '{"file_id":"023bf8fd81ab3d089b9d284a29d9b143","format":"docx","with_checksums":"md5,sha256"}'
#`format=pdf` 导出 PDF
kdocs-cli wps.export '{"file_id":"023bf8fd81ab3d089b9d284a29d9b143","format":"pdf","from_page":1,"to_page":10}'
#`format=ap` 导出 AP 文稿
kdocs-cli wps.export '{"file_id":"023bf8fd81ab3d089b9d284a29d9b143","format":"ap","name":"季度经营分析"}'
#`format=png` 导出 PNG 长图
kdocs-cli wps.export '{"file_id":"023bf8fd81ab3d089b9d284a29d9b143","format":"png","dpi":150,"combine_long_pic":true}'
```

**出参示例**

```json
# DOCX 同步完成
{"status":"finished","download_url":"https://example.com/report.docx","url":"https://example.com/report.docx"}

# DOCX 异步任务
{"status":"running","task_id":"task_docx","task_type":"normal_export"}

# PDF 异步任务
{"task_id":"task_xxx","task_type":"normal_export"}

# AP 异步任务，file_id 为新文件 ID
{"file_id":"ap_file_xxx","task_id":"task_xxx","key":"ap_key_xxx","status":"Building"}

# PNG 长图
{"url":"https://example.com/report.png"}
```

> 不要用导出结果确认页眉、制表位、分节网格，或核对正文段落字体/底纹等可通过查询或写回执确认的格式。

> file_id 形态偶发 400100 errno=15044 NoImpl（瞬时抖动，非参数错误）：先原样重试 1-2 次；仍失败改用 url 形态定位。不要把该错误当成文档不存在。


### wps.query_export

统一查询异步导出结果：

- `format=pdf`：用原 `task_id` 查询 DOCX 或 PDF 的 `normal_export` 任务。此参数只选择查询接口，不改变导出格式。
- `format=ap`：查询 AP 导出任务

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `format` | string | **是** | 查询类型，普通导出任务用 pdf，AP 任务用 ap |
| `task_id` | string | **是** | 导出任务 ID |
| `task_type` | string | 否 | `format=pdf` 时可传，通常为 `normal_export` |
| `file_id` | string | 否 | `format=ap` 时必填，传 `wps.export` 返回的新智能文档文件 ID |
| `extra_query` | object | 否 | `format=ap` 时可传，补充查询参数 |

**调用示例**

```bash
#`format=pdf` 查询 DOCX 或 PDF 普通导出任务
kdocs-cli wps.query_export '{"format":"pdf","task_id":"task_xxx","task_type":"normal_export"}'
#`format=ap` 查询 AP 导出结果
kdocs-cli wps.query_export '{"format":"ap","file_id":"ap_file_xxx","task_id":"task_xxx"}'
```

**出参示例**

```json
# 普通导出任务处理中，继续用原 task_id 查询
{"status":"running"}

# 普通导出任务已完成，从 data.url 读取下载地址
{"status":"finished","data":{"result":"ok","url":"https://example.com/report.pdf"}}

# AP 已完成
{"status":"finished","title":"季度经营分析"}
```

- 查询异步导出结果用 wps.query_export，须传 format 和 task_id；format=ap 时还须传新智能文档的 file_id。
- wps.export 拿到下载地址即结束。DOCX 或 PDF 返回 normal_export 任务时，用原 task_id 和 format=pdf 查询进度，无需重新导出。png/jpeg 导出图片，dpi/combine_long_pic 仅图片格式生效。
