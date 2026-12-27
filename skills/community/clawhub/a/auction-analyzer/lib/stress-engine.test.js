import test from 'node:test';
import assert from 'node:assert/strict';

import { calcProfit } from './cost-engine.js';
import {
  MissingPolicyError,
  withBid,
  withSalePrice,
  withHoldingMonths,
  applyPolicy,
  calcStressed,
  solveMaxBid,
  findSalePriceFloor,
  findProfitableHoldingMonths,
  riskAdjustedSummary,
} from './stress-engine.js';

/**
 * 픽스처는 전부 가상의 테스트 데이터다. 실제 사건이 아니다.
 */

/** 8대 비용 중 4개가 비어 있는 상태 — PDF의 CALC BLOCKED 상황 */
function pdfCase(overrides = {}) {
  return {
    winningBid: 620_000_000,
    salePrice: 1_012_500_000,
    equity: 300_000_000,
    acquisitionTax: { price: 620_000_000, exclusiveAreaSqm: 84.87 }, // buyerType 미상
    registrationCost: { judicialScrivenerFee: 2_400_000 }, // 채권·실비 미상
    evictionCost: {}, // 미입력
    arrearsCost: {
      commonAreaArrears: 5_900_000,
      exclusiveAreaArrears: 1_200_000,
      lateInterest: 750_000,
    },
    repairCost: { explicitAmount: 15_000_000, capitalExpenditureWon: 9_000_000 },
    brokerageFee: { salePrice: 1_012_500_000 },
    holdingCost: {}, // 미입력
    capitalGainsTax: { salePrice: 1_012_500_000, acquisitionPrice: 620_000_000 },
    ...overrides,
  };
}

function policy(overrides = {}) {
  return {
    source: '테스트 정책 2026-09-01',
    items: {
      acquisitionTax: { buyerType: 'individual', housingCount: 3, isAdjustedArea: false },
      registrationCost: {
        bondPurchaseAmount: 12_000_000,
        bondDiscountRate: 0.12,
        stampAndMisc: 150_000,
      },
      evictionCost: {
        occupantType: 'forcedExecution',
        deliveryOrderFee: 500_000,
        executionFee: 6_800_000,
        storageFee: 1_200_000,
      },
      holdingCost: {
        holdingMonths: 12,
        acquisitionDate: '2026-03-02',
        propertyTaxAnnual: 1_400_000,
        loanPrincipal: 500_000_000,
        loanAnnualRate: 0.055,
        vacancyMonths: 12,
        monthlyMaintenance: 250_000,
      },
      capitalGainsTax: { holdingMonths: 12 },
    },
    overrides: { salePrice: 900_000_000 },
    ...overrides,
  };
}

/* ───────────── 정책 없이는 아무것도 안 한다 ───────────── */

test('정책이 없으면 스트레스 계산을 거부한다', () => {
  assert.throws(() => applyPolicy(pdfCase(), null), MissingPolicyError);
  assert.throws(() => applyPolicy(pdfCase(), {}), MissingPolicyError);
});

test('policy.source가 없으면 거부한다 (방어값 출처를 남겨야 한다)', () => {
  const p = policy();
  delete p.source;
  assert.throws(
    () => applyPolicy(pdfCase(), p),
    (e) => {
      assert.ok(e instanceof MissingPolicyError);
      assert.match(e.message, /정책 출처/);
      return true;
    }
  );
});

test('정책으로도 못 채우는 항목이 남으면 던진다', () => {
  const p = policy();
  delete p.items.evictionCost;
  assert.throws(
    () => calcStressed(pdfCase(), p),
    (e) => {
      assert.ok(e instanceof MissingPolicyError);
      assert.deepEqual(
        e.missing.map((m) => m.item),
        ['evictionCost']
      );
      return true;
    }
  );
});

/* ───────────── 방어값은 빈 칸만 채운다 ───────────── */

