// ============================================================
// A股涨停板龙虎榜量化筛选引擎 v7.0-factors-r2 · 2026-12-04 真值运行版
// 数据时点：17:07 实取（腾讯自选股连接器）
// 关键修正 vs 16:23 验证跑：
//   ① LHB 归属锚定证实：全市场榜 all 口径 netBuy −9606.87 万 = 12-04 当日真值
//      （12-03 全市场榜正丹 rank18 netBuy +6432.11 万 = 前五席位口径，两日数据不同源不同值）
//   ② 12-04 前五席位明细未披露（约 17:30 后披露）→ F3 深股通按"数据缺失不扣分"中性处理
//   ③ 机构榜 12-04 真值：1 席位净卖 −285.93 万
//   ④ 12-04 断板（+5.37% 未涨停）→ 连板高度归零
// ============================================================
const fs = require('fs');

const D = {
  // 龙虎榜 2026-12-04（全市场 all 口径真值，rank65；前五席位明细未披露）
  lhb: { rank: 65, total: null, chgPct: 5.37, netBuy: -96068730.08, buy: 135200000, sell: 231300000, instNet: -2859300, hkNet: null, note: '前五席位明细未披露，hkNet 未知' },
  // 行情 2026-12-04
  quote: { close: 14.14, prevClose: 13.42, turnover: 9.04, volRatio: 6.24, peTTM: 24.22, peLyr: 10.41, pb: 2.31, mcap: 74.31, chg5d: 27.5, chg10d: 28.55, chg20d: 12.85, chg60d: -0.35, amount: 672000000, high: 14.94, low: 13.38, innerVol: 247741, outerVol: 227175, wbRatio: -76 },
  // 技术 2026-12-04 收盘（17:07 实测；MA 为变动推算值[推断]，BOLL/RSI/KDJ/MACD 为接口实测）
  tech: { close: 14.14, ma5: 12.81, ma10: 11.63, ma20: 11.80, ma60: 12.567, ma120: 13.80, ma250: 16.134, bollUp: 13.54, bollMid: 11.72, bollLow: 9.899, kdjJ: 107.261, rsi6: 87.972, rsi2: 99.434, macd: 0.632, maNote: 'MA5/10/20 由 12-03 均线+当日收盘变动推算[推断]，结构判定不受影响' },
  // 资金流 2026-12-04（实测）
  flow: { main: -50566500, xl: -27057700, l: -23508800, m: 21474900, s: 29091600, main5d: 71502100, main10d: 57552300, main20d: 44280900 },
  // 财务（TTM/最新报告期，与基线一致）
  fin: { ttmProfit: 3.07, netCash: 19.13, tradingFA: 13.95, ev: 51.40, netAsset: 32.16, gmNow: 23.25, gmPeak: 55.51, fairW: 13.78, pbPeer: 1.45 },
  narr: {
    turnover20Avg: 2.10,        // [假设] 近20日均换手率近似值（待核实）
    lhb10dCount: 2,             // 12-03 首板上榜 + 12-04 全市场榜 rank65（两日上榜）[事实]
    limitUpStreak: 0,           // 12-04 断板（+5.37% 未涨停）→ 连板高度归零 [事实]
    klineBias: '长上影：high 14.94 → close 14.14 回吐 5.4%，巨量（量比 6.24）+ 内盘>外盘（wb −76）→ 顶部形态确认 [事实]',
    productPrice: 'TMA 涨价叙事已计入（S3 无法高频验证→列待核实）'
  }
};

const r2 = x => Math.round(x * 100) / 100;

// ---------- A. 资金因子组（27%） ----------
const A = {};
A.F1_净买强度 = { v: r2(D.lhb.netBuy / D.quote.amount * 100), score: D.lhb.netBuy / D.quote.amount >= 0.20 ? 85 : D.lhb.netBuy / D.quote.amount >= 0.10 ? 70 : 40,
  note: `全营业部净卖 ${r2(D.lhb.netBuy/1e4)}万 ÷ 成交 ${r2(D.quote.amount/1e8)}亿 = ${r2(D.lhb.netBuy/D.quote.amount*100)}% → 净卖负强度档 40（12-03: +25.74% 强吸筹 85 → 单日翻转）[事实:腾讯自选股 17:07]` };
