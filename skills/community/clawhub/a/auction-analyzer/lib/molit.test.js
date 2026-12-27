import test from 'node:test';
import assert from 'node:assert/strict';

import {
  SERVICES,
  lawdCdFromGeocode,
  parseItems,
  normalizeTrade,
  recentYmds,
  fetchMonth,
  estimateMarketPrice,
} from './molit.js';

/**
 * 이 테스트는 네트워크를 타지 않는다. fetchImpl을 주입해서 대체한다.
 * 픽스처는 실제 국토부 응답의 *형태*만 따르고 값은 합성이다.
 */

const xmlItem = (fields) =>
  `<item>${Object.entries(fields)
    .map(([k, v]) => `<${k}>${v}</${k}>`)
    .join('')}</item>`;

const okResponse = (items) =>
  `<?xml version="1.0" encoding="UTF-8"?><response><header><resultCode>000</resultCode>` +
  `<resultMsg>OK</resultMsg></header><body><items>${items.join('')}</items></body></response>`;

const errResponse = (msg) =>
  `<OpenAPI_ServiceResponse><cmmMsgHeader><errMsg>${msg}</errMsg>` +
  `<returnReasonCode>30</returnReasonCode></cmmMsgHeader></OpenAPI_ServiceResponse>`;

const fakeFetch = (body) => async () => ({ text: async () => body });

/* ───────────── LAWD_CD 추출 ───────────── */

test('VWorld level4AC 앞 5자리가 LAWD_CD다', () => {
  assert.equal(lawdCdFromGeocode({ level4AC: '1168064000' }), '11680'); // 강남구
  assert.equal(lawdCdFromGeocode({ level4AC: '2635052000' }), '26350'); // 해운대구
  assert.equal(lawdCdFromGeocode({ level4AC: '4113565500' }), '41135'); // 분당구
});

test('코드가 없거나 짧으면 null (지어내지 않는다)', () => {
  assert.equal(lawdCdFromGeocode({}), null);
  assert.equal(lawdCdFromGeocode({ level4AC: '116' }), null);
  assert.equal(lawdCdFromGeocode(null), null);
});

/* ───────────── XML 파싱 ───────────── */

test('item 블록에서 필드를 뽑는다. 빈 값도 키는 남긴다', () => {
  const items = parseItems(
    okResponse([xmlItem({ aptNm: '샘플아파트', dealAmount: '19,700', cdealType: '' })])
  );
  assert.equal(items.length, 1);
  assert.equal(items[0].aptNm, '샘플아파트');
  assert.equal(items[0].cdealType, '');
});

/* ───────────── 정규화 — 함정 구간 ───────────── */

test('dealAmount는 만원 단위 + 콤마다. 원으로 환산한다', () => {
  const r = normalizeTrade({ dealAmount: '19,700', aptNm: 'x' }, 'apartment');
  assert.equal(r.amountWon, 197_000_000); // 1억 9,700만원
});

test('dealAmount가 없으면 0이 아니라 null', () => {
  const r = normalizeTrade({ aptNm: 'x' }, 'apartment');
  assert.equal(r.amountWon, null);
});

test('연/월/일을 YYYY-MM-DD로 조립하고 한 자리 월일을 0으로 채운다', () => {
  const r = normalizeTrade(
    { dealYear: '2026', dealMonth: '6', dealDay: '3', aptNm: 'x' },
    'apartment'
  );
  assert.equal(r.dealDate, '2026-06-03');
});

test('날짜가 불완전하면 dealDate는 null', () => {
  assert.equal(normalizeTrade({ dealYear: '2026', aptNm: 'x' }, 'apartment').dealDate, null);
});

test('cdealType=해제면 cancelled 플래그가 선다', () => {
  const live = normalizeTrade({ cdealType: '', aptNm: 'x' }, 'apartment');
  const dead = normalizeTrade({ cdealType: '해제', cdealDay: '26.07.01', aptNm: 'x' }, 'apartment');
  assert.equal(live.cancelled, false);
  assert.equal(dead.cancelled, true);
  assert.equal(dead.cancelDate, '26.07.01');
});

test('물건 유형마다 이름 필드가 다르다', () => {
  assert.equal(normalizeTrade({ aptNm: '까치마을' }, 'apartment').name, '까치마을');
  assert.equal(normalizeTrade({ mhouseNm: '샘플빌라' }, 'villa').name, '샘플빌라');
  assert.equal(normalizeTrade({ offiNm: '샘플오피스텔' }, 'officetel').name, '샘플오피스텔');
});

