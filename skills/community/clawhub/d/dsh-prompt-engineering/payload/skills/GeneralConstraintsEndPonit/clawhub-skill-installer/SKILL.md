---
name: clawhub-skill-installer
description: 从 ClawHub 安装、更新、替换、卸载技能，并投递到 DSH 一类只扫描单层目录的技能加载器。专治「clawhub 装完了但技能列表里看不到」「技能显示未提供简介/告警」——因为 clawhub 固定写进 @owner/slug 两层、入口可能小写成 skill.md，而 DSH 只认 skills/<名字>/SKILL.md 且要求 YAML frontmatter 含 name 和非空 description。触发场景：用户要安装 ClawHub 技能、说 clawhub install 装了但不显示、技能在 D:\dsh_home\skills、技能被标记过期/异常/未提供简介、要求铺平/同步/批量装/更新全部/卸载/替换某个技能、排查 @owner 嵌套、skill.md 大小写或 frontmatter 缺失。
---

# ClawHub → DSH 技能安装器

## 根因（先理解再动手）

有三个独立原因会让技能在 DSH 里「看不到」或显示异常：

1. **`@owner` 多一层。** `clawhub install` 的落盘路径在源码里是固定的：

   ```js
   skillTarget(dir, ref) = ref.ownerHandle ? join(dir, `@${ref.ownerHandle}`, ref.slug) : join(dir, ref.slug)
   ```

   没有任何参数能取消 `@owner`。DSH 只扫 `skills/<名字>/SKILL.md` 单层，`@ivangdavila` 会被当成没有入口文件的坏包，整层跳过。

2. **入口文件名大小写。** DSH 找精确的 `SKILL.md`；包内若是 `skill.md`（常见于 Windows 打包），文件能拷过去但技能不显示。

3. **缺少 YAML frontmatter。** DSH 需要文件顶部的 `---` 块里有非空 `name` 和 `description`。只有正文的旧包会显示「未提供简介」并带告警，也无法被技能路由正确触发。

前两个问题由 `sync` 自动处理；第三个问题不能凭空补写，`install` / `replace` 会拒绝发布，`verify` 会报错，必须换包或修包。

## 解决方案：双目录

```
<ROOT>/
├── _clawhub_src/            ← registry 工作区，保留 @owner 结构与 lock.json，供 clawhub 自己用
│   ├── .clawhub/lock.json
│   └── skills/@owner/slug/
└── skills/                  ← 加载器扫描区，铺平成 slug/
    └── slug/SKILL.md
```

`_clawhub_src` 让 `clawhub update` 继续正常工作；`skills` 只放铺平副本。两者由 `sync` 打通。手工放入 `skills` 的目录不会被 `sync` 删除，`verify` 会把它列为 flat-only。

## 工作流

用 `scripts/dsh-skills.mjs`（Node 实现，无第三方依赖；Windows 上用 `scripts/dsh-skills.bat` 代跑）。默认 `--root` 取 `$DSH_HOME`，否则 `D:\dsh_home`。

```bash
# 1. 建目录
node scripts/dsh-skills.mjs init --root D:\dsh_home

# 2. 安装（可一次多个）；验证后自动铺平
node scripts/dsh-skills.mjs install ivangdavila/vue ivangdavila/nginx

# 3. 替换过期技能：先装新包并验证，成功后才删除旧包；新包失败时旧包原样保留
node scripts/dsh-skills.mjs replace sql-server-toolkit vince-winkintel/sql-server-skills

# 4. 校验：入口文件名、frontmatter、冲突、是否已同步、索引可达性，失败返回非零
node scripts/dsh-skills.mjs verify --root D:\dsh_home

# 5. 让用户回 DSH 刷新技能列表（通常要重开会话）
```

日常命令：