test('이미 확정된 항목은 정책이 덮어쓰지 않는다', () => {
  const input = pdfCase({
    repairCost: { explicitAmount: 15_000_000, capitalExpenditureWon: 9_000_000 },
  });
  const p = policy();
  p.items.repairCost = { explicitAmount: 99_000_000 }; // 확정 항목이라 무시돼야 함
  const r = calcStressed(input, p);
  assert.equal(r.costs.repairCost.amount, 15_000_000);
  assert.ok(!r.applied.some((a) => a.item === 'repairCost'));
});

test('입력에 이미 있는 하위 필드는 정책보다 우선한다', () => {
  // holdingCost는 미확정이지만 사용자가 보유개월만 6으로 넣어둔 경우
  const input = pdfCase({ holdingCost: { holdingMonths: 6 } });
  const { input: out } = applyPolicy(input, policy());
  assert.equal(out.holdingCost.holdingMonths, 6); // 정책의 12가 아니라 6
  assert.equal(out.holdingCost.loanPrincipal, 500_000_000); // 빈 칸은 정책이 채움
});

test('적용된 방어값이 무엇이었는지 이유와 함께 남는다', () => {
  const r = calcStressed(pdfCase(), policy());
  const items = r.applied.map((a) => a.item);
  assert.ok(items.includes('evictionCost'));
  assert.ok(items.includes('holdingCost'));
  assert.ok(items.includes('salePrice')); // overrides
  assert.equal(r.policySource, '테스트 정책 2026-09-01');
  assert.ok(r.warnings.some((w) => w.includes('방어값')));
  assert.equal(r.stressed, true);
});

/* ───────────── 연동 변수 ───────────── */

test('낙찰가를 바꾸면 취득세 과표와 양도세 취득가가 같이 움직인다', () => {
  const o = withBid(pdfCase(), 700_000_000);
  assert.equal(o.winningBid, 700_000_000);
  assert.equal(o.acquisitionTax.price, 700_000_000);
  assert.equal(o.capitalGainsTax.acquisitionPrice, 700_000_000);
});

test('매도가를 바꾸면 중개보수와 양도세 양도가가 같이 움직인다', () => {
  const o = withSalePrice(pdfCase(), 800_000_000);
  assert.equal(o.salePrice, 800_000_000);
  assert.equal(o.brokerageFee.salePrice, 800_000_000);
  assert.equal(o.capitalGainsTax.salePrice, 800_000_000);
});

test('보유기간을 바꾸면 보유비용과 양도세 보유기간이 같이 움직인다', () => {
  const o = withHoldingMonths(pdfCase(), 18);
  assert.equal(o.holdingCost.holdingMonths, 18);
  assert.equal(o.capitalGainsTax.holdingMonths, 18);
});

test('원본 입력은 변형되지 않는다', () => {
  const input = pdfCase();
  withBid(input, 1);
  withSalePrice(input, 1);
  withHoldingMonths(input, 1);
  assert.equal(input.winningBid, 620_000_000);
  assert.equal(input.salePrice, 1_012_500_000);
});

/* ───────────── 역산 ───────────── */

test('권장 최대입찰가에서 실제로 목표 순이익이 나온다', () => {
  const r = solveMaxBid(pdfCase(), policy(), { step: 5_000_000 });
  assert.equal(r.unknown_reason, null);
  assert.ok(r.maxBid > 0);
  assert.ok(r.profitAtMax >= 0);
});

test('한 스텝 더 올리면 목표를 못 지킨다 (진짜 최대값이다)', () => {
  const step = 5_000_000;
  const r = solveMaxBid(pdfCase(), policy(), { step });
  const over = applyPolicy(withBid(pdfCase(), r.maxBid + step), policy()).input;
  let profitOver;
  try {
    profitOver = calcProfit(over).netProfit;
  } catch {
    profitOver = null;
  }
  assert.ok(profitOver === null || profitOver < 0, `한 스텝 위에서도 흑자: ${profitOver}`);
});

test('목표 순이익을 올리면 최대입찰가는 내려간다', () => {
  const opts = { step: 5_000_000 };
  const zero = solveMaxBid(pdfCase(), policy(), opts);
  const fifty = solveMaxBid(pdfCase(), policy(), { ...opts, targetProfit: 50_000_000 });
  assert.ok(fifty.maxBid < zero.maxBid);
});

