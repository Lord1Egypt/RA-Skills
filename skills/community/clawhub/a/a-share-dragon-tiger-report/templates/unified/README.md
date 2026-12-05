# 统一深度投研报告生成器 · 参考实现（v4.0.2 / 2026-11-13 实战版）

本目录是「一次触发 · 四阶段顺序执行 · 一份主交付」流水线的**可复用生成器**。
2026-11-13 实跑产出：**57 页 A4 PDF / 64 幅内联 SVG / 64 个唯一图号 / 31 张表 / 0 外部依赖**，三重校验全绿。
样本见 `docs/unified-report-20261113.html` 与 `docs/unified-report-20261113.pdf`。

## 文件与职责

| 文件 | 放置位置（相对 `dragon-tiger-YYYYMMDD/`） | 职责 |
|---|---|---|
| `assemble_v4.py` | 根目录 | 阶段 A：把 v2.3 `data.json` 装配为 v4.0 契约（`selection_mode=limitup`、`equity=700000000`、三层只读旁路），按**个股代码聚合**龙虎榜净买派生涨停源主池 / 背离池 / 准涨停观察榜，生成 `predictions.json` |
| `build_verify.py` | 根目录 | 阶段 B：T−1 预判核验，回溯前一交易日报告；链路断裂时如实登记缺口并回退补核；产出 md + csv，镜像到被核验报告目录并校验 md5 |
| `build_tactics.py` | 根目录 | 阶段 C：五大战法单文件 HTML（10 章），情绪闸门六项、W1–W5 定级、次日三档、¥100,000 实盘纪律 |
| `build_unified.py` | `unified/` | 阶段 D 主交付：七编 + 附录 A–E，读 A/B/C 真值 + 三维宏观数据，生成单文件 HTML |
| `charts.py` | `unified/` | 内联 SVG 图表库（0 外部依赖）：`bar_h` / `line_chart` / `grouped_bars` / `dot_scale` / `funnel` / `flow` / `stack_bar` / `ladder` / `heat_matrix` / `donut` / `quadrant` |
| `report_context.example.json` | `unified/report_context.json` | 三维真值（全球广度 / 中国高度 / 金融科技深度）+ 基准日分层 + 缺口台账 |
| `market_overview.example.json` | `unified/raw/market_overview_YYYYMMDD.json` | `data_market_overview(type=all)` 实取快照，逐分表标注基准日 |
| `predictions.example.json` | `predictions.json` | 5 条可证伪预判契约（每条含 `claim` + `falsify` + `source`） |

## 数据契约

`build_unified.py` 从自身所在目录的**上一级**读取：

```
dragon-tiger-YYYYMMDD/
├── data.json                     # 阶段 A（v4.0）
├── predictions.json              # 5 条预判，目标日 T+1
├── framework/*.json              # L1 行业 / L2 个股 / L3 财务 / 十五五方向
├── cache/*.md                    # westock 取数缓存（ind_chg / lhb_all / limitup_days ...）
├── verify_cache/                 # 阶段 B 技术点位复算底稿
├── 预判核验-由YYYYMMDD报告.md/csv
└── unified/
    ├── build_unified.py
    ├── charts.py
    ├── report_context.json
    ├── raw/market_overview_YYYYMMDD.json
    └── <输出 HTML>
```

**跨期使用必须替换全部数值**：本实现不含任何旧期硬编码常量，所有数值从上述 JSON / cache 读取。

## 渲染与三重校验

```bash
cd dragon-tiger-YYYYMMDD/unified
python3 build_unified.py
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
URL=$(python3 -c "import urllib.parse,sys;print('file://'+urllib.parse.quote(sys.argv[1]))" "$(pwd)/<输出>.html")
"$CHROME" --headless=new --no-pdf-header-footer --disable-gpu --no-sandbox \
  --print-to-pdf="<输出>.pdf" --virtual-time-budget=90000 "$URL"
pdfinfo "<输出>.pdf" | grep -E "Pages|Page size"
```

`--no-pdf-header-footer` **不可省略**（新版 headless 的 `--print-to-pdf-no-header` 已失效），否则每页出现日期/标题页眉。

三重校验：
1. **结构**：HTMLParser 标签开合 0 错；图号唯一数 = figure 数 = SVG 数；外部依赖 0（仅 SVG xmlns）。
2. **PDF**：`pdfinfo` 确认 A4 且页数 ≥40、无空白页、页眉残留 0；`pdftotext -layout` 全部图号与关键数值命中。
3. **目视**：`pdftoppm` 渲染封面 / 图表密集页 / 表格密集页 / 末页，检查溢出、重叠、截断。

## 实战踩坑（已在本实现中修正）

- `charts.heat_matrix(fmt=...)` 需要**可调用对象**（如 `lambda v: f"{v:.1f}"`），传格式串会 `TypeError`。
- 长表格 CSS 必须为 `table{break-inside:auto} tr{break-inside:avoid} thead{display:table-header-group}`；早期 `break-inside:avoid` 会让 31 行整表被丢弃，只剩表题。
- 章节拼接用「`B=[]` → `B.append(...)` → `"".join(B)` → `chapter()`」，避免深层 `P.append(ch(sec(...)))` 括号错位。
- 中文文件名渲染 PDF 需 `urllib.parse.quote` 生成 `file://` URL。
- **口径修正**：`report_context.json` 的 `chain_d5` / `chain_d20` 若只汇总含 `d5` 子键的两条链会漏计元件分项；统一报告改用三链 `today_out.d5_yi / d20_yi` 全量求和，差异写入附录 B 与 `gaps`。

## 纪律（不可放宽）

- 7 亿机构容量口径（α 上限 2.10 亿）**仅作参考**，与 ¥100,000 实盘纪律分层隔离，不得据此放宽仓位或止损。
- 冻结闸门与情绪闸门**分别判定**，实盘层取更保守者。
- 三层只读旁路（v3 14/14、GCCEO 23/23、投行量化 25/25）无剔除权、无打分权、无仓位上调权；7+3 穿透字段一律标「数据缺口·待核」。
- T−1 核验与 T+2 后验分离，禁止倒填命中率。
- 本金口径 2026-11-13 由 ¥7,000 调整为 ¥100,000，**只改绝对金额**，比例纪律 / 六项阈值 / W1–W5 / 五条铁律一字不改。

> 本实现仅供教育与研究；不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现。
