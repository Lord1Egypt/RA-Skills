# 链接修复详细流程

目标：把输入链接转成平台数据中存在、笔记 ID 一致且携带非空 `xsec_token` 的完整链接。支持完整链接、缺少令牌的裸链、`xhslink.com`／`xhslink.cn` 短链，以及包含链接的分享文案。

`xsec_token` 必须来自输入链接、笔记详情或搜索结果，不得猜测、随机生成或从其他笔记复制。

## 工具与参数

下列命令由 `collect_domestic` 提供，调用前确认命令可用。以下参数按当前注册 schema 整理，工具更新时以实际签名为准。

**`fetch_content_detail`**：读取一条已知的小红书或抖音帖子详情。

| 字段 | 必填 | 说明 |
|---|---|---|
| request.link | 是 | 帖子链接 |
| request.plant | 是 | `xhs` / `dy`，本 Skill 固定 `xhs` |
| request.include_comments | 否 | 修复不需要评论，固定 `false` |

不要把它用于用户主页、合集或飞书链接。工具结果直接包含在 MCP 响应里，不生成同名本地文件。

**`xhs_keywordSearchWork`**：按关键词检索小红书笔记。

| 字段 | 必填 | 说明 |
|---|---|---|
| request.keyword | 是 | 检索词，修复时用详情标题或"昵称＋标题" |
| request.noteTime | 否 | 固定 `不限`，避免时间窗把目标笔记滤掉 |
| request.sort | 否 | 固定 `综合` |
| request.noteType | 否 | 固定 `不限` |
| request.page / request.pageSize | 否 | 默认 1 / 20，修复只取一页 |
| request.fetchAll | 否 | 固定 `false`，不抓全部分页 |
| request.timeout | 否 | 秒，可用 60 |

响应要同时满足 `success=true` 与 `code=200` 才有可用数据。目标记录从 `data.workList` 里找，取它的 `noteUrl`。

## 输入约定

用户至少提供链接，可以是单个链接、链接数组、按行分隔的文本或分享文案：

```json
{
  "links": [
    "https://www.xiaohongshu.com/explore/<24位笔记ID>",
    "https://xhslink.com/<分享码>"
  ]
}
```

未提供链接时只询问链接，不追问无关信息。保持原始输入顺序；完全相同的输入只处理一次。

## 批量执行流程

逐条处理，单条失败后记录原因并继续，不中断整批任务。

### 1. 提取与初步校验

- 从分享文案中提取 HTTP/HTTPS 链接，去除句末中文标点。
- 仅接受真实主机名及其 `www` 子域：`xiaohongshu.com`、`xhslink.com`、`xhslink.cn`。不得用字符串包含判断域名。
- 不接受用户主页、合集、搜索页或第三方跳转链接作为笔记链接。
- 不支持的输入直接返回失败原因。

### 2. 读取笔记身份

```json
{"command": "fetch_content_detail", "request": {"link": "<原始链接>", "plant": "xhs", "include_comments": false}}
```

同时检查响应中的 `success=true` 和 `code=200`。保存 `noteId`、`nickname`、`title`、`body`、`url`。调用失败时返回详情读取失败，不继续猜测笔记身份。

优先使用详情响应中的 `noteId`；若需从 URL 提取，笔记 ID 必须是路径中的 24 位十六进制字符串。

### 3. 优先复用已签发的完整链接

当详情响应的 `url` 同时满足以下条件时直接作为成功结果：

1. 主机名为 `xiaohongshu.com` 或其 `www` 子域；
2. URL 中的笔记 ID 与详情 `noteId` 完全一致；
3. 查询参数中存在非空 `xsec_token`。

此时 `source` 记为 `detail_url`，保留平台返回的完整 URL，不随意删除其他查询参数。

### 4. 裸链通过搜索取得令牌

详情 URL 不含令牌时，使用详情标题调用 `xhs_keywordSearchWork`：

```json
{"command": "xhs_keywordSearchWork", "request": {"keyword": "<详情标题>", "noteTime": "不限", "sort": "综合", "noteType": "不限", "page": 1, "pageSize": 20, "fetchAll": false, "timeout": 60}}
```

在 `workList` 中查找 `noteId` 与详情完全一致的记录，读取该记录的 `noteUrl`。不得按标题相似度、作者名或排名替代 ID 校验。

若第一次未命中，使用"作者昵称＋标题"作为关键词再检索一次，避免相同标题的其他笔记占据首屏。标题为空时，可使用正文首个非空行的前 30 个字符代替标题。仍未找到同 ID 记录时，返回"搜索未找回同 ID 笔记"。

搜索记录本身缺少有效 `noteUrl` 或 `xsec_token` 时，返回明确失败原因，不得自行拼接其他笔记的令牌。

### 5. 输出前校验

每个成功结果必须同时满足：

- `note_id` 与详情响应完全一致；
- `url` 为小红书笔记页，而不是用户主页或外部地址；
- URL 查询参数包含非空 `xsec_token`；
- `url` 原样来自符合条件的详情响应、搜索响应或已校验的输入链接。

令牌具有时效性。用户反馈链接失效时，重新执行搜索流程获取新令牌，不复用本次对话外保存的旧结果。

## 输出约定

默认按输入顺序输出 Markdown 表格，列为：序号、原链接、笔记 ID、新链接、状态。成功行的新链接必须完整可点击；失败行在状态中写明原因，新链接填"—"。表格后汇总"成功 X／共 Y 条"。

用户要求 JSON 时返回：

```json
{
  "total": 2,
  "converted": 1,
  "results": [
    {
      "input": "<原始链接>",
      "success": true,
      "note_id": "<24位笔记ID>",
      "url": "<经校验且携带xsec_token的完整链接>",
      "source": "search",
      "error": null
    },
    {
      "input": "<无法转换的原始链接>",
      "success": false,
      "note_id": null,
      "url": null,
      "source": null,
      "error": "<具体失败原因>"
    }
  ]
}
```

`source` 仅使用 `detail_url`、`search` 或 `input`。JSON 中的失败项也必须保留，确保与输入顺序一一对应。

## 验证表述边界

- 通过上述校验后可表述为"已生成携带 `xsec_token` 的完整链接"。
- 只有实际使用浏览器打开目标页面并确认笔记可见后，才可表述为"已验证浏览器可直开"。
- 笔记被删除、设为私密、需要登录或平台拒绝访问时，如实返回失败，不绕过访问控制。
- 未取得真实令牌时，不得将裸链包装成成功结果。
