import test from 'node:test';
import assert from 'node:assert/strict';

import { toRows, checkRows, COST_COLUMNS } from './db-mapping.js';
import { COST_ITEMS } from './cost-engine.js';

/** merge.mjs 결과 문서 모양 (합성값) */
function doc(overrides = {}) {
  return {
    case_id: '2026타경00000',
    analyzedAt: '2026-09-08',
    sections: {
      rights: { risk_grade: '보통' },
      risk: { overallGrade: '확인불가' },
      context: {
        location: {
          address: '서울특별시 강서구 샘플로 101',
          coord: { x: 126.85, y: 37.55 },
        },
      },
    },
    errors: [],
    profit: {
      blocked: true,
      missing: [{ item: 'repairCost', label: '수선·인테리어', reason: '견적 없음' }],
    },
    riskAdjusted: null,
    ...overrides,
  };
}

const okProfit = {
  netProfit: 12_345_678,
  roiOnTotal: 0.0234,
  costs: Object.fromEntries(
    COST_ITEMS.map((i, n) => [i, { amount: (n + 1) * 1_000_000, basis: `${i} 근거` }])
  ),
};

test('차단 상태면 순이익·ROI를 NULL로 넘긴다', () => {
  const { property } = toRows(doc());
  assert.equal(property.net_profit_won, null);
  assert.equal(property.roi_on_total, null);
  assert.equal(property.blocked, 1);
  assert.equal(property.missing_count, 1);
});

test('확정 상태면 순이익이 실린다', () => {
  const { property } = toRows(doc({ profit: okProfit }));
  assert.equal(property.net_profit_won, 12_345_678);
  assert.equal(property.blocked, 0);
  assert.equal(property.missing_count, 0);
});

test('주소·좌표를 context에서 가져온다', () => {
  const { property } = toRows(doc());
  assert.equal(property.address, '서울특별시 강서구 샘플로 101');
  assert.equal(property.x, 126.85);
});

test('지오코딩 실패면 좌표는 NULL이지 0이 아니다', () => {
  const d = doc();
  d.sections.context.location = {
    address: '가상주소',
    coord: null,
    unknown_reason: '지오코딩 실패',
  };
  const { property } = toRows(d);
  assert.equal(property.x, null);
  assert.equal(property.y, null);
});

test('등급 두 개를 각각 옮긴다', () => {
  const { property } = toRows(doc());
  assert.equal(property.risk_grade, '확인불가');
  assert.equal(property.rights_grade, '보통');
});

test('섹션이 통째로 없어도 NULL로 넘어간다', () => {
  const { property } = toRows(doc({ sections: {} }));
  assert.equal(property.risk_grade, null);
  assert.equal(property.address, null);
});

/* ───── 8대 비용 ───── */

test('비용 8개가 컬럼으로 매핑된다', () => {
  const { costs } = toRows(doc({ profit: okProfit }));
  for (const [n, item] of COST_ITEMS.entries()) {
    assert.equal(costs[COST_COLUMNS[item]], (n + 1) * 1_000_000, item);
  }
  assert.equal(Object.keys(JSON.parse(costs.basis_json)).length, 8);
});

test('미확정 비용은 0이 아니라 NULL이다', () => {
  const { costs } = toRows(doc());
  for (const item of COST_ITEMS) {
    assert.equal(costs[COST_COLUMNS[item]], null, `${item}이 0으로 채워졌다`);
  }
  assert.equal(JSON.parse(costs.missing_json).length, 1);
});

test('차단이 아니면 missing_json은 비어 있다', () => {
  const { costs } = toRows(doc({ profit: okProfit }));
  assert.deepEqual(JSON.parse(costs.missing_json), []);
});

/* ───── 저장 전 검사 ───── */

test('정상 행은 통과한다', () => {
  assert.deepEqual(checkRows(toRows(doc())), []);
  assert.deepEqual(checkRows(toRows(doc({ profit: okProfit }))), []);
});

test('사건번호·분석일 누락을 잡아낸다', () => {
  assert.ok(checkRows(toRows(doc({ case_id: '' }))).some((e) => /case_id/.test(e)));
  assert.ok(checkRows(toRows(doc({ analyzedAt: '2026/09/08' }))).some((e) => /analyzed_at/.test(e)));
});

test('차단인데 순이익이 실린 모순을 잡아낸다', () => {
  const rows = toRows(doc());
  rows.property.net_profit_won = 999; // 손으로 어긋나게 만든 상태
  assert.ok(checkRows(rows).some((e) => /차단됐는데/.test(e)));
});

test('차단이 아닌데 순이익이 없는 모순을 잡아낸다', () => {
  const rows = toRows(doc({ profit: { netProfit: null, roiOnTotal: null, costs: {} } }));
  assert.ok(checkRows(rows).some((e) => /순이익이 없음/.test(e)));
});