test('매도가가 없으면 탐색 상한을 못 잡고 이유를 남긴다', () => {
  const r = solveMaxBid(pdfCase({ salePrice: undefined }), policy());
  assert.equal(r.maxBid, null);
  assert.match(r.unknown_reason, /탐색 상한 미확정/);
});

/* ───────────── 매도가 하한선 ───────────── */

test('하한선 아래에서는 적자, 위에서는 흑자다', () => {
  const input = pdfCase();
  const p = policy();
  const r = findSalePriceFloor(input, p, { step: 5_000_000 });
  assert.equal(r.unknown_reason, null);

  const below = applyPolicy(withSalePrice(input, r.floor - 20_000_000), p, {
    skipOverrides: ['salePrice'],
  }).input;
  const at = applyPolicy(withSalePrice(input, r.floor), p, {
    skipOverrides: ['salePrice'],
  }).input;
  assert.ok(calcProfit(below).netProfit < 0);
  assert.ok(calcProfit(at).netProfit >= 0);
});

test('하한선이 예상 매도가보다 높으면 belowExpected가 선다', () => {
  // 낙찰가를 최저매각가까지 올리면 이 정책에서는 예상가로 팔아도 손실이다
  const r = findSalePriceFloor(withBid(pdfCase(), 816_000_000), policy(), { step: 5_000_000 });
  assert.equal(r.belowExpected, true);
  assert.ok(r.marginFromExpected < 0);
});

/* ───────────── 보유기간 — 양도세 계단 ───────────── */

test('양도세 계단 때문에 흑자 구간이 끊긴다 (단일 한계값을 주면 안 되는 이유)', () => {
  const r = findProfitableHoldingMonths(pdfCase(), policy(), { maxMonths: 36 });
  assert.equal(r.hasTaxCliff, true);
  assert.ok(r.profitableRanges.length > 1, `구간: ${JSON.stringify(r.profitableRanges)}`);
});

test('12개월·24개월에서 순이익이 점프한다 (70%→60%→기본세율)', () => {
  const r = findProfitableHoldingMonths(pdfCase(), policy(), { maxMonths: 30 });
  const at = (m) => r.points.find((p) => p.months === m).netProfit;
  assert.ok(at(12) > at(11), `12개월(${at(12)})이 11개월(${at(11)})보다 커야 한다`);
  assert.ok(at(24) > at(23), `24개월(${at(24)})이 23개월(${at(23)})보다 커야 한다`);
});

test('같은 세율 구간 안에서는 오래 들수록 순이익이 준다', () => {
  const r = findProfitableHoldingMonths(pdfCase(), policy(), { maxMonths: 30 });
  const at = (m) => r.points.find((p) => p.months === m).netProfit;
  assert.ok(at(13) > at(18));
  assert.ok(at(18) > at(23));
});

test('보유기간 방어값 override가 스캔을 덮어쓰지 않는다', () => {
  const p = policy({ overrides: { salePrice: 900_000_000, holdingMonths: 12 } });
  const r = findProfitableHoldingMonths(pdfCase(), p, { maxMonths: 24 });
  const values = new Set(r.points.map((x) => x.netProfit));
  assert.ok(values.size > 1, '모든 개월의 순이익이 같다 = override가 스캔을 덮어썼다');
});

/* ───────────── 종합 ───────────── */

test('확정 기준과 스트레스 기준이 따로 나온다', () => {
  const s = riskAdjustedSummary(pdfCase(), policy(), { maxBid: { step: 10_000_000 } });

  // 확정 기준은 여전히 막혀 있어야 한다
  assert.equal(s.confirmed.blocked, true);
  assert.match(s.confirmed.reason, /8대 비용 미확정/);
  assert.ok(s.confirmed.missing.length > 0);

  // 스트레스 기준은 계산된다
  assert.equal(s.stressed.stressed, true);
  assert.equal(typeof s.stressed.netProfit, 'number');

  assert.ok(s.maxBid.maxBid > 0);
  assert.ok(s.salePriceFloor.floor > 0);
  assert.ok(s.holding.profitableRanges.length >= 1);
});

