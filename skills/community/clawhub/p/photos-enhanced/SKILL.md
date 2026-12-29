---
name: photos-enhanced
description: 在 iPhone 照片中按同一个人、画面、日期、相簿、截图文字或订单号找图，并为用户生成编号预览。
---

先提取用户记得的时间、相簿、截图类别、画面和确切文字。若给了日期，把它转成带时区的 ISO 8601 区间，结束日期不包含在内。若只记得主题，用短英文描述画面，保留最有辨识度的物件、颜色、位置关系。图片里的确切文字或号码保留原文。相簿名称先用系统 photos albums 对照 ID。

通过 bash 查看 photos find --help。下面的参数按用户线索组合。图片类别默认含截图。需要缩略图时用 --output 写一个新的工作区 JPEG 路径。结果 items 顺序对应编号，最终回复可用 SmartGoFile 文件卡片供用户查看。

```bash <!-- harness-path: example -->
photos find --query "a water meter next to a yellow pipe" --limit 8 --output matches.jpg
photos find --text "384261579" --type screenshot --limit 8 --output orders.jpg
```

查看结果的 indexed、total、unavailable 和 limited。每次最多补算一批，结果 incomplete 时先说明覆盖范围。继续同样的查询可以补齐后续照片，已索引的照片会复用。索引范围内无命中时，可以放宽时间范围或去掉不确定的修饰。语义结果按相似度排序，靠前照片仍需用户核对。有限授权只覆盖当前可见照片，iCloud 独占资源可能需要先在系统照片打开。

在回复中提供实际匹配信息。需要放大看细节时，先确定照片 ID，再用系统 photos read 导出用户选中的照片。避免把候选贴图逐张交给对话模型。用户要求把选中的照片归类时，复用系统 photos create 和 photos add，系统相簿写入前确定目标与照片。

## 找同一个人

用户要找某个人的照片时，先从本机照片选择器选一张参考照，或使用用户刚选中的相册照片 ID。调用 `photos faces --output face-options.jpg` 打开选择器。已知照片 ID 时使用 `photos faces --id PHOTO_ID --output face-options.jpg`。如果返回多张人脸，把编号预览给用户确认，使用 `SmartGoFile` 文件卡片。只显示预览，无需调用 read 读取人脸。未选中或没有检测到清晰人脸时，可以请用户换一张参考照。 <!-- harness-path: example -->

```bash <!-- harness-path: example -->
photos person --id "$photo_id" --face 2 --limit 8 --output person-matches.jpg
photos index --from "$start" --to "$end"
```

参考照只有一张脸时可以省略 --face。结果是相似人脸候选，请用户核对。照片初始化时同步构建画面和人脸索引，通过 face_indexed 查看人脸覆盖。若返回 incomplete，可以继续运行同样的查询补齐后续照片。仅在 preview 为 true 时提供对应的输出文件。
人物搜索的 matches 是当前索引覆盖内的候选总数。完成索引后，可以使用 next_offset 和同样的参考照及筛选范围继续翻页。
