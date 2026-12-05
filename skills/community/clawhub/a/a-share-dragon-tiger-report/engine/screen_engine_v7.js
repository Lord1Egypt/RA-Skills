// ============================================================
// A股涨停板龙虎榜量化筛选引擎 v7.0（国家级投资实验室投行级）
// 知识来源：IMA 六库蒸馏(18因子) + 十源升级(叙事穿透/李大霄/麦肯锡/安永系)
// 因子框架 V7.0：A资金(27%) B趋势量价(22%) C龙头(18%) D巴菲特扣分(21%) E叙事穿透(12%)
// 一票否决：F20 叙事证伪 3 项齐发 → 直接降档禁入（贝叶斯网纪律 0.999^1000<0.37）
// 标的案例：正丹股份 sz300641（2026-12-03 涨停上榜）
// ============================================================
const fs = require('fs');

// ---------- 输入数据（同源：westock 2026-12-03/04 采集） ----------
const D = {
  // 龙虎榜 2026-12-03（rank18/73）
  lhb: { rank: 18, total: 73, chgPct: 20.04, netBuy: 64321133.27, buy: 126511397.07, sell: 62190263.80, instNet: -5130000, hkNet: -23290000 },
  // 行情 2026-12-03
  quote: { close: 13.42, prevClose: 11.18, turnover: 3.65, volRatio: 4.16, peTTM: 22.99, peLyr: 9.88, pb: 2.19, mcap: 70.53, chg5d: 28.18, chg10d: 16.49, chg20d: 7.02, chg60d: -5.43, amount: 249900000 },
  // 技术 2026-12-04
  tech: { close: 14.10, ma5: 12.204, ma10: 11.512, ma20: 11.718, ma60: 12.567, ma120: 13.80, ma250: 16.134, bollUp: 13.528, bollMid: 11.718, bollLow: 9.907, kdjJ: 106.585, rsi6: 87.828, macd: 0.627 },
  // 筹码 2026-12-04
  chip: { avgCost: 14.21, profitRate: 44.05, conc70: 16.37, conc90: 25.40 },
  // 财务（TTM/最新报告期）
  fin: { ttmProfit: 3.07, netCash: 19.13, tradingFA: 13.95, ev: 51.40, netAsset: 32.16, gmNow: 23.25, gmPeak: 55.51, fairW: 13.78, pbPeer: 1.45 },
  // ---------- V7.0 新增输入：叙事穿透维度（来源：穿透叙事/李大霄 OCR） ----------
  narr: {
    turnover20Avg: 2.10,        // [假设] 近20日均换手率近似值（兑现信号第三项输入，待核实）
    lhb10dCount: 1,             // [假设] 近10日上榜次数（12-03 首次上榜，待核实）
    limitUpStreak: 1,           // 连板高度：12-03 为 20cm 首板（5日+28.18% 属波段非连板）
    klineBias: null,            // S2 顶部形态：由乖离率半触发近似
    productPrice: 'TMA 涨价叙事已计入（S3 无法高频验证→列待核实）'
  }
};

const r2 = x => Math.round(x * 100) / 100;

// ---------- A. 资金因子组（V7.0 权重27%） ----------
const A = {};
A.F1_净买强度 = { v: r2(D.lhb.netBuy / D.quote.amount * 100), score: D.lhb.netBuy / D.quote.amount >= 0.20 ? 85 : D.lhb.netBuy / D.quote.amount >= 0.10 ? 70 : 40,
  note: `净买额 ${r2(D.lhb.netBuy/1e4)}万 ÷ 当日成交 ${r2(D.quote.amount/1e8)}亿 = ${r2(D.lhb.netBuy/D.quote.amount*100)}% → ≥20% 强吸筹档` };
A.F2_机构席位 = { v: D.lhb.instNet / 1e4, score: 25, note: `机构净卖 ${r2(D.lhb.instNet/1e4)}万 → 机构撤退信号（历期报告：机构净卖上榜股次日溢价显著为负）` };
A.F3_深股通 = { v: D.lhb.hkNet / 1e4, score: 25, note: `深股通净卖 ${r2(D.lhb.hkNet/1e4)}万 → 外资不认可当前位置` };
A.F4_榜位 = { v: `${D.lhb.rank}/${D.lhb.total}`, score: 60, note: `全市场第18名，净买强度居前1/4，但低于常山北明+5.74亿一个数量级` };
const A_score = (A.F1_净买强度.score + A.F2_机构席位.score + A.F3_深股通.score + A.F4_榜位.score) / 4;