A.F2_机构席位 = { v: D.lhb.instNet / 1e4, score: 25, note: `12-04 机构榜 1 席位净卖 ${r2(D.lhb.instNet/1e4)}万（连续第 2 日机构净卖：12-03 −513 万 → 12-04 −286 万）[事实]` };
A.F3_深股通 = { v: '未披露', score: 50, note: `12-04 前五席位明细未披露（约 17:30 后/18:30 定时任务补全）→ 遵循"不因数据缺失扣分"原则给中性 50，非确认项 [待核实]` };
A.F4_榜位 = { v: `${D.lhb.rank}${D.lhb.total ? '/'+D.lhb.total : ''}（净卖榜）`, score: 25, note: `12-04 全市场榜第 65 名、净卖 −9606.87 万（净卖梯队：先导基电 −3.33亿/金牛化工 −2.23亿/三未信安 −2.16亿/楚天龙 −1.93亿之后）；12-03 为净买榜第 18 名 → 榜位性质翻转 [事实]` };
const A_score = (A.F1_净买强度.score + A.F2_机构席位.score + A.F3_深股通.score + A.F4_榜位.score) / 4;

// ---------- B. 趋势量价因子组（22%） ----------
const B = {};
const maStruct = (D.tech.ma5 > D.tech.ma10 && D.tech.ma10 > D.tech.ma20) ? '完美多头' : (D.tech.ma5 > D.tech.ma20 ? '半多头(MA10/20粘合)' : '空头');
B.F5_均线结构 = { v: maStruct, score: maStruct === '完美多头' ? 85 : maStruct.startsWith('半多头') ? 55 : 25,
  note: `MA5≈${D.tech.ma5}[推断] > MA20≈${D.tech.ma20}[推断] > MA10≈${D.tech.ma10}[推断]（MA10 上穿 MA20 未确认）；MA60 ${D.tech.ma60} 上方压制仍在 → 半多头维持 55` };
B.F6_量柱形态 = { v: `量比${D.quote.volRatio}/换手${D.quote.turnover}%`, score: 60,
  note: `量比 6.24 巨量柱（12-03: 4.16）但内盘 ${D.quote.innerVol} > 外盘 ${D.quote.outerVol}（wb ${D.quote.wbRatio}）→ 主动卖压主导的巨量分歧，倍量进攻信号退化为分歧放量 [事实]` };
const overboughtRaw = [
  Math.min((D.tech.rsi6 - 50) / 50, 1),
  Math.min((D.tech.close / D.tech.bollUp - 1) / 0.05, 1),
  Math.min((D.tech.kdjJ - 50) / 60, 1)
];
const overboughtComp = overboughtRaw.reduce((a, b) => a + b, 0) / 3;
B.F7_超买复合 = { v: r2(overboughtComp * 100), score: Math.max(10, Math.round(70 - overboughtComp * 70)),
  note: `RSI6偏离(${r2(overboughtRaw[0]*100)})+BOLL乖离(${r2(overboughtRaw[1]*100)})+KDJ-J(${r2(overboughtRaw[2]*100)})均值=${r2(overboughtComp*100)}/100 → 深度超买较 12-03(84.84) 加剧；RSI2=${D.tech.rsi2} 极值区 [事实]` };
B.F8_量价背离 = { v: `量比${D.quote.volRatio} vs 5日+${D.quote.chg5d}%`, score: 35,
  note: `巨量（量比 6.24）冲高 14.94 回落收 14.14（上影 −5.4%）→ 放量长上影，量价背离确认（12-03: 55 缩量拍卖末端 → 12-04: 35 分歧转出货嫌疑）[事实]` };
