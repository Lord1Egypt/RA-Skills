import theme from './lesson.json'
import { createWorld } from './world.js'
const $ = (sel) => document.querySelector(sel),
  by = (id) => $('#' + id)
function add(parent, type, text, fn) {
  const el = document.createElement(type)
  el.textContent = text
  if (fn) el.onclick = fn
  parent.append(el)
  return el
}
const { lessons, stations } = theme,
  dialog = $('dialog'),
  stage = by('stage')
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
let scene,
  idx = 0,
  alt = false,
  u = 0,
  playing = !reduced,
  auto = false,
  rate = 1,
  last = 0,
  s,
  dirty = true,
  reading
const lesson = () => lessons[Math.floor(idx / 3)]
const two = (n) => String(n).padStart(2, '0')
document.title = by('subject').textContent = theme.title
document.body.classList.toggle('board', theme.world === 'board')
function playback(value) {
  playing = value
  last = performance.now()
  by('play').textContent = value ? 'Ⅱ' : '▶'
  by('play').setAttribute('aria-label', value ? 'Pause' : 'Play')
}
function openPanel(title) {
  playback(false)
  const c = by('content')
  c.replaceChildren()
  add(c, 'h2', title)
  if (!dialog.open) dialog.showModal()
  dialog.scrollTop = 0
  return c
}
by('close').onclick = () => dialog.close()
function inspect(i) {
  const st = stations[i],
    c = openPanel(st.name)
  add(c, 'small', st.role)
  add(c, 'p', st.info)
}
function fallback() {
  scene = null
  stage.replaceChildren()
  const area = add(stage, 'div', '')
  area.id = 'reading'
  add(area, 'small', 'Reading mode • 3D unavailable')
  reading = add(area, 'p', '')
  stations.forEach((a, i) =>
    add(area, 'button', a.name + ' · ' + a.role, () => inspect(i)),
  )
  dirty = true
}
try {
  scene = createWorld(stage, theme, inspect)
  $('canvas').addEventListener('webglcontextlost', fallback)
} catch (e) {
  console.warn('3D unavailable', e)
  fallback()
}
for (const id of ['zoomIn', 'zoomOut', 'reset', 'focus']) {
  const button = by(id)
  if (button)
    button.onclick = () => {
      scene.control(id)
      dirty = true
      if (id === 'focus' || id === 'reset')
        by('focus').textContent =
          id === 'focus' && by('focus').textContent === 'Follow the action'
            ? 'Stop following'
            : 'Follow the action'
    }
}
stage.addEventListener('rotate', () => (dirty = true))
new ResizeObserver(() => (dirty = true)).observe(stage)
document.fonts.ready.then(() => (dirty = true))
const summary = () => [
  s.before.join(' · ') || 'empty',
  s.after.join(' · ') || 'empty',
]
function go(n, alternative = false) {
  if (n < 0 || n >= lessons.length * 3) return
  dialog.close()
  idx = n
  alt = alternative
  const l = lesson(),
    base = l.steps[idx % 3]
  s = alt ? { ...base, ...base.variant } : base
  by('count').textContent =
    (theme.world === 'office' ? '3D Office' : '3D Circuit Board') +
    '   /   Lesson ' +
    two(Math.floor(n / 3) + 1) +
    ' of ' +
    two(lessons.length)
  $('h1').textContent = l.title
  for (const id of ['text', 'event', 'line']) by(id).textContent = s[id]
  by('who').textContent = stations[s.speaker].name
  by('heading').textContent = s.title
  $('#tip p').textContent = s.tip
  by('tabs').replaceChildren()
  l.steps.forEach((_, i) =>
    add(by('tabs'), 'button', 'Step ' + (i + 1), () =>
      go(n - (n % 3) + i),
    ).setAttribute('aria-pressed', i === n % 3),
  )
  const ex = by('experiment')
  ex.replaceChildren()
  if (base.variant) {
    add(ex, 'small', 'Try it')
    const row = add(ex, 'div', '')
    ;[base.choice, base.variant.choice].forEach((label, i) =>
      add(row, 'button', label, () => go(n, !!i)).setAttribute(
        'aria-pressed',
        !!i === alt,
      ),
    )
  }
  $('aside').scrollTop = 0
  by('prev').disabled = !idx
  by('next').textContent =
    n === lessons.length * 3 - 1
      ? 'Take the quiz →'
      : n % 3 === 2
        ? 'Next lesson →'
        : 'Next step →'
  u = 0
  dirty = true
  playback(!reduced || auto)
  if (matchMedia('(max-width: 850px)').matches) window.scrollTo(0, 0)
}
by('wide').onclick = () => {
  const wide = document.body.classList.toggle('wide')
  by('wide').textContent = wide ? 'Guided lesson' : 'Expand scene'
  by('wide').setAttribute('aria-pressed', wide)
}
by('model').onclick = () => {
  const c = openPanel('Sources and assumptions')
  add(c, 'p', theme.model)
  theme.sources.forEach((t) => add(c, 'p', t))
}
by('detail').onclick = () => {
  const c = openPanel(s.title)
  add(c, 'p', s.detail)
  add(c, 'small', 'Before → after')
  add(c, 'p', summary().join(' → '))
  add(c, 'button', 'Take the quiz', quiz)
}
by('index').onclick = () => {
  const c = openPanel('Index')
  lessons.forEach((l, i) =>
    add(c, 'button', two(i + 1) + ' · ' + l.title, () => go(i * 3)),
  )
  stations.forEach((a, i) =>
    add(c, 'button', a.name + ' · ' + a.role, () => inspect(i)),
  )
}
function quiz() {
  const q = lesson().quiz,
    c = openPanel('Lesson quiz')
  add(c, 'p', q.ask)
  const choices = add(c, 'div', ''),
    feedback = add(c, 'p', '')
  q.options.forEach((x, i) =>
    add(choices, 'button', x, () => {
      for (const [j, b] of [...choices.children].entries())
        b.setAttribute('aria-pressed', j === i)
      feedback.textContent =
        (i === q.answer ? 'Correct. ' : 'Try again. ') + q.why
    }),
  )
  add(c, 'button', 'Review step ' + (q.review + 1), () =>
    go(idx - (idx % 3) + q.review),
  )
  if (Math.floor(idx / 3) + 1 < lessons.length)
    add(c, 'button', 'Next quiz →', () => {
      go(idx - (idx % 3) + 3)
      quiz()
    })
}
by('quiz').onclick = quiz
by('prev').onclick = () => go(idx - 1)
by('next').onclick = () =>
  idx + 1 === lessons.length * 3 ? quiz() : go(idx + 1)
