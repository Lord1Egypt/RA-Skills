# MaxKB 管理 API 与命令

以下接口面向 MaxKB 管理端。User Key 继承用户权限，默认知识库 ID 仅用于选择目标，无法限制服务端权限。

## 版本选择

适配依据为 MaxKB v2.10.11-lts 和 v3.0.0 的管理接口。目标环境需要支持 User Key。版本号只决定请求方式，账号权限、许可和具体版本提供的功能仍由服务端决定。

- `MAXKB_VERSION=auto` 为默认值。每次联网运行只用一次不带密钥的 `GET /profile`，根据 `data.version` 选择接口，支持 `v2.10.11-lts`、`v3.0.1-dev` 和带构建信息的版本号。无法识别时停止，不尝试写入。
- `python3 scripts/maxkb_knowledge.py version` 返回 `data.version` 和 `data.source`。`profile` 表示自动识别，`override` 表示使用指定值。指定值会跳过探测，不能用来验证服务端实际版本。
- 单次指定时用 `python3 scripts/maxkb_knowledge.py --maxkb-version v2 knowledge list`。优先级从高到低为命令行、环境变量、本技能的 `.env`、默认值。指定 `auto` 可临时恢复自动识别。
- `--dry-run` 完全离线。自动模式下本地文件的两套计划分别在 `variants.v2` 和 `variants.v3`，指定版本后只列出相应的 `steps`。`requires_version` 表示该操作对版本的要求。

## 接口清单

下表 `W` = `/workspace/{workspace_id}/knowledge`，`K` = `W/{knowledge_id}`，
`D` = `K/document/{document_id}`，`P` = `D/paragraph/{paragraph_id}`。所有路径都接在 `MAXKB_API_BASE` 后。

| 命令 | HTTP 路径 | 参数 |
| --- | --- | --- |
| `version` | GET /profile | 仅自动模式请求，无需 User Key |
| `knowledge list` | GET W | 可选 `--name`、`--folder-id`。返回目录/知识库列表 |
| `knowledge models` | GET /workspace/{workspace_id}/model_list?model_type=EMBEDDING | 返回共享和工作空间向量模型摘要，`source` 分别为 shared、workspace |
| `knowledge get` | GET K | 返回权限允许查看的详情 |
| `knowledge create` | POST W/base | `--input` 传入 name、folder_id、embedding_model_id。可选 desc |
| `knowledge update` | PUT K | `--input` 传入 name、desc 的所需子集 |
| `knowledge delete` | DELETE K | 删除知识库及关联内容 |
| `knowledge hit-test` | POST K/hit_test | 文本用 `--query`，v3 可传 `--image-file-id`，至少提供一个，可选 `--top-number`、`--similarity`、`--mode` |
| `document list` | GET K/document/{page}/{page_size} | 普通文档，默认第 1 页，每页 50 条，可选 `--name` |
| `image list`（v3） | GET K/document/{page}/{page_size}?resource_type=image | 图片文档，可选 `--name`、`--page`、`--page-size` |
| `image preview`（v3） | POST K/document/image/preview | `--file-id` 或 `--input`，支持 file_id_list、doc_strategy |
| `image import`（v3） | PUT K/document/image/batch_create | `--file-id` 或 `--input`，支持 file_id_list、doc_strategy、preview_list |
| `document get` | GET D | `--id` |
| `document create` | POST K/document | `--input` 传入 name。可选 paragraphs，v3 还支持 doc_strategy |
| `document update` | PUT D | `--id`，用 `--input` 传入 name、is_active、hit_handling_method、directly_return_similarity 的所需子集 |
| `document delete` | DELETE D | `--id` |
| `document split`（v2） | POST K/document/split | `--file PATH`，multipart 上传源文件 |
| `document import`（v2） | POST K/document/split 后 PUT K/document/batch_create | `--file PATH`，分段后批量创建 |
| `document split`（v3） | POST K/document/split_by_file_ids | `--file PATH`、`--file-id ID` 或 `--input`，可选 doc_strategy、limit、patterns、with_filter |
| `document import`（v3） | POST K/document/import | `--file PATH`、`--file-id ID` 或 `--input`，JSON 可带 doc_strategy |
| `document import --from-preview PATH` | PUT K/document/batch_create | 复用同一实例、版本、工作空间和知识库的普通文档分段结果 |
| `document refresh` | PUT D/refresh | `--id`。可重复 `--state` 过滤段落任务状态，默认全部 |
| `paragraph list` | GET D/paragraph/{page}/{page_size} | `--document-id`，分页参数同文档 |
| `paragraph get` | GET P | `--document-id`、`--id` |
| `paragraph create` | POST D/paragraph | `--document-id`，用 `--input` 传入 content。可选 title、problem_list、is_active |
| `paragraph update` | PUT P | `--document-id`、`--id`，用 `--input` 只传入要修改的字段 |
| `paragraph delete` | DELETE P | `--document-id`、`--id` |
| `file upload PATH` | POST /oss/file | multipart 字段 file。无需工作空间或知识库参数 |

