import { start } from './time.js'
const pi = Math.PI
const sat = (v) => Math.max(0, Math.min(1, v))
const smooth = (v) => sat(v) ** 2 * (3 - 2 * sat(v))
const angle = (x, z) => Math.atan2(x, z)
const delta = (a) => Math.atan2(Math.sin(a), Math.cos(a))
export const pos = [-5.35, -3.55],
  pass = [2.4, 4],
  espresso = [0.2, 2.85]
export const chairs = [
  [6.38, 3.84],
  [8.48, 3.84],
  [6.38, 0.35],
  [8.48, 0.35],
]
export function queue(n) {
  let row = Math.floor(n / 7),
    col = n % 7
  return [2.4 - 0.81 * (row % 2 ? 6 - col : col), 1.03 + row * 1.06]
}
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])
function path(p, t, start, finish, ...points) {
  const lens = points.slice(1).map((b, i) => dist(points[i], b))
  const length = lens.reduce((v, x) => v + x, 0)
  let walk = sat((t - start) / (finish - start)) * length
  p.phase = walk * 5.45
  for (let i = 0; i < lens.length; i++) {
    let d = lens[i],
      a = points[i],
      b = points[i + 1]
    if (walk > d && i < lens.length - 1) {
      walk -= d
      continue
    }
    const v = d ? walk / d : 1
    p.x = a[0] + (b[0] - a[0]) * v
    p.z = a[1] + (b[1] - a[1]) * v
    if (t >= start && t < finish && length > 0.01) {
      p.motion = 'walk'
      const dir = angle(b[0] - a[0], b[1] - a[1])
      const next = points[i + 2]
      const face = next ? angle(next[0] - b[0], next[1] - b[1]) : p.angle
      p.angle = dir + delta(face - dir) * 0.95 * smooth(1 - (d - walk) / 0.38)
    }
    break
  }
  return p
}
const pose = (x, z, angle = 0, motion = 'wait') => ({
  x,
  z,
  angle,
  motion,
  phase: 0,
  sit: 0,
  item: '',
  push: 0,
})
export function customer(o, orders, t) {
  const { id, a, b, c, f, g, seat, leave } = o
  const p = pose(pos[o.pos], -0.24, pi),
    counter = [p.x, p.z],
    pickup = [pass[o.desk], -0.24]
  const tight = id > 1 && orders[id - 2].pos === o.pos && orders[id - 2].c === b
  if (t < b + (tight ? 0.78 : 0)) {
    if (t < a + 6)
      return path(p, t, a, a + 6, [-11.21, 6.41], [-11.21, 1.56], [-7.24, 1.56])
    if (t < a + 7) {
      p.angle = 2.56
      p.motion = 'readMenu'
      p.x = -7.24
      p.z = 1.56
      return p
    }
    if (tight) {
      if (t < b)
        return path(p, t, a + 7, b, [-7.24, 1.56], [p.x, 1.56], [p.x, 0.87])
      return path(p, t, b, b + 0.94, [p.x, 0.87], counter)
    }
    return path(p, t, a + 7, b, [-7.24, 1.56], [p.x, 1.56], counter)
  }
  if (t < c) {
    p.motion = t < b + 5 ? 'talk' : t < b + 9 ? 'wait' : 'pay'
    p.item = t >= b + 9 && t < c - 2 ? 'card' : t >= c - 1 ? 'slip' : ''
    return p
  }
  if (t < f) {
    const ahead = orders.slice(0, id - 1).filter((k) => k.f + 1 > c)
    const first = queue(ahead.length)
    const via = [
      [-3.26, 0.6],
      [-3.26, first[1]],
    ]
    if (Math.floor(ahead.length / 7) % 2 && first[0] > -2.42)
      via.splice(1, 1, [-3.26, first[1] + 1.06], [first[0], first[1] + 1.06])
    let arrival =
      c +
      Math.min(
        11,
        (via.reduce((s, v, i) => s + dist(v, i ? via[i - 1] : counter), 0) +
          dist(via.at(-1), first)) /
          1.26,
      )
    if (t < arrival) return path(p, t, c, arrival, counter, ...via, first)
    let n = ahead.length
    for (const k of ahead) {
      let when = Math.max(arrival, k.f + 1)
      if (t < when) break
      if (t < when + 0.85)
        return path(p, t, when, when + 0.85, queue(n), queue(n - 1))
      arrival = when + 0.85
      n--
    }
    ;[p.x, p.z] = queue(n)
    p.angle = pi - 0.35 * Math.sin(id) + (id % 4 === 0 ? 0.28 : 0)
    if (
      (o.name === 'Mônica' && t > 1323 && t < 1333) ||
      Math.sin(t * 0.6 + id) > 0.66
    )
      p.motion = 'worry'
    else if (Math.cos(t * 0.44 + id) > 0.05) {
      p.item = 'phone'
      p.motion = 'phone'
    }
    return p
  }
  if (t < g) {
    p.motion = t > g - 2 ? 'pay' : 'wait'
    return path(p, t, f, f + 3, queue(0), pickup)
  }
  return afterDelivery(o, t)
}
export function afterDelivery(o, t) {
  const { id, g, seat, leave } = o,
    p = pose(0, 0),
    pickup = [pass[o.desk], -0.24]
  p.item = 'cup'
  p.angle = pi / 2
  const out = [4.97, -0.24],
    lane = [4.97, 6.04]
  if (seat >= 0) {
    const chair = chairs[seat],
      access = chair[1] + 1.28,
      approach = [chair[0], access]
    p.angle = seat % 2 ? -pi / 2 : pi / 2
    if (t < g + 10)
      return path(
        p,
        t,
        g,
        g + 10,
        pickup,
        out,
        [out[0], access],
        approach,
        chair,
      )
    if (t < leave + 2) {
      p.x = chair[0]
      p.z = chair[1]
      p.sit = smooth(t - g - 11) * (1 - smooth(t - leave))
      p.push =
        smooth((t - g - 9) / 1.6) * (1 - smooth(t - g - 11)) +
        smooth(t - leave) * (1 - smooth(t - leave - 1))
      p.x += p.push * (seat % 2 ? 1 : -1) * 0.19
      p.motion =
        p.sit < 0.9
          ? 'pay'
          : id === 1 && t < g + 24
            ? 'coffee'
            : seat === 2 && Math.sin(t * 0.23) > 0.1
              ? 'type'
              : Math.cos(t * 0.45 + id) > 0.35
                ? 'talk'
                : 'coffee'
      if (p.motion === 'type') p.item = ''
      return p
    }
    p.item = ''
    return path(
      p,
      t,
      leave + 2,
      o.exit,
      chair,
      approach,
      [out[0], access],
      lane,
      [-8.16, 6.04],
      [-8.16, 3.24],
      [-10.42, 3.24],
      [-10.42, 6.45],
    )
  }
  return path(
    p,
    t,
    g,
    o.exit,
    pickup,
    out,
    lane,
    [-8.16, 6.04],
    [-8.16, 3.24],
    [-10.42, 3.24],
    [-10.42, 6.45],
  )
}

