# -*- coding: utf-8 -*-
"""阶段 C · 五大战法作战指令（v4.0.2 / 2026-11-13）
数据源：当期 westock-mcp 实取 + 阶段 A data.json 落盘真值；0 外部依赖单文件 HTML。
本金口径：¥100,000（2026-11-13 生效），比例纪律一字未改。
"""
import json, os, sys, html
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "unified"))
import charts as C

D = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
MO = json.load(open(os.path.join(ROOT, "unified", "raw", "market_overview_20261113.json"), encoding="utf-8"))
LU = D["limitup"]
CTX = D["context"]
UP, DOWN, PAL = C.UP, C.DOWN, C.PAL

def tab(p):
    """解析 cache 下的 markdown 表格 -> list[dict]"""
    import re, pathlib
    rows, head = [], None
    for line in pathlib.Path(os.path.join(ROOT, "cache", p)).read_text(encoding="utf-8").splitlines():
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
                              "pct": float(r.get("changePct") or 0),
                              "buy": float(r.get("buyAmount") or 0),
                              "sell": float(r.get("sellAmount") or 0)})
    a["net"] += net
NET = sorted(AGG.items(), key=lambda kv: -kv[1]["net"])
TOPUP = [r for r in IND if float(r["mainNetInflow"]) > 0][:10]
TOPDN = sorted(IND, key=lambda r: float(r["changePct"]))[:12]

T = MO["trade"]; U = MO["updown"]; TECH = MO["technical"]; IV = MO["interval"]
LIMITUP_MO = U["CNT_REACH_UPLIMIT"]          # 30 主板口径
LIMITUP_CD = 38                               # changedist 全市场口径
DOWN_CD = 39
UP_RATIO = U["RATIO_UP"]                      # 13.71%
SEAL = 4.8                                    # 封板率（估算，见缺口）
BROKEN = 95.2
HEIGHT = 5

GATE = [
    ("涨停家数", f"{LIMITUP_MO} 家（主板口径；全市场 {LIMITUP_CD}）", "≥ 40", f"{LIMITUP_MO/40*100:.0f}%", "否决"),
    ("上涨家数占比", f"{UP_RATIO}%", "≥ 40%", f"{UP_RATIO/40*100:.0f}%", "否决（低于阈值 50%）"),
    ("涨停 / 上涨家数", f"{LIMITUP_MO/U['CNT_RED']*100:.2f}%", "≥ 10%", f"{LIMITUP_MO/U['CNT_RED']*100/10*100:.0f}%", "否决"),
    ("涨停 / 创5日新低", f"{LIMITUP_MO/U['CNT_LOW5']:.4f}", "≥ 0.20", f"{LIMITUP_MO/U['CNT_LOW5']/0.2*100:.1f}%", "否决"),
    ("创5日新高 / 新低", f"{U['CNT_HIGH5']/U['CNT_LOW5']:.3f}", "≥ 1.0", f"{U['CNT_HIGH5']/U['CNT_LOW5']*100:.1f}%", "否决"),
    ("封板率", f"{SEAL}%（估算）", "≥ 60%", f"{SEAL/60*100:.0f}%", "否决"),
]

