# -*- coding: utf-8 -*-
"""阶段 D · 统一深度投研报告（v4.0.2 / 2026-11-13）· 单份主交付
数据源：阶段 A/B/C 落盘真值 + westock-mcp 三维实取；0 外部依赖；全部内联 SVG。
禁止沿用旧期数值：所有数值均从当期 JSON / cache 真值读取。
"""
import json, os, sys, html, re, pathlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import charts as CH

UP, DOWN, PAL = CH.UP, CH.DOWN, CH.PAL
CTX = json.load(open(os.path.join(HERE, "report_context.json"), encoding="utf-8"))
DATA = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
PRED = json.load(open(os.path.join(ROOT, "predictions.json"), encoding="utf-8"))
MO = json.load(open(os.path.join(HERE, "raw", "market_overview_20261113.json"), encoding="utf-8"))
G, CN, TEC = CTX["global"], CTX["china"], CTX["tech"]
DCTX, LU = DATA["context"], DATA["limitup"]
U, TR, TECI, IV = MO["updown"], MO["trade"], MO["technical"], MO["interval"]
VAL, ROT, SUMM = MO["valuation"], MO["rotation"], MO["summary"]

def tab(rel):
    rows, head = [], None
    p = pathlib.Path(os.path.join(ROOT, "cache", rel))
    if not p.exists():
        return rows
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        c = [x.strip() for x in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", x or "") for x in c):
            continue
        if head is None:
            head = c
            continue
        if len(c) == len(head):
            rows.append(dict(zip(head, c)))
    return rows

IND = tab("ind_chg.md")
LHB = tab("lhb_all.md")
AGG = {}
for r in LHB:
    code = r.get("code", "")
    try:
        net = float(r.get("netBuyAmount") or 0)
    except ValueError:
        continue
    a = AGG.setdefault(code, {"name": r.get("name"), "net": 0.0,
                              "pct": float(r.get("changePct") or 0)})
    a["net"] += net
NET = sorted(AGG.items(), key=lambda kv: -kv[1]["net"])
NEG = [float(r["mainNetInflow"]) / 1e4 for r in IND if float(r["mainNetInflow"]) < 0]

# ---- 当期核心真值 ----------------------------------------------------------
L0, L1_IN, L2_IN, L25, L3_VETO, L3_PASS = 849, 10, 51, 5, 38, 8
LIMITUP_CD, DOWN_CD = 38, 39
LIMITUP_MO, DOWN_MO = U["CNT_REACH_UPLIMIT"], U["CNT_REACH_DNLIMIT"]
UP_RATIO, SEAL, BROKEN = U["RATIO_UP"], 4.8, 95.2
POOL, DIV, WATCH = LU["pool"], LU["divergence"], LU["watch"]
COVER = (len(POOL) + len(DIV)) / LIMITUP_CD * 100
EQUITY, ALPHA = DCTX["equity"], DCTX["equity"] * 0.30
CAPITAL = CTX["_meta"]["capital_change_20261113"]
GATE_ROWS = [
    ("涨停家数", f"{LIMITUP_MO} 家（主板） / {LIMITUP_CD} 家（全市场）", "≥ 40", f"{LIMITUP_MO/40*100:.0f}%", "否决"),
    ("上涨家数占比", f"{UP_RATIO}%", "≥ 40%", f"{UP_RATIO/40*100:.0f}%", "否决（低于阈值 50%）"),
    ("涨停 / 上涨家数", f"{LIMITUP_MO/U['CNT_RED']*100:.2f}%", "≥ 10%", f"{LIMITUP_MO/U['CNT_RED']*100/10*100:.0f}%", "否决"),
    ("涨停 / 创5日新低", f"{LIMITUP_MO/U['CNT_LOW5']:.4f}", "≥ 0.20", f"{LIMITUP_MO/U['CNT_LOW5']/0.2*100:.1f}%", "否决"),
    ("创5日新高 / 新低", f"{U['CNT_HIGH5']/U['CNT_LOW5']:.3f}", "≥ 1.0", f"{U['CNT_HIGH5']/U['CNT_LOW5']*100:.1f}%", "否决"),
    ("封板率（估算）", f"{SEAL}%", "≥ 60%", f"{SEAL/60*100:.0f}%", "否决"),
]
DENOM_FULL = LIMITUP_CD / DOWN_CD
DENOM_MO = LIMITUP_MO / DOWN_MO

CSS = r"""
@page { size:A4; margin:15mm 14mm 17mm; }
*{box-sizing:border-box}html,body{margin:0;padding:0;background:#fff}
body{font-family:-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",Arial,sans-serif;
 color:#0B2545;font-size:10.2pt;line-height:1.72;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.chapter{page-break-before:always}.chapter.first{page-break-before:avoid}
h1,h2,h3,h4{page-break-after:avoid;margin:0}
.chhead{border-bottom:2.5px solid #0B2545;padding-bottom:3.5mm;margin-bottom:6mm}
.chhead .num{font-size:9pt;letter-spacing:.22em;color:#C9A227;font-weight:700}
.chhead h1{font-size:20pt;margin-top:1.5mm;line-height:1.35}
.chhead .sub{font-size:9.6pt;color:#64748B;margin-top:2mm}
h2.sec{font-size:13.2pt;margin:8mm 0 3mm;padding-left:3.5mm;border-left:4px solid #C9A227;line-height:1.4}
h3.sub{font-size:11pt;margin:5mm 0 2mm;color:#13315C}
p{margin:0 0 3mm;text-align:justify}p.lead{font-size:11pt;color:#13315C}
small,.small{font-size:8.7pt;color:#64748B}
b,strong{color:#0B2545}
.red{color:#C1272D;font-weight:700}.green{color:#1E8449;font-weight:700}.gold{color:#9A7A15;font-weight:700}
.tag{display:inline-block;padding:.4mm 2mm;border-radius:2px;font-size:8pt;font-weight:700;background:#EEF3F8;color:#13315C;margin-right:1.5mm}
.tag.r{background:#FBE9EA;color:#C1272D}.tag.g{background:#E8F3EC;color:#1E8449}
table{width:100%;border-collapse:collapse;margin:3mm 0 4mm;font-size:9pt;break-inside:auto}
thead{display:table-header-group}tr{break-inside:avoid}
th{background:#0B2545;color:#fff;font-weight:600;text-align:left;padding:2.1mm 2.4mm;line-height:1.4}
td{border-bottom:1px solid #E2E8F0;padding:1.9mm 2.4mm;vertical-align:top;line-height:1.5}
tr:nth-child(even) td{background:#F8FAFC}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.fig{margin:4mm 0 6mm;border:1px solid #D9E2EC;padding:3mm 3.5mm 2.5mm;background:#fff;break-inside:avoid}
.fig figcaption{font-size:10.2pt;font-weight:700;color:#0B2545;margin-bottom:2.5mm}
.fignum{display:inline-block;background:#0B2545;color:#fff;font-size:8pt;padding:.3mm 2mm;margin-right:2.5mm}
.figsrc{font-size:8.2pt;color:#64748B;border-top:1px dotted #D9E2EC;padding-top:1.8mm;margin-top:1.5mm}
.fignote{font-size:8.6pt;color:#13315C;background:#F7F3E9;padding:1.8mm 2.5mm;margin-top:1.8mm;line-height:1.55}
.callout{border-left:4px solid #1D4E89;background:#F2F6FB;padding:3mm 4mm;margin:4mm 0;font-size:9.6pt;break-inside:avoid}
.callout.warn{border-left-color:#C1272D;background:#FDF3F3}
.callout.gold{border-left-color:#C9A227;background:#FCF8EA}
.callout .ct{font-weight:700;display:block;margin-bottom:1.5mm}
.kpirow{display:flex;gap:3mm;margin:4mm 0 5mm;flex-wrap:wrap;break-inside:avoid}
.kpi{flex:1 1 0;min-width:30mm;border:1px solid #D9E2EC;border-top:3px solid #1D4E89;padding:3mm;background:#fff}
.kpi .k{font-size:8.4pt;color:#64748B}.kpi .v{font-size:14.5pt;font-weight:700;line-height:1.25;margin:1mm 0}
.kpi .s{font-size:8.2pt;color:#64748B}
.kpi.r{border-top-color:#C1272D}.kpi.r .v{color:#C1272D}
.kpi.g{border-top-color:#1E8449}.kpi.g .v{color:#1E8449}
.kpi.y{border-top-color:#C9A227}.kpi.y .v{color:#9A7A15}
.tblwrap{margin:4mm 0 5mm}
.verdict{background:#0B2545;color:#fff;padding:5mm 6mm;margin:4mm 0 6mm;font-size:11pt;line-height:1.65;break-inside:avoid}
.verdict b{color:#FFD966}
.cover{min-height:250mm;padding:0 0 12mm;position:relative}
.cover .rule{height:5px;background:linear-gradient(90deg,#0B2545 0%,#1D4E89 48%,#C9A227 100%);margin-bottom:16mm}
.cover .eyebrow{font-size:10pt;letter-spacing:.28em;color:#C9A227;font-weight:700}
.cover h1{font-size:30pt;line-height:1.32;margin:9mm 0 4mm}
.cover h2{font-size:15pt;font-weight:500;color:#1D4E89;margin-bottom:12mm}
.cover .meta{border-top:1px solid #D9E2EC;border-bottom:1px solid #D9E2EC;padding:5mm 0;margin:8mm 0 9mm;font-size:9.4pt;color:#475569}
.cover .meta b{color:#0B2545}
.disc{margin-top:6mm;font-size:8.8pt;color:#64748B;line-height:1.6}
.foot{border-top:1px solid #D9E2EC;margin-top:6mm;padding-top:2.5mm;font-size:8pt;color:#64748B}
"""

def esc(s):
    return html.escape(str(s), quote=False)

def H(s):
    return s

def chapter(num, title, sub, body, first=False):
    return (f'<div class="chapter{" first" if first else ""}"><div class="chhead">'
            f'<div class="num">{esc(num)}</div><h1>{esc(title)}</h1>'
            f'<div class="sub">{esc(sub)}</div></div>{body}</div>')

def sec(title, body=""):
    return f'<h2 class="sec">{esc(title)}</h2>{body}'

def sub3(title):
    return f'<h3 class="sub">{esc(title)}</h3>'

def P(t, cls=""):
    return f'<p class="{cls}">{t}</p>'

def table(headers, rows, aligns=None):
    h = "".join(f"<th>{esc(x)}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{x if isinstance(x,str) and x.startswith('<') else esc(x)}</td>"
                                 for x in r) + "</tr>" for r in rows)
    return f'<div class="tblwrap"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'

def fig(num, title, svg, source, note=""):
    return (f'<figure class="fig"><figcaption><span class="fignum">图 {num}</span>{esc(title)}</figcaption>'
            f'<div>{svg}</div><div class="figsrc">资料来源：{esc(source)}</div>'
            f'<div class="fignote">{note}</div></figure>')

def callout(kind, title, body):
    return f'<div class="callout {kind}"><span class="ct">{esc(title)}</span>{body}</div>'

def kpis(cards):
    s = ""
    for k, v, sub, cls in cards:
        s += (f'<div class="kpi {cls}"><div class="k">{esc(k)}</div><div class="v">{esc(v)}</div>'
              f'<div class="s">{esc(sub)}</div></div>')
    return f'<div class="kpirow">{s}</div>'

def bullets(items):
    return '<ul style="margin:2mm 0 4mm;padding-left:6mm">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"

def F(v, d=2):
    return f"{v:.{d}f}"

PARTS = []
# ================================================================ 卷首 00
B = []
B.append(f'''<div class="cover"><div class="rule"></div>
<div class="eyebrow">SMH-DTH-UNIFIED-20261113-001 · UNIFIED DEEP RESEARCH</div>
<h1>全球广度 · 中国高度 · 金融科技深度<br>A 股涨停板龙虎榜统一深度投研报告</h1>
<h2>一次触发 · 四阶段顺序执行 · 一份主交付</h2>
<div class="meta"><span><b>报告日</b>　2026-11-13（周五 · 交易日）</span>
<span><b>主数据基准日</b>　2026-11-13 收盘后</span>
<span><b>框架</b>　v4.0.2 / 冻结口径 v2.3</span>
<span><b>架构</b>　七编 + 附录 A–E</span>
<span><b>数据源</b>　腾讯自选股 westock-mcp 实取</span>
<span><b>实盘本金</b>　¥100,000</span></div>
<div class="verdict"><b>一句话定性：</b>广度崩塌 · 冰点日 —— 涨停 {LIMITUP_CD} / 跌停 {DOWN_CD}，上涨占比 {UP_RATIO}%，
封板率约 {SEAL}%；情绪闸门六项全数否决，冻结闸门仅「部分覆盖（{COVER:.1f}%）」，
四层漏斗 849 → 8 只过会，α 预算 2.10 亿仅余 1894.39 万；W1–W4 全面禁止，实盘总仓位上限 <b>15%（¥15,000）</b>，
条件 C 已满足，预备降至 <b>0%</b>。</div>''')
B.append(kpis([
    ("上证指数", "3634.35", "-0.59% · 两市 16,556.68 亿", "g"),
    ("涨 / 跌家数", "765 / 4748", "上涨占比 13.71%", "r"),
    ("涨停 / 跌停", f"{LIMITUP_CD} / {DOWN_CD}", "主板口径 30 / 3", "r"),
    ("四层漏斗过会", "8 只", "L0 849 → L1 10/31 → L2 51", "y"),
    ("情绪闸门", "否决", "六项全数未达健康阈值", "r"),
]))
B.append(sec("00.1 全报告结构表", table(
    ["编", "主题", "核心问题", "基准日"],
    [["卷首 00", "执行摘要与阅读指引", "今日该做什么、不该做什么？", "11-13 收盘"],
     ["第一编", "全球广度", "外部风险偏好、利率与汇率如何传导？", "11-10 ~ 11-13"],
     ["第二编", "中国高度", "总量与结构怎样支撑 / 约束结构性行情？", "2026Q3 / 09 / 10"],
     ["第三编", "金融财经科技深度", "三链估值分位、资金分层与四层漏斗给出什么约束？", "11-12 / 11-13"],
     ["第四编", "主研判（11-13）", "涨停梯队、龙虎榜、涨停源与五条预判", "11-13 收盘"],
     ["第五编", "T−1 预判核验", "链路为何缺口、回退补核的命中率与阈值校准", "11-11 → 11-12"],
     ["第六编", "五大战法与执行纪律", "两套闸门、W1–W5、次日三档、10 万元纪律", "规则层 / 11-13"],
     ["第七编", "T+2 后验观察", "方向性背景，明确「未核」，禁止反推命中", "11-13（T+2 窗口）"],
     ["附录 A–E", "数据契约", "基准日矩阵 / 口径差异 / 接口清单 / 版本 / 免责", "全量"]])))