test('정책이 부족하면 역산까지 가지 않고 멈춘다', () => {
  const p = policy();
  delete p.items.holdingCost;
  const s = riskAdjustedSummary(pdfCase(), p);
  assert.equal(s.stressed.blocked, true);
  assert.equal(s.maxBid, null);
  assert.equal(s.holding, null);
});

test('8대 비용이 전부 확정이면 확정 기준도 막히지 않는다', () => {
  const full = pdfCase({
    acquisitionTax: {
      price: 620_000_000,
      exclusiveAreaSqm: 84.87,
      buyerType: 'individual',
      housingCount: 1,
    },
    registrationCost: {
      judicialScrivenerFee: 2_400_000,
      bondPurchaseAmount: 12_000_000,
      bondDiscountRate: 0.12,
      stampAndMisc: 150_000,
    },
    evictionCost: { occupantType: 'vacant' },
    holdingCost: {
      holdingMonths: 6,
      acquisitionDate: '2026-03-02',
      propertyTaxAnnual: 1_400_000,
      loanPrincipal: 0,
      loanAnnualRate: 0,
      vacancyMonths: 0,
      monthlyMaintenance: 250_000,
    },
    capitalGainsTax: {
      salePrice: 1_012_500_000,
      acquisitionPrice: 620_000_000,
      holdingMonths: 6,
    },
  });
  const s = riskAdjustedSummary(full, policy(), { maxBid: { step: 10_000_000 } });
  assert.notEqual(s.confirmed.blocked, true);
  assert.equal(typeof s.confirmed.netProfit, 'number');
  // 방어값이 하나도 안 붙어야 한다 (매도가 override 제외)
  assert.deepEqual(
    s.stressed.applied.map((a) => a.item),
    ['salePrice']
  );
});

/* ───────────── 연쇄로 풀리는 항목 (2026-09-07 회귀) ─────────────
 * 양도세 필요경비는 정책이 주는 게 아니라 취득세·법무사비·중개보수·수선비가
 * 채워지면 cost-engine이 자동 합산해서 푼다.
 * 누락 판정을 정책 적용 *전* 목록으로 하면 이렇게 풀린 항목까지 막아버렸다.
 * 그러면 calcStressed는 막히는데 solveMaxBid는 통과하는 불일치가 생긴다.
 */

test('필요경비는 다른 항목 방어값으로 연쇄 해결된다 — 양도세 정책이 없어도 막히지 않는다', () => {
  const input = pdfCase({
    // 보유기간까지 확정해두면 양도세에 남는 미확정은 필요경비 하나뿐이다
    capitalGainsTax: {
      salePrice: 1_012_500_000,
      acquisitionPrice: 620_000_000,
      holdingMonths: 30,
    },
  });
  const p = policy();
  delete p.items.capitalGainsTax; // 양도세용 방어값 없음

  const { stillMissing } = applyPolicy(input, p);
  assert.deepEqual(stillMissing, [], '연쇄로 풀린 항목이 누락으로 남으면 안 된다');
  assert.doesNotThrow(() => calcStressed(input, p));
});

test('calcStressed와 solveMaxBid가 같은 입력에서 같은 판정을 낸다', () => {
  const input = pdfCase();
  const p = policy();
  const m = solveMaxBid(input, p, { step: 20_000_000 });
  assert.ok(Number.isFinite(m.maxBid), m.unknown_reason ?? '상한가 산출 실패');
  // 역산이 "이 가격이면 남는다"고 한 지점은 스트레스 계산도 통과해야 한다
  const atMax = calcStressed(withBid(input, m.maxBid), p);
  assert.equal(atMax.netProfit, m.profitAtMax);
});

test('방어값이 있어도 값이 모자라면 여전히 막는다', () => {
  const p = policy();
  // 강제집행 수수료 중 하나를 빼면 명도비는 계산되지 않는다
  delete p.items.evictionCost.executionFee;
  assert.throws(
    () => calcStressed(pdfCase(), p),
    (e) => {
      assert.ok(e instanceof MissingPolicyError);
      assert.ok(e.missing.some((m) => m.item === 'evictionCost'));
      return true;
    }
  );
});
