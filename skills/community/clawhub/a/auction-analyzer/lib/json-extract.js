/**
 * 에이전트 응답에서 JSON 문서를 꺼낸다.
 *
 * 프롬프트에 "JSON만 출력"이라고 못박아도 모델은 서문을 붙인다.
 * 실제로 전략가가 "Looking at this test case, ..." 로 시작하는 응답을 냈고,
 * 코드펜스만 벗기던 파서가 그대로 터졌다.
 *
 * 파싱을 관대하게 만드는 건 위험하지만, 여기서 엄격해봐야 사람이 손으로 JSON을
 * 오려내게 될 뿐이다. 대신 **무엇을 잘라냈는지** 호출부에 알려준다.
 */

/**
 * @param {string} raw 파일 내용 또는 에이전트 응답 원문
 * @returns {{doc: object|null, trimmed: string|null, error: string|null}}
 *   trimmed: JSON 앞뒤로 버린 텍스트가 있었으면 그 요약. 없으면 null.
 */
export function extractJson(raw) {
  if (typeof raw !== 'string' || raw.trim() === '') {
    return { doc: null, trimmed: null, error: '내용이 비어 있음' };
  }

  const candidates = [];

  // 1순위: ```json 코드펜스 안. 여러 개면 전부 후보로 둔다.
  for (const m of raw.matchAll(/```(?:json)?\s*([\s\S]*?)```/gi)) {
    candidates.push({ text: m[1], from: '코드펜스' });
  }

  // 2순위: 원문 전체 (펜스 없이 JSON만 들어 있는 정상 케이스)
  candidates.push({ text: raw, from: '원문' });

  // 3순위: 첫 '{'부터 마지막 '}'까지. 서문·후기를 붙인 응답을 여기서 건진다.
  const first = raw.indexOf('{');
  const last = raw.lastIndexOf('}');
  if (first >= 0 && last > first) {
    candidates.push({ text: raw.slice(first, last + 1), from: '중괄호 범위' });
  }

  let lastError = null;
  const parsed = [];
  for (const c of candidates) {
    let doc;
    try {
      doc = JSON.parse(c.text);
    } catch (e) {
      lastError = e.message;
      continue;
    }
    // 배열이나 스칼라는 이 시스템의 문서 형태가 아니다
    if (doc === null || typeof doc !== 'object' || Array.isArray(doc)) continue;
    parsed.push({ ...c, doc });
  }

  if (parsed.length === 0) {
    return { doc: null, trimmed: null, error: lastError ?? 'JSON 객체를 찾지 못함' };
  }

  // 후보가 여럿이면 **가장 긴 것**을 쓴다.
  // 모델이 서문에 예시 스니펫을 먼저 붙이는 일이 잦은데, 앞에서부터 고르면
  // 그 예시가 채택돼 엉뚱한 섹션이 조용히 저장된다. 실제 문서가 예시보다 크다.
  const fences = parsed.filter((c) => c.from === '코드펜스');
  const pool = fences.length > 0 ? fences : parsed;
  const best = pool.reduce((a, b) => (b.text.length > a.text.length ? b : a));

  const dropped = raw.length - best.text.length;
  const notes = [];
  if (best.from !== '원문' && dropped > 0) {
    notes.push(`JSON 밖 텍스트 ${dropped}자를 버렸다 (${best.from})`);
  }
  // 원문과 '중괄호 범위'는 같은 문서를 두 번 센 것이라 후보 수에 넣지 않는다.
  // 서로 다른 JSON 블록이 실제로 여럿일 때만 알린다.
  if (fences.length > 1) {
    notes.push(`JSON 블록이 ${fences.length}개라 가장 긴 것을 골랐다`);
  }

  return {
    doc: best.doc,
    trimmed: notes.length > 0 ? `${notes.join('; ')} — 에이전트가 JSON만 내도록 고칠 것` : null,
    error: null,
  };
}
