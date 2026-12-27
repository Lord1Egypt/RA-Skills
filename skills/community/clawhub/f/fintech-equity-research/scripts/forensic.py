#!/usr/bin/env python3
"""
Forensic Accounting Scanner v1.0
Detects earnings manipulation and financial distress risk.

Implements:
1. Beneish M-Score (8-variable)
2. Altman Z-Score (5-variable)
3. Earnings Quality (Accruals) Check
4. Red Flag Detector

Zero external dependencies. Pure Python stdlib.
"""
import json, sys, argparse

def beneish_m_score(d):
    """
    Calculate Beneish M-Score (8-variable model).
    
    M-Score = -4.84 + 0.92*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI + 0.115*DEPI
              - 0.172*SGAI + 4.679*TATA - 0.327*LVGI
    
    M-Score > -1.78 indicates possible earnings manipulation.
    
    Input `d` requires these YoY changes:
    - dsri: Days Sales in Receivables Index (Receivables_t/Sales_t) / (Receivables_t-1/Sales_t-1)
    - gmi: Gross Margin Index (Gross Margin_t-1 / Gross Margin_t)
    - aqi: Asset Quality Index (1 - (Current Assets + PPE) / Total Assets)_t / _t-1
    - sgi: Sales Growth Index (Sales_t / Sales_t-1)
    - depi: Depreciation Index (Dep_t-1/(PPE_t-1+Dep_t-1)) / (Dep_t/(PPE_t+Dep_t))
    - sgai: SG&A Index (SG&A_t/Sales_t) / (SG&A_t-1/Sales_t-1)
    - tata: Total Accruals to Total Assets (Net Income - CFO) / Total Assets
    - lvgi: Leverage Index ((LTD_t + Current Liab_t)/Total Assets_t) / _t-1
    """
    m = -4.84 \
        + 0.920 * d['dsri'] \
        + 0.528 * d['gmi'] \
        + 0.404 * d['aqi'] \
        + 0.892 * d['sgi'] \
        + 0.115 * d['depi'] \
        - 0.172 * d['sgai'] \
        + 4.679 * d['tata'] \
        - 0.327 * d['lvgi']
    return m

def interpret_m_score(m):
    """Interpret Beneish M-Score."""
    if m > -1.78:
        return {
            'risk': 'HIGH',
            'label': 'Possible Earnings Manipulation',
            'emoji': '🚨',
            'plain': 'This company shows statistical signs of potentially inflating profits. Be very careful.'
        }
    elif m > -2.22:
        return {
            'risk': 'MEDIUM',
            'label': 'Some Warning Signs',
            'emoji': '⚠️',
            'plain': 'There are some unusual patterns in the financials, but not definitive proof of manipulation.'
        }
    else:
        return {
            'risk': 'LOW',
            'label': 'Low Manipulation Risk',
            'emoji': '✅',
            'plain': 'The financials look normal. No obvious signs of earnings manipulation.'
        }

def altman_z_score(d):
    """
    Calculate Altman Z-Score (original 5-variable model for public manufacturers).
    
    Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
    
    Where:
    - X1 = Working Capital / Total Assets
    - X2 = Retained Earnings / Total Assets
    - X3 = EBIT / Total Assets
    - X4 = Market Value Equity / Book Value Liabilities
    - X5 = Sales / Total Assets
    
    Zones:
    - Z > 2.99: Safe (低破产风险)
    - 1.81 < Z < 2.99: Grey zone (灰色地带)
    - Z < 1.81: Distress (高风险)
    """
    z = 1.2 * d['x1'] \
        + 1.4 * d['x2'] \
        + 3.3 * d['x3'] \
        + 0.6 * d['x4'] \
        + 1.0 * d['x5']
    return z

def interpret_z_score(z):
    """Interpret Altman Z-Score."""
    if z > 2.99:
        return {
            'zone': 'SAFE',
            'label': 'Low Bankruptcy Risk',
            'emoji': '✅',
            'plain': 'This company is financially stable. Low risk of going bankrupt in the next 2 years.'
        }
    elif z > 1.81:
        return {
            'zone': 'GREY',
            'label': 'Grey Zone',
            'emoji': '⚠️',
            'plain': 'This company is in a "grey zone". It could go either way. Monitor closely.'
        }
    else:
        return {
            'zone': 'DISTRESS',
            'label': 'High Bankruptcy Risk',
            'emoji': '🚨',
            'plain': 'This company shows signs of financial distress. There is a real risk it could go bankrupt.'
        }

