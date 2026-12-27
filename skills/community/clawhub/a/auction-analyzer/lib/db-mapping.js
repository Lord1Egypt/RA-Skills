/**
 * merge.mjs 결과 문서 → D1 행 변환.
 *
 * Worker 안에서 SQL을 조립하기 전에 여기서 값을 뽑는다. 순수 함수라 Node로 테스트된다.
 *
 * 규칙 하나만 지킨다: **미확정은 NULL로 넘긴다.**
 * 0으로 채우면 화면에 "0원"으로 뜨고, 그건 "확정된 0원"과 구별되지 않는다.
 */
import { COST_ITEMS } from './cost-engine.js';

/** 비용 항목 키 → D1 컬럼명 (schema.sql과 1:1) */
export const COST_COLUMNS = {
  acquisitionTax: 'acquisition_tax',
  registrationCost: 'registration_cost',
  evictionCost: 'eviction_cost',
  arrearsCost: 'arrears_cost',
  repairCost: 'repair_cost',
  brokerageFee: 'brokerage_fee',
  holdingCost: 'holding_cost',
  capitalGainsTax: 'capital_gains_tax',
};

const int = (v) => (Number.isFinite(v) ? Math.round(v) : null);
const num = (v) => (Number.isFinite(v) ? v : null);
const str = (v) => (typeof v === 'string' && v.trim() !== '' ? v : null);

/**
 * @param {object} doc merge.mjs가 만든 결과 문서
 * @returns {{property: object, costs: object, missing: object[], doc: object}}
 */
export function toRows(doc) {
  const profit = doc.profit ?? {};
  const blocked = profit.blocked === true;
  const costs = profit.costs ?? {};
  const ctx = doc.sections?.context ?? {};
  const loc = ctx.location ?? {};

  const property = {
    case_id: doc.case_id,
    address: str(loc.address ?? ctx.address),
    x: num(loc.coord?.x),
    y: num(loc.coord?.y),
    // 감정가·최저가는 아직 어느 에이전트도 확정 필드로 내지 않는다. 있으면 싣고 없으면 NULL.
    appraisal_won: int(doc.appraisalWon),
    min_bid_won: int(doc.minBidWon),
    analyzed_at: doc.analyzedAt,

    risk_grade: str(doc.sections?.risk?.overallGrade),
    rights_grade: str(doc.sections?.rights?.risk_grade),
    net_profit_won: blocked ? null : int(profit.netProfit),
    roi_on_total: blocked ? null : num(profit.roiOnTotal),
    max_bid_won: int(doc.riskAdjusted?.maxBid?.maxBid),
    missing_count: blocked ? (profit.missing?.length ?? 0) : 0,
    blocked: blocked ? 1 : 0,
  };

  const costRow = { case_id: doc.case_id };
  const basis = {};
  for (const item of COST_ITEMS) {
    costRow[COST_COLUMNS[item]] = int(costs[item]?.amount);
    if (costs[item]?.basis) basis[item] = costs[item].basis;
  }
  costRow.missing_json = JSON.stringify(blocked ? (profit.missing ?? []) : []);
  costRow.basis_json = JSON.stringify(basis);

  return { property, costs: costRow, missing: profit.missing ?? [], doc };
}

/** 저장 전 최소 검사. 여기서 막지 않으면 사건번호 없는 행이 들어간다. */
export function checkRows({ property }) {
  const errors = [];
  if (!str(property.case_id)) errors.push('case_id 없음');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(property.analyzed_at ?? '')) {
    errors.push('analyzed_at이 YYYY-MM-DD 형식이 아님');
  }
  // 막히지 않았다고 했는데 순이익이 없으면 화면이 빈칸이 된다
  if (property.blocked === 0 && property.net_profit_won === null) {
    errors.push('차단이 아닌데 순이익이 없음');
  }
  if (property.blocked === 1 && property.net_profit_won !== null) {
    errors.push('차단됐는데 순이익이 실려 있음');
  }
  return errors;
}
