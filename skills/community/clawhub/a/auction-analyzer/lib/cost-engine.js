/**
 * 8대 비용 엔진.
 *
 * 설계 원칙:
 *  - 순수 함수. Node와 브라우저 양쪽에서 그대로 동작한다.
 *  - 모르는 값은 절대 추정하지 않는다. unknown(reason)을 돌려준다.
 *  - calcProfit()은 8개 항목이 전부 확정된 경우에만 계산한다.
 *    하나라도 비면 MissingCostError를 던진다. 부분 계산은 없다.
 */

import {
  ACQUISITION_TAX,
  CAPITAL_GAINS_TAX,
  BROKERAGE_FEE,
  PROPERTY_TAX,
  NATIONAL_HOUSING_SQM,
  LONG_TERM_HOLDING_DEDUCTION,
  longTermHoldingRate,
  calcStandardHousingRate,
  unverifiedTables,
} from './tax-tables.js';

/** 8대 비용 항목 키 — 이 순서가 화면 표시 순서다. */
export const COST_ITEMS = [
  'acquisitionTax',
  'registrationCost',
  'evictionCost',
  'arrearsCost',
  'repairCost',
  'brokerageFee',
  'holdingCost',
  'capitalGainsTax',
];

export const COST_LABELS = {
  acquisitionTax: '취득세',
  registrationCost: '법무사·등기비용',
  evictionCost: '명도비',
  arrearsCost: '체납관리비',
  repairCost: '수선·인테리어',
  brokerageFee: '중개보수',
  holdingCost: '보유비용',
  capitalGainsTax: '양도세',
};

/** 8대 비용 중 확정되지 않은 항목이 있어 수익 계산을 거부할 때 던진다. */
export class MissingCostError extends Error {
  constructor(missing) {
    const names = missing.map((m) => m.label ?? COST_LABELS[m.item] ?? m.item);
    super(`8대 비용 미확정으로 수익 계산 거부: ${names.join(', ')}`);
    this.name = 'MissingCostError';
    this.missing = missing; // [{ item, label, reason }]
  }
}

const unknown = (reason) => ({
  amount: null,
  basis: null,
  unknown_reason: reason,
  breakdown: {},
});
const known = (amount, basis) => ({
  amount: Math.round(amount),
  basis,
  unknown_reason: null,
});
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);

function fmt(n) {
  return `${Math.round(n).toLocaleString('ko-KR')}원`;
}

/** 누진공제 방식 구간표 계산 */
function applyBrackets(base, brackets) {
  if (base <= 0) return { amount: 0, bracket: brackets[0] };
  const b = brackets.find((x) => base <= x.upTo);
  return { amount: base * b.rate - (b.deduction ?? 0), bracket: b };
}

/**
 * 'YYYY-MM-DD'만 받는다. Date.parse는 '2026-3-10'이나 'March 10, 2026'도 통과시키는데,
 * 그런 값이 뒤에서 조용히 NaN이 되면 재산세가 0원으로 새어나간다.
 * @returns {Date|null}
 */
function parseYmd(v) {
  if (typeof v !== 'string') return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v.trim());
  if (!m) return null;
  const [, y, mo, d] = m.map(Number);
  const dt = new Date(Date.UTC(y, mo - 1, d));
  // 2026-02-31 같은 값은 3/3으로 굴러가므로 되돌려 확인한다
  if (dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== d) return null;
  return dt;
}

/**
 * 보유기간 안에 들어오는 재산세 과세기준일(6/1) 횟수.
 * 재산세는 그날 소유자에게 연 1회 **전액** 부과된다 (지방세법 §114). 월할 안분이 아니다.
 * 7월에 잔금 내고 이듬해 5월에 팔면 10개월 보유라도 재산세는 0원이고,
 * 5월에 잔금 내고 18개월 보유하면 두 번 낸다.
 */
export function countPropertyTaxDates(acquisitionDate, holdingMonths) {
  const start = parseYmd(acquisitionDate);
  if (start === null) return null;

  const months = Math.round(holdingMonths);
  // setUTCMonth은 말일을 넘긴다: 1/31에 +1개월이면 3/3이 된다.
  // 월말로 잘라서 실제 보유 종료일과 어긋나지 않게 한다.
  const y = start.getUTCFullYear();
  const m = start.getUTCMonth() + months;
  const lastDay = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const end = new Date(Date.UTC(y, m, Math.min(start.getUTCDate(), lastDay)));

  const { month, day } = PROPERTY_TAX.taxDate;
  let count = 0;
  for (let y = start.getUTCFullYear(); y <= end.getUTCFullYear(); y++) {
    const d = new Date(Date.UTC(y, month - 1, day));
    // 과세기준일 현재 소유자가 낸다. 취득일 당일에 6/1이면 그해 몫은 매수인 부담이다.
    if (d >= start && d < end) count++;
  }
  return count;
}

