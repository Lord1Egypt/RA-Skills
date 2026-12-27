/**
 * 스트레스 / 위험조정 엔진.
 *
 * 목적: "잘 되면 얼마 버나"가 아니라 "얼마까지 써야 안 망하나"를 계산한다.
 *
 * 설계 결정 — 확률을 쓰지 않는다:
 *  명도 지연 확률, 매각 실패 확률 같은 값은 공개 데이터가 없다.
 *  "18% 확률로 지연"은 검증이 불가능하지만 "강제집행하면 850만원"은
 *  견적서로 검증된다. 그래서 확률 대신 경우의 수 + 방어값으로 다룬다.
 *  데이터가 쌓이기 전까지 확률 레이어는 만들지 않는다.
 *
 * 설계 결정 — 방어값을 코드에 넣지 않는다:
 *  기본 방어값을 여기 박아두면 그것도 지어낸 숫자다.
 *  정책은 호출부가 넘겨야 하고, policy.source에 누가 언제 정했는지 남겨야 한다.
 *  정책이 없으면 스트레스 계산도 거부한다.
 *
 * cost-engine.js는 건드리지 않는다. calcProfit()의 게이트는 그대로 남고,
 * 스트레스는 별도 경로로 간다. 화면에는 둘 다 보여준다.
 */

import { COST_ITEMS, COST_LABELS, computeCosts, findMissing, calcProfit } from './cost-engine.js';

/** 미확정 항목이 있는데 그걸 덮을 정책도 없을 때. */
export class MissingPolicyError extends Error {
  constructor(missing) {
    const names = missing.map((m) => m.label ?? m.item);
    super(`스트레스 계산 불가 — 미확정이고 방어값 정책도 없는 항목: ${names.join(', ')}`);
    this.name = 'MissingPolicyError';
    this.missing = missing;
  }
}

const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const clone = (o) => structuredClone(o);

/* ────────────────── 입력 변형 헬퍼 ──────────────────
 * 낙찰가·매도가·보유기간은 여러 비용 항목에 동시에 들어간다.
 * 한 곳만 바꾸면 조용히 앞뒤가 안 맞는 계산이 나오므로 묶어서 바꾼다.
 */

/** 낙찰가를 바꾼다. 취득세 과세표준과 양도세 취득가가 함께 따라간다. */
export function withBid(input, bid) {
  const o = clone(input);
  o.winningBid = bid;
  o.acquisitionTax = { ...(o.acquisitionTax ?? {}), price: bid };
  o.capitalGainsTax = { ...(o.capitalGainsTax ?? {}), acquisitionPrice: bid };
  return o;
}

/** 매도가를 바꾼다. 중개보수와 양도세 양도가가 함께 따라간다. */
export function withSalePrice(input, price) {
  const o = clone(input);
  o.salePrice = price;
  o.brokerageFee = { ...(o.brokerageFee ?? {}), salePrice: price };
  o.capitalGainsTax = { ...(o.capitalGainsTax ?? {}), salePrice: price };
  return o;
}

/** 보유기간을 바꾼다. 보유비용과 양도세 보유기간이 함께 따라간다. */
export function withHoldingMonths(input, months) {
  const o = clone(input);
  o.holdingCost = { ...(o.holdingCost ?? {}), holdingMonths: months };
  o.capitalGainsTax = { ...(o.capitalGainsTax ?? {}), holdingMonths: months };
  return o;
}

/* ────────────────── 정책 적용 ────────────────── */

/**
 * 미확정 항목에만 정책 방어값을 채운다. 이미 확정된 항목은 건드리지 않는다.
 * @returns {{input: object, applied: object[], stillMissing: object[]}}
 */
