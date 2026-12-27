/**
 * 국토교통부 실거래가 조회.
 *
 * 실측으로 확인한 API 동작 (2026-08-31, 강남구 11680 / 202606 기준):
 *  - 경로는 /1613000/{서비스ID}/get{서비스ID} 형태. `get` 접두사를 빼면
 *    NO_OPENAPI_SERVICE_ERROR가 난다 (키 문제로 오해하기 쉬움).
 *  - 키가 해당 서비스에 활용신청 승인되지 않았으면
 *    SERVICE_KEY_IS_NOT_REGISTERED_ERROR. 키 자체가 틀린 것과 같은 코드다.
 *  - 응답은 XML 고정. JSON 옵션 없음.
 *  - dealAmount는 **만원 단위 + 천단위 콤마** 문자열이다. '19,700' = 1억 9,700만원.
 *  - cdealType='해제'인 레코드가 섞여 온다. 거래해제 건이므로 시세에서 빼야 한다.
 *  - 단독/다가구는 floor·excluUseAr이 없고 plottageAr·totalFloorAr을 준다.
 *    지번도 '6**'처럼 마스킹되어 온다.
 *
 * LAWD_CD(법정동코드 5자리)는 별도 파일 없이 구한다:
 * VWorld geocode 응답의 refined.structure.level4AC 앞 5자리와 일치한다.
 * (11680 강남구 / 26350 해운대구 / 41135 분당구 실측 확인)
 */

const BASE = 'https://apis.data.go.kr/1613000';

/** 물건 유형 → 국토부 서비스 ID */
export const SERVICES = {
  apartment: { id: 'RTMSDataSvcAptTradeDev', label: '아파트 매매', nameField: 'aptNm' },
  villa: { id: 'RTMSDataSvcRHTrade', label: '연립다세대 매매', nameField: 'mhouseNm' },
  officetel: { id: 'RTMSDataSvcOffiTrade', label: '오피스텔 매매', nameField: 'offiNm' },
  house: { id: 'RTMSDataSvcSHTrade', label: '단독/다가구 매매', nameField: 'houseType' },
  apartmentRent: { id: 'RTMSDataSvcAptRent', label: '아파트 전월세', nameField: 'aptNm' },
};

/** 주소 지오코딩 결과(refined.structure)에서 LAWD_CD를 뽑는다. */
export function lawdCdFromGeocode(structure) {
  const code = structure?.level4AC;
  if (!code || String(code).length < 5) return null;
  return String(code).slice(0, 5);
}

/** 의존성 없이 <item> 블록만 긁는다. 국토부 응답은 중첩이 없어 이걸로 충분하다. */
export function parseItems(xml) {
  return [...xml.matchAll(/<item>([\s\S]*?)<\/item>/g)].map((m) => {
    const o = {};
    for (const f of m[1].matchAll(/<(\w+)>([\s\S]*?)<\/\1>/g)) o[f[1]] = f[2].trim();
    return o;
  });
}

const toWon = (v) => {
  const n = Number(String(v ?? '').replace(/[,\s]/g, ''));
  return Number.isFinite(n) ? n * 10_000 : null; // 만원 → 원
};

const pad2 = (n) => String(n).padStart(2, '0');

/** 원본 레코드를 공통 형태로 정규화한다. */
export function normalizeTrade(raw, type) {
  const spec = SERVICES[type];
  const { dealYear: y, dealMonth: m, dealDay: d } = raw;
  return {
    name: raw[spec.nameField] ?? raw.aptNm ?? raw.offiNm ?? raw.mhouseNm ?? null,
    amountWon: raw.dealAmount ? toWon(raw.dealAmount) : null,
    depositWon: raw.deposit ? toWon(raw.deposit) : null,
    monthlyRentWon: raw.monthlyRent ? toWon(raw.monthlyRent) : null,
    dealDate: y && m && d ? `${y}-${pad2(m)}-${pad2(d)}` : null,
    excluUseAr: raw.excluUseAr ? Number(raw.excluUseAr) : null,
    totalFloorAr: raw.totalFloorAr ? Number(raw.totalFloorAr) : null,
    plottageAr: raw.plottageAr ? Number(raw.plottageAr) : null,
    floor: raw.floor ? Number(raw.floor) : null,
    buildYear: raw.buildYear ? Number(raw.buildYear) : null,
    umdNm: raw.umdNm ?? null,
    jibun: raw.jibun ?? null,
    dealingGbn: raw.dealingGbn ?? null,
    // 거래해제 건. 시세 산정에서 반드시 제외한다.
    cancelled: raw.cdealType === '해제',
    cancelDate: raw.cdealDay || null,
  };
}

