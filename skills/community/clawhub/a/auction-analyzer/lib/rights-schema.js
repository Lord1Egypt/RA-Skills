/**
 * 권리분석가 출력 검증기.
 *
 * LLM 출력을 그대로 믿지 않는다. 특히 아래 셋은 기계가 다시 계산해서 대조한다:
 *  1. 대항력 발생일 = 전입신고일 + 1일 (주택임대차보호법 §3①)
 *     — 당일로 계산하는 실수가 가장 흔하고, 하루 차이로 인수/소멸이 뒤집힌다.
 *  2. 선순위 판정 = 대항력 발생일 < 말소기준권리 설정일
 *  3. 인용 없는 판정 금지 — quote가 비면 그 판정은 근거 없는 문장이다.
 *
 * 검증 실패는 에이전트를 다시 돌리라는 신호다. 조용히 넘기지 않는다.
 */

export const RISK_GRADES = ['높음', '보통', '낮음', '확인불가'];
export const CONFIDENCE_LEVELS = ['확정', '후보', '확인불가'];
export const OUTCOMES = ['소멸', '인수', '확인불가', '해당없음'];
// '해당없음' = 소유권 등기, 말소기준권리 자기 자신처럼 선후를 따질 대상이 아닌 항목
export const RELATIONS = ['선순위', '후순위', '확인불가', '해당없음'];

const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/**
 * 자유서술 필드 길이 상한.
 * 화면에서 한 줄로 훑는 값들이라 길면 잘려서 안 보인다.
 * quote는 원문 인용이므로 이 제한을 받지 않는다.
 */
export const MAX_PROSE_LEN = 80;

const isStr = (v) => typeof v === 'string' && v.trim().length > 0;
const isInt = (v) => Number.isInteger(v);
const isBool = (v) => typeof v === 'boolean';

/** 'YYYY-MM-DD' 유효성. 2월 30일 같은 값도 걸러낸다. */
export function isValidDate(s) {
  if (!isStr(s) || !DATE_RE.test(s)) return false;
  const d = new Date(`${s}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s;
}

/** 하루 뒤. 월·연 경계와 윤년을 UTC로 안전하게 넘긴다. */
export function nextDay(s) {
  if (!isValidDate(s)) return null;
  const d = new Date(`${s}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + 1);
  return d.toISOString().slice(0, 10);
}

/** a < b 이면 true. 둘 중 하나라도 날짜가 아니면 null(판정 불가). */
export function isBefore(a, b) {
  if (!isValidDate(a) || !isValidDate(b)) return null;
  return a < b; // ISO 문자열은 사전순 = 시간순
}

/**
 * 임차인이 말소기준권리보다 선순위인가.
 *
 * 등기 vs 등기와 규칙이 다르다. **같은 날이면 임차인이 이긴다.**
 *   대항력: 전입신고 익일 **0시**에 발생 (주택임대차보호법 §3①, 대법원 99다9981)
 *   등기:   등기소 업무개시 **9시** 이후 접수
 * 따라서 대항력 발생일 == 등기 설정일이면 시간상 임차인이 앞선다
 * (대법원 99다9981, 2001다30902).
 *
 * 헷갈리는 지점이라 예시를 남긴다:
 *   전입 03-11 → 대항력 03-12, 근저당 03-12 → 임차인 **선순위** (0시 vs 9시)
 *   전입 03-12 → 대항력 03-13, 근저당 03-12 → 임차인 **후순위**
 */
export function isTenantSeniorToBaseRight(opposingPowerDate, baseRightDate) {
  if (!isValidDate(opposingPowerDate) || !isValidDate(baseRightDate)) return null;
  return opposingPowerDate <= baseRightDate;
}

/**
 * 우선변제권 발생일 (대법원 97다22393, 98다26002).
 *  - 확정일자가 대항요건 구비일 **이전 또는 당일**이면 → 대항력과 같이 익일 0시
 *  - 확정일자가 그보다 **나중**이면 → 확정일자를 받은 날
 * 배당 *순위*를 정하는 날짜이며, 대항력(인수 여부)과는 다른 축이다.
 */
export function priorityDate(moveInDate, fixedDate) {
  const opposing = nextDay(moveInDate);
  if (!opposing || !isValidDate(fixedDate)) return null;
  return fixedDate <= moveInDate ? opposing : fixedDate;
}

