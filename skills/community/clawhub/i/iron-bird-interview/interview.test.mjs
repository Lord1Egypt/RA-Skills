import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const doc = readFileSync(new URL('SKILL.md', import.meta.url), 'utf8')
const { brief, needs, criteria, agreement } = JSON.parse(doc.split('```json')[1].split('```')[0])

test('portable sensor needs trace to the brief without inventing accuracy', () => {
  assert.equal(brief, 'B1')
  assert.deepEqual(needs.map(n => n.source), [brief, brief])
  for (const c of criteria) assert.ok(needs.some(n => n.id === c.need))
  const accuracy = criteria.find(c => c.id === 'C3')
  assert.equal(accuracy.suggestedErrorC, 0.5)
  assert.equal(accuracy.agreedErrorC, null)
  assert.equal(accuracy.status, 'proposed')
})

test('the recorded reply covers only the named offline check and revision', () => {
  const matches = c => c.id === agreement.id && c.revision === agreement.revision
  assert.ok(doc.includes('I agree to ' + agreement.id + ' v' + agreement.revision + '.'))
  assert.deepEqual(criteria.filter(matches).map(c => c.id), ['C2'])
  for (const c of criteria) assert.equal(c.status === 'agreed', matches(c))
  assert.equal(matches({ id: 'C2', revision: 2 }), false)
})
