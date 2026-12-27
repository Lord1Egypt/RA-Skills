---
name: flat-marker-card
description: 复刻「丙烯/马克笔纯色平涂简笔画」贺卡画风并替换主体与主题背景，输出新手友好的少色无阴影彩色成图，以及带精确九宫格辅助线的配套铅笔线稿。用户要求用同一画风换主体或背景、生成纯色平涂简笔画/丙烯画/马克笔画卡片、控制颜色少无阴影方便手绘临摹、或生成带九宫格辅助线的配套线稿时使用。
version: 0.1.0
license: MIT
compatibility: "Requires python3 with Pillow and an image-generation tool that accepts 2+ reference images (<5MB each). Tested agents: Claude Code, Codex CLI, Cursor, Gemini CLI, OpenCode, OpenClaw, Hermes Agent, WorkBuddy (see references/agents.md)."
metadata:
  type: general
  author: BreadKid
---

# Flat Marker Card — 纯色平涂简笔画与九宫格线稿复刻

复刻一套「纯色块拼接、无黑边、无阴影少色配色、左上粗块字+横杠、极简几何点缀」的画风。采用 **AI 生图出底稿 + Python 程序补简单几何装饰和精确九宫格** 的两段式流程，兼顾角色造型表现力与格子/星点的横平竖直。

## 核心画风规则（除非用户明确推翻，否则不可违背）

1. **纯色平涂**：每个区域内部颜色均匀，禁止阴影、渐变、暗部弧线、内圈深色（如绿球里的深绿小圈）、嘴巴深红+粉舌头双层色（默认嘴巴=纯红一块，除非用户把粉色加进色板）。
2. **无黑边勾线**：彩色稿形状之间靠相邻色块直接分界，不加黑色描边。
3. **颜色少、对应现成颜料/马克笔**：默认 5–7 色，每色对应一支常见单支颜料或马克笔（白、红、绿、棕、橙、金等）。只有用户明确说「有深绿和浅绿 / 允许同色系深浅叠加」时，才在同一色系里用 2 个明确色阶。
4. **构图 DNA**：1:1 正方形满幅无画框；大特写主体占画面约 70–78%（用户要全身贺卡时除外）；左上角 1–5 个字母的粗块字 + 粗横杠（如 XMAS、NOEL、BOO），右端被主体轮廓自然遮挡一点；底部干净无字符。
5. **背景极简**：默认用大块纯色分区 + 简单圆点/圆雪球 + 简单几何图形（树、山坡、星）。复杂雪花、细叶冬青等难涂图案默认简化或去掉，用户点名要再加。
6. **填色交付图自带编号色卡条**：最终交付的彩色成图文件底部必须带一条「丙烯颜料色块列表 + 叠色顺序编号」色卡带（用脚本 `swatches` 子命令生成，上方方形画作保持 1:1 原样不动，画布向下延长约 450px）。色块左上角的数字 1..N **就是叠色先后顺序**——只有丙烯颜料不透明、能盖住下层，才需要按顺序叠色（马克笔/水彩透明，顺序无意义）；并在正文同步给出对应步骤的叠色说明。线稿文件保持纯方形画面，不拼色卡带。

## 资源位置（相对 SKILL.md 所在目录）

`<SKILL_DIR>` = 本 SKILL.md 所在目录的绝对路径；`<工作区>` = 本次会话的临时/输出目录（系统 temp 或用户指定目录），下文所有中间产物都放这里。

- `references/prompts.md`：完整彩色底图、线稿底图、局部修正 Prompt 模板与配色方案表，**使用前读取**。
- `references/agents.md`：**Agent 适配表**——Claude Code / Codex / Cursor / Gemini CLI / OpenCode / OpenClaw / Hermes / WorkBuddy 各自的生图、看图、交付工具名和 skill 安装位置。第一次在某 Agent 里跑本 skill 时先读这张表。
- `assets/default_full.jpg`：**默认母图（1920×1920）**：风妖精圣诞款（左上 XMAS+横杠、红天空、金四芒星与金圆点、白圆雪球、两侧双绿山坡圣诞树带金顶星和棕树干、底部白雪地）。当用户未指定主体或背景时作为默认基准。
- `assets/style_ref_color.jpg`：内置彩色画风参考图（构图、色块、字版式参考，1200px 级 JPG，生图时作为画风参考输入）。
- `assets/style_ref_line.jpg`：内置铅笔线稿参考图（无红格子的干净线稿参考）。
- `scripts/postprocess.py`：确定性后处理脚本（依赖 `python3` + `Pillow`；子命令 `prep` / `decorate` / `grid` / `swatches`）。