/* ─────────────────────────── 1. 취득세 ─────────────────────────── */
/**
 * @param {object} p
 * @param {number} p.price               취득가액 (경매는 낙찰가)
 * @param {'individual'|'corporate'} p.buyerType
 * @param {number} p.housingCount        취득 후 보유 주택 수
 * @param {boolean} p.isAdjustedArea     조정대상지역 여부
 * @param {number} p.exclusiveAreaSqm    전용면적(㎡) — 국민주택규모 초과 시 농특세
 * @param {boolean} [p.isNonUrbanEupMyeon] 수도권 밖 + 도시지역 아닌 읍·면 여부.
 *   그 지역은 국민주택규모가 100㎡다 (주택법 §2 6호). 85~100㎡ 구간에서만 결과가 갈린다.
 */
export function calcAcquisitionTax(p = {}) {
  const { price, buyerType, housingCount, isAdjustedArea, exclusiveAreaSqm, isNonUrbanEupMyeon } =
    p;

  if (!isNum(price)) return unknown('낙찰가(취득가액) 미확정');
  if (buyerType !== 'individual' && buyerType !== 'corporate') {
    return unknown('매수주체 미확정 — individual 또는 corporate 필요 (법인은 12% 중과)');
  }
  if (buyerType === 'individual' && !isNum(housingCount)) {
    return unknown('취득 후 보유 주택 수 미확정 — 다주택 중과 판정 불가');
  }
  if (buyerType === 'individual' && housingCount >= 2 && typeof isAdjustedArea !== 'boolean') {
    return unknown('조정대상지역 여부 미확정 — 2주택 이상 중과 판정 불가');
  }
  if (!isNum(exclusiveAreaSqm)) {
    return unknown('전용면적 미확정 — 농어촌특별세(국민주택규모 초과분) 판정 불가');
  }
  // 국민주택규모는 85㎡가 원칙이고, 수도권 밖 도시지역 아닌 읍·면은 100㎡다 (주택법 §2 6호).
  // 그 사이 면적일 때만 지역 구분이 결과를 바꾼다. 그때만 묻는다.
  if (
    exclusiveAreaSqm > NATIONAL_HOUSING_SQM.default &&
    exclusiveAreaSqm <= NATIONAL_HOUSING_SQM.eupMyeon &&
    typeof isNonUrbanEupMyeon !== 'boolean'
  ) {
    return unknown(
      `전용 ${exclusiveAreaSqm}㎡ — 수도권 밖 도시지역 아닌 읍·면이면 국민주택규모가 100㎡라 ` +
        '농특세가 갈린다. isNonUrbanEupMyeon 확인 필요'
    );
  }
  const nationalHousingLimit = isNonUrbanEupMyeon
    ? NATIONAL_HOUSING_SQM.eupMyeon
    : NATIONAL_HOUSING_SQM.default;

  const H = ACQUISITION_TAX.heavy;
  let rate;
  let rateBasis;

  if (buyerType === 'corporate') {
    rate = H.corporate;
    rateBasis = '법인 중과 12% (지방세법 §13의2①1)';
  } else if (housingCount <= 1) {
    rate = calcStandardHousingRate(price);
    rateBasis = `개인 1주택 표준세율 ${(rate * 100).toFixed(2)}% (지방세법 §11①8)`;
  } else if (isAdjustedArea && housingCount === 2) {
    rate = H['adjusted:2'];
    rateBasis = '조정대상지역 2주택 8% (지방세법 §13의2①2)';
  } else if (isAdjustedArea && housingCount >= 3) {
    rate = H['adjusted:3+'];
    rateBasis = '조정대상지역 3주택 이상 12% (지방세법 §13의2①2)';
  } else if (!isAdjustedArea && housingCount === 2) {
    rate = calcStandardHousingRate(price);
    rateBasis = `비조정 2주택 표준세율 ${(rate * 100).toFixed(2)}% (중과 대상 아님)`;
  } else if (!isAdjustedArea && housingCount === 3) {
    rate = H['normal:3'];
    rateBasis = '비조정 3주택 8% (지방세법 §13의2①2)';
  } else {
    rate = H['normal:4+'];
    rateBasis = '비조정 4주택 이상 12% (지방세법 §13의2①2)';
  }

  const isHeavy = rate === 0.08 || rate === 0.12;
  const acqTax = price * rate;

  const eduRate = isHeavy
    ? ACQUISITION_TAX.localEducationTax.heavyFlat
    : rate * ACQUISITION_TAX.localEducationTax.standardMultiplier;
  const eduTax = price * eduRate;

  let ruralRate = 0;
  if (exclusiveAreaSqm > nationalHousingLimit) {
    if (rate === 0.12) ruralRate = ACQUISITION_TAX.ruralTax.heavy12;
    else if (rate === 0.08) ruralRate = ACQUISITION_TAX.ruralTax.heavy8;
    else ruralRate = ACQUISITION_TAX.ruralTax.standard;
  }
  const ruralTax = price * ruralRate;

  const total = acqTax + eduTax + ruralTax;
  const basis =
    `${rateBasis} + 지방교육세 ${(eduRate * 100).toFixed(2)}%` +
    (ruralRate > 0
      ? ` + 농특세 ${(ruralRate * 100).toFixed(2)}% (전용 ${exclusiveAreaSqm}㎡ > 국민주택규모 ${nationalHousingLimit}㎡)`
      : ` + 농특세 비과세 (국민주택규모 ${nationalHousingLimit}㎡ 이하)`);

  return {
    ...known(total, basis),
    breakdown: {
      acquisitionTax: Math.round(acqTax),
      localEducationTax: Math.round(eduTax),
      ruralTax: Math.round(ruralTax),
    },
    effectiveRate: total / price,
  };
}

