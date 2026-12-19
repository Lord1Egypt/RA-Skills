# crew：选模型、额度与个人偏好

（由 SKILL.md 引用。`$CREW` 指 `<本 skill 所在目录>/scripts/crew.py`，运行方式见 SKILL.md。）

## advise / quota：按任务和额度选模型

```bash
python3 $CREW advise --task frontend        # 推荐 + 候选清单和理由
python3 $CREW quota                         # 三家剩余额度（10 分钟缓存，--refresh 强制重读）
```

- **规则**（返回的 `rule` 字段）：用户为这类任务指定的模型排最前，按填写顺序；一条偏好对得上同一系列的几个版本时，取最新的那个。其余候选按剩余额度从高到低。剩余额度低于 `min_quota`（默认 20%）的排最后，但仍列出。额度读不到的候选不会被去掉。
- **任务类型**在 `defaults.json` 的 `tasks` 里：`main`（统筹 / 主会话）、`coding`、`frontend`、`eval`（评测 / 验收）、`review`、`agentic`、`writing`、`vision`、`research`、`3d`、`labeling`。用户说的任务对不上就选最接近的，并说明选了哪个。
- 汇报时给出推荐、它的 `why`，以及一两个备选；不要只报模型名。返回里有 `note` 表示这类任务还没有指定偏好，只按额度排的；`not_on_offer` 是写了偏好、但本机的 CLI 里找不到的模型，告诉用户。
- 默认在菜单（每个 CLI 前两个）加上用户为这类任务偏好的模型里选，`--all` 考虑全部模型；`--top N` 控制候选清单列几条（默认 6），`--verbose` 列出全部候选；`--effort` 是打算用的 effort（默认 high）。
- **开成员和审阅者时也一样**：`spawn`、`rehire`、`review` 的 `--model` 可以只写系列名（`astra`、`neon`），用的是该 CLI 列出的最新版；一个名字对得上几个系列时拒绝，要求说具体。已经开着的成员、`restore` 恢复的成员保持原来的模型，不会自动换。
- `models --all` 列出每个 CLI 的全部模型，`models --no-quota` 不读额度；`quota --agent <cli>` 只读一家。
- 额度读不到时显示为未知，不阻止 spawn。

## 个人偏好：`~/.config/crew/roles.json`

用户说“X 适合做 Y”“以后 Y 都用 X”“别给组员用 Z”时，写进这个文件（没有就新建），不要改 skill 目录里的 `defaults.json`：

```json
{
  "tasks": {
    "main":     {"prefer": ["claude/fable"]},
    "coding":   {"prefer": ["claude/opus"]},
    "eval":     {"prefer": ["codex/astra"]},
    "frontend": {"prefer": ["agy/neon"]},
    "slides":   {"label": "做幻灯片", "prefer": []}
  },
  "policy": {"min_quota": 20, "avoid_for_members": []},
  "claude_models": [["fable", "Claude Fable（最新）"], ["opus", "Claude Opus（最新）"]]
}
```

- `prefer` 里每一条是模型名的一部分，前面可以带 CLI：`astra`、`codex/astra`、`agy/neon`、`claude/opus`。只写系列名（`astra`）就始终指这个系列的最新版；要固定某个版本就写全（`gpt-6.2-astra`）。同一个模型在两个 CLI 里都有时（Claude Code 和 agy 都能跑 opus），带上 CLI 才不会选错。
- 写了几条就按顺序是第一选择、第二选择：第一选择额度不足时轮到第二个。
- `avoid` 写法相同，把对得上的模型从候选里去掉；`policy.avoid_for_members` 对所有任务生效。
- `tasks` 可以覆盖已有任务，也可以新增（给一个 `label`）。`claude_models` 替换 Claude 的菜单（别名始终指向该系列最新版本）。
- 改完运行一次 `advise --task <类型>` 确认选中的是想要的模型。
