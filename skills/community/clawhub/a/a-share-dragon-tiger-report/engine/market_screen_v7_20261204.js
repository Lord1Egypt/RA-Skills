// ============================================================
// A股涨停板龙虎榜 全市场重估选股引擎 v7.0-market
// 日期: 2026-12-04 (17:35 数据快照: quote/fund_flow/technical/LHB 全量实取)
// 适配: 单股引擎 v7.0-factors-r2 的全市场版 (无历史追踪数据, 因子代理口径见 note)
// 数据源: 腾讯自选股连接器 (data_quote / data_fund_flow / data_technical / data_lhb / data_sector)
// ============================================================
const W = { A: 0.27, B: 0.22, C: 0.18, D: 0.21, E: 0.12 };

// 行业/概念资金主线 (12-04 收盘口径, 行业榜124个/概念榜810个)
const MAINLINE = {
  industryTop: [
    ['黑色家电', 11.17, '四川长虹'], ['白酒Ⅱ', 9.06, '金徽酒'], ['农产品加工', 7.45, '东方海洋'],
    ['国有大型银行Ⅱ', 6.95, '建设银行'], ['计算机设备', 5.84, '三未信安'], ['种植业', 3.76, '万向德农'],
    ['个护用品', 3.15, '登康口腔'], ['房屋建设Ⅱ', 3.10, '高新发展'], ['白色家电', 2.86, '长虹美菱'], ['纺织制造', 1.97, '华升股份']
  ],
  industryBottom: [
    ['通信设备', -107.57], ['元件', -90.99], ['半导体', -42.54], ['电池', -37.99], ['消费电子', -33.81], ['通用设备', -33.02]
  ],
  conceptTop: [
    ['透明工厂', 27.90, '华胜天成'], ['时空大数据', 27.69, '兴图新科'], ['IPV6', 23.18, '大唐电信'],
    ['应急产业', 20.58, '大唐电信'], ['华为算力', 18.50, '创意信息'], ['CIPS概念', 13.20, '信雅达'],
    ['军工信息化', 13.05, '创意信息'], ['血氧仪', 11.52, '长虹美菱']
  ],
  topConceptByChg: ['中国特化集团概念', 4.71, '江南化工']
};

