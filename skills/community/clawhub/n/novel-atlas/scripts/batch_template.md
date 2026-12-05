这是执行 agent 在本地分批抽取时使用的批次模板。输入是同一本书连续的若干章原文，任务是把它们变成可校验的 JSON。

写批次前先跑 `python "<SKILL_DIR>/scripts/catalog.py" --book "<书目录>" --before batch-XX`，把输出的三节分别填进下面的 `{{REALMS}}` / `{{CATALOG}}` / `{{OPEN_FORESHADOWS}}`。目录里的 id 是 merge 将会采用的规范 id，后续批次必须复用，不要另起新 id；`catalog-hash` 用来确认用的是哪份快照。

写 `out/batch-XX.json` 时只写一个 JSON 对象，不要解释、不要 Markdown 代码块、不要前后缀。

## 硬规则

1. **宁缺毋滥**：原文没写的关系、身份、境界不要猜。抽不到就留空数组。
2. **复用 id**：下面「已登场实体目录」里的角色/势力/器物，必须沿用它的 id，不要为同一个人另起新 id。
3. **每条关系两端都必须是实体**：`s` / `t` 只能是本批 entities 或目录里的 id。
4. **逐章全量**：本批每一章都要有一条 `chapters` 记录，章号必须与输入一致。
5. **摘要 ≤ 80 字，章末钩子 ≤ 30 字**，超了会被校验器打回。
6. 所有 `ch` / `first_ch` / `plant_ch` / `payoff_ch` 都是**全书章号**，不是批内序号。
7. **`first_ch` 一律取文本首次出现章**：名字或别名第一次在原文里出现的章，不是「条目建立章」「详细描写章」「首次建立势力关系的章」。后期才出现的信息只写进 `desc` / `attrs` / `lore`，**不得**用来抬高 `first_ch`。例：某地第 2 章只被顺口提到、第 660 章才详写，`first_ch` 必须写 2；父级地点 `first_ch` 不得晚于子级。
8. **简介必须分安全层**：`desc` / `attrs` 可以写全书视角，但凡能按进度展示的条目，必须同时给 `desc_safe` / `attrs_safe`（只含到 `first_ch` 为止、读者此刻已知的信息）或 `desc_by_ch` / `attrs_by_ch`（章号 → 该章可知文本）。没有安全版的老数据会在页面被标「简介含全书信息」；`lore` 只放后期补充，配合 `lore_by_ch` 按章裁掉。

## 本书已确认的境界体系（权威，不要改动 order）

{{REALMS}}

- 体系为空时：只有本批原文明确出现等级词才填 `realms`，否则给 `[]`，不要自创修炼等级。
- 体系非空时：`power_history.realm` 必须用这里的 `id`（id 由 `realms.py write` 统一生成，不要另起）。
- `stages` 非空时 `stage` 必须在其中；`stages` 为空表示这本书不分小阶段，`stage` 留空即可，**不要**自己编「初期/中期」。

## 已登场实体目录（id｜正名｜类型｜别名）

{{CATALOG}}

## 尚未回收的伏笔（id｜内容｜埋设章）

{{OPEN_FORESHADOWS}}

如果本批**回收**了其中某条，输出同一条 `foreshadows`（同 id），填上 `payoff_ch` 和 `payoff_evidence`（形如 `{"coordinate":"ch87:p3","quote":"原文片段"}`）。这是伏笔台账最重要的数据，漏了整条线索就永远显示"未回收"。

## 本批章节：第 {{CH_START}}–{{CH_END}} 章

{{CHAPTERS}}

## 输出结构

```json
{
  "entities": [
    {"id":"e_xxx","name":"正名","type":"character|org|item|creature","group":"阵营",
     "parent":null,"aliases":["别名"],"desc":"全书视角≤100字","first_ch":1,"last_ch":null,
     "desc_safe":"到第1章为止可知的简介","attrs":{"身份":"后期身份"},
     "attrs_safe":{"身份":"此刻身份"},"lore":{},"lore_by_ch":{},
     "power_history":[{"ch":9,"realm":"r_lianqi","stage":"一层","note":"…"}],
     "ranks":[]}
  ],
  "relations": [
    {"s":"e_a","t":"e_b","type":"kinship|marriage|romance|service|mentorship|alliance|conflict|social",
     "label":"师徒","weight":0.9,"first_ch":5,"confidence":"high",
     "evidence":[{"coordinate":"ch05:p3","quote":"≤120字原文，逐字摘录，不含换行"}]}
  ],
  "chapters": [
    {"ch":1,"title":"章名","words":2400,"volume":"v1","summary":"≤80字",
     "hook":"≤30字","hook_type":"悬念|反转|冲突|危机|爽点|无","emotion":"爽|压抑|紧张|温情|悲|平",
     "tension":0.6,"new_entities":["e_xxx"],"new_foreshadows":["f_xxx"],"battles":[]}
  ],
  "foreshadows": [
    {"id":"f_xxx","content":"≤50字","plant_ch":12,
     "plant_evidence":{"coordinate":"ch12:p8","quote":"≤120字原文，逐字摘录，不含换行"},
     "payoff_ch":null,"payoff_evidence":null,"status":"planted","thread":"身世之谜",
     "importance":0.85,"confidence":"medium",
     "keywords":["稀有专名1","稀有专名2"],"evergreen":false,"note":"…"}
  ],
  "realms": [],
  "places": [
    {"id":"p_xxx","name":"青云宗","parent":null,"level":1,"branch":"continent",
     "desc":"全书视角","first_ch":1,
     "desc_safe":"到第1章为止可知的描述","attrs":{"所属":"东域"},
     "attrs_safe":{"所属":"此刻已知"}}
  ],
  "concepts": [
    {"id":"c_xxx","kind":"worldview|golden_finger|technique|item_grade|organization_rule|prophecy",
     "name":"签到系统","desc":"全书视角","first_ch":1,"desc_safe":"到第1章为止可知",
     "rules":["…"],"limits":["…"]}
  ]
}
```

