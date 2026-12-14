// Segundos a partir das 08h. Os calendários mantêm o serviço já iniciado.
import { start, end } from './time.js'
import { afterDelivery } from './movement.js'
export { start, end }
export const base = { cash: 1, brew: 1, out: 1, rate: 3 }
export const presets = [
  base,
  { ...base, cash: 2 },
  { ...base, out: 2 },
  { ...base, brew: 2 },
]
export const labels = [
  'Sem mudança',
  'Segundo caixa',
  'Dupla na entrega',
  'Segunda máquina',
]
export const names = [
  'Camila',
  'Davi',
  'Íris',
  'Henrique',
  'Cecília',
  'Jorge',
  'Laura',
  'Bento',
  'Cora',
  'Arthur',
  'Aline',
  'Hugo',
  'Letícia',
  'Edson',
  'Sofia',
  'Ivo',
  'Marta',
  'Daniel',
  'Júlia',
  'Saulo',
  'Lia',
  'Paulo',
  'Luana',
  'Otávio',
  'Bia',
  'José',
  'Mônica',
  'Murilo',
  'Talita',
  'Vitor',
  'Elisa',
  'João',
  'Mia',
  'Diego',
  'Teresa',
  'Jonas',
  'Sara',
  'Tiago',
  'Dora',
  'André',
  'Mara',
  'Igor',
  'Eva',
  'Guto',
  'Flávia',
  'Danilo',
  'Denise',
  'Renato',
  'Malu',
  'Luan',
  'Vera',
  'Will',
  'Lara',
  'Rui',
  'Clara',
  'Nilo',
  'Márcia',
  'Celso',
  'Alice',
  'César',
  'Estela',
  'Júlio',
  'Cátia',
  'Alan',
  'Raquel',
  'David',
  'Olga',
  'Carlos',
  'Vânia',
  'Brás',
  'Eliane',
  'Guilherme',
  'Bianca',
  'Hélio',
]
export const code = (n) => String(n).padStart(2, '0')
export const clock = (t) =>
  new Date((28800 + Math.floor(t)) * 1000).toISOString().slice(11, 19)
export const duration = (t) =>
  t == null
    ? '—'
    : t < 60
      ? Math.round(t) + ' s'
      : Math.floor(Math.round(t) / 60) +
        ' min ' +
        code(Math.round(t) % 60) +
        ' s'
export const dec = (v) => v.toFixed(1).replace('.', ',')
export const capacity = (c) => Math.min(4 * c.cash, 2 * c.brew, 6 * c.out)
export function simulate(config = base) {
  // Eventos determinísticos. Os serviços de cada estágio têm duração igual,
  // logo a próxima saída conserva a ordem dos inícios (inclusive empates).
  const arrivals = [0, 46, 96, 170, 270, 380, 510, 620, 715, 790, 833, 870]
  for (let t = 900; t < start; t += 20) arrivals.push(t)
  for (let t = start + 10; t <= end; t += 60 / config.rate) arrivals.push(t)
  function resource(n, seconds) {
    const free = n === 2 ? [0, start] : [0]
    let turn = 0
    return (ready) => {
      let begin = Math.max(ready, Math.min(...free))
      let i = free[turn] <= begin ? turn : free.findIndex((x) => x <= begin)
      free[i] = begin + seconds
      turn = n - 1 - i
      return [i, begin, free[i]]
    }
  }
  const cash = resource(config.cash, 15),
    brew = resource(config.brew, 30),
    out = resource(config.out, 10)
  const seats = [0, 0, 0, 0]
  const orders = arrivals.map((a, i) => {
    const [pos, b, c] = cash(a + 10),
      [mac, d, e] = brew(c),
      [desk, f, g] = out(e)
    let seat = seats.findIndex((free) => free <= g)
    // Há clientes que pedem para viagem.
    if (i % 5 === 4) seat = -1
    let leave = g + (seat < 0 ? 0 : 135 + (i % 3) * 26)
    if (seat >= 0) seats[seat] = leave + 14
    return {
      id: i + 1,
      name: names[i],
      a,
      b,
      c,
      d,
      e,
      f,
      g,
      pos,
      mac,
      desk,
      seat,
      leave,
      exit: leave + (seat < 0 ? 23 : 20),
    }
  })
  // A preferência no corredor é de quem vem da retirada. Os demais
  // terminam de consumir à mesa até existir uma janela livre para sair.
  const reserved = orders.filter((o) => o.seat < 0)
  for (const o of orders.filter((o) => o.seat >= 0)) {
    for (let attempt = 0; attempt < 60; attempt++) {
      const overlap = reserved.filter((v) => v.g < o.exit && v.exit > o.leave)
      let conflict = false
      for (let t = o.leave; t < o.exit && !conflict; t += 0.125) {
        const a = afterDelivery(o, t)
        conflict = overlap.some((v) => {
          if (t < v.g || t >= v.exit) return false
          const b = afterDelivery(v, t)
          return Math.hypot(a.x - b.x, a.z - b.z) < 0.76
        })
      }
      if (!conflict) break
      const offset = attempt % 2 ? attempt + 1 : -attempt - 1
      o.leave += offset
      o.exit += offset
    }
    reserved.push(o)
  }
  return { config, orders }
}
export const wait = (o, t) =>
  [
    [o.a + 10, o.b],
    [o.c, o.d],
    [o.e, o.f],
  ].reduce((v, [a, b]) => v + Math.max(0, Math.min(t, b) - a), 0)