全局参数放在资源命令前。`--input -` 从 stdin 读取 JSON 对象。未知的顶层字段会被拒绝，防止接口忽略字段却返回成功。
字段的业务校验由服务端完成。此客户端只开放表中参数，避免误改其他资源配置。

## 普通文档导入

本地文件在两个版本上使用相同的命令。`document split` 只做预览，`document import` 才会创建文档。v2 通过一个 multipart 请求提交所有文件，v3 先逐个调用 `POST /oss/file` 再用文件 ID 请求分段或导入。上传和解析可能在服务端留下文件。批量导入前先查重。

```bash
python3 scripts/maxkb_knowledge.py --dry-run document import --file "手册.pdf" --file "说明.md"
python3 scripts/maxkb_knowledge.py document import --file "手册.pdf" --file "说明.md"
```

要检查或自定义分段时，使用以下流程替代直接导入。`--limit` 指定长度，`--pattern` 可重复，`--with-filter` 和 `--no-with-filter` 控制清洗。预览文件含原文，请使用私有临时目录且避免覆盖已有文件。仅在确认导入后执行第二条命令，也可用 `--from-preview -` 从标准输入读取完整预览。

```bash
python3 scripts/maxkb_knowledge.py document split --file "手册.pdf" --limit 1024 --with-filter > preview.json
python3 scripts/maxkb_knowledge.py document import --from-preview preview.json
```

脚本将预览中每个文档的 `content` 分段数组转换为 `paragraphs`，保留名称、可用的 `source_file_id` 和 v3 的 `doc_strategy`。分段为空或不完整时停止创建。遇到超时先查询目标，脚本不会重发写请求或改用另一版本的接口。

## 请求体示例

### 创建普通文本知识库

`folder_id` 与 `embedding_model_id` 取自当前工作空间的真实配置。根目录通常使用工作空间 ID。

```json
{
  "name": "产品手册",
  "desc": "维护产品操作说明",
  "folder_id": "实际目录ID",
  "embedding_model_id": "实际模型ID"
}
```

### 创建文档用的 `document.json`

```json
{
  "name": "登录说明",
  "paragraphs": [
    {"title": "账号登录", "content": "进入登录页面，输入账号和密码。"}
  ]
}
```

### 修改段落用的 `paragraph.json`

```json
{"content": "进入登录页面，输入账号和密码，再完成验证码校验。"}
```

仅停用文档时，传入 `{"is_active": false}`。不要将 `content` 或 `paragraphs` 传给 `document update`。
`problem_list` 的元素使用 `{"content": "问题"}`，已有问题的更新需要保留其 `id`。
不修改关联问题时省略该字段，修改前读取完整现有问题列表。

### v3 导入文件用的 `import.json`

把示例 UUID 替换为上传命令返回的 `file_id`，传入 `document import --input import.json`。v2 无法凭临时文件 ID 分段或导入，请改用本地源文件或分段预览。

```json
{"file_id_list": ["00000000-0000-0000-0000-000000000001"]}
```