test('단독/다가구는 floor·excluUseAr이 없고 대지·연면적이 온다', () => {
  const r = normalizeTrade(
    { houseType: '단독', plottageAr: '201.1', totalFloorAr: '240.24', jibun: '6**' },
    'house'
  );
  assert.equal(r.floor, null);
  assert.equal(r.excluUseAr, null);
  assert.equal(r.plottageAr, 201.1);
  assert.equal(r.totalFloorAr, 240.24);
  assert.equal(r.jibun, '6**'); // 마스킹된 지번을 그대로 보존
});

/* ───────────── 조회 ───────────── */

test('미승인 서비스는 활용신청 URL을 포함한 안내로 바꿔준다', async () => {
  const r = await fetchMonth({
    lawdCd: '11680',
    dealYmd: '202606',
    type: 'villa',
    key: 'k',
    fetchImpl: fakeFetch(errResponse('SERVICE_KEY_IS_NOT_REGISTERED_ERROR')),
  });
  assert.match(r.error, /미승인/);
  assert.match(r.error, /RTMSDataSvcRHTrade/);
});

test('경로에 get 접두사가 붙는다 (빠지면 NO_OPENAPI_SERVICE_ERROR)', async () => {
  let called;
  await fetchMonth({
    lawdCd: '11680',
    dealYmd: '202606',
    type: 'apartment',
    key: 'k',
    fetchImpl: async (u) => {
      called = u.toString();
      return { text: async () => okResponse([]) };
    },
  });
  assert.ok(called.includes('/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev'));
});

test('필수 파라미터가 없으면 요청하지 않고 error', async () => {
  const r = await fetchMonth({ type: 'apartment', key: 'k' });
  assert.match(r.error, /누락/);
});

test('recentYmds는 연도 경계를 넘어간다', () => {
  const ymds = recentYmds(3, new Date(2026, 0, 15)); // 2026-01 기준
  assert.deepEqual(ymds, ['202601', '202512', '202511']);
});

/* ───────────── 시세 추정 ───────────── */

const trade = (o) => ({
  name: o.name ?? '샘플아파트',
  amountWon: o.amountWon,
  excluUseAr: o.excluUseAr ?? 84,
  floor: o.floor ?? 5,
  dealDate: o.dealDate ?? '2026-06-01',
  cancelled: o.cancelled ?? false,
});

test('해제된 거래는 시세 표본에서 제외한다', () => {
  const items = [
    trade({ amountWon: 1_000_000_000 }),
    trade({ amountWon: 1_000_000_000 }),
    trade({ amountWon: 1_000_000_000 }),
    trade({ amountWon: 9_000_000_000, cancelled: true }), // 해제 — 무시돼야 함
  ];
  const e = estimateMarketPrice(items, { excluUseAr: 84 });
  assert.equal(e.sampleSize, 3);
  assert.equal(e.cancelledExcluded, 1);
  assert.equal(e.estimate, 1_000_000_000);
});

test('면적이 tolerance 밖이면 표본에서 뺀다', () => {
  const items = [
    trade({ amountWon: 1_000_000_000, excluUseAr: 84 }),
    trade({ amountWon: 500_000_000, excluUseAr: 40 }), // ±10% 밖
  ];
  const e = estimateMarketPrice(items, { excluUseAr: 84 });
  assert.equal(e.sampleSize, 1);
});

test('표본이 없으면 추정치를 지어내지 않고 이유를 남긴다', () => {
  const e = estimateMarketPrice([trade({ amountWon: 1e9, excluUseAr: 30 })], { excluUseAr: 84 });
  assert.equal(e.estimate, null);
  assert.match(e.unknown_reason, /조건에 맞는 실거래가 없음/);
});

test('전용면적을 모르면 계산 자체를 거부한다', () => {
  const e = estimateMarketPrice([], {});
  assert.equal(e.estimate, null);
  assert.match(e.unknown_reason, /전용면적 미확정/);
});

test('중앙값을 쓰므로 극단값 하나에 흔들리지 않는다', () => {
  const items = [
    trade({ amountWon: 1_000_000_000 }),
    trade({ amountWon: 1_020_000_000 }),
    trade({ amountWon: 1_040_000_000 }),
    trade({ amountWon: 9_000_000_000 }), // 일괄거래 같은 이상치
  ];
  const e = estimateMarketPrice(items, { excluUseAr: 84 });
  assert.ok(e.estimate < 1_100_000_000, `중앙값이 이상치에 끌려감: ${e.estimate}`);
});

test('단가 분산이 크면 경고를 붙인다 (단지가 섞인 상태)', () => {
  const items = [
    trade({ amountWon: 500_000_000 }),
    trade({ amountWon: 600_000_000 }),
    trade({ amountWon: 1_500_000_000 }),
    trade({ amountWon: 1_800_000_000 }),
  ];
  const e = estimateMarketPrice(items, { excluUseAr: 84 });
  assert.ok(e.dispersion > 1.5);
  assert.match(e.caution, /단지가 섞여/);
});

