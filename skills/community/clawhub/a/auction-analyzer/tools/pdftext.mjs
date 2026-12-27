/**
 * PDF → 텍스트.
 *
 * pdfjs-dist를 쓴다. 직접 파싱하지 않는 이유: 경매 PDF는 한글이 CID/서브셋
 * 폰트로 들어가서 ToUnicode CMap을 제대로 처리해야 한다. 자체 파서로
 * 글자가 조용히 깨지면 권리분석이 통째로 틀어진다.
 * 이 도구는 로컬 분석 단계에서만 쓴다. 배포본(Cloudflare)에는 들어가지 않는다.
 *
 * 사용: node tools/pdftext.mjs <파일.pdf> [--json]
 */
import fs from 'node:fs';
import { getDocument } from 'pdfjs-dist/legacy/build/pdf.mjs';

const [, , path, ...flags] = process.argv;
if (!path) {
  console.error('사용법: node tools/pdftext.mjs <파일.pdf> [--json]');
  process.exit(1);
}

const asJson = flags.includes('--json');

const doc = await getDocument({
  data: new Uint8Array(fs.readFileSync(path)),
  useSystemFonts: true,
}).promise;

const pages = [];
for (let n = 1; n <= doc.numPages; n++) {
  const page = await doc.getPage(n);
  const content = await page.getTextContent();

  // y좌표가 바뀌면 줄바꿈으로 본다. transform[5]가 baseline y.
  const lines = [];
  let current = [];
  let lastY = null;
  for (const item of content.items) {
    if (typeof item.str !== 'string') continue;
    const y = Math.round(item.transform[5]);
    if (lastY !== null && Math.abs(y - lastY) > 2) {
      lines.push(current.join('').trimEnd());
      current = [];
    }
    current.push(item.str);
    if (item.hasEOL) {
      lines.push(current.join('').trimEnd());
      current = [];
      lastY = null;
      continue;
    }
    lastY = y;
  }
  if (current.length) lines.push(current.join('').trimEnd());

  pages.push(lines.filter((l) => l.length > 0).join('\n'));
}

const total = pages.join('').trim();

// 완전히 비었을 때만 막으면 페이지 번호만 뽑힌 스캔 PDF가 정상으로 통과한다.
// 경매 자료는 한 장에도 표가 여러 개라 쪽당 수십 자로는 설명이 안 된다.
const MIN_CHARS_PER_PAGE = 80;
const perPage = total.length / Math.max(1, doc.numPages);
if (!total || perPage < MIN_CHARS_PER_PAGE) {
  console.error(
    `[추출 실패] ${path} — ${doc.numPages}쪽에서 ${total.length}자만 나왔다 ` +
      `(쪽당 ${Math.round(perPage)}자, 기준 ${MIN_CHARS_PER_PAGE}자).\n` +
      '스캔 이미지 PDF일 가능성이 높다. OCR이 필요하며,\n' +
      '빈약한 결과를 정상으로 취급하면 권리분석이 통째로 틀어진다.'
  );
  process.exit(2);
}

if (asJson) {
  process.stdout.write(JSON.stringify({ path, numPages: doc.numPages, pages }, null, 2));
} else {
  pages.forEach((p, i) => {
    process.stdout.write(`\n=== page ${i + 1} ===\n${p}\n`);
  });
}
