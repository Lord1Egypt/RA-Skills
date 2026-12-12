# Spec Kit Coding for OpenClaw

Use this skill to start a project from a product idea, deliver a feature or fix a regression in an existing project. The main session chooses the relevant Spec Kit phases, maintains the project documents and verifies the result. [简体中文](README_zh-cn.md) · [ClawHub](https://clawhub.ai/staok/skills/spec-kit-coding)

## Install from a checkout

The commands below use Bash on Linux, macOS or WSL. Start at the root of this checkout. Set `skill_dir` to your OpenClaw workspace's skills directory as shown, or adjust the path for your installation. On a fresh install, the guard prevents an accidental overlay on an existing copy.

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

A fresh copy normally reports missing dependencies. The check reads the bundle and looks for `specify` on PATH. It works offline and leaves the filesystem untouched. Review the sources and destinations below before allowing an installation.

```bash
bash "$skill_dir/setup.sh" --install
bash "$skill_dir/setup.sh" --check-only
```

Setup uses the installed Specify CLI, or installs `specify-cli` from PyPI with an existing `uv` or `pipx`. Python 3.11 or newer is required by Spec Kit. The installer's executable directory must be on PATH. Setup also prepares a shared phase cache under `external-skills/` beside `setup.sh`. It uses the generic skills generator in a disposable project and retains the Claude-format generator for older compatible CLIs. Existing caches remain usable. In a configured OpenClaw workspace, run `openclaw skills info spec-kit-coding` to verify discovery. Reload the skill or start a new session after installation. [Specify installation](https://github.github.io/spec-kit/installation.html) · [Generic integration](https://github.github.io/spec-kit/integrations/generic.html) · [OpenClaw skill discovery](https://docs.openclaw.ai/tools/skills)

| Command or option | Effect |
| --- | --- |
| No arguments or `--check-only` | Check the core selection. Exit 0 means ready, 1 means missing or failed, 2 means invalid arguments. |
| `--install` | Prepare missing core dependencies. A ready installation returns immediately. |
| `--force` | Regenerate the selected skill cache with the current CLI. Use the CLI's own installer for a version upgrade. |
| `--with-extras` | Add this option to install, refresh or check the ECC language/testing guides, Superpowers review/debugging, Matt Pocock engineering guides and UI/UX resources. Downloads public GitHub repositories and requires Git. |
| `--with-agentshield` | Add this option to install or check the local scanner. Requires Node.js and npm. Downloads `ecc-agentshield` from the npm registry into `external-skills/agentshield-cli/`. |

Only the selected dependencies determine readiness. A refresh prepares and validates the replacement before publishing it. Existing unrelated cache entries are retained. A failed download reports an error and leaves the previous cache available. If a process was killed and left `.setup.lock/`, first check that setup has exited. If `external-skills/` is missing and `.setup.lock/previous/` exists, restore that directory as `external-skills/` before cleaning the stale lock. A separately installed CLI can remain after a cache failure.

## Run a project

Specify CLI 1.5.0 supports the generic skills layout used below. The dedicated OpenClaw adapter is tracked separately in [Spec Kit PR #1861](https://github.com/github/spec-kit/pull/1861). Run this from the parent directory.

```bash
specify init my-project --integration generic --integration-options="--commands-dir skills --skills" --script sh
cd my-project
specify integration status
```

Set OpenClaw's workspace to this project and invoke a generated phase in chat, for example `/speckit-specify`. Spec Kit places each phase in `skills/speckit-<phase>/SKILL.md`. The generic adapter provides the skill files. Running OpenClaw workflow steps from the Specify CLI would require a dedicated adapter. Existing projects can keep their current integration or neutral scaffolding and shared cache. To adopt project-local skills in a project whose only integration is `none`, review `specify integration status`, then run `specify integration switch generic --integration-options="--commands-dir skills --skills"` from that project. [Generic integration](https://github.github.io/spec-kit/integrations/generic.html) · [OpenClaw workspace skills](https://docs.openclaw.ai/tools/skills)

Give the main session the project path, desired behavior, constraints and an observable acceptance check. For example, “Use spec-kit-coding in the CSV importer. Reject a row with a missing ID, keep accepting valid files, and verify both using the existing importer tests.” The skill can also initialize a new project once its target and tool permissions are agreed.

| Request | How the skill handles it |
| --- | --- |
| New project | Agree on users, scope and acceptance, initialize the target directory, and write the PRD, maintainer README and progress notes. Then plan and deliver the first feature. |
| New feature | Specify, clarify unresolved behavior, plan interfaces, order tasks and implement. Add a checklist or cross-artifact analysis for higher-risk work. |
| Existing feature or bug | Locate the relevant spec and callers. Reproduce the problem, fix the owning module, then check its API and the integrated path. |
| Performance | Agree on workload and budget, profile a baseline, compare the same workload after the change and rerun correctness checks. |
| Design or agent-configuration review | Review module boundaries while planning. For changes to hooks or tool permissions, use the optional local AgentShield scanner on the project configuration. |

The consumer project's `PRD.md` describes the user experience, `README.md` explains the architecture and how to run it, and `PROGRESS.md` records the verified state and next action for each active feature. On resumption, the coordinator reads these together with the actual diff and test results. Small changes stay in the main session. For larger work, choose advisors, implementers and reviewers according to the task and the models available on the current platform. The skill includes a Claude Code example.

## Maintain the package

| Path | Responsibility |
| --- | --- |
| [SKILL.md](SKILL.md) | Routing, design, review, acceptance, delegation and recovery. |
| [setup.sh](setup.sh) | Offline readiness check, core phase generation and opt-in third-party installation. |
| [CodingGuidance/](CodingGuidance/) | Engineering standards, C++ conventions, patterns and lifecycle examples. |
| `external-skills/` | Generated cache. The manifest lists installed skills. Downloaded skill directories include their source. |
| [TODO.txt](TODO.txt) | Decisions and remaining acceptance work for this package. |

The skill includes two [C++ engineering templates](CodingGuidance/CppEngineeringFrameworkReference/).

| Template | Use |
| --- | --- |
| [AppContext.h](CodingGuidance/CppEngineeringFrameworkReference/AppContext.h) and [AppContext.cpp](CodingGuidance/CppEngineeringFrameworkReference/AppContext.cpp) | Manage the blocking run loop, stop requests during startup, signal handling, the shutdown watchdog and ordered teardown. Replace `ModuleA/B/C` with your application's modules. |
| [Module.h](CodingGuidance/CppEngineeringFrameworkReference/Module.h) and [Module.cpp](CodingGuidance/CppEngineeringFrameworkReference/Module.cpp) | Initialize resources and start background work in `run()`. Unwind in reverse order on startup failure or `stop()`. The owner drains the worker pools. |

Supply the project's business functions, logger and worker pools. A callback passed to `AppContext::setLoopCallback()` must return normally for `run()` to reach teardown.

For setup changes, run `bash -n setup.sh`, check an empty disposable copy, install and recheck there, then exercise a failed refresh with a previous cache present. For the optional scanner, run `"$skill_dir/external-skills/agentshield-cli/node_modules/.bin/agentshield" scan --path <project-agent-config-dir>` against an explicitly selected local directory. [AgentShield CLI](https://github.com/affaan-m/agentshield)

[MIT license](LICENSE)
