# A股涨停板龙虎榜深度研判 + 财富密码选股策略

> 面向 **OpenClaw（大龙虾）** 与 **MiMo Desktop / MiMoCode** 的**日更投研融合体系**：
>
> 1. **涨停板龙虎榜深度研判报告**（v5.0 · 四层只读旁路 · 口径 v2.3 / 四层漏斗；BII 默认 22 页）— HTML / PDF / PPTX 三件套
> 2. **strategy 自动化选股包** — 公式、硬闸门、L2.5 可交易性、累计 α 预算、熔断、盘前检查
> 3. **十五五 18 方向跟踪池**（102 板块 + 12 SW1 + 70 股）+ 三层核验生成器（离线可跑）
> 4. **westock MCP 取数** — 优先腾讯自选股 MCP，否则降级为本地 JSON 演示数据
>
> 成功是有预谋的精心策划。本仓库提供可执行流程与风控，**不构成投资建议**。
>
> 当前版本：**v7.2.0**（2026-12-23 · 伍朝辉 layer v6.1.1：参数化引擎 + 24/24 语料全量蒸馏 + 三份实盘案例归档；判定内核 `CALIBER_VERSION=v2.3` 永久冻结）
> 版本沿革：v2.0.0（口径 v2 定稿）→ v4.0.2（投行级量化研判）→ v4.0.3（实盘口径固化）→ v4.0.4（四阶段流水线 SOP）→ v4.0.5（工具权限边界声明）→ v5.0.0（WEC + ima 六库）→ v6.0/v6.1（伍朝辉层书目级→参数级）→ v7.0/v7.1（五组 22 因子引擎 / F20 双轨制）→ **v7.2.0**（伍朝辉层 v6.1.1：`strategy/wzch_v61_quant.py` 自检 20/20 + 语料台账 + 增补稿 §16.4/§十七 + 三案例归档）
> 测试覆盖：**公式 107/107 + 知识蒸馏 44/44 + WEC/ima 27/27 + WZCH 29/29 + v6.1 引擎 20/20 全绿**；BII 双栏默认 **24 页**，支持 24/22/20/18/16/14 六态回滚。
>
> 新增：**统一深度投研报告**（一次触发 · 四阶段顺序执行 · 一份主交付），见 [§统一深度投研报告](#统一深度投研报告v402--四阶段流水线--2026-11-13-实跑)、`templates/unified/` 与 `docs/unified-deep-research-20261113.md`。

---

## 目录

```
a-share-dragon-tiger-strategy/
├── strategy/                  # 可运行选股与风控包（9 模块 + 测试 + demo）
│   ├── calibers.py            # 六条已确认口径（v2 永久生效）+ 增速红线常量
│   ├── formulas.py            # 综合分 S / α / 仓位 N / 斐波那契 / 凯利 / 熔断 / 冰点
│   ├── filters.py             # 硬闸门（L1 行业 / L2.5 可交易性 / L3 基本面）
│   ├── funnel.py              # 四层漏斗 L1→L2→L2.5→L3 + 历史分位/区间位置/额比
│   ├── risk.py                # α 预算账本 + 回撤熔断 + 三道限额
│   ├── pipeline.py            # 候选 → 过闸 → 评分 → 风控信号表
│   ├── playbook.py            # 投资理念 / PLAN_TARGET / 盘前 6 项 / 账户骨架
│   ├── test_formulas.py       # 107 条自检断言
│   ├── run_demo.py            # 一键 demo
│   └── sample_data.json       # 演示数据（恒瑞/汇川/迈瑞/合盛/观典/易华录/中国神华/科大讯飞/中国移动）
├── templates/                 # 涨停板龙虎榜报告生成器（HTML/PDF/PPTX 三件套内核）
│   ├── report_template.html   # 数据驱动版模板（涨红跌绿 · @media print）
│   ├── charts.js              # ECharts 图表脚本（6 图）
│   ├── make_pdf.py            # Playwright HTML→PDF（支持 PHTML/PPDF 环境变量）
│   └── make_pptx.py           # python-pptx 生成器（支持 POUT/PFILE 环境变量）
├── assets/
│   └── echarts.min.js         # 离线 ECharts（1.0 MB）
├── scripts/
│   └── generate_daily.py      # 一日三件套入口（HTML + PDF + PPTX）
├── framework/                 # v2.0 新增 · 十五五 18 方向跟踪池（离线快照）
│   ├── baseline_15th5_20260911.json   # 18 方向：102 板块 + 12 SW1 + 70 股 + 三层核验快照
│   ├── conclusions_v2_20260911.json   # 六条口径 v2 + 增速红线 + L2/L2.5/L3 结论 + 敏感度
│   └── L1_industries_20260911.json   # 31 个 SW1 行业代码→名称
├── reports/                   # v2.0 新增 · 十八方向三层核验生成器（纯 stdlib）
│   ├── build_15th5_report.py  # 产出「十五五六张网与产业方向三层核验报告」HTML
│   └── cache/                 # 生成器所需快照（themes_*.json / ind_*.json / reuse_style.html）
├── docs/
│   └── wealth-password-strategy.md   # 投资方法总纲（与代码一一对应）
├── skill/
│   ├── SKILL.md               # 与安装到 ~/.openclaw/workspace/skills/ 和 ~/.config/mimocode/skills/ 的技能同源
│   ├── README.md
│   └── skill-card.md
├── out/                       # 报告输出目录（运行 generate_daily.py 后生成）
└── README.md
```

---

## 快速开始

### 1. 自检公式（必跑）

```bash
python3 strategy/test_formulas.py
# → 通过 107 / 失败 0
```

### 2. 一键 demo（不需要联网）

```bash
python3 strategy/run_demo.py
# 或指定数据：
python3 strategy/run_demo.py --data strategy/sample_data.json --equity 2000000 --stage II
```

### 3. 生成一日报告三件套（涨停板龙虎榜）

```bash
python3 scripts/generate_daily.py --date 2026-09-12 --out out/20260912
# → HTML + PDF（26–38 页） + PPTX（26 页）
```

### 4. 生成十五五 18 方向三层核验报告（离线）

```bash
cd reports && python3 build_15th5_report.py
# → 十五五六张网与产业方向三层核验报告-20260911.html（≈133 KB）
```

### 5. 作为 Skill 加载

```bash
# OpenClaw（大龙虾）
cp skill/SKILL.md skill/README.md skill/skill-card.md ~/.openclaw/workspace/skills/a-share-dragon-tiger-report/

# MiMo Desktop / MiMoCode
cp skill/SKILL.md skill/README.md skill/skill-card.md ~/.config/mimocode/skills/a-share-dragon-tiger-report/

# 触发词：生成龙虎榜研判、涨停深度报告、融合选股策略日更、四层漏斗核验、十五五方向核验
```

---

## 依赖

- **Python 3.10+**：`python-pptx`、`lxml`、`Pillow`、`playwright`
- **PDF**：系统 Chromium 或 Playwright 自带 chromium（`pip install playwright && playwright install chromium`）
- **可选**：westock MCP（实时取数）、IMA OpenAPI（T-1 降级）

---

## 核心公式速查

| 公式 | 定义 | 模块 |
|---|---|---|
| 综合分 S | `0.30·tech + 0.25·flow + 0.20·fund + 0.15·cycle + 0.10·fib` | `formulas.composite_score` |
| α_max | I 40% / II 30% / III 15% / IV 5%（冰点 ×0.5） | `formulas.alpha_max` |
| 仓位 N | `floor(权益 × r ÷ (entry − stop))` | `formulas.position_size` |
| 累计 α | `Σ开仓名义 ≤ α_max × 权益` | `risk.AlphaLedger.can_open` |
| 单票上限 | `notional ≤ 10% × 权益` | `risk.MAX_SINGLE_NAME` |
| 单行业上限 | `同行业累计 ≤ 30% × 权益` | `risk.MAX_SINGLE_SECTOR` |
| 熔断 | 回撤 ≥15% 减仓；≥25% 停机 | `formulas.circuit_breaker` |
| 凯利（参考） | `min(p − (1−p)/b, 0.25) × 0.5` | `formulas.kelly_fraction` |
| 斐波那契分 | 0.618 回撤位（自底向上 38.2 处）100 分，向两侧线性衰减 | `formulas.fib_score` |

考核带：**年化 12% – 25%**，按年复利；看板：执行完整率 + 风控合规率。

---

## 十五五 18 方向跟踪池（v2.0 新增）

`framework/baseline_15th5_20260911.json` 内置**十五五「6 张网 + 6 大新兴支柱 + 6 大未来产业」**三层核验跟踪池：

| 维度 | 数量 | 说明 |
|---|---:|---|
| 18 方向 | 18 | 六张网（水网/新型电网/算力网/新一代通信网/城市地下管网/物流网）+ 新兴支柱（新能源车/锂电池/光伏/航空航天/低空经济/机器人）+ 未来产业（量子信息/通用AI/未来网络/未来材料/未来能源/生命科学）|
| 板块 | **102**（boards_unique=102）| 各方向一级板块 |
| SW1 行业 | **12**（ind_layer=12）| 申万一级映射层 |
| 个股 | **70**（stocks_unique=70）| 候选个股池 |
| L1 行业 | 31 | SW1 行业代码→名称（L1_industries）|

每条记录含三层核验字段：`rank`（历史分位）、`pos`（区间位置）、`vr`（额比）、`lo`/`hi`（区间极值）。

---

## 六条已确认口径（v2 · 永久生效）

| # | 口径 | v2 取值 |
|---|---|---|
| ① | 国企央企背景 | 偏好项（+6 分），不是门槛 |
| ② | 产业偏好 | 新兴科技成长优先（+8 分） |
| ③ | 净利润增长率 | **半年口径**（最新中报年内同比） |
| ④ | 单年亏损 | 减分项（−10 分）；连续两年年报亏损 = 否决 |
| ⑤ | 「链」形态主题 | 跳过 L1 否决权（行业层仅定性） |
| ⑥ | 基础可交易性 | L2.5 独立层（位于 L2 与 L3 之间） |

增速红线：
- 硬线：中报同比 ≤ 0 → 排除
- 减分项：中报同比 > 0 但 < 上一年度增速的 50% → 重大减分 −15 分

口径变更 = 结论不可比 = 报告首页必须写明 ±N 只敏感度（见 `framework/conclusions_v2_20260911.json`）。

完整定义见 [`strategy/calibers.py`](strategy/calibers.py) + [`docs/wealth-password-strategy.md`](docs/wealth-password-strategy.md)。

---

## 已知缺陷与 roadmap

### v2.0（当前 · 2026-09-12 发布）
- ✅ 7 模块策略包 + 107 条自检全绿
- ✅ 报告三件套端到端跑通（数据驱动 HTML + Playwright PDF + python-pptx）
- ✅ 内置十五五 18 方向跟踪池（102 板块 + 12 SW1 + 70 股）+ 口径 v2 结论快照
- ✅ 新增 `reports/build_15th5_report.py` 18 方向三层核验生成器（纯 stdlib，离线可跑）
- ⚠️ **PPTX 模板仍含 2026-09-11 硬编码示例数据**（make_pptx.py 改造为函数式 API 列入下一版）

### v2.1（roadmap）
- [ ] make_pptx.py 接受 data dict 的函数式 API（消除硬编码）
- [ ] westock MCP 在线取数（含 11 个 L1 行业 + 候选池）刷新 `framework/` 快照
- [ ] IMA 知识库降级路径
- [ ] 定时任务：交易日 18:32 durable cron

---

## 安装到 GitHub

```bash
git init
git add .
git commit -m "feat: A-share dragon-tiger v2.0 (caliber v2, tracking pool 102+12+70, 15th-5 generator)"
git remote add origin git@github.com:yjkj999999/a-share-dragon-tiger-strategy.git
git push -u origin main
```

> homepage 已固定为 `https://github.com/yjkj999999/a-share-dragon-tiger-strategy`（v1.1 起已替换占位符）。

---

## 定时任务

可将「交易日 18:32 生成全量融合版三件套」注册为 durable cron；非交易日直接结束。
本仓库不内置 cron —— 接入方（OpenClaw/MiMoCode/WinAutomation 等）按各自调度器配置。

**当前 WorkBuddy 统一任务**（原三条独立任务已合并）：

| 项 | 值 |
|---|---|
| 任务 ID | `f0c0c53b-c8b3-4830-821f-f13c7ba32c44` |
| 调度 | `FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;BYHOUR=18;BYMINUTE=0`（仅交易日执行，非交易日直接结束） |
| 工作目录 | `/Users/wdj/WorkBuddy/2026-09-11-17-06-29` |
| 阶段 D 参考实现 | `dragon-tiger-20261113/unified/build_unified.py` + `charts.py` |
| 状态 | **PAUSED**（同步时未擅自启用） |

---

## 统一深度投研报告（v4.0.2 · 四阶段流水线 · 2026-11-13 实跑）

## V7.0 五组 22 因子量化引擎（v7.0-factors-r2 · 2026-12-04 发布）

提示词研判 → 可复算引擎的升级。**五组权重**：A 资金 27% / B 趋势量价 22% / C 龙头 18% / D 巴菲特扣分 21% / E 叙事穿透 12%。

- **F7 超买复合指标**（MECE 合并，消除 V6 三同源因子重复计分 6–8 分）：RSI6偏离 + BOLL乖离 + KDJ-J标准化取均值，≥85 深度超买、100 顶格。
- **F8 量价背离**（新增）：内盘>外盘 + 冲高回落 → 背离扣分。
- **F19 叙事热度**（《穿透叙事》）：heat × sigmoid(gap×5)；**gap≤0 时热度转为反向指标**。
- **F20 一票否决**：六触发器（流动性驱动/顶部形态/基本面反向/聪明钱撤离/筹码绑架/情绪透支）≥3 项 → 禁入。
- **兑现信号三灯**（李大霄）：RSI6>85 ＋ KDJ-J>100 ＋ 换手异常 → 持仓减半次日清；2/3 预触发每日监控。
- **凯利 CASH_WAIT 状态机**：f*<0 不是终态——CASH_WAIT→WATCH→RE-ENTRY→FULL 带再入场条件。
- **运行时序铁律**：龙虎榜 17:30 后披露，自动复评调度 ≥18:30（12-04 实测：16:23 查询拿到 T-1 数据且 date 字段混淆）。
- **实测**：正丹股份 12-03 总分 42.11 剔除 + F20 三项 veto 禁入；12-04 复评 37.02 + F20 四项触发。
- 资产：`engine/screen_engine_v7.js`（引擎）· `engine/screen_result_v7_20261203.json`（基线输出）· `framework/v7/V7_ENGINE_SPEC.md`（规格）· `framework/v7/lhb_report_v7_sample.html`（完整报告样例）· `framework/v7/lhb_daily_review_sample_20261204.html`（每日复评样例）。
- 与 v2.3–v5.0 各层正交叠加：F20 禁入标的不再进入四层漏斗与 BII 流程；各层回滚开关不受影响。


原三条独立定时任务合并为**一次触发 → A 主研判 / B T−1 核验 / C 五大战法 / D 统一报告 → 一份主交付**。
A/B/C 是内部阶段，不再并列交付。完整 SOP 见 `skill/SKILL.md` **§18.12**，权限边界见 **§18.13**，
同步记录见 `docs/unified-deep-research-20261113.md` 与 `skill/docs/unified-deep-research-pipeline-20261113.md`。

| 阶段 | 参考脚本 | 产物 |
|---|---|---|
| A 主研判 | `templates/unified/assemble_v4.py` | `data.json`（v5.0 / `selection_mode=limitup`）、`predictions.json`、BII 双栏默认 22 页 HTML/PDF |
| B T−1 核验 | `templates/unified/build_verify.py` | `预判核验-由YYYYMMDD报告.md / .csv`（原目录镜像，md5 一致） |
| C 五大战法 | `templates/unified/build_tactics.py` | 10 章单文件 HTML（11 内联 SVG） |
| D 统一报告 | `templates/unified/build_unified.py` + `charts.py` | **唯一主交付** HTML + A4 PDF |

**2026-11-13 样本**：`docs/unified-report-20261113.html` / `.pdf` — 64 内联 SVG、31 表、57 页 A4、
0 外部依赖；三重校验全绿（标签 / PDF 文本与图号 / 目视抽查）。四层漏斗 L0 849 → L1 10/31 →
L2 51 → L2.5 剔除 5 → L3 过会 8；冻结闸门覆盖 15/38 = 39.5%，情绪闸门六项全否决；
五条预判目标日 2026-11-16（登记·未核）；数据缺口 21 类。

- **两套资金口径严禁串味**：A/B 为 7 亿机构容量口径（仅参考）；C/D 实盘为 ¥100,000（周目标 ¥15,000、单笔最大亏损 ¥5,000、总仓位 ≤15% = ¥15,000）。
- **两套闸门分别判定**：涨停源冻结闸门 ≠ 六项情绪闸门；实盘取更保守者。
- **四层只读旁路无决策权**：v3 五维共振 / GCCEO / 投行量化 / WEC+ima 只给标签、风险提问、清单与叙事脚手架；无剔除权、无打分权、无仓位上调权，不生成 BUY，禁止编造 DCF/LBO/ROE。
- **T−1 核验与 T+2 后验分离**：禁止倒填命中率。
- **三链口径修正**：5 日 +113.79 亿 / 20 日 −687.56 亿（三链全量求和，差异已写入附录 B 与 `gaps`）。

> `templates/unified/*.example.json` 与样本 HTML/PDF 均为 **2026-11-13 快照**，只作结构与版式示例，
> 日更时必须替换为当期 westock 实取真值。Chrome 导 PDF 必须带 `--no-pdf-header-footer`。

---

## 免责声明

本项目仅供教育与研究。数据可能为 T-1；任何收益数字为情景或历史，**不构成投资建议**。
市场有风险，投资需谨慎。

---

**Author**

本 Skill 由 **Wang Dongjie 王东杰** 创作

资深复合型战略财务专家 · 上市公司资本运作操盘手 · 集团化财务管控与风险治理高级工程师

Wdj_@163.com · 13952453499
