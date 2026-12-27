/**
 * 섹션 병합 → 검증 → output/<사건번호>.json 저장.
 *
 * 섹션 하나가 없어도 멈추지 않는다. 없는 건 `errors`에 이유를 남기고 계속 간다.
 * 다만 수익률은 8대 비용 게이트가 그대로 막는다 (CLAUDE.md #2).
 *
 * 사용:
 *   node tools/merge.mjs 2026타경12345 [--dir output] [--bid 520000000] [--sale 620000000] [--months 18]
 *
 * 읽는 파일: <dir>/<사건번호>.{rights,risk,profit,strategy,context}.json
 * 쓰는 파일: <dir>/<사건번호>.json
 */
import fs from 'node:fs';
import path from 'node:path';
import { extractJson } from '../lib/json-extract.js';
import { calcProfit, computeCosts, MissingCostError } from '../lib/cost-engine.js';
import {
  riskAdjustedSummary,
  withBid,
  withSalePrice,
  withHoldingMonths,
} from '../lib/stress-engine.js';
import { validateResult, SECTIONS } from '../lib/result-schema.js';
import { validateRightsAnalysis } from '../lib/rights-schema.js';
import { validateRiskAnalysis } from '../lib/risk-schema.js';

const args = process.argv.slice(2);
const NAMED = ['dir', 'bid', 'sale', 'months'];
const valueIdx = new Set();
for (const n of NAMED) {
  const i = args.indexOf(`--${n}`);
  if (i >= 0) valueIdx.add(i + 1);
}
const opt = (n) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : null;
};
const numOpt = (n) => {
  const raw = opt(n);
  if (raw === null || raw === undefined || raw === '') return null;
  const v = Number(raw);
  if (!Number.isFinite(v)) {
    console.error(`[인자 오류] --${n} 값이 숫자가 아니다: ${raw}`);
    process.exit(2);
  }
  return v;
};

const caseId = args.find((a, i) => !a.startsWith('--') && !valueIdx.has(i));
if (!caseId) {
  console.error(
    '사용: node tools/merge.mjs <사건번호> [--dir output] [--bid N] [--sale N] [--months N]'
  );
  process.exit(2);
}
const dir = opt('dir') ?? 'output';

/* ── 섹션 읽기. 없으면 errors에 남기고 계속 ── */
const sections = {};
const errors = [];
const warnings = []; // 파싱은 됐지만 사람이 알아야 하는 것
for (const s of SECTIONS) {
  const file = path.join(dir, `${caseId}.${s}.json`);
  if (!fs.existsSync(file)) {
    errors.push({ section: s, reason: `파일 없음: ${file}` });
    continue;
  }
  try {
    const raw = fs.readFileSync(file, 'utf8');
    const x = extractJson(raw);
    if (x.error) throw new Error(x.error);
    if (x.trimmed) warnings.push(`${s}: ${x.trimmed}`);
    sections[s] = x.doc;
  } catch (e) {
    errors.push({ section: s, reason: `JSON 파싱 실패: ${e.message}` });
  }
}

/* ── 에이전트 산출물은 각자 검증기를 통과해야 섹션으로 인정한다 ── */
const SECTION_VALIDATORS = { rights: validateRightsAnalysis, risk: validateRiskAnalysis };
for (const [s, run] of Object.entries(SECTION_VALIDATORS)) {
  if (!sections[s]) continue;
  const r = run(sections[s]);
  if (!r.ok) {
    // 검증 실패한 섹션을 그대로 실으면 틀린 판정이 화면에 뜬다. 실패로 내린다.
    errors.push({
      section: s,
      reason: `검증 실패 ${r.errors.length}건: ${r.errors.map((e) => e.path).join(', ')}`,
    });
    delete sections[s];
  }
}

/* ── 물건 속성 (비용 입력이 아니다) ── */
const num0 = (v) => (Number.isFinite(v) ? v : null);
const doc0 = {
  appraisalWon: num0(sections.profit?.appraisalWon),
  minBidWon: num0(sections.profit?.minBidWon),
};