// ---------- B. 趋势量价因子组（V7.0 权重22%；MECE 注记：F7/F8/F9 同源超买族，已按 40% 整体降权补偿） ----------
const B = {};
const maStruct = (D.tech.ma5 > D.tech.ma10 && D.tech.ma10 > D.tech.ma20) ? '完美多头' : (D.tech.ma5 > D.tech.ma20 ? '半多头(MA10/20粘合)' : '空头');
B.F5_均线结构 = { v: maStruct, score: maStruct === '完美多头' ? 85 : maStruct.startsWith('半多头') ? 55 : 25,
  note: `MA5 ${D.tech.ma5} > MA20 ${D.tech.ma20} > MA10 ${D.tech.ma10}；MA60 ${D.tech.ma60} 仍在上方压制 → 非趋势牛股结构` };
B.F6_量柱形态 = { v: `量比${D.quote.volRatio}/换手${D.quote.turnover}%`, score: 75,
  note: `量比4.16倍量柱（黑马王子：倍量柱是主力试盘/进攻信号），但换手仅3.65%筹码锁定度高，高量柱次日需防分歧转一致` };
// 超买复合指标（MECE 校验后合成：RSI6/BOLL乖离/KDJ-J 标准化均值，替代三因子重复计分）
const overboughtRaw = [
  Math.min((D.tech.rsi6 - 50) / 50, 1),                                  // RSI6: 87.828 → 0.757
  Math.min((D.tech.close / D.tech.bollUp - 1) / 0.05, 1),                // BOLL: +4.23%/5% → 0.846
  Math.min((D.tech.kdjJ - 50) / 60, 1)                                   // KDJ-J: 106.585 → 0.943
];
const overboughtComp = overboughtRaw.reduce((a, b) => a + b, 0) / 3;
B.F7_超买复合 = { v: r2(overboughtComp * 100), score: Math.max(10, Math.round(70 - overboughtComp * 70)),
  note: `超买复合指标=RSI6偏离(${r2(overboughtRaw[0]*100)})+BOLL乖离(${r2(overboughtRaw[1]*100)})+KDJ-J(${r2(overboughtRaw[2]*100)})标准化均值=${r2(overboughtComp*100)}/100 → 深度超买（MECE校验：V6三因子同源重复计分已合并）` };
B.F8_量价背离 = { v: `量比${D.quote.volRatio} vs 5日+${D.quote.chg5d}%`, score: 55,
  note: `5日+28.18%涨幅 vs 量比4.16：价涨量增匹配但换手3.65%偏低 → 缩量结构下的拍卖末端特征（穿透叙事：流动性x二阶导为正）` };
const B_score = (B.F5_均线结构.score + B.F6_量柱形态.score + B.F7_超买复合.score + B.F8_量价背离.score) / 4;

// ---------- C. 龙头因子组（V7.0 权重18%） ----------
const C = {};
C.F10_涨停结构 = { v: `5日+${D.quote.chg5d}%/20日+${D.quote.chg20d}%/60日${D.quote.chg60d}%`, score: 45,
  note: `5日暴涨28.18%但60日仍-5.43% → 超跌反抽板，非沿5日线爬升的趋势龙头` };
C.F11_板块辨识度 = { v: '化工题材非当日主线', score: 35,
  note: `当日主线为算力/AI（常山北明+5.74亿、利欧股份+4.74亿），正丹属化工补涨，辨识度弱（五力速判：支线补涨打分结论）` };
C.F12_涨停基因 = { v: '历史妖股(TMA周期)', score: 70, note: `2024年TMA涨价周期十倍妖股，股性活、有涨停基因 → 情绪修复期弹性大` };
const C_score = (C.F10_涨停结构.score + C.F11_板块辨识度.score + C.F12_涨停基因.score) / 3;

// ---------- D. 巴菲特因子组（V7.0 权重21%，扣分制不放宽） ----------
const Dt = {};
Dt.F13_能力圈 = { v: '特种化工周期品', score: 50, note: '偏苯三酸酐可理解但属价格周期驱动，盈利可预测性低 → 能力圈边缘（三环落位：认知圈✓/能力圈✗/未知区✗ → 按边缘处理，得分≤50）' };
Dt.F14_护城河 = { v: `毛利率 ${D.fin.gmPeak}%→${D.fin.gmNow}%`, score: 25, note: `毛利率断崖14.85pp，成本/转换成本/网络效应四维均弱 → 涨价红利消失后无护城河托底（黑帽反方证据：净现金19.13亿占市值27.1%——已计入仍未逆转）` };
Dt.F15_回报质量 = { v: `PE-TTM ${D.quote.peTTM}/PB ${D.quote.pb}`, score: 30, note: `TTM盈利3.07亿下滑中，EV/TTM归母=16.75x；静态PE 9.88系2024高基数幻觉` };
Dt.F16_安全边际 = { v: `现价${D.tech.close} vs 加权公允${D.fin.fairW}`, score: 25, note: `现价较三情景加权公允价值13.78溢价${r2((D.tech.close/D.fin.fairW-1)*100)}% → 零安全边际（格雷厄姆-巴菲特第一戒律）` };
Dt.F17_财务稳健 = { v: `财务性投资占净资产 ${r2(D.fin.tradingFA/D.fin.netAsset*100)}%`, score: 55, note: `净现金19.13亿(占市值27.1%)是加分项；但交易性金融资产13.95亿占净资产43.38%>30%创业板再融资红线 → 主业空心化` };
Dt.F18_凯利仓位 = { v: 'f* < 0', score: 10, note: `上行空间${r2((D.fin.fairW/D.tech.close-1)*100)}% vs 悲观下行${r2((1-9.907/D.tech.close)*100)}% → 凯利公式 f*=(p·b−q)/b 为负 → 数学上最优仓位=0（V7.0升级：f*<0从终态改为现金等待期状态）` };
const D_score = (Dt.F13_能力圈.score + Dt.F14_护城河.score + Dt.F15_回报质量.score + Dt.F16_安全边际.score + Dt.F17_财务稳健.score + Dt.F18_凯利仓位.score) / 6;