## 标准工作流程

### 1. 参数确认与默认母图替换规则（缺啥补啥，指哪换哪）
**用户没有给到新主体或新背景时，不追问、不卡住，直接默认使用内置母图 `assets/default_full.jpg`；只给其中一项时只替换那一项，另一项保持默认。**

| 用户输入情况 | 主体处理 | 背景与左上字处理 | 执行路径 |
|---|---|---|---|
| **主体、背景都没给**（如只说「用 skill 画一张」） | 默认风妖精（母图原角色） | 默认圣诞背景 + `XMAS` | **直接用 `default_full.jpg` 转 PNG 存为 `<工作区>/color_final_square.png`**（零生图积分、画面完全一致），跳到第 4 步生成线稿 → 第 5 步色卡条。色卡直接用下方默认 7 色列表 |
| **只给了新主体**（图或描述） | 换成用户主体（保持用户固有特征） | 保留默认圣诞背景（红底、金四芒星/金点、白圆球、圣诞树山坡、白雪地）+ 默认 `XMAS`（除非用户指定字） | 走图生图局部替换 Prompt（见 `references/prompts.md` 第六节） |
| **只给了新背景**（主题或参考图） | 保留默认风妖精主体造型和固有配色 | 换成用户指定背景主题与色板，左上字按主题配通用短词 | 走图生图局部替换 Prompt（见 `references/prompts.md` 第六节） |
| **主体、背景都给了** | 用户主体 | 用户背景 | 走第 2 步标准全新生图流程 |

- **全默认路径的默认 7 色色卡（已按叠色顺序 1→7 排好，直接用）**：
  `--swatches "圣诞红:#C8292E;松绿:#227944;草绿:#579B2B;焦糖棕:#B57C47;橙色:#F28A1D;奶油白:#FCEBC9;芥末金:#D89F2C"`
  建议搭配 `--note "丙烯颜料不透明可覆盖，按 1→7 顺序叠色；白鬃毛和白字盖红底要薄涂2-3遍、每层干透再叠；金圆点和四芒星最后点上去"`。
- **主体特征描述（默认风妖精，局部替换背景或线稿 Prompt 里直接引用）**：奶白色大棉花云朵状蓬松鬃毛包裹小焦糖棕圆脸，两侧草绿色弯角并各带一颗草绿圆球，橙色椭圆眼睛带奶油白高光点，纯红色开心张嘴（无粉舌头），白色蓬松围脖，两只棕色短手向上举起，下方小棕身体。
- 若用户给了颜料/马克笔颜色限制（如只有一套绿、或特别指定金色），优先遵守用户限制并同步调整色卡。
- 用户提到星星点缀但未指明角数时，默认用**四芒星（✦）**（与本画风一致），用户明确说五角星才用五角星；格子密度默认 **3×3 九宫格**，交付范围默认**填色 + 线稿两张都要**。

### 2. 制定色板并生成彩色底图（全默认路径可跳过本节直接到第 4 步）
1. 按 `references/prompts.md` 选定 5–7 色 HEX 与「颜色 → 部位」映射。
2. 若用户给了大尺寸参考图，先用脚本压成小于 4.5MB 的 JPG（生图工具的参考图超过 5MB 会直接报错）：
   ```bash
   python3 <SKILL_DIR>/scripts/postprocess.py prep --input <参考图路径> --out-dir <工作区>
   ```
   输出 `REF_JPG` 和 `PREVIEW`（1200px 预览图，供查看——2048px PNG 直接看常报 Image too large）。