def earnings_quality(cfo, net_income):
    """
    Simple earnings quality check.
    
    Args:
        cfo: Operating Cash Flow
        net_income: Net Income
    
    Returns:
        quality_score: CFO / Net Income
        - > 1.2: High quality (cash-backed earnings)
        - 0.8-1.2: Normal
        - < 0.8: Low quality (accrual-heavy earnings)
    """
    if net_income == 0:
        return None, 'Cannot calculate (Net Income = 0)'
    
    ratio = cfo / net_income
    
    if ratio > 1.2:
        return ratio, {
            'quality': 'HIGH',
            'emoji': '✅',
            'plain': f'Cash flow is {ratio:.1f}x net income. The company is generating real cash, not just accounting profits.'
        }
    elif ratio >= 0.8:
        return ratio, {
            'quality': 'NORMAL',
            'emoji': '✅',
            'plain': f'Cash flow is {ratio:.1f}x net income. This is normal and healthy.'
        }
    else:
        return ratio, {
            'quality': 'LOW',
            'emoji': '⚠️',
            'plain': f'Cash flow is only {ratio:.1f}x net income. The company may be booking profits that haven\'t turned into cash yet.'
        }

def red_flags(d):
    """Detect common red flags."""
    flags = []
    
    # 1. Receivables growing faster than sales
    if d.get('dsri', 0) > 1.2:
        flags.append({
            'flag': '🚩 Receivables Growing Faster Than Sales',
            'severity': 'HIGH',
            'plain': 'The company is billing customers more aggressively, but not collecting cash as quickly. This could mean they\'re pushing sales to meet targets.'
        })
    
    # 2. Gross margin declining
    if d.get('gmi', 0) > 1.1:
        flags.append({
            'flag': '🚩 Gross Margin Declining',
            'severity': 'MEDIUM',
            'plain': 'The company\'s profit margin is shrinking. This could mean increased competition or rising costs.'
        })
    
    # 3. High accruals
    if d.get('tata', 0) > 0.05:
        flags.append({
            'flag': '🚩 High Accruals',
            'severity': 'HIGH',
            'plain': 'A large gap between accounting profit and cash flow. This is a classic sign of aggressive revenue recognition.'
        })
    
    # 4. Sales growing too fast
    if d.get('sgi', 0) > 1.5:
        flags.append({
            'flag': '🚩 Rapid Sales Growth',
            'severity': 'MEDIUM',
            'plain': 'Sales are growing very quickly (>50% YoY). This could be legitimate growth, or it could be unsustainable.'
        })
    
    # 5. Asset quality deteriorating
    if d.get('aqi', 0) > 1.2:
        flags.append({
            'flag': '🚩 Asset Quality Deteriorating',
            'severity': 'MEDIUM',
            'plain': 'More of the company\'s assets are in "soft" categories (goodwill, intangibles) rather than hard assets like cash and equipment.'
        })
    
    return flags

