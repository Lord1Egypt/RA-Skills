---
name: pr-ship-flow
version: "1.0.1"
homepage: https://github.com/z-Zihan/awesome-skills
allowed-tools: Bash(git:*), Bash(gh:*)
description: >
  GitHub squash-PR 全流程一条命令收尾：推送分支 → gh pr create（--body-file 防
  正文引号炸 shell）→ squash 合并删分支 → fetch --prune → 回 base 分支 →
  fast-forward。内置三道守卫：提交作者与仓库身份不符时拒发（agent shell 的
  GIT_AUTHOR_* 环境变量劫持是高发事故）、origin 非 github.com 拒发、工作树有
  未提交改动拒发。One command for the whole GitHub squash-PR flow with
  author-hijack, body-quoting and post-merge drift guards.
  触发词：发 PR, 提交 PR 并合并, squash 合并, ship PR, pr 全流程, 合并后清理,
  分支收尾, 防作者劫持。
---

# pr-ship-flow — GitHub squash-PR 一条命令收尾

## 语言规则

**检测用户使用的语言，全程使用同一语言输出。**

---

# 中文版

## 核心用途

「分支→推送→建 PR→合并→清理→回 main」这串动作在 Agent 日常里每天重复多次，而每一环都有已知的翻坑方式：agent shell 的 `GIT_AUTHOR_NAME/EMAIL` 环境变量**静默劫持提交作者**；长中文 PR 正文用 `-b "…"` 传入会炸 shell 解析（连前面的 push 都不执行）；合并删分支后本地停在旧分支，下一个流程就在过期检出上跑。本 skill 把整条链固化成一条命令，并在三个历史翻坑点设守卫。

规则来源：连续 30+ 次真实 squash-PR 合并（含正文引号炸链、作者被劫持成机器人身份且已合并不可改、合并后忘回 main 三类真实事故）。

## 使用方法

```
# 1. 在分支上提交完工作（作者防护见下）
# 2. 一条命令收尾：
bash scripts/ship_pr.sh <仓库路径> <分支名> <base分支> "<PR标题>" <正文.md> [--dry-run] [--expect-author="Name <email>"]
```

- 正文**必须**是 Markdown 文件（`--body-file` 语义），不接受命令行内联。
- `--dry-run` 只打印将执行的命令序列，不联网。

## 内置守卫（触发即拒发，退出码 1）

1. **作者劫持守卫**：分支 tip 提交作者 ≠ 仓库 `git config` 身份 → 拒发，并给出修复命令（`env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_COMMITTER_NAME -u GIT_COMMITTER_EMAIL git commit --amend --reset-author --no-edit`）。已合并的错误署名不可改，必须在推送前拦住。
2. **远端守卫**：origin 不是 github.com → 拒发（本脚本只处理 gh 流程；GitLab 走 push options，另用对应工具）。
3. **作者期望守卫的来源优先级**：`--expect-author` 参数 > 仓库根的 `.ship-author` 文件（单行「Name <email>」，可随仓库提交、向所有协作者与 Agent 声明本仓库的署名惯例）> 仓库 `git config` 身份比对。建立了 `.ship-author` 的仓库，日常调用不需要任何参数。
3. **作者期望守卫**：默认与仓库 `git config` 身份比对；仓库有与 config 不同的既定署名惯例时，用 `--expect-author="Name <email>"` 显式声明（惯例身份优先于 config）。
4. **状态守卫**：当前分支不是目标分支、工作树有未提交改动、正文文件不存在 → 拒发。

流程本身：`push -u` → `gh pr create --head/--base/--title/--body-file` → `gh pr merge --squash --delete-branch` → `fetch --prune` → `checkout base` → `pull --ff-only`，最后打印合并后的 commit 与当前分支确认行。

## 异常处理与限制

- PR 已存在（分支重推后重复调用）：`gh pr create` 报错终止——先手工处理旧 PR 再重跑。
- 需要 `gh` 已认证；仅支持 github.com。
- 不做冲突处理：base 前进导致 push 被拒时如实报错，由人决定 rebase 还是放弃。
- 脚本执行 git/gh 写操作，**提交内容本身由调用方负责**；作者守卫只校验「作者=仓库身份」，不校验内容正确性。

## 验收标准

- 作者不符/非 github 远端/脏工作树三种情况全部拒发（exit 1）且修复提示可直接复制执行。
- dry-run 输出完整命令序列；真实仓库端到端跑通（推送→PR→合并→回 base）。

---

# English

## Purpose

One command for the repeated "branch → push → PR → squash-merge → cleanup → back to base" flow, with guards at three known failure points: agent-shell `GIT_AUTHOR_NAME/EMAIL` env vars silently hijack commit authorship; long non-ASCII PR bodies passed inline break shell parsing (killing the push too); post-merge the local clone stays on the old branch so the next flow runs on a stale checkout. Validated across 30+ real squash merges.

## Usage

Commit your work on the branch first (guarding authorship with `env -u GIT_AUTHOR_NAME … git commit`), then run `ship_pr.sh <repo> <branch> <base> "<title>" <body.md>`. Guards refuse to ship on author/repo-identity mismatch, non-github origin, wrong branch, dirty tree, or missing body file — each with a copy-pasteable fix. `--dry-run` prints the command sequence. Requires authenticated `gh`.
