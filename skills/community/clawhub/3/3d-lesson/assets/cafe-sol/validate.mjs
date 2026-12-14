import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  simulate,
  snapshot,
  presets,
  start,
  end,
  wait,
} from './simulation/engine.js'
const story = JSON.parse(readFileSync('story.json'))
assert.equal(story.length, 10)
assert.equal(story[8].start + story[8].seconds, end)
assert.equal(story[9].start + story[9].seconds, end)
assert.equal(simulate().orders[0].g, 65)
console.log('Roteiro e ciclo de Camila conferidos.')
import { worker, customer } from './simulation/movement.js'
import { quiz } from './learning/quiz.js'
assert.deepEqual(
  quiz.map((q) => q[2]),
  [1, 2, 0, 1, 2, 0],
)
const staff = [
  'Bruno',
  'Mariana',
  'Fernanda',
  'Lucas',
  'Juliana',
  'Ana',
  'Rafael',
  'Pedro',
]
const full = simulate()
for (const row of story)
  for (const [a, b, n] of row.lines) {
    assert(a >= 0 && b <= row.seconds && a < b)
    assert(
      staff.includes(n) ||
        full.orders.some(
          (o) => o.name === n && o.a <= row.start + a && o.exit > row.start + b,
        ),
    )
  }
for (let [i, c] of presets.entries()) {
  const run = simulate(c),
    final = snapshot(run, end, true)
  assert.deepEqual(
    run.orders.map((o) => o.a),
    full.orders.map((o) => o.a),
  )
  assert.equal(final.count, i === 3 ? 34 : 18)
  assert.equal(final.waiting.length, i === 3 ? 0 : 16)
  assert.equal(final.cap, i === 3 ? 4 : 2)
  assert.equal(Math.round(final.wait), i === 3 ? 64 : 221)
  console.log(
    JSON.stringify(c),
    final.count,
    'entregas, fila final',
    final.waiting.length,
    'espera média',
    final.wait.toFixed(2),
    's',
  )
}
const configurations = [2, 3, 4].flatMap((rate) =>
  [1, 2].flatMap((brew) => [
    { rate, brew, cash: 1, out: 1 },
    { rate, brew, cash: 2, out: 1 },
    { rate, brew, cash: 1, out: 2 },
  ]),
)
let samples = 0,
  least = Infinity,
  fastest = 0
for (const c of [presets[0], ...configurations]) {
  const sim = simulate(c),
    prev = {}
  assert.deepEqual(sim, simulate(c))
  const before = snapshot(sim, start - 0.01)
  assert.equal(before.waiting.length, 7)
  assert.equal(new Set(sim.orders.map((o) => o.name)).size, sim.orders.length)
  for (const [i, o] of sim.orders.entries()) {
    assert.equal(o.id, i + 1)
    assert(o.name)
    assert(o.a + 10 <= o.b && o.c <= o.d && o.e <= o.f)
    assert.equal(o.g - o.a, 65 + wait(o, o.g))
    for (const [id, enter, leave, cycle] of [
      ['pos', 'b', 'c', 15],
      ['mac', 'd', 'e', 30],
      ['desk', 'f', 'g', 10],
    ]) {
      assert.equal(o[leave] - o[enter], cycle)
      if (o[id] === 1) assert(o[enter] >= start)
      assert(
        sim.orders
          .slice(0, i)
          .every((v) => v[id] !== o[id] || v[leave] <= o[enter]),
      )
    }
  }
  for (let tick = c === presets[0] ? -6000 : 13720; tick <= end * 10; tick++) {
    const t = tick / 10
    if (t < -574) {
      tick = -1
      continue
    }
    const s = snapshot(sim, t, true),
      a = staff.map((n) => ({ ...worker(n, s, c), n }))
    assert.equal(s.wip, s.all.length - s.served)
    assert.equal(
      s.paid,
      s.waiting.length + s.active + s.all.filter((o) => o.e <= t).length,
    )
    assert(
      [...s.machines, ...s.cashiers, ...s.delivery].every(
        (m) => m.use >= 0 && m.use <= 1,
      ),
    )
    for (const o of s.all)
      if (o.exit > t) a.push({ ...customer(o, s.all, t), n: o.name })
    for (const [i, p] of a.entries()) {
      assert(Number.isFinite(p.x + p.z + p.angle))
      const d = prev[p.n] ? Math.hypot(p.x - prev[p.n].x, p.z - prev[p.n].z) : 0
      if (t !== 0) fastest = Math.max(fastest, d)
      prev[p.n] = p
      for (const q of a.slice(i + 1))
        least = Math.min(least, Math.hypot(p.x - q.x, p.z - q.z))
      for (const [x, z, w, h] of [
        [-1.005, -1.094, 11.7, 0.862],
        [0.25, -5.63, 9.48, 1.06],
        [-6.43, -5.61, 2.55, 0.89],
        [8.91, -3.73, 0.92, 4.32],
        [7.43, 0.35, 1.39, 1.33],
        [7.43, 3.84, 1.36, 1.36],
        [-5.94, 3.32, 3.248, 0.878],
      ]) {
        if (
          Math.abs(p.x - x) < w / 2 + 0.235 &&
          Math.abs(p.z - z) < h / 2 + 0.235
        )
          assert.fail(
            'Móvel, ' + p.n + ' em ' + t + ' perto de ' + x + ' / ' + z,
          )
      }
      if (Math.abs(p.x + 8.94) < 0.21) assert(p.z > 1 && p.z < 3.76)
    }
    samples++
  }
}
assert(least > 0.57, least.toString())
assert(fastest < 0.33, fastest.toString())
console.log(
  'OK ·',
  configurations.length,
  'configurações,',
  samples,
  'instantes. Distância mínima entre centros',
  least.toFixed(3),
  'e maior passo em 100 ms',
  fastest.toFixed(3),
)