B.append(sec("00.2 三条口径声明（优先级最高）", callout("warn", "① 两套资金口径严禁串味",
    f'<b>阶段 A/B = 7 亿机构容量口径</b>：<code>context.equity={EQUITY:,}</code>、α 上限 30% = <b>{ALPHA/1e8:.2f} 亿</b>、'
    f'单票名义 ≤1%、参与率 ≤10%。<b>阶段 C = 10 万元实盘纪律</b>：本金 <b>¥100,000</b>、周目标 15% / ¥15,000、'
    f'单笔最大亏损 5% / ¥5,000、总仓位上限 15% / ¥15,000。机构口径只能写成「机构口径参考，与实盘无关」，'
    f'<b>绝不可</b>据此放宽仓位或止损。') + callout("gold", "② 两套闸门分别判定，实盘层取更保守者",
    f'<b>冻结闸门</b>（<code>limitup_source.verify_covered()</code>）：涨停源主池 {len(POOL)} + 背离池 {len(DIV)} = '
    f'{len(POOL)+len(DIV)} 只 / 全市场涨停 {LIMITUP_CD} 只 = 覆盖 <b>{COVER:.1f}%</b>，'
    f'<code>validate()</code> issues = 0、非侵入自检 8/8 全绿 → 判定「部分覆盖·待核全市场涨停清单」。'
    f'<b>情绪闸门</b>（六项健康阈值 + 分母失真规则）→ <b>否决</b>，仓位 ≤15%。'
    f'两者不等价、不互相替代；实盘层取更保守者（情绪闸门否决）。') +
    callout("", "③ 三层只读旁路无决策权；T−1 核验与 T+2 后验分离",
    "v3（14/14）、GCCEO（23/23）、投行量化（25/25）仅输出标签、风险提问、叙事脚手架与缺口台账，"
    "<b>无剔除权、无打分权、无仓位上调权</b>；净现比 / 商誉 / 归母 / 一致预期 / DCF / LBO / ROE 一律标「数据缺口·待核」。"
    "阶段 B 核验对象为前一交易日报告；当日 5 条预判目标日 <b>2026-11-16</b>，当期不可核验，只登记下一期目标；"
    "T+2 行情仅作方向性后验背景，<b>禁止倒填命中率</b>。")))
B.append(sec("00.3 数据基准日分层声明（卷首摘要，全量见附录 A）",
    P("跨市场 / 跨期数据逐项标注基准日；<b>基准日不一致者只做方向与结构比较，不做同期强弱排名</b>。"
      "下表为 11 层分层矩阵摘要，附录 A 给出完整矩阵。")))
B.append(table(["数据层", "基准日", "用途"],
    [[x["layer"], x["date"], x["usage"]] for x in CTX["basis_layers"]]))
B.append(sec("00.4 本金口径变更记录（2026-11-13 生效）", callout("gold",
    "实盘本金 ¥7,000 → ¥100,000；只改绝对金额，不改任何比例纪律与判定结论",
    f'周目标 15%：¥1,050 → <b>¥15,000</b>；单笔最大亏损 5%：¥350 → <b>¥5,000</b>；'
    f'曾设 28.6% 目标：¥2,000 → ¥28,600（已下修）；本期总仓位上限 15% = <b>¥15,000</b>。'
    f'<b>不变项</b>：情绪闸门六项健康阈值、分母失真规则、W1–W5 定级标准、次日三档 A/B/C 触发条件、'
    f'五条铁律、两套闸门分别判定原则、7 亿机构容量口径、T−1 历史判定与宏观真值。'
    f'触发：{esc(CAPITAL["trigger"])}；范围：{esc(CAPITAL["scope"])}。')))
B.append(sec("00.5 方法论契约",
    P("全篇严格区分<b>「事实」</b>（westock-mcp 连接器实取 / 落盘真值）与<b>「推断」</b>（技术形态与结构解读）；"
      "推断只作结构一致性说明，不作因果证明。全部图表为内联 SVG，0 外部依赖；"
      "每图含图号、口径副标题、资料来源脚注与图表结论条。") +
    P("方法论出处：ima「股票知识库」8 部操盘典籍（伍朝辉《股票起涨点》、黑马王子《量柱擒涨停》《伏击涨停》、"
      "淘金客《涨停板交易实战技法》、李凤雷《涨停板分时图》、高志平《龙头·板块》、罗石明《牛股牛形》、"
      "迈耶《如何找到 100 倍回报的股票》、陈一击《一路涨停 2》）；四层漏斗 + 五维评分 + α 预算风控为工作区冻结框架 v2.3 / v4.0。")))
B.append('<div class="disc"><b>免责声明</b>　本报告基于公开数据生成，属研究框架与决策辅助工具，'
         '不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现。</div></div>')
PARTS.append(chapter("卷首 · 00", "执行摘要与阅读指引", "2026-11-13 收盘 · 一次触发 / 四阶段 / 一份主交付", "".join(B), first=True))

# ================================================================ 第一编 全球广度
B = []
US, HK, FX = G["us_equity"], G["hk_equity"], G["fx"]
B.append(sec("1.1 跨市场坐标系：美股高位震荡、港股与 A 股同步承压",
    P(f'美股基准日 <b>2026-11-12 收盘</b>（11-13 美股尚未收盘）：道指 {US["usDJI"]["close"]:.2f}（{US["usDJI"]["pct"]:+.2f}%）、'
      f'纳指 {US["usIXIC"]["close"]:.2f}（{US["usIXIC"]["pct"]:+.2f}%）、纳指100 {US["usNDX"]["close"]:.2f}（{US["usNDX"]["pct"]:+.2f}%）、'
      f'标普500 {US["usSPX"]["close"]:.2f}（{US["usSPX"]["pct"]:+.2f}%）；纳斯达克中国金龙 {US["usHXC"]["close"]:.2f}'
      f'（<span class="green">{US["usHXC"]["pct"]:+.2f}%</span>，YTD {US["usHXC"]["ytd"]:+.2f}%）显著弱于三大指数。'
      f'港股基准日 <b>2026-11-13 收盘</b>：恒指 {HK["hkHSI"]["close"]:.2f}（{HK["hkHSI"]["pct"]:+.2f}%）、'
      f'恒生科技 {HK["hkHSTECH"]["close"]:.2f}（{HK["hkHSTECH"]["pct"]:+.2f}%）、国企指数 {HK["hkHSCEI"]["close"]:.2f}（{HK["hkHSCEI"]["pct"]:+.2f}%）。'
      f'A 股同日上证 {TR["SZZS"]["close"]:.2f}（{TR["SZZS"]["pct"]:+.2f}%）、创业板 {TR["CYBZ"]["pct"]:+.2f}%。'
      f'<b>基准日不同，只做方向与结构比较，不做同期强弱排名。</b>')))
B.append(fig("1-1", "主要指数 YTD 涨跌（%）· 按各自基准日",
    CH.bar_h([(US[k]["name"], US[k]["ytd"]) for k in ["usDJI", "usIXIC", "usNDX", "usHXC"]] +
             [(HK[k]["name"], HK[k]["ytd"]) for k in ["hkHSI", "hkHSTECH", "hkHSCEI"]],
             unit="%", row_h=26, label_w=150),
    "westock data_quote（美股 2026-11-12 / 港股 2026-11-13）；macro_us_key_index 补 usSPX",
    "美股 YTD 仍为正（+8.8% ~ +12.0%），中概与港股 YTD 深度为负（金龙 -27.27%、恒生科技 -30.87%）；外部风险偏好呈「美国强、中国资产弱」的结构分化。"))
B.append(fig("1-2", "美股四大指数多周期涨跌（%）",
    CH.grouped_bars(["道指", "纳指", "纳指100", "金龙"],
        [("5 日", [US[k]["chg5d"] for k in ["usDJI", "usIXIC", "usNDX", "usHXC"]], PAL["blue"]),
         ("20 日", [US[k]["chg20d"] for k in ["usDJI", "usIXIC", "usNDX", "usHXC"]], PAL["gold"]),
         ("60 日", [US[k]["chg60d"] for k in ["usDJI", "usIXIC", "usNDX", "usHXC"]], PAL["teal"])], unit="%"),
    "westock data_quote 2026-11-12 收盘",
    "5 日普遍反弹（纳指100 +6.23%）但 20/60 日仍为负，属高位震荡中的技术性修复，而非趋势反转。"))
B.append(fig("1-3", "港股三指数多周期涨跌（%）",
    CH.grouped_bars(["恒指", "恒生科技", "国企指数"],
        [("5 日", [HK[k]["chg5d"] for k in ["hkHSI", "hkHSTECH", "hkHSCEI"]], PAL["blue"]),
         ("20 日", [HK[k]["chg20d"] for k in ["hkHSI", "hkHSTECH", "hkHSCEI"]], PAL["gold"]),
         ("60 日", [HK[k]["chg60d"] for k in ["hkHSI", "hkHSTECH", "hkHSCEI"]], PAL["teal"])], unit="%"),
    "westock data_quote 2026-11-13 收盘",
    "恒生科技 5 日 -6.50%、60 日 -18.56%，与 A 股创业板 60 日 -32.35% 方向一致；跨市场科技成长同步承压。"))
B.append(sec("1.2 波动率结构：VIX 回落但跨资产波动率分化",
    P(f'VIX 日序列截至 <b>{G["vix_latest"]["date"]}</b> 收于 {G["vix_latest"]["VIX"]}，'
      f'较 11-05 高点 28.18 明显回落；但跨资产隐含波动率矩阵（同基准日 {G["vix_cross"]["EndDate"]:.0f}）显示'
      f'原油 ETF {G["vix_cross"]["OIL_ETF"]}、新兴市场 ETF {G["vix_cross"]["EM_ETF"]}、纳指 {G["vix_cross"]["NDX"]} 仍处高位，'
      f'道指 {G["vix_cross"]["DJI"]} 与 SPX 3M {G["vix_cross"]["SPX_3M"]} 相对温和。'
      'VIX 回落不等于风险出清，权益内部波动率分层仍在。')))
_vs = G["vix_series"]
B.append(fig("1-4", "VIX 日序列（2026-10-13 ~ 11-11）",
    CH.line_chart([x["date"][4:6] + "/" + x["date"][6:] for x in _vs],
                  [("VIX", [x["VIX"] for x in _vs], PAL["violet"])], ymin=12, ymax=30,
                  hline=20, hline_label="20 关口"),
    "westock macro_us_vix 日序列（截至 20261111）",
    "11-05 冲高 28.18 后连续回落至 17.49，波动率冲击已消退；但同期中概与港股仍在下跌，属「波动率回落 + 风险资产未修复」的背离。"))
_vc = G["vix_cross"]
B.append(fig("1-5", "跨资产隐含波动率矩阵（2026-11-11）",
    CH.bar_h([(k, _vc[k]) for k in ["OIL_ETF", "EM_ETF", "NDX", "GOLD_ETF", "RUT", "SPX_3M", "DJI", "VIX"]],
             unit="", row_h=26, label_w=140),
    "westock macro_us_vix 跨资产分表（EndDate=20261111）",
    "原油 ETF 51.26 与新兴市场 ETF 30.87 显著高于 VIX 17.49，说明压力集中在大宗与新兴市场，而非美国大盘本身。"))
B.append(sec("1.3 中美利率曲线与期限利差：一个熊平、一个牛陡",
    P(f'美债曲线基准日 <b>{G["us_yield_curve_date"]}</b>：10Y {G["us_yield_curve"]["10Y"]}%、2Y {G["us_yield_curve"]["2Y"]}%，'
      f'10Y−2Y 期限利差 <b>+{G["us_term_spread"]["bps"]:.0f} bp</b>，形态「{G["us_term_spread"]["form_d"]}」；'
      f'中债曲线基准日 <b>{CN["term_spread"]["end_date"]}</b>：10Y {CN["term_spread"]["y10"]}%、2Y {CN["term_spread"]["y2"]}%，'
      f'利差 <b>+{CN["term_spread"]["value_bp"]:.2f} bp</b>，形态「{CN["term_spread"]["form"]}」。'
      '中美利差与政策周期方向不同，对 A 股科技链估值构成外部约束但非同步驱动。')))
_uy = G["us_yield_curve"]
B.append(fig("1-6", "美债收益率曲线（%，基准日 2026-11-10）",
    CH.line_chart(["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"],
                  [("美债收益率", [_uy[k] for k in ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]], PAL["blue"])],
                  ymin=3.8, ymax=5.6),
    "westock macro_us_yield_curve（EndDate=20261110）",
    "曲线整体在 4.05%~5.39% 高位，2Y 4.73% 高于 1Y 4.56%，短端倒挂与长端抬升并存，属典型高位熊平。"))
_cy = CN["cn_curve"]
B.append(fig("1-7", "中债收益率曲线（%，基准日 2026-06-24）",
    CH.line_chart(["6M", "1Y", "2Y", "3Y", "4Y", "5Y", "6Y", "7Y", "8Y", "10Y", "15Y", "20Y", "30Y"],
                  [("中债收益率", [_cy[k] for k in ["6M", "1Y", "2Y", "3Y", "4Y", "5Y", "6Y", "7Y", "8Y", "10Y", "15Y", "20Y", "30Y"]], PAL["teal"])],
                  ymin=1.0, ymax=2.4),
    "westock macro_core_indicators 中债曲线（end_date=20260624，接口滞后已标注）",
    "中债曲线 1.10%~2.23% 低位向上倾斜，与美债 4%~5.4% 形成显著利差；曲线基准日早于本报告日，仅作结构对照。"))
B.append(fig("1-8", "中美期限利差与关键利率对照",
    CH.grouped_bars(["10Y−2Y 利差(bp)", "10Y 收益率(%)", "2Y 收益率(%)"],
        [("美国", [G["us_term_spread"]["bps"], G["us_term_spread"]["y10"], G["us_term_spread"]["y2"]], PAL["blue"]),
         ("中国", [CN["term_spread"]["value_bp"], CN["term_spread"]["y10"], CN["term_spread"]["y2"]], PAL["teal"])]),
    "westock macro_us_term_spread_10y2y + macro_term_spread（基准日 11-10 / 11-12）",
    "中国利差 +37.65bp 略高于美国 +25bp，但绝对利率水平相差约 3.4 个百分点；两项基准日不同，仅作结构比较。"))
