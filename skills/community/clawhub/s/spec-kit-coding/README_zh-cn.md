# OpenClaw 的 Spec Kit 工程技能

这个技能既支持从产品想法开始新建项目，也支持在已有项目中实现特性、修复回归。主会话负责对齐目标、选择 Spec Kit 阶段、维护项目文档和验收交付。[English](README.md) · [ClawHub](https://clawhub.ai/staok/skills/spec-kit-coding)

## 安装

下面的命令适用于 Linux、macOS 和 WSL 的 Bash。从本仓库根目录执行。若使用自定义 OpenClaw 工作区，先调整 `skill_dir`。首次安装会新建技能目录。如果目录已存在，复制步骤会停止，方便你先比较本地修改。

```bash
skill_dir="$HOME/.openclaw/workspace/skills/spec-kit-coding"
(
  set -e
  mkdir -p "$(dirname "$skill_dir")"
  mkdir "$skill_dir"
  cp -R SKILL.md setup.sh README.md README_zh-cn.md TODO.txt LICENSE CodingGuidance "$skill_dir/"
)
bash "$skill_dir/setup.sh" --check-only
```

首次检查通常会列出缺项。检查只读取本地文件和 PATH。确认下载来源和安装位置后，运行安装并复检。

```bash
bash "$skill_dir/setup.sh" --install
bash "$skill_dir/setup.sh" --check-only
```

脚本优先使用现有 `specify`。缺少时用已有的 `uv` 或 `pipx` 从 PyPI 安装 `specify-cli`，需要 Python 3.11 或更高版本，并将工具的可执行目录加入 PATH。脚本还会在临时项目中通过 generic 集成生成阶段技能，将共享缓存放进 `setup.sh` 同级的 `external-skills/`。较旧的兼容 CLI 可沿用 Claude 格式生成器，已有缓存也可继续使用。在已配置的 OpenClaw 工作区运行 `openclaw skills info spec-kit-coding` 可确认宿主已发现该技能。安装后重新加载技能或开启新会话。[Specify 安装文档](https://github.github.io/spec-kit/installation.html) · [通用集成](https://github.github.io/spec-kit/integrations/generic.html) · [OpenClaw 技能加载规则](https://docs.openclaw.ai/tools/skills)

| 调用方式 | 用途 |
| --- | --- |
| 无参数或 `--check-only` | 离线检查所选依赖。退出码 0 表示就绪，1 表示有缺项或安装失败，2 表示参数无效。 |
| `--install` | 补齐核心依赖。已就绪时直接返回。 |
| `--force` | 使用当前 CLI 重新生成所选技能。升级 CLI 请使用原安装工具。 |
| `--with-extras` | 随安装、刷新或检查启用 ECC 语言与测试指南、Superpowers 审查与调试指南、Matt Pocock 工程指南和 UI/UX 资源。下载公开 GitHub 仓库，需要 Git。 |
| `--with-agentshield` | 随安装或检查启用本地配置扫描器。需要 Node.js 和 npm，包从 npm 注册表下载到 `external-skills/agentshield-cli/`。 |

刷新时先准备并校验新缓存，再替换原目录。下载失败可以继续使用原缓存，用户放在缓存中的其他条目会随目录保留。若进程被强制终止并留下 `.setup.lock/`，先确认安装进程已退出。如果 `external-skills/` 缺失而 `.setup.lock/previous/` 存在，先将后者恢复为 `external-skills/`，再清理旧锁。单独装好的 CLI 可以在缓存失败后继续使用。

## 在项目里使用

Specify CLI 1.5.0 可通过 generic 生成 OpenClaw 能发现的技能。专用适配器的进展见 [Spec Kit PR #1861](https://github.com/github/spec-kit/pull/1861)。在新项目的父目录运行以下命令。

```bash
specify init my-project --integration generic --integration-options="--commands-dir skills --skills" --script sh
cd my-project
specify integration status
```

将 OpenClaw 的工作区设为这个项目，即可在会话中调用 `/speckit-specify` 等阶段技能。Spec Kit 将每个阶段写入 `skills/speckit-<阶段>/SKILL.md`。generic 提供技能文件，由 OpenClaw 在会话中执行。从 Specify CLI 直接调度 OpenClaw 工作流需要专用适配器。已有项目可保留当前集成。仅安装了 `none` 的项目也可继续使用共享缓存。如果决定改用项目内的阶段技能，在项目目录确认 `specify integration status` 后，运行 `specify integration switch generic --integration-options="--commands-dir skills --skills"`。[Spec Kit 通用集成](https://github.github.io/spec-kit/integrations/generic.html) · [OpenClaw 工作区技能](https://docs.openclaw.ai/tools/skills)

给出项目路径、用户可见的结果、必须保留的行为和验收方式。例如，“用 spec-kit-coding 修改 CSV 导入器。缺少 ID 的行要报错，已有合法文件继续正常导入。用现有导入测试验证两种情况。”

| 任务 | 工作方式 |
| --- | --- |
| 新建项目 | 从目标用户、产品范围和验收条件开始，在约定的目录初始化项目，建立 PRD、维护者 README 和进度记录，再规划和交付第一个特性。 |
| 新特性 | 先确定用户行为，对齐尚不明确的条件，设计接口并拆分任务，再实施。高风险改动增加需求检查和跨文档一致性分析。 |
| 修改或修复 | 找到对应规格和调用方，复现问题，修复负责该行为的模块，验证单模块和完整入口。 |
| 性能优化 | 约定负载和资源预算，测基线，定位瓶颈，使用相同条件复测并回归功能。 |
| 架构或代理配置审查 | 设计阶段检查模块职责和接口。修改权限、MCP 或 hook 后，可用本地 AgentShield 审查指定的项目配置。 |

被开发项目的 `PRD.md` 描述用户体验，`README.md` 说明方案、目录和构建运行方式，`PROGRESS.md` 记录每项工作的已验证结果、当前状态和下一步。中断恢复时先核对这些文档、实际差异和测试结果。小任务由主会话直接做。大任务按工作难度和当前平台可用的模型安排顾问、执行者和审查者。技能中给出了一个 Claude Code 分工示例。

## 维护这个技能

| 路径 | 内容 |
| --- | --- |
| [SKILL.md](SKILL.md) | 路由、设计、实施、验收、分工与中断恢复。 |
| [setup.sh](setup.sh) | 本地检查、核心技能生成和可选依赖安装。 |
| [CodingGuidance/](CodingGuidance/) | 工程规范、C++ 风格、设计模式与生命周期示例。 |
| `external-skills/` | 安装生成的缓存。清单列出已有技能，下载的技能保留来源信息。 |
| [TODO.txt](TODO.txt) | 本技能的维护取舍和待验事项。 |

本技能自带两套 [C++ 工程模板](CodingGuidance/CppEngineeringFrameworkReference/)，分别管理应用和业务模块的生命周期。

| 模板 | 用途 |
| --- | --- |
| [AppContext.h](CodingGuidance/CppEngineeringFrameworkReference/AppContext.h)、[AppContext.cpp](CodingGuidance/CppEngineeringFrameworkReference/AppContext.cpp) | 管理阻塞主循环、启动期间的停止请求、信号处理、退出看门狗和有序停机。接入时将 `ModuleA/B/C` 换成项目中的实际模块。 |
| [Module.h](CodingGuidance/CppEngineeringFrameworkReference/Module.h)、[Module.cpp](CodingGuidance/CppEngineeringFrameworkReference/Module.cpp) | `run()` 初始化资源、启动后台任务后返回。启动失败或调用 `stop()` 时按逆序清理，由调用方等待线程池中的工作结束。 |

接入时补齐项目的业务函数、日志和线程池依赖。传给 `AppContext::setLoopCallback()` 的回调需要正常返回，`run()` 才能执行清理。

修改安装脚本后，在临时副本依次验证 Bash 语法、缺项检查、安装、重复执行和失败刷新是否保留旧缓存。需要审查代理配置时，针对授权的本地目录运行 `"$skill_dir/external-skills/agentshield-cli/node_modules/.bin/agentshield" scan --path <项目代理配置目录>`。[AgentShield 命令说明](https://github.com/affaan-m/agentshield)

[MIT 许可证](LICENSE)
