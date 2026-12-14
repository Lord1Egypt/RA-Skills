import { stage } from './core/stage'
import { staff, names, story } from './learning/story'
import { quiz } from './learning/quiz'
import { icon } from './interface/icons'
import {
  base,
  presets,
  labels,
  simulate,
  snapshot,
  clock,
  duration,
  code,
  status,
  wait,
  dec,
  start,
  end,
} from './simulation/engine'
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)]
const put = (sel, v) => {
  const el = $(sel)
  if (el && el.innerHTML !== v) el.innerHTML = v
}
const asTime = (t) => code(Math.floor(t / 60)) + ':' + code(Math.floor(t % 60))
const pct = (v) => Math.round(v * 100) + '%'
const list = (rows) =>
  '<div class="list">' +
  rows
    .map(([a, b]) => '<div><span>' + a + '</span><b>' + b + '</b></div>')
    .join('') +
  '</div>'
const note = (a, b) => '<div class="note"><b>' + a + '</b>' + b + '</div>'
const choice = (k, v, label, active = false, cl = 'opt') =>
  '<button class="' +
  cl +
  (active ? ' active' : '') +
  '" data-' +
  k +
  '="' +
  v +
  '">' +
  label +
  '</button>'
const match = (a, b) => Object.keys(base).every((k) => a[k] === b[k])
const modelName = (c) =>
  labels[presets.findIndex((p) => match({ ...c, rate: 3 }, p))] ||
  c.cash + ' cx · ' + c.brew + ' máq · ' + c.out + ' ent'
let step = 0,
  t = 0,
  mode = 'auto',
  tab = 'lesson',
  selected = null,
  orderId = null,
  playing = false,
  reading = false,
  showNames = false,
  dirty = true,
  world
let config = { ...base },
  sim = simulate(),
  s = snapshot(sim, -600),
  prediction = -1,
  answers = [],
  exam = false
const tested = new Set(),
  results = new Map()
const canvas = $('canvas'),
  content = $('#content'),
  timeline = $('#timeline')
$$('[data-i]').forEach((el) => (el.innerHTML = icon(el.dataset.i)))
$$('button[title]').forEach((el) => el.setAttribute('aria-label', el.title))
$('#chapters').innerHTML = story
  .map(
    (o, j) =>
      '<option value="' +
      j +
      '" title="' +
      o.title +
      '">Cena ' +
      code(j + 1) +
      '</option>',
  )
  .join('')
