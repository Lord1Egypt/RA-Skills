/**
 * 전략가 정책 → 위험조정 역산 CLI.
 *
 * 상한가는 전략가가 정하지 않는다. 여기서 정책을 넣고 `solveMaxBid()`가 역산한다.
 * 확률은 쓰지 않는다. 방어값을 넣었을 때 얼마까지 써도 남는지를 결정론으로 낸다.
 *
 * 사용:
 *   node tools/strategy.mjs <profit.json> <strategy.json> [--scenario 기본] [--target 0]
 */
import fs from 'node:fs';
import { extractJson } from '../lib/json-extract.js';
import { mergePreset } from '../lib/preset.js';
import {
  riskAdjustedSummary,
  solveMaxBid,
  withBid,
  withSalePrice,
  withHoldingMonths,
} from '../lib/stress-engine.js';

const args = process.argv.slice(2);
const NAMED = ['scenario', 'target', 'bid', 'sale', 'months', 'preset'];
const valueIdx = new Set();
for (const n of NAMED) {
  const i = args.indexOf(`--${n}`);
  if (i >= 0) valueIdx.add(i + 1);
}
const opt = (n) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : null;
};
/** null/undefined/빈문자를 0으로 바꾸지 않는다. Number(null)===0 이 조용한 오답을 만든다. */
const numOpt = (n, fallback) => {
  const raw = opt(n);
  if (raw === null || raw === undefined || raw === '') {
    return Number.isFinite(fallback) ? fallback : null;
  }
  const v = Number(raw);
  if (!Number.isFinite(v)) {
    console.error(`[인자 오류] --${n} 값이 숫자가 아니다: ${raw}`);
    process.exit(2);
  }
  return v;
};
const files = args.filter((a, i) => !a.startsWith('--') && !valueIdx.has(i));

const read = (p) => {
  try {
    const raw = fs.readFileSync(p, 'utf8');
    const x = extractJson(raw);
    if (x.error) throw new Error(x.error);
    if (x.trimmed) console.error(`[주의] ${p}: ${x.trimmed}`);
    return x.doc;
  } catch (e) {
    console.error(`[파싱 실패] ${p}: ${e.message}`);
    process.exit(2);
  }
};

if (files.length < 1 || (files.length < 2 && !args.includes('--preset'))) {
  console.error(
    '사용: node tools/strategy.mjs <profit.json> <strategy.json> [--scenario 이름]\n' +
      '      node tools/strategy.mjs <profit.json> --preset presets/conservative.json'
  );
  process.exit(2);
}
const profitDoc = read(files[0]);
// 전략가 결과 없이 프리셋 정책만으로도 돌릴 수 있게 한다. 물건마다 전략가를 부를 필요는 없다.
const presetPath = opt('preset');
const preset = presetPath ? read(presetPath) : null;
const stratDoc = files[1] ? read(files[1]) : preset;

let input = profitDoc.input ?? profitDoc;
// 프리셋은 정책만이 아니라 입력 기본값도 준다. 이걸 안 깔면 정책으로도 못 채우는
// 항목(매수주체 등)이 남아서 상한가 역산이 통째로 막힌다.
if (preset?.input) input = mergePreset(input, preset.input);
const policy = stratDoc.policy ?? stratDoc;

// 시나리오는 매도가·보유기간 가정이다. 지정 없으면 기본, 그것도 없으면 첫 번째.
const scenarios = stratDoc.scenarios ?? [];
const wanted = opt('scenario');
const sc =
  scenarios.find((s) => s.name === wanted) ??
  scenarios.find((s) => s.name === '기본') ??
  scenarios[0];
if (sc) {
  if (Number.isFinite(sc.salePrice)) input = withSalePrice(input, sc.salePrice);
  if (Number.isFinite(sc.holdingMonths)) input = withHoldingMonths(input, sc.holdingMonths);
}