/* ──────────────────── 2. 법무사·등기비용 ──────────────────── */
/**
 * 2011년 취득세·등록세 통합 이후 등록분은 취득세에 포함된다.
 * 여기 남는 것: 법무사 보수 + 국민주택채권 매입 할인손실 + 인지·증지·송달료.
 * 채권 할인율은 매일 고시되므로 추정하지 않는다.
 */
export function calcRegistrationCost(p = {}) {
  const { judicialScrivenerFee, bondPurchaseAmount, bondDiscountRate, stampAndMisc } = p;

  if (!isNum(judicialScrivenerFee)) return unknown('법무사 보수 미확정');
  if (!isNum(bondPurchaseAmount)) {
    return unknown('국민주택채권 매입액 미확정 — 시가표준액·지역별 매입률 확인 필요');
  }
  if (!isNum(bondDiscountRate)) {
    return unknown('채권 즉시매도 할인율 미확정 — 당일 고시 할인율 확인 필요');
  }
  if (!isNum(stampAndMisc)) return unknown('인지·증지·송달료 등 실비 미확정');

  const bondLoss = bondPurchaseAmount * bondDiscountRate;
  const total = judicialScrivenerFee + bondLoss + stampAndMisc;

  return {
    ...known(
      total,
      `법무사 보수 ${fmt(judicialScrivenerFee)} + 채권 할인손실 ${fmt(bondLoss)} ` +
        `(매입 ${fmt(bondPurchaseAmount)} × 할인율 ${(bondDiscountRate * 100).toFixed(2)}%) ` +
        `+ 실비 ${fmt(stampAndMisc)}`
    ),
    breakdown: {
      judicialScrivenerFee: Math.round(judicialScrivenerFee),
      bondDiscountLoss: Math.round(bondLoss),
      stampAndMisc: Math.round(stampAndMisc),
    },
  };
}

/* ─────────────────────────── 3. 명도비 ─────────────────────────── */
/**
 * 점유자 유형에 따라 0원부터 수천만원까지 벌어진다.
 * occupantType:
 *   vacant           공실 — 0원
 *   negotiated       협의 이사 — negotiatedMovingCost 필요
 *   forcedExecution  인도명령 + 강제집행 — 신청비·집행비·보관료 필요
 */