export const status = (o, t) =>
  t < o.a
    ? 'A caminho'
    : t < o.a + 10
      ? 'Indo ao caixa'
      : t < o.b
        ? 'Fila do caixa'
        : t < o.c
          ? 'No caixa'
          : t < o.d
            ? 'Na fila do preparo'
            : t < o.e
              ? 'Em preparação'
              : t < o.f
                ? 'Pronto para entregar'
                : t < o.g
                  ? 'Na retirada'
                  : t < o.leave
                    ? 'No salão'
                    : 'Saindo'
export function snapshot(sim, t, lab = false) {
  const all = sim.orders.filter((o) => o.a <= t)
  const from = lab ? start : 0,
    elapsed = Math.max(0, t - from)
  const served = all.filter((o) => o.g <= t),
    sample = served.filter((o) => o.g > from)
  const mean = (fn) =>
    sample.length ? sample.reduce((v, o) => v + fn(o), 0) / sample.length : null
  const waiting = all.filter((o) => o.c <= t && o.d > t)
  function station(key, a, b, i) {
    const list = all.filter((o) => o[key] === i)
    const busy = list.reduce(
      (v, o) => v + Math.max(0, Math.min(t, o[b]) - Math.max(o[a], from)),
      0,
    )
    const current = list.find((o) => o[a] <= t && o[b] > t)
    return {
      current,
      left: current ? current[b] - t : 0,
      use: elapsed ? busy / elapsed : 0,
    }
  }
  const config = t < start ? base : sim.config
  const machines = Array.from({ length: config.brew }, (_, i) =>
    station('mac', 'd', 'e', i),
  )
  const cashiers = Array.from({ length: config.cash }, (_, i) =>
    station('pos', 'b', 'c', i),
  )
  const delivery = Array.from({ length: config.out }, (_, i) =>
    station('desk', 'f', 'g', i),
  )
  return {
    t,
    config,
    all,
    waiting,
    machines,
    cashiers,
    delivery,
    served: served.length,
    paid: all.filter((o) => o.c <= t).length,
    active: machines.filter((m) => m.current).length,
    wip: all.length - served.length,
    count: sample.length,
    elapsed,
    wait: mean((o) => wait(o, t)),
    lead: mean((o) => o.g - o.a),
    rate: elapsed ? (60 * sample.length) / elapsed : 0,
    cap: capacity(config),
    last: served.at(-1),
    use: machines.reduce((v, m) => v + m.use, 0) / machines.length,
  }
}
