# index-sync — 技能增删后的索引同步规则

> 由 clawhub-skill-installer 在每次 install / update / replace / uninstall / sync 成功后执行。
> 目的：保证 `skills/entry.yaml` 真源链**始终可达**每一个已安装技能。
>
> **v2 架构（物理扁平 + YAML 真源）**：技能物理铺平到 `skills/<slug>/SKILL.md`；
> 领域归属与路由写在各级 `index.yaml`（domain / dispatch_keywords / coverage_keywords / priority）。
> `index.yaml` 是唯一真源，旧 `index.md` 仅作历史基线。installer 的 syncIndexes() 不再自动写 MD 表格，
> 改为调用 `Tooling/validator.mjs` 校验 YAML 真源一致性；发现漂移时须手工/由 Agent 修正 `index.yaml`。

## 同步范围（v2 YAML 真源）

| 变更类型 | 需要更新的索引 |
|---|---|
| 新增技能 | 对应领域 `ThinkingModule/<领域>/index.yaml` 的 `skills:` 加一条 `{id,path,dispatch_keywords,coverage_keywords}`；技能铺平到顶层 `skills/<slug>/` |
| 删除技能 | 从上述 `skills:` 删掉该条；若 domain 空了检查是否保留该领域 |
| 替换技能（旧→新） | 改写该条的 id/path/触发词；`dispatch_keywords`/`coverage_keywords` 取自新技能 frontmatter description |
| 新增约束/框架类技能 | `Router/index.yaml` 的 `framework_nodes:` 加一条 ref |
| 新增领域 | `Router/index.yaml` 的 `dispatch:` 加一条（domain/priority/index），并建 `ThinkingModule/<领域>/index.yaml` |
| 任何变更 | 最后跑 `Tooling/validator.mjs`，要求 PASS（无断链/孤儿/未登记/bad frontmatter） |

## 执行步骤

1. 读目标技能 `SKILL.md` 的 frontmatter，取 `name` 与 `description` 首句作为索引描述。
2. 判定归属分类（语言/框架、容器、CI/CD、运维、数据库、文档，或约束类）。
3. 在对应 index.md 的表格中增/删/改一行，保持列结构一致。
4. 若描述超过 40 字，截断到 40 字以内并保留关键触发词。
5. 校验：从 `ThinkingEndpoint/index.md` 出发，逐跳确认路径真实存在（文件可 stat 到）。

## 自动化状态

`verify` 已实现本文件的硬失败项：遍历 `skills/` 下所有 `index.md`，收集相对链接，检查
① 父目录有 index.md 的技能是否被登记（报 `not indexed: <路径>`）；② 索引链接是否指向不存在的文件（报 `broken index link: <路径>`）。
`ThinkingEndpoint`、`GeneralConstraintsEndPonit`、`ThinkingModule` 等**中间节点**（有 index.md 但无 SKILL.md）不作为技能登记对象，`verify` 会递归进入其子目录继续检查，而非报「no SKILL.md」。

## 校验口径

- **硬失败**：索引里的路径指向不存在的文件；已安装技能在索引里查不到；**技能附属文件（模板/脚本/归档）未登记到所属索引**。
- **提示**：索引描述与技能 frontmatter 明显不一致（可能是技能内容更新了）。

## 反例

- 装完技能只 verify 不写索引 → 技能在磁盘上但端点树走不到，下次提问不会被加载。
- 索引里写死绝对路径 → 换机器或改目录即失效；一律用相对路径。