/** 한 달치 조회. @returns {{items: object[]}|{error: string}} */
export async function fetchMonth({
  lawdCd,
  dealYmd,
  type,
  key,
  fetchImpl = fetch,
  numOfRows = 1000,
}) {
  const spec = SERVICES[type];
  if (!spec) return { error: `알 수 없는 물건 유형: ${type}` };
  if (!lawdCd || !dealYmd || !key) return { error: 'lawdCd / dealYmd / key 중 누락' };

  const u = new URL(`${BASE}/${spec.id}/get${spec.id}`);
  u.searchParams.set('serviceKey', key);
  u.searchParams.set('LAWD_CD', lawdCd);
  u.searchParams.set('DEAL_YMD', dealYmd);
  u.searchParams.set('numOfRows', String(numOfRows));
  u.searchParams.set('pageNo', '1');

  let text;
  try {
    text = await (await fetchImpl(u)).text();
  } catch (e) {
    return { error: `${spec.label} 조회 요청 실패: ${e.message}` };
  }

  const err = text.match(/<errMsg>(.*?)<\/errMsg>/)?.[1];
  if (err) {
    if (err === 'SERVICE_KEY_IS_NOT_REGISTERED_ERROR') {
      return {
        error: `${spec.label}(${spec.id}) 미승인 — data.go.kr에서 ${BASE}/${spec.id} 활용신청 필요`,
      };
    }
    return { error: `${spec.label} 조회 오류: ${err}` };
  }

  return { items: parseItems(text).map((r) => normalizeTrade(r, type)) };
}

/** 최근 n개월치 YYYYMM 목록. */
export function recentYmds(months, from = new Date()) {
  const out = [];
  for (let i = 0; i < months; i++) {
    const d = new Date(from.getFullYear(), from.getMonth() - i, 1);
    out.push(`${d.getFullYear()}${pad2(d.getMonth() + 1)}`);
  }
  return out;
}

/** 최근 N개월 실거래 수집. 일부 달이 실패해도 나머지는 살리고 실패를 기록한다. */
export async function fetchRecentTrades({ lawdCd, type, key, months = 6, fetchImpl = fetch }) {
  const items = [];
  const failures = [];
  for (const dealYmd of recentYmds(months)) {
    const r = await fetchMonth({ lawdCd, dealYmd, type, key, fetchImpl });
    if (r.error) failures.push(`${dealYmd}: ${r.error}`);
    else items.push(...r.items);
  }
  return { items, failures };
}

