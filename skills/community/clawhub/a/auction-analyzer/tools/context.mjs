/**
 * 입지 + 시세 조회 CLI (결정론).
 *
 * 이 둘은 LLM에게 맡기지 않는다. 좌표와 실거래가는 API가 주는 사실이고,
 * 에이전트를 끼우면 숫자가 조용히 바뀔 수 있다.
 *
 * 사용:
 *   node tools/context.mjs "서울특별시 강남구 테헤란로 152" --area 84.97 [--name 단지명]
 *                          [--type apartment] [--months 6] [--radius 1000]
 *                          [--out output/2026타경12345.context.json]
 *
 * 키는 .dev.vars에서만 읽는다 (CLAUDE.md #6). 인자로 받지 않는다.
 */
import fs from 'node:fs';
import path from 'node:path';
import { analyzeLocation } from '../lib/location.js';
import {
  lawdCdFromGeocode,
  fetchRecentTrades,
  estimateMarketPrice,
  SERVICES,
} from '../lib/molit.js';

const args = process.argv.slice(2);
const NAMED = ['area', 'name', 'type', 'months', 'radius', 'out'];
const valueIdx = new Set();
for (const n of NAMED) {
  const i = args.indexOf(`--${n}`);
  if (i >= 0) valueIdx.add(i + 1);
}
const opt = (n) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : null;
};
const numOpt = (n, fallback) => {
  const raw = opt(n);
  if (raw === null || raw === undefined || raw === '') return fallback;
  const v = Number(raw);
  if (!Number.isFinite(v)) {
    console.error(`[인자 오류] --${n} 값이 숫자가 아니다: ${raw}`);
    process.exit(2);
  }
  return v;
};
const address = args.find((a, i) => !a.startsWith('--') && !valueIdx.has(i));

if (!address) {
  console.error('사용: node tools/context.mjs "<주소>" --area <전용면적㎡> [--name 단지명]');
  process.exit(2);
}

/** .dev.vars 파서. 의존성을 하나 더 받지 않으려고 직접 읽는다. */
function loadEnv(file = '.dev.vars') {
  const out = {};
  if (!fs.existsSync(file)) return out;
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const m = /^\s*([A-Z0-9_]+)\s*=\s*(.*)$/.exec(line);
    if (m) out[m[1]] = m[2].trim().replace(/^["']|["']$/g, '');
  }
  return out;
}

const env = loadEnv();
const missingKeys = ['VWORLD_KEY', 'MOLIT_KEY'].filter((k) => !env[k]);
if (missingKeys.length > 0) {
  console.error(`[키 없음] .dev.vars에 ${missingKeys.join(', ')} 필요`);
  process.exit(2);
}

const area = numOpt('area', null);
const type = opt('type') ?? 'apartment';
if (!SERVICES[type]) {
  console.error(`[인자 오류] --type은 ${Object.keys(SERVICES).join('|')} 중 하나`);
  process.exit(2);
}

const result = {
  address,
  queriedAt: new Date().toISOString().slice(0, 10),
  location: null,
  market: null,
};

/* ── 입지 ── */
const loc = await analyzeLocation(address, env.VWORLD_KEY, { radiusM: numOpt('radius', 1000) });
result.location = loc;

/* ── 시세 ── */
const noMarket = (reason) => ({ estimate: null, comparables: [], unknown_reason: reason });
if (!loc.coord) {
  result.market = noMarket(`지오코딩 실패 — ${loc.unknown_reason}`);
} else if (!Number.isFinite(area)) {
  result.market = noMarket('--area(전용면적) 미지정 — 비교 대상 선정 불가');
} else {
  const lawdCd = lawdCdFromGeocode(loc.structure);
  if (!lawdCd) {
    result.market = noMarket('법정동코드 추출 실패 — 지오코딩 결과에 level4AC 없음');
  } else {
    const trades = await fetchRecentTrades({
      lawdCd,
      type,
      key: env.MOLIT_KEY,
      months: numOpt('months', 6),
    });
    result.market = {
      lawdCd,
      type,
      collected: trades.items.length,
      errors: trades.errors,
      ...estimateMarketPrice(trades.items, {
        excluUseAr: area,
        name: opt('name'),
        // 국토부는 시군구 단위로만 준다. 지오코딩이 준 법정동으로 한 단계 더 좁힌다.
        dong: loc.structure?.level3 ?? null,
      }),
    };
  }
}

/* ── 사람이 볼 요약은 stderr, 기계가 먹을 JSON은 stdout ── */
const won = (n) => (Number.isFinite(n) ? `${Math.round(n).toLocaleString('ko-KR')}원` : '—');
const L = result.location;
console.error(`[입지] ${address}`);
if (L.coord) {
  console.error(`  좌표 ${L.coord.x}, ${L.coord.y}`);
  for (const k of ['schools', 'hospitals', 'subways']) {
    const near = L[k]?.[0];
    console.error(
      `  ${k.padEnd(10)} ${L[k]?.length ?? 0}곳` +
        (near ? ` (최근접 ${near.title} ${near.distanceM}m)` : '')
    );
  }
} else {
  console.error(`  실패 — ${L.unknown_reason}`);
}
const M = result.market;
console.error(
  `[시세] ${M.unknown_reason ?? `${won(M.estimate)} (표본 ${M.comparables?.length ?? 0}건)`}`
);
if (M.caution) console.error(`  ⚠ ${M.caution}`);

const outPath = opt('out');
if (outPath) {
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(result, null, 2), 'utf8');
  console.error(`저장 → ${outPath}`);
} else {
  console.log(JSON.stringify(result, null, 2));
}
