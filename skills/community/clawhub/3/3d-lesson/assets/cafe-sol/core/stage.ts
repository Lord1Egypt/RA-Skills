import * as T from 'three'
import { actor } from '../characters/actor'
import { names, type Point } from '../learning/story'
import { cafe } from '../world/cafe'
import { worker, customer, espresso, pass, pos } from '../simulation/movement'

import { box, hoop, paint, plane } from './shapes'
type Target = { title: string; key: string; point: Point; person?: string }
export function stage(
  canvas: HTMLCanvasElement,
  onPick: (target: Target) => void,
  onManual: () => void,
  tooltip: HTMLElement,
) {
  if (
    !canvas.getContext('webgl2', {
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
      premultipliedAlpha: true,
    })
  )
    throw new Error('WebGL2')
  const renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true })
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  renderer.setClearColor(0, 0)
  const scene = new T.Scene(),
    camera = new T.OrthographicCamera(-10, 10, 10, -10, 0.08, 120)
  const world = cafe(scene)
  const sun = new T.DirectionalLight('#fff0d9', 2.08)
  sun.position.set(-10, 15, 2)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, {
    left: -12,
    right: 12,
    top: 12,
    bottom: -12,
    near: 0.1,
    far: 39,
  })
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.bias = -0.0004
  sun.shadow.normalBias = 0.024
  sun.shadow.radius = 4
  sun.shadow.intensity = 0.66
  const fill = new T.DirectionalLight('#e1f6ff', 0.62)
  fill.position.set(3, 6, -5)
  scene.add(new T.HemisphereLight('#fffaff', '#f0dccb', 1.64), sun, fill)
  const floor = new T.Mesh(
    new T.PlaneGeometry(18.33, 11.79),
    new T.ShadowMaterial({ opacity: 0.147 }),
  )
  floor.position.y = -0.543
  floor.rotation.x = -Math.PI / 2
  floor.receiveShadow = true
  scene.add(floor)
  const baseShadow = paint(1024, 768, (c) => {
    c.fillStyle = '#182e25'
    c.shadowColor = 'rgba(39,62,55,.44)'
    c.shadowBlur = 45
    c.shadowOffsetY = 16
    c.fillRect(98, 110, 822, 548)
  })
  baseShadow.depthWrite = false
  plane(scene, baseShadow, -1, -0.56, 0, 26.5, 19.3).rotation.x = -Math.PI / 2
  // Agrupa poses articuladas pelo formato. Cada instância mantém cor e matriz próprias.
  const cast = new Map(),
    pools = new Map()
  const ring = hoop(scene, '#ffbc31', 0, 0.074, 0, 0.507, 0.041)
  ring.rotation.x = -Math.PI / 2
  function rig(name) {
    if (!cast.has(name)) {
      const a = actor(scene, name)
      const hit = box(scene, '#fff', 0, 1, 0, 0.67, 1.85, 0.655)
      hit.visible = false

      a.node.traverse((m) => {
        if (m.isMesh && !m.material.transparent) {
          if (!pools.has(m.geometry)) {
            const n = m.geometry.type === 'SphereGeometry' ? 1800 : 950
            const batch = new T.InstancedMesh(
              m.geometry,
              new T.MeshStandardMaterial({ roughness: 0.81 }),
              n,
            )
            batch.count = 0
            batch.frustumCulled = false
            batch.receiveShadow = batch.castShadow = true
            batch.instanceMatrix.setUsage(T.DynamicDrawUsage)
            scene.add(batch)
            pools.set(m.geometry, batch)
          }
        }
      })
      cast.set(name, { ...a, hit })
    }
    return cast.get(name)
  }
  const fixed = world.targets.slice()
  let width = 1,
    height = 1,
    aspect = 1,
    quality = 1
  const state = { x: -1, z: 0, y: 1, span: 22, angle: 24, pitch: 34 }
  const goal = { ...state }
  let overview = true
  const rad = Math.PI / 180
  function fit() {
    const a = goal.angle * rad,
      p = goal.pitch * rad,
      c = Math.abs(Math.cos(a)),
      s = Math.abs(Math.sin(a))
    goal.span = Math.max(
      (21.35 * c + 13.6 * s) * 1.035,
      ((21.35 * s + 13.6 * c) * Math.sin(p) + 4.2 * Math.cos(p)) *
        aspect *
        1.016,
    )
    goal.y = 1.07
  }
  function resize() {
    width = canvas.clientWidth || 1
    height = canvas.clientHeight || 1
    aspect = width / height
    renderer.setPixelRatio(Math.min(devicePixelRatio, [1, 1.5, 2][quality]))
    renderer.setSize(width, height, false)
    if (overview) fit()
  }
  function reset(snap = false) {
    overview = true
    Object.assign(goal, { x: -1, z: 0, angle: 24, pitch: 34 })
    fit()
    if (snap) Object.assign(state, goal)
  }
  function focus(point: Point, span = 7.4, angle = 28, y = 1.22) {
    overview = false
    Object.assign(goal, { x: point[0], z: point[1], y, angle, pitch: 35, span })
  }
  function manual() {
    onManual()
  }
  function zoom(factor: number) {
    manual()
    overview = false
    goal.span = T.MathUtils.clamp(
      goal.span * factor,
      3.17,
      Math.max(38, 27 * aspect),
    )
  }
  function rotate(degrees: number, vertical = 0) {
    manual()
    goal.angle += degrees
    goal.pitch = T.MathUtils.clamp(goal.pitch + vertical, 16, 73)
    if (overview) fit()
  }
  function pan(dx: number, dy: number) {
    manual()
    overview = false
    const a = state.angle * rad,
      s = state.span / width
    dy /= Math.sin(state.pitch * rad)
    goal.x = T.MathUtils.clamp(
      goal.x + s * (-dx * Math.cos(a) - dy * Math.sin(a)),
      -12,
      10,
    )
    goal.z = T.MathUtils.clamp(
      goal.z + s * (dx * Math.sin(a) - dy * Math.cos(a)),
      -7,
      7,
    )
  }
  function setQuality(q: number) {
    quality = q
    sun.castShadow = q > 0
    renderer.shadowMap.enabled = q > 0
    sun.shadow.mapSize.setScalar(q === 2 ? 4096 : 2048)
    sun.shadow.map?.dispose()
    sun.shadow.map = null
    resize()
  }
  const ray = new T.Raycaster(),
    mouse = new T.Vector2()
  function pick(e: PointerEvent) {
    const rect = canvas.getBoundingClientRect()
    mouse.set(
      ((e.clientX - rect.left) / width) * 2 - 1,
      1 - ((e.clientY - rect.top) / height) * 2,
    )
    ray.setFromCamera(mouse, camera)
    return ray.intersectObjects(world.targets, false)[0]?.object.userData
      .target as Target | undefined
  }
  const fingers = new Map<number, Point>()
  let dragged = false,
    origin: Point = [0, 0],
    orbit = false
  canvas.oncontextmenu = (e) => e.preventDefault()
  canvas.onwheel = (e) => {
    e.preventDefault()
    zoom(Math.exp(T.MathUtils.clamp(e.deltaY * 0.002, -0.32, 0.32)))
  }
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId)
    tooltip.hidden = true
    origin = [e.clientX, e.clientY]
    fingers.set(e.pointerId, origin)
    dragged = fingers.size > 1
    orbit = canvas.dataset.pan !== 'sim' && e.button !== 2 && !e.shiftKey
  }
  canvas.onpointermove = (e) => {
    const last = fingers.get(e.pointerId),
      x = e.clientX,
      y = e.clientY
    if (!last) {
      const target = pick(e)
      canvas.style.cursor = target ? 'pointer' : 'grab'
      tooltip.hidden = !target || e.pointerType === 'touch'
      if (target) {
        tooltip.textContent = target.title
        tooltip.style.left = Math.min(width - 156, e.offsetX + 16) + 'px'
        tooltip.style.top = Math.max(2, e.offsetY - 37) + 'px'
      }
      return
    }
    if (!dragged && Math.hypot(x - origin[0], y - origin[1]) < 5) return
    dragged = true
    if (fingers.size > 1) {
      const other = [...fingers.entries()].find(
        ([id]) => id !== e.pointerId,
      )![1]
      const v = new T.Vector2(last[0] - other[0], last[1] - other[1]),
        u = new T.Vector2(x - other[0], y - other[1])
      if (v.length() > 5 && u.length() > 5) {
        zoom(v.length() / u.length())
        rotate((u.angle() - v.angle()) / rad)
      }
    } else if (orbit) rotate((last[0] - x) * 0.41, (y - last[1]) * 0.29)
    else pan(x - last[0], y - last[1])
    fingers.set(e.pointerId, [x, y])
  }
  canvas.onpointerleave = () => (tooltip.hidden = true)
  canvas.onpointercancel = (e) => fingers.delete(e.pointerId)
  canvas.onpointerup = (e) => {
    fingers.delete(e.pointerId)
    if (!dragged && e.button === 0) {
      const target = pick(e)
      if (target) onPick(target)
    }
  }
  const observer = new ResizeObserver(resize)
  observer.observe(canvas)
  resize()
  reset(true)
  const vec = new T.Vector3()
  const fixedShots = {
    pos: [-4.42, -1.16, 7.4, 24],
    mac: [1.18, -5, 6.85, 32],
    out: [3, -1.1, 6.86, 24],
    lounge: [6.78, 2.14, 9.18, 35],
    queue: [0.3, 1.86, 10.2, 20],
    door: [-8.45, 2.42, 8.23, 39],
  }
  function draw(frame, dt) {
    const {
      s,
      step,
      seconds: t,
      config,
      mode,
      speaker,
      selected,
      orderId,
    } = frame
    const people = names.map((name) => ({
      ...worker(name, s, config),
      name,
      order: null,
    }))
    for (const o of s.all)
      if (s.t < o.exit)
        people.push({ ...customer(o, s.all, s.t), name: o.name, order: o })
    world.targets = fixed.slice()
    for (const pool of pools.values()) pool.count = 0
    for (const p of cast.values()) p.node.visible = false
    ring.visible = false
    for (const u of people) {
      const a = rig(u.name)
      u.rig = a
      a.node.visible = true
      a.node.position.set(u.x, 0.034, u.z)
      const elapsed = s.t - a.lastTime
      // Amortece a virada sem interpolar a posição para fora do corredor.
      const change = u.angle - a.node.rotation.y
      if (elapsed > 0 && elapsed < 0.34)
        a.node.rotation.y +=
          Math.atan2(Math.sin(change), Math.cos(change)) *
          (1 - Math.exp(-elapsed * 15))
      else if (elapsed !== 0) a.node.rotation.y = u.angle
      a.lastTime = s.t
      a.pose(
        s.t + 601,
        u.name === speaker && u.motion === 'wait' ? 'talk' : u.motion,
        u.sit,
        u.phase,
        u.name.charCodeAt(0) * 0.52,
        u.item,
      )
      a.node.updateMatrixWorld(true)
      a.node.traverseVisible((m) => {
        if (!m.isMesh || m.material.transparent) return
        const pool = pools.get(m.geometry)
        pool.setMatrixAt(pool.count, m.matrixWorld)
        pool.setColorAt(pool.count++, m.material.color)
        m.layers.set(1)
      })
      a.hit.position.set(u.x, 0.94 - u.sit * 0.16, u.z)
      a.hit.userData.target = {
        title: u.name,
        key: 'person',
        person: u.name,
        point: [u.x, u.z],
      }
      world.targets.unshift(a.hit)
      if ((selected?.person || speaker) === u.name) {
        ring.visible = true
        ring.position.set(u.x, 0.078, u.z)
      }
    }
    for (const m of pools.values()) {
      m.instanceMatrix.needsUpdate = true
      if (m.instanceColor) m.instanceColor.needsUpdate = true
    }
    function aim(x, z, span = 7, angle = 24, pitch = 33, y = 1.18) {
      overview = false
      Object.assign(goal, { x, z, span, angle, pitch, y })
    }
    function track(who, span = 6.15, angle = 23) {
      const p = people.find((v) => v.name === who)
      if (p) aim(p.x, p.z, span, angle, 31)
      return !!p
    }
    function order(id) {
      const o = s.all.find((o) => o.id === id)
      if (!o) return reset()
      if (s.t < o.c || s.t >= o.g) {
        if (!track(o.name, 6.7, -29)) reset()
      } else if (s.t < o.d) track(o.name, 7.6, -32)
      else if (s.t < o.e) aim(espresso[o.mac], -4.78, 5.02, 43, 32, 1.29)
      else aim(pass[o.desk], -1.3, 5.85, 29)
    }
    if (mode === 'auto') {
      if (step === 0) {
        if (t < 12) reset()
        else if (t < 17) aim(-4, -2.7, 11)
        else if (t < 22) aim(2, -3.7, 10, -25)
        else reset()
      } else if (step === 1) {
        if (t < 8) track('Camila', 8.45, 28)
        else aim(-5.39, -1.12, 5.05, -58, 27)
      } else if (step === 2) {
        if (t < 24) aim(0.01, -5.18, t < 9 ? 5.25 : 3.8, 37, 31, 1.399)
        else track('Ana', 6.7, -39)
      } else if (step === 3) {
        if (t < 10) aim(2.47, -1, 5.41, 55, 29)
        else track('Camila', 6.73, 70)
      } else if (step === 4) {
        if (t < 11 || t > 107) reset()
        else if (t < 33) aim(-4.78, -0.85, 10.5)
        else if (t < 61) aim(0.25, -4.52, 7.96, 32)
        else aim(0.12, -0.51, 14, 19, 42)
      } else if (step === 5)
        track(
          speaker || 'Mariana',
          8.5,
          speaker && speaker !== 'Mariana' ? 142 : 25,
        )
      else if (step === 6) aim(-5.58, -2.89, 7.8, 26)
      else if (step === 7) {
        if (t < 6) aim(-5.29, -2.42, 6.43, 32)
        else if (t < 8 || (t >= 14 && t < 16)) track('Mariana', 8.63, -28)
        else if (t < 14) aim(-0.26, -4.42, 7.33, 28)
        else aim(1.75, -2.28, 7.92, 25)
      } else if (step === 8) {
        if (t < 16 && config.brew === 2) aim(1.66, -4.62, 8.76, 28)
        else if (t < 14 && (config.cash === 2 || config.out === 2))
          track('Pedro', 9.35, 27)
        else reset()
      } else if (t < 13) aim(-6.75, -2.86, 6.71, 23)
      else reset()
    } else if (mode === 'person') {
      if (
        !track(
          selected?.person,
          6,
          selected?.person === 'Ana' || selected?.person === 'Rafael'
            ? 38
            : -35,
        )
      )
        reset()
    } else if (mode === 'order') order(orderId)
    else if (mode === 'overview') reset()
    else if (fixedShots[mode]) aim(...fixedShots[mode])
    const k = 1 - Math.exp(-dt * 2.4)
    for (const key of Object.keys(state) as (keyof typeof state)[]) {
      let diff = goal[key] - state[key]
      if (key === 'angle')
        diff = Math.atan2(Math.sin(diff * rad), Math.cos(diff * rad)) / rad
      state[key] += diff * k
    }
    const { x, y, z, span, angle, pitch } = state,
      a = angle * rad,
      pitchRad = pitch * rad
    const half = Math.max(span, aspect * (overview ? 0 : 3.69)) / 2
    camera.left = -half
    camera.right = half
    camera.top = half / aspect
    camera.bottom = -camera.top
    camera.position.set(
      x + 39 * Math.sin(a) * Math.cos(pitchRad),
      y + 39 * Math.sin(pitchRad),
      z + 39 * Math.cos(a) * Math.cos(pitchRad),
    )
    camera.lookAt(x, y, z)
    camera.updateProjectionMatrix()
    camera.updateMatrixWorld()
    world.update(frame, people, a, span)
    renderer.render(scene, camera)
    const scale = width / (2 * half)
    function project(x, y, z) {
      vec.set(x, y, z).project(camera)
      return { x: ((vec.x + 1) * width) / 2, y: ((1 - vec.y) * height) / 2 }
    }
    const heads = people.map((p) => ({
      name: p.name,
      ...project(p.x, 1.99 - p.sit * 0.25, p.z),
      body: project(p.x, 1.17, p.z),
    }))
    return {
      heads,
      project,
      scale,
      moving: Object.keys(state).some(
        (k) =>
          Math.abs(goal[k] - state[k]) > 0.005 &&
          (k !== 'angle' ||
            Math.abs(Math.sin(((goal[k] - state[k]) * rad) / 2)) > 0.001),
      ),
      calls: renderer.info.render.calls,
    }
  }
  return { draw, reset, zoom, rotate, pan, focus, setQuality, resize }
}
