# Settlement specification

Settlement is the single mechanism for updating story state after a chapter
passes both text and engine reviews. All state changes flow through
`novelforgectl settle`.

## Fact types

| type | folder | description |
|---|---|---|
| `character` | `characters/` | Character profile with personality & pressure log |
| `location` | `locations/` | Named place, scene stage |
| `item` | `items/` | Physical or conceptual item, weapon, artifact |
| `faction` | `factions/` | Group, sect, clan, organization |
| `hook` | `hooks/` | Narrative hook or foreshadowing |
| `event` | `timeline/` | Timestamped story event |
| `entity` | `entities/` | General entity (concept, law, species) |

## Character pressure events

When a `character`-type fact includes a `pressure_event` field, the settlement
engine appends the event to the character's `personality.pressure_log` in the
character's Markdown frontmatter (`characters/<id>.md`).

```json
{
  "id": "character.example",
  "type": "character",
  "pressure_event": {
    "event": "被师兄出卖",
    "weight": 0.2,
    "toward": "trust→distrust"
  }
}
```

Rules:

1. `pressure_event.weight` must be a float in range (0, 0.5] for normal events.
2. The `chapter` field is added automatically from the settlement header.
3. Pressure events accumulate across chapters; they are never overwritten by a
   later settlement unless the story-builder explicitly clears them after a
   personality shift.
4. The settlement engine does not evaluate whether the threshold is reached;
   story-builder and hook-inspector do.

## Hook lifecycle (伏笔生命周期)

伏笔统一登记为 `hook` 事实，落盘 `hooks/<hook-id>.md`，与结算同源管理：

1. **稳定 ID**：每条伏笔入册即获得全书唯一且不变的 ID（如 `hook.example`）；
   不得改名或复用，只能新增、推进、兑现或失效。
2. **必收标记**：登记时声明是否必收（核心伏笔）。必收伏笔只能以「兑现」终态
   收尾，不允许失效。
3. **兑现窗口**：登记时声明计划兑现的章节区间。必收伏笔必须在窗口内兑现；
   超窗未兑现即为阻塞项，阻止章节流水线与收束推进。
4. **状态迁移**：只允许 `引入 → 推进 → 兑现` 或 `引入 → 推进 → 失效`。
   迁移只能经 Settlement 提交，禁止直接编辑 `hooks/` 文件改状态。
5. **正文证据**：每次状态迁移必须引用正文证据（发生章节 ID 与可定位的原文
   位置）；没有正文落地的迁移无效。失效同样需要正文证据（正文明确作废或
   证伪），不允许在账本里静默关闭。

具体字段与命令细节见 [book.md](book.md)。

## Closure gate (收束门槛)

收束通过前必须同时满足：

1. 所有必收（核心）伏笔已兑现，且兑现证据哈希有效；
2. 主线闭合：主线目标的最终结果在正文中落定，无悬空主线问题；
3. 人物归宿已审：`arc_plan` 与 `arc_actual` 的归宿偏差已在复盘中裁决
   （见 [character-design.md](character-design.md)）。

任一项不满足时禁止收束通过，并在状态查询中报告具体未完成项；不得静默跳过。

## Idempotency

Re-applying the same settlement (identical `source_hash` and `review_hashes`)
is a no-op. Changing the chapter body after settlement marks the settlement as
`STALE` and requires re-running the review gates.

