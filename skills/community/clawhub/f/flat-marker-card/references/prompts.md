# Prompt 模板库（纯色平涂简笔画 + 配套线稿）

## 一、画风 DNA（写进每次生图 Prompt 的固定核心）

无论换什么主体和背景，这段规则保持不变（可直接拼接进英文 Prompt）：

```text
STYLE: Hand-painted matte acrylic / marker flat-color illustration on lightly textured cotton paper or canvas (丙烯/马克笔简笔画风), visible subtle paper/canvas texture but UNIFORM color inside each region. Bold simplified flat color blocks, cute chunky rounded shapes with NO black outlines and NO dark contour lines — shapes separated purely by adjacent flat color blocks. Pure 2D flat color fills: NO shading, NO gradients, NO drop shadows, NO inner darker rings/shadow arcs on rounded parts, NO 3D volume. Every color region is completely flat and even inside its boundary so a beginner with a small set of single-tube paints or single-color markers can copy it. Full-bleed square artwork (1:1), no frame, no easel, no watermark.
```

## 二、色板制定规则（先定色，再生图）

1. 先问/推断用户手上可用的颜色与笔的类型（丙烯颜料 / 马克笔），约束每种颜色对应一支现成色，不依赖调色混色。
2. 默认控制在 **5–7 个颜色**（新手友好区间）；只有用户明确说「我有深绿浅绿 / 可以同色深浅叠加」时，才给同一色系分配 2 个明确色阶，并在 Prompt 里写清哪两个区域用哪个色。
3. 常用色名与 HEX 参考（Prompt 里同时写颜色名 + HEX，模型执行更稳）：
   - 钛白/奶油白 Cream white `#F5EFE0`（鬃毛/肚皮、雪地、字、圆球）
   - 圣诞红/朱红 Christmas red `#C8292E`（天空、嘴巴、屋顶）
   - 赭石棕/焦糖棕 Caramel brown `#B57C47`（脸/身体/树干）
   - 橘黄 Orange `#F28A1D`（眼睛/南瓜）
   - 金色/芥末金 Mustard gold `#D89F2C`（星星、金点）
   - 绿色系（按用户手上的笔选 1–2 阶）：松绿 Pine green `#227944`、草绿 Grass green `#579B2B`、叶绿 Leaf green `#4C9A45`、浅叶绿 Light green `#5E9E4E`
   （以上前 5 色 + 松绿/草绿 = 内置母图 `default_full.jpg` 的默认 7 色实测值）
   - 主题扩展色示例：
     - 海洋风：海盐蓝 `#3E88B8` + 深海军蓝 `#25527A` + 珊瑚橙 `#F2794B` + 奶油白 `#F5EFE0` + 沙滩棕 `#C49A6C`
     - 万圣节：南瓜橙 `#EC7B23` + 午夜紫 `#4A3268` + 奶油黄 `#F6D35A` + 墨黑棕 `#33272B`（少面积点缀）+ 白 `#F5EFE0`
     - 春日樱花：樱粉 `#F4A7B9` + 鼠尾草绿 `#8FBF8F` + 天蓝 `#9BCBE8` + 奶油白 `#F7F2E7` + 暖棕 `#B58463`
     - 太空星球：深靛蓝 `#2D3561` + 星雾紫 `#7B62A8` + 芥末黄 `#E8BD42` + 薄荷青 `#6FC3B8` + 奶油白 `#F5EFE0`

## 三、彩色底图 Prompt 模板

占位符：`{{SUBJECT_DESC}}`（主体特征描述）、`{{PALETTE_LIST}}`（按编号列出颜色名+HEX+用途映射）、`{{BG_DESC}}`（背景色块分区与极简装饰）、`{{CORNER_TEXT}}`（左上角粗块字母，1–5 个字母最稳，如 XMAS、NOEL、HAPPY、BOO）、`{{CHAR_REF_NOTE}}`（若有主体参考图：写 image N 是主体参考，严格保留配色和特征）。