export function applyPolicy(input, policy, { skipOverrides = [] } = {}) {
  if (!policy || typeof policy !== 'object') {
    throw new MissingPolicyError([
      { item: 'policy', label: '스트레스 정책', reason: '정책 객체 없음' },
    ]);
  }
  if (!policy.source || typeof policy.source !== 'string') {
    throw new MissingPolicyError([
      {
        item: 'policy.source',
        label: '정책 출처',
        reason: '방어값을 누가 언제 정했는지 policy.source에 남겨야 한다',
      },
    ]);
  }

  const missing = findMissing(computeCosts(input));
  let out = clone(input);
  const applied = [];

  for (const m of missing) {
    const fallback = policy.items?.[m.item];
    if (!fallback) continue; // 남았는지는 전부 적용한 뒤 다시 센다
    // 정책은 금액이 아니라 *입력값*을 준다. 그래야 basis 설명이 그대로 남는다.
    //
    // 순서가 중요하다: 정책을 먼저 깔고 기존 입력을 위에 덮는다.
    // 반대로 하면 이미 확정된 값(그리고 역산이 넣은 시험값)을 정책이 밀어내서
    // 보유개월을 바꿔도 결과가 안 변하는 조용한 버그가 된다.
    out[m.item] = { ...fallback, ...(out[m.item] ?? {}) };
    applied.push({ item: m.item, label: m.label, reason: m.reason });
  }

  // 매도가 하락 같은 상위 변수 덮어쓰기.
  // 역산 중에는 그 변수를 스캔하고 있으므로 해당 override를 끈다.
  if (!skipOverrides.includes('salePrice') && isNum(policy.overrides?.salePrice)) {
    out = withSalePrice(out, policy.overrides.salePrice);
    applied.push({
      item: 'salePrice',
      label: '예상 매도가',
      reason: `정책 방어값으로 하향 (${policy.overrides.salePrice.toLocaleString('ko-KR')}원)`,
    });
  }
  if (!skipOverrides.includes('holdingMonths') && isNum(policy.overrides?.holdingMonths)) {
    out = withHoldingMonths(out, policy.overrides.holdingMonths);
    applied.push({
      item: 'holdingMonths',
      label: '보유기간',
      reason: `정책 방어값으로 연장 (${policy.overrides.holdingMonths}개월)`,
    });
  }

  // 누락 판정은 반드시 적용 *후*에 다시 한다.
  // 양도세 필요경비처럼 다른 항목이 채워지면 연쇄로 풀리는 게 있어서,
  // 적용 전 목록으로 판정하면 풀린 항목까지 "정책 없음"으로 막아버린다.
  const stillMissing = findMissing(computeCosts(out));

  return { input: out, applied, stillMissing };
}

/**
 * 스트레스 기준 수익 계산.
 * 정책으로도 못 채우는 항목이 남으면 MissingPolicyError를 던진다.
 */
export function calcStressed(input, policy) {
  const { input: stressed, applied, stillMissing } = applyPolicy(input, policy);
  if (stillMissing.length > 0) throw new MissingPolicyError(stillMissing);

  const result = calcProfit(stressed);
  return {
    ...result,
    stressed: true,
    policySource: policy.source,
    applied,
    warnings: [
      ...result.warnings,
      ...(applied.length > 0
        ? [
            `방어값 ${applied.length}건 적용됨 (${applied
              .map((a) => a.label)
              .join(', ')}) — 확정값 아님`,
          ]
        : []),
    ],
  };
}

/* ────────────────── 역산 ────────────────── */

/**
 * 값 하나를 훑으면서 순이익을 구한다.
 *
 * 이분탐색을 쓰지 않는 이유: 양도세가 보유 12개월(70%→60%)과
 * 24개월(→기본세율)에서 계단식으로 떨어진다. 순이익이 단조롭지 않아서
 * 이분탐색이 엉뚱한 답을 낸다. 훑어야 계단이 보인다.
 */
function scanProfit(makeInput, values) {
  return values.map((v) => {
    try {
      return { value: v, netProfit: calcProfit(makeInput(v)).netProfit, error: null };
    } catch (e) {
      return { value: v, netProfit: null, error: e.message };
    }
  });
}

/** 조건을 만족하는 연속 구간으로 묶는다. */
function toRanges(points, ok) {
  const ranges = [];
  let start = null;
  let last = null;
  for (const p of points) {
    if (ok(p)) {
      if (start === null) start = p.value;
      last = p.value;
    } else if (start !== null) {
      ranges.push({ from: start, to: last });
      start = null;
    }
  }
  if (start !== null) ranges.push({ from: start, to: last });
  return ranges;
}

/**
 * 목표 순이익을 지키는 최대 입찰가.
 *
 * 낙찰가가 오르면 취득세도 오르고 양도차익은 줄어 양도세도 바뀐다.
 * 이 순환 때문에 닫힌 식이 없어서 훑어서 찾는다.
 */
export function solveMaxBid(
  input,
  policy,
  { targetProfit = 0, min = 0, max = null, step = 1_000_000 } = {}
) {
  const upper = max ?? (isNum(input.salePrice) ? input.salePrice : null);
  if (!isNum(upper)) {
    return {
      maxBid: null,
      targetProfit,
      step,
      profitAtMax: null,
      unknown_reason: '탐색 상한 미확정 — 예상 매도가 필요',
    };
  }

  const values = [];
  for (let v = Math.max(0, min); v <= upper; v += step) values.push(v);

  const points = scanProfit((bid) => applyPolicy(withBid(input, bid), policy).input, values);
  const ok = points.filter((p) => isNum(p.netProfit) && p.netProfit >= targetProfit);

  if (ok.length === 0) {
    const firstErr = points.find((p) => p.error)?.error;
    return {
      maxBid: null,
      targetProfit,
      step,
      profitAtMax: null,
      unknown_reason:
        firstErr ?? `탐색 범위(${min}~${upper}) 안에 목표 순이익을 만족하는 입찰가 없음`,
    };
  }

  const best = ok.at(-1);
  return {
    maxBid: best.value,
    targetProfit,
    step,
    profitAtMax: best.netProfit,
    unknown_reason: null,
  };
}

