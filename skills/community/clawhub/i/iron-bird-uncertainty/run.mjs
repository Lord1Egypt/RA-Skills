import { readFileSync } from 'node:fs'

// Exercise the supplied synthetic S1 worksheet only, in integer micrometres.
const doc = readFileSync(new URL('SKILL.md', import.meta.url), 'utf8')
const example = JSON.parse(doc.split('```json')[1].split('```')[0])
const args = process.argv.slice(2)
if (args.length !== 2 || !args.every(value => /^-?\d+$/.test(value)))
  throw TypeError('Supply reading and expanded uncertainty in whole micrometres')
const [reading, expanded] = args.map(Number)
const interval = [reading - expanded, reading + expanded]
if (expanded < 0 || ![reading, expanded, ...interval].every(Number.isSafeInteger))
  throw RangeError('Invalid uncertainty or interval')
const [low, high] = example.limits
const [a, b] = interval
const result = a >= low && b <= high ? 'accept'
  : b < low || a > high ? 'reject' : 'inconclusive'
const { schemaVersion, projectId, revision, specimen, drawing, method, unit, limits, basis } = example
console.log(JSON.stringify({
  schemaVersion, projectId, revision, specimen, drawing, method, unit, limits, basis,
  synthetic: true, source: 'Synthetic worksheet inputs', id: 'exercise:' + reading + ':' + expanded,
  reading, expanded, interval, result
}))