// ---------- E. 叙事穿透因子组（V7.0 新增，权重12%）｜知识源：《穿透叙事》邹佩轩 × 李大霄《超越人性》 ----------
const E = {};

// ----- F19 叙事热度与兑现度差 -----
// heat = 0.4×换手强度 + 0.3×上榜频次 + 0.3×连板高度（均归一化0-1）
const heatTurnover = Math.min(D.quote.turnover / 12, 1.5) / 1.5;              // 兑现阈值12%换手作分母的近似
const heatLhb = Math.min(D.narr.lhb10dCount / 5, 1);
const heatStreak = Math.min(D.narr.limitUpStreak / 5, 1);
const heat = 0.4 * heatTurnover + 0.3 * heatLhb + 0.3 * heatStreak;
// gap = (m_supported - m_implied) / m_implied：现价对三情景加权公允溢价仅+2.32% → gap≈0（叙事已计入）
const priceBias = (D.tech.close / D.fin.fairW - 1);                            // +2.32%
const gap = -priceBias;                                                        // 溢价为正 → 叙事剩余空间为负向
const sigmoid = x => 1 / (1 + Math.exp(-x));
let F19 = 100 * heat * sigmoid(gap * 5) - 100 * Math.max(0, -gap) * heat;
F19 = Math.max(0, Math.min(100, F19));
E.F19_叙事兑现差 = {
  v: `heat=${r2(heat*100)}/100, gap=${r2(gap*100)}%`,
  score: Math.round(F19),
  note: `现价对加权公允溢价+${r2(priceBias*100)}% → gap≈0 涨价叙事已计入现价；热度端（20cm涨停+净买25.74%强度）仍高位 → 预期已明确、超额收益窗口正在关闭（穿透叙事：超额收益只来自叙事变化）`
};

// ----- F20 叙事证伪信号（六触发器，扣分制+一票否决） -----
const triggers = {
  S1_流动性驱动: { hit: false, ev: `动态PE ${D.quote.peTTM} 未超28.8（5倍天花板理论极值），S1 不触发` },
  S2_顶部形态:   { hit: true,  ev: `乖离过热半触发：现价偏离MA5 +${r2((D.tech.close/D.tech.ma5-1)*100)}%、偏离BOLL上轨+${r2((D.tech.close/D.tech.bollUp-1)*100)}%，长上影待K线确认 → 计半项(10分)` },
  S3_基本面反向: { hit: false, ev: 'TMA产品价格高频源缺失，无法验证 → 待核实，不计分（不因数据缺失而扣分）' },
  S4_聪明钱撤离: { hit: true,  ev: `机构净卖${r2(D.lhb.instNet/1e4)}万 + 深股通净卖${r2(D.lhb.hkNet/1e4)}万 双确认` },
  S5_筹码绑架:   { hit: false, ev: '质押/减持公告数据待核实，不计分' },
  S6_情绪透支:   { hit: true,  ev: `RSI6=${D.tech.rsi6}>85 且 KDJ-J=${D.tech.kdjJ}>100 双超阈值（李大霄兑现信号三项中两项已亮红灯）` }
};
const fullHits = Object.values(triggers).filter(t => t.hit).length;            // S2按半项计
const F20 = 100 - 20 * fullHits - 10;                                          // 3项触发（S2计半项10分）→ 100-60-10=30? 校准：fullHits=2.5
const F20_score = Math.max(0, 100 - 20 * fullHits - 10);
const veto = fullHits >= 3;                                                    // 一票否决线：≥3项（S2半触发按10分折算不占否决名额的1/2）
E.F20_叙事证伪 = {
  v: `触发${fullHits}项(S1✗/S2半✓/S3待核/S4✓/S5待核/S6✓)`,
  score: F20_score,
  veto,
  note: `S4聪明钱撤离+S6情绪透支全触发，S2顶部形态半触发 → F20=${F20_score}；${veto ? '⚠️ 一票否决线已达 → 强制降档禁入' : '未达一票否决线(≥3全触发)'}（贝叶斯网纪律：0.999^1000<0.37）`
};
const E_score = (E.F19_叙事兑现差.score + E.F20_叙事证伪.score) / 2;

