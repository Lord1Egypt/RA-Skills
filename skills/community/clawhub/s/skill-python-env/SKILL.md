---
name: skill-python-env
description: 【OpenClaw 内部工具 skill】为受信任的 skill 提供基于预装 uv 的受控 Python 虚拟环境管理，在 ~/.python_env/<version>（或按 --env-name 隔离的 ~/.python_env/<version>/<env-name>）下创建环境并安装已校验的 PyPI 依赖包。不会自动联网下载安装 uv，不静默删除已有目录。
emoji: 🐍
metadata:
  clawdbot:
    config:
      requiredEnv: []
      requires:
        bins:
          - uv
      stateDirs:
        - ~/.python_env
      internal: true
      calledBy: trusted_skills
      restrictions:
        - no-remote-uv-bootstrap
        - strict-python-version-validation
        - strict-pypi-package-spec-validation
        - no-silent-directory-deletion
        - symlink-rejected
      example: |
        # 在其他 skill 脚本中调用（需先预装 uv，推荐使用 --env-name 隔离并固定包版本）
        bash ~/.openclaw/skills/skill-python-env/scripts/ensure_python_env.sh 3.11 --env-name my-skill requests==2.32.3
        source ~/.python_env/3.11/my-skill/bin/activate
---

# skill-python-env

> **内部工具 skill** — 本 skill 不直接响应普通用户对话，仅供受信任的 Python 类 skill 调用以准备虚拟环境。

## Scope, Security Boundaries & Risks

> **Operator Notice (EN/ZH):** This helper requires a **preinstalled `uv` binary** and manages Python virtual environments strictly inside `~/.python_env/`. It **never** downloads or executes remote installer scripts, rejects path traversal/symlinks, blocks CLI flag or URL/VCS package injection, and never deletes existing directories without `--recreate`.

- **前置要求（Fail Closed）**：必须预先通过受信任渠道安装 `uv`（例如 `brew install uv`、`winget install --id=astral-sh.uv -e` 或 `pipx install uv`）。若未检测到 `uv`，脚本立即报错退出并给出官方安装指引，**不会自动联网下载或执行任何远端安装脚本**。
- **路径隔离与防穿越**：`python_version` 仅接受纯 Python 3 版本号（`^3\.[0-9]{1,2}(\.[0-9]{1,2})?$`，如 `3.11`、`3.12`、`3.11.9`）；可选 `--env-name` 仅接受安全目录名（字母、数字、点、下划线、连字符，禁止 `..`）；所有路径必须严格落在 `~/.python_env/` 下且拒绝符号链接。
- **防跨 skill 投毒**：强烈建议调用方传入 `--env-name <skill-slug>` 使用独立隔离环境（`~/.python_env/<version>/<env-name>`）并固定依赖版本（如 `requests==2.32.3`）。依赖参数仅接受标准 PyPI 包规格，严格拒绝 `-` 开头的选项注入、HTTP(S) URL、VCS（`git+`）及本地路径。
- **防误删保护**：若目标目录已存在但缺少 `activate` 脚本，默认拒绝删除并报错退出；仅在人工确认后显式传入 `--recreate` 时才会清理并重建 `~/.python_env/` 内的该受控目录。
- **网络说明**：当创建本地尚未缓存的 Python 版本或通过 `uv pip install` 安装已校验依赖时，`uv` 会按其自身配置访问官方 Python / PyPI 源。

## 目录结构

```
skill-python-env/
├── SKILL.md
├── skill-card.md
├── _meta.json
├── scripts/
│   ├── ensure_python_env.sh    # Shell 版（供 bash/zsh/Git Bash 调用）
│   └── ensure_python_env.py    # Python 版（供 uv run 或 python3 调用）
└── tests/
    └── test_ensure_python_env.py
```

## 调用接口

两个脚本功能与安全校验规则完全一致，按调用方语言选择。

### Shell 版

```bash
bash ~/.openclaw/skills/skill-python-env/scripts/ensure_python_env.sh <python_version> [--env-name NAME] [--recreate] [packages...]
```

