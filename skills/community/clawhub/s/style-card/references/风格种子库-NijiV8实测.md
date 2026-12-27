# 风格种子库 · Niji V8 实测（来源：阿真Irene）

> 来源：公众号「阿真Irene」《实测Midjourney Niji V8，依旧插画审美天花板》（2026-12-02，飞书转载 https://yunyinghui.feishu.cn/wiki/YdANwnU1XiVHyDkBYoYcBF4Unzb）。以下 sref/p 代码与 prompt 配方均为**实测出效果**的种子，非理论值。
>
> 定位：`library/cards/` 是验证过的正式风格卡（图+9段完整）；本文件是**轻量种子层**——拿到就能用的实测代码与配方。用法：① 用户点名某种风（如「定格微缩」）→ 直接查表用；② 配上真图后走 Phase A 反推 → 升级为正式风格卡入 `library/cards/`。

## 一、实测风格代码表（--sref，锁画风用）

| --sref | 风格名 | 实测画面 | 适用场景 |
|---|---|---|---|
| 2672945161 | 3D定格微缩 | 粘土+木头的拉面摊、毛毡云朵、影棚布光 | 手工感短片世界观、微缩场景 |
| 2203333246 | 绒感喷枪噪点 | 纯色明艳背景、无描边软造型、天鹅绒质感 | 治愈系人物插画 |
| 3743419386 | 极简黑墨线稿 | 纯白背景、均匀手绘轮廓线、零阴影零填色 | 单色线稿、街头日常小品 |
| 2545984629 | 复古欧漫木刻 | 致密交叉排线、羊皮纸暗调、立体轮廓 | 复古工匠/工坊题材 |
| 2494256513 | 吉卜力故事书 | 电影感动画概念、暖日光、深色表现力线稿 | 温暖日常、动画概念稿 |
| 3902892431 | 蜡笔彩铅排线 | 重纹理冷压纸、方向性排线、粉彩通透色 | 海岸/自然/周末场景 |
| 496202924 | 蜡笔编辑风 | 明快阳光杂志感、斜向排线、赤陶+暖阳黄 | 餐食/生活方式编辑插画 |
| 70781852 | 钢笔淡彩时尚 | 灵动黑墨线+马克笔晕染、亮饱和撞色 | 穿搭/街头时尚插画 |

## 二、个性化代码表（--p，叠加个人审美，可多个同写）

| --p | 实测效果 |
|---|---|
| k5phlfu | 几何硬边赛璐璐阴影+极简墨线，时尚冷硬反差（黑豹女郎） |
| secm3to | 极简波普扁平矢量：纯黑描边、零阴影渐变、高饱和霓虹色块 |
| dpqzmaz + yp5h8f9 | 日系独立怪趣绘本：大圆眼呆萌、细钢笔线、水彩彩铅低饱和 |
| ut4ggrn + 399kqnk + f6eh386 + yl6shlu | 复古石版印刷合集：粗黑墨线+半调阴影、砖红藏蓝赭黄油墨 |

## 三、提示词公式与参数速查

**通用公式**：`[画面主体与动作] + [场景环境与道具细节] + [构图景别与视角] + [画风媒介与笔触质感] + [配色与光影氛围] + [核心参数]`

| 参数 | 作用 |
|---|---|
| --ar 16:9 / 2:3 / 1:1 | 画幅比例 |
| --sref 代码/图链 | 锁定画风（支持 random） |
| --p 代码 | 叠加个人审美偏好，可同时写多个 |
| --raw | 减少默认画风干预，更严格遵循提示词 |
| --c 10~15 | 微调画面变化幅度，越大越发散 |
| --niji 8 | Discord 端调用 Niji 8 必填（网页端 Settings 勾选） |
| --iw 0.45 | 图生图权重（角色参考放进新场景时用） |
| --no duplicates, panels, closeups | 负面词：参考图融合时防多人/分格/特写 |

## 四、代表性配方（英文原文 + 中文要点，实测有效）

