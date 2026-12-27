/**
 * 입지 분석 — VWorld 지오코딩 + 주변 시설 검색.
 *
 * 이 모듈은 전부 결정론적이다. LLM이 판단할 것이 없다:
 * 주소 → 좌표 → bbox 검색 → 거리 계산.
 * 그래서 서브에이전트가 아니라 스크립트로 둔다.
 *
 * 실측으로 확인한 VWorld API 동작 (2026-08-31):
 *  - /req/address getCoord: 정상. 도로명/지번을 type 파라미터로 지정.
 *  - /req/search: `point`+`radius`는 **무시된다**. 반드시 `bbox`를 써야 한다.
 *    (point/radius로 요청하면 전국 결과가 그대로 돌아온다 — 제주까지 섞여 나옴)
 *  - bbox는 사각형이므로, 받은 뒤 실제 직선거리로 한 번 더 걸러야 한다.
 *  - 같은 시설이 좌표만 미세하게 다른 중복 레코드로 여러 건 온다. 반드시 dedup.
 *  - '지하철' 검색은 버스정류장을 잡는다. '지하철역' + 카테고리 필터가 필요하다.
 */

const GEOCODE_URL = 'https://api.vworld.kr/req/address';
const SEARCH_URL = 'https://api.vworld.kr/req/search';

/** 시설 분류별 검색 조건. category는 실측으로 확인한 VWorld 분류 문자열. */
export const FACILITY_QUERIES = {
  schools: {
    label: '학교',
    queries: ['초등학교', '중학교', '고등학교'],
    // 예: '중앙행정기관 > 교육부 > 초등학교'
    categoryMatch: (c) => c.includes('교육부'),
  },
  hospitals: {
    label: '병원',
    queries: ['병원'],
    categoryMatch: (c) => c.includes('병원') || c.includes('의료'),
  },
  subways: {
    label: '지하철',
    queries: ['지하철역'],
    // '도로시설 > 지하철역입구'는 제외. 역 자체만 센다.
    categoryMatch: (c) => c.endsWith('지하철역'),
  },
};

/** 두 좌표 사이 직선거리(m). 하버사인. */
export function distanceM(x1, y1, x2, y2) {
  const R = 6_371_000;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(y2 - y1);
  const dLon = toRad(x2 - x1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(y1)) * Math.cos(toRad(y2)) * Math.sin(dLon / 2) ** 2;
  return Math.round(2 * R * Math.asin(Math.sqrt(a)));
}

/** 중심좌표 + 반경(m)을 감싸는 bbox. 위경도 1도당 거리로 환산. */
export function radiusToBbox(x, y, radiusM) {
  const dLat = radiusM / 111_320;
  const dLon = radiusM / (111_320 * Math.cos((y * Math.PI) / 180));
  return [x - dLon, y - dLat, x + dLon, y + dLat].map((n) => n.toFixed(7)).join(',');
}

function buildUrl(base, params) {
  const u = new URL(base);
  for (const [k, v] of Object.entries(params)) u.searchParams.set(k, String(v));
  return u;
}

/**
 * 주소 → 좌표.
 * 도로명으로 먼저 시도하고, 실패하면 지번으로 재시도한다.
 * 못 찾으면 좌표를 지어내지 않고 error를 돌려준다.
 */
export async function geocode(address, key, { fetchImpl = fetch } = {}) {
  if (!address || !key) return { error: '주소 또는 VWorld 키 누락' };

  for (const type of ['road', 'parcel']) {
    const u = buildUrl(GEOCODE_URL, {
      service: 'address',
      request: 'getCoord',
      version: '2.0',
      crs: 'epsg:4326',
      format: 'json',
      type,
      address,
      key,
    });
    let body;
    try {
      body = await (await fetchImpl(u)).json();
    } catch (e) {
      return { error: `VWorld 지오코딩 요청 실패: ${e.message}` };
    }
    const res = body?.response;
    if (res?.status === 'OK' && res.result?.point) {
      return {
        x: Number(res.result.point.x),
        y: Number(res.result.point.y),
        refined: res.refined?.text ?? address,
        // structure에 법정동코드(level4AC)가 들어 있다. 버리면 국토부 실거래가를 못 부른다.
        structure: res.refined?.structure ?? null,
        matchedType: type,
      };
    }
  }
  return { error: `주소를 좌표로 변환 실패 (도로명·지번 모두 실패): ${address}` };
}

