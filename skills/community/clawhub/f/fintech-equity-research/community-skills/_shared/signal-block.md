# Standardized Signal Block Output

Every analysis MUST conclude with this standardized block + JSON footer.

## Signal Block Format

```
╔══════════════════════════════════════════════════════════╗
║                 INVESTMENT SIGNAL                          ║
╠══════════════════════════════════════════════════════════╣
║  Signal:      [BULLISH / NEUTRAL / BEARISH]               ║
║  Confidence:  [HIGH / MEDIUM / LOW]                       ║
║  Horizon:     [SHORT / MEDIUM / LONG-TERM]                 ║
║  Score:       [X.X] / 10                                  ║
╠══════════════════════════════════════════════════════════╣
║  Action:      [BUY / HOLD / SELL]                         ║
║  Conviction:  [STRONG / MODERATE / WEAK]                  ║
╚══════════════════════════════════════════════════════════╝
```

**Score Guide:**
- 8.0–10.0: Strongly Bullish (强烈看好)
- 6.0–7.9: Moderately Bullish (温和看好)
- 4.0–5.9: Neutral (中性)
- 2.0–3.9: Moderately Bearish (温和看空)
- 0.0–1.9: Strongly Bearish (强烈看空)

**Confidence Levels:**
- HIGH: Strong data, clear signals (数据充分，信号明确)
- MEDIUM: Mixed signals (信号混合)
- LOW: Limited data, conflicting signals (数据有限，信号矛盾)

**Horizon:**
- SHORT-TERM: 1 week – 3 months (短期)
- MEDIUM-TERM: 3 months – 1 year (中期)
- LONG-TERM: 1+ years (长期)

## Human-Readable Explanation (人性化解释)

**CRITICAL**: After the Signal Block, ALWAYS add a plain-language summary:

```markdown
## 普通投资者解读 (Plain-Language Summary)

**这个评分意味着什么？**
用一句话解释信号 + 置信度 + 时间周期的实际含义。

**关键驱动因素是什么？**
- 因素 1: [为什么看好/看空，用生活化比喻]
- 因素 2: [具体数据支撑]

**适合什么样的投资者？**
[保守型/激进型/长期持有型/短线交易者]

**最大的风险是什么？**
[用大白话说明可能亏钱的场景]

**下一步建议？**
[什么时候重新评估 / 关注什么指标]
```

## Examples

### Example 1: Strong Bullish

```markdown
╔══════════════════════════════════════════════════════════╗
║                 INVESTMENT SIGNAL                          ║
╠══════════════════════════════════════════════════════════╣
║  Signal:      BULLISH                                      ║
║  Confidence:  HIGH                                         ║
║  Horizon:     LONG-TERM                                    ║
║  Score:       8.5 / 10                                     ║
╠══════════════════════════════════════════════════════════╣
║  Action:      BUY                                          ║
║  Conviction:  STRONG                                       ║
╚══════════════════════════════════════════════════════════╝

## 普通投资者解读

**这个评分意味着什么？**
这是一个"强烈看好"的信号。简单来说，就是我们的分析显示这只股票被低估了，未来 1-3 年有较大的上涨空间。

**关键驱动因素是什么？**
- **低估值**: 当前市盈率只有 12 倍，而同行业平均是 25 倍。就像买同样质量的东西，但价格只有一半。
- **强劲现金流**: 公司每年产生的自由现金流是净利润的 1.5 倍，说明赚的是"真金白银"，不是账面数字。

**适合什么样的投资者？**
适合有耐心、愿意持有 1 年以上的长期投资者。不适合追求短期暴利的投机者。

**最大的风险是什么？**
如果行业整体衰退（比如经济大萧条），或者公司出现重大丑闻，股价可能继续下跌 20-30%。

**下一步建议？**
建议分批买入（比如每周买 20%），而不是一次性全仓。关注下个季度的财报，如果利润下滑超过 10%，需要重新评估。
```

### Example 2: Neutral