export function calcEvictionCost(p = {}) {
  const { occupantType } = p;

  if (occupantType === 'vacant') {
    return { ...known(0, '공실 — 명도비 없음'), breakdown: {} };
  }
  if (occupantType === 'negotiated') {
    if (!isNum(p.negotiatedMovingCost)) return unknown('협의 이사비 금액 미확정');
    return {
      ...known(p.negotiatedMovingCost, `협의 이사비 ${fmt(p.negotiatedMovingCost)}`),
      breakdown: { negotiatedMovingCost: Math.round(p.negotiatedMovingCost) },
    };
  }
  if (occupantType === 'forcedExecution') {
    const { deliveryOrderFee, executionFee, storageFee } = p;
    if (!isNum(deliveryOrderFee)) return unknown('인도명령 신청비용 미확정');
    if (!isNum(executionFee)) return unknown('강제집행 비용(노무비 포함) 미확정');
    if (!isNum(storageFee)) return unknown('유체동산 보관료 미확정');
    const total = deliveryOrderFee + executionFee + storageFee;
    return {
      ...known(
        total,
        `인도명령 ${fmt(deliveryOrderFee)} + 강제집행 ${fmt(executionFee)} + 보관료 ${fmt(storageFee)}`
      ),
      breakdown: {
        deliveryOrderFee: Math.round(deliveryOrderFee),
        executionFee: Math.round(executionFee),
        storageFee: Math.round(storageFee),
      },
    };
  }
  return unknown('점유자 유형 미확정 — vacant | negotiated | forcedExecution 중 하나 필요');
}

/* ──────────────────────── 4. 체납관리비 ──────────────────────── */
/**
 * 매수인이 승계하는 것은 공용부분 관리비뿐이다.
 * 전유부분 관리비와 연체이자는 승계되지 않는다 (대법원 2001다8677 전합).
 * 전유·연체 금액도 입력받아 breakdown에 기록만 하고 합계에서는 뺀다.
 */
/**
 * 승계 범위 근거 (2026-09-07 law.go.kr 판례 원문 대조):
 *   - 공용부분만 승계: 대법원 2001.9.20. 2001다8677 전원합의체 (집합건물법 §18, §28③)
 *   - 연체료 불승계:   대법원 2006.6.29. 2004다3598
 *
 * 주의: 2004다3598은 공용부분 관리비의 범위를 넓게 본다. 전유부분을 포함한 건물 전체의
 * 유지·관리비라도 "입주자 전체의 공동 이익을 위해 일률적으로 지출"되는 성격이면
 * 승계 대상에 들어간다. 관리사무소가 준 전유/공용 구분이 곧 승계액은 아니라는 뜻이다.
 * 그래서 여기서는 구분 내역을 받아 적을 뿐, 우리가 재분류하지 않는다.
 */
export function calcArrearsCost(p = {}) {
  const { commonAreaArrears, exclusiveAreaArrears, lateInterest } = p;

  if (!isNum(commonAreaArrears)) {
    return unknown('공용부분 체납관리비 미확정 — 관리사무소에 공용/전유 분리 내역 요청 필요');
  }

  const excluded =
    (isNum(exclusiveAreaArrears) ? exclusiveAreaArrears : 0) +
    (isNum(lateInterest) ? lateInterest : 0);

  return {
    ...known(
      commonAreaArrears,
      `공용부분 ${fmt(commonAreaArrears)} 승계 (대법원 2001다8677 전합)` +
        (excluded > 0
          ? ` / 전유·연체료 ${fmt(excluded)}는 불승계 (연체료는 대법원 2004다3598)`
          : '')
    ),
    breakdown: {
      commonAreaArrears: Math.round(commonAreaArrears),
      excludedNotSucceeded: Math.round(excluded),
    },
  };
}

/* ──────────────────── 5. 수선·인테리어 ──────────────────── */
export function calcRepairCost(p = {}) {
  if (isNum(p.explicitAmount)) {
    return { ...known(p.explicitAmount, `견적 실액 ${fmt(p.explicitAmount)}`), breakdown: {} };
  }
  const { areaPyeong, unitPricePerPyeong } = p;
  if (!isNum(areaPyeong)) return unknown('전용 평수 미확정');
  if (!isNum(unitPricePerPyeong)) {
    return unknown('평당 공사 단가 미확정 — 공사 등급(올수리/부분/청소) 결정 필요');
  }
  const total = areaPyeong * unitPricePerPyeong;
  return {
    ...known(total, `${areaPyeong}평 × 평당 ${fmt(unitPricePerPyeong)}`),
    breakdown: { areaPyeong, unitPricePerPyeong: Math.round(unitPricePerPyeong) },
  };
}