```text
Create a brand-new square hand-painted acrylic/marker illustration. {{CHAR_REF_NOTE}} Reference composition and flat painting technique from the style reference image (assets/style_ref_color.jpg), replacing its character and background palette completely.

SUBJECT (keep exact identity and signature features of the subject, redrawn as chunky simplified flat shapes): {{SUBJECT_DESC}}

STRICT FLAT PALETTE — use ONLY these exact flat colors, each as ONE single uniform tone with NO lighter or darker versions (unless explicitly listed below as two separate colors): {{PALETTE_LIST}}. Map facial mouth interior to the background/accent red (ONE solid mouth shape — NO separate dark crimson inner mouth, NO pink tongue unless pink is explicitly in palette). Map eyes to ONE bright oval color with a tiny white highlight dot.

COMPOSITION: Big close-up portrait echoing the style reference — main subject fills about 70–78% of the square, centered slightly low. Top-left: chunky hand-painted cream-white block letters "{{CORNER_TEXT}}" with a thick cream-white horizontal underline bar beneath them, right end partially overlapped by the subject's outline. Bottom-left and bottom-right corners: clean and free of any text or geometric letter-like marks.

BACKGROUND & SIMPLE DECORATIONS: {{BG_DESC}}. Use ONLY simple geometric motifs (round dots / snowballs, simple 4-point stars or simple geometric silhouettes specified) with clean spacing and no clutter. No complex lace-like snowflakes, no detailed leaves/holly, no fine line patterns.

IMPORTANT ON TEXT & DECORATION PLACEMENT: Do NOT copy any text from the style reference (such as character names). Only render "{{CORNER_TEXT}}" once. Simple dots may be sparse; extra decorative stars will be added programmatically afterwards, so leave a few open clean background areas. DO NOT draw any grid lines.

{{STYLE_DNA}}
```

全身贺卡变体（用户要大场景/全身时）：把 `Big close-up portrait` 段替换为「Chibi full-body character standing in center-lower area with simple curved ground band, background divided into 2–3 bold flat zones, corner text at top-left」，其余约束不变。

## 四、铅笔线稿底图 Prompt 模板（AI 出轮廓，程序画格子）

- 输入图：image 1 = 最终彩色成图（先经脚本转成 <4.5MB JPG）；image 2 = `assets/style_ref_line.jpg`（无九宫格的干净铅笔线稿参考）。
- 关键：Prompt 里必须禁止 AI 画格子线，格子由程序画。

```text
Convert image 1 into a very clean, simple hand-drawn graphite pencil outline drawing on plain off-white paper, matching the clean contour line quality of image 2. For a beginner tracing and filling flat color blocks, keep lines MINIMAL and draw ONLY true color boundaries from image 1.

COMPOSITION (match image 1 positions and proportions):
- Top-left chunky block letters "{{CORNER_TEXT}}" as clean letter outlines with unfilled interiors, plus the horizontal underline bar outline.
- Plain circle outlines for round background dots; simple outlines for specified geometric decorations (keep simple, no extra detail).
- Main character: outer silhouette contour with signature bumps/tufts, ONE main inner feature outline (e.g. bangs puff or belly patch), simple geometric inner feature outlines (ovals/circles for eyes with tiny highlight oval, ONE simple mouth outline, round cheek/ear pom-pom circles with NO inner rings, NO shadow arcs). Draw scalloped collar outline if present, limb and body outlines down to bottom.
- Background boundaries: smooth hill/horizon/ground curves and clear outlines of simple background props; where two colored objects overlap, draw the short visible boundary line between them so different colors can be colored separately. Do NOT draw hidden lines inside a single-color shape.

STYLE RULES: dark graphite pencil outlines of consistent medium line weight on clean plain white / very light paper texture. NO color, NO shading, NO hatching, NO gray wash, NO solid black fills, NO extra inner detail lines — all enclosed interiors stay clean paper-white. Do NOT draw any grid lines, no ruler lines, no crosshairs. Full-bleed square image, no frame, no border, no watermark.
```