// ---------- 候选池 10 只 (LHB 12-04 净买 top 榜 + 主线共振股) ----------
// lhb: 去重后最佳榜位 rank / netBuy / buy / sell (元)
// q:   price, chgPct, turnover, volRatio, peTTM, peFwd, pb, mktcap(亿), wb(外内盘差比), chg5d, chg20d, amount(元), oneWord(一字板), limitUp(收盘涨停), broken(炸板)
// f:   mainNetFlow, jumboNetFlow, mainRank, mainCircRate, mainNetFlow5D (元)
// t:   rsi2, rsi6, kdjJ, bollUp, bollMid
// ml:  mainlineResonance 0-100 (主线共振打分, 口径: 行业top10 leader=90-100 / 概念top8 leader=90-100 / 行业top10成员=70 / 概念成员=55 / 无主线=40-50)
const CAND = [
  { code:'sz000158', name:'常山北明', lhb:{rank:1, netBuy:5.327e8, buy:16.246e8, sell:10.919e8},
    q:{price:24.19, chgPct:8.18, turnover:32.39, volRatio:7.05, peTTM:1135.31, peFwd:-187.43, pb:7.43, mktcap:386.7, wb:-80.59, chg5d:58.42, chg20d:117.73, amount:120.90e8, limitUp:false, broken:false, oneWord:false},
    f:{main:-6.007e8, jumbo:-4.924e8, rank:5563, circRate:1.56, m5d:16.231e8},
    t:{rsi2:99.728, rsi6:94.898, kdjJ:105.192, bollUp:22.189, bollMid:14.413},
    ml:70, tags:['LHB榜1','游资买主力卖','信创/华为链'] },
  { code:'sz002642', name:'荣联科技', lhb:{rank:2, netBuy:3.247e8, buy:6.114e8, sell:2.868e8},
    q:{price:13.77, chgPct:9.29, turnover:45.73, volRatio:2.94, peTTM:501.96, peFwd:1505.8, pb:7.65, mktcap:91.1, wb:-66.2, chg5d:50.33, chg20d:103.1, amount:40.51e8, limitUp:false, broken:true, oneWord:false},
    f:{main:-0.999e8, jumbo:-0.068e8, rank:5378, circRate:1.10, m5d:3.664e8},
    t:{rsi2:99.798, rsi6:95.607, kdjJ:106.132, bollUp:12.639, bollMid:8.408},
    ml:55, tags:['炸板(触13.86未封)','游资买主力卖','换手王45.7%'] },
  { code:'sz002086', name:'东方海洋', lhb:{rank:3, netBuy:2.748e8, buy:4.493e8, sell:1.745e8},
    q:{price:4.91, chgPct:10.09, turnover:32.71, volRatio:0.74, peTTM:-83.49, peFwd:-106.19, pb:7.87, mktcap:96.2, wb:100, chg5d:13.13, chg20d:23.68, amount:24.99e8, limitUp:true, broken:false, oneWord:false},
    f:{main:7.173e8, jumbo:7.515e8, rank:4, circRate:9.24, m5d:-1.113e8},
    t:{rsi2:78.195, rsi6:63.298, kdjJ:70.633, bollUp:5.228, bollMid:4.399},
    ml:90, tags:['双确认','农产品加工主线leader','亏损股'] },
  { code:'sh600410', name:'华胜天成', lhb:{rank:5, netBuy:2.594e8, buy:11.566e8, sell:8.972e8},
    q:{price:27.50, chgPct:10.00, turnover:38.61, volRatio:1.34, peTTM:-51.12, peFwd:-87.26, pb:7.46, mktcap:301.5, wb:100, chg5d:31.58, chg20d:116.88, amount:114.93e8, limitUp:true, broken:false, oneWord:false},
    f:{main:31.113e8, jumbo:35.490e8, rank:1, circRate:10.32, m5d:-7.848e8},
    t:{rsi2:85.228, rsi6:86.467, kdjJ:98.046, bollUp:27.41, bollMid:18.097},
    ml:100, tags:['双确认(最强)','主力全市场Rank1','透明工厂概念leader'] },
  { code:'sz002226', name:'江南化工', lhb:{rank:6, netBuy:2.566e8, buy:4.796e8, sell:2.230e8},
    q:{price:7.46, chgPct:10.03, turnover:7.20, volRatio:1.69, peTTM:46.36, peFwd:40.15, pb:2.04, mktcap:197.6, wb:100, chg5d:26.66, chg20d:42.91, amount:14.23e8, limitUp:true, broken:false, oneWord:true},
    f:{main:-0.292e8, jumbo:0.495e8, rank:4850, circRate:0.15, m5d:2.476e8},
    t:{rsi2:98.767, rsi6:93.67, kdjJ:106.711, bollUp:6.89, bollMid:5.592},
    ml:85, tags:['一字板(买不进)','最强概念旗手+4.71%','民爆'] },
  { code:'sz002026', name:'山东威达', lhb:{rank:8, netBuy:2.097e8, buy:7.706e8, sell:5.610e8},
    q:{price:16.08, chgPct:9.99, turnover:17.48, volRatio:1.59, peTTM:20.85, peFwd:16.74, pb:1.77, mktcap:70.8, wb:100, chg5d:34.67, chg20d:54.47, amount:12.13e8, limitUp:true, broken:false, oneWord:false},
    f:{main:2.052e8, jumbo:2.647e8, rank:24, circRate:2.90, m5d:2.343e8},
    t:{rsi2:98.655, rsi6:92.282, kdjJ:107.016, bollUp:14.881, bollMid:11.697},
    ml:40, tags:['唯一低估值 PE-FWD 16.74','通用设备流出行业','换手温和17.5%'] },
  { code:'sz000628', name:'高新发展', lhb:{rank:9, netBuy:2.093e8, buy:4.365e8, sell:2.272e8},
    q:{price:55.47, chgPct:9.99, turnover:14.25, volRatio:1.02, peTTM:130.29, peFwd:107.75, pb:8.49, mktcap:195.4, wb:100, chg5d:12.90, chg20d:37.34, amount:14.64e8, limitUp:true, broken:false, oneWord:false},
    f:{main:2.517e8, jumbo:3.014e8, rank:19, circRate:2.36, m5d:-2.050e8},
    t:{rsi2:68.679, rsi6:65.114, kdjJ:94.952, bollUp:55.965, bollMid:46.749},
    ml:85, tags:['双确认','房屋建设主线leader','F20零触发唯一'] },
  { code:'sz002268', name:'电科网安', lhb:{rank:10, netBuy:1.936e8, buy:2.695e8, sell:0.759e8},
    q:{price:16.91, chgPct:10.02, turnover:1.89, volRatio:0.56, peTTM:245.43, peFwd:-50.43, pb:2.64, mktcap:143.0, wb:100, chg5d:37.82, chg20d:21.31, amount:2.70e8, limitUp:true, broken:false, oneWord:true},
    f:{main:1.626e8, jumbo:1.940e8, rank:31, circRate:1.14, m5d:1.512e8},
    t:{rsi2:98.888, rsi6:88.495, kdjJ:123.67, bollUp:15.756, bollMid:13.125},
    ml:45, tags:['一字板(买不进)','网安央企','F20四项触发'] },
  { code:'sz300366', name:'创意信息', lhb:{rank:14, netBuy:1.642e8, buy:2.457e8, sell:0.815e8},
    q:{price:8.28, chgPct:20.00, turnover:37.34, volRatio:2.50, peTTM:-8.22, peFwd:-21.24, pb:4.89, mktcap:50.3, wb:100, chg5d:43.01, chg20d:83.19, amount:14.24e8, limitUp:true, broken:false, oneWord:false},
    f:{main:2.790e8, jumbo:3.244e8, rank:16, circRate:6.67, m5d:-4.555e8},
    t:{rsi2:92.242, rsi6:89.915, kdjJ:94.063, bollUp:7.36, bollMid:5.386},
    ml:95, tags:['20cm涨停','华为算力+军工信息化双概念leader','亏损股'] },
  { code:'sh600839', name:'四川长虹', lhb:{rank:22, netBuy:0.443e8, buy:9.021e8, sell:8.578e8},
    q:{price:8.60, chgPct:9.97, turnover:16.38, volRatio:1.43, peTTM:991.4, peFwd:504.76, pb:2.64, mktcap:397.0, wb:100, chg5d:29.71, chg20d:67.64, amount:62.15e8, limitUp:true, broken:false, oneWord:false},
    f:{main:12.021e8, jumbo:13.628e8, rank:2, circRate:3.03, m5d:-1.381e8},
    t:{rsi2:96.011, rsi6:87.99, kdjJ:103.36, bollUp:8.132, bollMid:5.996},
    ml:100, tags:['双确认','黑色家电主线leader(行业流入第1)','LHB净买弱+0.44亿'] },
];