补充要求：

- `realms` 的权威体系由 `realms.py write` 在抽取前全局生成（`<书目录>/realms.json`）；每条境界同样可带 `desc_safe` / `desc_by_ch`，避免「练气之后还有三个境界」提前剧透。
- `foreshadows.keywords`：可选。取 1–3 个只在少数章节出现的**稀有专名**（物名、地名、独门术语），排除主角名和「韩立」这类满篇都有的名字。注意 `mentions.py` 会按「描述里出现的实体名」重算并**覆盖**这个字段，手填值只作参考；想让某条伏笔被追踪到，`content` 里至少要写进一个实体名（人名/地名/物名）。
- `foreshadows.content`：只写 `plant_ch` 当时读者看得见的东西（如「令牌上刻着一个丙字」）。「后来 / 后被 / 最终 / 结局」这类回收期口吻会被 `validate.py` 报「剧透」——页面按 `plant_ch` 截断整条记录、不会改写文本，写了等于提前泄底。回收期的真相写 `note`（不渲染）。
- `foreshadows.evergreen`：长期作为世界设定反复出现、不宜按「沉默多久」判超期的伏笔填 `true`（如主线随身物），页面单列「常驻设定」。
- `entities` 只收本批**首次登场**或**信息有实质更新**的；`item` 不要泛滥，只收推动剧情的关键器物（功法、技能归 `concepts`，不要当 item）。
- `places` 收宗门、城池、山川、秘境这类**可复用的地点**；`concepts` 收功法、金手指、品阶体系、组织制度。这两个表是"设定百科"的数据源，别整批空着。
- **`places[].level` / `branch` 必须写**（`level` 取 1–4，`branch` 取 `continent` / `ocean` / `realm`），判定口径见 `references/place-taxonomy.md`。这两个字段不是原文抽取字段、`merge` 也不会替你生成：漏了地点志会退化成平铺、地图分层只剩骨架，`lint_batch.py` 会为每个缺失的地点打 warning。
- 地点先找**地理上级**（原文的山、谷、城、宗门驻地），`parent` 只写地点 id 或地名，不写 `e_` 实体 id。同一个势力可以同时是 `entities` 里的组织与 `places` 里的驻地节点，子地点挂驻地；不要因为只写了 `attrs.所属` 就留 `parent:null`，否则会被兜底成 L1。
- `relations[].confidence` / `foreshadows[].confidence`：可选，取 `high` / `medium` / `low`，缺省按 `medium`。它**不影响校验通过与否**，只决定这条断言进不进人工复核队列：证据只能间接推出（如两人称呼推断关系）、或原文只提了一句就下的结论，就标 `low`。标低了不会被拒，标错了枚举会被 `lint_batch.py` 打 error。合并时同一断言取**最差**一档。
- `relations[].evidence` 必填且不能是空数组，每条为 `{"coordinate":"chN[:pM]","quote":"…"}`；`quote` 逐字摘录该段原文（≤120 字、不含换行），不要只写坐标，也不要概括。
- **关系类型按语义选，不要一律 `service` / `alliance`**：`kinship` 血缘宗族；`marriage` 已成的夫妻/道侣；`romance` 明确爱慕或追求；`service` 主仆、雇佣、效忠；`mentorship` 师徒、传功；`alliance` 结盟、共同目标；`conflict` 敌对、仇杀、争斗；`social` 同门、相识、一般往来。有上下关系时优先 `service` / `mentorship`，不要用 `social` 兜底；单次交易不算 `alliance`，已明确敌意就不算 `social`。拿不准标 `confidence: low`，不要凭印象套一个。
- **伏笔不只「悬念」**：承诺、约定、赌约、交易条件、异象、威胁、给了但没说用途的东西、某人「似有所图」，都算伏笔。每批收尾回看一遍：本章有没有「说了但没做」「提到但没解释」的句子；漏一条，整条线索就不会进台账。
- `battles` 只允许 `character↔character`（`a`/`b` 都必须是人物 id）；`gap` 仅在双方 `power_history` 都能对到同一章境界时填 `a` 减 `b` 的 `order` 差（a 更强为正），任一端无 `power_history` 时填 `null`，不要猜。
- 不写 `status` 以外的派生字段；`status` 先填 `planted` 或 `paid`，最终由合并脚本重算。
