import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const story = JSON.parse(readFileSync('story.json', 'utf8'))
const names = [
  'Fernanda',
  'Bruno',
  'Lucas',
  'Mariana',
  'Ana',
  'Pedro',
  'Rafael',
  'Juliana',
]
assert.equal(story.length, 10, 'The team office uses ten choreographed scenes.')
for (const [i, s] of story.entries()) {
  for (const k of ['title', 'speech', 'insight'])
    assert(
      typeof s[k] === 'string' && s[k].trim(),
      k + ' missing in scene ' + (i + 1),
    )
  assert([s.actor, ...(s.also ?? [])].every((n) => names.includes(n)))
  assert(s.focus.length === 2 && s.focus.every(Number.isFinite))
  assert(Number.isFinite(s.angle) && Number.isFinite(s.span) && s.span > 0)
  assert(Number.isFinite(s.seconds) && s.seconds > 0)
}
assert(
  story[6].seconds >= 15,
  'Allow 15 seconds for the team to reach the meeting.',
)
console.log(
  'Team office • 10 scenes • ' +
    story.reduce((t, s) => t + s.seconds, 0) +
    ' seconds',
)