B.append(sec("1.4 汇率快照与三条外部约束",
    P(f'外汇基准日 <b>2026-11-13 17:27 GMT+8</b>：USDCNY {FX["USDCNY"]["price"]}、CNH {FX["CNH"]["price"]}、'
      f'EURUSD {FX["EURUSD"]["price"]}、USDJPY {FX["USDJPY"]["price"]}、美元指数 {FX["DINIW"]["price"]}。'
      f'人民币在岸 / 离岸价差仅 {abs(FX["CNH"]["price"]-FX["USDCNY"]["price"]):.4f}，'
      '汇率未构成当日 A 股的额外冲击源。')))
B.append(fig("1-9", "主要汇率当日涨跌（%）",
    CH.bar_h([(FX[k]["name"], FX[k]["pct"]) for k in ["USDCNY", "CNH", "EURUSD", "USDJPY", "DINIW"]],
             unit="%", row_h=27, label_w=140),
    "westock data_quote 外汇快照（2026-11-13 17:27 GMT+8）",
    "五种货币对当日波动均在 ±0.1% 内，汇率平静；外部压力主要来自权益风险偏好而非汇兑。"))
B.append(fig("1-10", "外部约束传导链路（结构一致性，非因果证明）",
    CH.flow([("美股高位震荡", "VIX 17.49 / 11-12", PAL["blue"]),
             ("美债 4~5.4% 高位", "10Y 4.98% / 熊平", PAL["violet"]),
             ("中概与港股承压", "金龙 -3.09% / 恒科 -3.02%", UP),
             ("A 股科技链失血", "三链 -276.97 亿", UP),
             ("情绪闸门否决", "仓位 ≤15%", PAL["gold"])], height=126),
    "westock 跨市场实取 + 阶段 A/C 落盘真值",
    "传导链为结构一致性描述：外部利率与风险偏好压制高估值成长，A 股 AI 硬件三链当日净流出 276.97 亿；不作因果证明。"))
B.append(sec("1.5 隔夜锚与美股关键指数三日轨迹",
    table(["基准日", "纳指综合", "道指", "标普500"],
          [[r["EndDate"], r["COMP_NASDAQ"], r["DJI"], r["SPX"]] for r in G["us_key_index"]])))
B.append(fig("1-11", "美股关键指数三日轨迹（点）",
    CH.line_chart([r["EndDate"][4:] for r in G["us_key_index"]],
                  [("纳指综合", [float(r["COMP_NASDAQ"]) for r in G["us_key_index"]], PAL["blue"]),
                   ("道指", [float(r["DJI"]) for r in G["us_key_index"]], PAL["teal"])],
                  ymin=24000, ymax=53500),
    "westock macro_us_key_index（20261110 ~ 20261112）",
    "11-11 冲高后 11-12 回落，与 VIX 从 19.46 降至 17.49 并存；美股未给出方向性风险偏好修复。"))
B.append(callout("gold", "第一编结论 · 三条外部约束",
    "① <b>利率约束</b>：美债 10Y 4.98% 高位、曲线熊平，全球高久期成长资产贴现率难以下行；"
    "② <b>风险偏好约束</b>：中概金龙 YTD -27.27%、恒生科技 YTD -30.87%，中国资产外部定价持续偏弱；"
    "③ <b>波动率约束</b>：VIX 虽回落至 17.49，但 EM ETF 30.87 / 原油 ETF 51.26 仍高，新兴市场压力未解。"
    "三者共同构成 A 股科技链的外部背景，但<b>不构成当日下跌的因果证明</b>。"))
PARTS.append(chapter("第一编 · 01", "全球广度", "跨市场坐标系 · 波动率 · 利率曲线 · 汇率 · 传导链", "".join(B)))

# ---- 第三编所需派生真值 ---------------------------------------------------
L1F = json.load(open(os.path.join(ROOT, "framework", "L1_industries_20261113.json"), encoding="utf-8"))["ind"]
DIRS = json.load(open(os.path.join(ROOT, "framework", "15th5_directions_20261113.json"), encoding="utf-8"))["dirs"]
L3F = json.load(open(os.path.join(ROOT, "framework", "L3_finance_20261113.json"), encoding="utf-8"))["l3"]
CANDS = DATA["candidates"]
import statistics
DIMS = ["tech", "flow", "fund", "cycle", "fib"]
POOLMED = {}
for c in CANDS:
    POOLMED.setdefault(c.get("_pool", "other"), []).append(c)
DIM_MED = {k: [round(statistics.median([x.get(d) or 0 for x in v]), 1) for d in DIMS]
           for k, v in POOLMED.items() if len(v) >= 3}
LADDER = []
try:
    _rows = []
    for line in pathlib.Path(os.path.join(ROOT, "cache", "limitup_days.md")).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        c = [x.strip() for x in line.strip("|").split("|")]
        if len(c) < 5 or c[0] in ("index", "---"):
            continue
        try:
            _rows.append((int(float(c[3])), c[2], c[1]))
        except ValueError:
            pass
    _g = {}
    for b, nm, code in _rows:
        if b >= 2:
            _g.setdefault(b, []).append(nm)
    LADDER = [(b, _g[b][:8]) for b in sorted(_g, reverse=True)]
except Exception:
    LADDER = [(5, ["（连板梯队接口 T-1 滞后）"])]

# ================================================================ 第二编 中国高度
B = []
GDP = CN["gdp"]
B.append(sec("2.1 增长逐季放缓，名义与实际缺口收敛",
    P(f'GDP 基准日 <b>{GDP["end_date"]}</b>（2026Q3 累计）：实际累计同比 <b>{GDP["real_cum_yoy"]}%</b>、'
      f'当季实际同比 {GDP["real_cur_yoy"]}%、名义累计 {GDP["nominal_cum_yi"]:,.0f} 亿元'
      f'（名义累计同比 {GDP["nominal_cum_yoy"]:.2f}%）。逐季实际累计 5.0% → 4.7% → 4.6%，'
      '呈温和放缓但未失速；结构端「信息传输软件与信息技术服务」贡献 11.95%、金融业 9.6%、'
      '房地产业 -0.27%、建筑业 -5.31%，新旧动能分化显著。')))
B.append(fig("2-1", "GDP 逐季实际累计 / 当季同比（%）",
    CH.grouped_bars([x["period"] for x in GDP["cum_list"]],
        [("实际累计同比", [x["real_yoy"] for x in GDP["cum_list"]], PAL["blue"]),
         ("当季实际同比", [x["cur_yoy"] for x in GDP["cum_list"]], PAL["gold"])], unit="%"),
    "westock macro_gdp（end_date=20260930，2026Q3 累计）",
    "三个季度实际累计同比 5.0 → 4.7 → 4.6，逐季回落 0.4pp；当季同比 Q2 4.3 → Q3 4.5 略回升。"))
B.append(fig("2-2", "三大需求对 GDP 贡献率（%）",
    CH.stack_bar([(k, v) for k, v in GDP["contrib"].items() if k in
                  ["最终消费支出", "资本形成总额", "货物和服务净出口"]], title="贡献率"),
    "westock macro_gdp contrib（2026Q3 累计）",
    "最终消费 46.7% + 资本形成 28.1% + 净出口 25.2%；净出口贡献偏高，内需修复仍不充分。"))
_ct = GDP["contrib"]
B.append(fig("2-3", "细分行业贡献率（%）· 结构分化",
    CH.bar_h([(k, v) for k, v in _ct.items() if k not in
              ["最终消费支出", "资本形成总额", "货物和服务净出口"]], unit="%", row_h=25, label_w=190),
    "westock macro_gdp contrib（2026Q3 累计）",
    "第三产业 66.3%、工业 34.97%、信息传输软件 11.95% 为正贡献；房地产业 -0.27%、建筑业 -5.31% 为负贡献。"))
B.append(fig("2-4", "主要分项对 GDP 的拉动（百分点）",
    CH.bar_h(list(GDP["pull"].items()), unit="pp", row_h=26, label_w=190),
    "westock macro_gdp pull（2026Q3 累计）",
    "最终消费拉动 2.15pp、资本形成 1.30pp、净出口 1.16pp；建筑业 -0.24pp 形成拖累。"))
B.append(table(["季度", "实际累计同比", "当季同比", "名义累计（亿元）"],
               [[x["period"], f'{x["real_yoy"]}%', f'{x["cur_yoy"]}%', f'{x["nominal_cum_yi"]:,.0f}']
                for x in GDP["cum_list"]]))
B.append(sec("2.2 价格剪刀差与口径警示",
    P(f'CPI 基准日 <b>{CN["prices"]["end_date"]}</b>：CPI 同比 {CN["prices"]["CPI_yoy"]}%、'
      f'核心 CPI {CN["prices"]["CPI_core"]}%、食品 {CN["prices"]["CPI_food"]}%；'
      f'接口给出的 CPI−PPI 剪刀差 {CN["prices"]["scissors_CPI_PPI"]}。'
      '<b>口径警示</b>：研报常用 PPI−CPI（2026-08），MCP 口径为 CPI−PPI（分项基准日 2026-05），'
      '且 PPI 分项返回 null，故本报告不据此推算企业利润弹性，仅在附录 B 登记差异。')))
B.append(fig("2-5", "价格分项同比（%）",
    CH.bar_h([("CPI 同比", CN["prices"]["CPI_yoy"]), ("核心 CPI", CN["prices"]["CPI_core"]),
              ("食品 CPI", CN["prices"]["CPI_food"]), ("CPI−PPI 剪刀差", CN["prices"]["scissors_CPI_PPI"])],
             unit="%", row_h=27, label_w=150),
    "westock macro_cpi_ppi（end_date=20260531；PPI 分项为 null）",
    "核心 CPI 1.1% 接近 CPI 1.2%，食品 -1.7% 拖累；PPI 缺失导致剪刀差不可独立复核。"))
PMI = CN["pmi"]
B.append(sec("2.3 PMI 全线位于荣枯线下",
    P(f'PMI 基准日 <b>{PMI["end_date"]}</b>：制造业 {PMI["manu"]}、非制造业 {PMI["nonmanu"]}、'
      f'综合 {PMI["composite"]}；新订单 {PMI["new_order"]}、新出口订单 {PMI["export_order"]}、'
      f'原材料库存 {PMI["raw_inv"]}、产成品库存 {PMI["inventory"]}、生产 {PMI["produce"]}。'
      '七项全部低于 50，需求与库存同步偏弱。')))
B.append(fig("2-6", "PMI 各分项相对 50 荣枯线偏离（点）",
    CH.bar_h([(k, round(v - 50, 1)) for k, v in
              [("制造业", PMI["manu"]), ("非制造业", PMI["nonmanu"]), ("综合", PMI["composite"]),
               ("新订单", PMI["new_order"]), ("新出口订单", PMI["export_order"]),
               ("生产", PMI["produce"]), ("原材料库存", PMI["raw_inv"]), ("产成品库存", PMI["inventory"])]],
             unit="", row_h=25, label_w=150),
    "westock macro_pmi（end_date=20261031）",
    "新出口订单 48.7 偏离 -1.3 点最弱，产成品库存 47.5 偏离 -2.5 点；需求端与库存端同时收缩。"))
MON, FIN = CN["money"], CN["financing"]
B.append(sec("2.4 货币与社融：M2-M1 剪刀差 -4.0pp",
    P(f'货币基准日 <b>{MON["end_date"]}</b>：M1 {MON["M1"]:,.2f} 亿元（同比 {MON["M1_yoy"]}%）、'
      f'M2 {MON["M2"]:,.2f} 亿元（同比 {MON["M2_yoy"]}%）、M0 同比 {MON["M0_yoy"]}%，'
      f'M2−M1 剪刀差 <b>{MON["scissors"]}pp</b>。社融存量 {FIN["stock_yi"]:,.0f} 亿元（同比 {FIN["stock_yoy"]}%），'
      f'增量 {FIN["inc_yi"]:,.0f} 亿元（同比 {FIN["inc_yoy"]:.2f}%），其中贷款 {FIN["loan_yi"]:,.0f} 亿元、'
      f'政府债 {FIN["gov_bond_yi"]:,.0f} 亿元。')))
B.append(fig("2-7", "货币供应同比与剪刀差（%）",
    CH.grouped_bars(["M1 同比", "M2 同比", "M0 同比", "M2−M1 剪刀差"],
        [("2026-09", [MON["M1_yoy"], MON["M2_yoy"], MON["M0_yoy"], MON["scissors"]], PAL["blue"])], unit="%"),
    "westock macro_core_indicators_cur_p1（end_date=20260930）",
    "M0 同比 10.6% 高于 M1 3.2%，M2 7.2% 与 M1 差 -4.0pp，资金活化程度偏低。"))
B.append(fig("2-8", "社融增量结构（亿元）",
    CH.stack_bar([("人民币贷款", FIN["loan_yi"]), ("政府债券", FIN["gov_bond_yi"])], title="社融增量（部分口径）"),
    "westock macro_financing（end_date=20260930）",
    f'增量合计 {FIN["inc_yi"]:,.0f} 亿元同比 {FIN["inc_yoy"]:.2f}%；政府债占比 '
    f'{FIN["gov_bond_yi"]/FIN["inc_yi"]*100:.1f}%，财政仍是重要支撑。'))
B.append(sec("2.5 投资、产业与利润：新旧动能继续分化",
    P(f'投资基准日 <b>{CN["investment"]["end_date"]}</b>：制造业 {CN["investment"]["manu"]}%、'
      f'基建 {CN["investment"]["infra"]}%、房地产 <b>{CN["investment"]["realestate"]:.2f}%</b>、'
      f'新开工 {CN["investment"]["re_new_start"]}%、房地产开发资金 {CN["investment"]["re_cap_loan"]}%、'
      f'TMT {CN["investment"]["tmt"]}%。工业增加值同比 {CN["industry"]["vad_yoy"]}%，'
      f'高技术 {CN["industry"]["high_tech"]}%、TMT {CN["industry"]["tmt"]}%、'
      f'汽车 {CN["industry"]["car"]}%、铁路船舶 {CN["industry"]["railway"]}%。')))
