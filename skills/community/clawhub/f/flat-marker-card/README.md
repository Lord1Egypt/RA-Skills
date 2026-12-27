# flat-marker-card

[English](README.en.md) | **简体中文**

用 AI 生图 + 确定性 Python 后处理，复刻一套「丙烯/马克笔纯色平涂简笔画」贺卡画风，并输出两张配套交付物：

1. **成品_填色.jpg** — 1:1 纯色平涂彩色成图（5–7 色、无黑边、无阴影），底部自动拼接**丙烯颜料编号色卡条**，色块上的 1→N 就是叠色先后顺序（丙烯不透明能盖住下层，所以顺序有意义）
2. **成品_线稿.jpg** — 同一画面的铅笔线稿，叠加**精确九宫格**辅助线，方便新手起型临摹

内置一张默认圣诞母图（风妖精 + XMAS），用户不指定主体/背景时零生图直接出图；指定了就按「指哪换哪」规则只替换对应部分。

## 效果

| 成品_填色（带色卡条） | 成品_线稿（九宫格） |
|---|---|
| ![成品_填色](docs/成品_填色.jpg) | ![成品_线稿](docs/成品_线稿.jpg) |

左：1:1 方形画面 + 底部丙烯颜料编号色卡条（1→7 即叠色顺序）。右：铅笔线稿画风参考（`assets/style_ref_line.jpg`）叠加红色 3×3 精确九宫格——实际交付的线稿由 AI 按彩色成图转绘，再用同一 `grid` 命令画格子。

## 安装

```bash
# 通用（Claude Code / Codex / Cursor / OpenCode / Gemini CLI / OpenClaw / Hermes 等所有支持 SKILL.md 的 Agent）
npx skills add BreadKid/flat-marker-card
```

或手动把本目录放到 Agent 的 skills 目录（各 Agent 的具体位置见下表）。

## 支持的 Agent

| Agent | 生图 | 看图 | 安装位置 |
|---|---|---|---|
| Claude Code | 挂 MCP（OpenRouter / image-gen-mcp 等） | `Read` | `~/.claude/skills/` |
| Codex CLI | 挂 MCP `generate_image` | `Read` | `~/.codex/skills/` |
| Cursor | 挂 MCP | `Read` | `.cursor/skills/` 或 `~/.cursor/skills/` |
| Gemini CLI | nanobanana 扩展 `/edit` | `read_file` / `@路径` | `~/.gemini/skills/` |
| OpenCode | 内置 `generate_image` | `read` | `~/.config/opencode/skills/` |
| OpenClaw | 内置 `image_generate`（配 `mediaModels.image` + provider key） | `view_image` | `~/.openclaw/workspace/skills/` 或 `~/.openclaw/skills/` |
| Hermes Agent | `tool_search` 加载生图 MCP | `vision_analyze` | `~/.hermes/skills/` |
| WorkBuddy | `ImageGen` | `ViewImage` | `~/.workbuddy/skills/` |

详细工具名和参数见 `references/agents.md`。

## 依赖

- `python3` + `Pillow`（`pip install pillow`）
- Agent 需要一个**支持多张参考图输入**的图像生成工具（上表任一；Claude Code / Codex / Cursor 默认不带，需挂 MCP），单张参考图需 < 5MB
- 色卡条中文渲染需要系统有 CJK 字体（macOS / Windows 自带；Linux 装 `Noto Sans CJK` 或文泉驿）

## 工作流（SKILL.md 里是完整版）

```
参考图 → prep（压到 <4.5MB） → 生图工具出彩色底图 → 检查字/阴影/色数
       → decorate（程序补四芒星、圆点） → color_final_square.png
       → prep → 生图工具出线稿 → grid（画精确九宫格 + 空心星）
       → swatches（拼编号色卡条） → 成品_填色.png
```

格子、星星、色卡全由 `scripts/postprocess.py` 画，AI 只负责造型——避免模型画歪格子和多加阴影。

## 脚本子命令

```bash
python3 scripts/postprocess.py prep      --input <图> [--out-dir <dir>]        # 压 JPG + 1200px 预览
python3 scripts/postprocess.py decorate  --input <图> --output <图> --stars "nx,ny,r,rot;..." --star-color "#D89F2C|sample@nx,ny" [--dots ...]
python3 scripts/postprocess.py grid      --input <线稿> --output <图> --grid-n 3 [--stars ...] [--preview <jpg>]
python3 scripts/postprocess.py swatches  --input <方形图> --output <图> --swatches "红:#C8292E;绿:#227944;..." [--note "..."] [--lang zh|en] [--preview <jpg>]
```

坐标都是 0–1000 归一化，`--swatches` 的书写顺序就是上色顺序。

**语言**：`--lang en` 把色卡条标题和默认提示切成英文；配合英文的 `--swatches` 名称和 `--note` 就是整条英文色卡。SKILL.md 里的规则是：用户全程英文交互时 Agent 自动切英文，中英混输保持中文。英文文案更长，脚本会自动换行并把色卡带撑高。

**体积控制**：`decorate` / `grid` / `swatches` 都接受 `--max-px`（长边像素上限，默认 1600）和 `--max-kb`。输出 `.jpg` 时 `--max-kb` 是硬预算（自动降质量）；输出 `.png` 时只警告不缩——这个画风的纸纹和 1–2px 网格线经不起量化。1600px 的 JPG 约 250KB，PNG 约 1.2MB，打印 A4 都够用。

## License

MIT