const sigmoid = x => 1 / (1 + Math.exp(-x));
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const mean = arr => arr.reduce((a, b) => a + b, 0) / arr.length;
const r2 = x => Math.round(x * 100) / 100;

const results = CAND.map(s => {
  const { lhb, q, f, t, ml, tags } = s;
  const lhbNetRatio = lhb.netBuy / q.amount; // F1: LHB净买/成交额

  // ===== A 资金面 (F1 净买强度 / F2 主力资金替代机构席位 / F3 深股通缺省中性50 / F4 榜位) =====
  const F1 = lhbNetRatio >= 0.20 ? 100 : lhbNetRatio >= 0.10 ? 85 : lhbNetRatio >= 0.05 ? 70 : lhbNetRatio >= 0 ? 55 : 30;
  const F2 = f.main > 0 && f.rank <= 50 ? 100 : f.main > 0 ? 75 : (f.m5d > 0 ? 50 : 25);
  const F3 = 50; // 深股通/北向席位数据缺省 → 不因缺失扣分, 中性
  const F4 = lhb.rank <= 3 ? 100 : lhb.rank <= 10 ? 85 : lhb.rank <= 20 ? 70 : lhb.rank <= 30 ? 55 : 40;
  const A = mean([F1, F2, F3, F4]);

  // ===== B 技术面 (F5 均线结构(以BOLL中轨代理MA20) / F6 量柱封板质量 / F7 超买复合 / F8 量价背离) =====
  const aboveMid = q.price > t.bollMid ? 100 : 55;
  const F5 = aboveMid; // 代理口径: 仅中轨上下, 无MA5/10数据
  const F6 = q.oneWord ? 100 : q.limitUp ? 85 : q.broken ? 40 : 55; // 一字板最强(但流动性死) / 封板 / 炸板 / 未封
  const comp = clamp(mean([(t.rsi6 - 50) / 50, (q.price / t.bollUp - 1) / 0.05, (t.kdjJ - 50) / 60]), 0, 1);
  const F7 = Math.max(10, Math.round(70 - comp * 70));
  const F8 = f.main > 0 && q.wb > 0 ? 90 : f.main > 0 && q.wb < 0 ? 60 : f.main < 0 && q.wb < 0 ? 30 : 45; // 主力与盘口同向=健康
  const B = mean([F5, F6, F7, F8]);

  // ===== C 龙头题材 (F10 涨停结构 / F11 主线共振 / F12 涨停基因(以20日强度代理)) =====
  const F10 = q.oneWord ? 100 : q.limitUp ? (q.chgPct >= 19 ? 92 : 85) : q.broken ? 40 : 50;
  const F11 = ml;
  const F12 = clamp(Math.round(q.chg20d / 1.2), 20, 100); // 代理: 20日涨幅强度
  const C = mean([F10, F11, F12]);

  // ===== D 估值风险 (F15 估值 / F16 安全边际(52周位置代理) / F17 财务稳健(亏损标记) / F18 凯利代理) =====
  const F15 = (q.peFwd > 0 && q.peFwd <= 30 && q.pb < 3) ? 100 : (q.peFwd > 0 && q.peFwd <= 60) ? 75 : (q.peFwd > 60 && q.peFwd <= 150) ? 45 : q.peTTM > 0 ? 25 : 20;
  const pos52 = (q.price - 9) / 1; // 占位, 下面用真实52周高回撤: 报告用文字, 此处用 close/52wHigh 代理
  const F16 = Math.round(clamp(100 - q.chg20d * 0.6, 10, 100)); // 20日涨幅越大安全边际越薄
  const F17 = q.peTTM < 0 ? 20 : q.peTTM > 300 ? 35 : q.peTTM > 100 ? 55 : 80;
  const expEdge = (lhbNetRatio * 0.4) + (f.main / q.amount) * 0.6; // 期望优势代理: 净买+主力占成交比
  const F18 = Math.round(clamp(50 + expEdge * 300, 10, 100));
  const D = mean([F15, F16, F17, F18]);

  // ===== E 叙事 (F19 热度动能(简化口径) / F20 叙事证伪六触发器) =====
  const heat = 0.5 * Math.min(1, q.turnover / 45) + 0.3 * 1 + 0.2 * (ml >= 85 ? 1 : 0.6);
  const gap = 0.5 - q.chg20d / 100; // 现价溢价代理: 20日涨幅透支度
  let F19 = Math.round(clamp(100 * heat * sigmoid(gap * 5) - 100 * Math.max(0, -gap) * heat, 0, 100));
  const trig = {
    S1_RSI2超95: t.rsi2 > 95,
    S2_BOLL乖离超5pct: (q.price / t.bollUp - 1) > 0.05,
    S3_J超100: t.kdjJ > 100,
    S4_5日涨幅超30pct: q.chg5d > 30,
    S5_高换手未封死: q.turnover > 25 && !q.limitUp,
    S6_亏损市盈率: q.peTTM < 0
  };
  const fullHits = Object.values(trig).filter(Boolean).length;
  const veto = fullHits >= 3;
  const F20 = Math.max(0, 100 - 20 * fullHits - 10);
  const E = mean([F19, F20]);

  const total = Math.round((A * W.A + B * W.B + C * W.C + D * W.D + E * W.E) * 100) / 100;
  const verdict = veto ? '禁入(F20一票否决)' : total >= 70 ? '进入(观察榜靠前)' : total >= 55 ? '观察' : '剔除';
  const action = 'WATCH'; // 全市场版动作恒 WATCH (技能 v3.2.1 观察榜规则)

  return {
    code: s.code, name: s.name, tags, total, verdict, action, veto, fullHits,
    lhb: { rank: lhb.rank, netBuyYi: r2(lhb.netBuy / 1e8), netRatio: r2(lhbNetRatio * 100) },
    fund: { mainYi: r2(f.main / 1e8), mainRank: f.rank, m5dYi: r2(f.m5d / 1e8) },
    quote: { chg: q.chgPct, turnover: q.turnover, volRatio: q.volRatio, peFwd: q.peFwd, pb: q.pb, mktcap: q.mktcap, wb: q.wb, chg5d: q.chg5d, chg20d: q.chg20d },
    tech: { rsi2: t.rsi2, rsi6: t.rsi6, kdjJ: t.kdjJ, bollBias: r2((q.price / t.bollUp - 1) * 100) },
    groups: { A: r2(A), B: r2(B), C: r2(C), D: r2(D), E: r2(E) },
    factors: { F1, F2, F4, F5, F6, F7, F8, F10, F11: ml, F12, F15, F16, F17, F18, F19, F20, comp: r2(comp) },
    triggers: Object.keys(trig).filter(k => trig[k])
  };
});

results.sort((a, b) => (a.veto === b.veto) ? b.total - a.total : (a.veto ? 1 : -1));
const out = {
  meta: { engine: 'A股涨停板龙虎榜全市场重估选股引擎 v7.0-market', date: '2026-12-04', snapshot: '17:35 数据快照(收盘后)', weights: W, universe: 'LHB 12-04 去重70只 + 主线共振筛选 → 候选10只', dataQuality: { breadth: 'updown宽度为12-03收盘口径(T-1, 当日接口未更新)', seatDetail: '个股五席位明细17:30后/18:30定时任务披露', conceptBoard: '概念榜810个: 涨5/跌805' } },
  market: MAINLINE,
  results,
  summary: {
    vetoCount: results.filter(r => r.veto).length,
    noVeto: results.filter(r => !r.veto).map(r => r.name),
    top3: results.slice(0, 3).map(r => `${r.name} ${r.total}分`),
    avgTotal: r2(mean(results.map(r => r.total)))
  }
};
console.log(JSON.stringify(out, null, 1));
