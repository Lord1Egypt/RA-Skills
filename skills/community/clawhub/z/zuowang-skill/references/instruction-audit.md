# Instruction-file audit worksheet

Companion to `../SKILL.md`, section “守常：persistent instructions”. Load it only when the task is an audit of standing instruction files (`CLAUDE.md`, `AGENTS.md`, a project rules file). The discipline — 忘/守, read-only first, confirmation before edit — lives in `SKILL.md`; this file is the worksheet.

Scope of this worksheet: what is written **into** standing files. How long an answer should be is a different skill.

## 0. Gate and scope

1. Restate what is being audited and what “done” means: a report the user can approve, not an edited file.
2. Confirm read-only. No create, edit, rename, or delete in this phase — including “harmless” fixes and formatting.
3. Note the host and version. Where a skill or rules file is loaded from is a fact about that host; read its own documentation or install directory rather than assuming.

## 1. Inventory

- Locate every standing file: repository root, subdirectories (directory-scoped rules), and the user/home scope if the host loads one. Report the scope each file governs — a rule in `packages/api/AGENTS.md` does not govern the repo. Example: `rg --files -g 'CLAUDE.md' -g 'AGENTS.md' -g '*.rules.md'` (add the host's own rules-file name once you know it).
- Record per file: path, scope, line count, byte size, and what it claims to be authoritative for.
- Flag cross-file duplication and contradiction. Two rules that disagree are worse than one missing rule: the model resolves them by chance.
- Flag content whose subject no longer exists: paths that moved, modules that were removed, commands that no longer run, tooling that was replaced.

## 2. Classify

Sort every line, not every section — a section usually mixes bins.

| Bin | Test | Typical content |
| --- | --- | --- |
| KEEP | Only a person knows it: an invariant, a business rule, an environment quirk, a safety constraint, a non-standard practice; the repository cannot state it | “never write to the production database directly”, “this build needs the proxy on port 7890”, “the settlement job must stay idempotent” |
| MOVE | Needed in some tasks only: a procedure, a checklist, a per-area convention | migration steps, deploy runbook, review checklist, test strategy |
| CUT | The code, config, or a tool supplies it; it is stale; it is generic advice; it duplicates another file | directory tree, dependency versions, “write clean code”, “use TypeScript”, a copy of the ESLint config |

Three CUT cases deserve care, because they look like information:

- **Facts with an authoritative source.** Name the source before cutting (“versions: `package.json` and the lockfile”). Cutting without naming a replacement is deletion, not forgetting.
- **Rules a tool already enforces.** They are not wrong, they are redundant. Keep at most a pointer to the tool.
- **Rules the user added after a specific incident.** They are usually KEEP, but often can be narrowed from a paragraph to one line, or moved to the directory where they actually apply.

When a line could be KEEP for safety and CUT for redundancy, it stays KEEP until the user says otherwise.

## 3. Estimate, do not pretend to measure

- If the host reports token counts for a file, use them and say so.
- Otherwise estimate and label it: Latin text ≈ 1 token per 4 characters; CJK ≈ 1 token per 1.3–1.6 characters. Round to a coarse number (hundreds, not units).
- Report the method in one line under the table. Never present an estimate as a measurement, and never promise a compression ratio the user can verify only by re-running.

## 4. Report template

Render in the user's language; keep the bin names `KEEP` / `MOVE` / `CUT`.

```
## 常驻指令审计（只读）

| 文件 | 行 | 内容摘要 | 分类 | 理由 | 替代来源 / 迁移目标 | 预计节省 |
|---|---|---|---|---|---|---|
| AGENTS.md | 12–30 | 目录树 | CUT | 可扫描 | `ls` / `tree` | ~600 |
| AGENTS.md | 41–55 | 迁移流程 | MOVE | 仅迁移时用 | skill: `db-migrate` | ~450 |
| AGENTS.md | 8 | 禁止直连生产库 | KEEP | 安全约束，代码不可推断 | — | 0 |

估算方法：<chars ÷ 4 / CJK ÷ 1.4 / 宿主实测>

优化前 <N> → 优化后 <M>（估算，压缩约 <P>%）
保留结构：<which files survive, at which scope, and their new job>
风险：<what could be lost or mis-loaded, and how it would be caught>
待确认：<the one decision that changes the plan>
```

Rules for the report:

- Every CUT row carries a replacement source; every MOVE row carries a target name.
- Group KEEP rows by the constraint they protect, so the user can see what the file is still for.
- End with the confirmation question, not with the plan already executed.

## 5. After confirmation

1. Edit only what the user approved; keep the diff visible and reversible.
2. Re-read the result against the KEEP rows: no safety constraint lost, no directory scope flattened into the root file.
3. If a rule moved into a skill, check it the way a user would: the skill's `name` matches its directory, `description` says **when** to use it rather than what it contains, long material sits beside it as a reference file, and the host lists it as loaded.
4. Report what changed, what was cut, and what now supplies each cut fact.

## 6. Keeping it slim (the four questions)

Before adding a line to a standing file, answer all four:

1. Can the code, config, or a tool supply it? → do not write it; CUT territory.
2. Does it apply to nearly every task in this scope? → if not, it belongs where that task starts.
3. Is it knowledge only this project has? → if not, it is generic advice.
4. Would it be better as a skill or a check? → procedures to a skill, deterministic rules to a linter, test, type, or CI.

A rule that fails all four questions will be read on every task and change nothing.

Standing files should read like a contract, not an encyclopedia: what must never happen, what only this project knows, and where to look next.
