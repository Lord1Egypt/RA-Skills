---
name: skill-extend
description: 在 v2 提示词工程架构（物理扁平 + YAML 真源 + Mindware 责任链）中安装、扩展、替换、移出 Skill 的实操手册。触发场景：用户要装新 Skill、装完技能不显示/未登记、要把技能移到顶层、要删除或卸载技能、要新建领域或新增 Mindware 事件节点、要校验索引一致性。
---

# skill-extend — Skill 安装 / 扩展 / 移出手册（v2）

> 适用：`D:\dsh_home\skills`（物理扁平：每个技能 `skills/<slug>/SKILL.md`；领域归属记在 `index.yaml` 的 `domain` 字段）。

## 0. 目录地图

| 路径 | 角色 |
|---|---|
| `skills/entry.yaml` | 唯一入口门：声明 Mindware 管道顺序 |
| `skills/Mindware/*.yaml` | 责任链节点（session.always / skill.mutate / skill.invoke） |
| `skills/Router/index.yaml` | 控制层粗分发：dispatch_keywords + priority + framework_nodes |
| `skills/ThinkingModule/<领域>/index.yaml` | 领域层：每技能 id/path/dispatch_keywords/coverage_keywords |
| `skills/Tooling/index.yaml` | 工具链（唯一可写层）登记 + `Tooling/validator.mjs` |
| `D:\dsh_home\_clawhub_src` | staging 源（clawhub 的 @owner/slug 结构），`sync` 从这里铺平到顶层 |
| `skills/<slug>/SKILL.md` | 技能本体（**唯一会被 DSH 扫描到的位置**） |

## 1. 安装新 Skill（ClawHub 来源）

```powershell
$inst = 'D:\dsh_home\skills\GeneralConstraintsEndPonit\clawhub-skill-installer\scripts\dsh-skills.mjs'
node $inst install <owner>/<slug> --root D:\dsh_home     # 装到 staging 并自动铺平到 skills/<slug>/
node $inst replace <old-slug> <owner>/<new-slug> --root D:\dsh_home   # 验新留旧，失败保旧
node $inst remove <slug> --root D:\dsh_home              # 卸载（staging + 顶层）
```

装完必做（缺一即「装了但不显示 / 无法路由」）：

1. `node D:\dsh_home\skills\Tooling\validator.mjs` —— 新技能会报 `not indexed: <slug>/SKILL.md`。
2. 手工在对应领域 `index.yaml` 的 `skills:` 加一条（见 §2）。
3. 复跑 validator 直到 `PASS`；再跑 `node $inst verify --root D:\dsh_home`。
4. **重开新会话**：DSH 在会话启动时扫描技能目录，才会出现在 catalog。

> 注意：installer 的 `syncIndexes()` 不再自动写索引，只调 validator 报漂移；YAML 条目（domain/keywords/priority）需手工/由 Agent 补。

## 2. 手工新增/扩展 Skill（非 ClawHub、直接写文件）

1. 建目录 `skills/<slug>/SKILL.md`，开头必须有 YAML frontmatter，且含非空 `name:` 与非空 `description:`（否则 DSH 显示「未提供简介」并告警 / 无法路由）。
2. 在领域 `index.yaml` 的 `skills:` 下加一行：

```yaml
  - { id: my-skill, path: ../../my-skill/SKILL.md,
      dispatch_keywords: [触发词1, 触发词2],
      coverage_keywords: [覆盖判定词] }
```

   相对路径从该 `index.yaml` 所在目录算（领域 index 在 `skills/ThinkingModule/<领域>/`，故为 `../../<slug>/SKILL.md`）。
3. 若属新领域：建 `skills/ThinkingModule/<新领域>/index.yaml`（含 `domain` / `priority` / `skills:`），并在 `Router/index.yaml` 的 `dispatch:` 加一条（domain + dispatch_keywords + priority + index）。
4. 若属框架/约束类（如约束技能）：登记到 `Router/index.yaml` 的 `framework_nodes:`。
5. 跑 `validator.mjs` 直到 `PASS`。

## 3. 移出 / 删除 Skill

- ClawHub 来源：`node $inst remove <slug> --root D:\dsh_home`；再从领域 `index.yaml` 的 `skills:` 删掉对应条目。
- 手工技能：直接删 `skills/<slug>/` 目录（先备份）；再从 `index.yaml` 删条目（框架类从 `framework_nodes:` 删）。
- 删完跑 `validator.mjs`；断链/孤儿会直接报错（`ERR broken ref` / `ERR not indexed`），修到 `PASS`。
- 若该领域已无技能：保留领域 `index.yaml` 或在 `Router/index.yaml` 摘除对应 dispatch 条目。

## 4. 新增 Mindware 事件节点（扩展责任链）

1. 新建 `skills/Mindware/<id>.yaml`：`id / trigger (always|event) / order / action (inject|validate) / path / enabled`。
2. 在 `skills/entry.yaml` 的 `pipeline:` 按顺序加一条 `- id: ... ref: ./Mindware/<id>.yaml`。
3. order 只是配置数据（小者先）；`inject` 型只叠加不短路，只有 `validate` 型可短路到 fallback。
4. 跑 `validator.mjs` 确认 ref 可达。

## 5. 校验与守门（每次改动后必跑）

| 命令 | 作用 |
|---|---|
| `node D:\dsh_home\skills\Tooling\validator.mjs` | YAML 真源全检：ref 断链 / 未登记孤儿 / frontmatter / entry 管线闭合。PASS 才收工 |
| `node D:\dsh_home\skills\GeneralConstraintsEndPonit\ThinkingConstraint\check-constraint.mjs` | 约束预算与形态断言（≤3500B、9 条、2 行记录、chain-exec ≤4000B） |
| `node ...\clawhub-skill-installer\scripts\dsh-skills.mjs verify --root D:\dsh_home` | 入口文件名、frontmatter、staging 同步、索引可达性 |

## 6. 自举与安全

- **自举铁律**：升级 installer 自身不得用 installer 升级 installer（执行体被替换会半迁移），须手工「备份 → 替换 → 校验」。
- 删除/移动前先做快照：`Copy-Item -Recurse D:\dsh_home\skills D:\dsh_home\skills-snapshot-<时间>`（快照放在 skills 外，避免被扫描）。
- 装完没验证 = 没完成：`verify` 退出码 0 且 `validator` PASS 才算成功。