function median(nums) {
  const s = [...nums].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

/**
 * 대상 물건의 시세 추정.
 *
 * 방법: 전용면적 ±tolerance 이내 + 해제되지 않은 거래만 골라
 * ㎡당 단가의 중앙값을 구하고 대상 면적을 곱한다.
 *
 * 층 보정은 하지 않는다. 보정계수를 지어낼 근거가 없기 때문이다.
 * 대신 비교 거래들의 층 분포를 그대로 돌려주어 사람이 판단하게 한다.
 * (CLAUDE.md 규칙 #1 — 추정 금지)
 */
export function estimateMarketPrice(
  items,
  { excluUseAr, name = null, dong = null, tolerance = 0.1 } = {}
) {
  if (!Number.isFinite(excluUseAr)) {
    return { estimate: null, comparables: [], unknown_reason: '대상 물건 전용면적 미확정' };
  }

  const live = items.filter((i) => !i.cancelled && Number.isFinite(i.amountWon));
  const cancelledCount = items.length - live.length;

  let pool = live.filter(
    (i) =>
      Number.isFinite(i.excluUseAr) &&
      Math.abs(i.excluUseAr - excluUseAr) / excluUseAr <= tolerance
  );

  // 국토부 API는 **시군구 단위**다. 강남구 하나에 대치동과 세곡동이 같이 들어온다.
  // 실측: 단가가 1,172~4,447만원/㎡로 3.8배 벌어졌고 그대로 중앙값을 냈다.
  // 법정동을 알면 먼저 좁힌다. 3건 미만이면 표본이 없느니만 못하니 되돌린다.
  let narrowedToDong = false;
  if (dong) {
    const sameDong = pool.filter((i) => i.umdNm && i.umdNm.trim() === dong.trim());
    if (sameDong.length >= 3) {
      pool = sameDong;
      narrowedToDong = true;
    }
  }

  // 같은 단지 거래가 3건 이상이면 그것만으로 좁힌다. 아니면 그 위 범위를 쓴다.
  let narrowedToName = false;
  if (name) {
    const same = pool.filter((i) => i.name && i.name.includes(name));
    if (same.length >= 3) {
      pool = same;
      narrowedToName = true;
    }
  }

  if (pool.length === 0) {
    return {
      estimate: null,
      comparables: [],
      unknown_reason:
        `전용 ${excluUseAr}㎡ ±${tolerance * 100}% 조건에 맞는 실거래가 없음 ` +
        `(수집 ${items.length}건, 해제 제외 후 ${live.length}건)`,
    };
  }

  const units = pool.map((i) => i.amountWon / i.excluUseAr).sort((a, b) => a - b);
  const unit = median(units);
  const q = (p) => units[Math.min(units.length - 1, Math.floor(units.length * p))];
  const p25 = q(0.25);
  const p75 = q(0.75);
  const dates = pool.map((i) => i.dealDate).filter(Boolean).sort();

  // 같은 면적대라도 단지가 섞이면 단가가 몇 배씩 벌어진다.
  // 중앙값은 버티지만 사람이 그 사실을 알아야 하므로 분산을 그대로 보고한다.
  const dispersion = p25 > 0 ? p75 / p25 : null;
  // 사분위 비율만 보면 한쪽 꼬리가 길어도 1.5를 못 넘는다. 실측에서 3.8배 섞인 표본이
  // 1.49로 조용히 통과했다. 최고/최저 단가 비율을 같이 본다.
  const unitMin = units[0];
  const unitMax = units.at(-1);
  const spread = unitMin > 0 ? unitMax / unitMin : null;

  const cautions = [];
  if (dispersion !== null && dispersion > 1.3) {
    cautions.push(`사분위 단가 비율 ${dispersion.toFixed(2)}배`);
  }
  if (spread !== null && spread > 2) {
    cautions.push(`최고/최저 단가 ${spread.toFixed(1)}배`);
  }
  if (!narrowedToName) {
    const scope = narrowedToDong ? `${dong} 전체 표본` : '시군구 전체 표본';
    // 이름을 줬는데 못 좁힌 것과 아예 안 준 것은 다르다. 같은 문구를 쓰면 거짓말이 된다.
    cautions.push(name ? `'${name}' 거래 3건 미만 — ${scope}으로 되돌림` : `단지 미지정 — ${scope}`);
  }
  // 이미 단지명을 준 사람에게 "단지명을 지정하라"고 하면 조언이 아니라 소음이다.
  const advice = narrowedToName || name ? '표본을 직접 확인할 것' : '단지명(--name)으로 좁힐 것';
  const caution =
    cautions.length > 0 ? `${cautions.join(' / ')} — 단지가 섞여 있을 수 있다. ${advice}` : null;

  const floorDistribution = {};
  for (const i of pool) {
    const k = i.floor == null ? '미상' : String(i.floor);
    floorDistribution[k] = (floorDistribution[k] ?? 0) + 1;
  }

  return {
    estimate: Math.round(unit * excluUseAr),
    unitPricePerSqm: Math.round(unit),
    sampleSize: pool.length,
    cancelledExcluded: cancelledCount,
    priceRange: {
      min: Math.min(...pool.map((i) => i.amountWon)),
      max: Math.max(...pool.map((i) => i.amountWon)),
    },
    unitPriceQuartiles: { p25: Math.round(p25), p75: Math.round(p75) },
    dispersion,
    spread: spread === null ? null : Math.round(spread * 100) / 100,
    narrowedTo: narrowedToName ? 'name' : narrowedToDong ? 'dong' : 'sigungu',
    caution,
    dateRange: { from: dates[0] ?? null, to: dates.at(-1) ?? null },
    floorDistribution,
    comparables: pool
      .slice()
      .sort((a, b) => (b.dealDate ?? '').localeCompare(a.dealDate ?? ''))
      .slice(0, 20),
    unknown_reason: null,
  };
}
