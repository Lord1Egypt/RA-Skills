# DSH 常驻指令

> 本文件由 `@deepseek-ai/dsh-agent-instructions` 在每个会话首个请求时自动加载，作用于本机所有会话。
> 修改后新会话生效；同一会话内若文件变更，下一次请求会收到变更通知。

## 1. 思考入口（每轮必走）

每次回答前，先加载唯一入口门（YAML 真源）：

```
D:\dsh_home\skills\entry.yaml
```

`entry.yaml` 声明责任链装配顺序，**按管道顺序读取**：

1. `Mindware/session.always.yaml` → `control/constraint.yaml`：注入思考约束（每轮必抛，无例外，未命中领域也生效）。
2. `Mindware/skill.mutate.yaml`：技能安装/替换/卸载/同步时，注入写入纪律（事件触发）。
3. `Mindware/skill.invoke.yaml`：需加载技能时，注入读取纪律（事件触发）。
4. `Router/index.yaml`：控制层宽进粗分发 → 领域层 `ThinkingModule/<领域>/index.yaml` 用 coverage-rule v26 精覆盖收口 → 命中则读顶层 `skills/<slug>/SKILL.md`（物理扁平）。
5. 未命中任何领域 → 走 `entry.yaml` 的 `fallback`（通用知识，须声明）。

多领域命中按 `Router/index.yaml` 的显式 `priority` 裁决。技能物理扁平位于 `skills/<slug>/SKILL.md`，领域归属记在 `index.yaml` 的 `domain` 字段（逻辑分组）。

**约束在管道第一步无条件注入；`validate_dsh_ui` 类校验工具不可用时按两次止损处理。**

## 2. 跳过条件（满足任一即可跳过加载）

- 纯闲聊、寒暄、简单确认（如「好的」「继续」）
- 当前轮已在本会话内加载过入口，且问题类别未变

跳过时不必声明，但不得因此漏掉与问题相关的领域技能。

## 3. 技能读取纪律

- **按需加载**：同一会话内同一技能只读一次。
- **失败止损**：读文件或调用工具连续失败 2 次，立即停止重试，改用已有证据作答并说明限制。
- **不臆造**：读不到就说读不到，不编造文件名、路径、接口、结论。
- **机制层与环境层分开答**：机制上应该怎么做 ≠ 当前环境能不能做。

## 4. 技能管理约定

- 安装/更新/替换/卸载技能统一走 `GeneralConstraintsEndPonit\clawhub-skill-installer`（脚本已改为铺平到 `skills/<slug>/` 顶层）。
- 技能增删后 installer 自动同步各级 `index.yaml`（YAML 为唯一真源）；装完须跑 `Tooling/validator.mjs` 确认无断链/孤儿/未登记。
- 同一类目下多个技能互相抢占，只保留覆盖更全的综合技能。
- 旧 `index.md` 仅作历史基线，不再是真源；真源冲突时以 `index.yaml` 为准。

## 5. 本地文件操作

- 需要读写本地文件时，优先用 `cua_run_code`（本地 Node 执行环境，可直接访问文件系统）。
- `rw_*` 系列是 SSH 远程工具，本机 Web/Desktop 会话通常未注册，不要反复尝试激活。

