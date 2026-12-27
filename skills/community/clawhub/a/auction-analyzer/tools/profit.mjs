/**
 * 수익계산가 출력 → cost-engine 실행 CLI.
 *
 * 에이전트는 값만 채운다. 계산은 여기서 한다.
 * 8대 비용 중 하나라도 null이면 수익률 대신 누락 목록을 찍고 exit 1 — 그게 게이트다.
 *
 * 사용:
 *   node tools/profit.mjs output/2026타경12345.profit.json --bid 520000000 --sale 620000000 --months 18
 */
import fs from 'node:fs';
import { extractJson } from '../lib/json-extract.js';
import { mergePreset } from '../lib/preset.js';
import { calcProfit, MissingCostError, COST_LABELS, COST_ITEMS } from '../lib/cost-engine.js';
import { withBid, withSalePrice, withHoldingMonths } from '../lib/stress-engine.js';

const args = process.argv.slice(2);
const NUM_FLAGS = ['bid', 'sale', 'months'];
const STR_FLAGS = ['preset'];
const flagValueIdx = new Set();
/** 값이 숫자가 아니면 조용히 무시하지 않고 멈춘다. 조용히 무시하면 오답이 나온다. */
const flag = (name) => {
  const i = args.indexOf(`--${name}`);
  if (i < 0) return null;
  const v = Number(args[i + 1]);
  if (!Number.isFinite(v)) {
    console.error(`[인자 오류] --${name} 값이 숫자가 아니다: ${args[i + 1]}`);
    process.exit(2);
  }
  return v;
};
for (const n of [...NUM_FLAGS, ...STR_FLAGS]) {
  const i = args.indexOf(`--${n}`);
  if (i >= 0) flagValueIdx.add(i + 1);
}
const strFlag = (n) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : null;
};
const path = args.find((a, i) => !a.startsWith('--') && !flagValueIdx.has(i));

let doc;
try {
  const raw = path ? fs.readFileSync(path, 'utf8') : fs.readFileSync(0, 'utf8');
  const x = extractJson(raw);
  if (x.error) throw new Error(x.error);
  if (x.trimmed) console.error(`[주의] ${x.trimmed}`);
  doc = x.doc;
} catch (e) {
  console.error(`[파싱 실패] ${e.message}`);
  process.exit(2);
}

// 에이전트 문서(`{case_id, input}`)든 입력 객체 자체든 받는다
let input = doc.input ?? doc;

const presetPath = strFlag('preset');
if (presetPath) {
  const px = extractJson(fs.readFileSync(presetPath, 'utf8'));
  if (px.error) {
    console.error(`[프리셋 파싱 실패] ${presetPath}: ${px.error}`);
    process.exit(2);
  }
  input = mergePreset(input, px.doc.input);
  console.error(`[프리셋] ${px.doc.name ?? presetPath} — ${px.doc.source ?? ''}`);
}

// 가정값은 CLI가 이긴다. 파생 필드(취득가·매도가·보유개월)는 헬퍼가 같이 채운다.
const bid = flag('bid') ?? input.winningBid;
const sale = flag('sale') ?? input.salePrice;
const months = flag('months') ?? input.holdingCost?.holdingMonths;
if (Number.isFinite(bid)) input = withBid(input, bid);
if (Number.isFinite(sale)) input = withSalePrice(input, sale);
if (Number.isFinite(months)) input = withHoldingMonths(input, months);

const won = (n) => `${Math.round(n).toLocaleString('ko-KR')}원`;

try {
  const r = calcProfit(input);
  console.log(`[수익계산] ${doc.case_id ?? path ?? '(stdin)'}`);
  for (const k of COST_ITEMS) {
    console.log(`  ${COST_LABELS[k].padEnd(10)} ${won(r.costs[k].amount).padStart(16)}`);
  }
  console.log(`  ${'─'.repeat(28)}`);
  console.log(`  비용 합계    ${won(r.totalCost).padStart(16)}`);
  console.log(`  총 투자      ${won(r.totalInvestment).padStart(16)}`);
  console.log(`  순이익       ${won(r.netProfit).padStart(16)}`);
  console.log(`  ROI(총투자)  ${(r.roiOnTotal * 100).toFixed(2)}%`);
  if (r.roiOnEquity !== null) console.log(`  ROI(자기자본) ${(r.roiOnEquity * 100).toFixed(2)}%`);
  for (const w of r.warnings) console.log(`  ⚠ ${w}`);
} catch (e) {
  if (!(e instanceof MissingCostError)) throw e;
  console.log(`[계산 거부] 미확정 ${e.missing.length}건 — 수익률 산출 불가`);
  for (const m of e.missing) console.log(`  ✗ ${m.label}\n      ${m.reason}`);
  process.exit(1);
}
