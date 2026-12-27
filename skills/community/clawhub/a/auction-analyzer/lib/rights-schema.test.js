import test from 'node:test';
import assert from 'node:assert/strict';

import {
  validateRightsAnalysis,
  isValidDate,
  nextDay,
  isTenantSeniorToBaseRight,
  priorityDate,
} from './rights-schema.js';

/**
 * 이 테스트가 지키는 법리 (legalize-cli로 원문 대조, 2026-09-01):
 *  - 주택임대차보호법 §3① : 대항력은 인도 + 주민등록 "다음 날"부터
 *  - 대법원 99다9981      : "다음 날"은 다음 날 오전 0시
 *  - 대법원 99다9981, 2001다30902 : 대항력(0시) vs 등기(9시) → 같은 날이면 임차인 우선
 *  - 대법원 97다22393, 98다26002  : 확정일자가 대항요건보다 앞/당일이면 우선변제권도 익일 기준
 *  - 대법원 2005다33039   : 임차권등기명령 등기를 마쳤으면 배당요구 없이도 배당 참가
 */

/* ───────────── 날짜 유틸 ───────────── */

test('존재하지 않는 날짜는 거른다', () => {
  assert.equal(isValidDate('2026-02-30'), false);
  assert.equal(isValidDate('2026-13-01'), false);
  assert.equal(isValidDate('2026-2-1'), false); // 자리수 미달
  assert.equal(isValidDate('2026-02-28'), true);
});

test('nextDay는 월·연·윤년 경계를 넘는다', () => {
  assert.equal(nextDay('2026-03-31'), '2026-04-01');
  assert.equal(nextDay('2026-12-31'), '2027-01-01');
  assert.equal(nextDay('2024-02-28'), '2024-02-29'); // 윤년
  assert.equal(nextDay('2026-02-28'), '2026-03-01'); // 평년
  assert.equal(nextDay('없는날짜'), null);
});

/* ───────────── 대항력 선후 — 같은 날 규칙 ───────────── */

test('대항력 발생일이 등기일보다 빠르면 임차인 선순위', () => {
  assert.equal(isTenantSeniorToBaseRight('2020-03-10', '2020-03-12'), true);
});

test('대항력 발생일 == 등기일이면 임차인이 이긴다 (0시 vs 9시)', () => {
  // 전입 03-11 → 대항력 03-12. 근저당도 03-12. 대법원 99다9981
  assert.equal(isTenantSeniorToBaseRight('2020-03-12', '2020-03-12'), true);
});

test('전입신고일 == 등기일이면 임차인이 진다', () => {
  // 전입 03-12 → 대항력 03-13. 근저당 03-12.
  assert.equal(isTenantSeniorToBaseRight(nextDay('2020-03-12'), '2020-03-12'), false);
});

test('날짜가 없으면 판정하지 않는다', () => {
  assert.equal(isTenantSeniorToBaseRight(null, '2020-03-12'), null);
  assert.equal(isTenantSeniorToBaseRight('2020-03-12', null), null);
});

/* ───────────── 우선변제권 발생일 ───────────── */

test('확정일자가 전입 이전·당일이면 우선변제권도 대항력과 같이 익일', () => {
  assert.equal(priorityDate('2021-04-02', '2021-04-02'), '2021-04-03');
  assert.equal(priorityDate('2021-04-02', '2021-03-30'), '2021-04-03');
});

test('확정일자가 나중이면 그 날짜가 기준', () => {
  assert.equal(priorityDate('2021-04-02', '2021-06-15'), '2021-06-15');
});

/* ───────────── 문서 검증 ───────────── */

function tenant(overrides = {}) {
  return {
    name: '김임차',
    moveInDate: '2021-04-02',
    opposingPowerDate: '2021-04-03',
    fixedDate: '2021-04-02',
    occupying: true,
    deposit: 520000000,
    monthlyRent: 0,
    demandedDistribution: true,
    distributionDeadline: '2026-08-10',
    withinDeadline: true,
    distributionEligible: true,
    leaseRegistrationOrder: false,
    hasOpposingPower: true,
    seniorToBaseRight: false,
    assumedByBuyer: false,
    reason: '대항력 발생일이 말소기준권리보다 늦어 후순위',
    quote: '전입신고일 2021-04-02 / 확정일자 2021-04-02',
    unknown_reason: null,
    ...overrides,
  };
}

function doc(overrides = {}) {
  return {
    case_id: '2026타경12345',
    base_right: {
      type: '근저당권',
      date: '2020-03-12',
      holder: '가상은행 A',
      amount: 780000000,
      rank: 2,
      confidence: '후보',
      quote: '순위 2 근저당권 2020-03-12 채권최고액 780,000,000원',
      unknown_reason: null,
    },
    registry_entries: [
      {
        rank: 3,
        type: '전세권',
        date: '2021-04-01',
        holder: '김임차',
        amount: 520000000,
        relation: '후순위',
        outcome: '소멸',
        quote: '순위 3 전세권 2021-04-01 보증금 520,000,000원',
        unknown_reason: null,
      },
    ],
    assumed_rights: [],
    tenants: [tenant()],
    assumed_deposit_total: null,
    assumed_deposit_unknown_reason: '배당표 확정 전 미배당액 산정 불가',
    risk_grade: '낮음',
    notes: [],
    unknown_reason: null,
    ...overrides,
  };
}

