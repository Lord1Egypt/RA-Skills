# Cinema Slides

`cinema-slides` builds one-take, interactive 3D WebGL presentations in a single self-contained HTML file. Physical lighting and camera grammar carry the viewer from act to act. A procedural Web Audio orchestra generates the score in the browser. Playback requires no external assets or CDN. Automated Chromium Dailies capture scenes and transitions for review.

`cinema-slides` 将一镜到底的交互式 3D WebGL 演示打包为单个 HTML 文件。物理光照和镜头语言串联各幕，Web Audio 在浏览器中实时合成管弦配乐，播放无需外部素材或 CDN。Chromium 自动审片工具可采集场景与转场画面，供逐幕检查。

## Featured live demo / 在线演示

**[The Last Invention /《最后的发明》](https://last-invention.vercel.app)**

All nine acts run from one self-contained HTML file built and verified with Cinema Slides. 全作共九幕，收录在单个 HTML 文件中，使用本技能制作并验证。

## Installation / 安装

```sh
npx skills add liusheng22/skills --skill cinema-slides
```

In the live demo, press `?` to copy the same command. 在线演示中按 `?` 可复制同一条安装命令。 [Open the demo's install panel / 打开在线安装面板](https://last-invention.vercel.app/?install)

For manual installation, copy the entire `skills/cinema-slides` directory from this repository to the destination your agent reads. 手动安装时，将仓库中的整个 `skills/cinema-slides` 目录复制到对应位置。

| Agent / 智能体 | Destination / 目标目录 |
| --- | --- |
| Antigravity (`agy`) | `~/.gemini/config/skills/cinema-slides` |
| Codex CLI | `~/.codex/skills/cinema-slides` |
| Claude Code | `~/.claude/skills/cinema-slides` |
| Codex CLI, Claude Code, or other agents configured to read shared skills / 已配置共享技能目录的 Codex CLI、Claude Code 或其他智能体 | `~/.agents/skills/cinema-slides` |

## Local QA / 本地验证

Run these commands from the skill directory, replacing `path/to/deck.html` with your presentation file. 在技能目录中运行以下命令，并将 `path/to/deck.html` 替换为演示文件的路径。

**Static audit / 静态检查** — Node.js checks the HTML and inline script syntax with no extra packages. 只需 Node.js 即可检查 HTML 结构和内联脚本语法。

```sh
node scripts/verify-deck.mjs path/to/deck.html
```

**Chromium Dailies / 浏览器审片** — Use Node.js 22+ and a local Chromium or Chrome installation to capture chapter frames, transitions, and a portrait view. 需要 Node.js 22 或以上版本，并在本机安装 Chromium 或 Chrome，可采集各幕画面、转场和竖屏视图。

```sh
node scripts/verify-deck.mjs path/to/deck.html --browser
```

## Directory contents / 目录内容

| Path / 路径 | Contents / 内容 |
| --- | --- |
| [SKILL.md](./SKILL.md) | Storyboard workflow and four cinema laws / 分镜设计流程与四条创作准则 |
| `references/` | Seven guides covering dramaturgy, camera work, 3D staging, transitions, audio, and QA / 七篇指南，涵盖叙事、运镜、三维场景、转场、声音与审片 |
| `templates/` | Self-contained WebGL engine / 单文件 WebGL 引擎模板 · [deck-starter.html](./templates/deck-starter.html) |
| `scripts/` | Static and browser audits / 静态检查与浏览器审片 · [verify-deck.mjs](./scripts/verify-deck.mjs) |