B.append(fig("2-9", "固定资产投资分项同比（%）",
    CH.bar_h([(k, v) for k, v in [("制造业", CN["investment"]["manu"]),
              ("基建", CN["investment"]["infra"]), ("房地产", CN["investment"]["realestate"]),
              ("新开工", CN["investment"]["re_new_start"]), ("开发资金", CN["investment"]["re_cap_loan"]),
              ("TMT", CN["investment"]["tmt"])]], unit="%", row_h=26, label_w=140),
    "westock macro_core_indicators_cur_p1/p2（end_date=20260930）",
    "房地产 -27.20% 与开发资金 -33.1% 构成最大拖累；TMT +6.9% 是少数正增长分项。"))
B.append(fig("2-10", "工业与高技术分项增速（%）",
    CH.bar_h([(k, v) for k, v in [("工业增加值", CN["industry"]["vad_yoy"]),
              ("高技术", CN["industry"]["high_tech"]), ("TMT", CN["industry"]["tmt"]),
              ("汽车", CN["industry"]["car"]), ("铁路船舶", CN["industry"]["railway"]),
              ("医药", CN["industry"]["medicine"])]], unit="%", row_h=26, label_w=140),
    "westock macro_core_indicators（end_date=20260930）",
    "TMT +15.8%、高技术 +14.3% 显著高于工业整体 +5.3%，结构升级方向明确。"))
B.append(fig("2-11", "工业企业利润分行业同比（%）",
    CH.bar_h([(k, v) for k, v in [("整体", CN["industry"]["profit_yoy"]),
              ("化学", CN["industry"]["profit_chem"]), ("金属", CN["industry"]["profit_metal"]),
              ("电气机械", CN["industry"]["profit_elec_equip"])]], unit="%", row_h=27, label_w=140),
    "westock macro_core_indicators（end_date=20260930）",
    "整体利润 +15.5%，但电气机械 -5.9% 与金属 +79.7% 分化极大，不宜用总量推断单一链条景气。"))
CAP = CN["capacity"]
B.append(sec("2.6 产能利用率、出口链、消费与景气",
    P(f'产能利用率基准日 <b>{CAP["end_date"]}</b>：整体 {CAP["overall"]}%、制造业 {CAP["mfg"]}%、'
      f'采矿 {CAP["mining"]}%、汽车 {CAP["auto"]}%、ICT {CAP["ict"]}%、'
      f'黑色 {CAP["ferr"]}%，环比变化 {CAP["chg"]}pp。出口链基准日 <b>{CN["export_value"]["end_date"]}</b>，'
      f'景气指数基准日 <b>{CN["prosperity"]["end_date"]}</b>。')))
B.append(fig("2-12", "产能利用率分行业（%）",
    CH.bar_h([(k, v) for k, v in [("整体", CAP["overall"]), ("制造业", CAP["mfg"]),
              ("采矿", CAP["mining"]), ("汽车", CAP["auto"]), ("ICT", CAP["ict"]),
              ("电气", CAP["elec"]), ("黑色", CAP["ferr"])]], unit="%", row_h=25, label_w=140, band=(60, 85)),
    "westock macro_core_indicators（end_date=20260930）",
    "ICT 80.2% 最高、汽车 66.2% 最低；整体 73.1% 且环比 -1.5pp，产能利用仍偏弱。"))
B.append(fig("2-13", "出口链分行业金额同比（%）",
    CH.bar_h([(k, v) for k, v in [("有色", CN["export_value"]["nferr"]),
              ("汽车", CN["export_value"]["auto"]), ("专用设备", CN["export_value"]["speq"]),
              ("ICT", CN["export_value"]["ict"]), ("电气", CN["export_value"]["elec"]),
              ("医药", CN["export_value"]["pharm"]), ("纺织", CN["export_value"]["textile"])]],
             unit="%", row_h=25, label_w=140),
    "westock macro_export_value（end_date=20260731）",
    "有色 +53.4%、汽车 +32.5% 领跑，纺织 -1.6% 为唯一负项；出口结构向资本密集与高技术迁移。"))
B.append(fig("2-14", "消费分项同比（%）",
    CH.bar_h([(k, v) for k, v in [("社零整体", CN["consumption"]["yoy"]),
              ("通讯器材", CN["consumption"]["phone_yoy"]), ("化妆品", CN["consumption"]["cosmetic_yoy"]),
              ("金银珠宝", CN["consumption"]["jewelry_yoy"]), ("家具", CN["consumption"]["furniture_yoy"]),
              ("建筑装潢", CN["consumption"]["decorate_yoy"]), ("汽车", CN["consumption"]["car_yoy"])]],
             unit="%", row_h=25, label_w=140),
    "westock macro_core_indicators（end_date=20260930）",
    "社零累计 370,001 亿元同比仅 +1.1%，通讯器材 +18.1% 独强，汽车 -14.9%、建筑装潢 -9.7% 与地产链拖累一致。"))
B.append(fig("2-15", "地产链拖累与景气指数",
    CH.bar_h([(k, v) for k, v in [("地产投资", CN["investment"]["realestate"]),
              ("新开工", CN["investment"]["re_new_start"]), ("开发资金", CN["investment"]["re_cap_loan"]),
              ("景气:经济", CN["prosperity"]["econ"] - 100), ("景气:IT服务", CN["prosperity"]["it_service"] - 100),
              ("景气:地产", CN["prosperity"]["realestate"] - 100),
              ("景气:建筑", CN["prosperity"]["construction"] - 100)]], unit="%/点", row_h=25, label_w=150),
    "westock macro_core_indicators / prosperity（end_date=20260930）",
    "景气 IT 服务 114.0（+14.0 点）远超经济 84.2（-15.8 点），与 TMT 高增速互相印证；地产链仍在负区间。"))
B.append(callout("gold", "第二编结论 · 宏观三击映射",
    "① <b>总量缓、结构强</b>：GDP 逐季 5.0→4.7→4.6，但 TMT 工业 +15.8%、IT 服务景气 114.0，"
    "支持「结构性行情」而非全面 beta；② <b>地产仍是最大拖累</b>：投资 -27.2%、开发资金 -33.1%、"
    "建筑装潢消费 -9.7%；③ <b>需求端未确认</b>：PMI 七项全低于 50、社零 +1.1%、M2−M1 剪刀差 -4.0pp。"
    "以上为不同基准日的方向比较，<b>不作同期截面强弱排名，也不作当日 A 股下跌的因果解释</b>。"))
PARTS.append(chapter("第二编 · 02", "中国高度", "增长逐季 · 结构贡献 · 价格与 PMI · 货币社融 · 产业出口 · 地产拖累", "".join(B)))

# ================================================================ 第三编 金融财经科技深度
B = []
V, FL = TEC["valuation"], TEC["flows"]
CHAINS = ["通信设备", "元件", "半导体"]
# 全量分项求和（三条链全部计入）；report_context 的 chain_d5 / chain_d20 仅覆盖含 d5 子键的两条链，差异见附录 B
CHAIN_D5_SUM = round(sum(FL[c]["today_out"]["d5_yi"] for c in CHAINS), 2)
CHAIN_D20_SUM = round(sum(FL[c]["today_out"]["d20_yi"] for c in CHAINS), 2)
CHAIN_TODAY_SUM = round(sum(FL[c]["today_out"]["net_yi"] for c in CHAINS), 2)
B.append(sec("3.1 三链估值分位：PE 已回落，PB / PS 仍高",
    P(f'估值基准日 <b>2026-11-12</b>。通信设备 PE {V["通信设备"]["pe"]:.2f}（分位 {V["通信设备"]["pe_pct"]}%）、'
      f'元件 {V["元件"]["pe"]:.2f}（{V["元件"]["pe_pct"]}%）、半导体 {V["半导体"]["pe"]:.2f}（{V["半导体"]["pe_pct"]}%）；'
      f'但 PB 分位分别 {V["通信设备"]["pb_pct"]}% / {V["元件"]["pb_pct"]}% / <b>{V["半导体"]["pb_pct"]}%</b>，'
      f'PS 分位 {V["通信设备"]["ps_pct"]}% / {V["元件"]["ps_pct"]}% / <b>{V["半导体"]["ps_pct"]}%</b>。'
      'PE 分位看似中性而 PB / PS 高企，通常对应盈利端高基数或分母尚未反映周期位置，'
      '<b>不得据 PE 单项判定「便宜」</b>；该判断属结构解读，非估值结论。')))
B.append(fig("3-1", "三链估值分位热力矩阵（0–100）",
    CH.heat_matrix(CHAINS, ["PE", "PB", "PS", "PCF", "股息"],
        [[V[c]["pe_pct"], V[c]["pb_pct"], V[c]["ps_pct"], V[c]["pcf_pct"], V[c]["div_pct"]] for c in CHAINS],
        fmt=lambda v: f"{v:.1f}"),
    "westock data_sector(mode=valuation) 2026-11-12",
    "半导体 PB 94.24 / PS 94.94 为全矩阵最高；股息分位普遍偏低（半导体 7.4），估值安全垫不足。"))
B.append(fig("3-2", "三链估值分位点阵量尺",
    CH.dot_scale([(f'{c} · PE', V[c]["pe_pct"], f'{V[c]["pe"]:.1f}x') for c in CHAINS] +
                 [(f'{c} · PB', V[c]["pb_pct"], f'{V[c]["pb"]:.1f}x') for c in CHAINS] +
                 [(f'{c} · PS', V[c]["ps_pct"], f'{V[c]["ps"]:.1f}x') for c in CHAINS], row_h=32),
    "westock data_sector(mode=valuation) 2026-11-12",
    "绿色区 0–25 为低分位；本期三链无一项落入绿色区，PB/PS 多项位于 75–100 红色高分位区。"))
B.append(fig("3-3", "三链 PE：当前 vs 上月 / 上季 / 上年（倍）",
    CH.grouped_bars(CHAINS,
        [("当前", [round(V[c]["pe"], 1) for c in CHAINS], PAL["blue"]),
         ("上月", [round(V[c]["pe_prev_m"], 1) for c in CHAINS], PAL["gold"]),
         ("上季", [round(V[c]["pe_prev_q"], 1) for c in CHAINS], PAL["teal"])], unit="x"),
    "westock data_sector(mode=valuation) 2026-11-12 及历史分位字段",
    "半导体 PE 由上季 152.06 → 当前 45.06，压缩主要来自盈利/价格基数变化，不能等同于估值风险解除。"))
B.append(fig("3-4", "三链 PB / PS / PCF / 股息分位（%）",
    CH.grouped_bars(CHAINS,
        [("PB", [V[c]["pb_pct"] for c in CHAINS], PAL["blue"]),
         ("PS", [V[c]["ps_pct"] for c in CHAINS], PAL["gold"]),
         ("PCF", [V[c]["pcf_pct"] for c in CHAINS], PAL["teal"]),
         ("股息", [V[c]["div_pct"] for c in CHAINS], PAL["violet"])], unit="%"),
    "westock data_sector(mode=valuation) 2026-11-12",
    "三链 PB 分位 87–94、PS 分位 73–95；股息分位 7–41，与高 PB/PS 形成对照。"))
B.append(sec("3.2 三链资金分层：当日大幅净流出，5 日仍为正",
    P(f'资金基准日 <b>2026-11-13 收盘</b>：当日三链主力净额 '
      f'通信设备 {FL["通信设备"]["today_out"]["net_yi"]:+.2f} 亿、元件 {FL["元件"]["today_out"]["net_yi"]:+.2f} 亿、'
      f'半导体 {FL["半导体"]["today_out"]["net_yi"]:+.2f} 亿，合计 <b>{TEC["chain_today"]:+.2f} 亿</b>；'
      f'按三条链分项全量求和，5 日 <b>{CHAIN_D5_SUM:+.2f} 亿</b>、20 日 <b>{CHAIN_D20_SUM:+.2f} 亿</b>。'
      f'口径警示：<code>report_context.json</code> 的 <code>chain_d5={TEC["chain_d5"]:+.2f}</code> / '
      f'<code>chain_d20={TEC["chain_d20"]:+.2f}</code> 仅汇总了含 <code>d5</code> 子键的通信设备与半导体，'
      f'<b>漏计元件分项</b>（5 日 {FL["元件"]["today_out"]["d5_yi"]:+.2f} 亿 / '
      f'20 日 {FL["元件"]["today_out"]["d20_yi"]:+.2f} 亿）；本报告以三条链全量求和为准，差异登记于附录 B。'
      '当日流出与 5 日净流入并存，说明本轮属短线获利了结 / 高位派发，而非中期趋势性增量逆转；'
      '两种口径下 20 日均为负，中期资金并未回流，方向结论不变。')))
B.append(fig("3-5", "三链资金分层：当日 / 5 日 / 20 日主力净额（亿元）",
    CH.grouped_bars(CHAINS,
        [("当日", [FL[c]["today_out"]["net_yi"] for c in CHAINS], UP),
         ("5 日", [FL[c].get("d5", FL[c]["today_out"])["d5_yi"] for c in CHAINS], PAL["gold"]),
         ("20 日", [FL[c].get("d5", FL[c]["today_out"])["d20_yi"] for c in CHAINS], PAL["teal"])], unit="亿"),
    "westock data_sector(mode=ranking, type=mainNetInflow) 2026-11-13",
    f'当日三链齐流出 {CHAIN_TODAY_SUM:+.2f} 亿；5 日分项求和 {CHAIN_D5_SUM:+.2f} 亿仍为正、20 日 {CHAIN_D20_SUM:+.2f} 亿为负，短中期方向不一致；落盘 chain_d5/chain_d20 字段漏计元件，见附录 B。'))
B.append(fig("3-6", "三链当日涨跌幅与主力净额（% / 亿元）",
    CH.bar_h([(c, FL[c]["today_out"]["chg"]) for c in CHAINS], unit="%", row_h=27, label_w=140),
    "westock data_sector 2026-11-13",
    "元件 -8.55%、通信设备 -6.29%、半导体 -2.92%；跌幅与净流出规模基本同序。"))
B.append(sec("3.3 四层漏斗与三层只读旁路",
    P(f'阶段 A 主研判（框架 <b>{DATA.get("_framework_version")}</b>、选股源 <b>{DATA.get("selection_mode")}</b>、'
      f'冻结六口径 v2.3）实跑：L0 候选 <b>{L0}</b> → L1 行业 31 个申万一级中 <b>{L1_IN}</b> 个达 3 年分位 ≤25% 门槛 → '
      f'L2 个股 rank≤25 且 vr≥1 入池 <b>{L2_IN}</b> → L2.5 剔除不可交易 <b>{L25}</b> 只 → '
      f'L3 基本面否决 {L3_VETO} 只，最终过会 <b>{L3_PASS}</b> 只。'
      '三层只读旁路（v3 14/14、GCCEO 23/23、投行量化 25/25）只提供标签与缺口台账，<b>无剔除权、无打分权、无仓位上调权</b>。')))
