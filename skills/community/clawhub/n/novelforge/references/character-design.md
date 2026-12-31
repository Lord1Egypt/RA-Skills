# Character design

A character file should be short enough to load when needed and precise enough
to test continuity.

```json
{
  "id": "character.example",
  "type": "character",
  "name": "Project-defined",
  "goal": "",
  "fear": "",
  "constraint": "",
  "values": [],
  "voice": {"rhythm": "", "avoidances": []},
  "knowledge": [],
  "relationships": [],
  "state": {},
  "personality": {
    "core_temperament": "",
    "current_flaw": "",
    "arc_direction": "",
    "resistance": 0.7,
    "pressure_log": []
  }
}
```

## Personality fields

| Field | Description |
|---|---|
| `core_temperament` | 角色底色性格（如"刚直"、"多疑"、"懦弱"），建立后极少改变 |
| `current_flaw` | 当前最突出的性格缺陷或盲区，是弧光推进的目标 |
| `arc_direction` | 弧光走向的一句话描述（如"从多疑走向信任"） |
| `resistance` | 抗变阈值，0–1 浮点数。值越高越难改变（固执≈0.8，圆滑≈0.3）。默认 0.7 |
| `pressure_log` | 压力事件列表，由结算层写入，不由蓝图或正文直接修改 |

### pressure_log entry

```json
{"chapter": "v01-c003", "event": "被师兄出卖", "weight": 0.2, "toward": "trust→distrust"}
```

## 弧光四要素与章节关联 (Arc plan)

每个主要人物在「规划」阶段登记 `arc_plan`，四要素各自绑定承载章节；实际发生
记录在 `arc_actual`，由复盘回填：

| 要素 | 字段 | 含义 | 关联章节 |
| --- | --- | --- | --- |
| 目标 | `goal` | 人物当前想要什么 | 起点章节 |
| 转折 | `turning_point` | 显性转折场景 | 转折所在章节 |
| 代价 | `cost` | 为转折付出的代价 | 代价发生章节 |
| 归宿 | `ending` | 结局落点 | 收束前必须已审的章节 |

`arc_plan.chapters` 列出计划承载弧光节点的章节 ID（如 `v01-c003`）。

规则：

1. 复盘（章组 / 卷末 / 终局）必须比较 `arc_plan` 与 `arc_actual`，产出偏差
   清单（计划 / 实际 / 原因）。抗变阈值已达到却没有转折场景，也算偏差。
2. 复盘发现的偏差必须写入下一章蓝图：下一章要么承载计划节点，要么显式
   修订计划，不允许静默漂移。
3. 收束前必须审定每条主要人物弧光的归宿；未审的归宿是收束阻塞项
   （见 [settlement-spec.md](settlement-spec.md) 收束门槛）。

## Pressure accumulation rules

1. `pressure_log` 只能通过 Settlement 的 `pressure_event` 字段写入。
2. 当 `sum(p.weight for p in pressure_log if p.toward matches arc_direction)` ≥
   `resistance` 时，story-builder 应规划一个显性转折场景。
3. 转折完成后清空对应方向的 pressure_log，更新 `current_flaw` 和
   `arc_direction`。
4. 单个事件的 weight 不得 > 0.5（除非是足以改变任何人的极端事件）。
5. 角色可以长期不发生性格变化；不必为制造弧光而人为加速压力。

## Design questions

1. What is the character's core temperament, and what kind of pressure could
   crack it?
2. What cost, fear, obligation, or blind spot limits their choices right now?
3. What accumulated evidence would push them past their resistance threshold?
4. How does their speech and action differ as pressure builds but before
   they break?
5. After a personality shift, what new flaw or blind spot emerges?

Important actions must be explainable from the current `personality`,
`goal`, `knowledge`, `values`, and `relationships`. A surprising action is
welcome when the Settlement records the cause and consequence.
