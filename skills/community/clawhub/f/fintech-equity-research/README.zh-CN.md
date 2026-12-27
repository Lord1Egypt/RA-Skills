<div align="center">

# 📈 CC Fintech Research Toolkits

**免费股票研究 Agent —— 覆盖美股 · 港股 · 中概股的机构级分析，零订阅成本**

[![GitHub Stars](https://img.shields.io/github/stars/fredtai/Fintech-research?style=social)](https://github.com/fredtai/Fintech-research/stargazers)
[![Version](https://img.shields.io/badge/version-2.2.0-blue.svg)](https://github.com/fredtai/Fintech-research/releases)
[![100% Free](https://img.shields.io/badge/cost-%240-brightgreen.svg)](#-数据源--永远免费)
[![Zero Dependency Core](https://img.shields.io/badge/dependencies-stdlib%20core-brightgreen.svg)](scripts/)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-native-blueviolet.svg)](#-快速开始)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](#-许可证)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

---

## ✨ 这是什么？

**CC Fintech Research Toolkits** 把 Claude Code 变成一位专业的股票研究 Agent，覆盖**全球市场**——美股（AAPL、NVDA、TSLA）、港股（0700.HK、9988.HK）与 A 股通——全部通过统一接口完成。

> 🎯 **数据先行、估值就绪、通俗易懂。** 真实行情通过本地免费的 MCP 服务器自动流入；机构级估值引擎（DCF、反向 DCF、EPV、EVA、蒙特卡洛）与财报质量扫描器（Beneish M-Score、Altman Z-Score）完成分析——每个结论都附带面向非专业读者的通俗解读。

### 为什么做这个？

市面上的股票研究工具大多在以下三者之间被迫取舍：

| 常见工具 | 问题 |
|----------|------|
| 付费终端（Bloomberg、FactSet） | 昂贵、仅企业可用、学习曲线陡峭 |
| 纯 Prompt 技能包 | 没有真实数据——AI 要么编造数字，要么让你手动粘贴 |
| 网页看板 | 无工作流集成、无论点跟踪、不可复现 |

本项目消除了这个取舍：**真实数据 + 机构级方法 + 零成本**，完全自托管。

---

## 🚀 快速开始

### 从 GitHub 安装

```bash
git clone https://github.com/fredtai/Fintech-research.git
cd Fintech-research
pip install -r requirements.txt
claude
```

在 Claude Code 中运行 `/mcp` 确认本地服务器已连接，然后从 `/probe AI us` 开始。

### 从 ClawHub 安装

```bash
clawhub install fredtai/fintech-research
# 或
npx clawhub@latest install fredtai/fintech-research
```

### 30 秒演示

```
你:     /dive 0700.HK

Claude: [通过本地 MCP 获取真实数据 → 运行分析 → 输出信号块]
        ╔══════════════════════════════════════════╗
        ║  Signal: BULLISH · 评分 8.2/10 · 高置信 ║
        ╚══════════════════════════════════════════╝
        ## 普通投资者解读
        简单说：你以 12 倍市盈率买入一家年增长 15% 的公司——
        相当于半价买到优质资产……
```

---

## 🏗️ 架构

```
┌────────────────────────────────────────────────────────────────────┐
│                        你（Claude Code）                          │
│     /probe      /dive      /track      /landscape      /value      │
└──────────────────────────────┬─────────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │   命令调度层          │  .claude/commands/*.md
                    │  + 技能库             │  community-skills/（24 个）
                    └──────────┬────────────┘
                               │
              ┌────────────────┼─────────────────────┐
              │                │                     │
     ┌────────▼───────┐ ┌──────▼────────┐  ┌─────────▼────────┐
     │  本地 MCP       │ │  估值引擎     │  │  财报质量        │
     │  数据服务器     │ │  (纯标准库)  │  │  扫描器          │
     │  (免费数据源)   │ │               │  │  (纯标准库)      │
     └────────┬───────────┘ └─────────────┘  └──────────────────┘
              │
     ┌────────┴──────────────────────────────────────────┐
     │  yfinance │ SEC EDGAR │ HKEX │ FRED │ NewsAPI/RSS   │  100% 免费
     └───────────────────────────────────────────────────────┘
                               │
                    ┌───────────▼────────────┐
                    │  SQLite 缓存 (TTL)      │  行情 1h / 基本面 4h
                    └────────────────────────┘
```

**设计原则：** MCP 层保持轻量（取数 → 截断行数 → 缓存），重分析全部放在零依赖的标准库脚本中，所有输出都截断并预聚合以控制 Token。

---

## 📋 命令参考

| 命令 | 用途 | 示例 |
|------|------|------|
| `/probe` | 主题发现、筛选、点子生成 | `/probe AI us`、`/probe EV hk` |
| `/dive` | 单票深度基本面分析 | `/dive AAPL`、`/dive 0700.HK` |
| `/track` | 组合监控、论点验证、观察清单 | `/track NVDA`、`/track`（清单） |
| `/landscape` | 中美港宏观分析 | `/landscape global` |
| `/value` | 机构级估值引擎 | `/value dcf 0700.HK`、`/value reverse AAPL` |

所有命令支持 `--depth quick|balanced|deep`（Token 控制），支持**美股代码**、**`.HK` 港股代码**与 **AH 股对**。

---

## 🧮 估值引擎（`scripts/valuation.py`）

零依赖 Python（仅标准库）。可独立运行，也可通过 `/value` 调用：

| 方法 | 回答什么问题 |
|------|-------------|
| **三情景 DCF** | 概率加权公允价值（牛 25% / 基准 50% / 熊 25%），含增长率衰减与摊薄 |
| **反向 DCF** ⭐ | *当前股价已经隐含了多少增长？*——机构最有价值的一个习惯 |
| **EPV** | Greenwald 盈利能力价值——如果公司从今天起不再增长，值多少钱？（护城河测试） |
| **EVA** | ROIC 是否大于 WACC？增长是在创造价值还是毁灭价值？ |
| **蒙特卡洛** | 不确定性高时，给出 P10–P90 的公允价值分布 |
| **PVGO** | 股价中有多少是在为未来增长付费，多少是对现有业务的定价 |
| **Kelly-lite** | 根据上行/下行不对称性给出仓位参考 |

```bash
python3 scripts/valuation.py --demo   # 完整示例，含通俗解读
```

## 🔍 财报质量扫描（`scripts/forensic.py`）

在**买入之前**识别利润操纵与财务困境：

| 检查项 | 检测器 |
|--------|--------|
| **Beneish M-Score** | 8 变量统计模型检测利润操纵（M > −1.78 为预警） |
| **Altman Z-Score** | 5 变量破产预测（Z < 1.81 为危险区） |
| **盈利质量** | 经营现金流 vs 净利润——真金白银还是账面利润？ |
| **红旗清单** | 应收增速超收入、毛利率下滑、资产"变软" |

输出 **A/B/C/D 可信度评级** + 通俗解释。

```bash
python3 scripts/forensic.py --demo-healthy        # → A 级
python3 scripts/forensic.py --demo-manipulative # → D 级 🚨
```

---

## 📡 标准化输出：Signal Block（信号块）

全部 24 个技能共享同一输出契约——机器可读**且**人可读：

```
╔══════════════════════════════════════════════════════════╗
║                 投资信号（INVESTMENT SIGNAL）              ║
╠══════════════════════════════════════════════════════════╣
║  信号:    看多 BULLISH  │  评分:    8.5 / 10            ║
║  置信度:  高 HIGH      │  周期:    长期 LONG-TERM      ║
╠══════════════════════════════════════════════════════════╣
║  操作:    买入 BUY     │  信念:    强 STRONG           ║
╚══════════════════════════════════════════════════════════╝
```

每次分析强制包含三个部分：

1. **Data & Sources 头部**——数据日期、来源、获取方式、置信度
2. **JSON 尾部**——`{signal, score, confidence, ...}` 供下游自动化消费
3. **普通投资者解读**——意味着什么、关键驱动、最大风险、适合谁、下一步——**零行话**，技术术语出现时附术语表

---

## 🌍 三种运行方式

| 模式 | 适用场景 | 用法 |
|------|----------|------|
| **MCP 模式**（默认） | 带本地工具的 Claude Code | 数据自动获取、缓存、截断 |
| **纯 Prompt 模式** | ChatGPT / Claude.ai / 任意 LLM | 使用 `prompts/stock-eval-prompt.md`——结构化框架，无需本地环境 |
| **独立脚本** | CI、Notebook、其他 Agent | `python3 scripts/valuation.py --config x.json` |

## 🏭 行业 KPI 包

深度分析技能按行业切换指标（`docs/industries/`）：

| 包 | 行业特有指标 |
|----|-------------|
| `tech.md` | ARR、NRR、Rule of 40、Magic Number、LTV/CAC |
| `bank.md` | CET1、NIM、Efficiency Ratio、NPL、P/B 估值逻辑、AH 内银提示 |

---

## 🔌 数据源 —— 永远免费

| 优先级 | 来源 | 覆盖 | 认证 |
|--------|------|------|------|
| P0 | **yfinance** | 全球行情、基本面、历史（美/港/中） | 无 |
| P0 | **HKEX News** | 港股披露易 | 无 |
| P1 | **SEC EDGAR** | 美股申报（10-K/10-Q/8-K） | 无 |
| P1 | **FRED** | 美国及全球宏观序列 | 无 |
| P2 | **NewsAPI + RSS** | 新闻信号（免费额度 + 订阅源） | 免费 Key |
| P3 | 东方财富 / 新浪 | A 股备用（已文档化） | 无 |

> 零订阅、零付费 API。唯一可选的 Key 是 NewsAPI 免费额度，其余全部无需任何凭证。

## 🗂️ 仓库结构

```
├── .mcp.json                     # 本地 MCP 服务器注册
├── .claude/                      # 命令 + mode/style 配置
├── community-skills/             # 24 个技能: probe(3) dive(5) track(3) landscape(3) + shared
│   └── _shared/signal-block.md   # 输出标准（EN + 中文）
├── anthropic-equity-research-skills/  # 内置深度研究参考（懒加载）
├── mcp-server/                   # FastMCP 服务器：SQLite 缓存 + 各数据源客户端
├── scripts/                      # ⭐ valuation.py · forensic.py（纯标准库）
├── prompts/                      # 面向非 Claude Code 用户的纯 LLM 模式
├── docs/
│   ├── data-sources.md           # EN · 中文简体 · 中文繁體
│   ├── tools.md                  # MCP 工具参考（EN · 中文 · 繁體）
│   └── industries/               # 行业 KPI 包
└── SKILL.md                      # 技能清单（供 Registry 使用）
```

## 🧠 Token 纪律

- 每个技能 ≤300 行，按需加载；内置深度研究参考仅在用户显式选择时懒加载
- 所有 MCP 输出有上限：行情 ≤100 行 · 批量 ≤10 只 · SQL ≤20 行
- 优先使用 `batch_ticker_info` 而非重复单票调用；优先预聚合指标而非原始报表
- `--depth quick|balanced|deep` 按问题规模伸缩证据量

## 🤝 致谢

- 估值方法论改编自 [rollingSirius/equity-research-skill](https://github.com/rollingSirius/equity-research-skill)（MIT）——重写为零依赖标准库版本
- Signal Block 格式与论点证伪模式受 [yennanliu/InvestSkill](https://github.com/yennanliu/InvestSkill) 启发
- 内置深度技能改编自 Anthropic 股票研究技能集

## 📄 许可证

MIT —— 见 [LICENSE](LICENSE)。
