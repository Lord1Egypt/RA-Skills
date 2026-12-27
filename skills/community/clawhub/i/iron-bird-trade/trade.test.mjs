import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const sheet = readFileSync(new URL('SKILL.md', import.meta.url), 'utf8')
const rows = sheet.split('\n').filter(line => /^\| [ABC] \|/.test(line))
  .map(line => line.split('|').slice(1, -1).map(cell => cell.trim()))

function score([, kg, minutes], w) {
  if (kg === 'unknown' || minutes === 'unknown') return 'unranked'
  return w * (10 - Number(kg)) + (1 - w) * (20 - Number(minutes)) / 2
}

test('printed rankings reverse at equal weights and preserve all options', () => {
  assert.deepEqual(rows.map(row => row[0]), ['A', 'B', 'C'])
  for (const row of rows) {
    assert.deepEqual([0.75, 0.25].map(w => String(score(row, w))), row.slice(5))
  }
  for (const w of [0.25, 0.49, 0.5, 0.51, 0.75]) {
    assert.equal(Math.sign(score(rows[0], w) - score(rows[1], w)), Math.sign(w - 0.5))
  }
  assert.equal(score(rows[0], 0.5), 5.5)
})

test('unknown setup is not the same as zero setup', () => {
  assert.equal(score(rows[2], 0.75), 'unranked')
  assert.equal(score(['C', '3', '0'], 0.75), 7.75)
})

import { rankTrade } from './trade.mjs'

const policy = { revision: 2, maxMassG: 100, maxMinutes: 20, massWeight: 0.25 }
const options = [
  { id: 'Fast', revision: 2, massG: 101, minutes: 1 },
  { id: 'Light', revision: 2, massG: 100, minutes: 10 },
  { id: 'Pending', revision: 2, massG: null, minutes: 0 }
]

test('hard caps precede weighting and retain per-option reasons', () => {
  assert.deepEqual(rankTrade({ ...policy, options, maxMassG: 101 }).winners, ['Fast'])
  const result = rankTrade({ ...policy, options })
  assert.deepEqual(result.winners, ['Light'])
  assert.deepEqual(result.rows.map(row => row.reasons),
    [['over mass cap'], [], ['unknown or invalid mass']])
  assert.deepEqual(result.rows.map(row => row.score), [null, 6.225, null])
  const tighter = rankTrade({ ...policy, options, maxMinutes: 0, massWeight: 1 })
  assert.deepEqual(tighter.winners, [])
  assert.deepEqual(tighter.rows[0].reasons, ['over mass cap', 'over setup cap'])
})

test('stale rows cannot win and malformed policy cannot disable a cap', () => {
  assert.deepEqual(rankTrade({ ...policy, options, revision: 3 }).winners, [])
  for (const maxMassG of [null, NaN, Infinity, -1, '100']) {
    assert.throws(() => rankTrade({ ...policy, options, maxMassG }), TypeError)
  }
  assert.throws(() => rankTrade({ ...policy, options: [options[0], options[0]] }), TypeError)
})

test('original T1 tie survives conversion to grams', () => {
  const original = rows.map(([id, kg, minutes]) =>
    ({ id, revision: 1, massG: Number(kg) * 1000, minutes: Number(minutes) }))
  const result = rankTrade({ ...policy, revision: 1, maxMassG: 10000, massWeight: 0.5,
    options: original })
  assert.deepEqual(result.winners, ['A', 'B'])
  assert.deepEqual(result.rows.map(row => row.score), [5.5, 5.5, null])
})