function setMode(m) {
  mode = m
  canvas.dataset.pan =
    m === 'free' && canvas.dataset.explicit === 'sim' ? 'sim' : 'não'
  if (m !== 'free') canvas.dataset.explicit = 'não'
  $('#mode').value = m
  $('#free').classList.toggle('active', canvas.dataset.pan === 'sim')
  dirty = true
}
function pause(run) {
  playing = run
  $('#play').innerHTML = icon(run ? 'pause' : 'play')
  $('#play').title = run ? 'Pausar' : 'Reproduzir'
  $('#play').setAttribute('aria-label', $('#play').title)
  dirty = true
}
function navigate(i, run = playing) {
  const keep =
    i === step + 1 && i < 4 && step > 0 && ['order', 'person'].includes(mode)
  const previousMode = mode,
    previousTab = tab
  if (step === 8 && i !== 8 && parseFloat($('#speed').value) > 2)
    $('#speed').value = '1'
  step = Math.max(0, Math.min(9, i))
  t = 0
  sim = simulate(step >= 8 ? config : base)
  if (!keep) {
    selected = null
    orderId = null
  }
  exam = false
  timeline.max = story[step].seconds
  $('#total').textContent = asTime(+timeline.max)
  $('#chapters').value = step
  $('#previous').disabled = $('#back').disabled = !step
  $('#forward').disabled = step === 9
  $('#next').innerHTML =
    step === 9
      ? 'Questões'
      : step === 8
        ? 'Resultados ' + icon('right')
        : 'Próxima ' + icon('right')
  setMode(keep ? previousMode : 'auto')
  pause(run && step !== 8)
  refresh()
  setTab(keep ? previousTab : 'lesson', step >= 6)
}
function refresh() {
  s = snapshot(sim, story[step].start + t, step >= 8)
  timeline.value = t
  $('#elapsed').textContent = asTime(t)
  $('#clock').textContent = clock(s.t)
  if (step === 8 && t >= +timeline.max && !tested.has(JSON.stringify(config))) {
    tested.add(JSON.stringify(config))
    if (tab === 'lesson') renderPanel()
  }
  const vals = [
    ['Fila do preparo', s.waiting.length],
    ['Em preparo', s.active],
    [step >= 8 ? 'No teste' : 'Entregues', step >= 8 ? s.count : s.served],
    ['Vazão / min', dec(s.rate)],
  ]
  put(
    '#stats',
    vals
      .map(([k, v], i) =>
        choice(
          'metric',
          i,
          '<small>' + k + '</small><b>' + v + '</b>',
          false,
          '',
        ),
      )
      .join(''),
  )
}
function setTab(k, open = true) {
  tab = k
  if (open) panel(true)
  $$('nav button').forEach((el) =>
    el.classList.toggle('active', el.dataset.tab === tab),
  )
  renderPanel()
  content.scrollTop = 0
  dirty = true
}
function panel(open) {
  $('#panel').hidden = !open
  $('#open').hidden = open
  dirty = true
}
function pick(q) {
  selected = q
  orderId = s.all.find((o) => o.name === q.person)?.id
  if (q.person) setMode('person')
  else if (q.point) {
    setMode('free')
    world?.focus(q.point, 6.42, q.key.startsWith('mac') ? 35 : 26)
  } else if (q.key.startsWith('mac')) {
    setMode('free')
    world?.focus([q.key.endsWith('1') ? 2.85 : 0.2, -5], 5.3, 37)
  } else setMode(q.key.replace(/[01]$/, ''))
  setTab('inspect')
}
function inspect() {
  const q = selected
  if (!q) return ''
  if (q.person) {
    const o = s.all.find((o) => o.name === q.person)
    return (
      '<h2>' +
      q.person +
      '</h2>' +
      (o
        ? list([
            ['Pedido', '#' + code(o.id)],
            ['Chegada', clock(o.a)],
            ['Produto', 'Expresso'],
            ['Estado', s.t >= o.exit ? 'Já saiu' : status(o, s.t)],
            ['Espera em filas', duration(wait(o, s.t))],
            ['Tempo total', duration(Math.min(s.t, o.g) - o.a)],
          ]) +
          choice(
            'follow',
            o.id,
            'Seguir pedido ' + code(o.id),
            mode === 'order',
          ) +
          choice('person', o.name, 'Seguir ' + o.name, mode === 'person')
        : staff[q.person]
          ? '<div class="pill">' +
            staff[q.person][0] +
            '</div><p>' +
            staff[q.person][1] +
            '</p>'
          : '<p>Cliente fora desta cena.</p>')
    )
  }
  const key = q.key,
    kind = key.slice(0, -1),
    i = +key.slice(-1)
  let codeInfo = {
    pos: [
      s.cashiers,
      4,
      'Aguardando caixa',
      s.all.filter((o) => o.a + 10 <= s.t && s.t < o.b).length,
    ],
    mac: [s.machines, 2, 'Aguardando preparo', s.waiting.length],
    out: [
      s.delivery,
      6,
      'Aguardando entrega',
      s.all.filter((o) => o.e <= s.t && s.t < o.f).length,
    ],
  }[kind]
  const info = {
    door: 'O pico traz três clientes por minuto. A entrada permite passagem contínua neste modelo.',
    office:
      'Mariana acompanha o fluxo e os tempos do processo. Abra a aba Indicadores.',
    stock:
      'Juliana repõe os insumos. Neste exercício há grãos e leite suficientes para todos os pedidos.',
    sweets:
      'Os doces ilustram o salão. Cada comanda da simulação contém somente um expresso.',
    tickets:
      s.waiting.length +
      ' pedidos aguardam o início do preparo. Cada papel representa uma comanda.',
    lounge: 'O tempo de consumo depois da entrega fica fora do lead time.',
    mill0: 'A moagem está incluída no ciclo de 30 segundos de Ana.',
    mill1: 'O segundo conjunto de preparo inclui um moedor para Rafael.',
  }
  if (!codeInfo) return '<h2>' + q.title + '</h2><p>' + info[key] + '</p>'
  const [station, max, label, n] = codeInfo,
    m = station[i],
    o = m?.current
  return (
    '<h2>' +
    q.title +
    '</h2>' +
    list([
      ['Estado', m ? (o ? 'Em serviço' : 'Livre') : 'Inativo'],
      ['Capacidade nominal', max + '/min'],
      ['Utilização', m ? pct(m.use) : '—'],
      ['Pedido', o ? '#' + code(o.id) : '—'],
      ['Restante', o ? Math.ceil(m.left) + ' s' : '—'],
      [label, n],
    ]) +
    (o ? choice('follow', o.id, 'Seguir pedido ' + code(o.id)) : '')
  )
}
function directory() {
  return (
    '<h3>Setores e equipamentos</h3><div class="row">' +
    [
      ['door', 'Entrada'],
      ['pos0', 'Caixa 1'],
      ['pos1', 'Caixa 2'],
      ['mac0', 'Máquina 1'],
      ['mac1', 'Máquina 2'],
      ['out0', 'Entrega 1'],
      ['out1', 'Entrega 2'],
      ['lounge', 'Salão'],
    ]
      .map(([k, v]) => choice('station', k, v, k === selected?.key, ''))
      .join('') +
    '</div><h3>Equipe</h3>' +
    names
      .map((n) =>
        choice(
          'person',
          n,
          n + '<small>' + staff[n][0] + '</small>',
          selected?.person === n,
          'who',
        ),
      )
      .join('') +
    '<h3>Clientes na loja</h3>' +
    s.all
      .filter((o) => s.t < o.exit)
      .map((o) =>
        choice(
          'person',
          o.name,
          code(o.id) + ' · ' + o.name + '<small>' + status(o, s.t) + '</small>',
          selected?.person === o.name,
          'who',
        ),
      )
      .join('')
  )
}
function kpi() {
  return (
    '<h2>Desde a abertura</h2>' +
    list([
      ['Chegadas', s.all.length],
      ['Pedidos recebidos no caixa', s.paid],
      ['Na fila do preparo', s.waiting.length],
      ['Em preparação', s.active],
      ['Clientes atendidos', s.served],
      ['Em andamento (WIP)', s.wip],
    ]) +
    '<h3>' +
    (step >= 8 ? 'Janela do teste' : 'Desde as 8h') +
    ' · ' +
    asTime(s.elapsed) +
    '</h3>' +
    list([
      ['Entregues na janela', s.count],
      ['Espera média em filas', duration(s.wait)],
      ['Tempo médio total', duration(s.lead)],
      ['Vazão observada', dec(s.rate) + '/min'],
      ['Capacidade do processo', s.cap + '/min'],
      ...s.cashiers.map((m, i) => ['Uso do caixa ' + (i + 1), pct(m.use)]),
      ...s.machines.map((m, i) => ['Uso da máquina ' + (i + 1), pct(m.use)]),
      ...s.delivery.map((m, i) => ['Uso da entrega ' + (i + 1), pct(m.use)]),
    ]) +
    '<p>As médias incluem o percurso completo de quem recebeu o café na janela. A utilização mede a parcela do intervalo em que cada recurso ficou ocupado.</p>'
  )
}
function comparisons() {
  const rows = presets.map((p) => ({ ...p, rate: config.rate }))
  for (const k of [...tested, JSON.stringify(config)]) {
    const c = JSON.parse(k)
    if (c.rate === config.rate && !rows.some((r) => match(r, c))) rows.push(c)
  }
  const scores = rows.map((c) => {
    const k = JSON.stringify(c)
    if (!results.has(k)) results.set(k, snapshot(simulate(c), end, true))
    return results.get(k)
  })
  return (
    '<h3>Comparação · ' +
    config.rate +
    ' chegadas/min</h3><small>Das 08:23 às 08:32 · fila inicial de ' +
    snapshot(sim, start - 0.001).waiting.length +
    ' pedidos</small><table><thead><tr><th>Cenário</th><th>Fila final</th><th>Saídas</th><th>Espera</th></tr></thead><tbody>' +
    scores
      .map(
        (r, i) =>
          '<tr class="' +
          (match(rows[i], config) ? 'current' : '') +
          '"><td>' +
          modelName(rows[i]) +
          (tested.has(JSON.stringify(rows[i])) ? ' ✓' : '') +
          '</td><td>' +
          r.waiting.length +
          '</td><td>' +
          r.count +
          '</td><td>' +
          Math.round(r.wait) +
          ' s</td></tr>',
      )
      .join('') +
    '</tbody></table><small>✓ Teste percorrido até o fim. As demais linhas são projeções do mesmo motor.</small><details><summary>Vazão, uso e tempo total</summary><table><tr><th>Cenário</th><th>Por min</th><th>Uso¹</th><th>Total²</th></tr>' +
    scores
      .map(
        (r, i) =>
          '<tr><td>' +
          modelName(rows[i]) +
          '</td><td>' +
          dec(r.rate) +
          '</td><td>' +
          pct(r.use) +
          '</td><td>' +
          Math.round(r.lead) +
          ' s</td></tr>',
      )
      .join('') +
    '</table><small>¹ Média das máquinas. ² Tempo médio da chegada à entrega.</small></details>'
  )
}
function lab() {
  return (
    presets
      .map((c, i) =>
        choice(
          'test',
          i,
          '<i>' + ['•', 'A', 'B', 'C'][i] + '</i> ' + labels[i],
          match({ ...config, rate: 3 }, c),
        ),
      )
      .join('') +
    '<div class="params">' +
    [
      ['cash', 'Caixas', [1, 2]],
      ['brew', 'Máquinas', [1, 2]],
      ['rate', 'Chegadas/min', [2, 3, 4]],
    ]
      .map(
        ([k, v, opts]) =>
          '<label>' +
          v +
          '<select class="field" data-config="' +
          k +
          '">' +
          opts
            .map(
              (n) =>
                '<option ' +
                (config[k] === n ? 'selected' : '') +
                '>' +
                n +
                '</option>',
            )
            .join('') +
          '</select></label>',
      )
      .join('') +
    '</div><div id="live"></div>' +
    choice('repeat', 1, 'Reiniciar experimento', false, 'primary wide') +
    '<details><summary>Comparar cenários</summary>' +
    comparisons() +
    '</details>'
  )
}
function questions() {
  return (
    '<div class="kicker">Questões autorais</div><h2>Teste sua decisão</h2><div class="pill">' +
    quiz.filter((q, i) => answers[i] === q[2]).length +
    ' de ' +
    quiz.length +
    ' acertos</div>' +
    quiz
      .map(
        ([q, opts, key, why, j], i) =>
          '<h3>' +
          (i + 1) +
          '. ' +
          q +
          '</h3>' +
          opts
            .map((a, k) =>
              choice(
                'answer',
                i + '-' + k,
                a,
                false,
                'opt ' + (answers[i] === k ? (k === key ? 'yes' : 'no') : ''),
              ),
            )
            .join('') +
          (answers[i] != null
            ? '<div class="reply ' +
              (answers[i] === key ? 'yes' : 'no') +
              '"><b>' +
              (answers[i] === key ? 'Correto.' : 'Revise a escolha.') +
              '</b> ' +
              why +
              choice('scene', j, 'Rever cena ' + (j + 1)) +
              '</div>'
            : ''),
      )
      .join('') +
    choice('again', 1, 'Refazer questões', false, 'primary wide')
  )
}
function renderPanel() {
  const scene = story[step]
  let html =
    '<div class="kicker">Cena ' +
    code(step + 1) +
    ' de 10</div><div class="dots">' +
    story
      .map(
        (a, i) =>
          '<button title="' +
          a.title +
          '" data-scene="' +
          i +
          '" class="' +
          (step === i ? 'now' : i < step ? 'done' : '') +
          '"></button>',
      )
      .join('') +
    '</div><div class="pill">' +
    scene.topic +
    '</div><h1>' +
    scene.title +
    '</h1><p>' +
    scene.text +
    '</p>'
  if (step === 6)
    html +=
      [
        'Entrada dos clientes',
        'Atendimento no caixa',
        'Preparação do café',
        'Entrega dos pedidos',
      ]
        .map((a, i) =>
          choice('guess', i, '<i>' + 'ABCD'[i] + '</i> ' + a, i === prediction),
        )
        .join('') +
      (prediction >= 0
        ? '<div class="call">Hipótese registrada. Avance para conferir as medições.</div>'
        : '')
  if (step === 8) html += lab()
  else if (step === 9)
    html +=
      comparisons() +
      '<div class="call">Reforçar o caixa ou a entrega não muda o limite de 2 cafés por minuto. Com Rafael e a segunda máquina, o preparo chega a 4 por minuto. ' +
      (config.rate === 4
        ? 'A procura de 4 por minuto consome toda a capacidade e deixa a fila sem folga para diminuir.'
        : 'A capacidade que sobra permite reduzir a fila e depois acompanhar a demanda.') +
      '</div>' +
      choice('exam', 1, 'Responder às questões', false, 'primary wide')
  else html += '<div id="live"></div>'
  html += note(step === 0 ? 'Para observar' : 'Pense no processo', scene.tip)
  if (!step)
    html +=
      '<h3>Explore a cafeteria</h3><small>Arraste para girar. Use a roda ou a pinça para aproximar. Clique em pessoas e equipamentos. Para deslocar, use Shift ao arrastar ou ative Exploração livre.</small>'
  if (step === 0)
    html +=
      '<details><summary>Sobre o modelo</summary><small>Caso e parâmetros fictícios. Cada cliente pede um expresso. O relógio salta entre recortes da manhã. Os eventos intermediários também entram nos cálculos.</small></details>'
  if (scene.lines.length)
    html +=
      '<details><summary>Diálogos da cena</summary>' +
      scene.lines
        .map((l) => '<p><b>' + l[2] + '</b> · ' + l[3] + '</p>')
        .join('') +
      '</details>'
  if (step === 9 && exam) html = questions()
  if (tab === 'kpi') html = '<div id="measures"></div>'
  if (tab === 'inspect')
    html =
      '<div id="detail"></div>' +
      choice('tab', 'lesson', 'Voltar à aula', false, 'primary wide') +
      '<div id="directory"></div>'
  content.innerHTML = html
  live()
}
function live() {
  if (tab === 'kpi') put('#measures', kpi())
  else if (tab === 'inspect') {
    put('#detail', inspect())
    put('#directory', directory())
  } else if ($('#live')) {
    const r = s.machines[0]
    const parts = [
      '',
      '',
      r.current
        ? 'Máquina 1 · ' + Math.ceil(r.left) + ' s restantes'
        : 'Ciclo finalizado',
      s.t >= 65
        ? 'Entregue em ' + duration(s.all[0].g - s.all[0].a)
        : 'Tempo transcorrido · ' + duration(s.t),
      'Fila do preparo · ' + s.waiting.length,
      'WIP · ' + s.wip + ' pedidos',
      '',
      t < 8
        ? 'Caixa · 4 por minuto'
        : t < 16
          ? 'Preparo · 2 por minuto'
          : (prediction >= 0
              ? prediction === 2
                ? 'Você acertou. '
                : 'Revise a hipótese. '
              : '') +
            'Com capacidades de 4, 2 e 6 por minuto, o preparo é o gargalo.',
    ]
    let v = parts[step]
    if (step === 8)
      v =
        s.t < start
          ? 'Montagem · ' + Math.ceil(start - s.t) + ' s'
          : list([
              ['Fila atual', s.waiting.length],
              ['Saídas no teste', s.count],
              ['Espera média', duration(s.wait)],
              ['Capacidade', s.cap + '/min'],
            ]) +
            (config.brew === 2
              ? 'Ana e Rafael dividem o preparo.'
              : config.cash === 2
                ? 'Pedro dobra a capacidade do caixa. O preparo segue em 2 por minuto.'
                : config.out === 2
                  ? 'Com Pedro na retirada, a capacidade de entrega dobra. O preparo segue em 2 por minuto.'
                  : 'Uma máquina atende até 2 por minuto.')
    put('#live', v ? '<div class="call">' + v + '</div>' : '')
  }
}
function experiment(c) {
  config = { ...c }
  if (config.cash === 2 && config.out === 2) config.out = 1
  navigate(8, false)
  if (parseFloat($('#speed').value) < 2) $('#speed').value = '4×'
  pause(true)
}
function readingMode(on) {
  reading = on
  document.body.classList.toggle('reading', on)
  $('#reading').hidden = !on
  $('#read').classList.toggle('active', on)
  dirty = true
}
function clean(v) {
  document.body.classList.toggle('clean', v)
  $('#show').hidden = !v
  dirty = true
}
function toggle() {
  if (t >= +timeline.max) t = 0
  pause(!playing)
  refresh()
}
document.addEventListener('click', (e) => {
  const el = e.target.closest('button')
  if (!el) return
  const d = el.dataset
  if (d.tab) return setTab(d.tab)
  if (d.scene != null) return navigate(+d.scene)
  if (d.test != null)
    return experiment({ ...presets[d.test], rate: config.rate })
  if (d.repeat) return experiment(config)
  if (d.station) return pick({ title: el.textContent, key: d.station })
  if (d.person)
    return pick({ title: d.person, key: 'person', person: d.person })
  if (d.follow) {
    const o = s.all.find((o) => o.id === +d.follow)
    if (o) {
      pick({ title: o.name, key: 'person', person: o.name })
      orderId = o.id
      setMode('order')
      live()
    }
    return
  }
  if (d.guess != null) {
    prediction = +d.guess
    renderPanel()
    return
  }
  if (d.metric != null) {
    setTab('kpi')
    if (d.metric === '0') setMode('queue')
    return
  }
  if (d.answer) {
    let [i, k] = d.answer.split('-').map(Number)
    answers[i] = k
    const scroll = content.scrollTop
    renderPanel()
    content.scrollTop = scroll
    return
  }
  if (d.again) {
    answers = []
    setTab('lesson')
    return
  }
  if (d.exam || (el.id === 'next' && step === 9)) {
    exam = true
    pause(false)
    setTab('lesson')
    return
  }
  switch (el.id) {
    case 'play':
      toggle()
      break
    case 'next':
    case 'forward':
      navigate(step + 1, playing || step === 6)
      break
    case 'back':
    case 'previous':
      navigate(step - 1)
      break
    case 'reset':
      t = 0
      pause(false)
      refresh()
      live()
      setMode('auto')
      break
    case 'tags':
      showNames = !showNames
      el.classList.toggle('active', showNames)
      break
    case 'free':
      canvas.dataset.explicit = canvas.dataset.pan === 'sim' ? 'não' : 'sim'
      setMode('free')
      break
    case 'open':
      panel(true)
      break
    case 'collapse':
      panel(false)
      break
    case 'home':
      setMode('overview')
      break
    case 'rotate':
      world?.rotate(45)
      break
    case 'minus':
      world?.zoom(1.24)
      break
    case 'plus':
      world?.zoom(0.8)
      break
    case 'read':
      if (world) readingMode(!reading)
      break
    case 'screen':
      if (document.fullscreenElement) document.exitFullscreen()
      else if (document.documentElement.requestFullscreen)
        document.documentElement.requestFullscreen().catch(() => clean(true))
      else clean(true)
      break
    case 'hide':
      clean(true)
      break
    case 'show':
      clean(false)
      break
  }
  dirty = true
})
$('#chapters').onchange = (e) => navigate(+e.target.value)
$('#mode').onchange = (e) => {
  canvas.dataset.explicit = 'sim'
  setMode(e.target.value)
}
content.onchange = (e) => {
  if (e.target.dataset.config)
    experiment({ ...config, [e.target.dataset.config]: +e.target.value })
}
timeline.oninput = () => {
  t = +timeline.value
  pause(false)
  refresh()
  live()
}
document.onkeydown = (e) => {
  if (e.key === 'Escape') clean(false)
  if (e.target.matches('button,select,input')) return
  if (e.code === 'Space') {
    e.preventDefault()
    toggle()
  }
  if (e.key === 'ArrowRight') navigate(step + 1)
  if (e.key === 'ArrowLeft') navigate(step - 1)
}
const annotations = $('#annotations')
function overlay(res, line) {
  const w = annotations.clientWidth,
    h = annotations.clientHeight,
    used = []
  let i = 0
  const pin = (point, html, cl = 'badge', priority = false) => {
    if (!point || point.x < 0 || point.x > w || point.y > h + 50 || point.y < 0)
      return
    let el = annotations.children[i]
    if (!el) {
      el = document.createElement('div')
      annotations.append(el)
    }
    el.className = cl
    if (el.innerHTML !== html) el.innerHTML = html
    const a = el.offsetWidth,
      b = el.offsetHeight,
      x = Math.max(3, Math.min(w - a - 3, point.x - a / 2))
    let y = Math.max(3, point.y - b - 8)
    for (
      let j = 0;
      j < 4 &&
      used.some(
        (r) =>
          x < r.x + r.a + 3 &&
          x + a + 3 > r.x &&
          y < r.y + r.b + 3 &&
          y + b + 3 > r.y,
      );
      j++
    )
      y -= b + 5
    if (y < 0 && !priority) return
    el.style.left = x + 'px'
    el.style.top = y + 'px'
    el.style.setProperty(
      '--tail',
      Math.max(3, Math.min(point.x - x - 9, a - 21)) + 'px',
    )
    used.push({ x, y, a, b })
    i++
  }
  const head = (n) => res.heads.find((p) => p.name === n)
  if (line)
    pin(
      head(line[2]),
      '<strong>' + line[2] + '</strong>' + line[3],
      'speech',
      true,
    )
  if (step === 7) {
    if (t < 8) pin(res.project(-5.35, 1.88, -1.1), '4 pedidos/min', 'badge hot')
    else if (t < 16)
      pin(res.project(0.27, 2.45, -5.55), '2 cafés/min', 'badge hot')
    else pin(res.project(2.36, 1.93, -1.09), '6 entregas/min', 'badge hot')
  }
  if (
    step === 2 ||
    mode === 'mac' ||
    (step === 8 && t < 18) ||
    mode === 'order'
  )
    s.machines.forEach((m, i) => {
      if (m.current)
        pin(
          res.project(0.2 + 2.65 * i, 2.35, -5.56),
          '#' + code(m.current.id) + ' · ' + Math.ceil(m.left) + ' s',
          'badge hot',
        )
    })
  if (step >= 4 && s.waiting.length)
    pin(
      res.project(0.9, 1.76, -1.16),
      s.waiting.length + ' na fila',
      'badge hot',
    )
  if (selected?.person || step === 1 || step === 3) {
    const name = selected?.person || 'Camila'
    if (name !== line?.[2])
      pin(head(name), name + (orderId ? ' · #' + code(orderId) : ''))
  }
  if (showNames)
    for (const n of names)
      if (n !== line?.[2] && n !== selected?.person)
        pin(head(n), n + '<small>' + staff[n][0] + '</small>')
  while (annotations.children.length > i) annotations.lastChild.remove()
}
try {
  world = stage(canvas, pick, () => setMode('free'), $('#tooltip'))
} catch (e) {
  if (e.message !== 'WebGL2') console.error(e)
  readingMode(true)
  $('#read').disabled = true
}
new ResizeObserver(() => (dirty = true)).observe(canvas)
let last = 0,
  lastPanel = -1
