/**
 * 에이전트 출력 검증 CLI (권리분석 / 리스크 공용).
 *
 * 에이전트가 낸 JSON을 그대로 물려서 돌린다.
 * 오류가 있으면 exit 1 — 그게 에이전트를 다시 돌리라는 신호다.
 *
 * 사용:
 *   node tools/validate.mjs output/2026타경12345.rights.json
 *   node tools/validate.mjs result.json --kind risk
 *   cat result.json | node tools/validate.mjs
 *
 * 종류는 필드로 자동 판별한다. 애매하면 --kind로 지정한다.
 */
import fs from 'node:fs';
import { extractJson } from '../lib/json-extract.js';
import { validateRightsAnalysis } from '../lib/rights-schema.js';
import { validateRiskAnalysis } from '../lib/risk-schema.js';

const args = process.argv.slice(2);
const kindIdx = args.indexOf('--kind');
const explicitKind = kindIdx >= 0 ? args[kindIdx + 1] : null;
// --kind가 없으면 kindIdx가 -1이라 kindIdx+1이 0이 된다.
// 그대로 비교하면 첫 인자(파일 경로)를 제외해버리므로 값 인덱스를 따로 잡는다.
const kindValueIdx = kindIdx >= 0 ? kindIdx + 1 : -1;
const path = args.find((a, i) => !a.startsWith('--') && i !== kindValueIdx);

const VALIDATORS = {
  rights: { label: '권리분석', run: validateRightsAnalysis },
  risk: { label: '리스크', run: validateRiskAnalysis },
};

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

function detectKind(d) {
  if (Array.isArray(d?.risks)) return 'risk';
  if (d?.base_right || Array.isArray(d?.tenants)) return 'rights';
  return null;
}

const kind = explicitKind ?? detectKind(doc);
if (!VALIDATORS[kind]) {
  console.error(
    '[종류 판별 실패] risks 배열도, base_right/tenants도 없다. ' +
      `--kind ${Object.keys(VALIDATORS).join('|')} 로 지정할 것`
  );
  process.exit(3);
}

const { label, run } = VALIDATORS[kind];
const { ok, errors, warnings } = run(doc);

console.log(`[${label}] ${path ?? '(stdin)'}`);

if (errors.length > 0) {
  console.log(`\n오류 ${errors.length}건`);
  for (const e of errors) console.log(`  ✗ ${e.path}\n      ${e.message}`);
}
if (warnings.length > 0) {
  console.log(`\n경고 ${warnings.length}건`);
  for (const w of warnings) console.log(`  ⚠ ${w.path}\n      ${w.message}`);
}
if (ok && warnings.length === 0) console.log('통과 — 오류·경고 없음');
else if (ok) console.log('\n통과 (경고만 있음)');

process.exit(ok ? 0 : 1);