3. 调用**图像生成工具**（硬要求：≥2 张参考图输入、单张 <5MB、1:1 输出）。各 Agent 对应的工具名见 `references/agents.md` 第一节——Claude Code / Codex / Cursor 走 MCP `generate_image`，Gemini CLI 用 nanobanana 扩展 `/edit`，OpenCode 内置 `generate_image`，OpenClaw 内置 `image_generate`，Hermes 用 `tool_search` 加载生图 MCP，WorkBuddy 用 `ImageGen`：
   - `images`: `[<压缩后的主体参考图>, <SKILL_DIR>/assets/style_ref_color.jpg]`（用户也指定了背景参考图则一并放入并在 prompt 说明每张图角色）。
   - `aspect_ratio`: `"1:1"`，输出到 `<工作区>`，文件名用简短英文名。
   - `prompt`: 用 `references/prompts.md` 的彩色底图模板填入色板、主体、背景、`{{CORNER_TEXT}}` 和 STYLE DNA。
4. 生成底图的 1200px JPG 预览并查看（Claude Code/Codex/Cursor 用 `Read`，Gemini CLI/OpenCode 用 `read`，OpenClaw 用 `view_image`，Hermes 用 `vision_analyze`，WorkBuddy 用 `ViewImage`——详见 `references/agents.md` 第二节），重点排查：
   - 字有没有抄成参考图上的别的词（AI 常把参考图里的 MEOWTH 抄成 MEOWTS）。
   - 有没有偷偷加阴影、绿球内圈、粉色舌头、额外颜色。
   - 背景元素是不是太复杂或超出了用户允许的区域。
   发现小问题用 `references/prompts.md` 第五节的局部修正 Prompt 再编辑一次（同样注意输入图 <5MB）。

### 3. 程序补画简单装饰（输出到 <工作区> 的方形干净成图，暂不拼色卡）
不要在 AI 阶段硬塞大量星星圆点（数量位置不可控）。先看干净底图的预览图，找出空白区域的 **0–1000 归一化坐标**（`nx=0..1000` 对应左到右，`ny=0..1000` 对应上到下），再调脚本，输出到 `<工作区>/color_final_square.png` 作为唯一「方形标准画面」：

```bash
# 四芒星用 --star-points 4（默认），五角星用 --star-points 5
# --star-color 支持 "#D89F2C" 或 "sample@nx,ny"（从画面已有金点吸取同色，推荐）
# 若不需要加装饰，则直接把修正后的彩色底图复制/另存为 <工作区>/color_final_square.png
python3 <SKILL_DIR>/scripts/postprocess.py decorate \
  --input <彩色底图.png> --output <工作区>/color_final_square.png \
  --star-points 4 --stars "654,46,22,4;754,85,18,-6" --star-color "sample@666,110" \
  --dots "480,40,7;520,58,5" --dot-color "#F5EFE0"
```

- 用 `prep` 生成它的预览和 `<4.5MB` 参考 JPG，并查看预览确认装饰有没有压到字、主体或已有圆球；压到了改坐标重跑（此步零积分消耗）。
- **保留这份 `<工作区>/color_final_square.png`**：下一步线稿和最后一步色卡条都从它生成。

### 4. 生成配套线稿底稿 + 程序画精确九宫格（先于色卡条执行）
1. 用 `prep` 把 `<工作区>/color_final_square.png`（**不带底部色卡条的方形画面**）转成 `<4.5MB` JPG。若担心 AI 自己画走样星星，也可从未加装饰的彩色底图转线稿、星星全交给 `grid --stars` 画。
2. 调用**图像生成工具**（同第 2 步，`images` 换成线稿参考图；工具名按 `references/agents.md` 第一节）：
   - `images`: `[<方形彩色图JPG>, <SKILL_DIR>/assets/style_ref_line.jpg]`
   - `aspect_ratio`: `"1:1"`，`output_dir`: `<工作区>`
   - `prompt`: `references/prompts.md` 的铅笔线稿底图模板（已禁止 AI 画格子）。
