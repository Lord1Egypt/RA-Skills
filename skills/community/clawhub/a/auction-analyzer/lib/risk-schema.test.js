import test from 'node:test';
import assert from 'node:assert/strict';

import {
  RISK_ITEMS,
  RANK_INDEPENDENT_ITEMS,
  computeGrade,
  validateRiskAnalysis,
} from './risk-schema.js';

/** 기본은 "찾아봤고 없더라" 상태 */
function risk(item, o = {}) {
  return {
    item,
    status: '미발견',
    quote: `${item} 자료상 기재 없음`,
    impact: '없음',
    estimatedCostWon: null,
    howToVerify: null,
    unknown_reason: null,
    ...o,
  };
}

const unknown = (item, o = {}) =>
  risk(item, {
    status: '확인불가',
    quote: null,
    impact: '확인불가',
    howToVerify: '해당 서류 열람 필요',
    unknown_reason: '자료 미제공',
    ...o,
  });

function doc(overrides = {}) {
  const risks = overrides.risks ?? RISK_ITEMS.map((i) => risk(i));
  return {
    case_id: '2026타경12345',
    risks,
    unverifiedCount: risks.filter((r) => r.status === '확인불가').length,
    overallGrade: computeGrade(risks),
    notes: [],
    unknown_reason: null,
    ...overrides,
  };
}

/** risks를 바꾸면 개수·등급을 자동으로 맞춘 문서 */
const docWith = (risks, overrides = {}) => doc({ risks, ...overrides });

const paths = (r) => r.errors.map((e) => e.path);
const replace = (item, o) => RISK_ITEMS.map((i) => (i === item ? risk(i, o) : risk(i)));

/* ───────────── 등급 산정 ───────────── */

test('전 항목 미발견이면 낮음', () => {
  assert.equal(computeGrade(RISK_ITEMS.map((i) => risk(i))), '낮음');
});

test('순위 무관 인수 항목 발견이면 높음', () => {
  for (const item of RANK_INDEPENDENT_ITEMS) {
    const risks = replace(item, { status: '발견', impact: '인수', quote: `${item} 신고 있음` });
    assert.equal(computeGrade(risks), '높음', `${item} 발견 시 높음이어야 함`);
  }
});

test('선순위임차인 발견이면 높음', () => {
  const risks = replace('선순위임차인', {
    status: '발견',
    impact: '인수',
    quote: '선순위 대항력 임차인 있음',
  });
  assert.equal(computeGrade(risks), '높음');
});

test('순위 무관 항목이 확인불가면 낮음으로 못 내린다', () => {
  const risks = RISK_ITEMS.map((i) => (i === '유치권' ? unknown(i) : risk(i)));
  assert.equal(computeGrade(risks), '보통');
});

test('확인불가 3건이면 보통', () => {
  const targets = ['위반건축물', '체납국세지방세', '대규모수선'];
  const risks = RISK_ITEMS.map((i) => (targets.includes(i) ? unknown(i) : risk(i)));
  assert.equal(computeGrade(risks), '보통');
});

test('확인불가가 절반(6건) 이상이면 확인불가', () => {
  const targets = RISK_ITEMS.slice(0, 6);
  const risks = RISK_ITEMS.map((i) => (targets.includes(i) ? unknown(i) : risk(i)));
  assert.equal(computeGrade(risks), '확인불가');
});

test('발견이 확인불가보다 우선한다', () => {
  // 확인불가 6건이어도 유치권 발견이면 높음
  const risks = RISK_ITEMS.map((i) => {
    if (i === '유치권') return risk(i, { status: '발견', impact: '인수', quote: '유치권 신고' });
    return RISK_ITEMS.slice(1, 7).includes(i) ? unknown(i) : risk(i);
  });
  assert.equal(computeGrade(risks), '높음');
});

/* ───────────── 문서 검증 ───────────── */

test('정상 문서는 통과한다', () => {
  const r = validateRiskAnalysis(doc());
  assert.equal(r.ok, true, JSON.stringify(r.errors, null, 2));
});

test('항목이 빠지면 잡아낸다 (조용한 미발견 방지)', () => {
  const risks = RISK_ITEMS.filter((i) => i !== '유치권').map((i) => risk(i));
  const r = validateRiskAnalysis(docWith(risks));
  assert.equal(r.ok, false);
  assert.ok(r.errors.some((e) => e.message.includes('유치권')));
});

test('정의되지 않은 항목은 잡아낸다', () => {
  const risks = [...RISK_ITEMS.map((i) => risk(i)), risk('무단증축')];
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(paths(r).includes(`risks[${RISK_ITEMS.length}].item`));
});

