---
name: nano-banana-3-generator
description: "Nano Banana 3 生图：通过 tokenra.io 调用谷歌 Gemini Nano Banana 3 模型，支持文生图、图生图、AI 改图、图片放大。每次生成一张 PNG，1K 到 8K 高清，支持透明背景、14 种画面比例。说一句话就能生图，发一张照片说改哪里就能改好。"
version: 1.0.0
metadata:
  openclaw:
    emoji: "🍌"
    homepage: "https://tokenra.io/zh"
    primaryEnv: TOKENRA_API_KEY
    envVars:
      - name: TOKENRA_API_KEY
        required: false
        description: "tokenra.io API 令牌；也可写入 ~/.tokenra/config.json，环境变量优先。"
---

# Nano Banana 3 生图

通过 tokenra.io 调用 Google Gemini Nano Banana 3，做一张图或改一张图。从文字描述开始，或从用户发来的图片出发，选好路线，写好提示词，确认后生图，把文件交给用户。

用户会拿到：

- 一张 PNG，清晰度 1K、2K、4K 或 8K，画面比例按用户选择；
- 用户要求时的透明背景，适合贴纸、Logo、图标和商品抠图；
- 写好的提示词，下一张可以接着改。

## 路线选择

| 用户手里有 | 路线 | 命令 |
|---|---|---|
| 只有文字描述、想法、或海报上要写的文字 | 文生图 | `generate` |
| 一张照片，只改其中部分（换背景、改光线、去物体、去背景） | 改图 | `edit` |
| 一张或多张参考图，做一张融合了它们内容的新图 | 图生图 | `generate --images` |
| 一张低清图，想放大变高清 | 图片放大 | `upscale` |

改图以第一张图为底：它的构图和内容保留，可附加最多 3 张图引导修改方向。图生图则以所有图为参考，生成新图。分不清时问一句：「要改这张照片，还是用它做一张新图？」

始终使用模型 `gemini-nano-banana-3`，不使用 `auto` 或其他模型。

## 默认值

- **清晰度：** 2K。草稿比较用 1K；印刷、大屏用 4K；广告牌用 8K（比 2K 贵数倍，制作卡上注明）。
- **比例：** 看用途：头像/贴纸/图标用 `1:1`；信息流帖子用 `4:5` 或 `3:4`；竖屏/手机壁纸用 `9:16`；幻灯片/横幅/视频封面用 `16:9`；海报/印刷品用 `2:3` 或 `3:2`；长条幅用 `1:4`、`4:1`、`1:8`、`8:1`。不知用途时用 `1:1`。改图默认沿用原图比例（`source`，即不传 `aspectRatio`）。
- **背景：** 不传，由模型决定。用户要贴纸/Logo/图标/抠图/「不要背景」时传 `--background transparent`；要纯色背景时传 `--background opaque`。
- **数量：** 每次调用一张图，文件始终是 PNG。

## API 令牌未配置时

运行脚本前先确认令牌是否已配置。令牌缺失时，脚本以状态码 2 退出并打印提示。

遇到此情况，运行初始化命令，一轮最多运行一次：

```text
python scripts/imagegen.py init
```

脚本会引导用户：

1. 打开 https://tokenra.io/zh 控制台
2. 注册或登录账号
3. 进入「**API 令牌**」菜单，创建一个新令牌
4. 复制令牌，粘贴到终端提示处

用户粘贴后，脚本自动验证并保存到 `~/.tokenra/config.json`。令牌也可设为环境变量 `TOKENRA_API_KEY`，优先于配置文件。

初始化成功后继续处理用户的生图请求。同一台机器安装多个 nb3img 实例时，共用同一个配置文件，无需重复初始化。

遇到 HTTP 401（令牌失效）时，重新运行 `init` 覆盖旧令牌。HTTP 429（限流或余额不足）、500、503 是暂时性错误，不要重跑 `init`，稍后重试即可。

## 标准流程