/** 중복 레코드 제거. 같은 이름 + 반경 30m 이내면 같은 시설로 본다. */
function dedupe(items) {
  const out = [];
  for (const it of items) {
    const dup = out.find((o) => o.title === it.title && distanceM(o.x, o.y, it.x, it.y) < 30);
    if (!dup) out.push(it);
  }
  return out;
}

/**
 * 좌표 주변 시설 검색.
 * bbox로 1차 필터 → 실제 직선거리로 2차 필터 → dedup → 거리순 정렬.
 */
export async function findNearby(x, y, radiusM, kind, key, { fetchImpl = fetch, size = 100 } = {}) {
  const spec = FACILITY_QUERIES[kind];
  if (!spec) throw new Error(`알 수 없는 시설 분류: ${kind}`);

  const bbox = radiusToBbox(x, y, radiusM);
  const collected = [];

  for (const query of spec.queries) {
    const u = buildUrl(SEARCH_URL, {
      service: 'search',
      request: 'search',
      version: '2.0',
      crs: 'EPSG:4326',
      format: 'json',
      type: 'place',
      size,
      query,
      bbox,
      key,
    });
    let body;
    try {
      body = await (await fetchImpl(u)).json();
    } catch (e) {
      return { error: `${spec.label} 검색 실패: ${e.message}` };
    }
    const res = body?.response;
    // 결과 0건이면 status가 NOT_FOUND로 온다. 오류가 아니다.
    if (res?.status === 'NOT_FOUND') continue;
    if (res?.status !== 'OK') {
      return { error: `${spec.label} 검색 응답 이상: status=${res?.status}` };
    }
    for (const it of res.result?.items ?? []) {
      const category = it.category ?? '';
      if (!spec.categoryMatch(category)) continue;
      const ix = Number(it.point.x);
      const iy = Number(it.point.y);
      const d = distanceM(x, y, ix, iy);
      if (d > radiusM) continue; // bbox는 사각형이라 모서리가 반경을 넘는다
      collected.push({
        title: it.title,
        x: ix,
        y: iy,
        category,
        address: it.address?.road || it.address?.parcel || null,
        distanceM: d,
      });
    }
  }

  return dedupe(collected).sort((a, b) => a.distanceM - b.distanceM);
}

/**
 * 물건 주소 하나에 대한 입지 분석 전체.
 * 실패하면 지어내지 않고 unknown_reason을 채운다 (CLAUDE.md 규칙 #1).
 */
export async function analyzeLocation(address, key, opts = {}) {
  const { radiusM = 1000, fetchImpl = fetch, kinds = Object.keys(FACILITY_QUERIES) } = opts;

  const geo = await geocode(address, key, { fetchImpl });
  if (geo.error) {
    return {
      address,
      coord: null,
      refined: null,
      structure: null,
      schools: [],
      hospitals: [],
      subways: [],
      radiusM,
      unknown_reason: geo.error,
    };
  }

  const out = {
    address,
    coord: { x: geo.x, y: geo.y },
    refined: geo.refined,
    structure: geo.structure,
    schools: [],
    hospitals: [],
    subways: [],
    radiusM,
    unknown_reason: null,
  };

  const failures = [];
  for (const kind of kinds) {
    const r = await findNearby(geo.x, geo.y, radiusM, kind, key, { fetchImpl });
    if (r.error) failures.push(r.error);
    else out[kind] = r;
  }
  if (failures.length > 0) out.unknown_reason = failures.join(' / ');

  return out;
}
