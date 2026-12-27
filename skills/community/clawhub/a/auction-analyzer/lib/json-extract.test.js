import test from 'node:test';
import assert from 'node:assert/strict';

import { extractJson } from './json-extract.js';

test('순수 JSON은 그대로 통과하고 경고도 없다', () => {
  const r = extractJson('{"case_id":"2026타경00000"}');
  assert.equal(r.doc.case_id, '2026타경00000');
  assert.equal(r.trimmed, null);
  assert.equal(r.error, null);
});

test('코드펜스를 벗긴다', () => {
  const r = extractJson('```json\n{"a":1}\n```');
  assert.equal(r.doc.a, 1);
  assert.match(r.trimmed, /코드펜스/);
});

test('서문이 붙어도 건져낸다 (전략가가 실제로 이렇게 냈다)', () => {
  const raw =
    'Looking at this test case, I need to create a policy.\n\n```json\n{"policy":{"source":"x"}}\n```';
  const r = extractJson(raw);
  assert.equal(r.doc.policy.source, 'x');
  assert.match(r.trimmed, /JSON 밖 텍스트/);
});

test('펜스 없이 서문만 붙어도 중괄호 범위로 건져낸다', () => {
  const r = extractJson('여기 결과입니다:\n{"a":2}\n확인해 주세요.');
  assert.equal(r.doc.a, 2);
  assert.match(r.trimmed, /중괄호/);
});

test('버린 글자 수를 알려준다 — 조용히 넘어가면 안 된다', () => {
  const r = extractJson('서문\n```json\n{"a":1}\n```');
  assert.match(r.trimmed, /\d+자를 버렸다/);
});

test('배열이나 스칼라는 문서로 인정하지 않는다', () => {
  assert.equal(extractJson('[1,2,3]').doc, null);
  assert.equal(extractJson('42').doc, null);
  assert.equal(extractJson('"문자열"').doc, null);
});

test('빈 내용과 깨진 JSON은 사유를 남긴다', () => {
  assert.match(extractJson('').error, /비어/);
  assert.match(extractJson('   ').error, /비어/);
  assert.ok(extractJson('{"a":').error);
});

test('문자열이 아니면 막는다', () => {
  assert.ok(extractJson(null).error);
  assert.ok(extractJson({ a: 1 }).error);
});

test('예시 스니펫이 먼저 나와도 실제 문서를 고른다', () => {
  // 모델이 서문에 예시를 붙이는 일이 잦다. 앞에서부터 고르면 예시가 채택된다.
  const raw = [
    '예시는 이렇게 생겼습니다:',
    '```json',
    '{"a":1}',
    '```',
    '실제 결과:',
    '```json',
    '{"case_id":"2026타경00000","policy":{"source":"x"}}',
    '```',
  ].join('\n');
  const r = extractJson(raw);
  assert.equal(r.doc.case_id, '2026타경00000');
  assert.match(r.trimmed, /JSON 블록이 2개/);
});

test('순수 JSON에 후보 개수 경고를 붙이지 않는다 (오탐 방지)', () => {
  // 원문과 중괄호 범위는 같은 문서를 두 번 센 것이다
  assert.equal(extractJson('{"a":1}').trimmed, null);
});

test('펜스가 닫히지 않았으면 중괄호 범위로 넘어간다', () => {
  const r = extractJson('```json\n{"a":1}\n');
  assert.equal(r.doc.a, 1);
});