export function worker(name, s, config) {
  const t = s.t,
    opening = t < 0 ? t + 600 : 100
  let p = pose(0, 0)
  if (name === 'Juliana') {
    const r = (opening < 50 ? opening : t + 600) % 28
    p = pose(8, -3.28, pi / 2, 'type')
    if (r >= 2.55 && r < 14) p.item = 'box'
    if (r >= 3 && r < 15) {
      p.angle = pi
      path(p, r, 3, 11, [8, -3.28], [6.55, -3.28], [6.55, -4.61], [4.84, -4.61])
    }
    if (r >= 15)
      path(
        p,
        r,
        15,
        23,
        [4.84, -4.61],
        [6.55, -4.61],
        [6.55, -3.28],
        [8, -3.28],
      )
    return p
  }
  if (name === 'Bruno') {
    p = pose(
      -7.44,
      -2.3,
      t > 1389 ? 2.2 : 1.4,
      t >= 1337 || t < 0 ? 'talk' : 'wait',
    )
    if (t < 0)
      return path(p, opening, 0, 6, [-7.74, 1.1], [-7.74, -2.3], [-7.44, -2.3])
    if (t >= 1337 && t < 1358)
      return path(p, t, 1337, 1342, [-7.44, -2.3], [-6.48, -2.96])
    if (t >= 1358) return path(p, t, 1358, 1361, [-6.48, -2.96], [-7.44, -2.3])
    return p
  }
  if (name === 'Mariana') {
    p = pose(-6.25, -4.6, pi, 'type')
    if (t < 1320) return p
    p.item = 'tablet'
    p.motion = 'read'
    p.angle = 0
    if (t < 1340)
      return path(
        p,
        t,
        1322,
        1338,
        [-6.25, -4.6],
        [-4.64, -3.62],
        [-2.9, -3.6],
        [-3.6, -2.95],
        [-5.49, -2.95],
      )
    p.motion = 'point'
    p.angle = t < 1356 ? -1.56 : 0
    if (t < 1361) return path(p, t, 1340, 1341, [-5.49, -2.95], [-5.49, -2.95])
    if (t < 1370) {
      p.angle = pi * 0.76
      return path(
        p,
        t,
        1361,
        1364,
        [-5.49, -2.95],
        [-2.6, -3.03],
        [-1.35, -3.55],
      )
    }
    if (t < 1381) {
      p.angle = 0.74
      return path(p, t, 1370, 1373, [-1.35, -3.55], [0.98, -2.56])
    }
    p.angle = -1.2
    p.motion = t >= 1900 ? 'talk' : 'read'
    return path(p, t, 1381, 1389, [0.98, -2.56], [-2.5, -2.95], [-6.46, -3.17])
  }
  if (
    name === 'Pedro' &&
    !(t >= start - 8 && (config.cash === 2 || config.out === 2))
  ) {
    return pose(-3.7, -4.62, pi, 'type')
  }
  if (name === 'Fernanda' || (name === 'Pedro' && config.cash === 2)) {
    const i = Number(name === 'Pedro'),
      o = s.cashiers[i]?.current
    p = pose(
      pos[i],
      -1.91,
      0,
      o ? (t < o.b + 4 ? 'talk' : t < o.c - 3 ? 'type' : 'pay') : 'wait',
    )
    if (o && t >= o.c - 2 && t < o.c - 1) p.item = 'slip'
    if (i)
      return path(p, t, start - 8, start - 2, [-3.7, -4.62], [-3.55, -1.91])
    return path(p, opening, 0, 6, [-7.53, -1.7], [-5.35, -1.91])
  }
  if (name === 'Lucas' || name === 'Pedro') {
    const i = Number(name === 'Pedro'),
      o = s.delivery[i]?.current
    p = pose(pass[i], -1.91, 0, 'wait')
    if (o) {
      let r = t - o.f
      p.angle = pi * (1 - smooth((r - 1) / 2))
      p.motion = r < 3 ? 'type' : r < 7 ? 'talk' : 'pay'
      if (r >= 1 && (r < 6 || r >= 8.1)) p.item = 'cup'
    } else {
      const next = s.all.find((o) => o.desk === i && o.f > t)
      p.angle = next ? pi * smooth(1 - (next.f - t) / 2) : 0
      p.motion = Math.sin(t) > 0.45 ? 'worry' : 'wait'
    }
    if (i)
      return path(
        p,
        t,
        start - 8,
        start,
        [-3.7, -4.62],
        [-3.7, -3.35],
        [4, -3.35],
        [4, -1.91],
      )
    return path(p, opening, 0, 7, [5.77, -2.1], [2.4, -1.91])
  }
  const i = Number(name === 'Rafael'),
    x = espresso[i]
  if (i && (!config.brew || config.brew === 1 || t < start - 8))
    return pose(3.65, -4.68, pi, 'type')
  const o = s.machines[i]?.current
  p = pose(x - 0.47, -4.62, 2.72, 'type')
  if (i && t < start) {
    p.motion = 'pay'
    return path(p, t, start - 8, start - 1, [3.65, -4.68], [2.38, -4.62])
  }
  if (!o) return p
  const r = t - o.d
  if (r < 2) {
    p.item = 'empty'
    p.angle = 2.15
  } else if (r < 5) {
    p.item = 'filter'
    p.angle = -2.63
  } else if (r < 7) {
    p.item = 'filter'
    p.angle = 2.64
  } else if (r < 21) {
    p.motion = r < 9 ? 'pay' : 'wait'
    p.angle = 2.54
  } else if (r < 24) {
    p.item = 'milk'
    p.motion = 'pay'
  } else {
    const here = [x - 0.47, -4.62],
      there = [pass[o.desk], -2.84]
    if (r < 28.5) {
      p.item = 'cup'
      p.angle = 0
      path(p, r, 24, 28, here, there)
      if (p.motion !== 'walk') p.motion = 'pay'
    } else {
      path(p, r, 28.5, 30, there, here)
    }
  }
  return p
}