function loop(now) {
  const dt = Math.min(0.18, (now - last) * 0.001)
  last = now
  if (playing) {
    t += dt * parseFloat($('#speed').value)
    if (t >= +timeline.max) {
      if ([6, 8, 9].includes(step)) {
        t = +timeline.max
        pause(false)
        if (step === 8) refresh()
        if (step === 6) setTab('lesson')
      } else navigate(step + 1, true)
    }
  }
  if (playing || dirty) {
    const update = dirty
    dirty = false
    refresh()
    const shot = story[step],
      line = shot.lines.find((l) => t >= l[0] && t < l[1])
    if (update || now - lastPanel > 180) {
      live()
      lastPanel = now
    }
    if (reading) {
      put(
        '#reading',
        '<article><div class="kicker">Modo de leitura · ' +
          clock(s.t) +
          '</div><h1>' +
          shot.title +
          '</h1><p>' +
          shot.text +
          '</p>' +
          shot.lines
            .map(
              (l) =>
                '<blockquote><b>' + l[2] + '</b> · ' + l[3] + '</blockquote>',
            )
            .join('') +
          note(shot.topic, shot.tip) +
          kpi() +
          '</article>',
      )
    } else if (world) {
      const res = world.draw(
        {
          s,
          config: step >= 8 ? config : base,
          step,
          seconds: t,
          mode,
          selected,
          orderId,
          speaker: line?.[2],
        },
        dt,
      )
      overlay(res, line)
      if (res.moving && !playing) dirty = true
    }
  }
  requestAnimationFrame(loop)
}
navigate(0, !matchMedia('(prefers-reduced-motion: reduce)').matches)
requestAnimationFrame(loop)