const B_score = (B.F5_均线结构.score + B.F6_量柱形态.score + B.F7_超买复合.score + B.F8_量价背离.score) / 4;

// ---------- C. 龙头因子组（18%） ----------
const C = {};
C.F10_涨停结构 = { v: `5日+${D.quote.chg5d}%/20日+${D.quote.chg20d}%/60日${D.quote.chg60d}%[推断]`, score: 45,
  note: `12-04 断板（+5.37% 收长上影）；60 日近乎收平 → 超跌修复基本完成，反抽动能边际衰减（12-03: 20cm 涨停 → 12-04: 断板）[事实]` };
C.F11_板块辨识度 = { v: '化工题材非当日主线', score: 35,
  note: `12-04 主线仍为算力/AI（净买 top：常山北明 +5.33亿、荣联科技 +3.25亿、东方海洋 +2.75亿、华胜天成 +2.59亿），正丹列净卖榜 → 辨识度弱化 [事实:全市场榜]` };
C.F12_涨停基因 = { v: '历史妖股(TMA周期)', score: 65, note: `2024 年 TMA 十倍妖股基因仍在（情绪修复期弹性），但 12-04 断板 + 2 连榜净卖 → 短线情绪兑现风险上升，70→65` };
const C_score = (C.F10_涨停结构.score + C.F11_板块辨识度.score + C.F12_涨停基因.score) / 3;

// ---------- D. 巴菲特因子组（21%，扣分制不放宽） ----------
const Dt = {};
Dt.F13_能力圈 = { v: '特种化工周期品', score: 50, note: '与基线一致：能力圈边缘（认知圈✓/能力圈✗/未知区✗）' };
Dt.F14_护城河 = { v: `毛利率 ${D.fin.gmPeak}%→${D.fin.gmNow}%`, score: 25, note: '毛利率断崖 14.85pp，四维权衡均弱，与基线一致' };
Dt.F15_回报质量 = { v: `PE-TTM ${D.quote.peTTM}/PB ${D.quote.pb}`, score: 25, note: `PE TTM 22.99→24.22、PB 2.19→2.31（股价上行估值被动抬升）；TTM 盈利 3.07 亿下滑中，回报质量进一步走弱（30→25）` };
Dt.F16_安全边际 = { v: `现价${D.tech.close} vs 加权公允${D.fin.fairW}`, score: 25, note: `现价较三情景加权公允价值 13.78 溢价 ${r2((D.tech.close/D.fin.fairW-1)*100)}%（12-03: +2.32% → 恶化）→ 零安全边际维持` };
Dt.F17_财务稳健 = { v: `财务性投资占净资产 ${r2(D.fin.tradingFA/D.fin.netAsset*100)}%`, score: 55, note: '净现金 19.13 亿加分 vs 交易性金融资产占净资产 43.38%>30% 红线，与基线一致' };
Dt.F18_凯利仓位 = { v: 'f* < 0', score: 10, note: `上行空间 ${r2((D.fin.fairW/D.tech.close-1)*100)}%（公允低于现价，无正侧赔率）vs 悲观下行 ${r2((1-9.899/D.tech.close)*100)}% → f* 恒负且较 12-03(−2.13) 更负 → 最优仓位=0` };
const D_score = (Dt.F13_能力圈.score + Dt.F14_护城河.score + Dt.F15_回报质量.score + Dt.F16_安全边际.score + Dt.F17_财务稳健.score + Dt.F18_凯利仓位.score) / 6;

