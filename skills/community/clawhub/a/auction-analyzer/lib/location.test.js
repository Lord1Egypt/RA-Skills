import test from 'node:test';
import assert from 'node:assert/strict';

import {
  FACILITY_QUERIES,
  distanceM,
  radiusToBbox,
  geocode,
  findNearby,
  analyzeLocation,
} from './location.js';

/** 네트워크를 타지 않는다. fetchImpl을 주입한다. */

const GANGNAM = { x: 127.03651, y: 37.50003 };

const geoOk = (x, y, text = '서울특별시 강남구 테헤란로 152 (역삼동)') => ({
  response: { status: 'OK', result: { point: { x: String(x), y: String(y) } }, refined: { text } },
});
const geoFail = { response: { status: 'NOT_FOUND' } };

const searchOk = (items) => ({ response: { status: 'OK', result: { items } } });
const searchNotFound = { response: { status: 'NOT_FOUND' } };

const place = (title, x, y, category) => ({
  title,
  point: { x: String(x), y: String(y) },
  category,
});

/** 응답 큐를 순서대로 돌려주는 가짜 fetch */
const queueFetch = (responses) => {
  let i = 0;
  return async () => {
    const body = responses[Math.min(i++, responses.length - 1)];
    return { json: async () => body, text: async () => JSON.stringify(body) };
  };
};

/* ───────────── 거리 계산 ───────────── */

test('같은 지점은 0m', () => {
  assert.equal(distanceM(GANGNAM.x, GANGNAM.y, GANGNAM.x, GANGNAM.y), 0);
});

test('위도 0.01도는 약 1.1km', () => {
  const d = distanceM(127, 37.5, 127, 37.51);
  assert.ok(d > 1050 && d < 1150, `실제: ${d}m`);
});

test('거리는 정수 미터로 반올림된다', () => {
  assert.equal(Number.isInteger(distanceM(127, 37.5, 127.001, 37.501)), true);
});

/* ───────────── bbox 환산 ───────────── */

test('bbox는 minx,miny,maxx,maxy 순서 4개 값', () => {
  const parts = radiusToBbox(GANGNAM.x, GANGNAM.y, 1000).split(',').map(Number);
  assert.equal(parts.length, 4);
  assert.ok(parts[0] < GANGNAM.x && parts[2] > GANGNAM.x);
  assert.ok(parts[1] < GANGNAM.y && parts[3] > GANGNAM.y);
});

test('bbox 변의 중점까지 거리가 요청 반경과 맞는다', () => {
  const [minx, miny] = radiusToBbox(GANGNAM.x, GANGNAM.y, 1000).split(',').map(Number);
  const westEdge = distanceM(GANGNAM.x, GANGNAM.y, minx, GANGNAM.y);
  const southEdge = distanceM(GANGNAM.x, GANGNAM.y, GANGNAM.x, miny);
  assert.ok(Math.abs(westEdge - 1000) < 20, `서쪽 변: ${westEdge}m`);
  assert.ok(Math.abs(southEdge - 1000) < 20, `남쪽 변: ${southEdge}m`);
});

/* ───────────── 지오코딩 ───────────── */

test('도로명으로 성공하면 좌표를 숫자로 돌려준다', async () => {
  const r = await geocode('서울특별시 강남구 테헤란로 152', 'k', {
    fetchImpl: queueFetch([geoOk(GANGNAM.x, GANGNAM.y)]),
  });
  assert.equal(typeof r.x, 'number');
  assert.equal(r.x, GANGNAM.x);
  assert.equal(r.matchedType, 'road');
});

test('도로명이 실패하면 지번으로 재시도한다', async () => {
  const r = await geocode('서울특별시 강남구 역삼동 823-3', 'k', {
    fetchImpl: queueFetch([geoFail, geoOk(GANGNAM.x, GANGNAM.y)]),
  });
  assert.equal(r.matchedType, 'parcel');
});

test('둘 다 실패하면 좌표를 지어내지 않고 error', async () => {
  const r = await geocode('없는주소', 'k', { fetchImpl: queueFetch([geoFail, geoFail]) });
  assert.equal(r.x, undefined);
  assert.match(r.error, /좌표로 변환 실패/);
});

test('주소나 키가 없으면 요청도 하지 않는다', async () => {
  let called = false;
  const r = await geocode('', 'k', {
    fetchImpl: async () => {
      called = true;
      return { json: async () => geoFail };
    },
  });
  assert.equal(called, false);
  assert.match(r.error, /누락/);
});

/* ───────────── 주변 시설 검색 ───────────── */

test('카테고리가 안 맞는 결과는 버린다', async () => {
  const fetchImpl = queueFetch([
    searchOk([
      place('샘플초등학교', 127.0366, 37.5001, '중앙행정기관 > 교육부 > 초등학교'),
      place('샘플부동산', 127.0366, 37.5001, '생활편의 > 부동산'),
    ]),
  ]);
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'schools', 'k', { fetchImpl });
  assert.equal(r.length, 1);
  assert.equal(r[0].title, '샘플초등학교');
});

