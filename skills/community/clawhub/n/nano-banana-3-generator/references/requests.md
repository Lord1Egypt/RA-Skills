# 请求示例

每条命令对应一次付费调用，生成一张 PNG。在 PowerShell 里把包含非英文字符的命令放进 `cmd /c "…"` 运行。

## 文生图

**基本格式：**
```text
python scripts/imagegen.py generate ^
  --prompt "描述…" ^
  --size 2K --aspect 1:1 ^
  --output ./output.png
```

**贴纸（透明背景，1:1）：**
```text
python scripts/imagegen.py generate ^
  --prompt "A smiling banana astronaut sticker, thick white outline, flat cartoon shading, centered, isolated on transparent background" ^
  --size 2K --aspect 1:1 --background transparent ^
  --output ./sticker.png
```

**横幅（16:9）：**
```text
python scripts/imagegen.py generate ^
  --prompt "Futuristic cyberpunk city at night, cinematic lighting, ultra-high detail, wide shot" ^
  --size 2K --aspect 16:9 ^
  --output ./banner.png
```

**海报（含文字）：**
```text
python scripts/imagegen.py generate ^
  --prompt "Minimalist product poster, the word \"LAUNCH\" in bold white letters at the top, glowing banana on dark background, 2025 at the bottom" ^
  --size 4K --aspect 2:3 ^
  --output ./poster.png
```

## 改图

把要改的照片作为第一张图，在提示词中标明保留什么、改什么。

**换背景：**
```text
python scripts/imagegen.py edit ^
  --prompt "Replace only the wall behind the woman with a sunlit cafe interior, softly out of focus. Keep her face, hair, pose, clothes, and framing exactly as they are." ^
  --images ./photo.jpg ^
  --size 2K --output ./edited.png
```

**去背景（抠图）：**
```text
python scripts/imagegen.py edit ^
  --prompt "Remove the background completely. Keep only the subject with clean edges." ^
  --images ./product.png ^
  --size 2K --background transparent ^
  --output ./cutout.png
```

**附加参考图引导改图（最多 3 张额外图）：**
```text
python scripts/imagegen.py edit ^
  --prompt "Image 1 is the photo to edit. Image 2 is the logo to place on the shirt. Put the logo from image 2 on the shirt in image 1. Keep everything else exactly the same." ^
  --images ./photo.jpg ./logo.png ^
  --size 2K --output ./result.png
```

## 多图合成 / 图生图

每张图都是新图的参考，在提示词中按顺序说明每张图的作用。

```text
python scripts/imagegen.py generate ^
  --prompt "Image 1 is the bottle of serum; Image 2 is the colour palette. Place the bottle from image 1 on wet black stone with soft morning light in the colours of image 2. Keep the bottle shape and label text exactly." ^
  --images ./bottle.png ./palette.jpg ^
  --size 2K --aspect 4:5 ^
  --output ./ad.png
```

HTTPS 图片 URL 可直接传入，无需先下载：
```text
python scripts/imagegen.py generate ^
  --prompt "Image 1 is the reference style. Apply this style to a futuristic city landscape." ^
  --images https://example.com/style.jpg ^
  --size 2K --aspect 16:9 ^
  --output ./result.png
```

## 图片放大

只传图片，省略 `aspectRatio`，模型根据原图决定输出比例。

```text
python scripts/imagegen.py upscale ^
  --image ./draft.png ^
  --size 4K ^
  --output ./hires.png
```

## PowerShell 中运行含中文的命令

```text
cmd /c "python scripts/imagegen.py generate --prompt \"一只发光的香蕉宇航员，厚白色描边，扁平卡通风格\" --size 2K --aspect 1:1 --output ./out.png"
```

## 参数速查

**--size**
- `1K`：草稿、快速比较
- `2K`：默认，日常用途
- `4K`：印刷、大屏展示
- `8K`：广告牌、超大印刷（比 2K 贵数倍，使用前在制作卡上注明）

**--aspect**（文生图和合成路线）
`1:1` `4:5` `5:4` `3:4` `4:3` `2:3` `3:2` `9:16` `16:9` `7:3` `1:4` `4:1` `1:8` `8:1` `21:9`

改图默认 `source`（沿用原图比例，即不传 `aspectRatio`）；也可显式指定。

**--background**
- `transparent`：透明背景 PNG（贴纸、Logo、图标、商品抠图）
- `opaque`：纯色不透明背景
- `auto`：由模型决定（等同于不传此参数）

**--url**
传此标志时，tokenra.io 把生成的图片上传到对象存储后以 URL 返回，脚本再下载保存。适合 4K/8K 大图、网络良好时节省内存。

## 用户发来的图片规格

- **支持格式：** JPEG、PNG、WEBP、GIF、BMP。请在传入前转换 HEIC、TIFF、PDF 等格式。
- **单图大小：** 最大 20 MiB。
- **边长范围：** 16 ~ 16384 px。
- **单次最多：** 4 张图（1 张主图 + 3 张参考图）。超过时，让用户选最重要的 4 张。
- **带透明通道：** 支持含 Alpha 通道的 PNG。
- **远程 URL：** 仅支持 `http://` 和 `https://`，禁止 `file://`。私有 IP 会被网关拒绝。