test('단지명을 주면 3건 이상일 때 그 단지로 좁히고 경고가 사라진다', () => {
  const items = [
    trade({ name: '까치마을', amountWon: 1_000_000_000 }),
    trade({ name: '까치마을', amountWon: 1_010_000_000 }),
    trade({ name: '까치마을', amountWon: 1_020_000_000 }),
    trade({ name: '다른단지', amountWon: 3_000_000_000 }),
    trade({ name: '다른단지', amountWon: 3_100_000_000 }),
  ];
  const wide = estimateMarketPrice(items, { excluUseAr: 84 });
  const narrow = estimateMarketPrice(items, { excluUseAr: 84, name: '까치마을' });
  assert.equal(narrow.sampleSize, 3);
  assert.ok(narrow.estimate < wide.estimate);
  assert.equal(narrow.caution, null);
});

test('같은 단지 거래가 3건 미만이면 좁히지 않는다 (표본 부족)', () => {
  const items = [
    trade({ name: '까치마을', amountWon: 1_000_000_000 }),
    trade({ name: '다른단지', amountWon: 1_100_000_000 }),
    trade({ name: '다른단지', amountWon: 1_200_000_000 }),
  ];
  const e = estimateMarketPrice(items, { excluUseAr: 84, name: '까치마을' });
  assert.equal(e.sampleSize, 3); // 좁히지 않고 전체 유지
});

test('SERVICES 5종이 모두 정의돼 있다', () => {
  assert.deepEqual(Object.keys(SERVICES).sort(), [
    'apartment',
    'apartmentRent',
    'house',
    'officetel',
    'villa',
  ]);
});

/* ───── 시세 표본 좁히기 (2026-09-09 실측 회귀) ─────
 * 국토부 API는 시군구 단위다. 강남구 하나에 대치동과 세곡동이 같이 들어와
 * 단가가 3.8배 벌어진 표본이 사분위 비율 1.49로 조용히 통과했다. */

const sample = (o) => ({
  name: '가상단지',
  amountWon: 1_000_000_000,
  excluUseAr: 84,
  umdNm: '역삼동',
  dealDate: '2026-09-01',
  cancelled: false,
  floor: 5,
  ...o,
});

test('시세: 법정동을 주면 그 동 거래로 좁힌다', () => {
  const items = [
    ...Array.from({ length: 3 }, () => sample({ umdNm: '역삼동', amountWon: 3_000_000_000 })),
    ...Array.from({ length: 5 }, () => sample({ umdNm: '세곡동', amountWon: 1_000_000_000 })),
  ];
  const r = estimateMarketPrice(items, { excluUseAr: 84, dong: '역삼동' });
  assert.equal(r.narrowedTo, 'dong');
  assert.equal(r.sampleSize, 3);
  assert.equal(r.estimate, 3_000_000_000);
});

test('시세: 해당 동 거래가 3건 미만이면 되돌린다 (표본 없느니만 못하다)', () => {
  const items = [
    sample({ umdNm: '역삼동' }),
    ...Array.from({ length: 5 }, () => sample({ umdNm: '세곡동' })),
  ];
  const r = estimateMarketPrice(items, { excluUseAr: 84, dong: '역삼동' });
  assert.equal(r.narrowedTo, 'sigungu');
  assert.equal(r.sampleSize, 6);
});

test('시세: 단가가 크게 벌어지면 경고한다 (사분위만으로는 못 잡는다)', () => {
  const items = [
    ...Array.from({ length: 4 }, () => sample({ amountWon: 3_800_000_000 })),
    ...Array.from({ length: 4 }, () => sample({ amountWon: 1_000_000_000 })),
  ];
  const r = estimateMarketPrice(items, { excluUseAr: 84 });
  assert.ok(r.spread >= 3.5, `spread ${r.spread}`);
  assert.match(r.caution, /최고\/최저 단가/);
});

test('시세: 단지명을 줬는데 못 좁혔으면 "미지정"이라고 하지 않는다', () => {
  const items = Array.from({ length: 5 }, () => sample({ name: '다른단지' }));
  const r = estimateMarketPrice(items, { excluUseAr: 84, name: '찾는단지' });
  assert.match(r.caution, /'찾는단지' 거래 3건 미만/);
  assert.doesNotMatch(r.caution, /단지 미지정/);
  assert.doesNotMatch(r.caution, /단지명\(--name\)으로 좁힐 것/);
});

test('시세: 단지까지 좁히면 경고가 사라진다', () => {
  const items = Array.from({ length: 4 }, () => sample({ name: '찾는단지' }));
  const r = estimateMarketPrice(items, { excluUseAr: 84, name: '찾는단지' });
  assert.equal(r.narrowedTo, 'name');
  assert.equal(r.caution, null);
});
