/**
 * CLI 회귀 테스트.
 *
 * 여기 있는 케이스는 전부 실제로 났던 버그다.
 * 특히 `winningBid: null` → `Number(null) === 0` → 낙찰가 0원으로 조용히 계산된 건은
 * 에러 없이 그럴듯한 숫자를 내놨다. 그게 이 프로젝트에서 제일 나쁜 실패다.
 *
 * 픽스처는 전부 합성값이다. 실제 사건이 아니다.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const toolsDir = path.dirname(fileURLToPath(import.meta.url));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'auction-cli-'));
const write = (name, obj) => {
  const p = path.join(dir, name);
  fs.writeFileSync(p, JSON.stringify(obj), 'utf8');
  return p;
};
const run = (script, args) => {
  const r = spawnSync(process.execPath, [path.join(toolsDir, script), ...args], {
    encoding: 'utf8',
  });
  return { code: r.status, out: `${r.stdout}${r.stderr}` };
};

/** 수익계산가가 아무것도 못 찾았을 때의 출력 모양 — 전부 null */
const emptyProfit = {
  case_id: '2026타경00000',
  input: {
    winningBid: null,
    salePrice: null,
    acquisitionTax: { exclusiveAreaSqm: 84.97 },
    registrationCost: {},
    evictionCost: {},
    arrearsCost: {},
    repairCost: {},
    brokerageFee: {},
    holdingCost: {},
    capitalGainsTax: {},
  },
};

const strategy = {
  case_id: '2026타경00000',
  policy: {
    source: '테스트 정책 2026-09-07',
    items: {
      acquisitionTax: { buyerType: 'individual', housingCount: 1 },
      registrationCost: {
        judicialScrivenerFee: 800_000,
        bondPurchaseAmount: 9_000_000,
        bondDiscountRate: 0.08,
        stampAndMisc: 300_000,
      },
      evictionCost: {
        occupantType: 'forcedExecution',
        deliveryOrderFee: 500_000,
        executionFee: 6_800_000,
        storageFee: 1_200_000,
      },
      arrearsCost: { commonAreaArrears: 2_000_000 },
      repairCost: {
        areaPyeong: 25.7,
        unitPricePerPyeong: 1_500_000,
        capitalExpenditureWon: 20_000_000,
      },
      holdingCost: {
        acquisitionDate: '2026-03-02',
        isUrbanAreaTaxZone: true,
        publicPrice: 400_000_000,
        loanPrincipal: 300_000_000,
        loanAnnualRate: 0.05,
        vacancyMonths: 2,
        monthlyMaintenance: 200_000,
      },
    },
    overrides: {},
  },
  scenarios: [{ name: '기본', salePrice: 620_000_000, holdingMonths: 18, why: '실거래 중앙값' }],
  blockers: [],
  conclusion: '테스트',
};

const emptyPath = write('empty.json', emptyProfit);
const stratPath = write('strategy.json', strategy);

/* ───────────── profit.mjs ───────────── */

test('profit: 값이 비면 수익률 대신 누락 목록을 내고 exit 1', () => {
  const r = run('profit.mjs', [emptyPath]);
  assert.equal(r.code, 1);
  assert.match(r.out, /계산 거부/);
  assert.doesNotMatch(r.out, /ROI/, '게이트가 열려 수익률이 나오면 안 된다');
});

test('profit: 8대 비용이 전부 차면 수익률을 낸다', () => {
  const full = write('full.json', {
    case_id: '2026타경00000',
    input: {
      acquisitionTax: { buyerType: 'individual', housingCount: 1, exclusiveAreaSqm: 84.97 },
      registrationCost: {
        judicialScrivenerFee: 800_000,
        bondPurchaseAmount: 9_000_000,
        bondDiscountRate: 0.08,
        stampAndMisc: 300_000,
      },
      evictionCost: { occupantType: 'vacant' },
      arrearsCost: { commonAreaArrears: 1_200_000 },
      repairCost: { explicitAmount: 25_000_000, capitalExpenditureWon: 15_000_000 },
      brokerageFee: {},
      holdingCost: {
        acquisitionDate: '2026-03-02',
        isUrbanAreaTaxZone: true,
        publicPrice: 400_000_000,
        loanPrincipal: 300_000_000,
        loanAnnualRate: 0.05,
        vacancyMonths: 2,
        monthlyMaintenance: 200_000,
      },
      capitalGainsTax: {},
    },
  });
  const r = run('profit.mjs', [full, '--bid', '520000000', '--sale', '620000000', '--months', '18']);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /ROI\(총투자\)/);
});

