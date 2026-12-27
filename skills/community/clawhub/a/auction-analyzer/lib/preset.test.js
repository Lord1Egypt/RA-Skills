import test from 'node:test';
import assert from 'node:assert/strict';

import { mergePreset } from './preset.js';

test('프리셋이 빈 칸을 채운다', () => {
  const r = mergePreset({ acquisitionTax: {} }, { acquisitionTax: { buyerType: 'individual' } });
  assert.equal(r.acquisitionTax.buyerType, 'individual');
});

test('확인한 값이 프리셋을 이긴다', () => {
  const r = mergePreset(
    { acquisitionTax: { housingCount: 3 } },
    { acquisitionTax: { buyerType: 'individual', housingCount: 1 } }
  );
  assert.equal(r.acquisitionTax.housingCount, 3, '자료에서 확인한 값이 가정에 지면 안 된다');
  assert.equal(r.acquisitionTax.buyerType, 'individual');
});

test('null은 "모른다"라서 프리셋 값이 살아난다', () => {
  const r = mergePreset(
    { acquisitionTax: { buyerType: null } },
    { acquisitionTax: { buyerType: 'corporate' } }
  );
  assert.equal(r.acquisitionTax.buyerType, 'corporate');
});

test('0은 확정값이라 프리셋을 덮는다', () => {
  // 무대출이면 loanPrincipal이 0이다. 이걸 "모른다"로 취급하면 이자가 잘못 붙는다.
  const r = mergePreset(
    { holdingCost: { loanPrincipal: 0 } },
    { holdingCost: { loanPrincipal: 300_000_000 } }
  );
  assert.equal(r.holdingCost.loanPrincipal, 0);
});

test('프리셋에만 있는 항목도 실린다', () => {
  const r = mergePreset({}, { evictionCost: { occupantType: 'forcedExecution' } });
  assert.equal(r.evictionCost.occupantType, 'forcedExecution');
});

test('프리셋이 없으면 입력을 그대로 돌려준다', () => {
  const input = { winningBid: 100 };
  assert.deepEqual(mergePreset(input, null), input);
  assert.deepEqual(mergePreset(input, undefined), input);
});

test('최상위 스칼라도 병합된다', () => {
  const r = mergePreset({ salePrice: 900 }, { winningBid: 800 });
  assert.equal(r.winningBid, 800);
  assert.equal(r.salePrice, 900);
});
