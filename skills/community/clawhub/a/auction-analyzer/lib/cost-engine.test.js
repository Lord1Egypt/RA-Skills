import test from 'node:test';
import assert from 'node:assert/strict';

import {
  COST_ITEMS,
  MissingCostError,
  calcAcquisitionTax,
  calcRegistrationCost,
  calcEvictionCost,
  calcArrearsCost,
  calcRepairCost,
  calcBrokerageFee,
  calcHoldingCost,
  countPropertyTaxDates,
  calcCapitalGainsTax,
  computeCosts,
  findMissing,
  calcProfit,
} from './cost-engine.js';
import { calcStandardHousingRate, unverifiedTables } from './tax-tables.js';

/* ─────────────────── 1. 취득세 — 가장 큰 함정 ─────────────────── */

test('법인은 주택수와 무관하게 12% 중과 + 지방교육세 0.4%', () => {
  const r = calcAcquisitionTax({
    price: 300_000_000,
    buyerType: 'corporate',
    exclusiveAreaSqm: 84, // 85 이하 → 농특세 비과세
  });
  assert.equal(r.breakdown.acquisitionTax, 36_000_000); // 3억 × 12%
  assert.equal(r.breakdown.localEducationTax, 1_200_000); // 3억 × 0.4%
  assert.equal(r.breakdown.ruralTax, 0);
  assert.equal(r.amount, 37_200_000);
});

test('개인 1주택 6억 이하는 1.1% (농특세 비과세)', () => {
  const r = calcAcquisitionTax({
    price: 500_000_000,
    buyerType: 'individual',
    housingCount: 1,
    exclusiveAreaSqm: 59,
  });
  assert.equal(r.breakdown.acquisitionTax, 5_000_000);
  assert.equal(r.breakdown.localEducationTax, 500_000);
  assert.equal(r.breakdown.ruralTax, 0);
  assert.equal(r.amount, 5_500_000);
});

test('전용 85㎡ 초과면 농특세 0.2% 추가', () => {
  const r = calcAcquisitionTax({
    price: 500_000_000,
    buyerType: 'individual',
    housingCount: 1,
    exclusiveAreaSqm: 114,
  });
  assert.equal(r.breakdown.ruralTax, 1_000_000); // 5억 × 0.2%
  assert.equal(r.amount, 6_500_000);
});

test('법인 12% + 85㎡ 초과 → 농특세 1.0%', () => {
  const r = calcAcquisitionTax({
    price: 300_000_000,
    buyerType: 'corporate',
    exclusiveAreaSqm: 120,
  });
  assert.equal(r.breakdown.ruralTax, 3_000_000); // 3억 × 1.0%
});

test('6억~9억 구간 누진식: 7.5억은 정확히 2%', () => {
  assert.equal(calcStandardHousingRate(750_000_000), 0.02);
});

test('조정지역 2주택은 8%, 3주택 이상은 12%', () => {
  const two = calcAcquisitionTax({
    price: 400_000_000,
    buyerType: 'individual',
    housingCount: 2,
    isAdjustedArea: true,
    exclusiveAreaSqm: 84,
  });
  assert.equal(two.breakdown.acquisitionTax, 32_000_000);

  const three = calcAcquisitionTax({
    price: 400_000_000,
    buyerType: 'individual',
    housingCount: 3,
    isAdjustedArea: true,
    exclusiveAreaSqm: 84,
  });
  assert.equal(three.breakdown.acquisitionTax, 48_000_000);
});

test('매수주체 미확정이면 추정하지 않고 null을 돌려준다', () => {
  const r = calcAcquisitionTax({ price: 300_000_000, exclusiveAreaSqm: 84 });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /매수주체/);
});

test('2주택인데 조정지역 여부를 모르면 null', () => {
  const r = calcAcquisitionTax({
    price: 300_000_000,
    buyerType: 'individual',
    housingCount: 2,
    exclusiveAreaSqm: 84,
  });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /조정대상지역/);
});

/* ─────────────────── 4. 체납관리비 — 공용만 승계 ─────────────────── */