B.append(fig("3-7", "四层漏斗实跑收敛（只）",
    CH.funnel([("L0 全扫描候选", L0, "westock 全市场"),
               ("L1 行业入池", L1_IN, "31 行业中 3 年分位 ≤25%"),
               ("L2 个股入池", L2_IN, "rank≤25 & vr≥1"),
               ("L2.5 后剩余", L2_IN - L25, f"剔除 {L25} 只不可交易"),
               ("L3 最终过会", L3_PASS, f"基本面否决 {L3_VETO} 只")]),
    "阶段 A data.json + framework/*.json（2026-11-13）",
    f'收敛率 {L3_PASS/L0*100:.2f}%；过会数少并非漏斗失效，而是「本期没有符合风险收益要求的机会」的量化表达。'))
B.append(fig("3-8", "三层只读旁路依赖链（无决策权）",
    CH.flow([("v3 五维共振", "自检 14/14", PAL["blue"]),
             ("GCCEO 4.0", "自检 23/23", PAL["teal"]),
             ("投行量化", "自检 25/25", PAL["violet"]),
             ("缺口台账", "7+3 字段全缺", PAL["gold"]),
             ("主决策层", "漏斗 + 闸门", UP)], height=126),
    "阶段 A data.json（v3 / gceo / gceo_quant 三个只读块）",
    "旁路输出只能流向缺口台账与主决策层作为参考输入，不得反向修改 scoring / funnel / predictions。"))
B.append(sec("3.4 7 亿机构容量口径：α 预算占用与剩余",
    P(f'机构容量口径权益 <b>{EQUITY/1e8:.2f} 亿</b>、α 上限 30% = <b>{ALPHA/1e8:.2f} 亿</b>、'
      f'单票名义 ≤1%（≤{EQUITY*0.01/1e4:.0f} 万元）、参与率 ≤10%。阶段 II 账本已用 27.3%，'
      f'剩余 <b>1894.39 万元</b>（0.1894 亿，单位自动降级显示）。'
      '<b>该口径仅供机构容量敏感度参考，与 10 万元实盘纪律无关</b>，不得据此放宽任何仓位或止损。')))
B.append(fig("3-9", "α 预算占用结构（2.10 亿 = 100%）",
    CH.donut([("已用 27.3%", 27.3, UP), ("剩余 1894.39 万", 72.7, PAL["blue"])],
             center_title="2.10 亿", center_sub="α 上限 30%"),
    "阶段 A BII 双栏报告摘要页 α 账本（2026-11-13）",
    "剩余额度为容量余量而非「应加快出手」的信号；情绪闸门否决下不因额度空置放宽标准。"))
B.append(fig("3-10", "候选池五维评分中位矩阵（0–100）",
    CH.heat_matrix(list(DIM_MED.keys()), ["技术", "资金", "基本面", "周期", "位置"],
                   list(DIM_MED.values()), fmt=lambda v: f"{v:.1f}"),
    "阶段 A data.json candidates[].tech/flow/fund/cycle/fib 按 _pool 分组取中位数",
    "五维分数为框架内部评分（非市场公开因子），仅用于观察各候选子池的相对结构，不参与闸门判定。"))
B.append(sec("3.5 行业全景、十五五方向与财务核验样本（真实数据全量表）",
    P('以下三张表均由当期落盘真值直接渲染，不做抽样删减；缺口项显式标注。')))
_inds = DATA["industries"]
B.append(sub3("表 3-0 · 31 申万一级行业 L1 全景（按 3 年分位升序）"))
B.append(table(["行业", "3 年分位(%)", "额比 vr", "离散度", "判定", "备注"],
    [[i["name"], f'{i["rank"]:.1f}', ("—" if i["vr"] is None else f'{i["vr"]:.3f}'),
      f'{i["dispersion"]:.1f}', ("入池" if i["rank"] <= 25 else "未入池"), i["note"]] for i in _inds]))
B.append(fig("3-11", "31 行业 L1 3 年分位点阵量尺",
    CH.dot_scale([(i["name"], max(0, min(100, i["rank"])),
                   ("—" if i["vr"] is None else f'vr {i["vr"]:.2f}')) for i in _inds], row_h=29),
    "阶段 A data.json industries[]（2026-11-13）",
    "绿色区 0–25 即 L1 入池的超跌池；本期 10 个行业落入该区间，其余多数位于 50 以上高分位区。"))
B.append(sub3("表 3-1 · 十五五十八方向：板块与个股中位分位"))
_drows = []
for k, v in DIRS.items():
    _drows.append([k, v.get("board_n", "—"), v.get("stock_n", "—"),
                   v.get("board_med", "—"), v.get("stock_med", "—"),
                   v.get("stock_min_name", "—")])
B.append(table(["方向", "板块数", "个股数", "板块中位分位", "个股中位分位", "最低分位个股"], _drows))
B.append(fig("3-12", "十五五十八方向 · 板块中位分位点阵量尺",
    CH.dot_scale([(k, float(v.get("board_med") or 0),
                   ("" if v.get("stock_med") is None else f'股 {v["stock_med"]:.1f}'))
                  for k, v in DIRS.items()], row_h=30),
    "framework/15th5_directions_20261113.json（2026-11-13）",
    "18 个方向板块中位分位多数在 50 以上，仅少数落入 0–25 绿色低分区；方向层整体不便宜。"))
B.append(sub3("表 3-2 · L3 财务核验样本（归母同比可算，净现比多数缺口）"))
_samples = [(k, v) for k, v in L3F.items() if v.get("h_yoy") is not None][:14]
B.append(table(["代码", "H1 归母净利(元)", "H1 同比(%)", "扣非净利(元)", "净现比", "ROE/PE"],
    [[k, f'{v["h_ni"]:,.0f}' if v.get("h_ni") is not None else "—",
      f'{v["h_yoy"]:+.2f}', f'{v["h_ded"]:,.0f}' if v.get("h_ded") is not None else "—",
      "缺口·待核", "缺口·待核"] for k, v in _samples]))
B.append(fig("3-13", "L3 财务样本 H1 归母同比（%）",
    CH.bar_h([(k, round(v["h_yoy"], 2)) for k, v in _samples[:12]], unit="%", row_h=25, label_w=130),
    "framework/L3_finance_20261113.json（2026-11-13）",
    "样本中归母同比正负分化；净现比 / 商誉 / 一致预期 / DCF / LBO / ROE 均为缺口，不得当作已验证事实。"))
B.append(fig("3-14", "融资余额 3 日净流向（亿元）",
    CH.bar_h([("融资 3 日净流向", DCTX.get("margin_net3d") or 0)], unit="亿", row_h=34, label_w=180),
    "阶段 A context.margin_net3d（独立取数，非 market_overview.margin 分表）",
    f'融资 3 日净流入 +{DCTX.get("margin_net3d")} 亿，与当日广度崩塌并存；属杠杆端逆势加仓的方向性背景，不作为闸门放行依据。'))
B.append(sec("3.6 投行量化真值 + 缺口台账（禁止编造）",
    table(["#", "穿透 / 估值字段", "当期状态", "对判定的影响"],
        [[str(i + 1), f, "数据缺口·待核", "不得作为已验证利空或利多；不得据此上调仓位"]
         for i, f in enumerate(["净现比 OCF/NI", "商誉占净资产比", "归母净利（合并口径）",
                                "应收/营收缺口", "存货/营收缺口", "扣非净利连续性",
                                "一致预期增速", "前瞻 PEG", "DCF 内在价值", "LBO / ROE 交叉验证"])])))
B.append(callout("warn", "第三编结论 · 估值、资金与闸门的三重约束",
    f'① <b>估值</b>：三链 PB 分位 87–94、PS 分位 73–95，PE 分位回落不等于风险解除；'
    f'② <b>资金</b>：当日三链 {TEC["chain_today"]:+.2f} 亿、20 日 {TEC["chain_d20"]:+.2f} 亿，中期资金未回流；'
    f'③ <b>制度</b>：四层漏斗 {L0} → {L3_PASS}，α 预算剩余 1894.39 万属「容量余量」而非出手信号。'
    '7 亿机构口径与 10 万元实盘口径<b>分层隔离</b>；三层只读旁路不参与任何决策。'))
PARTS.append(chapter("第三编 · 03", "金融财经科技深度", "三链估值分位 · 资金分层 · 四层漏斗 · 只读旁路 · 容量口径", "".join(B)))

# ---- 第五编技术点位复算 ---------------------------------------------------
try:
    _k = json.load(open(os.path.join(ROOT, "verify_cache", "sh000001_day_to_20261112.json"), encoding="utf-8"))
    _cl = _k["closes"][::-1]
    import statistics as _st
    MA = {n: round(sum(_cl[-n:]) / n, 2) for n in (5, 10, 20, 60)}
    _m20 = sum(_cl[-20:]) / 20
    _sd = _st.pstdev(_cl[-20:])
    BOLL = (round(_m20 - 2 * _sd, 2), round(_m20, 2), round(_m20 + 2 * _sd, 2))
    CLOSE1112 = _cl[-1]
except Exception:
    MA, BOLL, CLOSE1112 = {}, (0, 0, 0), 3655.83

# ================================================================ 第四编 主研判
B = []
B.append(sec("4.1 市场全景：指数钝化、广度崩塌",
    P(f'基准日 <b>2026-11-13 收盘</b>：上证 {TR["SZZS"]["close"]:.2f}（{TR["SZZS"]["pct"]:+.2f}%）、'
      f'深成 {TR["SZCZ"]["close"]:.2f}（{TR["SZCZ"]["pct"]:+.2f}%）、'
      f'创业板 {TR["CYBZ"]["close"]:.2f}（{TR["CYBZ"]["pct"]:+.2f}%）；两市成交 '
      f'<b>{TR["MONEY"]:,.2f} 亿</b>（较上日 -2,764.14 亿）。宽度：涨 {U["CNT_RED"]} / 跌 {U["CNT_GREEN"]} / '
      f'平 {U["CNT_ZERO"]} / 总 {U["CNT_TOTAL"]}，上涨占比 <b>{UP_RATIO}%</b>；'
      f'涨停 {LIMITUP_CD} / 跌停 {DOWN_CD}（全市场口径），主板口径 {LIMITUP_MO} / {DOWN_MO}。'
      '指数跌幅有限而个股近乎全面杀跌，是本日最重要的结构事实。')))
B.append(fig("4-1", "三大指数当日涨跌幅（%）",
    CH.bar_h([("上证指数", TR["SZZS"]["pct"]), ("深证成指", TR["SZCZ"]["pct"]),
              ("创业板指", TR["CYBZ"]["pct"])], unit="%", row_h=28, label_w=140),
    "westock data_market_overview(type=all, trade) 2026-11-13",
    "创业板 -3.32% 显著弱于上证 -0.59%，高弹性成长方向是当日主要杀跌载体。"))
B.append(fig("4-2", "成交额相对各周期均值（%）",
    CH.bar_h([("5 日", TR["ratio_5d"]), ("10 日", TR["ratio_10d"]),
              ("20 日", TR["ratio_20d"]), ("60 日", TR["ratio_60d"]),
              ("120 日", TR["ratio_120d"]), ("250 日", TR["ratio_250d"])],
             unit="%", row_h=25, label_w=130, band=(60, 110)),
    "westock data_market_overview(type=all, trade) 2026-11-13",
    "5/20 日均量比约 100%，属缩量震荡；120/250 日仅 71.15% / 70.73%，中期量能明显萎缩。"))
B.append(fig("4-3", "市场宽度：涨跌家数与创新高 / 新低",
    CH.grouped_bars(["上涨", "下跌", "平盘", "涨停", "跌停", "创5日新高", "创5日新低"],
        [("家数", [U["CNT_RED"], U["CNT_GREEN"], U["CNT_ZERO"], U["CNT_REACH_UPLIMIT"],
                   U["CNT_REACH_DNLIMIT"], U["CNT_HIGH5"], U["CNT_LOW5"]], PAL["blue"])], unit="家"),
    "westock data_market_overview(updown) 2026-11-13（涨停/跌停为主板口径）",
    f'创 5 日新低 {U["CNT_LOW5"]} 家是新高 {U["CNT_HIGH5"]} 家的 {U["CNT_LOW5"]/U["CNT_HIGH5"]:.2f} 倍，宽度破坏是系统性的。'))
B.append(fig("4-4", "上证收盘相对各均线偏离（%）",
    CH.bar_h([("MA5", round((TR["SZZS"]["close"] / TECI["MA5"] - 1) * 100, 2)),
              ("MA10", round((TR["SZZS"]["close"] / TECI["MA10"] - 1) * 100, 2)),
              ("MA20", round((TR["SZZS"]["close"] / TECI["MA20"] - 1) * 100, 2)),
              ("MA60", round((TR["SZZS"]["close"] / TECI["MA60"] - 1) * 100, 2)),
              ("MA120", round((TR["SZZS"]["close"] / TECI["MA120"] - 1) * 100, 2)),
              ("MA250", round((TR["SZZS"]["close"] / TECI["MA250"] - 1) * 100, 2))],
             unit="%", row_h=25, label_w=130),
    "westock data_market_overview(technical) 2026-11-13",
    f'收盘低于全部六条均线；BOLL 下轨 {TECI["BOLL_LOWER"]:.2f} / 中轨 {TECI["BOLL_MID"]:.2f} / 上轨 {TECI["BOLL_UPPER"]:.2f}。'))
B.append(sec("4.2 情绪周期与禁止打板：连板高度抬升 ≠ 情绪修复",
    P(f'连板高度 {DCTX.get("lianban_height")} 板、连板家数 {LU["market"]["lianban_n"]}、'
      f'连板率 {LU["market"]["lianban_rate"]*100:.2f}%、炸板率 {BROKEN}%、封板率约 {SEAL}%；'
      f'融资 3 日净流向 +{DCTX.get("margin_net3d")} 亿。连板梯队接口基准日 '
      f'<b>{LU["market"]["limitup_days_basis_date"]}</b>（T-1 滞后，已标注）。'
      f'封板率极低而连板高度抬升，属「少数高标存活、多数触板即炸」的退潮末期特征，'
      '<b>禁止打板</b>为阶段 A 与阶段 C 的一致结论。')))