/** 매도가 손익분기점. 이 아래로 팔면 원금 손실. */
export function findSalePriceFloor(input, policy, { step = 5_000_000, max = null } = {}) {
  const upper = max ?? (isNum(input.salePrice) ? input.salePrice * 1.5 : null);
  if (!isNum(upper)) {
    return {
      floor: null,
      marginFromExpected: null,
      unknown_reason: '탐색 상한 미확정 — 예상 매도가 필요',
    };
  }

  const values = [];
  for (let v = 0; v <= upper; v += step) values.push(v);
  // 매도가를 스캔하는 중이므로 매도가 방어값 override는 끈다.
  const points = scanProfit(
    (sp) => applyPolicy(withSalePrice(input, sp), policy, { skipOverrides: ['salePrice'] }).input,
    values
  );

  const first = points.find((p) => isNum(p.netProfit) && p.netProfit >= 0);
  if (!first) {
    return {
      floor: null,
      marginFromExpected: null,
      unknown_reason: '탐색 범위 안에서 순이익이 0 이상이 되는 매도가 없음',
    };
  }
  // 양수 = 예상 매도가에 그만큼 하락 여력이 있다.
  // 음수 = 하한선이 예상가보다 높다 = 예상대로 팔아도 손실. 이 경우가 더 중요하다.
  const margin = isNum(input.salePrice) ? 1 - first.value / input.salePrice : null;
  return {
    floor: first.value,
    marginFromExpected: margin,
    belowExpected: margin === null ? null : margin < 0,
    unknown_reason: null,
  };
}

/**
 * 보유기간별 흑자 구간.
 *
 * 단일 "한계 개월수"를 주지 않는 이유: 양도세가 12개월(70%→60%)과
 * 24개월(→기본세율)에서 계단식으로 떨어진다. 7개월에 적자로 돌아섰다가
 * 13개월에 다시 흑자가 되는 일이 실제로 생긴다.
 * 그 계단을 감추면 "7개월 안에 팔아야 한다"는 틀린 결론이 나온다.
 */
export function findProfitableHoldingMonths(input, policy, { maxMonths = 36 } = {}) {
  const values = Array.from({ length: maxMonths }, (_, i) => i + 1);
  // 보유기간을 스캔하는 중이므로 보유기간 방어값 override는 끈다.
  const points = scanProfit(
    (m) =>
      applyPolicy(withHoldingMonths(input, m), policy, { skipOverrides: ['holdingMonths'] }).input,
    values
  );

  const profitableRanges = toRanges(points, (p) => isNum(p.netProfit) && p.netProfit >= 0);
  const errors = points.filter((p) => p.error);

  return {
    profitableRanges,
    points: points.map((p) => ({ months: p.value, netProfit: p.netProfit })),
    // 흑자 구간이 끊겼다 = 양도세 계단을 넘나든다
    hasTaxCliff: profitableRanges.length > 1,
    unknown_reason: errors.length === points.length ? errors[0].error : null,
  };
}

/* ────────────────── 종합 ────────────────── */

/**
 * 화면에 그대로 올릴 위험조정 요약.
 * 확정 기준과 스트레스 기준을 나란히 둔다. 하나로 합치지 않는다.
 */
export function riskAdjustedSummary(input, policy, opts = {}) {
  const out = {
    confirmed: null,
    stressed: null,
    maxBid: null,
    salePriceFloor: null,
    holding: null,
  };

  try {
    out.confirmed = calcProfit(input);
  } catch (e) {
    out.confirmed = { blocked: true, reason: e.message, missing: e.missing ?? [] };
  }

  try {
    out.stressed = calcStressed(input, policy);
  } catch (e) {
    out.stressed = { blocked: true, reason: e.message, missing: e.missing ?? [] };
    return out; // 스트레스가 막히면 역산도 의미가 없다
  }

  out.maxBid = solveMaxBid(input, policy, opts.maxBid);
  out.salePriceFloor = findSalePriceFloor(input, policy, opts.salePriceFloor);
  out.holding = findProfitableHoldingMonths(input, policy, opts.holding);
  return out;
}

export { COST_ITEMS, COST_LABELS };