test('중복 항목을 잡아낸다', () => {
  const risks = [...RISK_ITEMS.map((i) => risk(i)), risk('유치권')];
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(r.errors.some((e) => e.message.includes('중복')));
});

/* ───────────── 확인불가를 안전으로 접는 것 차단 ───────────── */

test('확인불가인데 영향을 없음으로 적으면 잡아낸다', () => {
  const risks = replace('유치권', {
    status: '확인불가',
    quote: null,
    impact: '없음',
    howToVerify: '집행기록 열람',
  });
  const r = validateRiskAnalysis(docWith(risks));
  assert.equal(r.ok, false);
  assert.ok(paths(r).some((p) => p.endsWith('.impact')));
});

test('확인불가인데 howToVerify가 없으면 잡아낸다', () => {
  const risks = replace('유치권', {
    status: '확인불가',
    quote: null,
    impact: '확인불가',
    howToVerify: null,
  });
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(paths(r).some((p) => p.endsWith('.howToVerify')));
});

test('영향 없음은 미발견일 때만 쓸 수 있다', () => {
  const risks = replace('위반건축물', {
    status: '발견',
    impact: '없음',
    quote: '위반건축물 등재',
  });
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(paths(r).some((p) => p.endsWith('.impact')));
});

test('인용 없는 발견·미발견은 잡아낸다', () => {
  const risks = replace('위반건축물', { status: '미발견', quote: null });
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(paths(r).some((p) => p.endsWith('.quote')));
});

test('순위 무관 인수 항목을 발견했는데 영향이 비용이면 잡아낸다', () => {
  const risks = replace('유치권', { status: '발견', impact: '비용', quote: '유치권 신고 있음' });
  const r = validateRiskAnalysis(docWith(risks));
  const e = r.errors.find((x) => x.path.endsWith('.impact'));
  assert.match(e.message, /§91⑤/);
});

test('발견이 아닌 항목에 금액을 넣으면 잡아낸다 (지어낸 숫자)', () => {
  const risks = replace('대규모수선', {
    status: '확인불가',
    quote: null,
    impact: '확인불가',
    howToVerify: '현장 확인',
    estimatedCostWon: 15_000_000,
  });
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(paths(r).some((p) => p.endsWith('.estimatedCostWon')));
});

/* ───────────── 개수·등급 재계산 ───────────── */

test('확인불가 개수를 틀리게 세면 잡아낸다', () => {
  const risks = RISK_ITEMS.map((i) => (i === '유치권' ? unknown(i) : risk(i)));
  const r = validateRiskAnalysis(docWith(risks, { unverifiedCount: 0 }));
  assert.ok(paths(r).includes('unverifiedCount'));
});

test('등급을 낮게 적으면 잡아낸다', () => {
  const risks = replace('유치권', { status: '발견', impact: '인수', quote: '유치권 신고' });
  const r = validateRiskAnalysis(docWith(risks, { overallGrade: '낮음' }));
  const e = r.errors.find((x) => x.path === 'overallGrade');
  assert.match(e.message, /높음/);
});

test('확인불가 다수를 낮음으로 접으면 잡아낸다', () => {
  const targets = RISK_ITEMS.slice(0, 6);
  const risks = RISK_ITEMS.map((i) => (targets.includes(i) ? unknown(i) : risk(i)));
  const r = validateRiskAnalysis(docWith(risks, { overallGrade: '낮음' }));
  assert.ok(paths(r).includes('overallGrade'));
});

test('열거값 밖의 status는 잡아낸다', () => {
  const risks = replace('유치권', { status: 'not_found' });
  const r = validateRiskAnalysis(docWith(risks));
  assert.ok(paths(r).some((p) => p.endsWith('.status')));
});

/* ───────────── 자유서술 길이 ───────────── */

test('긴 howToVerify는 경고만 남긴다', () => {
  const risks = replace('유치권', {
    status: '확인불가',
    quote: null,
    impact: '확인불가',
    howToVerify: '가'.repeat(81),
  });
  const r = validateRiskAnalysis(docWith(risks));
  assert.equal(r.ok, true, JSON.stringify(r.errors));
  assert.ok(r.warnings.some((w) => w.path.endsWith('.howToVerify')));
});

test('quote는 길어도 경고하지 않는다', () => {
  const risks = replace('위반건축물', { quote: '원'.repeat(300) });
  const r = validateRiskAnalysis(docWith(risks));
  assert.equal(
    r.warnings.some((w) => w.path.endsWith('.quote')),
    false
  );
});