3. 用 `grid` 子命令给线稿画精确九宫格，并同步画上和成图位置完全一致的空心星轮廓：
   ```bash
   python3 <SKILL_DIR>/scripts/postprocess.py grid \
     --input <线稿底图.png> --output <工作区>/成品_线稿.jpg \
     --grid-n 3 --grid-color "#BA3E34" --star-points 4 \
     --stars "654,46,22,4;754,85,18,-6" \
     --preview <工作区>/line_final_preview.jpg --max-kb 400
   ```
   - 不需要线稿上的星星轮廓时不传 `--stars`；不要九宫格时传 `--grid-n 0`（或换 `--grid-n 6` 出六等分格）。
   - `grid` 输出就是最终交付文件（`.jpg` 有体积预算、`.png` 无损原尺寸），同时 `--preview` 生成小图供检查。
4. 查看 `--preview` 确认线稿干净、格子笔直、星星轮廓位置与彩色稿对应。

### 5. 给填色图拼编号色卡条（`swatches`）并交付
1. 先按「叠色顺序」给所有用色排 1..N，再用 `swatches` 把色卡条拼到 `<工作区>/color_final_square.png` 下方，直接输出为最终填色交付文件：
   ```bash
   python3 <SKILL_DIR>/scripts/postprocess.py swatches \
     --input <工作区>/color_final_square.png --output <工作区>/成品_填色.jpg \
     --swatches "圣诞红:#C8292E;松绿:#227944;草绿:#579B2B;焦糖棕:#B57C47;橙色:#F28A1D;奶油白:#FCEBC9;芥末金:#D89F2C" \
     --note "丙烯颜料不透明可覆盖，按 1→7 顺序叠色；白鬃毛和白字盖红底要薄涂2-3遍、每层干透再叠；金圆点和四芒星最后点上去" \
     --preview <工作区>/swatch_preview.jpg --max-kb 400
   ```
   （示例为默认母图的 7 色；换了主体/背景就按本图实际色板 + 下方排序规则重写 `--swatches`。）
   - **语言跟随用户**：用户全程用英文交互（或明确要英文版）时，色卡条的全部文案切英文——`--lang en` 让标题/默认提示变英文，**`--swatches` 的颜色短名也要换成英文**（如 `Christmas Red:#C8292E;Pine Green:#227944;...`），`--note` 同样写英文（丙烯叠色提醒：White over red needs 2–3 thin coats, let each layer dry; gold dots and stars last）。正文给的叠色步骤说明也用英文。用户中英混输或只夹英文单词（如 "XMAS"）时保持中文。英文 note 比中文长，脚本会自动换行并把色卡带往下撑高一行，方形画面不受影响。
   - **输出体积控制**：三个出图子命令都接受 `--max-px`（长边像素上限，默认 1600，`0` = 不限）和 `--max-kb`（字节预算）。**输出 `.jpg` 时 `--max-kb` 是硬约束**（自动降质量到 q40 为止）；输出 `.png` 时只警告不缩——这个画风的纸纹 + 1–2px 网格线经不起量化，PNG 缩到 1200px 以下线稿就不能用了。要小文件就把扩展名改成 `.jpg`（1600px 填色图约 250KB、线稿约 240KB，比 PNG 小 5–6 倍，打印 A4 够用）；要无损留 `.png`。
   - `--swatches` 格式为 `"颜色短名:#HEX;..."`（中文短名控制在 3–4 字，如 `圣诞红`、`奶白`、`浅叶绿`），**书写顺序就是上色顺序 1→N**，顺序绝不能乱排成按明度或随意顺序。
   - 用 `--note` 可针对当前画作写一句针对性提示（例如某色透底需两遍薄涂），不传则用默认通用提示。中文由脚本自动调用系统字体渲染。
   - 跑完查看 `--preview` 确认色卡在底部、没有遮挡画面、白块有边框可见。
2. **色卡排序规则（= 对应图片的叠色顺序）**：
   - `1` = 面积最大的背景色（天空/墙面底色）
   - `2` = 中景与地面色（山坡、草地、远树底色；若树木有两种绿，先铺深绿山坡/后排树，浅绿前排树列在相邻顺位并注明先干后叠）
   - 中间顺位 = 主体基础大色块（身体主色）→ 局部色块与五官（耳尖/背纹、脸颊、嘴巴、眼睛主色）
   - 倒数第 2 = 奶油白/白色（白字、白圆球、高光；若主体本身大面积白色如白鬃毛直接盖在彩色底上，也把白放在靠后位置，并在 `--note` 和正文提醒「白盖红/蓝薄涂 2–3 遍、每层干透」）
   - 最后 1 = 点缀金/最亮色（金圆点、四芒星最后点）
   - 若某颜色分散在两个步骤（如棕色既画树干又画耳尖），归入较后的局部色块顺位统一画（树干留到该步补），并在正文写清。