/* ── 수익 계산 ── */
let profit = null;
let riskAdjusted = null;
const profitInput = sections.profit?.input ?? sections.profit ?? null;

if (!profitInput) {
  profit = {
    blocked: true,
    reason: '수익계산가 결과 없음',
    missing: [{ item: 'profit', label: '수익 입력', reason: '수익계산가 결과 없음' }],
  };
} else {
  let input = profitInput;
  const bid = numOpt('bid') ?? input.winningBid;
  const sale = numOpt('sale') ?? input.salePrice;
  const months = numOpt('months') ?? input.holdingCost?.holdingMonths;
  if (Number.isFinite(bid)) input = withBid(input, bid);
  if (Number.isFinite(sale)) input = withSalePrice(input, sale);
  if (Number.isFinite(months)) input = withHoldingMonths(input, months);

  try {
    profit = calcProfit(input);
  } catch (e) {
    if (!(e instanceof MissingCostError)) throw e;
    // 게이트가 막아도 **이미 확정된 항목의 금액은 남긴다.**
    // 안 남기면 화면에서 체납관리비 5,900,000원까지 "미확정"으로 보여서
    // 사람이 뭘 이미 채웠는지 모른 채 같은 자료를 다시 찾는다.
    profit = { blocked: true, reason: e.message, missing: e.missing, costs: computeCosts(input) };
  }

  const policy = sections.strategy?.policy;
  if (policy) {
    try {
      // 최저매각가 아래로는 입찰 자체가 불가능하다. 탐색 하한으로 쓴다.
      const minBid = Number.isFinite(doc0.minBidWon) ? doc0.minBidWon : 0;
      riskAdjusted = riskAdjustedSummary(input, policy, { maxBid: { min: minBid } });
    } catch (e) {
      errors.push({ section: 'strategy', reason: `위험조정 실패: ${e.message}` });
      delete sections.strategy;
    }
  }
}

// 감정가·최저매각가는 비용 입력이 아니라 물건 자체의 속성이라 문서 최상위에 둔다.
// 여기서 안 올리면 D1 컬럼이 영원히 NULL로 남는다 (실제로 그랬다).
const doc = {
  case_id: caseId,
  analyzedAt: new Date().toISOString().slice(0, 10),
  ...doc0,
  sections,
  errors,
  // 화면에만 찍고 끝내면 나중에 output/*.json만 보고는 뭘 버렸는지 알 수 없다
  warnings,
  profit,
  riskAdjusted,
};

/* ── 검증 후 저장 ── */
const v = validateResult(doc);
const outFile = path.join(dir, `${caseId}.json`);
const won = (n) => `${Math.round(n).toLocaleString('ko-KR')}원`;

console.log(`[병합] ${caseId}`);
console.log(
  `  섹션 ${Object.keys(sections).length}/${SECTIONS.length}` +
    (errors.length ? ` — 실패 ${errors.length}건` : '')
);
for (const e of errors) console.log(`  ✗ ${e.section}: ${e.reason}`);
for (const w of warnings) console.log(`  ⚠ ${w}`);
if (profit?.blocked) {
  console.log(`  수익률: 계산 거부 (미확정 ${profit.missing.length}건)`);
  for (const m of profit.missing) console.log(`      · ${m.label ?? m.item}: ${m.reason}`);
} else if (profit) {
  console.log(`  순이익 ${won(profit.netProfit)} / ROI ${(profit.roiOnTotal * 100).toFixed(2)}%`);
}
if (Number.isFinite(riskAdjusted?.maxBid?.maxBid)) {
  console.log(`  권장 최대입찰가 ${won(riskAdjusted.maxBid.maxBid)}`);
}
for (const w of v.warnings) console.log(`  ⚠ ${w.path}: ${w.message}`);

if (!v.ok) {
  console.error(`\n[검증 실패] ${v.errors.length}건 — 저장하지 않는다`);
  for (const e of v.errors) console.error(`  ✗ ${e.path}: ${e.message}`);
  process.exit(1);
}

fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(outFile, JSON.stringify(doc, null, 2), 'utf8');
console.log(`\n저장 → ${outFile}`);