test('체납관리비는 공용부분만 승계하고 전유·연체이자는 뺀다', () => {
  const r = calcArrearsCost({
    commonAreaArrears: 3_200_000,
    exclusiveAreaArrears: 1_800_000,
    lateInterest: 400_000,
  });
  assert.equal(r.amount, 3_200_000);
  assert.equal(r.breakdown.excludedNotSucceeded, 2_200_000);
  assert.match(r.basis, /2001다8677/);
});

test('공용/전유 분리 내역이 없으면 계산을 거부한다', () => {
  const r = calcArrearsCost({ totalArrears: 5_000_000 });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /공용/);
});

/* ─────────────────── 8. 양도세 — 단기 중과 ─────────────────── */

test('보유 1년 미만은 70% + 지방소득세 10%', () => {
  const r = calcCapitalGainsTax({
    salePrice: 400_000_000,
    acquisitionPrice: 300_000_000,
    necessaryExpenses: 20_000_000,
    holdingMonths: 8,
  });
  const taxBase = 400_000_000 - 300_000_000 - 20_000_000 - 2_500_000; // 77,500,000
  assert.equal(r.breakdown.taxBase, taxBase);
  assert.equal(r.breakdown.nationalTax, Math.round(taxBase * 0.7));
  assert.equal(r.breakdown.localIncomeTax, Math.round(taxBase * 0.7 * 0.1));
  assert.equal(r.amount, Math.round(taxBase * 0.7 * 1.1));
  assert.match(r.basis, /1년 미만/);
});

test('보유 1~2년은 60%', () => {
  const r = calcCapitalGainsTax({
    salePrice: 400_000_000,
    acquisitionPrice: 300_000_000,
    necessaryExpenses: 20_000_000,
    holdingMonths: 18,
  });
  const taxBase = 77_500_000;
  assert.equal(r.breakdown.nationalTax, Math.round(taxBase * 0.6));
  assert.match(r.basis, /1~2년/);
});

test('2년 이상이면 기본세율 누진공제 적용 (24% 구간)', () => {
  const r = calcCapitalGainsTax({
    salePrice: 400_000_000,
    acquisitionPrice: 300_000_000,
    necessaryExpenses: 20_000_000,
    holdingMonths: 30,
  });
  const taxBase = 77_500_000; // 5천만 초과 8800만 이하 → 24%, 누진공제 576만
  assert.equal(r.breakdown.nationalTax, Math.round(taxBase * 0.24 - 5_760_000));
});

test('보유기간을 모르면 70/60% 판정 불가 → null', () => {
  const r = calcCapitalGainsTax({
    salePrice: 400_000_000,
    acquisitionPrice: 300_000_000,
    necessaryExpenses: 20_000_000,
  });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /보유기간/);
});

test('양도차익이 기본공제 이하면 세액 0', () => {
  const r = calcCapitalGainsTax({
    salePrice: 301_000_000,
    acquisitionPrice: 300_000_000,
    necessaryExpenses: 0,
    holdingMonths: 6,
  });
  assert.equal(r.amount, 0);
});

/* ─────────────────── 나머지 항목 ─────────────────── */

test('명도비: 공실은 0원, 유형 미확정은 null', () => {
  assert.equal(calcEvictionCost({ occupantType: 'vacant' }).amount, 0);
  assert.equal(calcEvictionCost({}).amount, null);
});

test('명도비: 강제집행은 3개 항목이 모두 있어야 계산된다', () => {
  const partial = calcEvictionCost({
    occupantType: 'forcedExecution',
    deliveryOrderFee: 500_000,
    executionFee: 3_000_000,
  });
  assert.equal(partial.amount, null);
  assert.match(partial.unknown_reason, /보관료/);

  const full = calcEvictionCost({
    occupantType: 'forcedExecution',
    deliveryOrderFee: 500_000,
    executionFee: 3_000_000,
    storageFee: 1_200_000,
  });
  assert.equal(full.amount, 4_700_000);
});

