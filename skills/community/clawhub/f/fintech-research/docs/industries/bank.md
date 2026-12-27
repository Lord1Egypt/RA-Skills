# Banking Sector KPI Pack

## 行业特定指标

| 指标 | 全称 | 通俗解释 | 优秀基准 |
|------|------|---------|---------|
| **CET1** | Common Equity Tier 1 | 核心一级资本充足率：银行最优质的资本占比，越高越安全 | >12% |
| **NIM** | Net Interest Margin | 净息差：贷款利率 - 存款利率，银行的主要利润来源 | >2.5% |
| **Efficiency Ratio** | Efficiency Ratio | 成本收入比：每赚 1 元需要花多少成本，越低越好 | <60% |
| **NPL** | Non-Performing Loans | 不良贷款率：借钱收不回来的比例 | <2% |
| **ROE** | Return on Equity | 净资产收益率：股东的钱每年赚多少 | >12% |
| **ROA** | Return on Assets | 总资产收益率：银行用所有资产赚钱的能力 | >1% |
| **LDR** | Loan-to-Deposit Ratio | 存贷比：银行借出去的钱 vs 吸收存款，太高有流动性风险 | 70-80% |
| **P/B** | Price-to-Book | 市净率：股价是净资产的多少倍，银行通常用 P/B 估值 | 1-2x |

## 估值方法论

### 银行估值特点
- **P/B 为主**: 银行是重资产行业，用 P/B 而非 P/E
- **P/E 为辅**: 10-15x 为合理区间
- **Dividend Yield**: 银行股通常分红较高，>4% 有吸引力

### 关键公式
```
Fair P/B = (ROE - g) / (COE - g)
- ROE: 净资产收益率
- g: 永续增长率 (通常 2-3%)
- COE: 股权成本 (通常 8-10%)

ROE > COE → P/B > 1 (溢价)
ROE < COE → P/B < 1 (折价)
```

## 行业风险因子

1. **利率风险**: 利率上升/下降对 NIM 的影响
2. **信用风险**: 经济衰退导致 NPL 上升
3. **流动性风险**: 挤兑、资金链断裂
4. **监管风险**: 资本要求提高、业务范围限制
5. **金融科技冲击**: 数字货币、P2P、 neobanks

## 一手数据源

- **SEC EDGAR**: 10-K, 10-Q (美国银行)
- **HKEX**: 年报、公告 (香港银行)
- **FDIC**: 美国银行存款数据
- **央行**: 各央行公布的金融稳定报告

## 示例分析框架

```
Bank Analysis Checklist:
1. Capital Adequacy (CET1 > 12%, Tier 1 > 14%)
2. Profitability (ROE > 12%, NIM > 2.5%)
3. Asset Quality (NPL < 2%, Provision Coverage > 150%)
4. Efficiency (Cost/Income < 60%)
5. Valuation (P/B < 1.5x, Dividend Yield > 4%)
6. Moat (Deposit franchise, switching costs)
```

## 港股银行特别提示

- **内银股**: 0939.HK (建行), 1398.HK (工行), 3988.HK (中行), 1288.HK (农行), 1658.HK (邮储)
- **特点**: P/B 通常 < 1x，分红率高 (>5%)，但增长缓慢
- **风险**: 房地产敞口、地方政府债务
- **AH 溢价**: 同一银行 A 股 vs H 股价差
