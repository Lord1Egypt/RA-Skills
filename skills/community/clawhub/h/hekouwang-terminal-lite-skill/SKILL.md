---
name: hekouwang-terminal-lite-skill
description: "Hekouwang Terminal Lite 的 hkw CLI Agent 适配器：在 macOS 上只读探测后安装、迁移、换肤、体检、同步、更新或卸载终端配置，也可用 pro install 叠加专业版 zip。写操作须用户明确要求；已有自定义 .zshrc 先 migrate 报告；setup-cli 仅作显式 --config 的例外入口。不用于与终端配置无关的普通编码。"
allowed-tools:
  - Bash
  - Read
  - Edit
  - Glob
  - Grep
metadata:
  version: 3.1.0
  displayName: 会勇禾口王·终端工作台（免费版）
  openclaw:
    requires:
      bins:
        - bash
        - zsh
        - python3
        - curl
        - git
---

# Hekouwang Terminal Lite · Agent 适配器

> 本文件是统一 `hkw` CLI 的薄 AI 适配器，不是产品本体。人类可以独立使用同一 CLI；产品说明见 [`README.md`](https://huiyonghkw.github.io/hekouwang-terminal-lite-skill/guide/)，完整手册见 [`docs/manual.zh-CN.md`](https://huiyonghkw.github.io/hekouwang-terminal-lite-skill/guide/)。
> Skill 名：`hekouwang-terminal-lite-skill`。专业版是另一 Skill：`hekouwang-terminal-skill`。

`<skill>` = 本文件所在目录的绝对路径。Agent 的操作入口是 `"<skill>/bin/hkw"`；不要先调用各普通脚本，也不要假设当前工作目录。

## 先探测，再选择能力

```bash
"<skill>/bin/hkw" --version
"<skill>/bin/hkw" capabilities --json
"<skill>/bin/hkw" doctor --json
```

1. 先读 `capabilities --json`，按实际输出判断 Lite / Pro、可用命令和终端覆盖。不要靠猜测文件是否存在推断档位，不承诺输出中没有的能力。
2. 用 `doctor --json` 获取机器可读的 status；文本模式及其他原 doctor 检查另运行 `doctor --status`、`doctor --parity` 或 `doctor --profile`，不要把它们追加到 JSON 命令后。默认体检不执行 shell 启动配置，`--profile` 也只做 `zsh -n` 静态语法检查。
3. 已有自定义 `~/.zshrc` 时，先运行 `"<skill>/bin/hkw" migrate` 出报告；未获明确写入许可，不得直接安装或 `migrate --apply`。
4. 本版未由 `hkw` 封装的能力不要编造命令，也不要退回普通脚本绕过 CLI；唯一明确例外是下文的 `setup-cli.sh --config`。

## CLI 操作表

| 目的 | 命令 |
|---|---|
| 主题发现与只读预览 | `"<skill>/bin/hkw" theme list`；`theme preview NAME` |
| 换肤预演、执行、回滚 | `theme plan NAME`；`theme apply NAME`；`theme rollback` |
| 安装预演与执行 | `install --dry-run`；`install` |
| 迁移报告与执行 | `migrate`；`migrate --apply` |
| 只读更新检查与执行 | `update --check`；`update` |
| 同步 | `sync ...`（原 sync 参数） |
| 场景、字体 | `scene ...`、`font ...`，仅在 capabilities 报告时 |
| 卸载预演与执行 | `uninstall --dry-run`；`uninstall` |
| 安装 / 回滚专业版 overlay | `pro install ZIP`；`pro rollback` |

以上命令均接在 `"<skill>/bin/hkw"` 后。`scene`、`font` 等专业能力缺席不是 Lite 故障，不要改用脚本强行开启。

## 写入许可与外部影响

- **明确授权**：`theme apply/rollback`、实际 `install`、`migrate --apply`、实际 `update`、会写入的 `sync`、`uninstall`、`doctor --fix`、`scene/font` 的应用操作、`pro install/rollback` 都是写操作，须用户明确要求。推荐先 `plan` / `--dry-run` / 报告模式，但用户已明确要求执行时，不把预演当作额外硬前置。`doctor --fix` 按组逐项询问，不属于只读体检。
- **联网安装**：Homebrew、oh-my-zsh、iTerm2 Shell Integration 等官方脚本必须先下载到临时文件并打印 SHA-256；只有用户明确同意联网执行时才设置 `HKW_ASSUME_YES=1`。禁止把下载内容直接通过管道交给 shell 执行。`CN=1` 只切换清华 TUNA / Gitee 等镜像，不跳过下载、校验和确认闸门。Homebrew / oh-my-zsh 失败会中止；Shell Integration 未执行时保留下载文件。
- **本机与远端改动**：安装、修复、换肤、同步和卸载可能改真实 `$HOME`、Homebrew 包、macOS `defaults`（含 `ApplePressAndHoldEnabled` 与 iTerm2 偏好）、launchd、终端 Profile、Ghostty / starship 配置、`~/.gitconfig` 的 `include.path` 和编辑器扩展。非本工具生成的配置须先备份。Ghostty 的 `ssh-terminfo` 还可能在首次 SSH 登录时写远端 `~/.terminfo`。
- **可选数据与软件**：`HKW_ATUIN_IMPORT=1` 才导入已有 shell 历史，默认不导入；VS Code / Cursor 主题扩展可能替换同名旧版本。Homebrew 实际安装项记入 `installed-brew.txt`，卸载只按该清单处理。
- **update**：实际更新在 git 安装下会 fetch/pull、stash 本地改动并重新部署；没有通用 `--dry-run` / `--plan`，只用 `update --check` 做只读检查。
- **sync**：导出会写归档或状态文件；`--state-import` 会覆盖本机状态，`--pull` 会重新部署。执行前说明源、目标和覆盖范围。
- **uninstall**：先推荐 `uninstall --dry-run`。交互模式逐项确认；`--yes` 只采用默认档，不卸 Homebrew 包、不删 `~/.oh-my-zsh`。卸载会按备份还原 `.zshrc`、starship / Ghostty 配置，并删除本工具主题、编辑器扩展、终端 Profile 和运行时；不能只删文件而不还原。
- **个人配置**：个人 alias / PATH 放 `~/.zshrc.local`，私密内容不进 git；Node 版本管理器只保留一个，不并行改入多个管理器。

### `setup-cli` 例外

统一 CLI 本版不封装 `setup-cli`。仅在此明确例外中直接调用：

```bash
"<skill>/scripts/setup-cli.sh" --config CONFIG --check
"<skill>/scripts/setup-cli.sh" --config CONFIG --apply
```

必须显式传 `--config`；只处理该文件的 `theme` 字段并先备份，`--apply` 才落盘且须用户明确要求。禁止扫描、猜测 CLI 配置目录。

## 最终验收

不能只看退出码。执行后再次运行 `doctor --json`，检查目标配置和部署项确实已部署、没有漂移或「未部署 / not deployed」；换肤还用 `theme preview NAME` 检查完整渲染。部分失败或未覆盖的终端必须如实报告。

## 排错索引

| 问题 | 参考 |
|---|---|
| 安装、状态字段与验收 | [references/first-run.md](references/first-run.md) |
| `.zshrc` 接管与配置分段 | [references/zshrc-explained.md](https://huiyonghkw.github.io/hekouwang-terminal-lite-skill/guide/) |
| iTerm2 图形设置 | [references/iterm2-gui-settings.md](references/iterm2-gui-settings.md) |
| AI CLI diff 配色 | [references/cli-themes.md](references/cli-themes.md) |
| CLI 语言与输出 | [references/i18n.md](references/i18n.md) |

CLI 默认英文，可用 `--lang zh` 或 `HKW_LANG=zh`。ClawHub 瘦身包不重复携带完整手册和部分文档，使用其在线版本；文档中提到的专业能力不构成本 Lite 包的能力承诺。