/* ────────────────────────── 6. 중개보수 ────────────────────────── */
/** 경매 낙찰(매수)에는 중개보수가 없다. 매도할 때만 발생한다. */
export function calcBrokerageFee(p = {}) {
  const { salePrice, negotiatedRate } = p;

  // 중개계약서에 금액이 적혀 있으면 그게 사실이다. 요율로 되짚을 이유가 없다.
  // 이게 없어서 자료에 "중개보수 4,080,000 확정"이 있어도 매도가가 없으면 미확정이 됐다.
  if (isNum(p.explicitAmount)) {
    return {
      ...known(p.explicitAmount, `약정 실액 ${fmt(p.explicitAmount)} (부가세 포함 여부 확인 필요)`),
      breakdown: { fee: Math.round(p.explicitAmount), vat: null, rate: null },
    };
  }

  if (!isNum(salePrice)) return unknown('예상 매도가 미확정');

  // 별표1 구간은 전부 "미만"이다. `<=`로 잡으면 9억·12억 정각에서 한 칸 낮은 요율이 걸린다.
  const b = BROKERAGE_FEE.brackets.find((x) => salePrice < x.under);
  const rate = isNum(negotiatedRate) ? negotiatedRate : b.rate;
  let fee = salePrice * rate;
  let capped = false;
  if (b.cap !== null && fee > b.cap) {
    fee = b.cap;
    capped = true;
  }
  const vat = fee * BROKERAGE_FEE.vatRate;

  return {
    ...known(
      fee + vat,
      `매도가 ${fmt(salePrice)} × ${(rate * 100).toFixed(2)}%` +
        (capped ? ` (한도 ${fmt(b.cap)} 적용)` : '') +
        ' + 부가세 10%' +
        // 협의요율을 받았으면 그건 사실이고, 표에서 꺼냈으면 상한 가정이다. 둘을 구분해 적는다.
        (isNum(negotiatedRate)
          ? ' (협의 요율)'
          : ' (공인중개사법 시행규칙 §20 별표1 상한 가정 — 시·도 조례·협의로 달라짐)')
    ),
    breakdown: { fee: Math.round(fee), vat: Math.round(vat), rate },
  };
}

/* ────────────────────────── 7. 보유비용 ────────────────────────── */
/**
 * 재산세 + 대출이자 + 공실기간 관리비.
 * 보유개월수를 안 넣으면 통째로 0원이 되어 조용히 새어나가므로 필수 입력이다.
 */
