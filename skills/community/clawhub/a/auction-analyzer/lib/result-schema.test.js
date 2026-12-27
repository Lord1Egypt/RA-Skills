import test from 'node:test';
import assert from 'node:assert/strict';

import { validateResult, SECTIONS } from './result-schema.js';

/** 5개 섹션이 전부 있고 수익까지 나온 정상 문서 (합성값) */
function doc(overrides = {}) {
  return {
    case_id: '2026타경00000',
    analyzedAt: '2026-09-07',
    sections: Object.fromEntries(SECTIONS.map((s) => [s, { ok: true }])),
    errors: [],
    profit: { netProfit: 12_000_000, roiOnTotal: 0.02 },
    riskAdjusted: null,
    ...overrides,
  };
}

const paths = (r) => r.errors.map((e) => e.path);

test('정상 문서는 통과한다', () => {
  const r = validateResult(doc());
  assert.equal(r.ok, true, JSON.stringify(r.errors, null, 2));
});

test('사건번호가 없으면 잡아낸다', () => {
  assert.ok(paths(validateResult(doc({ case_id: '' }))).includes('case_id'));
});

test('분석일 형식을 검사한다', () => {
  assert.ok(paths(validateResult(doc({ analyzedAt: '2026/09/07' }))).includes('analyzedAt'));
});

/* ───── 실패 섹션 처리 — 이 파이프라인의 핵심 ───── */

test('섹션이 빠졌는데 errors에도 없으면 잡아낸다 (조용한 누락)', () => {
  const d = doc();
  delete d.sections.risk;
  assert.ok(paths(validateResult(d)).includes('sections.risk'));
});

test('errors에 사유를 남긴 섹션 누락은 통과한다', () => {
  const d = doc({ errors: [{ section: 'context', reason: '지오코딩 실패' }] });
  delete d.sections.context;
  const r = validateResult(d);
  assert.equal(r.ok, true, JSON.stringify(r.errors));
});

test('실패로 기록됐는데 내용도 있으면 잡아낸다', () => {
  const r = validateResult(doc({ errors: [{ section: 'risk', reason: '검증 실패' }] }));
  assert.ok(paths(r).includes('sections.risk'));
});

test('권리·리스크가 없으면 경고만 하고 문서는 만든다', () => {
  const d = doc({
    errors: [
      { section: 'rights', reason: '에이전트 실패' },
      { section: 'risk', reason: '에이전트 실패' },
    ],
  });
  delete d.sections.rights;
  delete d.sections.risk;
  const r = validateResult(d);
  assert.equal(r.ok, true, '섹션 실패로 문서 전체를 버리면 아무것도 못 본다');
  assert.equal(r.warnings.length, 2);
});

test('정의되지 않은 섹션은 잡아낸다', () => {
  const d = doc();
  d.sections.appraisal = {};
  assert.ok(paths(validateResult(d)).includes('sections.appraisal'));
});

test('실패 사유가 비면 잡아낸다', () => {
  const d = doc({ errors: [{ section: 'context', reason: '' }] });
  delete d.sections.context;
  assert.ok(paths(validateResult(d)).includes('errors[0].reason'));
});

/* ───── 수익은 값이거나 차단 사유거나 ───── */

test('수익이 없으면 잡아낸다 (화면 빈칸 방지)', () => {
  assert.ok(paths(validateResult(doc({ profit: null }))).includes('profit'));
});

test('차단인데 누락 목록이 비면 잡아낸다', () => {
  const r = validateResult(doc({ profit: { blocked: true, missing: [] } }));
  assert.ok(paths(r).includes('profit.missing'));
});

test('차단은 누락 목록이 있으면 통과한다', () => {
  const r = validateResult(
    doc({ profit: { blocked: true, missing: [{ item: 'repairCost', reason: '견적 없음' }] } })
  );
  assert.equal(r.ok, true, JSON.stringify(r.errors));
});

test('차단이 아닌데 순이익이 숫자가 아니면 잡아낸다', () => {
  assert.ok(paths(validateResult(doc({ profit: { netProfit: null } }))).includes('profit.netProfit'));
});

test('errors가 배열이 아니면 거기서 멈춘다', () => {
  const r = validateResult(doc({ errors: null }));
  assert.equal(r.ok, false);
  assert.ok(paths(r).includes('errors'));
});
