import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { assertWorksheetEnvelope } from './worksheet-envelope.test-support.mjs'

const doc = readFileSync(new URL('SKILL.md', import.meta.url), 'utf8')
const row = JSON.parse(doc.split('```json')[1].split('```')[0])

test('portable worksheet preserves scope, limits and next decision', () => {
  assertWorksheetEnvelope(row)
})

function balanced(rows) {
  return rows.length === 4 && new Set(rows.map(r => r[1])).size === 4 &&
    ['X', 'Y'].every(batch => rows.filter(r => r[0] === batch)
      .map(r => r[2]).sort().join(',') === 'new,old') &&
    rows[0][2] !== rows[2][2]
}

test('both treatments in each block, reversed order, no observations', () => {
  assert.ok(balanced(row.rows))
  assert.equal(row.status, 'Not run')
  assert.ok(row.rows.every(r => r.length === 3))
})

test('reject missing cell, repeated coupon and batch confounding', () => {
  assert.ok(!balanced(row.rows.slice(1)))
  const reused = structuredClone(row.rows)
  reused[1][1] = reused[0][1]
  assert.ok(!balanced(reused))
  assert.ok(!balanced(row.rows.map(([b, c]) => [b, c, b === 'X' ? 'old' : 'new'])))
})