test('중개보수: 5천~2억 미만 구간은 0.5%지만 80만원 한도', () => {
  const r = calcBrokerageFee({ salePrice: 199_999_999 });
  assert.equal(r.breakdown.rate, 0.005);
  assert.equal(r.breakdown.fee, 800_000); // 100만이 아니라 한도 80만
  assert.equal(r.amount, 880_000); // + 부가세 10%
});

test('중개보수: 2억 이상 9억 미만은 0.4% 한도 없음', () => {
  const r = calcBrokerageFee({ salePrice: 500_000_000 });
  assert.equal(r.breakdown.rate, 0.004);
  assert.equal(r.breakdown.fee, 2_000_000);
  assert.equal(r.amount, 2_200_000);
});

/* 별표1 구간은 전부 "미만"이다. 정각에서 한 칸 낮은 요율이 걸리면 9억에서 90만원이 샌다.
 * 실제로 났던 버그라 경계값을 하나씩 박아둔다. (2026-09-07 원문 대조) */
test('중개보수: 구간 경계는 "이상/미만"으로 갈린다', () => {
  const rate = (salePrice) => calcBrokerageFee({ salePrice }).breakdown.rate;
  assert.equal(rate(49_999_999), 0.006);
  assert.equal(rate(50_000_000), 0.005, '5천만원 정각은 0.5% 구간이다');
  assert.equal(rate(199_999_999), 0.005);
  assert.equal(rate(200_000_000), 0.004, '2억 정각은 0.4% 구간이다');
  assert.equal(rate(899_999_999), 0.004);
  assert.equal(rate(900_000_000), 0.005, '9억 정각은 0.5% 구간이다');
  assert.equal(rate(1_199_999_999), 0.005);
  assert.equal(rate(1_200_000_000), 0.006, '12억 정각은 0.6% 구간이다');
  assert.equal(rate(1_499_999_999), 0.006);
  assert.equal(rate(1_500_000_000), 0.007, '15억 정각은 0.7% 구간이다');
});

test('중개보수: 9억 정각 금액 (경계 오류 시 90만원 차이)', () => {
  const r = calcBrokerageFee({ salePrice: 900_000_000 });
  assert.equal(r.breakdown.fee, 4_500_000); // 0.4%로 걸리면 360만이 된다
  assert.equal(r.amount, 4_950_000);
});

test('중개보수: 협의 요율을 주면 그걸 쓰고 근거에 협의라고 남긴다', () => {
  const r = calcBrokerageFee({ salePrice: 900_000_000, negotiatedRate: 0.003 });
  assert.equal(r.breakdown.rate, 0.003);
  assert.match(r.basis, /협의 요율/);
});

test('법무사비: 채권 할인손실이 합산된다', () => {
  const r = calcRegistrationCost({
    judicialScrivenerFee: 800_000,
    bondPurchaseAmount: 10_000_000,
    bondDiscountRate: 0.12,
    stampAndMisc: 150_000,
  });
  assert.equal(r.breakdown.bondDiscountLoss, 1_200_000);
  assert.equal(r.amount, 2_150_000);
});

test('보유비용: 보유기간을 안 넣으면 0이 아니라 null (조용히 새는 것 방지)', () => {
  const r = calcHoldingCost({
    publicPrice: 300_000_000,
    loanPrincipal: 0,
    loanAnnualRate: 0,
    vacancyMonths: 0,
    monthlyMaintenance: 0,
  });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /보유기간/);
});

const holding = (o = {}) =>
  calcHoldingCost({
    holdingMonths: 12,
    acquisitionDate: '2026-03-10',
    propertyTaxAnnual: 600_000,
    loanPrincipal: 200_000_000,
    loanAnnualRate: 0.05,
    vacancyMonths: 3,
    monthlyMaintenance: 150_000,
    ...o,
  });

test('보유비용: 재산세 실액 + 대출이자 + 공실비', () => {
  const r = holding();
  assert.equal(r.breakdown.propertyTax, 600_000); // 12개월 보유 중 6/1 한 번
  assert.equal(r.breakdown.loanInterest, 10_000_000);
  assert.equal(r.breakdown.vacancyCost, 450_000);
  assert.equal(r.amount, 11_050_000);
});

/* ───── 재산세는 6/1 소유자에게 연 1회 전액 (지방세법 §114·§115) ───── */

