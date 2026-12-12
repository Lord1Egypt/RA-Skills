# 📊 模块 1：数据换算

---

#### 1.1 房贷计算器

**✅ 开箱即用** ｜ 🌐 [在线房贷计算器](https://www.zhujisuanqi.com/)

<details>
<summary>📋 展开查看命令</summary>

```python
import math
try:
    P = float(input("贷款总额(万元): ") or 100) * 10000
    n = int(float(input("贷款年限: ") or 30) * 12)
    r = float(input("年利率(%): ") or 4.2) / 100 / 12
    method = input("方式(等额本息/等额本金): ").strip() or "等额本息"
    if n <= 0:
        print("❌ 贷款年限必须大于0")
    elif r <= 0:
        print("❌ 年利率必须大于0")
    elif method == "等额本息":
        m = P*r*(1+r)**n / ((1+r)**n-1)
        total = m * n
        print(f"月供: {m:.2f}元 | 总利息: {total-P:.2f}元 | 还款总额: {total:.2f}元")
    else:
        tot = sum(P/n + (P-P*i/n)*r for i in range(n))
        print(f"首月: {P/n+P*r:.2f}元 | 末月: {P/n+r*(P/n):.2f}元 | 总利息: {tot-P:.2f}元")
except ValueError:
    print("❌ 输入错误：请输入有效数字。例如：贷款100万输 100，年限30年输 30")
```

</details>

---

#### 1.2 五险一金 + 个税计算器 ⭐ v4.2.0 引擎 v2

**✅ 开箱即用**

> v4.2.0 数据与引擎分离：`tax_policy.py`（政策常量）+ `tax_loader.py`（全国城市包加载/校验，零第三方依赖）+ `tax_engine_v2.py`（计算引擎）。覆盖 19 个城市，未收录城市按同省参考并明确标注。

**引擎加载（下方每个代码块开头必须先执行本段）**

```python
import os, sys
ROOT = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
if not os.path.exists(os.path.join(ROOT, "tax_engine_v2.py")):
    ROOT = next((c for c in [os.environ.get("WB_SKILL_DIR", ""), os.getcwd()]
                 if c and os.path.exists(os.path.join(c, "tax_engine_v2.py"))), ROOT)
sys.path.insert(0, ROOT)
from tax_engine_v2 import (calc_social_insurance, calc_salary_tax, calc_bonus_separate,
                           compare_bonus, calc_other_income, annual_reconciliation,
                           resolve_city, list_supported_cities)
```

**支持城市**：`list_supported_cities()` 返回 19 城清单；输入支持中文名/拼音 code/模糊匹配（`resolve_city("阜阳")` → `fuyang`）。

---

##### 1.2.1 五险一金 + 工资个税

```python
city = input("城市(如 北京/阜阳，默认北京): ").strip() or "beijing"
code, w = resolve_city(city)
if w:
    print(w[0])
salary = float(input("税前月薪: ") or 15000)
si, err = calc_social_insurance(salary, code)
if err:
    print(err[0])
else:
    print(f"个人五险一金: {si['personal_total']:.2f} | 单位合计: {si['company_total']:.2f}")
    r, err = calc_salary_tax(salary, city_code=code)
    if err:
        print(err[0])
    else:
        print(f"年应纳税所得: {r['taxable_income']:.2f} | 个税: {r['tax']:.2f} ({r['tax_rate_used']})")
        print(f"税后年收入: {r['net_annual']:.2f} | 月均: {r['monthly_net_avg']:.2f}")
    for x in si["warnings"]:
        print(x)
```

---

##### 1.2.2 年终奖双模式对比 ⭐ v4.2.0 新增

> 单独计税：奖金 ÷12 定档；并入综合：全额计入年度综合所得。输出更优方案与节税金额，接近临界点时提示「多发反而少拿」。

```python
salary = float(input("税前月薪: ") or 15000)
bonus = float(input("年终奖金额: ") or 36000)
code, _ = resolve_city(input("城市(默认北京): ").strip() or "beijing")
r, err = calc_salary_tax(salary, city_code=code, bonus_amount=bonus)
if err:
    print(err[0])
else:
    c = r["bonus_compare"]
    print(f"单独计税: 税 {c['separate']['tax']:.2f} | 净到手 {c['separate']['net']:.2f}")
    print(f"并入综合: 奖金税 {c['merged']['bonus_tax']:.2f} | 净到手 {c['merged']['net_bonus']:.2f}")
    print(f"更优方案: {c['better_plan']} | 节税 {c['save_amount']:.2f}")
    if c["critical_points_nearby"]:
        print(f"⚠️ 接近临界点 {c['critical_points_nearby']}，跨档后可能多发反而少拿")
    print("政策依据:", c["policy_ref"])
```

---

##### 1.2.3 三类所得（劳务报酬 / 稿酬 / 特许权使用费）⭐ v4.2.0 新增

> 劳务/特许权：收入 ≤4000 减 800，>4000 按 80%；稿酬：80% × 70%（即 56%）。

```python
t = input("类型(劳务/稿酬/特许权): ").strip()
amt = float(input("收入金额: ") or 5000)
wd = float(input("已预扣税额(默认0): ") or 0)
r, err = calc_other_income({"劳务": "labor", "稿酬": "author", "特许权": "royalty"}.get(t, "labor"), amt, wd)
if err:
    print(err[0])
else:
    print(f"{r['type_name']} 收入 {r['gross']:.2f} → 收入额 {r['income_amount']:.2f} ({r['rule_note']})")
    print(f"应纳税: {r['annual_tax_on_this']:.2f} | 已预缴: {r['already_withheld']:.2f} | 应补: {r['to_supplement']:.2f}")
    print(r["disclaimer"])
```

---

##### 1.2.4 年度汇算试算（补/退税估算）⭐ v4.2.0 新增

> 综合所得年度汇算：应纳税所得 = 收入额 − 6万 − 三险一金 − 专项附加扣除 − 其他扣除；与已预缴比较得补/退税。

```python
income = float(input("全年综合所得收入额: ") or 240000)
social = float(input("全年三险一金(个人缴纳): ") or 0)
prepaid = float(input("全年已预缴税额: ") or 0)
r = annual_reconciliation(income, social_insurance=social, prepaid_tax=prepaid,
                          special_deductions={"children": 1})
print(f"应纳税所得: {r['taxable_income']:.2f} | 应纳税: {r['tax_due']:.2f} ({r['tax_rate_used']})")
print(f"已预缴: {r['prepaid_tax']:.2f} | 结果: {r['result']} {abs(r['balance']):.2f}")
print("专项附加扣除明细:", r["deductions"]["special_breakdown"])
print("政策口径:", ", ".join(r["policy_refs"]))
print(r["disclaimer"])
```

> 专项附加扣除可选值：`children`(子女教育,按子女数) / `continuing_edu`(继续教育) / `housing_loan`(住房贷款利息) / `housing_rent`(住房租金) / `elderly`(赡养老人) / `serious_illness`(大病医疗,年限额8万)

---

#### 1.3 日期计算器

**✅ 开箱即用**

<details>
<summary>📋 展开查看命令</summary>

```python
from datetime import date
try:
    a = date.today()
    b = input("目标日期 YYYY-MM-DD: ").strip() or "2026-10-01"
    y,m,d = map(int, b.split("-"))
    target = date(y,m,d)
    diff = (target - a).days
    print(f"相差: {diff} 天 ({diff//7} 周)")
    if diff < 0:
        print("⚠️ 目标日期已经过去了")
except ValueError:
    print("❌ 日期格式错误。正确格式：年-月-日，例如：2026-10-01")
```

</details>

---

#### 1.4 单位换算器

**✅ 开箱即用**

<details>
<summary>📋 展开查看命令</summary>

```python
c = {
    # 长度
    "km_mi":  (lambda v: v*0.621371,  "公里", "英里"),
    "mi_km":  (lambda v: v/0.621371,  "英里", "公里"),
    "m_ft":   (lambda v: v*3.28084,   "米",   "英尺"),
    "ft_m":   (lambda v: v/3.28084,   "英尺", "米"),
    "cm_in":  (lambda v: v/2.54,      "厘米", "英寸"),
    "in_cm":  (lambda v: v*2.54,      "英寸", "厘米"),
    # 重量
    "kg_lb":  (lambda v: v*2.20462,   "公斤", "磅"),
    "lb_kg":  (lambda v: v/2.20462,   "磅",   "公斤"),
    "g_oz":   (lambda v: v/28.3495,   "克",   "盎司"),
    "oz_g":   (lambda v: v*28.3495,   "盎司", "克"),
    # 温度
    "c_f":    (lambda v: v*9/5+32,    "°C",   "°F"),
    "f_c":    (lambda v: (v-32)*5/9,  "°F",   "°C"),
    "c_k":    (lambda v: v+273.15,    "°C",   "K"),
    "k_c":    (lambda v: v-273.15,    "K",    "°C"),
    # 面积
    "sqm_sqft": (lambda v: v*10.7639, "平方米", "平方英尺"),
    "mu_sqm":   (lambda v: v*666.667, "亩",     "平方米"),
    "ha_mu":    (lambda v: v*15,       "公顷",   "亩"),
    # 速度
    "kmh_mph":  (lambda v: v*0.621371, "km/h",  "mph"),
    "ms_kmh":   (lambda v: v*3.6,      "m/s",   "km/h"),
    "knot_kmh": (lambda v: v*1.852,    "节",    "km/h"),
    # 数据存储
    "mb_gb":  (lambda v: v/1024,       "MB",   "GB"),
    "gb_mb":  (lambda v: v*1024,       "GB",   "MB"),
    "gb_tb":  (lambda v: v/1024,       "GB",   "TB"),
    "byte_mb":(lambda v: v/1048576,    "字节", "MB"),
    # 压力
    "bar_psi":(lambda v: v*14.5038,    "bar",  "psi"),
    "atm_kpa":(lambda v: v*101.325,    "atm",  "kPa"),
    # 能量
    "kcal_kj":(lambda v: v*4.184,      "千卡", "千焦"),
    "kwh_kj": (lambda v: v*3600,       "度电", "千焦"),
}
try:
    m = input("类型(如km_mi/mb_gb/mu_sqm):").strip() or "km_mi"
    v = float(input("数值: ") or 100)
    if m not in c:
        print(f"❌ 不支持的换算：'{m}'")
        print(f"支持的类型：{', '.join(c.keys())}")
    else:
        r, uf, ut = c[m]
        print(f"✅ {v} {uf} = {r(v):.4f} {ut}")
except ValueError:
    print("❌ 请输入纯数字，例如：100")
```

</details>

---

#### 1.5 汇率查询 ⭐ v4.0.0 时效治理

**✅ 开箱即用**（零依赖：内置常见汇率缓存 + 联网实时查询可选）

> v4.0 时效治理：缓存条目带抓取时间戳，超 72 小时标注陈旧 + 警示横幅。在线刷新失败保留旧值 + 陈旧标注，绝不静默用旧值冒充新值。

<details>
<summary>📋 汇率查询（时效感知版）</summary>

```python
import urllib.request, json, os, time
from datetime import datetime, timedelta

CACHE = {
    "USD": 1.0, "CNY": 7.24, "EUR": 0.92, "GBP": 0.79, "JPY": 157.35, "KRW": 1385.0,
    "HKD": 7.81, "TWD": 32.37, "SGD": 1.34, "AUD": 1.53, "CAD": 1.37, "CHF": 0.89,
    "INR": 83.45, "RUB": 91.5, "THB": 36.2, "VND": 25100, "MYR": 4.72, "PHP": 58.6,
    "IDR": 16250, "BRL": 5.43, "MXN": 17.15, "ZAR": 18.75, "AED": 3.67, "SAR": 3.75,
    "NZD": 1.65, "SEK": 10.6, "NOK": 10.9, "DKK": 6.88, "PLN": 4.05, "TRY": 32.8,
    "UAH": 40.5, "EGP": 48.5
}

CACHE_FILE = os.path.join(os.path.expanduser("~"), ".workbuddy", "dgngjx_exchange_cache.json")
TTL_HOURS = 72

def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}

def save_cache(cache):
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def is_stale(timestamp_str):
    try:
        ts = datetime.fromisoformat(timestamp_str)
        return datetime.now() - ts > timedelta(hours=TTL_HOURS)
    except (ValueError, TypeError):
        return True

def get_cached_rate(cur):
    cache = load_cache()
    entry = cache.get(cur)
    if entry:
        rate = entry.get("rate")
        ts = entry.get("timestamp")
        if rate and ts:
            stale = is_stale(ts)
            return rate, ts, stale
    return None, None, False

def fetch_live_rate(fr, to):
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{fr}"
        req = urllib.request.Request(url, headers={"User-Agent": "dgngjx/4.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=6).read())
        if "rates" in data and to in data["rates"]:
            rate = data["rates"][to]
            cache = load_cache()
            cache[to] = {"rate": rate, "timestamp": datetime.now().isoformat(), "base": fr}
            cache[fr] = {"rate": 1.0, "timestamp": datetime.now().isoformat(), "base": fr}
            save_cache(cache)
            return rate, True
    except Exception:
        pass
    return None, False

def convert_currency(amt, fr, to):
    fr = fr.upper()
    to = to.upper()
    rate, live = fetch_live_rate(fr, to)
    if live:
        return rate, "实时汇率", False, None
    if fr == to:
        return 1.0, "同币种", False, None
    fr_rate, fr_ts, fr_stale = get_cached_rate(fr)
    to_rate, to_ts, to_stale = get_cached_rate(to)
    if fr_rate and to_rate:
        cross_rate = to_rate / fr_rate
        stale = fr_stale or to_stale
        older_ts = min(fr_ts, to_ts) if fr_ts and to_ts else (fr_ts or to_ts)
        days_old = (datetime.now() - datetime.fromisoformat(older_ts)).days if older_ts else "?"
        tag = f"缓存汇率({days_old}天前)"
        return cross_rate, tag, stale, older_ts
    if fr in CACHE and to in CACHE:
        cross_rate = CACHE[to] / CACHE[fr]
        return cross_rate, "静态缓存(离线)", True, None
    return None, None, False, None

s = input("输入(如 100 USD CNY，或回车查汇率表):").strip()
if not s:
    print("=== 常见货币汇率 (1 USD 基准) ===")
    cache = load_cache()
    for cur, rate in sorted(CACHE.items()):
        cached_rate, ts, stale = get_cached_rate(cur)
        if cached_rate and not stale:
            print(f"  1 USD = {cached_rate:>10.2f} {cur}  (实时)")
        elif cached_rate:
            days = (datetime.now() - datetime.fromisoformat(ts)).days
            print(f"  1 USD = {cached_rate:>10.2f} {cur}  ({days}天前)")
        else:
            print(f"  1 USD = {rate:>10.2f} {cur}  (静态)")
else:
    parts = s.split()
    try:
        amt = float(parts[0])
        fr = (parts[1] if len(parts) > 1 else "USD").upper()
        to = (parts[2] if len(parts) > 2 else "CNY").upper()
        rate, tag, stale, ts = convert_currency(amt, fr, to)
        if rate is None:
            print(f"❌ 不支持 {fr}→{to}。可用：{', '.join(sorted(CACHE.keys()))}")
        else:
            result = amt * rate
            print(f"✅ {amt:.2f} {fr} = {result:.2f} {to}  ({tag})")
            if stale:
                print(f"   ⚠️ 数据更新于 {ts[:10] if ts else 'N/A'}，可能已过期")
                print(f"   💡 联网后可获取实时汇率")
    except (ValueError, IndexError):
        print("❌ 格式：100 USD CNY（金额 源货币 目标货币）")
```

</details>