test('profit: 숫자 아닌 인자는 조용히 무시하지 않고 멈춘다', () => {
  const r = run('profit.mjs', [emptyPath, '--bid', 'abc']);
  assert.equal(r.code, 2);
  assert.match(r.out, /인자 오류/);
});

/* ───────────── strategy.mjs ───────────── */

test('strategy: winningBid가 null이면 0원으로 계산하지 않는다', () => {
  const r = run('strategy.mjs', [emptyPath, stratPath]);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /입찰가 미지정/);
  // 0원 낙찰을 가정했다면 스트레스 순이익이 찍힌다. 찍히면 안 된다.
  assert.doesNotMatch(r.out, /스트레스 순이익/);
});

test('strategy: 입찰가를 주면 스트레스·손익분기·보유구간이 전부 나온다', () => {
  const r = run('strategy.mjs', [emptyPath, stratPath, '--bid', '400000000']);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /스트레스 순이익/);
  assert.match(r.out, /매도가 손익분기/);
  assert.match(r.out, /흑자 보유구간/);
});

test('strategy: 예상 매도가가 손익분기 아래면 여유 %가 아니라 손실로 표시한다', () => {
  const r = run('strategy.mjs', [emptyPath, stratPath, '--bid', '520000000']);
  assert.match(r.out, /예상대로 팔아도 손실/);
  assert.doesNotMatch(r.out, /하락 여력 -/, '음수 여유율은 잘못된 표현이다');
});

test('strategy: 숫자 아닌 --target은 멈춘다', () => {
  const r = run('strategy.mjs', [emptyPath, stratPath, '--target', 'abc']);
  assert.equal(r.code, 2);
  assert.match(r.out, /인자 오류/);
});

test('strategy: 정책 출처가 없으면 막힌다', () => {
  const p = structuredClone(strategy);
  delete p.policy.source;
  const noSource = write('nosource.json', p);
  const r = run('strategy.mjs', [emptyPath, noSource, '--bid', '400000000']);
  assert.notEqual(r.code, 0);
  assert.match(r.out, /정책 출처|MissingPolicy/);
});

/* ───────────── merge.mjs ───────────── */

test('merge: 섹션이 하나도 없어도 문서는 만든다 (실패 내성)', () => {
  const caseId = '2026타경11111';
  const r = run('merge.mjs', [caseId, '--dir', dir]);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /섹션 0\/5/);
  assert.match(r.out, /계산 거부/);

  const saved = JSON.parse(fs.readFileSync(path.join(dir, `${caseId}.json`), 'utf8'));
  assert.equal(saved.errors.length, 5, '빠진 섹션은 전부 사유가 남아야 한다');
  assert.equal(saved.profit.blocked, true);
});

test('merge: 검증 실패한 에이전트 결과는 섹션에서 내린다', () => {
  const caseId = '2026타경22222';
  // 확인불가 9건인데 등급을 낮음으로 적은 문서 — risk-schema가 튕겨야 한다
  const risks = [
    '유치권,법정지상권,분묘기지권,가처분,예고등기,대지권미등기,토지거래허가구역,체납국세지방세,대규모수선',
  ][0]
    .split(',')
    .map((item) => ({
      item,
      status: '확인불가',
      quote: null,
      impact: '확인불가',
      estimatedCostWon: null,
      howToVerify: '서류 열람 필요',
      unknown_reason: '자료 미제공',
    }));
  for (const item of ['선순위임차인', '위반건축물']) {
    risks.push({
      item,
      status: '미발견',
      quote: `${item} 기재 없음`,
      impact: '없음',
      estimatedCostWon: null,
      howToVerify: null,
      unknown_reason: null,
    });
  }
  write(`${caseId}.risk.json`, {
    case_id: caseId,
    risks,
    unverifiedCount: 9,
    overallGrade: '낮음', // 실제로는 확인불가
    notes: [],
    unknown_reason: null,
  });

  const r = run('merge.mjs', [caseId, '--dir', dir]);
  assert.equal(r.code, 0, r.out);
  const saved = JSON.parse(fs.readFileSync(path.join(dir, `${caseId}.json`), 'utf8'));
  assert.equal(saved.sections.risk, undefined, '검증 실패한 섹션이 실리면 안 된다');
  assert.ok(saved.errors.some((e) => e.section === 'risk' && /검증 실패/.test(e.reason)));
});

test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