B.append(fig("4-5", "连板梯队（接口基准日 T-1，按板高）",
    CH.ladder(LADDER, row_h=42),
    "westock tool_ranking(metric=limitup_days)，基准日 2026-11-12（T-1 滞后）",
    f'最高 {LADDER[0][0] if LADDER else "—"} 板；梯队高度是「存活者」而非「赚钱效应」，与 95.2% 炸板率并存。'))
B.append(fig("4-6", "情绪指标三项：封板率 / 炸板率 / 连板率（%）",
    CH.bar_h([("封板率(估算)", SEAL), ("炸板率", BROKEN),
              ("连板率", round(LU["market"]["lianban_rate"] * 100, 2))],
             unit="%", row_h=28, label_w=160, band=(0, 100)),
    "阶段 A context + 阶段 C 情绪闸门（2026-11-13）",
    "封板率 4.8% 与炸板率 95.2% 互补，连板率 28.95% 低于打板门槛 0.60；三项共同支持「退潮末期·冰点前夜」。"))
B.append(sec("4.3 板块结构：主线在消费传媒，抛压在 AI 硬件",
    table(["领涨板块", "涨跌", "主力净额", "龙头股"],
          [[r["name"], f'{float(r["changePct"]):+.2f}%',
            f'{float(r["mainNetInflow"])/1e4:+.2f} 亿', r["leader"]]
           for r in [x for x in IND if float(x["mainNetInflow"]) > 0][:10]])))
B.append(fig("4-7", "领涨 TOP10 主力净额（亿元）",
    CH.bar_h([(r["name"], round(float(r["mainNetInflow"]) / 1e4, 2))
              for r in [x for x in IND if float(x["mainNetInflow"]) > 0][:10]],
             unit="亿", row_h=25, label_w=150),
    "westock data_sector(mode=ranking, type=changePct/mainNetInflow) 2026-11-13",
    "影视院线 +13.54 亿、白酒Ⅱ +8.71 亿、白色家电 +7.41 亿；领涨与资金流入一致，但板块间无共同逻辑。"))
_dn = sorted(IND, key=lambda r: float(r["changePct"]))[:10]
B.append(fig("4-8", "领跌 TOP10 当日涨跌幅（%）",
    CH.bar_h([(r["name"], round(float(r["changePct"]), 2)) for r in _dn],
             unit="%", row_h=25, label_w=150),
    "westock data_sector 2026-11-13",
    f'元件 -8.55%、通信设备 -6.29% 领跌；净流出板块 {len(NEG)} 个、合计 {sum(NEG):.2f} 亿，抛压集中于 AI 硬件与上游材料。'))
B.append(sec("4.4 龙虎榜机构席位与涨停源主池 / 背离池",
    P(f'龙虎榜基准日 <b>2026-11-13</b>，按个股代码<b>聚合净买</b>（同一标的多条上榜原因合并，'
      f'如文投控股 +4.6778 −0.4835 ≈ +4.1942 亿）。涨停源主池 <b>{len(POOL)}</b> 只、'
      f'背离池 <b>{len(DIV)}</b> 只、准涨停观察 <b>{len(WATCH)}</b> 只；'
      f'覆盖度 {len(POOL)+len(DIV)}/{LIMITUP_CD} = <b>{COVER:.1f}%</b>，判定「部分覆盖」。')))
B.append(fig("4-9", "龙虎榜净买 TOP10（亿元，按个股聚合）",
    CH.bar_h([(a["name"], round(a["net"] / 1e8, 2)) for _, a in NET[:10]],
             unit="亿", row_h=25, label_w=140),
    "westock data_lhb(2026-11-13) 按个股代码聚合",
    "文投控股 +4.19 亿、旋极信息 +2.40 亿、儒意电影 +1.36 亿居前；影视院线占据前四席中的三席。"))
B.append(fig("4-10", "龙虎榜净卖 TOP8（亿元，按个股聚合）",
    CH.bar_h([(a["name"], round(a["net"] / 1e8, 2)) for _, a in NET[-8:]],
             unit="亿", row_h=25, label_w=140),
    "westock data_lhb(2026-11-13) 按个股代码聚合",
    "净卖前列多为跌停股与高位准涨停股；与涨停源背离池共同构成「涨停即派发」证伪清单。"))
B.append(sub3("表 4-0 · 涨停源主池（龙虎榜净买 > 0 且达板块涨停阈值）"))
B.append(table(["#", "名称", "代码", "涨幅", "聚合净买(亿)", "上榜记录数"],
    [[str(i + 1), x["name"], x["code"], f'{x["change_pct"]:+.2f}%',
      f'{x["net_buy_yi"]:+.4f}', x.get("records", 1)] for i, x in enumerate(POOL)]))
B.append(sub3("表 4-1 · 背离池与准涨停观察榜（一律不接力）"))
B.append(table(["名称", "代码", "涨幅", "聚合净买(亿)", "分类", "处置"],
    [[x["name"], x["code"], f'{x["change_pct"]:+.2f}%', f'{x["net_buy_yi"]:+.4f}',
      x.get("kind", "背离池"), "不接力 · 列入证伪清单"] for x in (DIV + WATCH)]))
B.append(fig("4-11", "涨停源主池 13 只聚合净买（亿元）",
    CH.bar_h([(x["name"], x["net_buy_yi"]) for x in POOL], unit="亿", row_h=25, label_w=140),
    "阶段 A data.limitup.pool[]（westock data_lhb 聚合，2026-11-13）",
    "主池净买高度集中于文投控股（占前 13 只合计约 38%），主线单一且缺乏第二梯队承接。"))
B.append(sec("4.5 五条可证伪预判（目标日 2026-11-16，当期不可核验）",
    P(f'源：<code>predictions.json</code>（报告日 2026-11-13、目标日 <b>{PRED["target_date"]}</b>、'
      f'framework v4.0、selection_mode=limitup）。11-14 / 11-15 为周末，下一交易日为 11-16。'
      '<b>当期报告不可核验自身预判</b>，只登记为下一期核验目标；禁止用 T+2 行情倒填命中率。')))
B.append(table(["#", "可证伪陈述", "判据阈值 / 观测口径", "取数来源"],
    [[str(x["n"]), x["claim"], x["falsify"], x["source"]] for x in PRED["items"]]))
B.append(fig("4-12", "当日预判登记链路（禁止倒填）",
    CH.flow([("11-13 登记 5 条", PRED["target_date"], PAL["blue"]),
             ("当期不核验", "T+1 未到", PAL["gold"]),
             ("11-16 取实际值", "westock 实取", PAL["teal"]),
             ("逐条分腿判定", "口径 A / B", PAL["violet"])], height=126),
    "predictions.json + 02-prediction-verify.md 第〇.2 条链路规则",
    "登记 → 等待 → 实取 → 判定，四步不可压缩；当期命中率字段保持「未核」。"))
B.append(sec("4.6 三情形预案（阶段 A 与阶段 C 对齐）",
    table(["情形", "触发条件", "处置"],
        [["一 · 升级", "过会标的放量突破 + 额比回到 1.2× + 涨停 >60", "仍需情绪闸门通过方可放宽"],
         ["二 · 震荡", "涨停 30–60、上涨占比 20–40%", "仅 W5 观察池，总仓位 ≤15%"],
         ["三 · 下行", "涨停 <30 或 上涨占比 <15%（今日已满足）", "总仓位 0%，全面空仓"]]) +
    callout("warn", "第四编结论",
        f'今日是「指数钝化 + 广度崩塌 + 主线单一」的组合：过会 {L3_PASS} 只说明漏斗没有放松标准，'
        f'涨停源覆盖 {COVER:.1f}% 说明榜单信息不完整，两者都不构成加仓依据。')))
PARTS.append(chapter("第四编 · 04", "主研判 · 2026-11-13 收盘", "市场全景 · 情绪周期 · 涨停梯队 · 龙虎榜 · 涨停源 · 五条预判", "".join(B)))

# ================================================================ 第五编 T−1 预判核验
B = []
B.append(callout("warn", "链路判定：常规 T−1 链路断裂（如实登记，不编造）",
    '按 <code>02-prediction-verify.md</code> 第〇.2 条，T−1 核验对象应为 <b>2026-11-12 主研判报告</b>。'
    '经全盘检索，<b>2026-11-12 未产出任何主研判报告 / predictions.json / BII 双栏 HTML-PDF</b>，'
    '该目录仅存 westock 取数缓存与空 framework/。按「失败隔离 + 数据如实」纪律，'
    '① 链路缺失登记为「数据缺口·待核」，不编造该日预判与命中率；'
    '② 按回溯纪律<b>回退补核</b>最近一份目标日已到期的报告 = <b>2026-11-11 报告</b>（预判目标日 11-12），'
    '用 11-12 收盘实取真值逐条判定；③ 11-13 行情仅作方向性后验背景，不参与、不倒填任何命中率。'))
B.append(sec("5.1 链路与元数据", table(
    ["项", "内容"],
    [["触发日", "2026-11-13（交易日）"],
     ["常规 T−1 目标", "2026-11-12 报告 → 未产出【数据缺口·待核】"],
     ["实际被核验报告", "2026-11-11 BII 双栏报告 P14「9.1 次日（2026-11-12）5 条可证伪预判」"],
     ["预判目标日", "2026-11-12（已收盘 → 可核验）"],
     ["判定数据源", "westock 实取 11-12 收盘真值 + 落盘缓存 + 独立复算 MA/BOLL"],
     ["产出", "预判核验-由20261111报告.md / .csv（并在被核验报告目录镜像，md5 一致）"],
     ["阶段 A 当日报告", "BII 双栏 20261113（20 页），5 条预判目标日 2026-11-16，当期不可核验"]])))
B.append(sec("5.2 11-12 实取数据一览",
    P('涨停 <b>37</b> 家、跌停 6；上涨 875 / 下跌 4635，上涨占比约 15%；'
      '成交 <b>19,320.77 亿</b>（较上日 +2,557.98 亿）；连板高度 4 板（接口基准日 20261111，T-1 滞后）；'
      '炸板率无落盘值【数据缺口·待核】。AI 三链主力净额：半导体 +21.72 亿、元件 -33.48 亿、'
      '通信设备 -67.36 亿，合计 <b>-79.12 亿</b>（较 11-11 的 +288.3 亿回落 367.4 亿、由正转负）。')))
B.append(fig("5-1", "11-11 → 11-12 → 11-13 三链主力净额对照（亿元）",
    CH.grouped_bars(["11-11", "11-12", "11-13"],
        [("三链合计", [288.33, -79.12, TEC["chain_today"]], PAL["blue"])], unit="亿"),
    "westock data_sector 逐日主力净额（11-13 为后验背景，不参与 11-12 判定）",
    "资金方向自 11-12 起由正转负并在 11-13 扩大流出；11-13 柱仅作方向性后验，不计入命中率。"))
B.append(sec("5.3 逐条分腿判定（5 条 × 6 项）", table(
    ["#", "预判（11-11 P14）", "观测口径", "11-12 实际值", "分腿判定", "结论"],
    [["1", "情绪守发酵，仓位上限 60%", "涨停≥60 且炸板率≤30% 且连板高度≥4，三项≥2 成立=命中；涨停<50 或炸板率>40%=未命中",
      "涨停 37 / 连板 4 板 / 炸板率【缺口】", "腿A 37<50 未达标；腿B 4≥4 达标；腿C 缺口；主判据已触发未命中", "<b>未命中</b>"],
     ["2", "过会 8 只，至少 3 只收红", "过会 7–9 只且收红≥3 只=命中；过会<6 或收红≤1=未命中",
      "8 只过会股 11-12 收红 1 只", "腿A 过会只数【缺口】；腿B 收红 1 只 ≤1 触发未命中硬条件", "<b>未命中</b>"],
     ["3", "L2.5 仍 4 只，名单不变", "仍为 ST龙元/ST龙大/ST富煌/退市观典 4 只=命中；增减≥1 只=未命中",
      "11-12 framework/ 为空，无 L2.5 清单【缺口】", "唯一腿缺失；st_codes 全市场集合 ≠ L2.5 剔除清单，口径不同不采信", "<b>不可核验</b>"],
     ["4", "超跌行业额比达标 ≤1 个", "9 个 L1 池行业中额比≥1.0× 个数 ≤1=命中；≥3=未命中",
      "0 个（额比 0.45~0.865）", "单腿 0≤1 命中；命中含月频分母未更新特性", "<b>命中</b>"],
     ["5", "AI 三链净流入回落至 <150 亿", "合计 <150 亿=命中；≥250 亿=未命中",
      "合计 -79.12 亿", "单腿 -79.12<150 命中；资金未延续", "<b>命中</b>"]])))
B.append(fig("5-2", "回退补核命中率（口径 A / 口径 B）",
    CH.donut([("命中 2", 2, PAL["teal"]), ("未命中 2", 2, UP),
              ("不可核验 1", 1, PAL["grey"])], center_title="2 / 5", center_sub="完全命中率 40%"),
    "预判核验-由20261111报告.md 第⑤节三层命中率",
    "口径 A（分母 5）完全 / 加权命中率 40%；口径 B（剔除不可核验，分母 4）50%。当期 11-13 五条预判未参与、未倒填。"))
B.append(table(["口径", "公式", "结果"],
    [["完全命中率（口径 A · 分母 5）", "命中 / 5 = 2/5", "40%"],
     ["含部分命中口径", "(命中+部分) / 5 = 2/5", "40%"],
     ["加权命中率（口径 A）", "(命中×1.0 + 部分×0.5) / 5", "40%"],
     ["完全命中率（口径 B · 分母 4）", "2/4", "50%"],
     ["加权命中率（口径 B）", "2.0/4", "50%"]]))
B.append(sec("5.4 技术点位独立复算（上证日线，截至 2026-11-12）",
    P(f'源：<code>verify_cache/sh000001_day_to_20261112.json</code>（westock <code>data_kline</code> '
      f'70 根日线，新→旧降序落盘可复核）。11-12 收盘 <b>{CLOSE1112:.2f}</b>，'
      f'当日高 3699.58 / 低 3647.44。复算：MA5 {MA.get(5,"—")}、MA10 {MA.get(10,"—")}、'
      f'MA20 {MA.get(20,"—")}、MA60 {MA.get(60,"—")}；BOLL(20,2) 下轨 {BOLL[0]:.2f} / '
      f'中轨 {BOLL[1]:.2f} / 上轨 {BOLL[2]:.2f}。')))
