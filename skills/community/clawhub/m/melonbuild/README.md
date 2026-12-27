# MelonBuild

Figma-to-code CLI toolchain and Skill for AI coding agents. Compiles Figma designs into structured AST and raw assets to produce production-ready frontend code—delivering ultra-high fidelity across layouts, styles, icons, modals, and interaction states, from single components to 100+ screen, multi-hundred-MB canvases.

Website: [melonbuild.com](https://www.melonbuild.com) · [Quick Start](https://www.melonbuild.com/docs) · [中文说明](#中文)

## Examples

Real multi-screen Figma canvases converted directly into interactive apps with MelonBuild:

### 1. Shiwu Store — [Open Live Interactive Preview →](https://www.melonbuild.com/bench-5aba3c7e1dd53bb9/design-1/r6-melonbuild/#/home)

| Full Figma Canvas | Generated Interactive App |
| :---: | :---: |
| <img src="https://raw.githubusercontent.com/melonbuild/skill/main/docs/images/shiwu-canvas.webp" alt="Shiwu Store full Figma canvas" width="320" /> | <a href="https://www.melonbuild.com/bench-5aba3c7e1dd53bb9/design-1/r6-melonbuild/#/home"><img src="https://www.melonbuild.com/cases/shiwu/home-melonbuild.webp" alt="Shiwu Store generated with MelonBuild" width="280" /></a> |

### 2. Kaojin Dating App (nonstandard Figma file) — [Open Live Interactive Preview →](https://www.melonbuild.com/bench-5aba3c7e1dd53bb9/design-2/claude-r7-stable/?mock=pinned)

| Full Figma Canvas | Generated Interactive App |
| :---: | :---: |
| <img src="https://raw.githubusercontent.com/melonbuild/skill/main/docs/images/dating-canvas.webp" alt="Kaojin Dating App full Figma canvas" width="540" /> | <a href="https://www.melonbuild.com/bench-5aba3c7e1dd53bb9/design-2/claude-r7-stable/?mock=pinned"><img src="https://www.melonbuild.com/cases/dating-r7/dating-melonbuild.webp" alt="Kaojin Dating App generated with MelonBuild" width="240" /></a> |

## Install

Requires Node.js **20.3 or later**.

```sh
npm init @melonbuild
```

The installer:

1. Detects the AI coding agents on your computer.
2. Installs the Skill into the shared `~/.agents/skills/melonbuild-figma-to-code` folder, and into each detected agent's own skills folder when it doesn't read the shared one.
3. Signs you in to MelonBuild with your Figma account.

Run the same command again to update. Options (pass them after `--`, e.g. `npm init @melonbuild -- --project`):

| Option | What it does |
| --- | --- |
| `--project` | Install into the current project instead of your user folders |
| `--agents claude-code,cursor` | Install only for these agents, detected or not |
| `--all` | Install for every supported agent |
| `--dir <path>` | Install into a specific skills folder |
| `--list` | List supported agents and what was detected |
| `--no-login` | Skip signing in |
| `--playwright` | Pre-install the Playwright library for optional render checks |
| `-y`, `--yes` | Don't ask for confirmation |
| `--uninstall` | Remove the MelonBuild Skill from every location |

You can also install straight from GitHub with any Agent Skills installer that reads `SKILL.md` from a repository.

## Supported agents

Claude Code, OpenAI Codex, Cursor, GitHub Copilot, Windsurf, Gemini CLI, Google Antigravity, OpenCode, Cline, Kilo Code, Augment, Amp, Factory Droid, Goose, JetBrains Junie, Zed, Warp, Kiro, Continue, Crush, Trae, DeepSeek, Qoder, Trae CN, Lingma 通义灵码, CodeBuddy, Qwen Code, Kimi Code, Comate 文心快码, ZCode, JoyCode and more.

Any other agent that supports Agent Skills and can run shell commands works too: copy `SKILL.md`, `references/` and `scripts/` into a `melonbuild-figma-to-code` folder inside its skills directory.

To add an agent to the installer, add one entry to [`src/agents.mjs`](src/agents.mjs). Research notes and sources are in [`docs/agents-research.md`](docs/agents-research.md).

## Use

Share a Figma link with your agent and describe what you need:

```text
Use melonbuild to turn this Figma design into an interactive page: https://www.figma.com/design/FILEKEY/xxx?node-id=12-34
```

Your agent uses [`@melonbuild/cli`](https://www.npmjs.com/package/@melonbuild/cli) to get the design structure, previews, and assets for the requested scope. It implements that scope in your project’s framework.

## Contents

- `skills/melonbuild-figma-to-code/SKILL.md` — how the agent works and the rules it must follow
- `skills/melonbuild-figma-to-code/references/` — AST structure and how style fields map to CSS
- `skills/melonbuild-figma-to-code/scripts/mb.mjs` — zero-dependency tool for querying the AST in small slices
- `bin/create.mjs`, `src/` — the installer

## 中文

MelonBuild 是面向 AI 编程工具的自研 Figma 转代码 CLI 工具链，将设计稿编译为结构化 AST 与原始素材，直接生成可上线的前端代码。从单个组件到上百屏、数百 MB 的大型画布，布局、样式、图标、弹窗与交互状态均保持超高还原度。

- 在线交互预览：[拾物商城](https://www.melonbuild.com/bench-5aba3c7e1dd53bb9/design-1/r6-melonbuild/#/home) · [靠近 · 约会应用（不规范设计稿）](https://www.melonbuild.com/bench-5aba3c7e1dd53bb9/design-2/claude-r7-stable/?mock=pinned)

```sh
npm init @melonbuild
```

安装程序会识别你电脑上的 AI 编程工具，把 Skill 装进每一个，并用 Figma 账号登录 MelonBuild。再次运行即可更新。选项需写在 `--` 之后，例如 `npm init @melonbuild -- --project`。快速开始与命令行参考见 [melonbuild.com/zh/docs](https://www.melonbuild.com/zh/docs)。

## License

MIT
