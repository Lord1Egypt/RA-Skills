# 任务契约

一次任务一个作品。`mode` 是 `template`（从模板创建）或 `edit`（编辑已有作品）。目录是 `/tmp/weipaiban-edit-{workId}/`。克隆完成前，模板搜索还不写这个目录。

```text
/tmp/weipaiban-edit-{workId}/
├── meta.json
├── elements.json
├── asset-pool.json
├── changes.json
└── images/
```

`fetch_work.py` 写 `meta.json` 和 `elements.json`。再次读取会刷新这两份，不删除 `changes.json`。素材池和上传结果按 [assets.md](assets.md)、[upload.md](upload.md) 写入。

## meta.json

```json
{
  "workId": "作品ID",
  "title": "作品标题",
  "taskDir": "/tmp/weipaiban-edit-作品ID",
  "editUrl": "https://weipaiban.cn/vectors/作品ID",
  "sourceUrl": "用户贴的编辑网址",
  "mode": "edit",
  "currentStep": "fetched"
}
```

模板克隆还会写上 `theme`、`keyword`、`templateId` 和 `themeMatch`。之后再读取元素时保留这些字段。

`currentStep`：`cloned` 表示刚克隆、还没改内容；`fetched` 表示元素已读取；`done` 表示已完成。主题一致的克隆直接是 `done`。续作时先读这个文件。用户要改另一件作品就换目录，不要混用元素 ID。

## changes.json

只在用户确认旧值 → 新值之后写入。`workId` 必须和 `meta.json` 相同。

```json
{
  "workId": "作品ID",
  "changes": [
    {
      "elementId": "文本元素ID",
      "patch": { "text": "新文本", "fill": "#333333" }
    },
    {
      "elementId": "矩形元素ID",
      "patch": { "fill": "#1a5c2e" }
    },
    {
      "elementId": "图片元素ID",
      "patch": { "image": { "src": "https://svg-cdn.creatby.com/..." } }
    },
    {
      "elementId": "轮播元素ID",
      "patch": {
        "assets": [{ "id": "assetId", "src": "https://svg-cdn.creatby.com/..." }]
      }
    },
    {
      "elementId": "富文本元素ID",
      "patch": { "richTextCode": "<section><p>新内容</p></section>" }
    }
  ]
}
```

允许哪些字段由元素类型决定，见 [elements.md](elements.md)。富文本只提交已有的 `richTextCode`。

不要把密钥、临时图片链或没确认的元素写进这个文件。
