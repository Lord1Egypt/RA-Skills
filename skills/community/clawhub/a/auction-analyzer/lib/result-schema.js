/**
 * 최종 결과 문서 스키마 + 검증.
 *
 * 오케스트레이터가 5개 섹션(권리·리스크·수익·전략·입지시세)을 모아 만든 문서를 검사한다.
 *
 * 설계 원칙 하나: **섹션 하나가 실패해도 문서는 만든다.**
 * 대신 그 섹션은 `errors`에 이름이 남고, 수익률은 게이트가 막는다.
 * 전부 아니면 전무로 하면 권리분석만 성공한 물건에서 아무것도 못 본다.
 */

export const SECTIONS = ['rights', 'risk', 'profit', 'strategy', 'context'];

/** 이게 없으면 입찰 판단 자체가 성립하지 않는다 */
export const REQUIRED_SECTIONS = ['rights', 'risk'];

const isStr = (v) => typeof v === 'string' && v.trim().length > 0;

/**
 * @param {object} doc 병합 결과
 * @returns {{ok: boolean, errors: object[], warnings: object[]}}
 */
export function validateResult(doc) {
  const errors = [];
  const warnings = [];
  const err = (path, message) => errors.push({ path, message });
  const warn = (path, message) => warnings.push({ path, message });

  if (!doc || typeof doc !== 'object') {
    return { ok: false, errors: [{ path: '', message: '객체가 아님' }], warnings };
  }

  if (!isStr(doc.case_id)) err('case_id', '사건번호는 필수다 — 물건을 식별할 수 없다');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(doc.analyzedAt ?? '')) {
    err('analyzedAt', 'YYYY-MM-DD 형식이어야 함');
  }

  if (!doc.sections || typeof doc.sections !== 'object') {
    return {
      ok: false,
      errors: [...errors, { path: 'sections', message: '객체여야 함' }],
      warnings,
    };
  }
  for (const k of Object.keys(doc.sections)) {
    if (!SECTIONS.includes(k)) err(`sections.${k}`, `정의되지 않은 섹션: ${k}`);
  }

  if (!Array.isArray(doc.errors)) {
    return {
      ok: false,
      errors: [...errors, { path: 'errors', message: '배열이어야 함 (실패 섹션 목록)' }],
      warnings,
    };
  }
  const failed = doc.errors.map((e) => e?.section);

  for (const s of SECTIONS) {
    const present = doc.sections[s] != null;
    const isFailed = failed.includes(s);
    if (present && isFailed) err(`sections.${s}`, '실패로 기록됐는데 내용도 들어 있다');
    if (!present && !isFailed) {
      // 조용히 빠진 섹션이 제일 위험하다. 화면에서는 그냥 안 보인다.
      err(`sections.${s}`, '섹션이 없는데 errors에도 없다 — 빠진 이유를 남길 것');
    }
    if (!present && REQUIRED_SECTIONS.includes(s)) {
      warn(`sections.${s}`, '권리·리스크 없이는 입찰 판단을 할 수 없다');
    }
  }

  // 파싱 중 버린 텍스트처럼 "통과했지만 사람이 알아야 하는 것"
  if (doc.warnings !== undefined && !Array.isArray(doc.warnings)) {
    err('warnings', '배열이어야 함');
  }

  /* 수익은 값이 있거나 막힌 이유가 있거나 둘 중 하나다. 둘 다 없으면 화면이 빈칸이 된다. */
  const p = doc.profit;
  if (p == null) {
    err('profit', '수익 결과 또는 차단 사유가 필요하다');
  } else if (p.blocked) {
    if (!Array.isArray(p.missing) || p.missing.length === 0) {
      err('profit.missing', '차단됐으면 누락 항목을 나열해야 한다');
    }
  } else if (!Number.isFinite(p.netProfit)) {
    err('profit.netProfit', '차단이 아닌데 순이익이 숫자가 아니다');
  }

  doc.errors.forEach((e, i) => {
    if (!SECTIONS.includes(e?.section)) {
      err(`errors[${i}].section`, `알 수 없는 섹션: ${e?.section}`);
    }
    if (!isStr(e?.reason)) err(`errors[${i}].reason`, '실패 사유를 적을 것');
  });

  return { ok: errors.length === 0, errors, warnings };
}