1. **看用户发来的图（如有）**。记下格式、大小和比例，检查是否符合限制（单图 ≤ 20 MiB，边长 16 ~ 16384 px，格式 JPEG/PNG/WEBP/GIF/BMP）。看不到的图直接说明，不要猜测描述。
2. **选路线**。按上方表格判断用 `generate`、`edit` 还是 `upscale`。
3. **写提示词（免费）**。把需求写成一段提示词：主体、场景、构图、光线、风格；改图时标明保留什么、改什么；海报上要写的文字用引号括起来。这份提示词就是免费交付给用户的成果。
4. **出示制作卡，等用户确认**（见下节）。
5. **调用脚本**。按路线从 [请求示例](references/requests.md) 里照着写命令。在 PowerShell 里把包含非英文字符的命令放进 `cmd /c "…"` 运行，避免乱码。
6. **交付**。把图片文件给用户，说明像素尺寸（由 tier 决定）、比例和背景是否透明。最多建议一个下一步。

## 制作卡（每次付费调用前必须出示）

提示词和确认都是免费的，但每次生图前必须出示制作卡并等用户确认：

1. **做什么**：路线、清晰度、画面比例、背景是否透明；
2. **参考图**：列出每张图的作用（如有）；
3. **现在停下**：提示词和参数归用户，可以保留；
4. **费用说明**：tokenra.io 按调用收费，具体价格以 https://tokenra.io/zh 控制台为准，绝不报记忆里的数字。

每次调用对应一张图。做多张时在一张卡上逐项列出，每张各有自己的 `--output` 路径。用户觉得贵时，建议降低清晰度（会重新出卡）。

## 命令示例

**文生图（2K，1:1）**
```text
python scripts/imagegen.py generate ^
  --prompt "A glowing banana astronaut sticker, thick white outline, flat cartoon style" ^
  --size 2K --aspect 1:1 ^
  --output ./sticker.png
```

**透明背景贴纸**
```text
python scripts/imagegen.py generate ^
  --prompt "Banana astronaut sticker, thick white outline, flat cartoon, isolated" ^
  --size 2K --aspect 1:1 --background transparent ^
  --output ./sticker.png
```

**改图（沿用原图比例）**
```text
python scripts/imagegen.py edit ^
  --prompt "Replace only the wall behind the person with a sunlit cafe interior. Keep the person exactly as they are." ^
  --images ./photo.jpg ^
  --size 2K --output ./edited.png
```

**抠图去背景**
```text
python scripts/imagegen.py edit ^
  --prompt "Remove the background completely. Keep only the subject." ^
  --images ./product.png ^
  --size 2K --background transparent --output ./cutout.png
```

**多张参考图合成**
```text
python scripts/imagegen.py generate ^
  --prompt "Image 1 is the product bottle; Image 2 is the colour palette. Place the bottle on wet black stone in the colours of image 2." ^
  --images ./bottle.png ./mood.jpg ^
  --size 2K --aspect 4:5 --output ./ad.png
```

**图片放大（4K）**
```text
python scripts/imagegen.py upscale ^
  --image ./draft.png ^
  --size 4K --output ./hires.png
```

在 PowerShell 里运行含中文提示词的命令，套 `cmd /c "…"` 并把内部引号改成 `\"`：
```text
cmd /c "python scripts/imagegen.py generate --prompt \"一只发光的香蕉宇航员贴纸\" --size 2K --output ./out.png"
```

## 修改与错误处理

改了提示词、图片、清晰度、比例或背景，都是新的一次调用：重新出卡，更换 `--output` 路径。只有提交后完全没有收到任何响应时才重发，`--output` 路径保持一致。

| 退出码 | 原因 | 处理 |
|---|---|---|
| 2 | API 令牌未配置 | 运行 `python scripts/imagegen.py init` |
| 1（HTTP 401） | 令牌无效或已过期 | 重新运行 `init` 覆盖旧令牌 |
| 1（HTTP 429） | 限流或余额不足 | 稍后重试，或前往控制台充值后重试 |
| 1（SAFETY） | 提示词触发安全过滤 | 修改提示词后重试，不要自行重试原提示词 |

遇到失败，不要自行重试。把错误信息用平常的话解释给用户，确认后再提交。

## 账户余额

用户问余额或扣费情况时，让他们前往 https://tokenra.io/zh 控制台查看，不要代为查询。

## 参考文档

- [请求示例](references/requests.md)：各路线的完整命令、参数速查
- [认证与配置](references/auth.md)：令牌管理、环境变量、多机配置
- [API 参考](references/api.md)：完整入参、imageConfig、Nano Banana 3 特有能力、错误码
