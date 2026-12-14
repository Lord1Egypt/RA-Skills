import { stage } from './core/stage'
import { story, staff, names } from './learning/story'
import { logo, portrait } from './interface/portrait'
import { roleLabels } from './interface/roles'
const by = (id) => document.getElementById(id)
const dialog = document.querySelector('dialog'),
  canvas = document.querySelector('canvas')
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
const state = { step: 0, seconds: 0, time: 0, highlight: true, answer: -1 }
const offsets = story.map((_, i) =>
  story.slice(0, i).reduce((n, s) => n + s.seconds, 0),
)
const place = roleLabels(by('roles'))
let world,
  following = false,
  automatic = !reduced,
  playing = !reduced,
  speed = 1,
  last = 0,
  dirty = 1
const shot = () => story[state.step]
by('brand').insertAdjacentHTML('afterbegin', logo)
const num = (n) => String(n).padStart(2, '0')
story.forEach((s, i) =>
  by('scene').add(
    new Option(num(i + 1) + ' / ' + story.length + '  ·  ' + s.title, i),
  ),
)
function add(parent, tag, text, handler) {
  const el = document.createElement(tag)
  el.textContent = text
  if (handler) el.onclick = handler
  parent.append(el)
  return el
}
function status() {
  by('play').textContent = playing ? 'Ⅱ' : '▶'
  by('play').setAttribute('aria-label', playing ? 'Pause' : 'Play')
  by('mode').textContent = automatic ? 'Auto' : 'Manual'
  by('mode').setAttribute('aria-pressed', automatic)
  by('prev').disabled = state.step === 0
  by('next').disabled = state.step === story.length - 1
  by('follow').setAttribute('aria-pressed', following)
}
function pause() {
  playing = false
  status()
}
function overview() {
  following = false
  world?.reset()
  status()
  dirty = 2
}
function manual() {
  following = false
  dirty = 2
  status()
}
function panel(title) {
  pause()
  const box = by('content')
  box.replaceChildren()
  add(box, 'h2', title)
  if (!dialog.open) dialog.showModal()
  return box
}
function inspect(target) {
  const box = panel(target.title)
  if (target.person) {
    add(box, 'small', staff[target.person][0])
    add(box, 'p', staff[target.person][1])
  } else add(box, 'p', target.detail)
  if (world)
    add(box, 'button', 'Show in office', () => {
      dialog.close()
      manual()
      if (target.person) world.person(target.person)
      else world.focus(target.point, 6.5)
    })
}
function reading() {
  world = undefined
  canvas.hidden = true
  by('roles').hidden = true
  for (const el of document.querySelectorAll(
    '.camera,.rooms,.focus,.hint,#tip',
  ))
    el.hidden = true
  by('reading').hidden = false
  by('reading').textContent = 'Reading mode · ' + shot().insight
}
try {
  world = stage(canvas, inspect, manual, by('tip'))
  canvas.addEventListener('webglcontextlost', reading)
} catch (error) {
  console.warn('Using reading mode', error)
  reading()
}
function go(n, play = playing) {
  if (n < 0 || n >= story.length) return
  state.step = n
  state.seconds = 0
  state.answer = -1
  playing = play
  dirty = 2
  last = performance.now()
  by('timeline').max = shot().seconds
  by('scene').value = n
  const name = shot().actor
  by('who').innerHTML = portrait(name)
  add(by('who'), 'strong', name)
  add(by('who'), 'span', staff[name][0])
  by('speech').textContent = shot().speech
  if (!world) reading()
  if (following) world?.follow(n)
  status()
}
by('close').onclick = () => dialog.close()
by('notes').onclick = () => {
  const c = panel(shot().title)
  add(c, 'p', shot().insight)
  add(c, 'small', 'About this example')
  add(
    c,
    'p',
    'A fictional requirements case from the MR-MPS-SW 2023 lesson. The cancellation rule belongs to the client in this story. The proposed screen has not yet passed a retest.',
  )
  add(c, 'button', 'Go to the team meeting', () => {
    dialog.close()
    go(6, true)
  })
}
by('cast').onclick = () => {
  const c = panel('Meet the team')
  for (const person of names)
    add(c, 'button', person + ' · ' + staff[person][0], () =>
      inspect({ title: person, person }),
    )
}
by('quiz').onclick = () => {
  const c = panel('When should the button appear?')
  add(
    c,
    'p',
    'The customer confirmed a transfer for tomorrow. Under the bank’s requirement, when should the app offer Cancel Pix?',
  )
  const opts = add(c, 'div', '')
  const explanation = add(c, 'p', '')
  ;[
    'Only before confirming the schedule',
    'While the confirmed transfer is pending',
    'Only after the money leaves',
  ].forEach((v, i) =>
    add(opts, 'button', v, () => {
      for (const [j, b] of [...opts.children].entries())
        b.setAttribute('aria-pressed', i === j)
      explanation.textContent =
        (i === 1 ? 'Correct. ' : 'Try again. ') +
        'Confirming the schedule records a future transfer. The customer can still cancel it until the money leaves.'
      if (i === 1) {
        go(9, false)
        state.answer = 1
        dirty = 2
        by('speech').textContent =
          'This mockup restores the button. We still need to retest it.'
      }
    }),
  )
  add(c, 'button', 'Review the original request', () => {
    dialog.close()
    overview()
    go(0, true)
  })
}
by('scene').onchange = (e) => go(+e.target.value, !reduced)
by('play').onclick = () => {
  if (playing) return pause()
  if (state.seconds >= shot().seconds)
    go(state.step === story.length - 1 ? 0 : state.step, true)
  else {
    playing = true
    last = performance.now()
    status()
  }
}
by('prev').onclick = () => go(state.step - 1, !reduced)
by('next').onclick = () => go(state.step + 1, !reduced)
by('replay').onclick = () => go(state.step, true)
by('speed').onclick = () => {
  speed = speed === 1 ? 1.5 : speed === 1.5 ? 2 : 1
  by('speed').textContent = speed + '×'
}
by('mode').onclick = () => {
  automatic = !automatic
  status()
}
by('home').onclick = overview
by('follow').onclick = () => {
  if (following) return overview()
  following = true
  world?.follow(state.step)
  dirty = 2
  status()
}
by('plus').onclick = () => world?.zoom(0.78)
by('minus').onclick = () => world?.zoom(1.28)
by('left').onclick = () => world?.rotate(-20)
by('right').onclick = () => world?.rotate(20)
by('timeline').oninput = (e) => {
  pause()
  state.seconds = e.target.valueAsNumber
  dirty = 2
}
document.addEventListener('keydown', (e) => {
  if (
    dialog.open ||
    e.target.matches('select,input') ||
    e.ctrlKey ||
    e.altKey ||
    e.metaKey
  )
    return
  if (e.key === 'ArrowRight') by('next').click()
  if (e.key === 'ArrowLeft') by('prev').click()
  if (e.code === 'Space' && !e.target.matches('button')) {
    e.preventDefault()
    by('play').click()
  }
})
new ResizeObserver(() => {
  world?.reset(true)
  following = false
  status()
  dirty = 2
}).observe(canvas)
document.fonts.ready.then(() => (dirty = 2))
function frame(now) {
  const dt = Math.max(0, Math.min(0.2, (now - last) / 1000))
  last = now
  if (playing) {
    state.seconds = Math.min(shot().seconds, state.seconds + dt * speed)
    if (state.seconds >= shot().seconds) {
      if (automatic && state.step < story.length - 1) go(state.step + 1, true)
      else pause()
    }
    dirty = 1
  }
  if (dirty > 0) {
    state.time = offsets[state.step] + state.seconds
    if (world) place(world.draw(state, dt), true)
    by('timeline').value = state.seconds
    by('clock').textContent =
      num(Math.floor(state.seconds)) + ' / ' + num(shot().seconds) + ' s'
    dirty -= dt
  }
  requestAnimationFrame(frame)
}
go(0)
requestAnimationFrame(frame)