export function calcHoldingCost(p = {}) {
  const {
    holdingMonths,
    acquisitionDate, // 'YYYY-MM-DD' — 잔금납부(취득)일. 과세기준일 횟수 판정에 필요
    publicPrice, // 공시가격 (재산세 과표 산출용)
    propertyTaxAnnual, // 연 고지 총액 실액을 알면 이걸 우선 사용
    isUrbanAreaTaxZone, // 재산세 도시지역분 부과 지역 여부 (지방세법 §112①)
    urbanAreaTaxRate, // 조례로 달리 정한 경우 (§112②, 2.3/1000 이하)
    loanPrincipal,
    loanAnnualRate,
    vacancyMonths,
    monthlyMaintenance,
  } = p;

  if (!isNum(holdingMonths)) {
    return unknown('예상 보유기간(개월) 미확정 — 미입력 시 보유비용이 0으로 새어나감');
  }
  const taxDateCount = countPropertyTaxDates(acquisitionDate, holdingMonths);
  if (taxDateCount === null) {
    return unknown(
      '취득(잔금납부)일 미확정 또는 형식 오류(YYYY-MM-DD) — 재산세는 6월 1일 소유자에게 ' +
        '연 1회 전액 부과라(§114) 보유월수로 안분할 수 없다'
    );
  }

  let annualTotal; // 1회분 재산세 고지 총액
  let taxBasis;
  if (isNum(propertyTaxAnnual)) {
    annualTotal = propertyTaxAnnual;
    taxBasis = `재산세 실액 연 ${fmt(propertyTaxAnnual)} (도시지역분·지방교육세 포함 고지액 가정)`;
  } else if (isNum(publicPrice)) {
    if (typeof isUrbanAreaTaxZone !== 'boolean') {
      return unknown(
        '재산세 도시지역분 부과지역 여부 미확정 — 과표의 1.4/1000이 더 붙는다 (지방세법 §112①2)'
      );
    }
    const base = publicPrice * PROPERTY_TAX.fairMarketRatio;
    const mainTax = applyBrackets(base, PROPERTY_TAX.brackets).amount;

    // 도시지역분은 과표에 직접 곱한다. 본세와 별개다 (§112①2).
    const urbanRate = isNum(urbanAreaTaxRate) ? urbanAreaTaxRate : PROPERTY_TAX.urbanAreaTax.rate;
    if (urbanRate > PROPERTY_TAX.urbanAreaTax.maxRateByOrdinance) {
      return unknown(
        `도시지역분 세율 ${urbanRate}가 조례 상한 ${PROPERTY_TAX.urbanAreaTax.maxRateByOrdinance}를 넘는다 (§112②)`
      );
    }
    const urbanTax = isUrbanAreaTaxZone ? base * urbanRate : 0;

    // 지방교육세는 본세의 20%. 도시지역분은 과세대상에서 빠진다 (§151①6).
    const eduTax = mainTax * PROPERTY_TAX.localEducationTaxRate;

    annualTotal = mainTax + urbanTax + eduTax;
    taxBasis =
      `재산세 = 공시가 ${fmt(publicPrice)} × 공정시장가액비율 ` +
      `${PROPERTY_TAX.fairMarketRatio * 100}% 구간세율 ${fmt(mainTax)} (§111①3)` +
      (isUrbanAreaTaxZone ? ` + 도시지역분 ${fmt(urbanTax)} (§112①2)` : ' + 도시지역분 없음') +
      ` + 지방교육세 ${fmt(eduTax)} (§151①6)`;
  } else {
    return unknown('재산세 미확정 — 공시가격 또는 재산세 실액 필요');
  }

  if (!isNum(loanPrincipal)) return unknown('대출 원금 미확정 (무대출이면 0을 명시할 것)');
  if (!isNum(loanAnnualRate)) return unknown('대출 금리 미확정 (무대출이면 0을 명시할 것)');
  if (!isNum(vacancyMonths)) return unknown('예상 공실 개월수 미확정');
  if (!isNum(monthlyMaintenance)) return unknown('월 관리비 미확정');
  if (vacancyMonths > holdingMonths) {
    return unknown(`공실 ${vacancyMonths}개월이 보유 ${holdingMonths}개월보다 길다 — 입력 확인 필요`);
  }

  const propertyTax = annualTotal * taxDateCount;
  const interest = (loanPrincipal * loanAnnualRate * holdingMonths) / 12;
  const vacancyCost = vacancyMonths * monthlyMaintenance;
  const total = propertyTax + interest + vacancyCost;

  return {
    ...known(
      total,
      `${taxBasis} × 과세기준일 ${taxDateCount}회 (${acquisitionDate} 취득, ${holdingMonths}개월 보유) ` +
        `+ 대출이자 ${fmt(loanPrincipal)} × ${(loanAnnualRate * 100).toFixed(2)}% × ${holdingMonths}/12 ` +
        `+ 공실 ${vacancyMonths}개월 × 관리비 ${fmt(monthlyMaintenance)}`
    ),
    breakdown: {
      propertyTax: Math.round(propertyTax),
      propertyTaxDates: taxDateCount,
      loanInterest: Math.round(interest),
      vacancyCost: Math.round(vacancyCost),
    },
  };
}

/* ─────────────────────────── 8. 양도세 ─────────────────────────── */
/**
 * (양도가 − 취득가 − 필요경비 − 기본공제) × 세율 + 지방소득세 10%
 * 보유 1년 미만 70%, 2년 미만 60%는 가장 실수하기 쉬운 지점이다.
 */