```markdown
╔══════════════════════════════════════════════════════════╗
║                 INVESTMENT SIGNAL                          ║
╠══════════════════════════════════════════════════════════╣
║  Signal:      NEUTRAL                                      ║
║  Confidence:  MEDIUM                                       ║
║  Horizon:     MEDIUM-TERM                                  ║
║  Score:       5.0 / 10                                     ║
╠══════════════════════════════════════════════════════════╣
║  Action:      HOLD                                         ║
║  Conviction:  MODERATE                                     ║
╚══════════════════════════════════════════════════════════╝

## 普通投资者解读

**这个评分意味着什么？**
这是一个"观望"信号。股票既不便宜也不贵，就像站在十字路口，看不清该往哪走。

**关键驱动因素是什么？**
- **估值合理**: 当前市盈率 22 倍，与历史平均（21 倍）基本持平，没有明显的低估或高估。
- **增长放缓**: 上季度营收增长从 15% 放缓到 8%，就像开车时松了油门。

**适合什么样的投资者？**
适合已经持有该股票的投资者继续持有，但不建议现在新买入。

**最大的风险是什么？**
如果增长继续放缓，估值可能被证明还是太贵，股价有 15% 的下跌空间。

**下一步建议？**
等待下个季度财报，如果增长回升到 12% 以上，可以考虑加仓；如果跌破 5%，考虑减仓。
```

## JSON Footer (Machine-Readable)

Immediately after the Signal Block (before human-readable section), output:

```json
{
  "fintech_research": "1",
  "skill": "<skill_name>",
  "ticker": "<TICKER or null>",
  "as_of": "<YYYY-MM-DD>",
  "signal": "BULLISH | NEUTRAL | BEARISH",
  "confidence": "HIGH | MEDIUM | LOW",
  "horizon": "SHORT-TERM | MEDIUM-TERM | LONG-TERM",
  "score": 0.0,
  "action": "BUY | HOLD | SELL",
  "conviction": "STRONG | MODERATE | WEAK",
  "data_source": "yfinance | SEC | HKEX | user_provided",
  "retrieval": "MCP | web | manual"
}
```

## Data & Sources Header

**MANDATORY** at the beginning of every analysis:

```markdown
## Data & Sources

| Field | Value |
|-------|-------|
| **As of** | 2026-05-15 |
| **Source** | yfinance, SEC EDGAR 10-Q |
| **Retrieval** | MCP auto-fetch |
| **Confidence** | HIGH |

**Data Freshness Warning:**
- Price data: 1 hour ago (real-time)
- Fundamentals: 3 months old (Q1 2026)
- News: 2 days old

⚠️ **If using stale data (>6 months)**: Display warning prominently.
```

## Glossary of Terms (术语表)

Every report MUST include a glossary for non-professional readers:

```markdown
## 术语解释 (Glossary)

| 缩写 | 全称 | 通俗解释 |
|------|------|---------|
| **P/E** | Price-to-Earnings Ratio | 市盈率：股价是每年利润的多少倍。20 倍 = 20 年回本。 |
| **FCF** | Free Cash Flow | 自由现金流：公司每年真正赚到手的现金，可以用来分红或再投资。 |
| **ROIC** | Return on Invested Capital | 投入资本回报率：公司用股东和债权人的钱赚钱的能力。>10% 为优秀。 |
| **WACC** | Weighted Average Cost of Capital | 加权平均资本成本：公司用钱的"利息"，通常是 8-12%。 |
| **EBITDA** | Earnings Before Interest, Taxes, Depreciation, Amortization | 息税折旧摊销前利润：剔除融资成本和非现金项目后的"经营利润"。 |
| **NRR** | Net Revenue Retention | 净收入留存率：SaaS 公司老客户今年 vs 去年付费金额的变化。>100% 为优秀。 |
| **Moat** | Economic Moat | 护城河：公司阻止竞争对手抢走生意的"防护墙"（品牌、专利、网络效应等）。 |
| **TV** | Terminal Value | 终值：假设公司永续经营，未来所有年份利润的现值总和。 |
```

---

## Integration with Existing Skills

Update all 14 skills to:

1. **Start with** Data & Sources header
2. **End with** Signal Block + JSON footer + Human-readable summary
3. **Include** Glossary if using >3 technical terms
