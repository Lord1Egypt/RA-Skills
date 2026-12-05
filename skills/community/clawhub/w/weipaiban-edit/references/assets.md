# AI 素材

换图的默认来源。编辑模式只替换用户点名的 `image` 和轮播 asset。模板模式在主题不一致时，按文末「模板创建」批量换图。两种模式都不打开图片。

接口字段见 [api-ai-assets.md](api-ai-assets.md)。取图和裁切：

```bash
python3 "$SKILL_DIR/scripts/fetch_ai_assets.py" --list-tags
python3 "$SKILL_DIR/scripts/fetch_ai_assets.py" \
  --tag "{tag}" \
  --out "{taskDir}/asset-pool.json"
```

`SKILL_DIR` 见本技能 SKILL.md。库内 `url` 已在 `svg-cdn.creatby.com`。直接做 OSS，不重新上传，不去背。OSS 见 [oss-process.md](oss-process.md)。

用户图片和点名生图才离开这篇，改读 [upload.md](upload.md)。

## 选 tag

1. 用户给了 tag：用这个字符串，不在推荐列表里也用。
2. 否则先 `--list-tags`。在要换的画面和标签之间找包含关系；去掉「节」「日」「季」后仍能对上的也算。多个命中留更长的标签。
3. 没有命中时，列出最接近的几个让用户选。不要省略 tag 去拉全库，也不要自动换第二个 tag。

确认后只请求这一个 tag，并且翻到 `nextCursor` 为 `null`。脚本会翻完。

`items` 为空：停一次。用户可以改 tag、提供图片或点名生图技能。不要把原图换成占位图。

## 挑图

编辑模式用这一节。同一 tag 的池供这次所有「没被用户指定来源」的替换共用。每张要换的图选一张，先用还没选过的：

- 按该元素的宽高比就近选。图片尺寸看 `image.width` / `image.height`，没有则看元素自身的 `width` / `height`。轮播 asset 用该 asset 的宽高。
- 标题或描述更贴近用户要的画面时，优先于只是比例接近的一张。
- `transparent: true` 的素材用 `contain`，其余用 `cover`。长边 1080。
- 元素没有宽高时，目标宽高用素材自己的宽高，仍然跑 OSS。

```bash
python3 "$SKILL_DIR/scripts/build_oss_src.py" \
  --url "{item.url}" \
  --natural-w {item.width} --natural-h {item.height} \
  --target-w {元素宽} --target-h {元素高} \
  --crop-mode {contain|cover} \
  --gravity center \
  --max-edge 1080
```

确认表写 tag、素材标题和返回的 `src`。`src` 原样进入补丁的 `image.src` 或 asset 的 `src`。

## 和用户素材混用

用户只给了其中几张的文件、URL 或生图技能时，那几张走上传。其余点名要换、但没指定来源的图，仍用这一个 tag 的池。

## 模板创建

主题与模板不一致、需要换图时读这一节。选 tag、拉全池、OSS 和「池为空就保留原图」与上面相同。不要看图，不要按张启动子代理。

先看名称，命中即停：

| 名称中的词 | 处理 |
| --- | --- |
| logo、品牌、商标、二维码、qr、qrcode、扫码、水印、watermark | 保留原图 |
| 背景、bg、底图、banner | 背景 |
| 人物、角色、头像、人像、avatar | 人物 |
| 装饰、图标、icon、插图 | 装饰 |
| 标题图、书法、艺术字 | 文字图 |

名称对不上时再看尺寸：宽和高都 ≥ 600 算背景，任一边 < 200 算装饰，其它算通用。轮播里的每张 asset 用自己的名称和宽高，跳过词同样保留原图。

从这一个 tag 的池里选图：先看素材标题或描述是否含有类别词或元素名，再用宽高比就近，先用未用过的。裁切方式仍是透明素材 `contain`、其余 `cover`、长边 1080。
