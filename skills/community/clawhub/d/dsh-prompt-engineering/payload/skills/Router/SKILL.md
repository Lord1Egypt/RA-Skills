---
name: Router
description: >-
  路由技能（原 ThinkingEndpoint，v2 物理改名）。**任何提问开始前都应先加载本技能**。本技能不承载具体知识，只做路由：
  每轮先按 entry.yaml 责任链注入 ThinkingConstraint 约束，再按问题类别粗分发到 Mindware 事件节点或领域 index.yaml，
  命中后读顶层 skills/<slug>/SKILL.md。纯闲聊/简单确认可跳过。触发词：/Router、Router、思考入口、端点、路由。
---

# Router — 思考入口（端点，v2）

> 本文件 = frontmatter + 跳转。路由真源在 [index.yaml](./index.yaml)；全局入口门在 [../entry.yaml](../entry.yaml)。

## 每轮加载顺序（entry.yaml 责任链）

1. **先抛约束**：`../control/constraint.yaml`（ThinkingConstraint 铁律，每轮必抛，无例外）。
2. **事件注入**：技能变更意图 → `../Mindware/skill.mutate.yaml`；需加载技能 → `../Mindware/skill.invoke.yaml`。
3. **粗分发**：本目录 [index.yaml](./index.yaml) 按 `dispatch_keywords` 宽进，多领域命中按 `priority` 裁决。
4. **精覆盖**：领域 `ThinkingModule/<领域>/index.yaml` 用 coverage-rule v26 收口。
5. **命中读技能**：顶层 `skills/<slug>/SKILL.md`（物理扁平），未命中走 entry.yaml 的 `fallback`（声明取自通用知识）。

## 边界

- 本文件只做路由，不堆知识。
- 下钻到底仍未命中技能时，走 fallback 并声明，不臆造路径与结论。
- 真源是 YAML；旧 index.md 已删除，不再引用。
