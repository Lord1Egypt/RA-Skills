# 0.6.0 多模型成员

使用独立账本，每行均为 python -I agent-crew/scripts/agentcrew.py --home <项目账本> 后的参数。先以模拟模式体验。

```text
init --mode standard --budget 0
member writer mock demo-a
member checker mock demo-b
add first "检查样本" --member writer
add second "独立复核" --member checker
pair first second
members
```

真实调度需用户先授权调用来源与预算。只在 CLI 确认支持指定型号、会话关闭额外付费时使用。示例是参数说明，默认不运行。

```text
member planner antigravity gemini-4-hydrogen-low
member reviewer antigravity gemini-4-neon-low
add plan "给出一项并发安全约束" --member planner
add check "提出一项隔离测试" --member reviewer
pair plan check --live antigravity
show plan
approve plan <hash> "已核实交付物"
add follow "依据收到的建议设计测试" --member reviewer
send plan follow "经过审核、允许共享的摘要"
run --only follow --live antigravity --exe <已探测到的agy绝对路径>
```

- 同一工具同一型号串行。standard 最多 2 个工作位置，deep 最多 4 个，其中反重力最多 2 个不同型号并行。积分试验可用 pair ID1 ID2 --live workbuddy，每项须先单独授权，仅限当前在列的允许型号。pair 逐项检查，不保证两个任务同时获批。请检查回执及各任务状态，额度不足时可能只有一个启动。
- 角色验收后自动沉淀到独立记忆库（`role_memories`）与最近摘要（`role_notes`），重做后通过的还会自动沉淀避坑教训（`pitfall`）；后续同角色任务自动注入置顶规范与相关长期经验，严格按成员隔离。可用 `memory add/list/search/pin/archive/export --member <成员名>` 管理（仅项目本地，禁止 `--global`），可用 `--no-memory` 关闭读取。跨角色只发送经过审核的摘要，不传密钥。成员不能用 `--session` 或 `--model` 覆盖绑定，换人需创建新任务。
- 跨成员交叉审查：创建任务时可用 `--member <作者> --peer-member <审查者>`（需为不同成员且不同工具或型号），交付后执行 `review <任务ID>` 由审查成员独立复核，审查提示词仅读取审查者自身规范、不泄露作者私密记忆；可用 `handoffs [--member <成员名>] [--id <任务ID>]` 查看定向交接与交叉审查轨迹。
- 提问与任务续接：用 `questions` 列出所有 `waiting` 待答复问题及 `ref`；主管答复 `answer <任务ID> <ref> "<回复>"` 后自动回到 `queued`，续跑时提示词自动携带成对的问答历史（`Q&A history`）。若为 WorkBuddy 积分白名单型号在答复后需要续跑，须再单独执行 `allow-points-once <任务ID> --resume` 临时授权一次（仅对已答复的 `turn>0` 任务生效）。
- 成员管理与团队搭建器：注册成员时可附带 `--role / --title / --instructions / --skills`，后续可用 `member-update` / `member-remove` 维护。内置 `video`（视频制作）、`design`（平面设计）、`dev`（软件开发）三套团队模板，支持 `team templates`、`team show <预设>`、`team apply <预设> [--override name=tool:model ...] [--replace]` 与 `team save <自定义ID>`。自定义预设仅导出角色配置，严格与项目私有记忆、任务和凭证隔离保存。
- 本地共享 Skill 库：支持 `shared`（跨工具/跨项目复用）与 `project`（`<home>/skills` 项目私有）两级范围。通过 `skills add-root <目录> --scope shared`、`skills scan`、`skills list` 与 `skills assign <成员> <技能名...>` 索引和绑定；同名技能发生跨范围或跨目录重名时，`scan` 会显式输出 `conflicts` 冲突告警（默认 `project` 优先于 `shared`），不同工具的成员绑定同一共享 Skill 时自动复用同一份 `SKILL.md`。
- WorkBuddy 使用同一个 CodeBuddy 入口。hy4flash-free 必须仍列在清单中且返回零美元回执。若已下线则暂停。仅对明确允许消耗少量套餐积分、确认没有付费回退的 hy3、hy4.1-flash 或 glm-5.3-flash 新任务，可用 allow-points-once <任务ID> 临时授权一次，十分钟有效。执行前消耗授权，失败不返还。积分余额不能通过 CLI 独立核实。其他积分型号不开放，禁止自动回退。
- 看板中的已实测取自本项目最近 100 条任务中已验收的成员交付，以指定型号为准。CLI 列表有缓存，执行前重新核验。Codex 支持单任务指定，未开放同工具多成员并行。

