# dsh-prompt-engineering（便携分发包 v1.0.0）

生成时间：2026-12-16T13:46:05.415Z

## 结论

方案**可行，但需要改形态**：`D:\dsh_home\skills` 是一个多 Skill 的目录树，原样不能直接作为 ClawHub 的一个 Skill 发布。ClawHub Skill 是“一个文件夹 + 根 `SKILL.md` + 普通附件”，而 DSH 只扫描扁平 `skills/<slug>/SKILL.md`。因此本包把它包装为一个独立的 `dsh-prompt-engineering/` 分发目录：根 `SKILL.md` 是入口/恢复说明，原树放 `payload/`，再由无网络 bootstrap 还原到目标 DSH_HOME（安装 ≠ 自动激活）。

## 本次备份位置（D:\dsh_home\BackUp）

- `dsh-skills-full-20261216-213052.zip`：原始 `skills/` 树的逐字节快照，292 个文件，完全未改源树。
- `AGENTS-20261216-213052.md`：原 AGENTS.md 副本。
- `dsh-prompt-engineering/`：上传用目录（本包）。
- `dsh-prompt-engineering-1.0.0.zip`：本包的 ZIP 归档（含顶层 `dsh-prompt-engineering/`）。

## 发布边界

- 只发布根 `SKILL.md` + `payload/` + `scripts/` + `manifest.json` + README；不要单独发布 payload 下的某个嵌套 SKILL.md。
- 发布不收隐藏目录、符号链接与 macOS 元数据。本包生成时已剔除 `.clawhub/`、`_meta.json`、`_skillhub_meta.json`、`.bak*`。完整源树仍在原始快照中。
- 随库第三方技能共 20 个，均来自 ClawHub；其 ref 与版本在 `manifest.json` 的 `upstreamSkills`，打包内容属于分发恢复资料，请保留来源并遵守 ClawHub 的许可约定。若不想发布第三方技能，删除 `payload/skills/` 下这些第三方目录后重打包；核心框架自带 skill-extend/约束/安装器等会保留。
- 本次未代用户推送，也没有登录或读取任何凭据；仅完成本地备份与抽离。

## 校验方式

```powershell
cd "D:\dsh_home\BackUp\dsh-prompt-engineering"
node scripts/verify.mjs
```

`verify.mjs` 核对 manifest 中每个 payload 文件的 SHA-256，并在临时目录真实执行 bootstrap → validator → check-constraint → installer verify；不改动正式 DSH 树。

## 还原到新机器

```powershell
# 解压 dsh-prompt-engineering-1.0.0.zip 后进入目录，或直接进入 dsh-prompt-engineering
node scripts/bootstrap.mjs --target C:\Users\<你>\dsh_home
```

bootstrap 的规则：

1. 预检冲突；默认存在同名不同内容文件则中止且**不写任何文件**；`--force` 才覆盖。
2. 已有不同的 AGENTS.md 不覆盖，写 `AGENTS.portable.md` 供合并。
3. 只写 payload 对应文件，不删除其他技能；不复制 `_clawhub_src`。
4. 重写副本里的 `D:\dsh_home` 路径为 `--target`；约束预算文件使用 `<DSH_HOME>` 占位。
5. 还原后跑三项传承校验；都通过才报告 bootstrap PASS。

## 已知遗留（源树原有，本次未修语义）

- `coverage-sandbox.mjs` 依赖已删除的 v1 `index.md`，在 v2 运行即 ENOENT；覆盖规则正文与 `check-constraint` 仍保留。
- `ExtensionSkill/SKILL.md` 指向缺失的 `./index.md`。
- 原 `Readme.md` 与 installer README 仍有“自动写索引”等旧口径；现行脚本只校验并报漂移。`AGENTS.md` 有类似旧句。以 YAML 真源 + validator 实测为准。
- YAML 是给模型的流程数据/校验真源，不会被 DSH/OpenClaw 自动执行；真正按规则运行取决于宿主加载 AGENTS.md/技能后模型的遵循。

## ClawHub 上传（人工执行）

网页端：如果 ClawHub 接受文件夹/压缩包，上传 `dsh-prompt-engineering-1.0.0.zip` 或 `dsh-prompt-engineering/`；若只接受 CLI：

```powershell
clawhub login
clawhub publish "D:\dsh_home\BackUp\dsh-prompt-engineering" --slug dsh-prompt-engineering --version 1.0.0
```

可选 dry-run（需登录状态；本次未执行）：`clawhub publish "D:\dsh_home\BackUp\dsh-prompt-engineering" --slug dsh-prompt-engineering --version 1.0.0 --dry-run`。

Slug `dsh-prompt-engineering` 目前用 `clawhub search dsh-prompt-engineering` 未查到同名条目；真正的归属以你登录后的发布结果为准。
