# arena.md — L3 成对竞技场与用户校准(0.68)

> 何时读我:要在两个页面之间做审美选择、积累偏好数据、或解释“为什么不让模型自己打分”时。
> 最短路径:建对 → 看图 → 投票 → 报告 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 为什么成对,而不是打分

绝对分数没有锚点:同一页昨天 82 分、今天 76 分,可能只是评委漂移。成对比较只问
“A 和 B 你选哪个”,把审美判断压缩成一次选择,噪声更小,也更容易跨评委聚合。

模型自评不能当审美标准:单评委分数会系统性虚高,不同模型之间也不可比。这里的
ground truth 只有一个——**用户的实际选择**。

## 流程

```bash
# 1. 建对(展示顺序随机;seed 可复现)
python engine/arena.py add docs/demo/a.html docs/demo/b.html --seed 7
# p1  A: docs/demo/b.html  B: docs/demo/a.html

# 2. 看 A/B(浏览器打开两个文件,或并排截图)
python engine/arena.py show p1

# 3. 投票(同一 pair 可多评委投)
python engine/arena.py vote p1 A --rater cindy
python engine/arena.py vote p1 B --rater guest

# 4. 报告
python engine/arena.py report
```

`A/B` 是**展示位**,不是文件名;真实对应关系存在 `shown` 里。seed 相同则展示顺序相同,
便于复现评审;不传 seed 则用系统随机源,避免“上次 A 是哪个”的记忆污染。

## 评分

- Elo,初始 1200,K=32;赢家 +K×(1−期望),输家对称扣分;
- 每次投票只更新这一对的两件作品,不重算全表;
- 报告按 Elo 降序,附胜/负/票数;
- `agreement`:同一 pair 的多次投票两两一致率;无重复投票时为 null。
  一致率低不代表谁错,只说明该 pair 争议大,值得复看。

## 数据库

默认 `.aesthete-arena.json`,结构:

```json
{"schema": "aesthete.arena/1", "next": 2,
 "pairs": [{"id": "p1", "shown": {"A": "...", "B": "..."},
            "votes": [{"rater": "cindy", "choice": "A", "winner": "..."}]}],
 "ratings": {"...": 1216.0, "...": 1184.0}}
```

纯 JSON,可进版本库、可 diff、可回滚;不依赖服务端,也不上传任何页面。

## 边界

- 投票数少时 Elo 不稳定(一场胜负就能翻 32 分);至少 3 个 pair、2 位评委再看排序。
- 一致率是争议探测器,不是正确率;最终裁决仍归用户。
- 竞技场只比较“哪個更好”,不解释原因;原因由 L2 的区域分类与人工评审补。
- 不要用模型代替用户投票来“补数据”——那会把校准变成自证。


## 校准闭环(0.74)

```bash
# 建对后生成投票板(静态 HTML,可放公网/手机打开)
python engine/arena.py --db arena.json board --out docs/demo/arena.html --base "."

# 用户在板上投票 → 导出 arena-votes.json → 回灌
python engine/arena.py --db arena.json import arena-votes.json

# 校准报告:每位评委与多数意见的一致率 + 争议最大的 pair
python engine/arena.py --db arena.json calibration
```

投票板把票存在浏览器 localStorage,不上传;导出的 JSON 只有 `{rater, votes:[{pair, choice}]}`,
不含页面内容。`calibration` 输出:

- `raters[]`:每位评委的 `agree / votes / rate`(与多数意见一致的比例);
- `controversial[]`:按一致率升序的 pair——最先值得复看的争议对;
- `agreement`:全局两两一致率。

读法:某位评委 rate 长期偏低,不是“他错”,而是他的口味与多数不同——这恰恰是需要保留的
信号;争议大的 pair 说明两个方向都成立,应拆成两种世界而不是二选一。