CSS = r"""
@page{size:A4;margin:14mm 13mm 16mm}
*{box-sizing:border-box}html,body{margin:0;padding:0;background:#fff}
body{font-family:-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",Arial,sans-serif;
 color:#0B2545;font-size:10pt;line-height:1.7;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.ch{page-break-before:always;padding-top:2mm}.ch.first{page-break-before:avoid}
h1,h2,h3,h4{page-break-after:avoid;margin:0}
.chhead{border-bottom:2.5px solid #0B2545;padding-bottom:3mm;margin-bottom:5mm}
.chhead .n{font-size:9pt;letter-spacing:.2em;color:#C9A227;font-weight:700}
.chhead h1{font-size:18pt;margin-top:1.5mm}
h2.sec{font-size:13pt;margin:7mm 0 2.5mm;padding-left:3mm;border-left:4px solid #C9A227}
h3.sub{font-size:10.6pt;margin:5mm 0 1.5mm;color:#13315C}
p{margin:0 0 2.5mm;text-align:justify}
table{width:100%;border-collapse:collapse;margin:2.5mm 0 4mm;font-size:8.8pt}
th{background:#0B2545;color:#fff;text-align:left;padding:1.8mm 2.2mm;font-weight:600}
td{border-bottom:1px solid #E2E8F0;padding:1.6mm 2.2mm;vertical-align:top;line-height:1.5}
tr:nth-child(even) td{background:#F8FAFC}tr{break-inside:avoid}
thead{display:table-header-group}
figure,.callout,.kpirow,.verdict{break-inside:avoid}
.verdict{background:#0B2545;color:#fff;padding:5mm 6mm;margin:4mm 0 6mm;font-size:11.5pt;line-height:1.6}
.verdict b{color:#FFD966}
.callout{border-left:4px solid #1D4E89;background:#F2F6FB;padding:2.5mm 3.5mm;margin:3mm 0;font-size:9.4pt}
.callout.warn{border-left-color:#C1272D;background:#FDF3F3}
.callout.gold{border-left-color:#C9A227;background:#FCF8EA}
.kpirow{display:flex;gap:2.5mm;margin:3mm 0 4mm;flex-wrap:wrap}
.kpi{flex:1 1 0;min-width:28mm;border:1px solid #D9E2EC;border-top:3px solid #1D4E89;padding:2.5mm}
.kpi .k{font-size:8.2pt;color:#64748B}.kpi .v{font-size:14pt;font-weight:700;margin:.8mm 0}
.kpi .s{font-size:8pt;color:#64748B}.kpi.r{border-top-color:#C1272D}.kpi.r .v{color:#C1272D}
.kpi.g{border-top-color:#1E8449}.kpi.g .v{color:#1E8449}
.fig{margin:3mm 0 5mm;border:1px solid #D9E2EC;padding:2.5mm 3mm;background:#fff}
.fig figcaption{font-size:9.8pt;font-weight:700;margin-bottom:2mm}
.fignum{display:inline-block;background:#0B2545;color:#fff;font-size:7.8pt;padding:.3mm 2mm;margin-right:2mm}
.figsrc{font-size:8pt;color:#64748B;border-top:1px dotted #D9E2EC;padding-top:1.5mm;margin-top:1.2mm}
.fignote{font-size:8.4pt;color:#13315C;background:#F7F3E9;padding:1.5mm 2.2mm;margin-top:1.5mm}
.red{color:#C1272D;font-weight:700}.green{color:#1E8449;font-weight:700}.gold{color:#9A7A15;font-weight:700}
.small{font-size:8.4pt;color:#64748B}
.cover{min-height:240mm;padding-top:18mm}
.cover .rule{height:5px;background:linear-gradient(90deg,#0B2545,#1D4E89 50%,#C9A227);margin-bottom:14mm}
.cover h1{font-size:28pt;line-height:1.3;margin:6mm 0 3mm}
.cover h2{font-size:14pt;color:#1D4E89;font-weight:500;margin-bottom:10mm}
.cover .meta{border-top:1px solid #D9E2EC;border-bottom:1px solid #D9E2EC;padding:4mm 0;margin:6mm 0;font-size:9pt;color:#475569}
.foot{border-top:1px solid #D9E2EC;margin-top:6mm;padding-top:2.5mm;font-size:8pt;color:#64748B}
"""

def esc(s):
    return html.escape(str(s), quote=False)

def ch(num, title, body, first=False):
    return (f'<div class="ch{" first" if first else ""}"><div class="chhead">'
            f'<div class="n">{esc(num)}</div><h1>{esc(title)}</h1></div>{body}</div>')

def sec(t, body=""):
    return f'<h2 class="sec">{esc(t)}</h2>{body}'