## 五、局部修正 Prompt（模型常犯小错的兜底）

1. **左上角字抄错（如抄成参考图角色英文名）**
   - Prompt：`Only change the large block letters at the top-left corner: replace the current text with the exact letters "{{CORNER_TEXT}}", keeping the same hand-painted cream-white chunky block letter style and the thick underline bar below it. Everything else in image 1 must stay completely unchanged. No other text anywhere.`
2. **局部多出了阴影/第二种深浅色**
   - Prompt 指明区域：`Fill [区域名] as ONE single solid [颜色名] flat color — remove all inner darker shading arcs, inner rings, gradients and shadow lines inside it, keeping the surrounding regions and composition unchanged.`
3. **要去掉某区域元素（如红天空里的圣诞树）**
   - 明确写 `REMOVE` 的对象和位置、`FILL` 用周围什么纯色补齐、`KEEP` 保留哪些区域的对象（例如「山坡上的树保留，只去红天空里的树」）。

## 六、默认母图（assets/default_full.jpg）与局部替换 Prompt

当只替换一项时，把 `default_full.jpg`（超 5MB 则先用 `prep` 转 JPG）传给模型：

### A. 只换主体，保留默认圣诞背景
- 输入图：有主体参考图时 `[新主体参考图, assets/default_full.jpg]`（image 1=新主体，image 2=默认画面）；无主体参考图时仅 `[assets/default_full.jpg]`（image 1=默认画面）。
- 核心 Prompt 片段（拼在画风 DNA 前，REF_IDX 填默认图序号）：
```text
Image 1 is the NEW main character reference: {{SUBJECT_DESC}}. Image {{REF_IDX}} is the default Christmas artwork.
STRICTLY KEEP the background and layout of Image {{REF_IDX}} unchanged in structure and flat palette: Christmas red sky, gold 4-point stars and gold round dots, cream-white round snowballs, green rolling hills on left and right with tiered Christmas trees (green foliage tiers, small gold star toppers, brown trunks down to snow), cream-white snow ground along the bottom, and top-left chunky letters "{{CORNER_TEXT}}" (default "XMAS") with underline bar.
REPLACE ONLY the central fluffy white-mane character with the new character {{SUBJECT_DESC}}, drawn in the EXACT SAME flat solid-color, no-black-outline, no-shading style and close-up scale (about 70-75% of frame). Keep the character's signature colors from the allowed palette; NO shading, NO gradients, NO inner darker rings, mouth in ONE solid color. Clean bottom corners without text. Do NOT draw grid lines.
```

### B. 只换背景，保留默认风妖精主体
- 输入图：`[assets/default_full.jpg]`（若用户给了背景参考图则放 image 2 并在 Prompt 里说明）。
- 核心 Prompt 片段：
```text
Image 1 is the default artwork. KEEP the central character EXACTLY unchanged in design, pose, placement and flat colors: cute mascot with fluffy cream-white cloud mane, small caramel-brown face and body, two grass-green curved side horns with solid grass-green round pom-pom circles (NO darker inner circles), orange oval eyes with cream-white highlight dots, happy open mouth in ONE single solid red (NO pink tongue), fluffy white neck collar, raised brown arms. Also KEEP top-left chunky letters "{{CORNER_TEXT}}" (default "XMAS") and its thick underline bar.
REPLACE ONLY the background behind and around the character with the new theme: {{BG_DESC}}. Use ONLY the specified flat palette colors, simple bold geometric shapes and minimal round dots/simple motifs — no fine complex details, no snowflakes unless requested, no text in corners other than "{{CORNER_TEXT}}". Pure flat color blocks, NO shading, NO gradients, NO black outlines.
```