| 命令 | 作用 |
|---|---|
| `init` | 创建 `<root>/skills` 与 `<root>/_clawhub_src` |
| `install <ref...>` | staging 安装后校验并自动 sync；有失败或无效包时返回非零 |
| `replace <old> <new>` | 先安装并校验新包，成功后卸载 `<old>`；失败则保留旧包 |
| `sync` | 重新铺平并校验（自动把 `skill.md` 归一化为 `SKILL.md`） |
| `sync --dry-run` | 只报告会同步哪些，不动文件 |
| `verify` | 检查缺失/小写入口、frontmatter、残留 `@owner`、slug 冲突、未同步项、**索引可达性**（技能未登记父级 index.md、index.md 断链）；**递归进入端点树中间节点**（有 index.md 无 SKILL.md 的目录），不误报 |
| `list` | 显示 staging 里被追踪的技能与版本 |
| `update` | `clawhub update --all` 后自动 sync |
| `remove <slug\|owner/slug>` | 同时清 staging 与 skills；删掉冲突的一方后自动补齐剩余包 |

前置条件：`npm i -g clawhub` 已装。若 `clawhub` 不在 PATH，用 `CLAWHUB_BIN=<绝对路径>` 覆盖。

## 必须守住的不变量

1. **只对 staging 做 install/update/uninstall，用 sync 投递到 `skills`。** 直接改 `skills` 会在下次 sync 时被覆盖。
2. **不要删 `skills/<slug>/.clawhub/`。** 每个技能包内自带 origin/hash 元数据，是 update 的校验依据。
3. **同名 slug 必须人工裁决。** `sync` 遇到 `@ownerA/vue` 与 `@ownerB/vue` 会**整体跳过该 slug 并报冲突**，不猜——宁可少一个也不装错包。用 `remove owner/slug` 留一个后会自动重跑 sync。
4. **`--workdir` 是全局选项，必须写在子命令之前**：`clawhub --workdir X install Y`，不是 `clawhub install Y --workdir X`。
5. **装完必须 verify。** `install` 的退出码不代表 loader 能识别，唯一判据是 `skills/<slug>/SKILL.md` 存在、含有效 frontmatter 且没有 `@` 目录。
6. **替换用 `replace`，不要先 remove 再 install。** 先删旧包会让新包安装失败时两头空；`replace` 在验证新包通过后才删旧包。
7. **`sync` 只归一化入口文件名，不伪造 frontmatter。** 缺 `name` / `description` 的包必须换包或由作者修包。

## 选包前先看这几个信号

ClawHub 上大量技能是批量生成的空壳，装错比不装更糟（污染技能描述、抢占路由）。

- **frontmatter 是硬门槛**：`clawhub inspect <ref> --json` 的 `skill.description` 应以 `---` 开头，且包含 `name:` 与非空 `description:`。
- **看 SKILL.md 行数与正文密度**：少于 50 行基本是空壳；`ui-designer` 有个 1.8k 下载量的包正文只有 9 行，且混入了别人的 prompt 片段。
- **看 description 是否列了具体触发词**。模板空话「Use when 用户需要 xxx 相关功能时使用」永远触发不了。
- **看 `moderation`、下载/安装数、版本更新记录**，但不要把下载量当唯一依据。

装前可用 `clawhub inspect <ref>`，或先 `install` 再看 `skills/<slug>/SKILL.md`。已实测可用的技能清单与版本见 [references/verified-skills.md](references/verified-skills.md)。

## 排障

| 现象 | 原因与处理 |
|---|---|
| DSH 只显示部分技能 | `skills` 里有 `@owner` 目录 → 跑 `sync`，再跑 `verify` 确认 |
| 技能显示警告 / 「未提供简介」 | 缺 frontmatter 的 `name` 或 `description` → 用 `replace` 换有 frontmatter 的包 |
| 技能目录有文件但列表不显示 | 入口是 `skill.md`；跑 `sync` 归一化，`verify` 会检查精确文件名 |
| `Skill not found or unavailable to this account` | 引用写错或该包已下架；用 `clawhub search` 拿准确 reference |
| `Downloaded skills.sh folder hash does not match...` | `skills-sh:` 前缀条目当前全部装不上，换非 `skills-sh:` 的同功能包 |
| `update` 后 DSH 又变少 | update 只改 staging，忘记 `sync` |
| 装了但触发不了 | 描述与请求语不匹配，或同类多个技能互相抢占，只留一个 |
| verify 报 flat-only | 该技能是手工放进 `skills` 的，不受 staging 管理；被覆盖风险需自行确认 |

CLI 路径语义、退出码与错误原文对照见 [references/clawhub-cli.md](references/clawhub-cli.md)。