### 1. 人像侧颜光影（表现力厚涂动漫）
```
intimate side-profile close-up of an ethereal anime girl with long platinum-silver hair cascading like silk, delicate gold-and-silver cross earrings glinting beside her neck, a sheer golden veil drifting softly behind her cheek, warm golden rim light tracing the bridge of her nose and eyelashes while a subtle double halo glows softly in a velvety twilight-violet background, expressive painterly anime illustration, refined visible brushstrokes, harmonious gold and silver palette with rich twilight violet undertones, luminous soft-edge lighting, tranquil sacred atmosphere --c 10 --ar 16:9
```
要点：侧颜特写+暖金轮廓光沿鼻梁睫毛流淌+丝绒暮紫背景，厚涂可见笔触。

### 2. 无字四格黑白漫画（结构叙事，反差收尾）
```
A complete silent four-panel newspaper comic, square page, exactly four equal square panels arranged in a 2 by 2 grid with a clean cross-shaped gutter. Same tiny round white ghost with two black eye holes, same clothesline in a windy garden. Upper left: a little ghost floats happily beside three white sheets drying on the line. Upper right: a gust blows the sheets into the air around the startled ghost. Lower left: a short old lady in an apron calmly hangs all the white shapes back up with clothespins. Lower right: wide deadpan payoff, three ordinary blank sheets and one small furious ghost with glaring eyes are pegged side by side on the clothesline, its little feet dangling. Simple high contrast pen-and-ink cartoon, bold shapes, empty white space. --ar 1:1 --no text lettering speech balloons color
```
要点：同一角色贯穿四格+前3格铺垫第4格反差收尾；--no 系列负面词保证无字无色。

### 3. 废墟图书馆场景（厚涂背景美术，低饱和诗意）
```
the vast interior of a collapsed domed grand public library overtaken by nature, shattered glass skylight framing pale overcast mist while towering mossy stone arches, vine-entangled bookshelves, and a clear shallow rainwater stream wind through a carpet of ferns and tiny white wildflowers, painterly anime background art style, smooth clean brushwork with zero sketchy lines, muted sage green, deep forest moss, cool weathered stone grey, and pale misty teal palette, quiet poetic stillness --ar 16:9
```
要点：「smooth clean brushwork with zero sketchy lines」是干净笔触的通用咒语；低饱和四色板。

### 4. 极简波普扁平矢量（--p secm3to）
```
A chic modern girl holding a vintage lemon-yellow camera up to take a snapshot, wearing a bold hot-pink floral top, electric-blue wide trousers, and bright lime boots, centered against a dark graphic night background accented by stylized pop-art blooms, clean minimalist flat vector art, razor-sharp even black ink lines, completely flat solid neon color blocks --p secm3to --ar 2:3
```
要点：razor-sharp even 黑描边 + completely flat solid 色块 + 零渐变。

### 5. 角色三视图（人设稿标准句式）
```
clean anime character design turnaround sheet on pure white background showing front view, side profile view, and rear full-body view evenly spaced, a stylish futuristic bicycle courier girl with short jet-black bob hair, bright cyan visor pushed up on her forehead, wearing an oversized coral-orange technical windbreaker, dark cargo shorts, yellow messenger crossbody bag, and chunky white-and-black trainers, crisp clean anime cel lineart and flat studio colors, no text labels --ar 16:9
```
要点：turnaround sheet + 三视角 evenly spaced + no text labels；注意配饰/对称图案跨视角仍易错，适合灵感稿。

### 6. 参考图融合（角色进新场景，防翻车三件套）
```
Wide harbor morning. ... The courier is a small full-body figure standing entirely within the lower two thirds of the picture; a broad uninterrupted band of landscape fills the upper third above her cyan visor. Her complete hair silhouette, hat crown and brim, and both shoes are clearly inside the frame. Short black bob, cyan visor, coral-orange windbreaker, yellow sling bag, charcoal cargo shorts. Scenic anime background painting with a single cel-shaded character. --ar 16:9 --niji 8 --iw 0.45 --no duplicates, panels, turnarounds, split screen, crowds, closeups
```
要点：人物收进下 2/3 留天际线、从帽顶到鞋底全入框、--iw 0.45 + --no 负面词防多人/分格/特写——这是图生图融合的防翻车核心。