export function calcCapitalGainsTax(p = {}) {
  const {
    salePrice,
    acquisitionPrice,
    necessaryExpenses,
    holdingMonths,
    heavyOwnershipSurcharge, // 다주택 중과율(%p). 유예 여부 불확실 → 명시 입력만 허용
  } = p;

  if (!isNum(salePrice)) return unknown('예상 매도가 미확정');
  if (!isNum(acquisitionPrice)) return unknown('취득가(낙찰가) 미확정');
  if (!isNum(necessaryExpenses)) {
    return unknown('필요경비 미확정 — 취득세·법무사비·중개보수·자본적지출 합계 필요');
  }
  if (!isNum(holdingMonths)) {
    return unknown('보유기간(개월) 미확정 — 1년 미만 70% / 2년 미만 60% 판정 불가');
  }

  const gain = salePrice - acquisitionPrice - necessaryExpenses;

  // 장기보유특별공제 (소득세법 §95②). 양도차익에서 먼저 빼고, 그 다음 기본공제다.
  // §95② 본문이 §104⑦ 각 호 자산(다주택 중과 대상)을 제외하므로 중과 지정 시엔 공제하지 않는다.
  const surchargeApplied = isNum(heavyOwnershipSurcharge) && heavyOwnershipSurcharge > 0;
  const holdingYears = holdingMonths / 12;
  const ltRate = surchargeApplied ? 0 : longTermHoldingRate(holdingYears);
  const longTermDeduction = gain > 0 ? gain * ltRate : 0;
  const gainAfterLT = gain - longTermDeduction;

  const taxBase = Math.max(0, gainAfterLT - CAPITAL_GAINS_TAX.basicDeduction);

  if (taxBase === 0) {
    return {
      ...known(0, `양도차익 ${fmt(gain)} — 공제 후 과세표준 0`),
      breakdown: {
        gain: Math.round(gain),
        longTermDeduction: Math.round(longTermDeduction),
        taxBase: 0,
        nationalTax: 0,
        localIncomeTax: 0,
      },
    };
  }

  // 단기 보유 세율 (소득세법 §104①2·3).
  // 조문상 일반 자산은 50/40%이고 주택·조합원입주권·분양권만 70/60%다.
  let shortTermTax = null;
  let shortTermBasis = null;
  if (holdingMonths < 12) {
    shortTermTax = taxBase * CAPITAL_GAINS_TAX.shortTerm.under1Year;
    shortTermBasis = '보유 1년 미만 주택 단일세율 70% (소득세법 §104①3)';
  } else if (holdingMonths < 24) {
    shortTermTax = taxBase * CAPITAL_GAINS_TAX.shortTerm.under2Years;
    shortTermBasis = '보유 1~2년 주택 단일세율 60% (소득세법 §104①2)';
  }

  const { amount: basicTax, bracket } = applyBrackets(taxBase, CAPITAL_GAINS_TAX.brackets);
  const hasSurcharge = surchargeApplied;

  let nationalTax;
  let rateBasis;

  if (!hasSurcharge) {
    if (shortTermTax !== null) {
      nationalTax = shortTermTax;
      rateBasis = shortTermBasis;
    } else {
      nationalTax = basicTax;
      rateBasis = `2년 이상 보유, 기본세율 ${(bracket.rate * 100).toFixed(0)}% 구간 (소득세법 §55①)`;
    }
  } else {
    // 다주택 중과: 기본세율 + 가산율 (§104⑦)
    const surchargedTax =
      taxBase * (bracket.rate + heavyOwnershipSurcharge) - (bracket.deduction ?? 0);
    const surchargedBasis =
      `기본세율 ${(bracket.rate * 100).toFixed(0)}% + 다주택 중과 ` +
      `${(heavyOwnershipSurcharge * 100).toFixed(0)}%p (소득세법 §104⑦, 명시 지정)`;

    if (shortTermTax !== null) {
      // §104⑦ 후단: 2년 미만이면 중과세액과 단기세율세액 중 **큰 세액**.
      // 하나만 적용하면 과소계상된다.
      if (surchargedTax >= shortTermTax) {
        nationalTax = surchargedTax;
        rateBasis = `${surchargedBasis}; 단기세율 산출액보다 커서 채택 (§104⑦ 후단 "큰 세액")`;
      } else {
        nationalTax = shortTermTax;
        rateBasis = `${shortTermBasis}; 중과 산출액보다 커서 채택 (§104⑦ 후단 "큰 세액")`;
      }
    } else {
      nationalTax = surchargedTax;
      rateBasis = surchargedBasis;
    }
  }

  const localIncomeTax = nationalTax * CAPITAL_GAINS_TAX.localIncomeTaxRate;
  const total = nationalTax + localIncomeTax;

  return {
    ...known(
      total,
      `양도차익 ${fmt(gain)}` +
        (ltRate > 0
          ? ` − 장기보유특별공제 ${(ltRate * 100).toFixed(0)}% ${fmt(longTermDeduction)} (§95② 표1)`
          : '') +
        ` − 기본공제 250만원 = 과표 ${fmt(taxBase)}; ${rateBasis}; + 지방소득세 10%`
    ),
    breakdown: {
      gain: Math.round(gain),
      longTermDeduction: Math.round(longTermDeduction),
      taxBase: Math.round(taxBase),
      nationalTax: Math.round(nationalTax),
      localIncomeTax: Math.round(localIncomeTax),
    },
  };
}

