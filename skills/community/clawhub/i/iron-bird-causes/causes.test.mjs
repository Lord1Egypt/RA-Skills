import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const doc = readFileSync(new URL('SKILL.md', import.meta.url), 'utf8')
const example = JSON.parse(doc.split('```json')[1].split('```')[0])
const { specimen, joint, gap, rotation } = example

// Desk exercise only: first detectable rotation from a synchronized record.
function assess(record) {
  const state = { cure: 'open', twist: 'open' }
  if (record.specimen !== specimen || record.joint !== joint) return state
  if (record.shortCure === true) state.cure = 'supported'
  if (record.rotation?.[1] < gap[0]) state.twist = 'supported'
  return state
}

test('separation alone, ambiguous timing and unrelated records leave both open', () => {
  assert.match(doc, /Disposition: both open/)
  for (const change of [{ photo: true }, { rotation: rotation.ambiguous },
    { rotation: rotation.later }, { rotation: [80, 90] },
    { specimen: 'B', shortCure: true }, { joint: 'J4', rotation: rotation.prior }]) {
    assert.deepEqual(assess({ specimen, joint, ...change }), { cure: 'open', twist: 'open' })
  }
})

test('support for one mechanism does not exclude the other', () => {
  const a = { specimen, joint }
  assert.deepEqual(assess({ ...a, shortCure: true }), { cure: 'supported', twist: 'open' })
  assert.deepEqual(assess({ ...a, rotation: rotation.prior }), { cure: 'open', twist: 'supported' })
  assert.deepEqual(assess({ ...a, shortCure: true, rotation: rotation.prior }),
    { cure: 'supported', twist: 'supported' })
})