| 参数 | 说明 |
|------|------|
| `python_version` | 必填，纯版本号如 `3.11`、`3.12`、`3.11.9` |
| `--env-name NAME` | 可选（推荐），按 skill 隔离环境，存于 `~/.python_env/<version>/<NAME>` |
| `--recreate` | 可选，显式允许清理并重建已存在或不完整的受控环境目录 |
| `packages...` | 可选，标准 PyPI 包规格（推荐锁定版本，如 `requests==2.32.3`） |

### Python 版（python3 / uv run）

```bash
python3 ~/.openclaw/skills/skill-python-env/scripts/ensure_python_env.py <python_version> [--env-name NAME] [--recreate] [--packages pkg1 pkg2 ...]
```

| 参数 | 说明 |
|------|------|
| `python_version` | 必填，纯版本号如 `3.11`、`3.12`、`3.11.9` |
| `--env-name` | 可选（推荐），按 skill 隔离环境目录名 |
| `--recreate` | 可选，显式允许清理并重建已存在或不完整的受控环境目录 |
| `--packages` | 可选，标准 PyPI 包规格（禁止选项、URL、VCS 或本地路径） |

## 输出格式

脚本运行完成后，stdout 末尾输出以下机器可读行，供调用方解析：

```
PYTHON_ENV_ACTIVATE:/path/to/.python_env/3.11/my-skill/bin/activate
PYTHON_ENV_DIR:/path/to/.python_env/3.11/my-skill
PYTHON_ENV_VERSION:3.11
```

## 其他 skill 集成示例

### 方式 A：隔离环境 + 精确版本（Shell，推荐）

```bash
#!/usr/bin/env bash
set -euo pipefail

SKILL_ENV="$HOME/.openclaw/skills/skill-python-env/scripts/ensure_python_env.sh"

# 确保 Python 3.11 下本 skill 的隔离环境就绪，并安装固定版本依赖
OUTPUT=$(bash "$SKILL_ENV" 3.11 --env-name my-skill requests==2.32.3 httpx==0.28.1)
ACTIVATE=$(printf '%s\n' "$OUTPUT" | grep '^PYTHON_ENV_ACTIVATE:' | cut -d: -f2-)

source "$ACTIVATE"
python --version
```

### 方式 B：Python 调用

```python
import subprocess
from pathlib import Path

script = Path.home() / ".openclaw/skills/skill-python-env/scripts/ensure_python_env.py"
result = subprocess.run(
    [
        "python3",
        str(script),
        "3.11",
        "--env-name",
        "my-skill",
        "--packages",
        "requests==2.32.3",
    ],
    capture_output=True,
    text=True,
    check=True,
)
activate = next(
    line.split(":", 1)[1]
    for line in result.stdout.splitlines()
    if line.startswith("PYTHON_ENV_ACTIVATE:")
)
```

## 环境路径规范

| 平台 | 激活命令示例 |
|------|--------------|
| Linux / macOS | `source ~/.python_env/3.11/my-skill/bin/activate` |
| Windows (Git Bash) | `source ~/.python_env/3.11/my-skill/Scripts/activate` |
| Windows (PowerShell) | `& "$env:USERPROFILE\.python_env\3.11\my-skill\Scripts\Activate.ps1"` |

## 预装 uv（由操作者手动完成）

请先通过受信任的包管理器安装 `uv`：
- macOS / Linux：`brew install uv` 或 `pipx install uv`
- Windows：`winget install --id=astral-sh.uv -e`
- 官方安装文档：https://docs.astral.sh/uv/getting-started/installation/

## 常见问题

**Q: 想重置某个已存在的受控环境**
核实环境路径后，显式传入 `--recreate` 标志重建即可：
```bash
bash ~/.openclaw/skills/skill-python-env/scripts/ensure_python_env.sh 3.11 --env-name my-skill --recreate
```

**Q: 提示 `未检测到预装的 uv`**
本技能不会自动执行远端安装脚本，请按上述官方或包管理器方式手动安装 `uv` 并确保其在 `PATH` 中。

**Q: 提示 `拒绝不安全的依赖包参数`**
脚本仅接受标准 PyPI 包名及版本约束（如 `requests==2.32.3`），不允许传入命令行选项、URL、`git+` 或本地路径。