test('보유비용: 6/1을 안 지나면 재산세는 0원이다', () => {
  // 7/15 잔금 → 이듬해 5/15 매도. 10개월 보유지만 과세기준일을 안 지난다.
  const r = holding({ acquisitionDate: '2026-07-15', holdingMonths: 10, vacancyMonths: 0 });
  assert.equal(r.breakdown.propertyTaxDates, 0);
  assert.equal(r.breakdown.propertyTax, 0);
});

test('보유비용: 6/1을 두 번 지나면 두 번 낸다', () => {
  const r = holding({ acquisitionDate: '2026-05-01', holdingMonths: 18 });
  assert.equal(r.breakdown.propertyTaxDates, 2);
  assert.equal(r.breakdown.propertyTax, 1_200_000);
});

test('보유비용: 취득일이 없으면 재산세를 안분하지 않고 막는다', () => {
  const r = holding({ acquisitionDate: undefined });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /6월 1일/);
});

test('보유비용: YYYY-MM-DD가 아닌 취득일은 막는다 (조용히 0원 되던 자리)', () => {
  // Date.parse는 이런 값도 통과시킨다. 통과시키면 재산세가 0원으로 새어나갔다.
  for (const bad of ['2026-3-10', 'March 10, 2026', '2026-02-31', '20260310', 42]) {
    const r = holding({ acquisitionDate: bad });
    assert.equal(r.amount, null, `${bad}가 통과했다`);
    assert.match(r.unknown_reason, /YYYY-MM-DD/);
  }
});

test('과세기준일 카운트: 월말 취득이 다음 달로 굴러가지 않는다', () => {
  // setUTCMonth는 1/31 + 1개월을 3/3으로 만든다. 그러면 종료일이 실제보다 뒤가 된다.
  assert.equal(countPropertyTaxDates('2026-01-31', 1), 0);
  assert.equal(countPropertyTaxDates('2026-05-31', 12), 1);
  assert.equal(countPropertyTaxDates('2026-05-31', 1), 1); // 5/31~6/30 → 6/1 포함
});

test('보유비용: 공실이 보유기간보다 길면 막는다', () => {
  const r = holding({ holdingMonths: 6, vacancyMonths: 9 });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /공실/);
});

/* ───── 도시지역분(§112①2) + 재산세분 지방교육세(§151①6) ───── */

test('보유비용: 공시가격 경로는 도시지역분 여부를 물어본다', () => {
  const r = holding({ propertyTaxAnnual: undefined, publicPrice: 400_000_000 });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /도시지역분/);
});

test('보유비용: 도시지역분과 지방교육세가 합산된다', () => {
  const base = 400_000_000 * 0.6; // 공정시장가액비율 60% → 과표 2.4억
  const mainTax = base * 0.0025 - 180_000; // §111①3 3억 이하 구간
  const urbanTax = base * 0.0014; // §112①2
  const eduTax = mainTax * 0.2; // §151①6 (도시지역분 제외)

  const on = holding({
    propertyTaxAnnual: undefined,
    publicPrice: 400_000_000,
    isUrbanAreaTaxZone: true,
  });
  assert.equal(on.breakdown.propertyTax, Math.round(mainTax + urbanTax + eduTax));

  const off = holding({
    propertyTaxAnnual: undefined,
    publicPrice: 400_000_000,
    isUrbanAreaTaxZone: false,
  });
  assert.equal(off.breakdown.propertyTax, Math.round(mainTax + eduTax));
  assert.ok(on.breakdown.propertyTax > off.breakdown.propertyTax);
});

test('보유비용: 조례 상한(2.3/1000)을 넘는 도시지역분 세율은 막는다', () => {
  const r = holding({
    propertyTaxAnnual: undefined,
    publicPrice: 400_000_000,
    isUrbanAreaTaxZone: true,
    urbanAreaTaxRate: 0.003,
  });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /§112②/);
});

test('수선비: 평수만 있고 단가가 없으면 null', () => {
  assert.equal(calcRepairCost({ areaPyeong: 25 }).amount, null);
  assert.equal(calcRepairCost({ areaPyeong: 25, unitPricePerPyeong: 800_000 }).amount, 20_000_000);
});