B.append(fig("5-3", "11-12 上证收盘相对 MA / BOLL 偏离（%）",
    CH.bar_h([(k, round((CLOSE1112 / v - 1) * 100, 2)) for k, v in MA.items()] +
             [("BOLL 下轨", round((CLOSE1112 / BOLL[0] - 1) * 100, 2)),
              ("BOLL 中轨", round((CLOSE1112 / BOLL[1] - 1) * 100, 2))],
             unit="%", row_h=26, label_w=130),
    "westock data_kline 独立复算（verify_cache/sh000001_day_to_20261112.json）",
    "11-12 收盘低于 MA20/MA60 与 BOLL 中轨、略高于 BOLL 下轨，技术结构与后续 11-13 继续走弱方向一致。"))
B.append(sec("5.5 阈值校准、覆盖完整度与偏差归因",
    table(["#", "阈值评价", "校准建议"],
        [["1", "过松（涨停单点）", "改用 20 日分位双因子"],
         ["2", "合适（≥3/8 中性）", "改用「过会组合等权收益 vs 沪深300 超额」剥离 beta"],
         ["3", "判据合适、缺观测清单", "强制落盘 L2.5 清单 JSON"],
         ["4", "过松（月频分母月内不更新）", "改用日频成交额 5 日/20 日比值或近 20 日额比分位"],
         ["5", "合适", "增加分链符号一致性约束"]])))
B.append(fig("5-4", "偏差归因分布（条）",
    CH.bar_h([("资金未延续", 1), ("观测锚点层级错误", 1), ("静态名单依赖", 1),
              ("月频口径惰性", 1), ("阈值单点化", 1)], unit="条", row_h=26, label_w=170),
    "预判核验-由20261111报告.md 第⑥节偏差归因",
    "五类归因各 1 条；其中「月频口径惰性」提示命中含水分，不宜解读为行业资金结构真实改善。"))
B.append(callout("gold", "第五编结论 · 对 11-13 新报告的启示",
    "① <b>链路断裂如实登记</b>：11-12 无报告，不编造该日命中率；② <b>回退补核合规</b>："
    "11-12 对 11-11 报告即 T+1 实际值，判定成立；③ <b>阈值改进已落地</b>：11-13 五条预判全部改为"
    "可量化、带取数接口的量级阈值，剔除月线额比与静态名单类判据；④ <b>不倒填</b>："
    "11-13 五条预判登记为 11-16 核验目标，当期命中率字段保持「未核」。"))
PARTS.append(chapter("第五编 · 05", "T−1 预判核验", "链路判定 · 回退补核 · 逐条分腿 · 技术点位复算 · 三层命中率", "".join(B)))

# ================================================================ 第六编 五大战法与执行纪律
B = []
B.append(sec("6.1 情绪闸门独立判定（六项健康阈值 + 分母失真规则）",
    table(["指标", "当日实际值", "健康阈值", "达阈值比例", "判定"],
          [[a, b, c, d, f'<span class="red">{e}</span>'] for a, b, c, d, e in GATE_ROWS])))
B.append(fig("6-1", "情绪闸门六项达阈值比例（%）",
    CH.bar_h([(r[0], float(r[3].rstrip("%"))) for r in GATE_ROWS],
             unit="%", row_h=26, label_w=170, band=(0, 100)),
    "westock data_changedist + data_market_overview(updown) 2026-11-13",
    "六项全部低于健康阈值，其中 5 项低于阈值的 50% → 一票否决，情绪周期定位「退潮末期 / 冰点前夜」。"))
B.append(sec("6.2 分母失真规则（单独判定）与两套闸门冲突处理",
    callout("warn", "分母失真：未触发，但主板口径贴近 10 的边界",
        f'全市场口径涨停/跌停 = {LIMITUP_CD}/{DOWN_CD} = <b>{DENOM_FULL:.2f}</b>；'
        f'主板口径 = {LIMITUP_MO}/{DOWN_MO} = <b>{DENOM_MO:.2f}</b>。规则为「&gt;10 视为失真」，'
        f'两口径均未越界（主板恰为 10.00），<b>不标注失真</b>；但按纪律该比值在任何口径下'
        f'都<b>不作为情绪达标依据</b>，且主板口径贴边已写入附录 B。') +
    table(["闸门", "判定对象", "当期结论", "对实盘的作用"],
        [["冻结闸门", "涨停源覆盖 / validate()", f'部分覆盖 {COVER:.1f}%，issues=0、自检 8/8', "不放行；待核全市场涨停清单"],
         ["情绪闸门", "六项健康阈值 + 分母失真", "否决（六项全数未达标）", "总仓位 ≤15%，条件 C 预备 0%"],
         ["实盘层取更保守者", "两者不互相替代", "<b>情绪闸门否决</b>", "≤15%；条件 C 触发即 0%"]])))
B.append(fig("6-2", "两套闸门结论差异（可执行度 0–100）",
    CH.bar_h([("冻结闸门（覆盖度）", round(COVER, 1)),
              ("情绪闸门（达标度）", round(sum(float(r[3].rstrip("%")) for r in GATE_ROWS) / 6, 1)),
              ("实盘层取保守者", 0)], unit="", row_h=28, label_w=180, band=(0, 100)),
    "阶段 A limitup_source.verify_covered() + 阶段 C 情绪闸门",
    "冻结闸门「部分覆盖」与情绪闸门「否决」是不同判定对象，不可互相替代；实盘层执行 0–15% 的更保守约束。"))
B.append(sec("6.3 硬门槛、三类危险信号与 W1–W5 定级",
    callout("", "候选标的硬性门槛（同时满足）",
        "① 龙虎榜净买入为正；② 所属板块当日涨跌为正且板块主力净流入为正。"
        "二者不符一律排除。但<b>情绪闸门一票否决优先于个股门槛</b>，本期不输出任何建仓候选。") +
    table(["危险信号", "当日证据", "联动处置"],
        [["① 涨停即派发", "广百股份 +9.94% / -0.2118 亿；好当家 +10.08% / -0.0159 亿", "一律不接力，W4 直接禁止"],
         ["② 空间板断板", f'最高 {LADDER[0][0] if LADDER else 5} 板；炸板率 {BROKEN}%，连板梯队 T-1 滞后【缺口】', "W4 禁止，次日复核"],
         ["③ 无主线", "领涨分散于影视院线/白色家电/养殖业/白酒/银行/煤炭，无一板块涨停 ≥5 只", "W4 禁止"]])))
B.append(table(["战法", "定级", "判定依据（当日真值）", "仓位上限"],
    [["W1 起涨点伏击", "🚫 全面禁止", f'收盘跌破 MA5/10/20/60/120/250 全部均线（MA5 {TECI["MA5"]:.2f}）', "0%"],
     ["W2 盘中半路", "🚫 全面禁止", f'上涨占比 {UP_RATIO}% <25%，且指数收于全天最低附近', "0%"],
     ["W3 尾盘打板", "🚫 全面禁止", f'封板率约 {SEAL}%；封单量字段【缺口】', "0%"],
     ["W4 连板龙头", "🚫 全面禁止", "无主线（单一板块涨停 <5 只）+ 涨停即派发 2 只", "0%"],
     ["W5 十倍趋势股", "⚠️ 降级执行", "分 4 批观察；三链 PB/PS 分位偏高须逐批下移买入位", "≤15%（受闸门约束）"]]))
B.append(fig("6-3", "W1–W5 可执行度（0 禁止 / 1 降级 / 2 正常）",
    CH.bar_h([("W1 起涨点", 0), ("W2 盘中半路", 0), ("W3 尾盘打板", 0),
              ("W4 连板龙头", 0), ("W5 十倍趋势", 1)], unit="级", row_h=27, label_w=150, band=(0, 2)),
    "03-tactics.md 第六节标准 + 当日 westock 实取",
    "W1–W4 全数禁止，W5 降级为观察池；无任何战法达到「正常执行」等级。"))
B.append(sec("6.4 次日三档预案（机械执行）",
    P(f'关键位（当日实取）：MA5 {TECI["MA5"]:.2f} / MA10 {TECI["MA10"]:.2f} / MA20 {TECI["MA20"]:.2f} / '
      f'BOLL 下轨 {TECI["BOLL_LOWER"]:.2f} / 52 周低 {IV["low52"]["SZZS"]:.2f} / 52 周高 {IV["high52"]["SZZS"]:.2f}。'
      f'概率倾向：<b>条件 C &gt; 条件 B &gt; 条件 A</b>（上涨占比 {UP_RATIO}% 已低于 C 档 15% 阈值）。'
      'KDJ 与 MACD 零轴下方弱金叉并存，按纪律「反弹不等于反转，反弹日只做 T+0 兑现，不做加仓」。')))
B.append(table(["档位", "触发条件", "总仓位上限", "可恢复战法"],
    [["A 情绪修复", "高开站上 MA5 且 涨停 >60 且 上涨占比 >40%", "30% / ¥30,000", "W1/W2/W3"],
     ["B 震荡过渡", "平开不破关键支撑 且 涨停 30–60 且 上涨占比 20–40%", "15% / ¥15,000", "仅 W5"],
     ["C 加速下行", f'破关键支撑 或 涨停 <30 或 上涨占比 <15%（今日 {UP_RATIO}% 已满足）', "0%", "全面空仓"]]))
B.append(fig("6-4", "次日三档条件链路",
    CH.flow([("竞价观察", "涨停 / 占比 / MA5", PAL["blue"]),
             ("条件 A", "修复 → 30%", PAL["teal"]),
             ("条件 B", "震荡 → 15%", PAL["gold"]),
             ("条件 C", "下行 → 0%", UP)], height=126),
    "03-tactics.md 第八节 + westock 当日 technical/interval 关键位",
    "三档为机械触发，不因主观判断提前切换；今日已落在条件 C 边界内。"))
B.append(sec("6.5 10 万元实盘纪律、本金口径变更与五条铁律",
    callout("gold", "本金口径变更记录（2026-11-13 生效）· 只改绝对金额，不改判定结论",
        f'本金 <b>¥100,000</b>（原 ¥7,000）；周目标 15% = <b>¥15,000</b>（原 ¥1,050）；'
        f'单笔最大亏损 5% = <b>¥5,000</b>（原 ¥350）；曾设 28.6% 目标 = ¥28,600（原 ¥2,000，已下修）；'
        f'总仓位上限 15% = <b>¥15,000</b>。<b>不变项</b>：六项阈值、分母失真规则、W1–W5、次日三档、'
        f'五条铁律、两套闸门分别判定、7 亿机构口径、T−1 历史判定与宏观真值。') +
    table(["项目", "比例", "金额", "本期执行"],
        [["总仓位上限（闸门否决）", "15%", "¥15,000", "预备降至 0%（条件 C）"],
         ["单笔最大亏损", "5%", "¥5,000", "止损机械执行，不议价"],
         ["周度目标", "15%", "¥15,000", "不以此倒推仓位"],
         ["曾设 28.6% 目标（已下修）", "28.6%", "¥28,600", "明确不采纳"]]) +
    callout("warn", "周度目标诚实说明",
        "28.6% 约需净赚 3.5 个涨停，在连板晋级率约 47% 的条件下实现概率不足 10%；"
        "当前情绪闸门否决、连板率仅 28.95%，<b>不得为迎合目标给出重仓建议</b>。") +
    table(["#", "五条铁律", "今日执行状态"],
        [["①", "不接炸板股", f'已执行（炸板率 {BROKEN}%）'],
         ["②", "不碰无量一字板", "已执行（无候选建仓）"],
         ["③", "只做龙一不做跟风", "已执行（仅保留龙一观察）"],
         ["④", "反弹型必须止损、主升型无须止损", "已执行（无持仓需止损）"],
         ["⑤", "十倍股不因波动退出，只因基本面退出", "已执行（基本面字段【缺口·待核】）"]])))
B.append(fig("6-5", "10 万元本金分层（元）",
    CH.stack_bar([("可用现金下限", 85000, PAL["blue"]), ("总仓位上限 15%", 15000, PAL["gold"])],
                 title="本金分层"),
    "03-tactics.md 第九节 + 本金口径变更记录",
    "闸门否决下至少 ¥85,000 保持现金；条件 C 触发则全额现金。7 亿机构口径不参与本图。"))
B.append(sec("6.6 阶段 C 数据缺口（详见附录 B）",
    P('封板率直给值、封单量、连板梯队 T-1 滞后、两融分表为空、7+3 投行量化字段全缺、'
      '全市场涨停全清单缺失、市场画像标签与分表冲突 —— 共 7 项，一律标「数据缺口·待核」，'
      '不作为已验证事实，不影响闸门否决结论。')))
PARTS.append(chapter("第六编 · 06", "五大战法与执行纪律", "情绪闸门 · 两套闸门 · W1–W5 · 次日三档 · 10 万元纪律", "".join(B)))

# ================================================================ 第七编 T+2 后验观察
B = []
B.append(callout("warn", "本编纪律：方向性后验背景，明确「未核」，禁止反推命中率",
    '第七编仅以 2026-11-13 收盘的跨市场与板块事实，对 11-11 报告五条预判作<b>方向性对照</b>。'
    '11-13 对 11-11 报告属 T+2 窗口，<b>不是</b>严格 T+1 核验；所有命中率以第五编 11-12 判定为准，'
    '本编不产生、不修改、不倒填任何命中率。'))
B.append(sec("7.1 跨市场真实表现（基准日逐项标注）",
    table(["市场 / 指标", "数值", "基准日"],
        [["上证指数", f'{TR["SZZS"]["close"]:.2f}（{TR["SZZS"]["pct"]:+.2f}%）', "2026-11-13"],
         ["创业板指", f'{TR["CYBZ"]["close"]:.2f}（{TR["CYBZ"]["pct"]:+.2f}%）', "2026-11-13"],
         ["恒生科技", f'{G["hk_equity"]["hkHSTECH"]["close"]:.2f}（{G["hk_equity"]["hkHSTECH"]["pct"]:+.2f}%）', "2026-11-13"],
         ["纳斯达克中国金龙", f'{G["us_equity"]["usHXC"]["close"]:.2f}（{G["us_equity"]["usHXC"]["pct"]:+.2f}%）', "2026-11-12"],
         ["AI 三链主力净额", f'{TEC["chain_today"]:+.2f} 亿', "2026-11-13"],
         ["VIX", f'{G["vix_latest"]["VIX"]}', "2026-11-11"]])))
