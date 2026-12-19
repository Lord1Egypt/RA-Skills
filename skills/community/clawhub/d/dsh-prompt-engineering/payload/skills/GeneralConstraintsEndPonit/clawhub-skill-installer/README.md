# clawhub-skill-installer — 操作说明与归档

统一管理 DSH 技能安装/落点/删除/校验与索引同步。技能版权威入口为 `SKILL.md`（frontmatter 非空 name+description、文件名精确大写）。

## 命令速查（均在脚本目录运行：`node scripts\dsh-skills.mjs <cmd>`）

| 命令 | 作用 |
|---|---|
| `install <owner>/<slug>...` | 从 ClawHub 安装并铺平，自动加索引行 |
| `install -f <相对路径> <ref>` | 指定落点（如 `-f GeneralConstraintsEndPonit`），目录不存在自动创建并生成 index.md、登记父级索引 |
| `initdomain <相对路径>` | 手动创建空领域目录 + index.md + 父索引登记 |
| `remove <slug...>` | 按实际位置删除技能并同步索引树 |
| `replace <旧> <新ref>` | 先装新、校验通过才删旧；失败保留旧 |
| `update` | 更新全部 staged 后铺平 |
| `sync` | 重新铺平 staging→flat（已有 flat 副本的技能自动跳过） |
| `indexsync` | 手动修复索引树（补齐缺失行、清除失效行） |
| `verify` | 万能体检：入口/frontmatter/冲突/索引可达性，非零即有问题 |
| `list` | 查看 staging 已追踪技能 |

## 布局与注入约定
- 技能一律**嵌套**在端点树下（默认 `ThinkingModule/SoftwareDevelopment\`，约束类 `GeneralConstraintsEndPonit\`），**不放顶层**——顶层只放端点，保证 `注入完全由索引链决定`，技能 description 不被 DSH 自动常驻注入。
- 新技能默认落 `SoftwareDevelopment`，可用 `-f` 改落点；索引行随落点自动生成（父目录含 index.md 即就近登记）。
- 已有 flat 副本（任意位置）的技能不会被重复铺平。

## 归档包（可移植快照）
- 位置：`D:\dsh_home\BackUp\dsh-skill-arch-v1.0-20261216.zip`（新机器解压即可用）。
- 内容：`GeneralConstraintsEndPonit`（约束体系+校验器+本安装器）、`ThinkingEndpoint`、`ThinkingModule`（SoftwareDevelopment 及全部技能，含 dotnet-expert）、`AGENTS.md`、本目录 `README.md`。
- 快照口径：2026-12-16 索引链架构 v1 冻结态 + 安装器 v1（-f/自动建域/索引自动同步/删除同步）。

## 恢复步骤（新机器）
1. 解压 zip 到 `<DSH_HOME>`（默认 `D:\dsh_home`），使 `skills/` 与 `AGENTS.md` 就位；
2. `node skills\GeneralConstraintsEndPonit\clawhub-skill-installer\scripts\dsh-skills.mjs verify`（期望 passed）；
3. `node skills\GeneralConstraintsEndPonit\ThinkingConstraint\check-constraint.mjs`（期望 PASS）；
4. 新会话加载 AGENTS.md 后，索引链即生效；装新技能用上面命令速查。

## 已知边界
- 顶层布局仅用于兼容「单层扫描」的旧环境；本机统一嵌套。换环境时若加载器不递归，需按目标环境把技能迁回顶层（相对路径索引自动跟随）。