const paths = (r) => r.errors.map((e) => e.path);

test('정상 문서는 통과한다', () => {
  const r = validateRightsAnalysis(doc());
  assert.equal(r.ok, true, JSON.stringify(r.errors, null, 2));
});

test('대항력 발생일을 전입신고 당일로 적으면 잡아낸다', () => {
  const r = validateRightsAnalysis(doc({ tenants: [tenant({ opposingPowerDate: '2021-04-02' })] }));
  assert.equal(r.ok, false);
  assert.ok(paths(r).includes('tenants[0].opposingPowerDate'));
  assert.match(r.errors.find((e) => e.path === 'tenants[0].opposingPowerDate').message, /§3①/);
});

test('같은 날 임차인을 후순위로 적으면 잡아낸다', () => {
  // 전입 03-11 → 대항력 03-12 == 근저당 03-12 → 선순위여야 한다
  const r = validateRightsAnalysis(
    doc({
      tenants: [
        tenant({
          moveInDate: '2020-03-11',
          opposingPowerDate: '2020-03-12',
          seniorToBaseRight: false,
          assumedByBuyer: false,
        }),
      ],
    })
  );
  assert.equal(r.ok, false);
  assert.ok(paths(r).includes('tenants[0].seniorToBaseRight'));
});

test('배당 자격을 대항력 순위와 혼동하면 잡아낸다', () => {
  // 후순위여도 확정일자 + 종기내 배당요구면 배당에는 참가한다
  const r = validateRightsAnalysis(doc({ tenants: [tenant({ distributionEligible: false })] }));
  assert.equal(r.ok, false);
  const e = r.errors.find((x) => x.path === 'tenants[0].distributionEligible');
  assert.match(e.message, /대항력 순위와 배당 자격은 별개/);
});

test('임차권등기명령 등기가 있으면 배당요구 없이도 배당 자격이 선다', () => {
  const ok = validateRightsAnalysis(
    doc({
      tenants: [
        tenant({
          demandedDistribution: false,
          withinDeadline: null,
          leaseRegistrationOrder: true,
          distributionEligible: true,
        }),
      ],
    })
  );
  assert.equal(
    paths(ok).includes('tenants[0].distributionEligible'),
    false,
    JSON.stringify(ok.errors)
  );
});

test('선순위인데 배당요구를 안 했으면 인수해야 한다', () => {
  const r = validateRightsAnalysis(
    doc({
      tenants: [
        tenant({
          moveInDate: '2019-01-01',
          opposingPowerDate: '2019-01-02',
          seniorToBaseRight: true,
          demandedDistribution: false,
          withinDeadline: null,
          distributionEligible: false,
          assumedByBuyer: false, // 모순
        }),
      ],
    })
  );
  assert.ok(paths(r).includes('tenants[0].assumedByBuyer'));
});

test('후순위인데 인수한다고 하면 잡아낸다', () => {
  const r = validateRightsAnalysis(doc({ tenants: [tenant({ assumedByBuyer: true })] }));
  assert.ok(paths(r).includes('tenants[0].assumedByBuyer'));
});

test('점유가 없으면 대항력이 성립하지 않는다', () => {
  const r = validateRightsAnalysis(
    doc({ tenants: [tenant({ occupying: false, hasOpposingPower: true })] })
  );
  assert.ok(paths(r).includes('tenants[0].hasOpposingPower'));
});

/* ───────────── 등기 항목 ───────────── */

test('영어 라벨을 쓰면 잡아낸다', () => {
  const d = doc();
  d.registry_entries[0].relation = 'junior_to_base_right';
  const r = validateRightsAnalysis(d);
  assert.ok(paths(r).includes('registry_entries[0].relation'));
});

test('날짜와 선후 판정이 어긋나면 잡아낸다', () => {
  const d = doc();
  d.registry_entries[0].relation = '선순위'; // 2021-04-01은 2020-03-12보다 뒤
  const r = validateRightsAnalysis(d);
  const e = r.errors.find((x) => x.path === 'registry_entries[0].relation');
  assert.match(e.message, /날짜상 후순위/);
});

test('말소기준권리와 같은 날 등기는 접수번호 없이 판정 불가 — 경고', () => {
  const d = doc();
  d.registry_entries[0].date = '2020-03-12';
  d.registry_entries[0].relation = '후순위';
  const r = validateRightsAnalysis(d);
  assert.ok(r.warnings.some((w) => w.path === 'registry_entries[0].relation'));
});