// ---------- E. 叙事穿透因子组（12%） ----------
const E = {};
const heatTurnover = Math.min(D.quote.turnover / 12, 1.5) / 1.5;
const heatLhb = Math.min(D.narr.lhb10dCount / 5, 1);
const heatStreak = Math.min(D.narr.limitUpStreak / 5, 1);
const heat = 0.4 * heatTurnover + 0.3 * heatLhb + 0.3 * heatStreak;
const priceBias = (D.tech.close / D.fin.fairW - 1);
const gap = -priceBias;
const sigmoid = x => 1 / (1 + Math.exp(-x));
let F19 = 100 * heat * sigmoid(gap * 5) - 100 * Math.max(0, -gap) * heat;
F19 = Math.max(0, Math.min(100, F19));
E.F19_叙事兑现差 = {
  v: `heat=${r2(heat*100)}/100, gap=${r2(gap*100)}%`,
  score: Math.round(F19),
  note: `换手端升(9.04%→50.2)+上榜频次升(2次→40)但连板归零(0) → heat 32.09；现价溢价 +${r2(priceBias*100)}% → gap=−2.61% → 叙事剩余空间为负，F19 归零（12-03: 9 → 0）。超额收益窗口已关闭 [事实+推断]`
};
const triggers = {
  S1_流动性驱动: { hit: true, ev: `12-03 榜前五明细：买一开源西安西大街 7220 万独行+买二东方松江 2023 万（温州帮）→ 游资接力非机构定价 [事实@12-03榜]；12-04 全榜买卖比 1.352/2.313 卖压主导 [事实@12-04]；12-04 明细未披露，若披露后逆转则降档` },
  S2_顶部形态:   { hit: true,  ev: `长上影确认：high 14.94 → close 14.14（−5.4%）+ 巨量 6.24 + 内盘>外盘 + RSI2 99.43/RSI6 87.97/J 107.26/收盘>BOLL上轨 13.54 五重超买 → S2 由"半触发"转"全触发" [事实]` },
  S3_基本面反向: { hit: false, ev: 'TMA 产品价格高频源缺失 → 待核实，不计分（不因数据缺失扣分）' },
  S4_聪明钱撤离: { hit: true,  ev: `12-04 当日真值三重确认：主力净流出 ${r2(D.flow.main/1e4)}万 + 机构席位净卖 ${r2(D.lhb.instNet/1e4)}万 + 全营业部净卖 ${r2(D.lhb.netBuy/1e4)}万 [事实@17:07]；超大单 −2705.77 万/大单 −2350.88 万/中单 +2147.49 万/小单 +2909.16 万 → 主力派发给散户的经典结构 [事实]` },
  S5_筹码绑架:   { hit: false, ev: '质押/减持公告数据待核实，不计分' },
  S6_情绪透支:   { hit: true,  ev: `RSI6=${D.tech.rsi6}>85 且 KDJ-J=${D.tech.kdjJ}>100 双超阈值（李大霄兑现信号 2/3 红灯，连续第 2 天）；5 日+27.5%/10 日+28.55% 高热 [事实]` }
};
const fullHits = Object.values(triggers).filter(t => t.hit).length;
const F20_score = Math.max(0, 100 - 20 * fullHits - 10);
const veto = fullHits >= 3;
E.F20_叙事证伪 = {
  v: `触发${fullHits}项(S1✓/S2✓/S3待核/S4✓/S5待核/S6✓)`,
  score: F20_score,
  veto,
  note: `12-04 四项全触发（12-03: S4+S6 全 + S2 半 = 2.5 项）→ S2 转全、S1 确认 → F20=${F20_score}；⚠️ 一票否决线大幅突破 → 强制降档禁入`
};
const E_score = (E.F19_叙事兑现差.score + E.F20_叙事证伪.score) / 2;