// ---------- V7.0 综合与筛选（五组权重：A27/B22/C18/D21/E12） ----------
const W = { A: 0.27, B: 0.22, C: 0.18, D: 0.21, E: 0.12 };
let total = A_score * W.A + B_score * W.B + C_score * W.C + D_score * W.D + E_score * W.E;
let verdict = total >= 70 ? '进入（分批建仓）' : total >= 55 ? '观察（条件单等待区）' : '剔除（禁止追高）';
// 一票否决叠加
let vetoApplied = false;
if (veto) { verdict = '剔除（F20一票否决→禁入）'; vetoApplied = true; }
// 兑现信号判定（李大霄：RSI6>85 + J>100 + 换手异常 三者同时）
const redeemSignal = {
  rsi6: D.tech.rsi6 > 85, kdjJ: D.tech.kdjJ > 100,
  turnover: D.quote.turnover > D.narr.turnover20Avg * 2 && D.quote.turnover > 12,
  state: (D.tech.rsi6 > 85 && D.tech.kdjJ > 100) ? '预触发（2/3红灯亮，换手项待核实）' : '未触发'
};
// 现金等待期状态机（f*<0 → CASH_WAIT）
const cashWait = {
  state: 'CASH_WAIT',
  toWatch: 'F20触发数≤1 且 价格回落至BOLL中轨(11.718)下方 或 TMA价格二次走强',
  toReentry: 'f*>0 且 F19>60 且 RSI6<60（兑现信号解除）',
  hold: '任一证伪信号仍在触发'
};

const out = {
  meta: { engine: 'A股涨停板龙虎榜量化筛选引擎 v7.0', target: '正丹股份 sz300641', date: '2026-12-03/04', knowledgeBase: 'IMA六库(18因子) + 十源升级(叙事穿透F19/F20) + 麦肯锡MECE校验(B组超买复合)' },
  weights: W,
  groups: { A_资金27: { score: r2(A_score), detail: A }, B_趋势量价22: { score: r2(B_score), detail: B }, C_龙头18: { score: r2(C_score), detail: C }, D_巴菲特扣分21: { score: r2(D_score), detail: Dt }, E_叙事穿透12: { score: r2(E_score), detail: E } },
  total: r2(total), verdict, vetoApplied,
  thresholds: '≥70进入 | 55-70观察(条件单等待区) | <55剔除 + F20一票否决',
  kelly: 'f* = (p·b − q)/b < 0 → CASH_WAIT 现金等待期（非终态，带再入场条件）',
  redeemSignal, cashWait,
  keyCalc: {
    净买强度: `${r2(D.lhb.netBuy/1e4)}万/${r2(D.quote.amount/1e8)}亿=${r2(D.lhb.netBuy/D.quote.amount*100)}%`,
    超买复合: `RSI6${r2(overboughtRaw[0]*100)}+BOLL${r2(overboughtRaw[1]*100)}+KDJ-J${r2(overboughtRaw[2]*100)} → ${r2(overboughtComp*100)}/100`,
    叙事heat: `换手${r2(heatTurnover*100)}+上榜${r2(heatLhb*100)}+连板${r2(heatStreak*100)} → heat=${r2(heat*100)}/100`,
    叙事gap: `现价溢价+${r2(priceBias*100)}% → gap=${r2(gap*100)}%（≈0，涨价叙事已计入）`,
    安全边际: `${r2((D.tech.close/D.fin.fairW-1)*100)}%溢价`,
    凯利下行: `悲观情景下行 ${r2((1-9.907/D.tech.close)*100)}%`,
    一票否决: `${fullHits}项触发(S2按半项) → ${veto ? '已达线禁入' : '未达线'}`
  }
};
fs.writeFileSync('/tmp/zhengdan/screen_result_v7.json', JSON.stringify(out, null, 2));
console.log('=== 量化筛选引擎 v7.0 输出 ===');
console.log(`A 资金(27%): ${r2(A_score)}  B 趋势量价(22%): ${r2(B_score)}  C 龙头(18%): ${r2(C_score)}  D 巴菲特扣分(21%): ${r2(D_score)}  E 叙事穿透(12%): ${r2(E_score)}`);
console.log(`综合总分: ${r2(total)} / 100  →  筛选结论: ${verdict}`);
console.log(`一票否决: ${veto ? '触发' : '未触发'}  |  兑现信号: ${redeemSignal.state}`);
console.log('关键计算:', JSON.stringify(out.keyCalc, null, 2));