// 프리셋만으로 돌릴 때는 시나리오가 없다. 그때 매도가·보유기간을 직접 준다.
// 명시 인자가 시나리오보다 우선한다 — 방금 손으로 넣은 값이 저장된 가정에 지면 안 된다.
const saleOpt = numOpt('sale', null);
const monthsOpt = numOpt('months', null);
if (Number.isFinite(saleOpt)) input = withSalePrice(input, saleOpt);
if (Number.isFinite(monthsOpt)) input = withHoldingMonths(input, monthsOpt);

const bid = numOpt('bid', input.winningBid);
if (Number.isFinite(bid)) input = withBid(input, bid);

const targetProfit = numOpt('target', 0) ?? 0;
const won = (n) => (Number.isFinite(n) ? `${Math.round(n).toLocaleString('ko-KR')}원` : '—');
const blockers = stratDoc.blockers ?? [];
const tail = () => {
  for (const b of blockers) console.log(`  ⛔ ${b}`);
  if (blockers.length > 0) console.log('  → 인수액 미상 항목이 있다. 위 상한가는 참고치일 뿐이다.');
  if (stratDoc.conclusion) console.log(`\n결론: ${stratDoc.conclusion}`);
};

console.log(`[위험조정] ${profitDoc.case_id ?? stratDoc.case_id ?? files[0]}`);
console.log(`  정책 출처   ${policy.source ?? '(없음)'}`);
if (sc) console.log(`  시나리오    ${sc.name} — 매도 ${won(sc.salePrice)} / ${sc.holdingMonths}개월`);

/* 입찰가가 없으면 스트레스·손익분기·보유구간은 계산할 대상이 없다.
 * 그때 필요한 건 하나뿐이다: 얼마까지 써도 되는가. 상한가만 역산한다. */
if (!Number.isFinite(bid)) {
  const m = solveMaxBid(input, policy, { targetProfit });
  console.log(`\n입찰가 미지정 — 상한가만 역산한다 (--bid 주면 전체 산출)`);
  console.log(
    `권장 최대입찰가 ${won(m.maxBid)}` +
      (m.unknown_reason ? ` — ${m.unknown_reason}` : ` (목표 순이익 ${won(targetProfit)})`)
  );
  tail();
  process.exit(0);
}

const r = riskAdjustedSummary(input, policy, { maxBid: { targetProfit } });

if (r.stressed?.blocked) {
  console.log(`\n[스트레스 차단] ${r.stressed.reason}`);
  for (const m of r.stressed.missing ?? []) console.log(`  ✗ ${m.label ?? m.item}: ${m.reason}`);
  process.exit(1);
}

console.log(`\n방어값 적용 ${r.stressed.applied.length}건`);
for (const a of r.stressed.applied) console.log(`  · ${a.label ?? a.item}`);

console.log(`\n스트레스 순이익 ${won(r.stressed.netProfit)}`);
console.log(
  `권장 최대입찰가 ${won(r.maxBid.maxBid)}` +
    (r.maxBid.unknown_reason
      ? ` — ${r.maxBid.unknown_reason}`
      : ` (목표 순이익 ${won(targetProfit)})`)
);
const f = r.salePriceFloor;
// floor·margin은 각각 따로 없을 수 있다. 없는 걸 0%로 찍으면 그건 거짓말이다.
let floorNote = '';
if (f.unknown_reason) floorNote = ` — ${f.unknown_reason}`;
else if (f.belowExpected) floorNote = ' ⛔ 예상 매도가가 손익분기 아래 — 예상대로 팔아도 손실';
else if (Number.isFinite(f.marginFromExpected)) {
  floorNote = ` (예상 대비 하락 여력 ${(f.marginFromExpected * 100).toFixed(1)}%)`;
}
console.log(`매도가 손익분기 ${won(f.floor)}${floorNote}`);

const ranges = (r.holding.profitableRanges ?? []).map((x) => `${x.from}~${x.to}개월`).join(', ');
console.log(`흑자 보유구간 ${ranges || '없음'}${r.holding.unknown_reason ? ` — ${r.holding.unknown_reason}` : ''}`);
if (r.holding.hasTaxCliff) console.log('  ⚠ 양도세 계단(12·24개월)으로 구간이 끊긴다');

// blockers가 있으면 상한가는 참고치다. 마지막에 남긴다.
tail();