3. **绝不覆盖或修改用户原始参考文件**；最终交付默认命名 `成品_填色.jpg`（已带色卡条）、`成品_线稿.jpg`（纯线稿+九宫格），要无损就改 `.png`，若用户指定名字按用户指定。中间文件留在 `<工作区>`。
4. 把两张成品交付给用户（CLI 类 Agent 在回复里给绝对路径，OpenClaw 用 `message(action="send", media=路径)`，WorkBuddy 用 `present_files`——见 `references/agents.md` 第三节），并在正文给出：**对应这张图的叠色顺序说明**（按色卡编号 1→N 写清每一步画哪些部位、哪几个颜色透底需要薄涂两遍及干透等待，呼应「少加水、干透再叠」原则）。

## 常见坑与处理（实战经验沉淀）

| 坑 | 原因 | 处理方式 |
|---|---|---|
| 生图工具报错 `Image exceeds the 5242880-byte size limit` | 参考图输入上限 5MB，2048px PNG 常 6MB+ | 先跑 `prep` 或 `sips -s format jpeg -s formatOptions 92` 转成 JPG 再传 |
| 看预览报 `Image too large — omitted` | 2048px 大图压缩后仍超限 | 一律先看脚本/`sips` 生成的 1200px JPEG 预览 |
| 当前 Agent 没有生图工具 | Claude Code / Codex / Cursor 默认不带，要挂 MCP | 按 `references/agents.md` 第一节挂一个参考图生图 MCP；挂不了就告诉用户只能纯文字出图，不要硬编工具名 |
| MCP 生图工具不认本地路径 | 多数 MCP 只吃 http(s) 或 `data:` URL | 把 `prep` 输出的 JPG 转成 base64 `data:` URL 传入，或用支持本地路径的 `image-generation-mcp` |
| 四角星画成五角星 | 容易默认成五角星 | 用户说「星星」不确定时确认一次；四芒星脚本用 `--star-points 4` |
| PIL 直接画凹多边形有细碎白线/毛刺 | 底层扫描线填充对亚像素凹角不稳定 | 脚本已用 4 倍超采样 mask + LANCZOS 缩放，直接调用脚本即可，勿手写裸 `polygon` |
| AI 画九宫格歪斜或不等分 | 模型空间等分能力弱 | 永远让 AI 别画格子，由 `grid` 在 1/N 处画精确直线 |
| 用户说「红色背景里去掉圣诞树」却把所有树删了 | 未区分红底区域树和山坡区域树 | 局部编辑 Prompt 里明确写出 `REMOVE` 哪些、`KEEP` 保留哪些 |
| 纯文字生图报 `CONTENT_REJECTED` 内容审核拦截 | 商标/IP 角色名或同名文字（如 Pikachu）触发审核（不扣积分） | 改用纯外观特征描述（如「圆胖黄色长耳卡通动物、红圆脸蛋、耳尖深棕」）+ 用户提供的主体参考图；左上块字换通用短词（如 YAY），不重复相同内容硬试 |
| 角色下巴/脖子多出一条深色弧线 | 模型习惯把头部和身体分层加阴影 | 在修正 Prompt 中明确「头、脖、身同一黄色整体，去掉 chin/neck 分隔线与暗弧」 |
| 线稿里把底部色卡带也画进去了 | 把拼好色卡条的成图传给了线稿生图 | 线稿必须用 `<工作区>/color_final_square.png`（未拼色卡的方形图）作输入；色卡条只在最后 `swatches` 步骤拼接 |
| 色卡条中文变成方框（豆腐块） | 系统没有 CJK 字体，脚本回退到 Pillow 默认字体 | macOS/Windows 自带中文字体可直接用；Linux 需安装 Noto Sans CJK 或文泉驿（`fc-list :lang=zh` 验证） |
