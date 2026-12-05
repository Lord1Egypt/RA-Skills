# 从模板创建

只在 `mode=template` 时阅读。编辑已有作品不要读这篇。

不看模板里的图片，不调用视觉模型，也不按张启动子代理。

## 主题和标签

从用户的话里抽出主题关键词。没有关键词就先问，不搜索。

类别只从下面的列表里匹配，可以多选，对不上就留空：

`基础` `推荐` `节日` `点击` `展开` `切换` `弹窗` `答题` `轮播` `滑动` `美化` `新年` `圣诞` `媒体` `路径` `音频` `视频` `链接` `特效`

例如「清明节」对应标签 `节日`、关键词 `清明`。

## 搜索

```bash
python3 "$SKILL_DIR/scripts/templates.py" \
  --search \
  --keyword "{关键词}" \
  --tag "{类别标签}"
```

`--tag` 可重复。没有类别标签时去掉它。脚本会分两路请求 `GET /api/v1/templates`：只按 `search`，以及有标签时只按 `tags`。每路最多 5 条，按模板 ID 合并去重后最多 10 条。

把结果展示成一行一条：`【标签】标题 - previewUrl`。等用户选一个，也可以换关键词再搜。不要自动选。

两路都空时，脚本改用 `GET /api/v1/templates/default`，`source` 为 `default`。告诉用户这是兜底模板，再等确认。

## 主题是否一致

用脚本里的同一条规则看用户关键词和所选模板：

- 默认兜底模板不算一致。
- 关键词去掉末尾的「节」「日」「季」后，和模板标题或标签互相包含，且两边都至少两个字，算一致。
- 拿不准就问一次。不要把含糊的「好看一点」当成一致。

## 只克隆

一致时：

```bash
python3 "$SKILL_DIR/scripts/templates.py" \
  --clone \
  --template-id "{模板ID}" \
  --title "{作品标题}" \
  --theme "{用户主题}" \
  --keyword "{关键词}" \
  --theme-match
```

`POST /api/v1/templates/{id}/clone`，正文是 `{"title":"..."}`。成功后给出 `editUrl`。不读取元素，不改文本、富文本、配色和图片。告诉用户保留了模板原内容。

## 主题不同

去掉 `--theme-match` 再克隆。`currentStep` 为 `cloned`。然后：

```bash
python3 "$SKILL_DIR/scripts/fetch_work.py" \
  --work-id "{workId}" \
  --task-dir "{taskDir}"
```

这次会保留 `mode=template`。接着准备一张确认表，三部分都在表里：

- 文本和富文本：按原文字数改写，单条大约 ±20%。富文本只改已有的 `richTextCode`，规则见 [elements.md](elements.md)。字数按可见文字算，标签不算。
- 配色：只改 `rect.fill` 和文本的 `fill`。色相跟随新主题，不改布局。
- 图片：读 [assets.md](assets.md) 的「模板创建」。池里没有合适图的元素保留原图。

用户确认后写入 `changes.json`，用 `apply_changes.py` 提交。用户改口要自己的图或点名生图技能时，只换点名的那几张，其余仍用官方素材。

## 失败

搜索或克隆返回 401、403、404、429 时，处理方式与 [api.md](api.md) 相同。401 请用户到密钥页更新 `WEIPAIBAN_API_KEY`。
