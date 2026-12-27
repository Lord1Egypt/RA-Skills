# Agent 适配表（生图 / 看图 / 交付 三件事在各 Agent 里怎么调）

本 skill 只依赖三个能力，其余全是 shell + Python。先按下表定位你所在 Agent 对应的工具，再执行 SKILL.md 的流程。

## 一、图像生成（硬要求：支持 ≥2 张参考图输入 + 单张 <5MB + 1:1 输出）

| Agent | 生图工具 | 参考图参数 | 注意 |
|---|---|---|---|
| **Claude Code** | 无内置，需挂 MCP：OpenRouter MCP 的 `generate-image`、`image-gen-mcp` 的 `generate_image`、`image-generation-mcp` 的 `generate_image` 等 | `reference_image_urls` / `reference_images` / `images`（最多 4–16 张，视 MCP 而定） | 本地参考图需转 `data:` URL 或先上传；部分 MCP 只吃 http(s) 链接 |
| **Codex CLI** | 无内置，同上走 MCP `generate_image` | `images` / `reference_images` | 同 Claude Code |
| **Cursor** | 无内置生图工具；Agent 模式可调 MCP | 同 MCP 规范 | 建议挂 `image-gen-mcp` 或 OpenRouter MCP |
| **Gemini CLI** | 装 `gemini-cli-extensions/nanobanana` 扩展后用 `/edit` 或 MCP 工具 `edit_image`（`imagePaths` 最多 14 张） | `imagePaths` | 默认模型 Nano Banana 2；参考图 ≥2 张时用 `/edit` 不用 `/generate` |
| **OpenCode** | 内置 `generate_image`（`experimental.image_generate` 开启、provider 有图像模型时自动出现） | `images` | 后台异步，完成后通知路径 |
| **OpenClaw** | 内置 `image_generate`（需配 `agents.defaults.mediaModels.image` + 任一 provider key：google / openai / openrouter / fal / minimax / xai 等） | `images: [...]`（最多 16 张；单张用 `image`） | `aspectRatio: "1:1"`，`filename` 给输出名；聊天里后台异步、完成后 agent 自己回复图片，cron 里同步返回。参考图是 edit 输入（fal Krea 2 除外，当 style ref） |
| **Hermes Agent** | `tool_search("image generate")` 加载已连接的生图 MCP，再 `tool_call` | 按 MCP schema | 无内置生图，依赖 `manage_connections` 装的连接器 |
| **WorkBuddy** | `ImageGen`（先用 `ToolSearch` 加载） | `images: [路径...]`，`aspect_ratio: "1:1"`，`output_dir`，`name` | 参考图上限 5MB，超了直接报 `Image exceeds the 5242880-byte size limit` |

**找不到生图工具时的降级**：只给主体/背景文字描述也能出图，但画风复刻和"只换一项"路径会失效。此时告诉用户"当前 Agent 没有参考图生图能力，只能纯文字出图或换 Agent"，不要硬编一个不存在的工具名。

**通用调用模板**（工具名替换成上表对应项）：

```
generate_image(
  prompt   = <references/prompts.md 填好的模板>,
  images   = [<压缩后的主体参考图>, <SKILL_DIR>/assets/style_ref_color.jpg],
  aspect_ratio = "1:1",
  output   = <工作区>/color_draft.png
)
```

## 二、查看图片（检查文字、阴影、装饰位置）

| Agent | 看图方式 |
|---|---|
| Claude Code / Codex CLI / Cursor | `Read` 工具直接读图片路径（PNG/JPG 都行，1200px 预览最稳） |
| Gemini CLI | 直接 `@<路径>` 引用图片或用 `read_file` |
| OpenCode | `read` 工具 |
| OpenClaw | `view_image(path=...)`（多张用 `paths`，相对路径按 task 工作目录解析） |
| Hermes Agent | `vision_analyze(image_url=<路径>, question=...)` |
| WorkBuddy | `ViewImage` |
| 任何 Agent | 都可以先把 `--preview` 生成的 1200px JPG 读进来，别直接读 2048px PNG（常报 Image too large） |

## 三、交付文件

| Agent | 交付方式 |
|---|---|
| Claude Code / Codex / Cursor / OpenCode / Gemini CLI | 在回复里给**绝对路径**（`<工作区>/成品_填色.jpg`），用户自己打开；CLI 没有附件通道 |
| Hermes Agent | 回复里写绝对路径；桌面端可直接拖文件 |
| OpenClaw | `message(action="send", media="<路径>")`（文件须在 `mediaAccess.localRoots` 内；飞书/微信/Discord 频道都能收图） |
| WorkBuddy | `present_files` 展示 |

## 四、Shell 差异

脚本只用 `python3 <SKILL_DIR>/scripts/postprocess.py ...`，Windows 用 `python` 替代 `python3`，路径用正斜杠或引号包住即可。没有 bash 管道、`sed`、`/tmp` 依赖。

## 五、各 Agent 的 skill 安装位置

| Agent | 位置 |
|---|---|
| Claude Code | `~/.claude/skills/flat-marker-card/` 或项目 `.claude/skills/` |
| Codex CLI | `~/.codex/skills/` |
| Cursor | `~/.cursor/skills/` 或项目 `.cursor/skills/` |
| Gemini CLI | `~/.gemini/skills/` |
| OpenCode | `~/.config/opencode/skills/` |
| OpenClaw | `~/.openclaw/workspace/skills/flat-marker-card/`（per-agent）或 `~/.openclaw/skills/`（全部 agent 共享） |
| Hermes Agent | `~/.hermes/skills/` |
| WorkBuddy | `~/.workbuddy/skills/` |

用 `npx skills add BreadKid/flat-marker-card` 会自动落到当前 Agent 对应目录。