/* ─────────────────── 게이트 — 이 프로젝트의 핵심 ─────────────────── */

/** 8대 비용이 전부 채워지는 완전한 입력 */
function fullInput(overrides = {}) {
  return {
    winningBid: 320_000_000,
    salePrice: 400_000_000,
    equity: 100_000_000,
    acquisitionTax: {
      price: 320_000_000,
      buyerType: 'individual',
      housingCount: 1,
      exclusiveAreaSqm: 84,
    },
    registrationCost: {
      judicialScrivenerFee: 800_000,
      bondPurchaseAmount: 10_000_000,
      bondDiscountRate: 0.12,
      stampAndMisc: 150_000,
    },
    evictionCost: { occupantType: 'negotiated', negotiatedMovingCost: 5_000_000 },
    arrearsCost: { commonAreaArrears: 3_200_000, exclusiveAreaArrears: 1_800_000 },
    // 2,000만 중 자본적지출 1,200만 / 나머지는 수익적지출(도배·장판)이라 필요경비 불산입
    repairCost: {
      areaPyeong: 25,
      unitPricePerPyeong: 800_000,
      capitalExpenditureWon: 12_000_000,
    },
    brokerageFee: { salePrice: 400_000_000 },
    holdingCost: {
      holdingMonths: 8,
      acquisitionDate: '2026-03-10', // 보유 8개월 → 과세기준일 6/1 한 번 통과
      propertyTaxAnnual: 600_000,
      loanPrincipal: 220_000_000,
      loanAnnualRate: 0.05,
      vacancyMonths: 2,
      monthlyMaintenance: 150_000,
    },
    capitalGainsTax: { salePrice: 400_000_000, acquisitionPrice: 320_000_000, holdingMonths: 8 },
    ...overrides,
  };
}

test('8개 전부 채워지면 계산된다', () => {
  const r = calcProfit(fullInput());
  for (const k of COST_ITEMS) {
    assert.equal(typeof r.costs[k].amount, 'number', `${k} 금액 누락`);
  }
  assert.equal(
    r.totalCost,
    COST_ITEMS.reduce((s, k) => s + r.costs[k].amount, 0)
  );
  assert.equal(r.totalInvestment, r.winningBid + r.totalCost);
  assert.equal(r.netProfit, r.salePrice - r.totalInvestment);
  assert.equal(r.roiOnEquity, r.netProfit / 100_000_000);
});

test('8개 중 7개만 채우면 MissingCostError를 던지고 계산을 거부한다', () => {
  // 체납관리비만 비운다
  const input = fullInput({ arrearsCost: {} });
  const costs = computeCosts(input);
  assert.equal(findMissing(costs).length, 1);

  assert.throws(
    () => calcProfit(input),
    (err) => {
      assert.ok(err instanceof MissingCostError);
      assert.equal(err.missing.length, 1);
      assert.equal(err.missing[0].item, 'arrearsCost');
      assert.equal(err.missing[0].label, '체납관리비');
      assert.match(err.message, /체납관리비/);
      return true;
    }
  );
});

test('여러 항목이 비면 전부 나열한다 (하나만 알려주고 끝내지 않음)', () => {
  const input = fullInput({ arrearsCost: {}, evictionCost: {} });
  assert.throws(
    () => calcProfit(input),
    (err) => {
      const items = err.missing.map((m) => m.item).sort();
      assert.deepEqual(items, ['arrearsCost', 'evictionCost']);
      return true;
    }
  );
});

test('수선비가 비면 필요경비 자동합산이 막혀 양도세까지 연쇄로 미확정된다', () => {
  // 이 연쇄는 의도된 동작이다. 필요경비를 모르면 양도세를 지어낼 수 없다.
  const input = fullInput({ repairCost: {} });
  assert.throws(
    () => calcProfit(input),
    (err) => {
      const items = err.missing.map((m) => m.item).sort();
      assert.deepEqual(items, ['capitalGainsTax', 'repairCost']);
      const cgt = err.missing.find((m) => m.item === 'capitalGainsTax');
      assert.match(cgt.reason, /필요경비/);
      return true;
    }
  );
});