/* ────────────────────── 게이트 + 수익 계산 ────────────────────── */
/**
 * 8대 비용을 전부 계산한다. 던지지 않는다 — 미확정 항목은 amount:null로 남는다.
 *
 * 양도세의 necessaryExpenses는 앞선 항목들로 자동 합산할 수 있으므로,
 * 명시되지 않았고 선행 항목이 전부 확정된 경우에 한해 채워 넣는다.
 */
export function computeCosts(input = {}) {
  const results = {
    acquisitionTax: calcAcquisitionTax(input.acquisitionTax),
    registrationCost: calcRegistrationCost(input.registrationCost),
    evictionCost: calcEvictionCost(input.evictionCost),
    arrearsCost: calcArrearsCost(input.arrearsCost),
    repairCost: calcRepairCost(input.repairCost),
    brokerageFee: calcBrokerageFee(input.brokerageFee),
    holdingCost: calcHoldingCost(input.holdingCost),
  };

  // 필요경비 자동 합산: 취득세 + 법무사비 + 중개보수 + 수선비(자본적지출)
  const cgtInput = { ...(input.capitalGainsTax ?? {}) };
  if (!isNum(cgtInput.necessaryExpenses)) {
    // 소득세법 §97①2는 **자본적지출액**만 필요경비로 본다.
    // 수선비 전액을 넣으면 도배·장판 같은 수익적지출까지 공제돼 양도세가 과소계상된다.
    // 그래서 구분 금액을 직접 받는다. 없으면 필요경비를 만들지 않고 양도세를 막는다.
    const capex = input.repairCost?.capitalExpenditureWon;
    const parts = [results.acquisitionTax, results.registrationCost, results.brokerageFee];
    if (isNum(capex) && parts.every((r) => isNum(r.amount))) {
      cgtInput.necessaryExpenses = parts.reduce((s, r) => s + r.amount, 0) + capex;
      cgtInput.autoNecessaryExpenses = true;
    }
  }
  results.capitalGainsTax = calcCapitalGainsTax(cgtInput);

  return results;
}

/** 미확정 항목 목록. 화면에 그대로 띄운다. */
export function findMissing(results) {
  return COST_ITEMS.filter((k) => !isNum(results[k]?.amount)).map((k) => ({
    item: k,
    label: COST_LABELS[k],
    reason: results[k]?.unknown_reason ?? '계산 결과 없음',
  }));
}

/**
 * 수익 계산. 8대 비용이 전부 확정된 경우에만 값을 돌려준다.
 * @throws {MissingCostError}
 */
export function calcProfit(input = {}) {
  const costs = computeCosts(input);
  const missing = findMissing(costs);

  const { winningBid, salePrice, equity } = input;
  if (!isNum(winningBid)) {
    missing.push({ item: 'winningBid', label: '낙찰가', reason: '낙찰(입찰)가 미확정' });
  }
  if (!isNum(salePrice)) {
    missing.push({ item: 'salePrice', label: '예상 매도가', reason: '예상 매도가 미확정' });
  }
  if (missing.length > 0) throw new MissingCostError(missing);

  const totalCost = COST_ITEMS.reduce((s, k) => s + costs[k].amount, 0);
  const totalInvestment = winningBid + totalCost;
  const netProfit = salePrice - totalInvestment;

  return {
    costs,
    winningBid,
    salePrice,
    totalCost,
    totalInvestment,
    netProfit,
    roiOnTotal: netProfit / totalInvestment,
    roiOnEquity: isNum(equity) && equity > 0 ? netProfit / equity : null,
    warnings: buildWarnings(),
  };
}

function buildWarnings() {
  const w = [];
  const unv = unverifiedTables();
  if (unv.length > 0) {
    w.push(`세율표 미검증: ${unv.join(', ')} — 원문 대조 전까지 결과를 신뢰하지 말 것`);
  }
  return w;
}