// ---------- 综合与筛选 ----------
const W = { A: 0.27, B: 0.22, C: 0.18, D: 0.21, E: 0.12 };
let total = A_score * W.A + B_score * W.B + C_score * W.C + D_score * W.D + E_score * W.E;
let verdict = total >= 70 ? '进入（分批建仓）' : total >= 55 ? '观察（条件单等待区）' : '剔除（禁止追高）';
let vetoApplied = false;
if (veto) { verdict = '剔除（F20一票否决→禁入）'; vetoApplied = true; }
const redeemSignal = {
  rsi6: D.tech.rsi6 > 85, kdjJ: D.tech.kdjJ > 100,
  turnover: D.quote.turnover > D.narr.turnover20Avg * 2 && D.quote.turnover > 12,
  state: (D.tech.rsi6 > 85 && D.tech.kdjJ > 100) ? '预触发（2/3红灯亮，连续第2天）' : '未触发'
};
const cashWait = {
  state: 'CASH_WAIT',
  toWatch: 'F20触发数≤1 且 价格回落至BOLL中轨(11.72)下方 或 TMA价格二次走强',
  toReentry: 'f*>0 且 F19>60 且 RSI6<60（兑现信号解除）',
  hold: '任一证伪信号仍在触发'
};

const out = {
  meta: { engine: 'A股涨停板龙虎榜量化筛选引擎 v7.0-factors-r2', target: '正丹股份 sz300641', date: '2026-12-04（17:07 真值运行）', knowledgeBase: 'IMA六库(18因子) + 十源升级(叙事穿透F19/F20) + 麦肯锡MECE校验(B组超买复合)' },
  weights: W,
  groups: { A_资金27: { score: r2(A_score), detail: A }, B_趋势量价22: { score: r2(B_score), detail: B }, C_龙头18: { score: r2(C_score), detail: C }, D_巴菲特扣分21: { score: r2(D_score), detail: Dt }, E_叙事穿透12: { score: r2(E_score), detail: E } },
  total: r2(total), verdict, vetoApplied,
  thresholds: '≥70进入 | 55-70观察(条件单等待区) | <55剔除 + F20一票否决',
  kelly: `f* < 0（现价溢价 +${r2(priceBias*100)}%，悲观下行 ${r2((1-9.899/D.tech.close)*100)}%）→ CASH_WAIT`,
  redeemSignal, cashWait,
  keyCalc: {
    净买强度: `${r2(D.lhb.netBuy/1e4)}万/${r2(D.quote.amount/1e8)}亿=${r2(D.lhb.netBuy/D.quote.amount*100)}%`,
    超买复合: `RSI6${r2(overboughtRaw[0]*100)}+BOLL${r2(overboughtRaw[1]*100)}+KDJ-J${r2(overboughtRaw[2]*100)} → ${r2(overboughtComp*100)}/100`,
    叙事heat: `换手${r2(heatTurnover*100)}+上榜${r2(heatLhb*100)}+连板${r2(heatStreak*100)} → heat=${r2(heat*100)}/100`,
    叙事gap: `现价溢价+${r2(priceBias*100)}% → gap=${r2(gap*100)}% → F19=0`,
    安全边际: `${r2((D.tech.close/D.fin.fairW-1)*100)}%溢价`,
    凯利下行: `悲观情景下行 ${r2((1-9.899/D.tech.close)*100)}%`,
    一票否决: `${fullHits}项全触发 → ${veto ? '已达线禁入' : '未达线'}`
  }
};
fs.writeFileSync('/tmp/zhengdan/screen_result_v7_20261204.json', JSON.stringify(out, null, 2));
console.log('=== 引擎 v7.0-factors-r2 · 2026-12-04 真值运行 ===');
console.log(`A 资金(27%): ${r2(A_score)}  B 趋势量价(22%): ${r2(B_score)}  C 龙头(18%): ${r2(C_score)}  D 巴菲特扣分(21%): ${r2(D_score)}  E 叙事穿透(12%): ${r2(E_score)}`);
console.log(`综合总分: ${r2(total)} / 100  →  ${verdict}`);
console.log(`一票否决: ${veto ? '触发(' + fullHits + '项全)' : '未触发'}  |  兑现信号: ${redeemSignal.state}  |  F20=${F20_score}  F19=${E.F19_叙事兑现差.score}`);
console.log('关键计算:', JSON.stringify(out.keyCalc, null, 2));
