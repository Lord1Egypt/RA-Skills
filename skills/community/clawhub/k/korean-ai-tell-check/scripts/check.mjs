#!/usr/bin/env node
/**
 * korean-ai-tell-check — 한국어 AI 흔적 검사기 (판정 전용, 오프라인 결정적)
 *
 * 무엇을 하나:
 *   - 한국어 텍스트의 AI 작성 징후를 71개 규칙(10대분류 A~J, 심각도 S1/S2/S3)으로 찾아낸다.
 *   - ai_tell_density(점유 문자율)와 severity_weighted_score(0~100 사람스러움 판정)를 낸다.
 *   - 어디가 AI 티인지 **위치(span)** 까지 찍어준다 → 고칠 곳이 명확하다.
 *   - 파일/폴더 여러 개를 한 번에 검사한다 (사내 문서 전수 감사용).
 *
 * 규칙 원천: epoko77-ai/im-not-ai `docs/en/taxonomy.md` (MIT, v2.0.1). 한국어 패턴 문자열이 자산.
 * 차별화: upstream 은 '고치기(윤문)'가 중심. 이 도구는 '판정·점수·배치 감사'가 중심.
 *
 * 사용법:
 *   node check.mjs <file|dir ...> [--json] [--md] [--min-score N] [--fail-over N]
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const RULES_FILE = path.join(__dirname, '..', 'references', 'rules.json');
const RULES = JSON.parse(fs.readFileSync(RULES_FILE, 'utf8')).rules;
const SEV_W = { S1: 5, S2: 2, S3: 0.5 };

// ── 인자 ──────────────────────────────────────────────
const argv = process.argv.slice(2);
const asJson = argv.includes('--json');
const asMd = argv.includes('--md');
const minScore = (() => { const i = argv.indexOf('--min-score'); return i >= 0 ? Number(argv[i + 1]) : null; })();
const failOver = (() => { const i = argv.indexOf('--fail-over'); return i >= 0 ? Number(argv[i + 1]) : null; })();
const inputs = argv.filter((a, i) => !a.startsWith('--') && !(i > 0 && ['--min-score', '--fail-over'].includes(argv[i - 1])));

// ── 텍스트 전처리 ──────────────────────────────────────
const norm = (t) => t.replace(/\r\n/g, '\n').replace(/[ \t]+\n/g, '\n');
const sentences = (t) => t.split(/(?<=[.!?。！？…])\s+|\n+/).map((s) => s.trim()).filter((s) => s.length > 0);
const paragraphs = (t) => t.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean);

// ── 장르 판별 ──────────────────────────────────────────
// 기술 문서(코드블록·표·인라인 코드)는 자연스럽게 그 형태를 가지므로,
// 해당 장르에서만 성립하는 규칙은 적용하지 않는다 (장르 가드).
function detectGenre(text) {
  const codeFence = (text.match(/```/g) || []).length >= 2;
  const tableRows = text.split('\n').filter((l) => l.indexOf('|') >= 0).length;
  const inlineCode = (text.match(/`[^`]+`/g) || []).length;
  const technical = codeFence || tableRows >= 5 || inlineCode >= 8;
  const lines = text.split('\n').filter(Boolean).length || 1;
  const prose = !technical && (text.length / lines) > 45;
  return { technical, prose };
}

// ── 패턴 규칙 ──────────────────────────────────────────
function matchPatternRules(text) {
  const findings = [];
  for (const r of RULES) {
    if (!r.patterns || !r.patterns.length) continue;
    const re = new RegExp(r.patterns.join('|'), 'gm');
    const hits = [];
    let m;
    while ((m = re.exec(text)) !== null) {
      hits.push({ start: m.index, end: m.index + m[0].length, text: m[0] });
      if (hits.length > 400) break;
      if (m.index === re.lastIndex) re.lastIndex++;
    }
    if (!hits.length) continue;
    if (hits.length < (r.threshold || 1)) continue;
    // 임계 초과분만 대표로 보고 (나머지는 개수만)
    const reported = hits.slice(0, Math.min(hits.length, 8));
    for (const h of reported) {
      findings.push({
        id: r.id, category: r.cat, category_label: r.cat_label,
        severity: r.sev, weight: r.weight, kind: 'pattern',
        text_span: h.text.slice(0, 120), start: h.start, end: h.end,
        count: hits.length,
        reason: `${r.cat_label || r.cat} · "${h.text.slice(0, 40)}" ${r.id} (총 ${hits.length}회)`,
        suggested_fix: r.label || r.cat_label || '',
      });
    }
  }
  return findings;
}

// ── 구조 규칙 (분포/카운트 기반) ───────────────────────
function matchStructuralRules(text, genre) {
  const F = [];
  const S = sentences(text);
  const P = paragraphs(text);
  const lens = S.map((s) => s.length);
  const avg = lens.length ? lens.reduce((a, b) => a + b, 0) / lens.length : 0;
  const varc = lens.length ? lens.reduce((a, b) => a + (b - avg) ** 2, 0) / lens.length : 0;
  const sd = Math.sqrt(varc);
  const STRUCT_META = {
    'E-1': ['E', '리듬·문장길이'], 'E-3': ['E', '리듬·문장길이'], 'E-4': ['E', '리듬·문장길이'],
    'E-5': ['E', '리듬·문장길이'], 'E-6': ['E', '리듬·문장길이'], 'E-7': ['E', '리듬·문장길이'],
    'C-2': ['C', '구조·서식'], 'C-4': ['C', '구조·서식'], 'C-5': ['C', '구조·서식'], 'C-11': ['C', '구조·서식'],
    'C-12': ['C', '구조·서식'], 'J-1': ['J', '시각 장식'], 'J-2': ['J', '시각 장식'], 'J-3': ['J', '시각 장식'],
    'F-1': ['F', '과잉 수정'], 'F-2': ['F', '과잉 수정'], 'F-3': ['F', '과잉 수정'],
    'A-13': ['A', '번역투'], 'A-17': ['A', '번역투'], 'A-18': ['A', '번역투'],
    'B-2': ['B', '영어 과용어'], 'B-3': ['B', '영어 과용어'],
  };
  const TECH_SKIP = new Set(['E-1', 'E-5', 'B-2', 'C-11', 'C-4', 'C-12', 'C-9', 'C-10', 'C-8']);
  const add = (id, sev, ok, reason, fix) => {
    if (!ok) return;
    if (TECH_SKIP.has(id) && genre.technical) return;
    const meta = STRUCT_META[id] || ['?', ''];
    F.push({
      id, category: meta[0], category_label: meta[1],
      severity: sev, weight: SEV_W[sev], kind: 'structural',
      text_span: '', start: -1, end: -1, count: 1, reason, suggested_fix: fix,
    });
  };

  // E-1 문장 길이 과도한 균일 (최대 100자 미만 + 표준편차 매우 작음)
  add('E-1', 'S3', lens.length >= 12 && Math.max(...lens) <= 100 && sd < 8,
    `모든 문장이 100자 이내이고 길이 표준편차가 ${sd.toFixed(1)}로 매우 작음 (문장 ${lens.length}개, 평균 ${avg.toFixed(0)}자)`,
    '한 문단을 1~2문장짜리 + 긴 문장 1개로 섞어 길이 변동을 만든다');
  // E-3 문단 길이 균일 (전부 3~4문장)
  const pl = P.map((p) => sentences(p).length).filter((n) => n > 0);
  const uniformP = pl.length >= 4 && pl.every((n) => n >= 3 && n <= 4);
  add('E-3', 'S3', uniformP, `모든 문단이 3~4문장 (${pl.join(',')}문장)`, '1문장짜리 문단과 6문장짜리 문단을 섞는다');
  // E-4 복합문 부재
  const complexCnt = S.filter((s) => /[,，、]/.test(s) && s.length > 40).length;
  add('E-4', 'S2', S.length >= 6 && complexCnt === 0,
    `긴 문장(40자+)이 모두 단일절 — 복합문 0개`, '종결어미를 타고 2~3개 절을 묶은 문장을 일부 섞는다');
  // E-5 쉼표 절 평균 길이
  const clauses = text.split(/[,，、]/).map((c) => c.trim()).filter((c) => c.length > 0);
  const cAvg = clauses.length ? clauses.reduce((a, b) => a + b.length, 0) / clauses.length : 0;
  add('E-5', 'S2', clauses.length >= 8 && cAvg > 32,
    `쉼표로 끊긴 절 평균 ${cAvg.toFixed(1)}자 — 영어식 긴 절`, '긴 절을 둘로 쪼개거나 접속 부사를 쓴다');
  // E-6 쉼표 밀도 (100자당 쉼표)
  const cd = (text.match(/[,，、]/g) || []).length / Math.max(1, text.length / 100);
  add('E-6', 'S2', cd > 2.2, `100자당 쉼표 ${cd.toFixed(2)}개 — 무분별 삽입`, '문장 경계에만 쉼표를 쓴다');
  // E-7 호칭 혼용
  const hon = ['합니다', '합니다.', '합시다', '하자', '해요', '해라', '합니다만'];
  const forms = hon.filter((h) => new RegExp(h.replace('.', '\\.')).test(text));
  add('E-7', 'S2', forms.length >= 3, `호칭 등급 혼용: ${forms.join(', ')}`, '문서 하나로 등급을 통일한다');
  // C-4 소제목 밀도
  const heads = (text.match(/^#{1,6}\s|제[0-9一二三四五六七八九十]+[항장]|^\[.+\]/gm) || []).length;
  add('C-4', 'S3', heads >= 4, `소제목 ${heads}개`, '소제목 수를 줄이거나 본문으로 푼다');
  // C-12 화살표·이모지 구분자
  const arrows = (text.match(/[→➜➡️➡]/g) || []).length;
  add('C-12', 'S3', arrows >= 4, `화살표 구분자 ${arrows}개`, '화살표를 문장 구조로 대체한다');
  // J-2 scare quotes
  const scare = (text.match(/[“”「」『』]/g) || []).length;
  add('J-2', 'S3', scare >= 10, `따옴표 강조 ${scare}개`, '실제 인용이 아닌 강조 따옴표는 뺀다');
  // J-3 대시 남용
  const dashes = (text.match(/—|--/g) || []).length;
  add('J-3', 'S3', S.length >= 5 && dashes >= S.length * 0.6,
    `대시 ${dashes}개 / 문장 ${S.length}개`, '대시를 쉼표나 괄호로 바꾼다');
  // F-2 같은 부사 반복
  const advs = ['매우', '정말로', '아주', '크게', '진심으로', '물론', '다소'];
  const rep = advs.filter((a) => (text.split(a).length - 1) >= 3);
  add('F-2', 'S2', rep.length >= 1, `부사 반복: ${rep.map((a) => `${a}×${text.split(a).length - 1}`).join(', ')}`, '반복 부사를 구체 수치/사실로 대체한다');
  // C-11 동일 접속어 반복 (같은 접속어가 문서 안에서 4회 이상)
  const CONN = ['고', '며', '지만', '면서', '아서', '어서'];
  // '-려고'(명사화 '-으려고') 는 접속어 '고' 가 아니다 → 제외하고 센다.
  const tConn = text.replace(/려고/g, '');
  const connRep = CONN.map((c) => [c, (tConn.split(c).length - 1)]).filter((x) => x[1] >= 5);
  add('C-11', 'S2', connRep.length >= 1,
    `동일 접속어 반복: ${connRep.map((c) => `${c[0]}×${c[1]}`).join(', ')}`,
    '같은 접속어를 다른 형태로 바꿔 리듬을 흔든다');
  // F-1 수식어 중복
  const mods = ['중요한', '핵심적인', '매우', '엄청난', '극히', '상당히'];
  const mrep = mods.filter((m) => (text.split(m).length - 1) >= 3);
  add('F-1', 'S3', mrep.length >= 2, `수식어 중복: ${mrep.join(', ')}`, '수식어를 삭제하고 사실만 남긴다');
  // B-2 미번역 영문 용어 밀도
  const eng = (text.match(/\b[A-Za-z]{4,}\b/g) || []).length;
  const perK = eng / Math.max(1, text.replace(/\b[A-Za-z]{4,}\b/g, '').length / 300);
  add('B-2', 'S2', perK > 6, `영문 단어 ${eng}개 (한국어 300자당 ${perK.toFixed(1)}개)`, '번역 가능한 용어는 국문으로 쓴다');
  // A-13 영어식 명사 연타 (한국어 조사 없이 긴 명사구)
  const nounStack = (text.match(/[가-힣]{4,}(?:[·\-]|및|과|와|의|을|를)[가-힣]{4,}(?:[·\-]|및|과|와|의|을|를)[가-힣]{4,}/g) || []).length;
  add('A-13', 'S2', nounStack >= 3, `영어식 명사 연타 ${nounStack}회`, '명사 연타를 동사 문장으로 풀어쓴다');
  // A-18 ~하는 것 반복
  const gerund = (text.match(/하는 것(?:이|을|은|가|의)/g) || []).length;
  add('A-18', 'S2', gerund >= 3, `"~하는 것" ${gerund}회`, '직접 동사 문장으로 바꾼다');
  return F;
}

// ── 점수 ──────────────────────────────────────────────
function score(text, findings) {
  const len = text.length || 1;
  // 중복 대표(findings 는 규칙당 8개까지 대표로 보고됨) → 실제 점유 문자율은 span 기준으로 계산
  let spanChars = 0;
  const spans = findings.filter((f) => f.start >= 0).map((f) => [f.start, f.end]).sort((a, b) => a[0] - b[0]);
  for (const [s, e] of spans) spanChars += (e - s);
  const density = Math.min(1, spanChars / len);
  const raw = findings.reduce((a, f) => a + f.weight, 0);
  // 0~100 정규화: 문장당 S1×5 기준으로. 정규화 기준은 규칙 수 기반 상한
  const max = Math.max(12, Math.sqrt(len / 120) * 22);
  const score = Math.max(0, Math.min(100, Math.round((raw / max) * 100)));
  return { ai_tell_density: Number(density.toFixed(4)), severity_weighted_score: score, detected_count: findings.length, input_length: len };
}

// ── 검사 ──────────────────────────────────────────────
function inspect(text) {
  const t = norm(text);
  const genre = detectGenre(t);
  const findings = [...matchPatternRules(t), ...matchStructuralRules(t, genre)];
  findings.sort((a, b) => a.start - b.start || b.weight - a.weight);
  const meta = score(t, findings);
  const catSummary = {};
  for (const f of findings) catSummary[f.category] = (catSummary[f.category] || 0) + 1;
  return { meta, findings, category_summary: catSummary, genre: { technical: genre.technical, prose: genre.prose } };
}

// ── 파일 수집 ──────────────────────────────────────────
const TEXT_EXT = new Set(['.md', '.txt', '.markdown', '.rst', '.csv', '.json', '.html', '.htm']);
function collect(p) {
  const st = fs.existsSync(p) ? fs.statSync(p) : null;
  if (!st) return [];
  if (st.isFile()) return [p];
  const out = [];
  for (const e of fs.readdirSync(p, { withFileTypes: true })) {
    if (e.name.startsWith('.') || e.name === 'node_modules') continue;
    const fp = path.join(p, e.name);
    if (e.isDirectory()) out.push(...collect(fp));
    else if (TEXT_EXT.has(path.extname(e.name).toLowerCase())) out.push(fp);
  }
  return out;
}

// ── 출력 ──────────────────────────────────────────────
const files = inputs.flatMap(collect);
if (!files.length) {
  console.error('사용법: node check.mjs <file|dir ...> [--json] [--md] [--min-score N] [--fail-over N]');
  process.exit(2);
}
const results = files.map((f) => {
  const r = inspect(fs.readFileSync(f, 'utf8'));
  return { file: path.relative(process.cwd(), f), ...r };
});

if (asJson) {
  console.log(JSON.stringify({ checked_at: new Date().toISOString(), files: results.length, results }, null, 2));
} else {
  const total = results.reduce((a, r) => a + r.meta.severity_weighted_score, 0) / Math.max(1, results.length);
  console.log(`검사 ${results.length}개 · 평균 사람스러움 판정 ${total.toFixed(1)} / 100 (낮을수록 AI 티가 강함)`);
  for (const r of results.sort((a, b) => b.meta.severity_weighted_score - a.meta.severity_weighted_score)) {
    const s = r.meta.severity_weighted_score;
    const flag = s >= 45 ? '🔴' : s >= 25 ? '🟡' : '🟢';
    console.log(`\n${flag} ${s.toString().padStart(3)}  ${r.file}`);
    console.log(`     흔적 문자율 ${(r.meta.ai_tell_density * 100).toFixed(1)}% · ${r.meta.detected_count}건 · ${JSON.stringify(r.category_summary)}`);
    for (const f of r.findings.slice(0, 5)) {
      const where = f.start >= 0 ? `@${f.start}` : '구조';
      console.log(`     [${f.severity}] ${f.id} ${where} ${f.reason.slice(0, 88)}`);
    }
  }
}

const avg = results.reduce((a, r) => a + r.meta.severity_weighted_score, 0) / Math.max(1, results.length);
if (minScore !== null && avg < minScore) {
  console.error(`\n평균 판정 ${avg.toFixed(1)} < 최소 ${minScore} — 기준 미달`);
  process.exit(3);
}
if (failOver !== null && results.some((r) => r.meta.severity_weighted_score > failOver)) {
  console.error(`\n판정 ${failOver} 초과 문서 있음`);
  process.exit(4);
}