### 7. 蜘蛛侠平行宇宙 2.5D（CMYK色散+半调网点）
```
extreme fisheye low-angle wide shot of an energetic teenage street-skater girl launching mid-air off a concrete rooftop ledge with dramatic foreshortened sneakers and a neon-striped skateboard tucked under one hand, ... Spider-Verse graphic 2.5D animated-feature aesthetic, bold CMYK chromatic-aberration magenta and cyan offset edges, subtle halftone dot shading, crisp bold silhouettes, electric yellow, hot magenta, turquoise cyan, and deep indigo palette, explosive kinetic energy --ar 16:9
```
要点：风格锚「Spider-Verse graphic 2.5D」+CMYK 色散错位边缘+半调网点。

### 8. 复古石版航海徽章合集（--p 多代码叠加）
```
Vintage lithograph print poster collection on textured aged cream paper featuring whimsical nautical emblems of a spouting whale, brass compass, striped lighthouse, tall sailing ship, and jaunty sailor octopus arranged in balanced print badges, bold black ink outlines with subtle halftone woodcut shading, retro brick-red, navy-cobalt, ochre-yellow, and dark-green inks --p ut4ggrn 399kqnk f6eh386 yl6shlu --ar 2:3
```
要点：做旧奶油纸+徽章合集排布+半调阴影，周边素材直接可用。

### 9. 白色巨构体·行星级尺度（V8 sref 组合 + profile 全公开）
```
<场景关键词> --ar 16:9 --chaos 20 --exp 30 --sref 1752440308 437192403 3213854184 3827426689 364269681 2533988981 627825589 1001260060 3552910216 174814473 1940968638 4173633986 1374709361 2537726996 909896426 3815336367 1412977448 2060251142 3648658859 4179632712 2822390401 747537547 2567556963 3493489734 3689676847 1213814505 2881425763 3979054814 3446795805 --profile lb7a5mz fk4wkkz mlw8g13 vljebz f33ny2 p62y4lv b5glbbp --sw 50 --stylize 1000 --weird 30 --v 8
```
要点：来源公众号「觉末丨影像实验」《Midjourney V8 风格代码实测：一组sref跑出行星级巨构美学》系列第一期（2026-03-25，原文经 Bonnie 微信检索提供）。风格关键词：白色巨构体、自然光、行星级尺度、克制的压迫感——不是赛博霓虹那类 AI 味，接近远古文明遗迹的考古影像。**30 个 sref 码 + 7 个 profile 码是一整套**：同一组码换场景关键词（月面/冰川/巨洞/丛林）跨场景风格一致性实测成立，无后期。--ar 可自己换，其余参数建议原样。这组是「抄码必须连 profile 一起抄」的正例（对应 gotchas #14：V8 起分享者的成图含其 personalization 贡献，作者公开 profile 才可复现）。

（更多配方原文见来源文章：多格条漫、场景概念、扁平拼贴、黑白时尚水墨等约 30 组中英对照全文。）

## 五、各场景模型选型表（阿真 2026-12 版）

| 场景 | 推荐 |
|---|---|
| 美感 | Midjourney V8.2 / Niji V8 |
| 高分辨率 | Kling Image 4.0 |
| 设计/PPT | GPT Image 2.6 / Nano Banana 2.1 / Seedream 5.5 |
| 人像 | Wan 2.7 Image / Qwen-Image-3.0 / Nano Banana 2.1 |
| 图片编辑 | Seedream 5.5 / Nano Banana 2.1 |
| 又快又便宜 | MiniMax H3-Image |
| 开源 | MiniMax H3-Image / Qwen-Image-2.1 / FLUX 3 Image Klein / Ming-Image-0.2-Design |

## 使用纪律

- sref/p 代码是 Midjourney 生态专属；跨引擎复用时把代码背后的**风格描述词**搬到对应引擎（ImageGen 画像见上表映射）
- 种子升级路径：本表种子 → 找/生成一张同风格真图 → Phase A 反推 → `library/cards/` 正式卡（带 assets 原图）
- 新实测代码/配方随手追加到对应小节，攒到一定量蒸馏进正式风格卡