/**
 * @param {object} doc 권리분석가가 낸 JSON
 * @returns {{ok: boolean, errors: object[], warnings: object[]}}
 */
export function validateRightsAnalysis(doc) {
  const errors = [];
  const warnings = [];
  const err = (path, message) => errors.push({ path, message });
  const warn = (path, message) => warnings.push({ path, message });

  if (!doc || typeof doc !== 'object') {
    return { ok: false, errors: [{ path: '', message: '객체가 아님' }], warnings };
  }

  /* ── 사건번호 ── */
  if (doc.case_id !== null && !isStr(doc.case_id)) {
    err('case_id', '문자열이거나 null이어야 함');
  }

  /* ── 말소기준권리 ── */
  const br = doc.base_right;
  if (!br || typeof br !== 'object') {
    err('base_right', '누락');
  } else {
    if (br.date !== null && !isValidDate(br.date)) {
      err('base_right.date', `YYYY-MM-DD 형식이 아님: ${JSON.stringify(br.date)}`);
    }
    if (!CONFIDENCE_LEVELS.includes(br.confidence)) {
      err('base_right.confidence', `${CONFIDENCE_LEVELS.join('/')} 중 하나여야 함`);
    }
    if (br.amount !== null && !isInt(br.amount)) {
      err('base_right.amount', '원 단위 정수이거나 null이어야 함');
    }
    // 판정을 했으면 근거를 대야 한다
    if (isStr(br.type) && !isStr(br.quote)) {
      err('base_right.quote', '말소기준권리를 지목했으면 원문 인용이 있어야 함');
    }
    // 못 찾았으면 이유를 남겨야 한다
    if (!isStr(br.type) && !isStr(br.unknown_reason)) {
      err('base_right.unknown_reason', '말소기준권리를 특정 못했으면 이유를 남겨야 함');
    }
    if (br.confidence === '확정') {
      warn('base_right.confidence', '등기부 원문 재확인 전 확정 판정 — 사람이 검증해야 함');
    }
  }

  /* ── 등기 목록 ── */
  const entries = doc.registry_entries;
  if (!Array.isArray(entries)) {
    err('registry_entries', '배열이어야 함');
  } else {
    entries.forEach((e, i) => {
      const p = `registry_entries[${i}]`;
      if (e.date !== null && !isValidDate(e.date)) err(`${p}.date`, 'YYYY-MM-DD 형식이 아님');
      if (e.outcome != null && !OUTCOMES.includes(e.outcome)) {
        err(`${p}.outcome`, `${OUTCOMES.join('/')} 중 하나여야 함`);
      }
      if (!isStr(e.quote) && e.outcome !== '확인불가') {
        err(`${p}.quote`, '판정했으면 원문 인용이 있어야 함');
      }
      if (e.relation != null && !RELATIONS.includes(e.relation)) {
        err(`${p}.relation`, `${RELATIONS.join('/')} 중 하나여야 함 (받은 값: ${e.relation})`);
      }

      // 말소기준권리와의 선후를 기계가 다시 계산해서 대조한다.
      // '해당없음'은 선후를 따질 대상이 아니므로 건너뛴다.
      const before = isBefore(e.date, br?.date);
      if (before !== null && e.relation != null && e.relation !== '해당없음') {
        if (e.date === br?.date) {
          // 같은 날은 등기 접수번호로 갈린다. 자료에 없으면 판정 불가.
          if (e.relation !== '확인불가') {
            warn(`${p}.relation`, '말소기준권리와 같은 날 — 접수번호 없이는 선후 판정 불가');
          }
        } else {
          const expected = before ? '선순위' : '후순위';
          if (e.relation !== expected) {
            err(`${p}.relation`, `날짜상 ${expected}인데 ${e.relation}으로 적혀 있음`);
          }
        }
      }
    });
  }

  /* ── 순위 무관 인수 권리 ── */
  if (!Array.isArray(doc.assumed_rights)) {
    err('assumed_rights', '배열이어야 함');
  }

  /* ── 임차인 ── */
  const tenants = doc.tenants;
  if (!Array.isArray(tenants)) {
    err('tenants', '배열이어야 함');
  } else {
    tenants.forEach((t, i) => {
      const p = `tenants[${i}]`;

      for (const f of ['moveInDate', 'opposingPowerDate', 'fixedDate', 'distributionDeadline']) {
        if (t[f] !== null && t[f] !== undefined && !isValidDate(t[f])) {
          err(`${p}.${f}`, `YYYY-MM-DD 형식이 아님: ${JSON.stringify(t[f])}`);
        }
      }
      if (t.deposit !== null && t.deposit !== undefined && !isInt(t.deposit)) {
        err(`${p}.deposit`, '원 단위 정수이거나 null이어야 함');
      }

      // 1) 대항력 발생일 = 전입신고일 + 1일
      if (isValidDate(t.moveInDate)) {
        const expected = nextDay(t.moveInDate);
        if (t.opposingPowerDate !== expected) {
          err(
            `${p}.opposingPowerDate`,
            `전입신고 ${t.moveInDate}의 대항력 발생일은 ${expected}인데 ` +
              `${JSON.stringify(t.opposingPowerDate)}로 계산됨 (주택임대차보호법 §3①)`
          );
        }
      }

      // 2) 대항력 "성립"과 "대항 가능"은 다른 층위다.
      //    성립: 주택임대차보호법 §3① — 인도 + 주민등록이면 요건 충족
      //    소멸: 민사집행법 §91③ — 저당권 등에 "대항할 수 없는 경우" 매각으로 소멸
      //    후순위라서 소멸하는 것이지, 대항력이 없어서가 아니다.
      //    hasOpposingPower(요건)와 seniorToBaseRight(순위)를 뭉개는 오판이 잦아 양방향으로 막는다.
      if (t.occupying === false && t.hasOpposingPower === true) {
        err(
          `${p}.hasOpposingPower`,
          '점유가 없으면 대항력이 성립하지 않음 (전입 + 점유 둘 다 필요)'
        );
      }
      if (isValidDate(t.moveInDate) && t.occupying === true && t.hasOpposingPower === false) {
        err(
          `${p}.hasOpposingPower`,
          `전입신고(${t.moveInDate}) + 점유가 확인되면 대항력은 성립한다 (주택임대차보호법 §3①). ` +
            '후순위라서 소멸하는 것은 seniorToBaseRight로 표시할 것 (민사집행법 §91③)'
        );
      }
      if (!isValidDate(t.moveInDate) && t.hasOpposingPower === true) {
        err(`${p}.hasOpposingPower`, '전입신고일 없이 대항력이 성립할 수 없음');
      }

      // 3) 선순위 판정을 기계가 다시 계산.
      //    등기 vs 등기와 달리 **같은 날이면 임차인이 이긴다** (0시 vs 9시).
      const senior = isTenantSeniorToBaseRight(t.opposingPowerDate, br?.date);
      if (senior !== null && isBool(t.seniorToBaseRight) && t.seniorToBaseRight !== senior) {
        err(
          `${p}.seniorToBaseRight`,
          `대항력 ${t.opposingPowerDate} vs 말소기준권리 ${br.date} → ${senior}인데 ` +
            `${t.seniorToBaseRight}로 적혀 있음`
        );
      }

      // 4) 후순위인데 인수한다고 하면 모순
      if (t.seniorToBaseRight === false && t.assumedByBuyer === true) {
        err(`${p}.assumedByBuyer`, '후순위 임차인은 인수 대상이 아님 (명도비만 발생)');
      }

      // 5) 선순위 + 배당요구 없음 → 반드시 인수
      if (t.seniorToBaseRight === true && t.demandedDistribution === false) {
        if (t.assumedByBuyer !== true) {
          err(
            `${p}.assumedByBuyer`,
            '선순위 대항력 임차인이 배당요구를 안 했으면 보증금 전액 인수'
          );
        }
      }

      // 6) 배당요구를 했다면 종기 내 여부가 판정돼야 한다
      if (t.demandedDistribution === true && t.withinDeadline == null) {
        warn(`${p}.withinDeadline`, '배당요구 종기 내 제출 여부 미판정 — 인수 여부가 갈린다');
      }

      // 7) 배당 자격은 대항력 순위와 **무관**하다.
      //    대항력 = 매수인에게 임차권을 주장할 수 있느냐 (인수 여부)
      //    확정일자 = 배당에서 몇 번째로 돈을 받느냐 (배당 순위)
      //    후순위라서 배당을 못 받는 게 아니라, 앞 순위가 다 가져가서 남는 게 없을 뿐이다.
      //    이 둘을 섞는 오판이 흔해서 별도 필드로 분리해 대조한다.
      if (isBool(t.distributionEligible)) {
        // 예외: 경매개시결정등기 전에 임차권등기명령에 따른 임차권등기를 마친 임차인은
        // 배당요구를 하지 않아도 당연히 배당에 참가한다 (대법원 2005다33039).
        const byRegistration = t.leaseRegistrationOrder === true;
        const eligible =
          byRegistration ||
          (isValidDate(t.fixedDate) && t.demandedDistribution === true && t.withinDeadline === true);
        if (t.distributionEligible !== eligible) {
          err(
            `${p}.distributionEligible`,
            `확정일자(${t.fixedDate}) + 배당요구(${t.demandedDistribution}) + ` +
              `종기내(${t.withinDeadline}) + 임차권등기(${t.leaseRegistrationOrder}) ` +
              `→ ${eligible}인데 ${t.distributionEligible}로 적혀 있음. ` +
              '대항력 순위와 배당 자격은 별개다'
          );
        }
      } else if (isValidDate(t.fixedDate)) {
        warn(
          `${p}.distributionEligible`,
          '확정일자가 있는데 배당 자격이 미판정 — 대항력 순위와 혼동하기 쉬운 지점'
        );
      }

      // 8) 판정 근거
      if (!isStr(t.quote) && !isStr(t.unknown_reason)) {
        err(`${p}.quote`, '원문 인용이나 미확인 사유 중 하나는 있어야 함');
      }
    });
  }

  /* ── 인수 보증금 ── */
  const total = doc.assumed_deposit_total;
  if (total !== null && total !== undefined && !isInt(total)) {
    err('assumed_deposit_total', '원 단위 정수이거나 null이어야 함');
  }
  if ((total === null || total === undefined) && !isStr(doc.assumed_deposit_unknown_reason)) {
    err('assumed_deposit_unknown_reason', '인수 보증금이 null이면 이유를 남겨야 함');
  }
  if (isInt(total) && total > 0 && Array.isArray(tenants)) {
    const anyAssumed = tenants.some((t) => t.assumedByBuyer === true);
    if (!anyAssumed) {
      err('assumed_deposit_total', '인수 임차인이 없는데 인수 보증금이 잡혀 있음');
    }
  }

  /* ── 위험등급 ── */
  if (!RISK_GRADES.includes(doc.risk_grade)) {
    err('risk_grade', `${RISK_GRADES.join('/')} 중 하나여야 함`);
  }
  if (Array.isArray(doc.assumed_rights) && doc.assumed_rights.length > 0) {
    if (doc.risk_grade !== '높음') {
      err('risk_grade', '순위 무관 인수 권리가 있으면 위험등급은 높음이어야 함');
    }
  }
  if (!isStr(br?.type) && doc.risk_grade !== '확인불가') {
    err('risk_grade', '말소기준권리를 특정 못했으면 위험등급은 확인불가여야 함');
  }

  if (!Array.isArray(doc.notes)) err('notes', '배열이어야 함');

  /* ── 자유서술 길이 ──
   * 에이전트가 프롬프트를 무시하고 문단을 쓰는 일이 잦다.
   * 판정을 막을 일은 아니므로 error가 아니라 warning으로 남긴다.
   * quote는 원문이라 검사 대상이 아니다.
   */
  const checkProse = (path, v) => {
    if (isStr(v) && v.length > MAX_PROSE_LEN) {
      warn(path, `${v.length}자 — ${MAX_PROSE_LEN}자 이내 한 문장으로 줄일 것`);
    }
  };
  checkProse('unknown_reason', doc.unknown_reason);
  checkProse('assumed_deposit_unknown_reason', doc.assumed_deposit_unknown_reason);
  checkProse('base_right.unknown_reason', br?.unknown_reason);
  if (Array.isArray(tenants)) {
    tenants.forEach((t, i) => {
      checkProse(`tenants[${i}].reason`, t.reason);
      checkProse(`tenants[${i}].unknown_reason`, t.unknown_reason);
    });
  }
  if (Array.isArray(entries)) {
    entries.forEach((e, i) => checkProse(`registry_entries[${i}].unknown_reason`, e.unknown_reason));
  }
  if (Array.isArray(doc.notes)) {
    doc.notes.forEach((n, i) => checkProse(`notes[${i}]`, n));
  }

  return { ok: errors.length === 0, errors, warnings };
}