test('필요경비를 직접 넘기면 수선비가 비어도 양도세는 계산된다', () => {
  const input = fullInput({
    repairCost: {},
    capitalGainsTax: {
      salePrice: 400_000_000,
      acquisitionPrice: 320_000_000,
      holdingMonths: 8,
      necessaryExpenses: 15_000_000,
    },
  });
  assert.throws(
    () => calcProfit(input),
    (err) => {
      assert.deepEqual(
        err.missing.map((m) => m.item),
        ['repairCost']
      );
      return true;
    }
  );
});

test('낙찰가·매도가가 없어도 거부한다', () => {
  assert.throws(() => calcProfit(fullInput({ winningBid: undefined })), MissingCostError);
  assert.throws(() => calcProfit(fullInput({ salePrice: undefined })), MissingCostError);
});

test('빈 입력이면 8개 항목 전부 미확정으로 보고한다', () => {
  assert.throws(
    () => calcProfit({}),
    (err) => {
      const costItems = err.missing.filter((m) => COST_ITEMS.includes(m.item));
      assert.equal(costItems.length, 8);
      // 각 항목마다 왜 못 채웠는지 이유가 붙어 있어야 한다
      assert.ok(costItems.every((m) => typeof m.reason === 'string' && m.reason.length > 0));
      return true;
    }
  );
});

test('필요경비 자동합산은 수선비 중 자본적지출분만 넣는다 (§97①2)', () => {
  const input = fullInput();
  const costs = computeCosts(input);
  // 수선비는 전액이 아니라 **자본적지출분만** 들어간다 (소득세법 §97①2)
  const expected =
    costs.acquisitionTax.amount +
    costs.registrationCost.amount +
    costs.brokerageFee.amount +
    12_000_000;
  assert.match(costs.capitalGainsTax.basis, /양도차익/);
  const gain = 400_000_000 - 320_000_000 - expected;
  assert.equal(costs.capitalGainsTax.breakdown.gain, gain);
});

test('세율표 경고는 미검증 표가 있을 때만, 사유와 함께 뜬다', () => {
  const r = calcProfit(fullInput());
  const warn = r.warnings.find((w) => w.includes('세율표 미검증'));
  const unverified = unverifiedTables();

  if (unverified.length === 0) {
    assert.equal(warn, undefined, '전부 검증됐는데 경고가 뜨면 사람이 경고를 무시하게 된다');
    return;
  }
  // 이름만 던지면 뭘 확인해야 할지 모른다. 사유가 붙어야 한다.
  for (const name of unverified) assert.ok(warn.includes(name));
  assert.ok(
    unverified.every((n) => n.includes('(')),
    `미검증 표에는 unverifiedNote를 달 것: ${unverified.join(', ')}`
  );
});

test('6~9억 누진세율은 소수점 넷째자리까지 (지방세법 §11①8 나목)', () => {
  // 조문: 소수점 이하 다섯째자리에서 반올림하여 넷째자리까지
  // 6.1억 → (6.1/3 × 2 − 3)/100 = 0.01066... → 0.0107
  assert.equal(calcStandardHousingRate(610_000_000), 0.0107);
  assert.equal(calcStandardHousingRate(750_000_000), 0.02);
  assert.equal(calcStandardHousingRate(890_000_000), 0.0293);
  // 경계
  assert.equal(calcStandardHousingRate(600_000_000), 0.01);
  assert.equal(calcStandardHousingRate(900_000_001), 0.03);
});

/* ───────── 농특세 기준면적: 국민주택규모 (2026-09-07 원문 대조) ─────────
 * 85㎡ 하드코딩이면 수도권 밖 읍·면 물건(85~100㎡)에 농특세가 잘못 붙는다.
 * 주택법 §2 6호가 그 지역은 100㎡로 본다. */

const acq = (o) =>
  calcAcquisitionTax({
    price: 500_000_000,
    buyerType: 'individual',
    housingCount: 1,
    ...o,
  });