by('play').onclick = () => {
  if (u >= 1) u = 0
  playback(!playing)
}
by('replay').onclick = () => {
  u = 0
  playback(true)
}
by('speed').onclick = () => {
  rate = rate === 1 ? 1.5 : rate === 1.5 ? 2 : 1
  by('speed').textContent = rate + '×'
}
by('auto').onclick = () => {
  auto = !auto
  by('auto').textContent = auto ? 'Auto' : 'Manual'
  by('auto').setAttribute('aria-pressed', auto)
  if (auto) {
    if (u === 1) u = 0
    playback(true)
  }
}
$('input').oninput = (e) => {
  playback(false)
  u = e.target.valueAsNumber / 1000
  dirty = true
}
document.addEventListener('keydown', (e) => {
  if (
    dialog.open ||
    e.target.matches('input') ||
    e.metaKey ||
    e.ctrlKey ||
    e.altKey
  )
    return
  if (e.key === 'ArrowRight') by('next').click()
  if (e.key === 'ArrowLeft') by('prev').click()
  if (e.code === 'Space' && !e.target.matches('button')) {
    e.preventDefault()
    by('play').click()
  }
})
document.addEventListener('visibilitychange', () => {
  last = performance.now()
})
function frame(now) {
  if (playing) {
    u = Math.min(
      1,
      u + (Math.max(0, Math.min(0.15, (now - last) / 1000)) * rate) / 10,
    )
    if (u === 1) {
      if (auto && idx < lessons.length * 3 - 1) go(idx + 1)
      else {
        playback(false)
        if (auto) by('auto').click()
      }
    }
    dirty = true
  }
  last = now
  if (dirty) {
    dirty = false
    $('input').value = String(Math.floor(u * 1000))
    by('time').textContent = '0:' + two(Math.floor(u * 10)) + ' / 0:10'
    if (scene) scene.draw(s, u)
    else {
      const names = [...stations.map((a) => a.name), 'Front platform']
      reading.textContent =
        s.event +
        ' • ' +
        names[s.from] +
        (s.via != null ? ' → ' + names[s.via] : '') +
        (s.blocked ? ' ⇥ ' : ' → ') +
        names[s.to] +
        ' • ' +
        summary().join(' → ')
    }
  }
  requestAnimationFrame(frame)
}
go(0)
requestAnimationFrame(frame)
