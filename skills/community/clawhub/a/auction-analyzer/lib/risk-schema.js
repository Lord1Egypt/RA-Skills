/**
 * 리스크심판관 출력 검증기.
 *
 * 이 에이전트의 주요 실패 모드는 하나다: **`확인불가`를 안전으로 접는 것.**
 * 자료에 언급이 없다는 이유로 `미발견`이라 적으면 화면에 초록불이 켜지고
 * 사람은 확인 없이 입찰한다. 그래서 아래를 기계가 다시 계산해 대조한다.
 *
 *  1. `확인불가` 개수 (에이전트가 센 값과 대조)
 *  2. 등급 (개수와 발견 항목으로 재산정)
 *  3. status ↔ impact ↔ quote 정합성
 *  4. 11개 항목 전부 존재 여부 — 빠진 항목은 조용한 `미발견`과 같다
 */

export const RISK_ITEMS = [
  '유치권',
  '법정지상권',
  '분묘기지권',
  '가처분',
  '예고등기',
  '선순위임차인',
  '대지권미등기',
  '토지거래허가구역',
  '위반건축물',
  '체납국세지방세',
  '대규모수선',
];

/** 말소기준권리 순위와 무관하게 매수인이 인수하는 항목 (민사집행법 §91⑤ 등) */
export const RANK_INDEPENDENT_ITEMS = [
  '유치권',
  '법정지상권',
  '분묘기지권',
  '가처분',
  '예고등기',
];

export const STATUSES = ['발견', '미발견', '확인불가'];
export const IMPACTS = ['인수', '비용', '없음', '확인불가'];
export const GRADES = ['높음', '보통', '낮음', '확인불가'];

export const MAX_PROSE_LEN = 80;

const isStr = (v) => typeof v === 'string' && v.trim().length > 0;
const isInt = (v) => Number.isInteger(v);

/**
 * 등급 재산정. 에이전트 판단을 믿지 않고 여기서 다시 매긴다.
 * 규칙은 risk-judge.md와 같아야 한다.
 */
export function computeGrade(risks) {
  const by = (item) => risks.find((r) => r.item === item);
  const unverified = risks.filter((r) => r.status === '확인불가').length;

  if (RANK_INDEPENDENT_ITEMS.some((i) => by(i)?.status === '발견')) return '높음';
  if (by('선순위임차인')?.status === '발견') return '높음';

  // 절반 이상을 판정 못 했으면 등급 자체가 의미 없다
  if (unverified >= Math.ceil(RISK_ITEMS.length / 2)) return '확인불가';

  const unverifiedRankIndependent = RANK_INDEPENDENT_ITEMS.some(
    (i) => by(i)?.status === '확인불가'
  );
  if (unverified >= 3 || unverifiedRankIndependent) return '보통';

  if (risks.length > 0 && risks.every((r) => r.status === '미발견')) return '낮음';

  return '보통';
}

/**
 * @param {object} doc 리스크심판관이 낸 JSON
 * @returns {{ok: boolean, errors: object[], warnings: object[]}}
 */