test('농특세: 85㎡ 이하는 지역과 무관하게 비과세', () => {
  const r = acq({ exclusiveAreaSqm: 84.97 });
  assert.equal(r.breakdown.ruralTax, 0);
  assert.match(r.basis, /농특세 비과세/);
});

test('농특세: 100㎡ 초과는 지역과 무관하게 과세', () => {
  const r = acq({ exclusiveAreaSqm: 120 });
  assert.ok(r.breakdown.ruralTax > 0);
});

test('농특세: 85~100㎡ 구간은 지역을 모르면 계산을 거부한다', () => {
  const r = acq({ exclusiveAreaSqm: 95 });
  assert.equal(r.amount, null);
  assert.match(r.unknown_reason, /읍·면/);
});

test('농특세: 85~100㎡ — 수도권 밖 읍·면이면 비과세', () => {
  const r = acq({ exclusiveAreaSqm: 95, isNonUrbanEupMyeon: true });
  assert.equal(r.breakdown.ruralTax, 0);
  assert.match(r.basis, /국민주택규모 100㎡ 이하/);
});

test('농특세: 85~100㎡ — 그 밖의 지역이면 과세', () => {
  const r = acq({ exclusiveAreaSqm: 95, isNonUrbanEupMyeon: false });
  assert.equal(r.breakdown.ruralTax, 500_000_000 * 0.002);
  assert.match(r.basis, /국민주택규모 85㎡/);
});

/* ───── 자본적지출 구분 (소득세법 §97①2) ───── */

test('수선비 자본적지출분이 없으면 필요경비를 못 만들어 양도세가 막힌다', () => {
  const input = fullInput();
  delete input.repairCost.capitalExpenditureWon;
  const costs = computeCosts(input);
  assert.equal(costs.repairCost.amount, 20_000_000, '수선비 자체는 계산된다');
  assert.equal(costs.capitalGainsTax.amount, null);
  assert.match(costs.capitalGainsTax.unknown_reason, /필요경비/);
});

/* ───── 장기보유특별공제 (소득세법 §95② 표1) ───── */

const cgt = (o = {}) =>
  calcCapitalGainsTax({
    salePrice: 500_000_000,
    acquisitionPrice: 400_000_000,
    necessaryExpenses: 20_000_000,
    holdingMonths: 36,
    ...o,
  });

test('장특공: 3년 이상 보유면 양도차익의 6%를 공제한다', () => {
  const r = cgt();
  assert.equal(r.breakdown.gain, 80_000_000);
  assert.equal(r.breakdown.longTermDeduction, 4_800_000); // 8천만 × 6%
  assert.equal(r.breakdown.taxBase, 80_000_000 - 4_800_000 - 2_500_000);
  assert.match(r.basis, /장기보유특별공제 6%/);
});

test('장특공: 3년 미만이면 공제가 없다', () => {
  const r = cgt({ holdingMonths: 35 });
  assert.equal(r.breakdown.longTermDeduction, 0);
});

test('장특공: 다주택 중과 지정 시에는 배제된다 (§95② 본문)', () => {
  const r = cgt({ heavyOwnershipSurcharge: 0.2 });
  assert.equal(r.breakdown.longTermDeduction, 0);
});

test('장특공: 15년 이상은 30%에서 멈춘다', () => {
  const r = cgt({ holdingMonths: 240 });
  assert.equal(r.breakdown.longTermDeduction, 24_000_000); // 8천만 × 30%
});

test('중개보수: 약정 실액이 있으면 요율 계산을 건너뛴다', () => {
  // 자료에 "중개보수 4,080,000 확정"이 적혀 있는데 매도가가 없다고 미확정이 되면 안 된다.
  const r = calcBrokerageFee({ explicitAmount: 4_080_000 });
  assert.equal(r.amount, 4_080_000);
  assert.match(r.basis, /약정 실액/);
});

test('중개보수: 약정 실액은 매도가보다 우선한다', () => {
  const r = calcBrokerageFee({ salePrice: 900_000_000, explicitAmount: 3_000_000 });
  assert.equal(r.amount, 3_000_000);
});