def tbl(head, rows):
    h = "".join(f"<th>{esc(x)}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"

def fig(n, title, svg, src, note=""):
    return (f'<figure class="fig"><figcaption><span class="fignum">图 {n}</span>{esc(title)}</figcaption>'
            f'<div>{svg}</div><div class="figsrc">资料来源：{esc(src)}</div>'
            f'<div class="fignote">{note}</div></figure>')

def co(kind, title, body):
    return f'<div class="callout {kind}"><b>{esc(title)}</b><br>{body}</div>'

def kpis(items):
    s = ""
    for k, v, sub, cls in items:
        s += (f'<div class="kpi {cls}"><div class="k">{esc(k)}</div><div class="v">{esc(v)}</div>'
              f'<div class="s">{esc(sub)}</div></div>')
    return f'<div class="kpirow">{s}</div>'

P = []
# ---------------------------------------------------------------- 00 封面 + 执行摘要
P.append(ch("00 · EXECUTIVE SUMMARY", "五大战法作战指令 · 2026-11-13", f"""
<div class="cover">
 <div class="rule"></div>
 <div class="small" style="letter-spacing:.25em;color:#C9A227;font-weight:700">SMH-DTH-WZ-20261113-001</div>
 <h1>涨停板龙虎榜深度研判报告<br>五大战法作战指令版</h1>
 <h2>情绪闸门 · W1–W5 定级 · 次日三档预案 · 10 万元实盘纪律</h2>
 <div class="meta"><b>报告日</b> 2026-11-13（周五 · 交易日）　<b>数据基准日</b> 2026-11-13 收盘（部分接口 T-1 已标注）
 　<b>框架</b> v4.0.2 / 阶段 C　<b>本金</b> ¥100,000　<b>数据源</b> 腾讯自选股 westock-mcp</div>
 <div class="verdict"><b>一句话定性：</b>广度崩塌 · 冰点日 —— 涨停 {LIMITUP_CD} / 跌停 {DOWN_CD}，上涨占比 {UP_RATIO}%，
 封板率约 {SEAL}%；情绪闸门六项<b>全数否决</b>，W1–W4 全面禁止，仅 W5 分批观察；
 总仓位上限 <b>15%（¥15,000）</b>，条件 C 已满足，预备降至 <b>0%</b>。</div>
 {kpis([("上证指数", "3634.35", "-0.59% · 收于全天最低附近", "g"),
        ("两市成交", "16,556.68 亿", "较上日 -2,764.14 亿", "g"),
        ("涨 / 跌家数", "765 / 4748", f"上涨占比 {UP_RATIO}%", "r"),
        ("涨停 / 跌停", f"{LIMITUP_CD} / {DOWN_CD}", "主板口径 30 / 3", "r")])}
 <p><b>三句话看懂今天：</b>① 指数层面跌幅有限（上证 -0.59%）但个股层面近乎全面杀跌（跌 4748 / 涨 765），
 属于典型的<b>指数钝化、广度崩塌</b>；② 主线仅影视院线（+3.50%、主力 +13.54 亿）与白酒Ⅱ（+1.81%、+8.71 亿）局部逆势，
 AI 硬件三链合计 <b>-276.97 亿</b> 领跌，抛压集中在科技链；③ 连板高度虽抬到 5 板、融资 3 日净流向 +5.82 亿，
 但炸板率 {BROKEN}%、封板率 {SEAL}% 与涨停/跌停比 0.97 表明<b>赚钱效应已枯竭</b>，不构成加仓依据。</p>
 <p class="small">本报告为阶段 C 内部留档，不并列为主交付；统一深度投研报告第六编承载其完整结论。
 7 亿机构容量口径（α 上限 2.10 亿）仅属阶段 A 参考，与本报告 10 万元实盘纪律分层隔离。</p>
</div>
""", first=True))

# ---------------------------------------------------------------- 01 市场全景
idxrows = []
for k, nm in [("SZZS", "上证指数"), ("SZCZ", "深证成指"), ("CYBZ", "创业板指")]:
    x = T[k]
    near = "是" if abs(x["close"] - x["low"]) < (x["high"] - x["low"]) * 0.15 else "否"
    idxrows.append([nm, f'{x["close"]:.2f}', f'{x["pct"]:+.2f}%', f'{x["open"]:.2f}',
                    f'{x["high"]:.2f}', f'{x["low"]:.2f}', near])
ma_items = [(n, round((T["SZZS"]["close"] / TECH[k] - 1) * 100, 2))
            for n, k in [("MA5", "MA5"), ("MA10", "MA10"), ("MA20", "MA20"),
                         ("MA60", "MA60"), ("MA120", "MA120"), ("MA250", "MA250")]]
vol_items = [(n, T[f"ratio_{n}"]) for n in ["5d", "10d", "20d", "60d", "120d", "250d"]]
vol_lbl = {"5d": "5 日均量比", "10d": "10 日均量比", "20d": "20 日均量比",
           "60d": "60 日均量比", "120d": "120 日均量比", "250d": "250 日均量比"}
P.append(ch("01 · 市场全景", "指数、量能与技术结构", 
    sec("1.1 三大指数（含是否收于全天最低）", tbl(
        ["指数", "收盘", "涨跌", "今开", "最高", "最低", "收于最低附近"], idxrows) +
        fig("1-1", "上证相对各均线偏离（%）", C.bar_h(ma_items, unit="%", row_h=25),
            "westock data_market_overview(type=all, technical) 2026-11-13",
            f'收盘 3634.35 低于 MA5/10/20/60/120/250 全部均线，均线空头排列；BOLL 下轨 {TECH["BOLL_LOWER"]:.2f}、中轨 {TECH["BOLL_MID"]:.2f}、上轨 {TECH["BOLL_UPPER"]:.2f}。'
        f'<p>技术面：MACD 值 {TECH["MACD"]:.2f}、DIF {TECH["DIF"]:.2f} / DEA {TECH["DEA"]:.2f}（DIF 在 DEA 上方但均为负值，属<b>零轴下方弱金叉</b>）；'
        f'RSI6 {TECH["RSI6"]:.2f} / RSI12 {TECH["RSI12"]:.2f} / RSI24 {TECH["RSI24"]:.2f} 全数低于 50；'
        f'KDJ K {TECH["KDJ_K"]:.2f} / D {TECH["KDJ_D"]:.2f} / J {TECH["KDJ_J"]:.2f}。'
        f'52 周区间：上证 {IV["low52"]["SZZS"]:.2f}–{IV["high52"]["SZZS"]:.2f}，'
        f'创业板 {IV["low52"]["CYBZ"]:.2f}–{IV["high52"]["CYBZ"]:.2f}（现价距 52 周低点仅 '
        f'{(T["CYBZ"]["close"]/IV["low52"]["CYBZ"]-1)*100:.1f}%）。</p>') +
    sec("1.2 量能：5 / 10 / 20 / 60 / 120 / 250 日均量比", 
        fig("1-2", "成交额相对各周期均值（%）", C.bar_h([(vol_lbl[n], v) for n, v in vol_items], unit="%", row_h=25),
            "westock data_market_overview(type=all, trade) 2026-11-13",
            "当日 16,556.68 亿；5 日 100.33% / 20 日 99.47% 属「缩量震荡」，但 120 日仅 71.15%、250 日 70.73%，中期量能显著萎缩。")) +
    sec("1.3 区间涨跌（方向一致、幅度分化）",
        tbl(["指数", "5 日", "20 日", "60 日", "250 日"],
            [[nm] + [f'{IV[f"chg{p}d"][k]:+.2f}%' for p in [5, 20, 60, 250]]
             for k, nm in [("SZZS", "上证指数"), ("SZCZ", "深证成指"), ("CYBZ", "创业板指")]]) +
        co("", "事实与推断分界", "「指数收于全天最低附近」「均线空头排列」为连接器实取事实；「指数钝化、广度崩塌」为结构一致性推断，不作因果证明。")))))

# ---------------------------------------------------------------- 02 情绪闸门
gaterows = [[n, v, th, ratio, f'<span class="red">{r}</span>'] for n, v, th, ratio, r in GATE]
P.append(ch("02 · SENTIMENT GATE", "情绪闸门判定（一票否决制）",
    sec("2.1 六项健康阈值逐行判定（基准日 2026-11-13）", tbl(
        ["指标", "当日实际值", "健康阈值", "达阈值比例", "判定"], gaterows) +
        fig("2-1", "情绪闸门六项达阈值比例（%）",
            C.bar_h([(n, float(r.strip("%"))) for (n, _, _, r, _) in GATE
                     if r.replace("%", "").replace(".", "").isdigit()], unit="%", row_h=26, band=(0, 100)),
            "westock data_changedist + data_market_overview(updown) 2026-11-13；封板率为估算",
            "六项全部低于健康阈值，其中 5 项低于阈值的 50%，触发一票否决；情绪周期定位「退潮末期 / 冰点前夜」。")) +
    sec("2.2 分母失真规则（独立判定）",
        co("warn", "分母失真：未触发，但主板口径贴近边界",
           f'全市场口径（data_changedist）涨停 {LIMITUP_CD} / 跌停 {DOWN_CD} = <b>0.97</b>，远未 &gt;10；'
           f'主板口径（market_overview.updown）涨停 {LIMITUP_MO} / 跌停 {U["CNT_REACH_DNLIMIT"]} = <b>10.00</b>，'
           f'恰在边界但未 &gt;10，<b>不触发失真标注</b>。按纪律，该比值在任何口径下均<b>不作为情绪达标依据</b>；'
           f'两套口径差异已写入统一报告附录 B。') +
        co("gold", "四绝对数交叉验证（不使用比值）",
           f'涨停 {LIMITUP_CD} 家、上涨 {U["CNT_RED"]} 家、下跌 {U["CNT_GREEN"]} 家、创 5 日新低 {U["CNT_LOW5"]} 家'
           f'（创 5 日新高仅 {U["CNT_HIGH5"]} 家，新低/新高 <b>{U["CNT_LOW5"]/U["CNT_HIGH5"]:.2f} 倍</b>）。'
           f'绝对数一致指向广度崩塌，不依赖任何可能被分母扭曲的比值。') +
        co("", "情绪周期定位与仓位上限",
           "闸门否决 → 「退潮末期 / 冰点前夜」→ <b>总仓位上限 15%（¥15,000）</b>。"
           "条件 C（上涨占比 &lt;15%）今日已满足 → 概率倾向偏空，预备降至 0%。"))))

# ---------------------------------------------------------------- 03 宽度与风格
hi_lo = [("5 日", 524, 3406), ("10 日", 438, 722), ("20 日", 243, 393),
         ("60 日", 83, 345), ("120 日", 53, 203), ("250 日", 28, 178)]
P.append(ch("03 · BREADTH & STYLE", "市场宽度与风格结构",
    sec("3.1 新高 / 新低分布（2026-11-13 实取）",
        tbl(["周期", "创新高", "创新低", "新低 / 新高倍数", "结构判读"],
            [[n, str(h), str(l), f"{l/h:.2f}×", "空头占优" if l > h else "多头占优"] for n, h, l in hi_lo]) +
        fig("3-1", "各周期创新高 / 创新低家数", C.grouped_bars(
            [n for n, _, _ in hi_lo],
            [("创新高", [h for _, h, _ in hi_lo], PAL["blue"]),
             ("创新低", [l for _, _, l in hi_lo], UP)], unit="家"),
            "westock data_market_overview(type=all, updown) 2026-11-13",
            "5 日新低 3406 家 vs 新高 524 家 = 6.50 倍；全周期新低均显著多于新高，宽度呈系统性破坏。")) +
    sec("3.2 风格轮动与估值分位",
        tbl(["指数", "5 日", "20 日", "60 日", "250 日"],
            [[nm] + [f'{MO["rotation"][k][f"d{p}"]:+.2f}%' for p in [5, 20, 60, 250]]
             for k, nm in [("HS300", "沪深300"), ("ZZ1000", "中证1000"),
                           ("QZCZ", "全指成长"), ("QZJZ", "全指价值")]]) +
        f'<p>中证全指估值（基准日 <b>2026-11-12</b>）：PE_TTM {MO["valuation"]["PE_TTM"]}、'
        f'PB {MO["valuation"]["PB_LF"]}、PS {MO["valuation"]["PS_TTM"]}、股息率 {MO["valuation"]["DIV_TTM"]}%；'
        f'PE 分位 3 年 {MO["valuation"]["PE_PCT_3Y"]}% / 5 年 {MO["valuation"]["PE_PCT_5Y"]}% / '
        f'10 年 {MO["valuation"]["PE_PCT_10Y"]}%。市场画像给出「价值占优」标签，但当日创业板 -3.32% 远弱于上证 -0.59%，'
        f'属<b>中期标签与当日截面的方向差异</b>，基准日不同，只做结构比较不做同期强弱排名。</p>' +
        co("warn", "口径冲突提示", "市场画像 summary 给出「个股宽度：普涨（创新高&gt;200只）」「情绪中性」，"
           "与 updown 分表的 765 涨 / 4748 跌、13.71% 上涨占比直接冲突。本阶段以<b>分表绝对数</b>为准，"
           "画像标签仅作中期背景，不作为当日闸门依据。"))))

# ---------------------------------------------------------------- 04 板块结构
up_rows = [[r["name"], f'{float(r["changePct"]):+.2f}%',
            f'{float(r["mainNetInflow"])/1e4:+.2f} 亿', r["leader"]] for r in TOPUP[:10]]
dn_rows = [[r["name"], f'{float(r["changePct"]):+.2f}%',
            f'{float(r["mainNetInflow"])/1e4:+.2f} 亿'] for r in TOPDN]
neg = [float(r["mainNetInflow"]) / 1e4 for r in IND if float(r["mainNetInflow"]) < 0]
P.append(ch("04 · SECTOR STRUCTURE", "板块结构与抛压主体",
    sec("4.1 领涨 TOP10（含龙头与主力净额）", tbl(["板块", "涨跌", "主力净额", "龙头股"], up_rows) +
        fig("4-1", "领涨板块主力净额 TOP10（亿元）",
            C.bar_h([(r["name"], round(float(r["mainNetInflow"]) / 1e4, 2)) for r in TOPUP[:10]],
                    unit="亿", row_h=25),
            "westock data_sector(mode=ranking, kind=industry, type=changePct/mainNetInflow) 2026-11-13",
            "影视院线 +13.54 亿居首、白酒Ⅱ +8.71 亿次之；领涨主线集中在消费与传媒，非科技链。")) +
    sec("4.2 领跌 TOP12 与抛压量化", tbl(["板块", "涨跌", "主力净额"], dn_rows) +
        fig("4-2", "领跌板块当日涨跌幅（%）",
            C.bar_h([(r["name"], round(float(r["changePct"]), 2)) for r in TOPDN[:10]],
                    unit="%", row_h=25),
            "westock data_sector 2026-11-13",
            f'净流出板块 {len(neg)} 个、合计 {sum(neg):.2f} 亿；元件 -8.55% / -102.79 亿与通信设备 -6.29% / -97.74 亿'
            f'构成抛压主体，AI 硬件三链合计 -276.97 亿。')) +
    co("warn", "抛压主体结论", "抛压集中在 AI 硬件（元件 / 通信设备 / 半导体）与电子化学品、玻璃玻纤等上游材料，"
       "而非全市场均匀失血；这一结构与阶段 A 预判第 4 条「三链资金延续净流出」的形成逻辑一致。")))

# ---------------------------------------------------------------- 05 龙虎榜
buys = [[a["name"], c, f'{a["pct"]:+.2f}%', f'{a["net"]/1e8:+.2f} 亿',
         f'{a["buy"]/max(a["sell"],1):.2f}'] for c, a in NET[:15]]
sells = [[a["name"], c, f'{a["pct"]:+.2f}%', f'{a["net"]/1e8:+.2f} 亿'] for c, a in NET[-10:]]
P.append(ch("05 · DRAGON-TIGER", "龙虎榜深度解析",
    sec("5.1 净买入 TOP15（按个股聚合，买卖比）", tbl(["名称", "代码", "涨跌", "聚合净买", "买卖比"], buys) +
        fig("5-1", "龙虎榜净买 TOP10（亿元）",
            C.bar_h([(a["name"], round(a["net"] / 1e8, 2)) for _, a in NET[:10]], unit="亿", row_h=25),
            "westock data_lhb(2026-11-13) 按个股代码聚合净买（同一标的多上榜原因合并）",
            "文投控股 +4.19 亿居首（两条上榜记录合并 +4.6778 −0.4835）；旋极信息 +2.40 亿但涨幅 17.58% 未达创业板涨停阈值，按冻结闸门单列观察。")) +
    sec("5.2 净卖出 TOP10", tbl(["名称", "代码", "涨跌", "聚合净卖"], sells) +
        fig("5-2", "龙虎榜净卖 TOP8（亿元）",
            C.bar_h([(a["name"], round(a["net"] / 1e8, 2)) for _, a in NET[-8:]], unit="亿", row_h=25),
            "westock data_lhb(2026-11-13) 按个股聚合",
            "净卖前列以跌停股（澳洋健康 -10.06%、襄阳轴承 -9.98%、福建水泥 -10.01%）与高位准涨停股（华是科技 +15.31% / -1.10 亿）为主。")) +
    sec("5.3 关键分歧股（危险信号 ①：涨停即派发）",
        tbl(["名称", "代码", "涨幅", "聚合净买", "处置"],
            [[x["name"], x["code"], f'{x["change_pct"]:+.2f}%', f'{x["net_buy_yi"]:+.4f} 亿',
              '<span class="red">一律不接力</span>'] for x in LU["divergence"]]) +
        co("warn", "背离池（冻结闸门输出）",
           "广百股份 +9.94% / -0.2118 亿、好当家 +10.08% / -0.0159 亿均为「涨停但龙虎榜净卖出」，"
           "对应「对倒出货 / 涨停即派发」特征，与 07 节 W4 禁止条件直接联动。"))))

# ---------------------------------------------------------------- 06 W1-W5
W = [
    ["W1 起涨点伏击", "🚫 全面禁止", f'收盘 3634.35 低于 MA5 {TECH["MA5"]:.2f} / MA10 {TECH["MA10"]:.2f} / MA20 {TECH["MA20"]:.2f} / MA60 {TECH["MA60"]:.2f} 全部均线；按标准应「降级为只建观察池不建仓」，结合闸门否决进一步全面禁止。', "无", "0%"],
    ["W2 盘中半路", "🚫 全面禁止", f'上涨占比 {UP_RATIO}% &lt; 25%，且上证收于全天最低附近（收 3634.35 / 低 3623.84）；两条禁止条件同时成立。', "无", "0%"],
    ["W3 尾盘打板", "🚫 全面禁止", f'封板率约 {SEAL}%（估算）远低于可操作水平；净买第一文投控股买卖比与开板次数无封单量字段【缺口】，且无板块内第二只跟涨确认。', "无", "0%"],
    ["W4 连板龙头", "🚫 全面禁止", f'无主线：影视院线涨停不足 5 只，不满足「集体性」；且出现「涨停即派发」2 只（广百股份、好当家），空间板 {HEIGHT} 板但炸板率 {BROKEN}%。', "无", "0%"],
    ["W5 十倍趋势股", "⚠️ 降级执行", "与短线情绪无关，允许分 4 批（每批 25%）建立观察仓；但三链 PE 分位偏高（半导体 PB 分位 94.24%、PS 分位 94.94%），须逐批下移买入位。", "仅观察池，不实际建仓", "≤15%（受闸门约束）"],
]
P.append(ch("06 · FIVE TACTICS", "五大战法定级与候选门槛",
    sec("6.1 W1–W5 定级总表", tbl(["战法", "定级", "判定依据（引用当日真值）", "候选标的", "仓位上限"], W) +
        fig("6-1", "五大战法可执行度评分（0=禁止 / 1=降级 / 2=正常）",
            C.bar_h([("W1 起涨点", 0), ("W2 盘中半路", 0), ("W3 尾盘打板", 0),
                     ("W4 连板龙头", 0), ("W5 十倍趋势", 1)], unit="级", row_h=27, band=(0, 2)),
            "03-tactics.md 第六节标准 + 当日 westock 实取",
            "W1–W4 全部禁止，W5 降级为观察池；无任何战法达到「正常执行」等级。")) +
    sec("6.2 候选标的硬性门槛（同时满足两条）",
        co("", "门槛① 龙虎榜净买入为正；门槛② 所属板块当日涨跌为正且板块主力净流入为正",
           f'阶段 A 涨停源主池 {len(LU["pool"])} 只全部满足门槛①；逐只核对门槛②时，仅影视院线（+3.50% / +13.54 亿）、'
           f'白酒Ⅱ（+1.81% / +8.71 亿）、养殖业（+2.35% / +1.60 亿）等少数板块为正。'
           f'但<b>情绪闸门一票否决优先于个股门槛</b>，故本报告不输出任何建仓候选，仅保留观察名单。') +
        tbl(["观察名单", "代码", "涨幅", "聚合净买", "所属主线 / 状态"],
            [[x["name"], x["code"], f'{x["change_pct"]:+.2f}%', f'{x["net_buy_yi"]:+.4f} 亿', "影视院线 / 待次日量价确认"]
             for x in LU["pool"][:8]])) +
    sec("6.3 三类危险信号",
        tbl(["信号", "当日证据", "联动处置"],
            [["① 涨停即派发", "广百股份 +9.94% / -0.2118 亿；好当家 +10.08% / -0.0159 亿", "一律不接力，W4 直接禁止"],
             ["② 空间板断板", f'最高标 {HEIGHT} 板；炸板率 {BROKEN}%、连板率 28.95%，连板梯队接口基准日 2026-11-12（T-1 滞后）【缺口】', "W4 禁止；断板确认需次日复核"],
             ["③ 无主线", "领涨板块分散于影视院线 / 白色家电 / 养殖业 / 白酒 / 银行 / 煤炭，无一板块涨停 ≥5 只", "W4 禁止"]])) +
    co("gold", "GCCEO / 投行量化只读旁路声明",
       "阶段 A 三层旁路（v3 14/14、GCCEO 23/23、投行量化 25/25）仅输出风险提问、叙事脚手架与缺口台账："
       "净现比 / 商誉 / 归母 / 一致预期 / DCF / LBO / ROE 全部标「数据缺口·待核」，"
       "<b>无剔除权、无打分权、无仓位上调权</b>，缺口项不得当作已验证利空或利多。")))

# ---------------------------------------------------------------- 07 次日三档
KEY = f'MA5 {TECH["MA5"]:.2f} / MA10 {TECH["MA10"]:.2f} / MA20 {TECH["MA20"]:.2f} / BOLL 下轨 {TECH["BOLL_LOWER"]:.2f} / 52 周低 {IV["low52"]["SZZS"]:.2f}'
P.append(ch("07 · NEXT-DAY PLAYBOOK", "次日三档预案（机械执行）",
    sec("7.1 关键位与三档触发条件", 
        co("", "关键位（全部来自当日实取）", KEY + f'；52 周高 {IV["high52"]["SZZS"]:.2f}。') +
        tbl(["档位", "触发条件", "总仓位上限", "可恢复战法"],
            [["A 情绪修复", "指数高开站上 MA5 且 涨停 >60 且 上涨占比 >40%", "30%（¥30,000）", "W1/W2/W3"],
             ["B 震荡过渡", "指数平开不破关键支撑 且 涨停 30–60 且 上涨占比 20–40%", "15%（¥15,000）", "仅 W5"],
             ["C 加速下行", f'指数破关键支撑 或 涨停 <30 或 上涨占比 <15%（<b>今日 {UP_RATIO}% 已满足</b>）', "0%", "全面空仓"]]) +
        fig("7-1", "次日三档条件链路", C.flow([
            ("竞价观察", "涨停 / 占比 / MA5", PAL["blue"]),
            ("条件 A", "修复 → 30%", PAL["teal"]),
            ("条件 B", "震荡 → 15%", PAL["gold"]),
            ("条件 C", "下行 → 0%", UP)], height=126),
            "03-tactics.md 第八节；关键位取 westock 当日 technical / interval",
            "今日已落在条件 C 边界内，概率倾向偏空；三档为机械触发，不因主观判断提前切换。")) +
        sec("7.2 概率倾向与背离处理",
            "<p>概率倾向：<b>条件 C &gt; 条件 B &gt; 条件 A</b>。理由：上涨占比 13.71% 已低于 C 档 15% 阈值，"
                 "创 5 日新低 3406 家、跌停 39 家，且 AI 三链单日净流出 276.97 亿未见衰竭；"
                 "若无隔夜外部风险偏好显著修复，次日直接跳到 A 档需要涨停家数翻倍以上，属小概率。</p>"
                 "<p>KDJ（K 59.84 / D 62.41 / J 54.70）与 MACD 零轴下方弱金叉并存，"
                 "按纪律「反弹不等于反转」：<b>反弹日只做 T+0 兑现，不做加仓</b>。</p>")))

# ---------------------------------------------------------------- 08 风控
P.append(ch("08 · RISK & DISCIPLINE", "风控与 10 万元实盘纪律",
    sec("8.1 本金口径变更记录（2026-11-13 生效）",
        co("gold", "本金由 ¥7,000 → ¥100,000；只改绝对金额，不改任何比例纪律与判定结论",
           "实盘本金 <b>¥100,000</b>；周度目标 15% = <b>¥15,000</b>（原 ¥1,050）；"
           "单笔最大亏损 5% = <b>¥5,000</b>（原 ¥350）；曾设 28.6% 目标 = ¥28,600（原 ¥2,000，已下修）；"
           "本期总仓位上限 15% = <b>¥15,000</b>。<b>不变项</b>：情绪闸门六项健康阈值、分母失真规则、"
           "W1–W5 定级标准、次日三档 A/B/C 触发条件、五条铁律、两套闸门分别判定原则、"
           "7 亿机构容量口径、T−1 历史判定与宏观真值。")) +
    sec("8.2 仓位表与周度目标诚实说明",
        tbl(["项目", "比例", "金额（¥100,000 本金）", "本期执行"],
            [["总仓位上限（闸门否决）", "15%", "¥15,000", "预备降至 0%（条件 C）"],
             ["单笔最大亏损", "5%", "¥5,000", "止损机械执行，不议价"],
             ["周度目标", "15%", "¥15,000", "本周不以此倒推仓位"],
             ["W5 单批建仓", "25% × 上限", "≤¥3,750", "仅观察池，未实际建仓"]]) +
        co("warn", "周度目标诚实说明",
           "用户曾设定周目标 28.6%（¥28,600），已按 15% 修正：28.6% 约需净赚 3.5 个涨停，"
           "在连板晋级率约 47% 的条件下实现概率不足 10%；当前情绪闸门否决、连板率仅 28.95%，"
           "<b>不得为迎合目标而给出重仓建议</b>。")) +
    sec("8.3 五条铁律执行状态",
        tbl(["#", "铁律", "今日执行状态"],
            [["①", "不接炸板股", f'已执行（炸板率 {BROKEN}%，W3 全面禁止）'],
             ["②", "不碰无量一字板", "已执行（无候选建仓）"],
             ["③", "只做龙一不做跟风", "已执行（仅保留文投控股等龙一观察，不建仓）"],
             ["④", "反弹型必须止损、主升型无须止损", "已执行（闸门否决，无持仓需止损）"],
             ["⑤", "十倍股不因波动退出，只因基本面退出", "已执行（W5 仅观察池；基本面字段【缺口·待核】）"]])) +
        fig("8-1", "10 万元本金分层（元）",
            C.stack_bar([("可用现金下限", 85000, PAL["blue"]),
                         ("总仓位上限 15%", 15000, PAL["gold"])], title="本金分层"),
            "03-tactics.md 第九节 + 本金口径变更记录",
            "闸门否决下至少 ¥85,000 保持现金；条件 C 触发则全额现金。")))

# ---------------------------------------------------------------- 09 缺口与免责
P.append(ch("09 · GAPS & DISCLAIMER", "数据缺口披露与免责声明",
    sec("9.1 数据缺口清单（严禁编造）",
        tbl(["#", "缺口项", "影响判定", "处置"],
            [["1", "封板率直给值（market_overview.updown 不含触板股数量）", "情绪闸门第 6 项、W3 定级", "以 4.8% 估算并显式标注「估算」，不作精确判据"],
             ["2", "封单量字段（data_lhb 不含）", "W3 买卖比 / 开板次数核验", "标「缺口·待核」，W3 已因封板率禁止，不受影响"],
             ["3", f'连板梯队接口 T-1 滞后（基准日 {LU["market"]["limitup_days_basis_date"]}）', "空间板断板确认", "保守表述，次日复核"],
             ["4", "两融余额变动分表为空（market_overview.margin）", "资金面旁证", f'改用独立取数融资 3 日净流向 {CTX.get("margin_net3d")} 亿，标注来源不同'],
             ["5", "个股净现比 / 商誉 / 归母 / 一致预期 / DCF / LBO / ROE", "W5 基本面退出理由", "三层旁路缺口台账，一律「数据缺口·待核」"],
             ["6", "全市场涨停全清单（仅龙虎榜上榜口径）", "冻结闸门覆盖度", f'覆盖 {len(LU["pool"])+len(LU["divergence"])}/{LIMITUP_CD} = 39.5%，判定「部分覆盖」'],
             ["7", "市场画像 summary 标签与 updown 分表冲突", "情绪中性 / 个股宽度普涨标签", "以分表绝对数为准，标签仅作中期背景"]]) +
        co("", "上游框架与契约状态",
           f'阶段 A <code>data._framework_version = {D.get("_framework_version")}</code>，'
           f'<code>selection_mode = {D.get("selection_mode")}</code>；'
           f'涨停源 <code>validate()</code> issues = 0，非侵入自检 8/8 全绿；'
           f'v3 14/14、GCCEO 23/23、投行量化 25/25。以上均为只读引用，不改变本报告独立判定。') +
    sec("9.2 免责声明",
        '<div class="callout warn"><b>免责声明</b><br>本报告基于公开数据生成，属研究框架与决策辅助工具，'
        '不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现。全文严格区分「事实」（连接器实取 / 落盘真值）'
        '与「推断」（技术形态与结构解读），推断仅作结构一致性说明，不作因果证明。</div>'
        '<p class="small">方法论出处：ima「股票知识库」8 部操盘典籍（伍朝辉《股票起涨点》、黑马王子《量柱擒涨停》《伏击涨停》、'
        '淘金客《涨停板交易实战技法》、李凤雷《涨停板分时图》、高志平《龙头·板块》、罗石明《牛股牛形》、'
        '迈耶《如何找到 100 倍回报的股票》、陈一击《一路涨停 2》）及「A 股每日涨停板龙虎榜深度研判报告」库 2026-07 至 2026-09 连续样本。</p>'
        '<div class="foot">报告编号 SMH-DTH-WZ-20261113-001 · 阶段 C 内部留档 · 框架 v4.0.2 · '
        '本报告基于公开数据生成，属研究框架与决策辅助工具，不构成投资建议、收益承诺或操作指令；历史数据不代表未来表现</div>'))))

DOC = ("<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
       "<title>涨停板龙虎榜深度研判报告-五大战法作战指令-20261113</title>"
       f"<style>{CSS}</style></head><body>" + "".join(P) + "</body></html>")
OUT = os.path.join(ROOT, "涨停板龙虎榜深度研判报告-五大战法作战指令-20261113.html")
open(OUT, "w", encoding="utf-8").write(DOC)
print("written:", OUT)
print("bytes:", len(DOC.encode("utf-8")), "chapters:", len(P), "svg:", DOC.count("<svg"))