export function validateRiskAnalysis(doc) {
  const errors = [];
  const warnings = [];
  const err = (path, message) => errors.push({ path, message });
  const warn = (path, message) => warnings.push({ path, message });

  if (!doc || typeof doc !== 'object') {
    return { ok: false, errors: [{ path: '', message: '객체가 아님' }], warnings };
  }

  if (doc.case_id !== null && !isStr(doc.case_id)) {
    err('case_id', '문자열이거나 null이어야 함');
  }

  const risks = doc.risks;
  if (!Array.isArray(risks)) {
    return {
      ok: false,
      errors: [...errors, { path: 'risks', message: '배열이어야 함' }],
      warnings,
    };
  }

  /* ── 11개 항목이 전부 있어야 한다 ──
   * 빠진 항목은 화면에서 아무것도 안 보이므로 조용한 `미발견`과 같다.
   */
  const seen = risks.map((r) => r.item);
  for (const item of RISK_ITEMS) {
    if (!seen.includes(item)) {
      err('risks', `점검 항목 누락: ${item} — 해당 없어도 확인불가로 남겨야 함`);
    }
  }
  risks.forEach((r, i) => {
    if (!RISK_ITEMS.includes(r.item)) {
      err(`risks[${i}].item`, `정의되지 않은 항목: ${r.item}`);
    }
  });
  const dupes = seen.filter((v, i) => seen.indexOf(v) !== i);
  if (dupes.length > 0) err('risks', `중복 항목: ${[...new Set(dupes)].join(', ')}`);

  /* ── 항목별 정합성 ── */
  risks.forEach((r, i) => {
    const p = `risks[${i}]`;

    if (!STATUSES.includes(r.status)) {
      err(`${p}.status`, `${STATUSES.join('/')} 중 하나여야 함 (받은 값: ${r.status})`);
      return; // status가 틀리면 이후 대조가 의미 없다
    }
    if (!IMPACTS.includes(r.impact)) {
      err(`${p}.impact`, `${IMPACTS.join('/')} 중 하나여야 함 (받은 값: ${r.impact})`);
    }

    // 판정했으면 근거를 대야 한다. 인용이 없으면 그건 확인불가다.
    if ((r.status === '발견' || r.status === '미발견') && !isStr(r.quote)) {
      err(
        `${p}.quote`,
        `${r.status} 판정에는 원문 인용이 필요하다. 인용할 문장이 없으면 확인불가로 남길 것`
      );
    }

    // 확인불가인데 해결 방법이 없으면 그냥 "모름"이라 쓸모가 없다
    if (r.status === '확인불가') {
      if (!isStr(r.howToVerify)) {
        err(`${p}.howToVerify`, '확인불가에는 무엇을 어디서 확인하면 되는지 적어야 함');
      }
      if (r.impact !== '확인불가') {
        err(`${p}.impact`, '확인불가 항목의 영향은 확인불가여야 함 (안전으로 접지 말 것)');
      }
    }

    // `없음`은 미발견일 때만
    if (r.impact === '없음' && r.status !== '미발견') {
      err(`${p}.impact`, `영향 '없음'은 status가 미발견일 때만 쓸 수 있다 (현재 ${r.status})`);
    }

    // 순위 무관 인수 항목을 발견했으면 영향은 인수다
    if (RANK_INDEPENDENT_ITEMS.includes(r.item) && r.status === '발견' && r.impact !== '인수') {
      err(
        `${p}.impact`,
        `${r.item}은 말소기준권리 순위와 무관하게 매수인이 인수한다 (민사집행법 §91⑤ 등)`
      );
    }

    if (r.estimatedCostWon !== null && r.estimatedCostWon !== undefined) {
      if (!isInt(r.estimatedCostWon)) {
        err(`${p}.estimatedCostWon`, '원 단위 정수이거나 null이어야 함');
      } else if (r.status !== '발견') {
        err(`${p}.estimatedCostWon`, `${r.status} 항목에 금액을 넣지 말 것 (지어낸 숫자다)`);
      }
    }
  });

  /* ── 확인불가 개수 재계산 ── */
  const actualUnverified = risks.filter((r) => r.status === '확인불가').length;
  if (doc.unverifiedCount !== undefined && doc.unverifiedCount !== actualUnverified) {
    err(
      'unverifiedCount',
      `실제 확인불가는 ${actualUnverified}건인데 ${doc.unverifiedCount}로 적혀 있음`
    );
  }

  /* ── 등급 재산정 ── */
  if (!GRADES.includes(doc.overallGrade)) {
    err('overallGrade', `${GRADES.join('/')} 중 하나여야 함`);
  } else {
    const expected = computeGrade(risks);
    if (doc.overallGrade !== expected) {
      err(
        'overallGrade',
        `확인불가 ${actualUnverified}건 기준 등급은 ${expected}인데 ${doc.overallGrade}로 적혀 있음`
      );
    }
  }

  if (!Array.isArray(doc.notes)) err('notes', '배열이어야 함');

  /* ── 자유서술 길이 (경고) ── */
  const checkProse = (path, v) => {
    if (isStr(v) && v.length > MAX_PROSE_LEN) {
      warn(path, `${v.length}자 — ${MAX_PROSE_LEN}자 이내 한 문장으로 줄일 것`);
    }
  };
  checkProse('unknown_reason', doc.unknown_reason);
  risks.forEach((r, i) => {
    checkProse(`risks[${i}].howToVerify`, r.howToVerify);
    checkProse(`risks[${i}].unknown_reason`, r.unknown_reason);
  });
  if (Array.isArray(doc.notes)) doc.notes.forEach((n, i) => checkProse(`notes[${i}]`, n));

  return { ok: errors.length === 0, errors, warnings };
}