def generate_report(d, company_name='Company'):
    """Generate complete forensic accounting report."""
    
    print("=" * 70)
    print(f"  FORENSIC ACCOUNTING REPORT - {company_name}")
    print("=" * 70)
    
    # 1. Beneish M-Score
    print("\n📊 BENEISH M-SCORE (Earnings Manipulation Detector)")
    print("-" * 70)
    m = beneish_m_score(d)
    interp = interpret_m_score(m)
    print(f"  M-Score: {m:.2f} (Threshold: -1.78)")
    print(f"  {interp['emoji']} {interp['risk']} RISK: {interp['label']}")
    print(f"\n  Plain Language: {interp['plain']}")
    
    # 2. Altman Z-Score
    print("\n📊 ALTMAN Z-SCORE (Bankruptcy Risk Predictor)")
    print("-" * 70)
    z = altman_z_score(d)
    z_interp = interpret_z_score(z)
    print(f"  Z-Score: {z:.2f}")
    print(f"  Zones: > 2.99 Safe | 1.81-2.99 Grey | < 1.81 Distress")
    print(f"  {z_interp['emoji']} {z_interp['zone']} ZONE: {z_interp['label']}")
    print(f"\n  Plain Language: {z_interp['plain']}")
    
    # 3. Earnings Quality
    print("\n📊 EARNINGS QUALITY (Cash vs Accounting Profit)")
    print("-" * 70)
    cfo = d.get('cfo', 0)
    ni = d.get('net_income', 0)
    ratio, eq_interp = earnings_quality(cfo, ni)
    if ratio:
        print(f"  CFO / Net Income: {ratio:.2f}x")
        print(f"  {eq_interp['emoji']} QUALITY: {eq_interp['quality']}")
        print(f"\n  Plain Language: {eq_interp['plain']}")
    
    # 4. Red Flags
    print("\n📊 RED FLAGS DETECTED")
    print("-" * 70)
    flags = red_flags(d)
    if flags:
        for f in flags:
            print(f"\n  {f['flag']} [{f['severity']}]")
            print(f"  {f['plain']}")
    else:
        print("  ✅ No major red flags detected.")
    
    # 5. Overall Assessment
    print("\n" + "=" * 70)
    print("  OVERALL ASSESSMENT")
    print("=" * 70)
    
    risk_score = 0
    if m > -1.78: risk_score += 2
    elif m > -2.22: risk_score += 1
    
    if z < 1.81: risk_score += 2
    elif z < 2.99: risk_score += 1
    
    if ratio and ratio < 0.8: risk_score += 1
    
    risk_score += len([f for f in flags if f['severity'] == 'HIGH']) * 2
    risk_score += len([f for f in flags if f['severity'] == 'MEDIUM']) * 1
    
    if risk_score <= 1:
        grade = 'A'
        emoji = '✅'
        plain = 'This company\'s financials look clean and trustworthy.'
    elif risk_score <= 3:
        grade = 'B'
        emoji = '✅'
        plain = 'The financials look mostly fine, but there are a few areas to watch.'
    elif risk_score <= 5:
        grade = 'C'
        emoji = '⚠️'
        plain = 'There are some warning signs. You should dig deeper before investing.'
    else:
        grade = 'D'
        emoji = '🚨'
        plain = 'This company shows multiple red flags. Be very careful or avoid entirely.'
    
    print(f"\n  {emoji} CREDIBILITY GRADE: {grade}")
    print(f"\n  Plain Language: {plain}")
    
    # Signal Block
    print(f"\n{'='*70}")
    print("  FORENSIC SIGNAL")
    print("=" * 70)
    signal = "PASS" if grade in ['A', 'B'] else "CAUTION" if grade == 'C' else "FAIL"
    print(f"""
╔══════════════════════════════════════════════════════════╗
║              FINANCIAL STATEMENT QUALITY                   ║
╠══════════════════════════════════════════════════════════╣
║  Grade:        {grade} ({risk_score} risk points)                        ║
║  Signal:       {signal}                                    ║
║  M-Score:      {m:.2f} (Manipulation risk)                  ║
║  Z-Score:      {z:.2f} (Bankruptcy risk)                    ║
╠══════════════════════════════════════════════════════════╣
║  Action:       {'PROCEED with confidence' if grade in ['A','B'] else 'INVESTIGATE further' if grade == 'C' else 'AVOID or SHORT'}            ║
╚══════════════════════════════════════════════════════════╝

## 普通投资者解读 (Plain-Language Summary)

**这个公司财务可信吗？**
{plain}

**关键发现是什么？**
- **操纵风险**: {'有操纵利润的嫌疑' if m > -1.78 else '看起来正常'}
- **破产风险**: {'高风险，可能撑不过2年' if z < 1.81 else '有些风险，需要关注' if z < 2.99 else '财务稳健，破产风险低'}
- **盈利质量**: {'利润是真金白银' if ratio and ratio > 1 else '利润可能只是账面数字'}

**最大的红旗是什么？**
{flags[0]['plain'] if flags else '没有发现明显问题'}

**适合谁？**
{ '• 所有类型的投资者都可以考虑' if grade in ['A', 'B'] else '• 只有非常谨慎、愿意深入研究的投资者才应该考虑' if grade == 'C' else '• 大多数人应该避开，只有做空者或高风险投机者可考虑'}
""")
    
    return {
        'm_score': m,
        'z_score': z,
        'grade': grade,
        'signal': signal,
        'red_flags': len(flags)
    }

# Demo data (healthy company)
DEMO_HEALTHY = {
    'dsri': 1.05, 'gmi': 0.98, 'aqi': 1.02, 'sgi': 1.15,
    'depi': 0.98, 'sgai': 1.01, 'tata': 0.02, 'lvgi': 1.05,
    'x1': 0.25, 'x2': 0.35, 'x3': 0.12, 'x4': 2.5, 'x5': 1.5,
    'cfo': 120, 'net_income': 100
}

# Demo data (manipulative company)
DEMO_MANIPULATIVE = {
    'dsri': 1.45, 'gmi': 1.35, 'aqi': 1.28, 'sgi': 1.85,
    'depi': 1.15, 'sgai': 0.95, 'tata': 0.18, 'lvgi': 1.55,
    'x1': 0.08, 'x2': 0.12, 'x3': 0.02, 'x4': 0.8, 'x5': 0.6,
    'cfo': 45, 'net_income': 120
}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', help='JSON file with financial data')
    ap.add_argument('--demo-healthy', action='store_true')
    ap.add_argument('--demo-manipulative', action='store_true')
    ap.add_argument('--company', default='Demo Company')
    a = ap.parse_args()
    
    if a.demo_healthy:
        generate_report(DEMO_HEALTHY, 'Healthy Corp (Demo)')
    elif a.demo_manipulative:
        generate_report(DEMO_MANIPULATIVE, 'Manipulative Corp (Demo)')
    elif a.config:
        with open(a.config) as f:
            d = json.load(f)
        generate_report(d, a.company)
    else:
        ap.print_help(); sys.exit(1)
