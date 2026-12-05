# 作品接口

只在 `fetch_work.py` 或 `apply_changes.py` 失败、需要核对字段时阅读。不要手写请求。

鉴权与源站见本技能 SKILL.md。成功体是 `{ "data": ... }`。失败体是 `{ "error": { "message": "...", "code": 400 } }`。

## 读取元素

`GET /api/v1/vectors/{作品ID}/parser`

`data.elements` 是数组。文本、矩形、图片、轮播、富文本的形状以响应为准，字段是否可改见 [elements.md](elements.md)。

```json
{
  "data": {
    "id": "作品ID",
    "title": "作品标题",
    "elements": [
      { "id": "元素ID", "name": "标题文本", "type": "text", "text": "原文", "charCount": 2, "fill": "#333333" },
      { "id": "元素ID", "name": "背景色块", "type": "rect", "fill": "#d9d9d9", "width": 750, "height": 1200 },
      { "id": "元素ID", "name": "背景图", "type": "image", "image": { "src": "https://svg-cdn.creatby.com/a.png", "width": 800, "height": 600 } },
      { "id": "元素ID", "name": "轮播图", "type": "slideshow", "assets": [{ "id": "asset1", "src": "https://svg-cdn.creatby.com/b.png" }] },
      { "id": "元素ID", "name": "正文", "type": "richText", "richTextCode": "<section><p>原文</p></section>" }
    ]
  }
}
```

## 提交局部改动

`POST /api/v1/vectors/{作品ID}/parser`

```json
{
  "elements": {
    "文本元素ID": { "text": "新文本", "fill": "#333333" },
    "矩形元素ID": { "fill": "#1a5c2e" },
    "图片元素ID": { "image": { "src": "https://svg-cdn.creatby.com/c.png" } },
    "轮播元素ID": { "assets": [{ "id": "asset1", "src": "https://svg-cdn.creatby.com/d.png" }] },
    "富文本元素ID": { "richTextCode": "<section><p>新内容</p></section>" }
  }
}
```

键是元素 ID。没出现的元素保持不变。成功 HTTP 200，`data.id` 为作品 ID。

## 失败

| 状态码 | 处理 |
| --- | --- |
| 400 | 对照 [elements.md](elements.md) 检查字段。不要改去整篇替换 |
| 401 | 请用户到 <https://weipaiban.cn/settings/api-keys> 更新 `WEIPAIBAN_API_KEY` |
| 403 | 未订阅且不是 developer |
| 404 | 作品不存在，或不属于当前密钥用户 |
| 429 | 稍后重试 |

上传接口不在这里，见 [upload.md](upload.md)。模板搜索和克隆见 [template.md](template.md)。
