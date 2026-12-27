import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const doc = readFileSync(new URL('SKILL.md', import.meta.url), 'utf8')
const example = JSON.parse(doc.split('```json')[1].split('```')[0])
const original = Object.freeze({
  revision: 1, status: 'provisional', evidence: example.initial,
  warrant: doc.split('Warrant: repeated')[1].split('Which observation')[0].trim()
})

function challenge(history, observation) {
  if (observation.build !== example.build || observation.fixture !== example.fixture ||
      observation.ticks <= example.limit) return history
  const previous = history.at(-1).revision
  return [...history, { revision: previous + 1, previous, status: 'reopened', observation }]
}

test('a counterexample reopens the claim without replacing its warrant', () => {
  const [other, slow] = example.challenges
  const before = [original]
  assert.ok(original.evidence.every(ticks => ticks <= example.limit))
  assert.match(original.warrant, /deterministic/)
  assert.equal(challenge(before, other), before)
  assert.equal(challenge(before, { ...slow, ticks: 100 }), before)
  const after = challenge(before, slow)
  assert.equal(after[0], original)
  assert.deepEqual(after[0].evidence, [94, 98])
  assert.deepEqual(after[1], { revision: 2, previous: 1, status: 'reopened', observation: slow })
  assert.equal(after[1].observation.log, 'L3')
  assert.equal(challenge(after, { ...slow, ticks: 90 }), after)
})
