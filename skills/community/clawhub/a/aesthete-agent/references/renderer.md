# renderer.md — 内容模型 → 页面(0.65)

> 何时读我:要把一份 JSON 文档直接渲成完整页面、或新增版式原语/组件时。
> 最短路径:文档结构 → 原语 → 纪律 → 命令 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 文档结构

`engine/render.py` 只认这一份 schema(`aesthete.doc/1`):

```json
{
  "schema": "aesthete.doc/1",
  "world": "nocturne",
  "title": "<title>",
  "kicker": "Nocturne / 01",
  "h1": "夜与花",
  "lead": "一句主张",
  "vertical": true,
  "hero": {"image": "assets/x.jpg", "alt": "…",
           "meta": [["年代", "1799—1833"], ["数量", "5 件"]]},
  "sections": [
    {"id": "plates", "title": "图版", "type": "plates", "items": [...]},
    {"id": "index", "title": "索引", "type": "table", "head": [...], "rows": [[...]]},
    {"id": "essay", "title": "夜读", "type": "essay", "paras": [...], "quote": "…"},
    {"id": "visit", "title": "夜场", "type": "form", "fields": [...]}
  ],
  "footer": "署名 / 许可"
}
```

`world` 必须是 `engine/worlds.py` 里的键;`type` ∈
`plates / table / essay / form / kpis / swatches / prose`。校验失败直接抛错,不产半成品。

## 原语

`engine/kit.py` 提供:

- `hero()`:图 + 竖排/横排巨标 + kicker/dek + 元信息;竖排用 `writing-mode:vertical-rl`,
  行盒按 1.45 倍预留(CJK 字形比字号宽,1.12 会溢出);
- `plates()`:12 列非对称图版墙(7/5/4),灯箱复用 `data-img`;
- `table()`:首列 tabular、表头 mono 大写字距、hairline 行;
- `essay()`:7 列正文 + 4 列侧注 + 顶部 2px 强调引文;
- `form()`:12 列两栏,输入 44px 高,label 显式绑定;
- `kpis()` / `swatches()`:数据行与色样。

所有组件输出纯字符串,同样输入字节级一致。

## 纪律

- 颜色只有 `--bg/--ink/--accent`;`--muted/--line` 用 `color-mix(in oklab,…)` 派生,
  不新增裸色;
- 禁渐变、阴影、圆角(输入/对话框也是 0 圆角);
- 强调色只给一个点(kicker/按钮/编号),不做大色块;
- 正文 `max-inline-size:34em`;标题 `text-wrap:balance`;数字 tabular;
- 交互目标 ≥44px;`prefers-reduced-motion` 下动画/过渡全关;
- 页脚必须有素材署名与许可。

## 命令

```bash
python engine/render.py --doc engine/examples/nocturne.json --check
python engine/render.py --doc engine/examples/nocturne.json --out docs/demo/engine-nocturne.html
```

`--check` 做 schema 校验 + 输出纪律扫描(禁渐变/阴影、必须锁 44px)。

## 边界

0.65 的渲染器吃**内容模型**,不吃 manifest。manifest(0.63)记录“这一页由什么组成”,
渲染器(0.65)负责“把这些组成长成页面”;两者在 0.66 的概念卡里合流:
brief → 概念卡 → 选世界 → 生成文档 → manifest 落盘 → 渲染。