test('해당없음은 선후 대조를 건너뛴다 (소유권 등기 등)', () => {
  const d = doc();
  d.registry_entries[0] = {
    rank: 1,
    type: '소유권',
    date: '2016-09-30',
    holder: '홍길동',
    amount: null,
    relation: '해당없음',
    outcome: '해당없음',
    quote: '순위 1 소유권 2016-09-30',
    unknown_reason: null,
  };
  const r = validateRightsAnalysis(d);
  assert.equal(r.ok, true, JSON.stringify(r.errors));
});

/* ───────────── 근거·등급 ───────────── */

test('말소기준권리를 지목했으면 인용이 있어야 한다', () => {
  const d = doc();
  d.base_right.quote = null;
  const r = validateRightsAnalysis(d);
  assert.ok(paths(r).includes('base_right.quote'));
});

test('말소기준권리를 못 찾으면 위험등급은 확인불가', () => {
  const d = doc();
  d.base_right = {
    type: null,
    date: null,
    confidence: '확인불가',
    unknown_reason: '등기부 미제공',
  };
  const r = validateRightsAnalysis(d);
  assert.ok(paths(r).includes('risk_grade'));
});

test('순위 무관 인수 권리가 있으면 위험등급은 높음', () => {
  const r = validateRightsAnalysis(doc({ assumed_rights: [{ type: '유치권' }] }));
  assert.ok(paths(r).includes('risk_grade'));
});

test('인수 임차인이 없는데 인수 보증금이 잡히면 잡아낸다', () => {
  const r = validateRightsAnalysis(doc({ assumed_deposit_total: 520000000 }));
  assert.ok(paths(r).includes('assumed_deposit_total'));
});

test('인수 보증금이 null이면 이유를 남겨야 한다', () => {
  const r = validateRightsAnalysis(doc({ assumed_deposit_unknown_reason: null }));
  assert.ok(paths(r).includes('assumed_deposit_unknown_reason'));
});

test('확정 판정은 경고를 남긴다 (사람이 등기부로 재확인해야 함)', () => {
  const d = doc();
  d.base_right.confidence = '확정';
  const r = validateRightsAnalysis(d);
  assert.ok(r.warnings.some((w) => w.path === 'base_right.confidence'));
});

/* ───────────── 자유서술 길이 ───────────── */

test('긴 자유서술은 경고를 남긴다 (판정은 막지 않는다)', () => {
  const long =
    '임차인 김임차: 대항력 후순위. 배당요구종기(2026-08-10) 내 요구했으나 선순위가 아니므로 배당 불가. ' +
    '명도 대상이므로 명도비 발생 예상되며 현장 확인 후 재산정 필요.';
  const r = validateRightsAnalysis(doc({ notes: [long] }));
  assert.equal(r.ok, true, '길이는 error가 아니라 warning이어야 함');
  assert.ok(r.warnings.some((w) => w.path === 'notes[0]'));
});

test('reason이 길면 경고한다', () => {
  const r = validateRightsAnalysis(
    doc({ tenants: [tenant({ reason: '가'.repeat(81) })] })
  );
  assert.ok(r.warnings.some((w) => w.path === 'tenants[0].reason'));
});

test('quote는 길어도 경고하지 않는다 (원문 인용)', () => {
  const r = validateRightsAnalysis(
    doc({ tenants: [tenant({ quote: '원'.repeat(300) })] })
  );
  assert.equal(r.warnings.some((w) => w.path.endsWith('.quote')), false);
});

test('80자 이내면 조용하다', () => {
  const r = validateRightsAnalysis(
    doc({ tenants: [tenant({ reason: '대항력 2021-04-03 > 기준권리 2020-03-12 → 후순위' })] })
  );
  assert.equal(r.warnings.some((w) => w.path === 'tenants[0].reason'), false);
});

/* ───────────── 대항력 성립 vs 대항 가능 (민사집행법 §91③) ───────────── */

test('전입 + 점유가 확인되면 후순위여도 대항력은 성립한다', () => {
  // 2차 에이전트 실행에서 실제로 나온 오판: 후순위라고 hasOpposingPower를 false로 적음
  const r = validateRightsAnalysis(
    doc({ tenants: [tenant({ hasOpposingPower: false, seniorToBaseRight: false })] })
  );
  assert.equal(r.ok, false);
  const e = r.errors.find((x) => x.path === 'tenants[0].hasOpposingPower');
  assert.match(e.message, /§3①/);
  assert.match(e.message, /§91③/);
});

test('전입신고일이 없으면 대항력이 성립할 수 없다', () => {
  const r = validateRightsAnalysis(
    doc({
      tenants: [
        tenant({ moveInDate: null, opposingPowerDate: null, hasOpposingPower: true }),
      ],
    })
  );
  assert.ok(paths(r).includes('tenants[0].hasOpposingPower'));
});

test('후순위 대항력 임차인은 인수하지 않지만 대항력 표시는 true로 남는다', () => {
  const r = validateRightsAnalysis(
    doc({
      tenants: [tenant({ hasOpposingPower: true, seniorToBaseRight: false, assumedByBuyer: false })],
    })
  );
  assert.equal(r.ok, true, JSON.stringify(r.errors));
});
