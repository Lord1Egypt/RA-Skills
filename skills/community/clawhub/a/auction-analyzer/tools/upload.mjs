/**
 * output/*.json → POST /api/properties 일괄 업로드.
 *
 * 토큰은 .dev.vars의 UPLOAD_TOKEN에서만 읽는다. 인자로 받지 않는다 (셸 히스토리에 남는다).
 *
 * 사용:
 *   node tools/upload.mjs                        # output/ 전체
 *   node tools/upload.mjs output/2026타경12345.json
 *   node tools/upload.mjs --base http://127.0.0.1:8788
 */
import fs from 'node:fs';
import path from 'node:path';
import { extractJson } from '../lib/json-extract.js';

const args = process.argv.slice(2);
const NAMED = ['base', 'dir'];
const valueIdx = new Set();
for (const n of NAMED) {
  const i = args.indexOf(`--${n}`);
  if (i >= 0) valueIdx.add(i + 1);
}
const opt = (n) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : null;
};

const base = opt('base') ?? 'http://127.0.0.1:8788';
const dir = opt('dir') ?? 'output';
const explicit = args.filter((a, i) => !a.startsWith('--') && !valueIdx.has(i));

function loadEnv(file = '.dev.vars') {
  const out = {};
  if (!fs.existsSync(file)) return out;
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const m = /^\s*([A-Z0-9_]+)\s*=\s*(.*)$/.exec(line);
    if (m) out[m[1]] = m[2].trim().replace(/^["']|["']$/g, '');
  }
  return out;
}

const token = loadEnv().UPLOAD_TOKEN;
if (!token) {
  console.error('[키 없음] .dev.vars에 UPLOAD_TOKEN 필요');
  process.exit(2);
}

/** 섹션 파일(.rights.json 등)은 건너뛴다. 최종 문서만 올린다. */
const isFinalDoc = (name) => /^[^.]+\.json$/.test(name);

const files =
  explicit.length > 0
    ? explicit
    : fs
        .readdirSync(dir)
        .filter(isFinalDoc)
        .map((f) => path.join(dir, f));

if (files.length === 0) {
  console.error(`[대상 없음] ${dir}에 최종 결과 JSON이 없다`);
  process.exit(1);
}

let ok = 0;
let failed = 0;

for (const file of files) {
  const x = extractJson(fs.readFileSync(file, 'utf8'));
  if (x.error) {
    console.log(`✗ ${file}: 파싱 실패 — ${x.error}`);
    failed++;
    continue;
  }

  let res;
  try {
    res = await fetch(`${base}/api/properties`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
      body: JSON.stringify(x.doc),
    });
  } catch (e) {
    console.log(`✗ ${file}: 요청 실패 — ${e.message}`);
    console.log(`   ${base}에 호환 뷰어 서버가 떠 있는지 확인 (이 팩에는 뷰어 서버가 포함되지 않는다)`);
    failed++;
    continue;
  }

  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    console.log(`✗ ${file}: HTTP ${res.status} — ${body.error ?? '(사유 없음)'}`);
    for (const d of body.details ?? []) console.log(`     ${d.path ?? ''} ${d.message ?? d}`);
    failed++;
    continue;
  }

  const state = body.blocked
    ? `게이트 차단 (미확정 ${body.missing?.length ?? 0}건)`
    : '수익률 확정';
  console.log(`✓ ${body.case_id} — ${state}`);
  ok++;
}

console.log(`\n업로드 ${ok}건 성공, ${failed}건 실패`);
process.exit(failed > 0 ? 1 : 0);