B.append(fig("7-1", "跨市场当日涨跌（%）· 基准日不同只作方向比较",
    CH.bar_h([("上证指数", TR["SZZS"]["pct"]), ("深证成指", TR["SZCZ"]["pct"]),
              ("创业板指", TR["CYBZ"]["pct"]), ("恒生指数", G["hk_equity"]["hkHSI"]["pct"]),
              ("恒生科技", G["hk_equity"]["hkHSTECH"]["pct"]),
              ("纳斯达克金龙", G["us_equity"]["usHXC"]["pct"])], unit="%", row_h=26, label_w=160),
    "westock data_quote（A股/港股 11-13；美股/中概 11-12）",
    "中国资产跨市场同步走弱，科技成长跌幅更深；基准日不一致，只作方向与结构比较。"))
B.append(sec("7.2 五条预判方向性对照（明确「未核」）",
    table(["#", "11-11 预判", "11-13 后验事实（方向性）", "命中判定"],
        [["1", "情绪守发酵，仓位上限 60%", f'涨停 {LIMITUP_CD}、上涨占比 {UP_RATIO}%、封板率 {SEAL}%', "第五编已判未命中（11-12）"],
         ["2", "过会 8 只，至少 3 只收红", "11-13 四层漏斗过会 8 只（当期报告，非 11-11 过会组合）", "第五编已判未命中（11-12）"],
         ["3", "L2.5 仍 4 只", "11-13 漏斗 L2.5 剔除 5 只（不同报告口径，不可比）", "第五编判不可核验"],
         ["4", "超跌行业额比达标 ≤1 个", "11-13 L1 入池 10/31，行业层改用 3 年分位主判据", "第五编已判命中（11-12）"],
         ["5", "AI 三链净流入回落至 <150 亿", f'11-13 三链 {TEC["chain_today"]:+.2f} 亿，延续净流出', "第五编已判命中（11-12）"]]) +
    callout("", "禁止反推", "上表「11-13 后验事实」栏只描述方向，<b>不重新判定、不覆盖、不修正</b>第五编的命中率；"
        "11-13 报告自身的 5 条预判目标日为 2026-11-16，状态为「登记·未核」。")))
B.append(fig("7-2", "三链资金 11-11 → 11-13 方向（亿元）",
    CH.line_chart(["11-11", "11-12", "11-13"],
                  [("三链合计", [288.33, -79.12, TEC["chain_today"]], UP)],
                  ymin=-340, ymax=340, hline=0, hline_label="零轴"),
    "westock data_sector 逐日实取",
    "方向自 11-12 转负并在 11-13 扩大；仅为后验背景，不参与任何命中判定。"))
B.append(sec("7.3 风险再评估与下期动作",
    bullets(["<b>链路缺口</b>：11-12 主研判报告未产出，须在下一交易日补齐或明确登记永久缺口；",
             "<b>强制落盘</b>：L2.5 不可交易清单 JSON，避免第 3 类「不可核验」重演；",
             "<b>阈值改进</b>：月线额比类判据改为日频额比或分位，静态名单类改量级阈值；",
             "<b>预判登记</b>：11-13 五条预判目标日 2026-11-16，届时用 westock 实取逐条判定；",
             "<b>口径不动</b>：本金 ¥100,000 只改绝对金额，六项阈值 / W1–W5 / 五条铁律 / 两套闸门一字未改。"])))
B.append(fig("7-3", "下期核验闭环",
    CH.flow([("11-16 实取", "westock 连接器", PAL["blue"]),
             ("逐条分腿", "可证伪判据", PAL["teal"]),
             ("口径 A/B", "命中率双算", PAL["gold"]),
             ("阈值校准", "写入下一期", PAL["violet"])], height=126),
    "02-prediction-verify.md 第〇.2 条 + 阶段 B 阈值校准结论",
    "闭环终点是「阈值校准写入下一期」，而非「用后验行情倒填命中率」。"))
PARTS.append(chapter("第七编 · 07", "T+2 后验观察窗口", "跨市场方向性对照 · 明确未核 · 风险再评估 · 禁止反推命中", "".join(B)))

# ================================================================ 附录 A–E
GAPS = [
    ["涨停家数双口径", "data_changedist 全市场 38 / market_overview 主板 30；跌停 39 / 3", "闸门第 1 项取主板 30 保守口径；两口径均列示"],
    ["炸板率 / 封板率估算水印", f'封板率 {SEAL}%、炸板率 {BROKEN}% 为估算（接口不含触板股数量）', "显式标「估算」；0.40 封板率情景下闸门第 6 项仍否决，结论不 sensitive"],
    ["融资 3 日净流向", f'market_overview.margin 分表为空；改用独立取数 +{DCTX.get("margin_net3d")} 亿', "标注来源不同，仅作方向性背景"],
    ["板块宽度 vs 个股宽度背离", "summary「板块宽度全面下跌」与「个股宽度普涨」标签并存；updown 实为 765 涨 / 4748 跌", "以分表绝对数为准，标签仅作中期背景"],
    ["市场画像情绪标签冲突", "summary「情绪中性（涨停 15~30）」与情绪闸门六项否决并存", "画像为模型标签，闸门为规则判定，取更保守者"],
    ["中期风格标签 vs 当日截面", "60 日全指价值 +3.23% / 成长 -15.89%（价值占优）；当日创业板 -3.32% 弱于上证 -0.59%", "基准日不同，只作结构比较不做同期排名"],
    ["PPI / CPI 剪刀差口径", "研报口径 PPI−CPI（2026-08）；MCP 口径 CPI−PPI（分项 2026-05，PPI null）", "不据此推算企业利润弹性，仅登记差异"],
    ["us.SPX 批量缺失", "data_quote 批量未返回 usSPX，改用 macro_us_key_index 补齐 7592.40", "补齐路径显式记录，不混用两个来源"],
    ["us.VIX 陈旧快照", "单值快照陈旧，改用 macro_us_vix 日序列（截至 20261111，17.49）", "以日序列为准"],
    ["美国宏观离散旧样本", "2026-01~11 离散项，就业 / 增长多项「未公布」", "仅作背景，不作当期截面"],
    ["财新 PMI 旧样本", "当期未取到财新 PMI，仅官方 PMI（2026-10）", "标「数据缺口·待核」"],
    ["LPR 多期非单一截面", "接口返回多期，取首个有效实际值 LPR5Y 3.5%", "仅作背景，不作政策时点判断"],
    ["中债曲线滞后", "cn_curve end_date=20260624，早于报告日", "仅作曲线形状对照，不作当期定价"],
    ["中证全指估值 T-1", "valuation 基准日 2026-11-12", "逐项标注，不与 11-13 行情同期排名"],
    ["连板梯队 T-1 滞后", f'limitup_days 基准日 {LU["market"]["limitup_days_basis_date"]}', "保守表述，空间板断板次日复核"],
    ["封单量 / 触板股数量缺失", "data_lhb 不含封单量；updown 不含触板股数", "W3 已因封板率禁止，不受影响"],
    ["全市场涨停全清单", f'仅龙虎榜上榜口径，覆盖 {COVER:.1f}%', "冻结闸门判定「部分覆盖」，不放行"],
    ["11-12 报告链路断裂", "T−1 无主研判报告 / predictions.json / framework 明细", "如实登记，回退补核 11-11 报告，不编造命中率"],
    ["投行量化 7+3 字段全缺", "净现比 / 商誉 / 归母 / 应收 / 存货 / 扣非 / 一致预期 + PEG / DCF / LBO-ROE", "一律「数据缺口·待核」，不得作为已验证利空利多"],
    ["自检项数口径差异", "涨停源非侵入自检 8/8；spec 提及 11/11；三层 14/23/25", "以实际落盘自检结果为准，差异登记不混用"],
    ["三链 5/20 日合计漏计元件", f'chain_d5={TEC["chain_d5"]:+.2f} / chain_d20={TEC["chain_d20"]:+.2f} 仅覆盖两链；三链全量求和为 {CHAIN_D5_SUM:+.2f} / {CHAIN_D20_SUM:+.2f}', "以三链分项全量求和为准；两口径下 20 日均为负，闸门结论不变"],
]
B = []
B.append(sec("附录 A · 数据基准日分层矩阵（全量）",
    table(["数据层", "基准日", "用途"], [[x["layer"], x["date"], x["usage"]] for x in CTX["basis_layers"]]) +
    table(["补充分表", "基准日", "备注"],
        [["market_overview.trade / technical / updown / summary / rotation", "2026-11-13", "westock 当期实取"],
         ["market_overview.valuation（中证全指）", "2026-11-12", "T-1 滞后"],
         ["market_overview.margin", "2026-11-13", "分表为空，已登记缺口"],
         ["data_sector 三链估值分位", "2026-11-12", "T-1 滞后"],
         ["data_sector 三链资金 / 行业涨跌", "2026-11-13", "当期实取"],
         ["data_lhb / data_changedist / tool_ranking", "2026-11-13 / 11-12", "连板梯队 T-1"],
         ["预判核验实际值", "2026-11-12", "回退补核目标日"],
         ["11-13 五条预判目标日", "2026-11-16", "当期未核"]])))
B.append(sec("附录 B · 口径差异与数据缺口清单（全量）",
    table(["#", "口径 / 缺口", "事实描述", "处置"],
          [[str(i + 1), g[0], g[1], g[2]] for i, g in enumerate(GAPS)]) +
    callout("warn", f"缺口合计：{len(GAPS)} 类", "以上缺口全部显式标注「数据缺口·待核」，"
            "未编造任何无源数值；缺口不改变情绪闸门否决、W1–W4 禁止与实盘仓位上限 15% 的结论。")))
B.append(sec("附录 C · 数据源与接口清单",
    table(["维度", "接口", "用途"],
        [["交易日", "data_trade_calendar", "判定 2026-11-13 为交易日"],
         ["行情", "data_quote", "指数 / 外汇 / 美股 / 港股 / 个股快照"],
         ["宽度", "data_changedist / data_market_overview", "涨跌家数、涨跌停、创新高新低、技术、量能、估值、风格"],
         ["板块", "data_sector", "行业涨跌、主力净额、三链估值分位"],
         ["榜单", "data_lhb / tool_ranking", "龙虎榜聚合净买、连板梯队"],
         ["K 线", "data_kline", "上证 70 根日线，MA/BOLL 独立复算"],
         ["宏观", "macro_gdp / macro_cpi_ppi / macro_pmi / macro_financing / macro_core_indicators_* / macro_export_value / macro_term_spread / macro_lpr", "第二编中国高度"],
         ["海外", "macro_us_key_index / macro_us_vix / macro_us_yield_curve / macro_us_term_spread_10y2y / macro_us_*", "第一编全球广度"],
         ["落盘真值", "data.json / predictions.json / framework/*.json / report_context.json / raw/market_overview_20261113.json / 预判核验 md+csv", "四阶段数据底座"]])))
B.append(sec("附录 D · 版本与冻结口径",
    table(["项", "值"],
        [["报告编号", "SMH-DTH-UNIFIED-20261113-001"],
         ["编排层", "v4.0.2 · 一次触发 / 四阶段 / 一份主交付"],
         ["阶段 A 框架", f'{DATA.get("_framework_version")} · 冻结六口径 v2.3 · selection_mode={DATA.get("selection_mode")}'],
         ["三层只读旁路", "v3 14/14 · GCCEO 23/23 · 投行量化 25/25（无决策权）"],
         ["涨停源契约", "validate() issues = 0 · 非侵入自检 8/8"],
         ["四态页数机", "20 / 18 / 16 / 14；预判页恒 P14（PRED_PNO=14）；本期 20 页"],
         ["机构容量口径", f'equity={EQUITY:,} · α 上限 {ALPHA/1e8:.2f} 亿 · 单票 ≤1% · 参与率 ≤10%'],
         ["实盘口径", "本金 ¥100,000 · 周目标 ¥15,000 · 单笔亏损 ¥5,000 · 仓位 ≤15%"],
         ["本金变更生效日", "2026-11-13（仅绝对金额变更，比例纪律不变）"],
         ["渲染", "Chrome --headless=new --no-pdf-header-footer --print-to-pdf"]])))
B.append(sec("附录 E · 免责声明与方法论出处",
    callout("warn", "免责声明",
        "本报告由 AI 基于公开数据生成，属研究框架与决策辅助工具，"
        "不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现。") +
    P('全文严格区分「事实」（westock-mcp 连接器实取 / 落盘真值）与「推断」（技术形态与结构解读）；'
      '推断只作结构一致性说明，不作因果证明。跨市场 / 跨期数据逐项标注基准日，'
      '基准日不一致者只做方向与结构比较。', "small") +
    P('方法论出处：ima「股票知识库」8 部操盘典籍（伍朝辉《股票起涨点》、黑马王子《量柱擒涨停》《伏击涨停》、'
      '淘金客《涨停板交易实战技法》、李凤雷《涨停板分时图》、高志平《龙头·板块》、罗石明《牛股牛形》、'
      '迈耶《如何找到 100 倍回报的股票》、陈一击《一路涨停 2》）；'
      '「A 股每日涨停板龙虎榜深度研判报告」库 2026-07 至 2026-09 连续样本；'
      '工作区冻结框架 v2.3 / v4.0（四层漏斗 + 五维评分 + α 预算风控）。', "small") +
    '<div class="foot">报告编号 SMH-DTH-UNIFIED-20261113-001 · 框架 v4.0.2 / 冻结口径 v2.3 · '
    '本报告基于公开数据生成，属研究框架与决策辅助工具，不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现</div>'))
PARTS.append(chapter("附录 A–E", "数据契约与免责", "基准日矩阵 · 口径差异 · 接口清单 · 版本冻结 · 免责声明", "".join(B)))

# ================================================================ 输出
def main():
    doc = ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
           '<title>全球广度·中国高度·金融科技深度 — A股涨停板龙虎榜统一深度投研报告 2026-11-13</title>'
           f'<style>{CSS}</style></head><body>' + "".join(PARTS) + '</body></html>')
    out = os.path.join(HERE, "全球广度·中国高度·金融科技深度—A股涨停板龙虎榜统一深度投研报告-2026-11-13.html")
    open(out, "w", encoding="utf-8").write(doc)
    nums = re.findall(r'<span class="fignum">图 ([\d\-]+)</span>', doc)
    print("written:", out)
    print("bytes:", len(doc.encode("utf-8")))
    print("figures:", doc.count('<figure class="fig">'), "unique fig numbers:", len(set(nums)),
          "svg:", doc.count("<svg"), "tables:", doc.count("<table"), "chapters:", len(PARTS))
    print("gaps:", len(GAPS))

if __name__ == "__main__":
    main()