test('지하철역입구는 제외하고 지하철역만 센다', async () => {
  const fetchImpl = queueFetch([
    searchOk([
      place('샘플역', 127.0366, 37.5001, '철도시설 > 철도/지하철 > 지하철역'),
      place('샘플역 3번출구', 127.0367, 37.5002, '도로시설 > 지하철역입구'),
    ]),
  ]);
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'subways', 'k', { fetchImpl });
  assert.equal(r.length, 1);
  assert.equal(r[0].title, '샘플역');
});

test('bbox 모서리에 걸린 결과는 실제 거리로 걸러낸다', async () => {
  // bbox 우상단 모서리는 반경 1000m를 넘는다 (약 1414m)
  const [, , maxx, maxy] = radiusToBbox(GANGNAM.x, GANGNAM.y, 1000).split(',').map(Number);
  const fetchImpl = queueFetch([
    searchOk([
      place('가까운병원', 127.0366, 37.5001, '의료 > 병원'),
      place('모서리병원', maxx, maxy, '의료 > 병원'),
    ]),
  ]);
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'hospitals', 'k', { fetchImpl });
  assert.equal(r.length, 1);
  assert.equal(r[0].title, '가까운병원');
});

test('같은 이름 + 30m 이내면 중복으로 보고 하나만 남긴다', async () => {
  const fetchImpl = queueFetch([
    searchOk([
      place('선정릉역', 127.0366, 37.5001, '철도시설 > 철도/지하철 > 지하철역'),
      place('선정릉역', 127.03661, 37.50011, '철도시설 > 철도/지하철 > 지하철역'),
    ]),
  ]);
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'subways', 'k', { fetchImpl });
  assert.equal(r.length, 1);
});

test('이름이 같아도 30m를 넘으면 다른 시설로 본다', async () => {
  const fetchImpl = queueFetch([
    searchOk([
      place('OO병원', 127.0366, 37.5001, '의료 > 병원'),
      place('OO병원', 127.0386, 37.5021, '의료 > 병원'),
    ]),
  ]);
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'hospitals', 'k', { fetchImpl });
  assert.equal(r.length, 2);
});

test('가까운 순으로 정렬된다', async () => {
  const fetchImpl = queueFetch([
    searchOk([
      place('먼학교', 127.042, 37.5001, '중앙행정기관 > 교육부 > 초등학교'),
      place('가까운학교', 127.0366, 37.5001, '중앙행정기관 > 교육부 > 초등학교'),
    ]),
  ]);
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'schools', 'k', { fetchImpl });
  assert.deepEqual(
    r.map((i) => i.title),
    ['가까운학교', '먼학교']
  );
  assert.ok(r[0].distanceM < r[1].distanceM);
});

test('결과 0건(NOT_FOUND)은 오류가 아니라 빈 배열', async () => {
  const r = await findNearby(GANGNAM.x, GANGNAM.y, 1000, 'hospitals', 'k', {
    fetchImpl: queueFetch([searchNotFound]),
  });
  assert.deepEqual(r, []);
});

test('알 수 없는 시설 분류는 즉시 던진다', async () => {
  await assert.rejects(
    () => findNearby(GANGNAM.x, GANGNAM.y, 1000, '카페', 'k', { fetchImpl: queueFetch([]) }),
    /알 수 없는 시설 분류/
  );
});

/* ───────────── 전체 분석 ───────────── */

test('지오코딩이 실패하면 시설 검색을 하지 않고 이유를 남긴다', async () => {
  const r = await analyzeLocation('없는주소', 'k', {
    fetchImpl: queueFetch([geoFail, geoFail]),
  });
  assert.equal(r.coord, null);
  assert.deepEqual(r.schools, []);
  assert.match(r.unknown_reason, /좌표로 변환 실패/);
});

test('성공하면 좌표 + 3개 분류를 채우고 unknown_reason은 null', async () => {
  const school = searchOk([
    place('샘플초등학교', 127.0366, 37.5001, '중앙행정기관 > 교육부 > 초등학교'),
  ]);
  const fetchImpl = queueFetch([
    geoOk(GANGNAM.x, GANGNAM.y),
    school, // 초등학교
    school, // 중학교 쿼리 — 같은 결과가 와도 dedup으로 합쳐진다
    school, // 고등학교 쿼리
    searchOk([place('샘플병원', 127.0367, 37.5002, '의료 > 병원')]),
    searchOk([place('샘플역', 127.0368, 37.5003, '철도시설 > 철도/지하철 > 지하철역')]),
  ]);
  const r = await analyzeLocation('서울특별시 강남구 테헤란로 152', 'k', { fetchImpl });
  assert.deepEqual(r.coord, { x: GANGNAM.x, y: GANGNAM.y });
  assert.equal(r.unknown_reason, null);
  assert.equal(r.schools.length, 1);
  assert.equal(r.hospitals.length, 1);
  assert.equal(r.subways.length, 1);
  assert.equal(r.radiusM, 1000);
});

test('시설 분류 3종이 정의돼 있다', () => {
  assert.deepEqual(Object.keys(FACILITY_QUERIES).sort(), ['hospitals', 'schools', 'subways']);
});
