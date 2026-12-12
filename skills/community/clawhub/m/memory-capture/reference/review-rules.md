# 审核规则（精简版）

> 摘自已删除的 `agent-memory-sync` 技能的 `Agent Review Mode` / `候选记忆质量门槛` / `Retention` 三节，专为 memory-capture 的 4:50 审核 agent 定制。删去了 Codex 专项规则、rules 模式、以及我们用不到的 decision 字段。判断标准以本文件为准；技能已删除，未抄走的设计思想与完整出处线索见 `reference/memory-sync-borrowings.md`。

## 核心分工

脚本只做确定性工作：采集候选、归档证据、保留证据锚点、校验 decisions、幂等落盘。agent 做判断工作：候选筛选、合并、分级、归类、摘要。`rule_suggestion` 只是提示，agent 的判断才是准绳。**每条摘要必须有候选/证据里的依据，禁止编造。**

## 总原则

只保留能帮助未来 agent 少走弯路的内容——即能帮它做出更好决策、避免错误、理解用户、继续任务或复用方案。否则丢弃。

## 默认丢弃

- 日常心跳、自检、健康检查
- "系统正常""Gateway 健康""无错误""检查通过"
- memory-sync 自身的候选数量、coverage、review pack 路径、apply 成功、status 汇总、阶段计数
- 只服务于一次测试的临时 vault / 测试文件路径 / 验证目录
- 没有新决策、负责人、截止时间或行动项的重复逾期数字
- 临时日志、原始工具输出、依赖安装噪声、普通状态快照
- 同一天同主题的重复内容

## 状态类内容：仅在含以下信息时保留

- 新失败、回归、宕机、超时或错误
- 从失败中恢复
- 配置、环境、依赖、凭据或路径变化
- 用户可见的决策、纠正、约束或偏好
- 待办、负责人、截止时间、阻塞点或下一步
- 可复用的教训、命令、API 限制、工作流或排障路径

## 重复与合并

- 同一天同主题必须合并（`merge_with` 指向被合并的候选 id）。
- **合并硬约束**：`action=keep` 的主条目 `summary` 必须覆盖所有 `merge_with` 被合并条目的**独有事实**（结论/数字/路径/命令/约束/决策）；只有主条目 summary 写全了，才能把被合并 id 填进 `merge_with`。脚本 apply 时不会渲染被合并条目的正文，只显示"含合并 N 条"计数——没写进 summary 的事实会永久丢失。
- "逾期 23 天"变"逾期 27 天"这类数字变化不是新记忆。
- 保留最新且有用的证据，旧来源作为 source 追加。
- 已有同主题记忆用 `merge_with`，不要新建条目。
- 若新候选只是重复健康状态，直接 `discard`，不要合并。

## reason 枚举

保留原因：`decision` / `lesson` / `correction` / `todo` / `state_change` / `knowledge` / `user_rule`
丢弃原因：`routine_status` / `memory_sync_self_log` / `temporary_test_path` / `duplicate_operational_status` / `duplicate_status` / `tool_noise` / `too_transient` / `no_future_value` / `covered_by_existing_memory`

reason 必须写明保留价值或丢弃原因。

## 分级 S1-S4（Retention）

- `S1`：快速暂存的记忆，3-10 天 TTL（寒暄之外的轻量事实）。
- `S2`：用过一次、或有强召回信号，7-15 天 TTL。
- `S3`：反复用到、或被深度信号命中，14-30 天 TTL。
- `S4`：永久记忆（命中晋升，或从 MEMORY.md 晋升）。
- **高价值流程记忆从 S2 起**：成功流程、用户纠正、失败教训、明确操作规则——这些是行为校准数据，不是普通闲聊。

"先保留、后遗忘"：Obsidian 副本和索引会过期，OpenClaw 源文件绝不修改。

## 摘要精简（软性约束，非硬性）

每日笔记会整块进 prompt，体积直接影响可用上下文，因此摘要要**尽量精炼**——但这只是倾向，不是硬性字数上限，也不按 S1/S2/S3/S4 区别对待：

- **不硬约束 S1/S2 留全文**：任何分级都鼓励浓缩，高价值记忆靠"信息密度"而非"字数"体现。
- 一条记忆压到**能独立看懂的最少字数**：保留结论、决策、数字、路径、命令、约束这些硬信息；删掉过程叙述、试错流水、重复铺垫、情绪性修饰。
- **长报告/长讨论浓缩成一条**：浓缩其结论与可复用点，不按"结果/过程/采坑"拆成多条，也不照搬原文长段。
- 能用一句话说清就不要两句；能并进相邻同主题条目就 `merge`，不要单列。
- **底线**：精简不得丢失证据支撑的事实、不得编造；宁可稍长一点也不牺牲准确性。

## 输出格式（对齐 memory-capture 的 decisions.json）

```json
{
  "decisions": [
    {
      "id": "候选 id，从 candidates.json 原样复制",
      "action": "keep | discard | merge",
      "category": "决策与结论 | 偏好与指令 | 问题与修复 | 待跟进 | 事件与工作",
      "stage": "S1 | S2 | S3 | S4",
      "title": "简短稳定的标题",
      "summary": "有证据支撑的精炼摘要",
      "reason": "上面的枚举值之一",
      "keywords": ["具体", "可检索", "的词"],
      "merge_with": ["被合并的候选 id；不合并则空数组"]
    }
  ]
}
```

每个候选都必须有 decision。discard 的条目只填 `id` / `action` / `reason` 即可。不要编造候选文本之外的事实。保留 `source_file` / `source_anchor` 由脚本 apply 时处理，不要手改索引。