`file upload` 上传为当前用户所属的临时文件。成功返回 `data.file_id` 与相对 `data.file_url`。
支持的图片扩展名还会返回 `data.image_commands.preview` 和 `data.image_commands.import`，均为携带当前文件 ID 的命令参数。
脚本不会自动执行这些命令。确认目标知识库、用户的导入意图及查重结果后再执行导入。
这一步仅上传文件。普通文档用 `document import`，独立图片用 `image import` 创建文档并触发处理。
文件格式与大小以服务端解析能力和知识库设置为准。上传脚本会将文件读入内存。

## 独立图片

以下功能仅支持 v3。v2 下脚本会在上传独立图片、查询图片列表、预览、导入及以图搜图前停止。

在知识库路径 `K` 下，`GET K/document/image` 会将 `image` 当作文档 UUID，`POST` 也不能用于该路径。
使用 `image list` 查询，使用 `image import --file-id FILE_ID` 导入。导入命令调用 `PUT K/document/image/batch_create`。
脚本会在本地拦截常见的错误图片路径和不支持的 `file_id_list` 请求，不自动换路径重试。

通用和工作流知识库支持导入独立图片。列表需要图片读取权限，预览和导入需要图片创建权限。
JPG、JPEG、PNG、WEBP、BMP 文件应有有效的图片内容。单张图片可直接使用上传返回的 UUID。
多张图片可重复传入 `--file-id`，或用 `--input` 传入上面的 `file_id_list`，两种形式任选其一。
同一请求的 UUID 不能重复。导入不会触发工作流同步。

可选的 `image preview` 返回数组。导入预览时用每项的 `source_file_id` 填充 `file_id_list`。
需要保留用户对分段的编辑时，在 JSON 中附带 `preview_list`，其中每项含 `source_file_id` 和 `content` 分段数组，
与 `file_id_list` 一一对应。省略草稿时复用服务端预览。需要视觉增强时在预览或直接导入前核对可用的模型或工具，
通过 `doc_strategy.visual` 指定 `enabled` 和对应的 `model_id` 或 `tool_id`。已有预览沿用生成时的策略。

`image import` 返回文档数组。用各项的 `id` 调用 `document get`，核对 `resource_type`、`meta.source_file_id` 和向量状态。
普通文档列表不会返回独立图片。工作流上传和 Web/Lark 同步不在本脚本范围内。

若图片已入库但向量任务失败，用 `knowledge get` 的 `embedding_model_id` 匹配 `knowledge models` 结果。
模型列表中的状态不代表实时调用成功。用测试文件名做 `knowledge hit-test` 辅助诊断，分别报告导入和向量状态。
模型服务恢复后，用户要求重试时仅对该文档执行 `document refresh --id DOCUMENT_ID --state 3`，无需重新上传。

## 响应与处理状态

服务端统一响应为 `{"code": 200, "message": "Success", "data": ...}`。除 `version` 命令外，业务请求成功时脚本返回 `ok`、`version` 和 `data` 三个字段。
列表分页数据保留 `total/records/current/size`。不要假定每个创建接口返回同一种结构。按实际响应保存 ID。

文本检索使用 `query_text`、`top_number`（默认 5）、`similarity`（默认 0）和 `search_mode`。
模式为 `embedding`、`keywords`、`blend`。即使 HTTP 成功，空命中也不能证明内容已索引。
v3 以图搜图使用 `--image-file-id` 传入本用户可访问的图片文件 UUID，可重复传入最多 10 张，每张不超过 20 MiB。
可与 `--query` 同时使用。图片检索要求模型支持图片向量，模式限 `embedding` 或 `blend`。

文档 `status` 是按任务位置编码的字符串。当前向量任务 `TaskType.EMBEDDING = 1`，读取最后一位。
其他位置对应独立任务。不要把整个状态字符串当成一个任务码。

| 向量状态 | 意义 |
| --- | --- |
| 0 | 等待 |
| 1 | 处理中 |
| 2 | 成功 |
| 3 | 失败 |
| 4 | 正在取消 |
| 5 | 已取消 |
| n | 已忽略 |

`document refresh --state 3` 仅重试失败状态的段落。省略 `--state` 会传入全部状态。
刷新成功表示请求已接受，不表示后台任务成功。查询详情并结合 `status_meta` 及检索结果判断。
创建/导入也可能在落库后遇到任务入队失败，报错后先查询状态，避免重复写入。
