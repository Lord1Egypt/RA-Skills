import * as T from 'three'
import { ease } from './math'
import { actor } from '../characters/actor'
import { names, staff, story, type Name, type Point } from '../learning/story'
import { office, type Target } from '../world/office'
import { events } from '../simulation/events'
import { movement, home } from '../simulation/movement'
import { box, hoop, release, paint, plane } from './shapes'
export type Frame = {
  step: number
  seconds: number
  time: number
  highlight: boolean
  answer: number
}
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
  const world = office(scene)
  const sun = new T.DirectionalLight('#fff0d9', 1.91)
  sun.position.set(-6, 14, 7)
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
  sun.shadow.intensity = 0.79
  const fill = new T.DirectionalLight('#e1f6ff', 0.71)
  fill.position.set(3, 6, -5)
  scene.add(new T.HemisphereLight('#fffaff', '#f0dccb', 1.78), sun, fill)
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
  plane(scene, baseShadow, 0, -0.56, 0, 22.26, 15.99).rotation.x = -Math.PI / 2
  const props = events(scene, world)
  const people = names.map((name) => {
    const a = actor(scene, name)
    const hit = box(a.node, '#fff', 0, 1, 0, 0.71, 2.1, 0.72)
    hit.visible = false
    hit.userData.target = {
      title: name,
      person: name,
      detail: staff[name][0],
      point: [0, 0],
    }
    world.targets.unshift(hit)
    const ring = hoop(scene, '#fcb52d', 0, 0.057, 0, 0.58, 0.046)
    ring.rotation.x = Math.PI / 2
    const halo = hoop(scene, '#fff1b8', 0, 0.061, 0, 0.661, 0.024)
    halo.rotation.x = Math.PI / 2
    return { ...a, name, hit, halo, ring }
  })
  let width = 1,
    height = 1,
    aspect = 1,
    quality = 1
  const state = { x: 0, z: 0, y: 1, span: 22, angle: 27, pitch: 32 }
  const goal = { ...state }
  let tracking: Name | undefined,
    overview = true,
    automatic = false
  const rad = Math.PI / 180
  function fit() {
    const a = goal.angle * rad,
      p = goal.pitch * rad,
      c = Math.abs(Math.cos(a)),
      s = Math.abs(Math.sin(a))
    goal.span = Math.max(
      (18.4 * c + 11.85 * s) * 1.09,
      ((18.4 * s + 11.85 * c) * Math.sin(p) + 3.98 * Math.cos(p)) *
        aspect *
        1.045,
    )
    goal.y = 1.26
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
    tracking = undefined
    automatic = false
    overview = true
    Object.assign(goal, { x: 0, z: 0, angle: 27, pitch: 32 })
    fit()
    if (snap) Object.assign(state, goal)
  }
  function focus(point: Point, span = 7.4, angle = 28, y = 1.22) {
    tracking = undefined
    automatic = false
    overview = false
    Object.assign(goal, { x: point[0], z: point[1], y, angle, pitch: 30, span })
  }
  function follow(step: number) {
    const shot = story[step]
    focus(shot.focus, shot.span, shot.angle, step >= 7 ? 1.03 : 1.32)
    automatic = true
  }
  function person(name: Name) {
    const m = people.find((a) => a.name === name)!
    focus(
      [m.node.position.x, m.node.position.z],
      5.29,
      (m.node.rotation.y * 180) / Math.PI + 32,
      1.23,
    )
    tracking = name
  }
  function manual() {
    tracking = undefined
    automatic = false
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
      -10,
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
    orbit = e.button === 2 || e.shiftKey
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
    if (!dragged && !orbit) {
      const target = pick(e)
      if (target) onPick(target)
    }
  }
  const observer = new ResizeObserver(resize)
  observer.observe(canvas)
  resize()
  reset(true)
  const vec = new T.Vector3()
  function draw(frame: Frame, dt: number) {
    const { step, seconds: t, time } = frame,
      shot = story[step]
    const speaker = shot.actor
    for (const [i, p] of people.entries()) {
      const v = movement(p.name, step, t, time)
      p.node.position.set(v.x, 0.035, v.z)
      p.node.rotation.y = v.angle
      p.pose(time, v.motion, v.sit, v.phase, i * 1.13)
      const seat = world.seats[p.name]
      if (seat)
        seat.position.z =
          home[p.name][1] + (p.name === 'Mariana' ? -0.95 : 0.89) * v.push
      p.hit.position.y = v.sit ? 0.86 : 1.08
      const active = p.name === speaker || shot.also?.includes(p.name)
      p.ring.visible = p.halo.visible = Boolean(frame.highlight && active)
      for (const r of [p.ring, p.halo]) {
        r.position.set(v.x, 0.061, v.z)
        r.scale.setScalar(1 + Math.sin(time * 4) * 0.046)
      }
      p.hit.userData.target.point = [v.x, v.z]
      if (tracking === p.name) {
        goal.x = v.x
        goal.z = v.z
      }
    }
    if (automatic && step === 0) {
      const f = ease((t - 1.65) / 3.83)
      goal.x = -6.45 + 4.39 * f
      goal.z = -3.8 + 6.92 * f
      goal.span = 7 + Math.sin(Math.PI * f) * 2.6
      goal.y = 1.31 + 0.77 * Math.sin(Math.PI * f)
    }
    if (automatic && step === 2) {
      const f = ease((t - 3.46) / 3.24)
      goal.x = -2 + 3.4 * f
      goal.span = 5.8 + Math.sin(Math.PI * f) * 1.97
      goal.angle = -34 + 62 * f
    }
    if (automatic && step === 5) {
      goal.x = 6.36 + ease((t - 0.15) / 1.05) * 0.33
    }
    if (automatic && step === 6) {
      const f = ease((t - 5.2) / 9.1)
      goal.x = -0.67 - 5.44 * f
      goal.z = 0.94 - 3.8 * f
      goal.span = 19.2 - 9 * f
      goal.y = 1.04
    }
    const k = 1 - Math.exp(-dt * 5.35)
    for (const key of Object.keys(state) as (keyof typeof state)[]) {
      let diff = goal[key] - state[key]
      if (key === 'angle')
        diff = Math.atan2(Math.sin(diff * rad), Math.cos(diff * rad)) / rad
      state[key] += diff * k
    }
    const { x, y, z, span, angle, pitch } = state,
      a = angle * rad,
      pitchRad = pitch * rad
    const half =
      Math.max(
        span,
        aspect * (overview ? 0 : step >= 7 && automatic ? 5.24 : 4.59),
      ) / 2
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
    world.back.visible = Math.cos(a) > -0.08
    world.left.visible = Math.sin(a) > -0.085
    world.panels.visible = state.span > 11.2
    world.lamps.forEach(
      (o, i) => (o.visible = Math.cos(time * 4 + i * 2) > 0.04),
    )
    props.update(step, t, time, camera, frame.answer)
    renderer.render(scene, camera)
    const scale = width / (2 * half)
    function project(object: T.Object3D) {
      object.getWorldPosition(vec).project(camera)
      return { x: ((vec.x + 1) * width) / 2, y: ((1 - vec.y) * height) / 2 }
    }
    const heads = people.map(({ name, head }) => ({
      name,
      ...project(head),
      radius: 0.44 * scale,
      rise: (name === 'Ana' || name === 'Juliana' ? 0.65 : 0.5) * scale,
    }))
    // Screen-facing evidence stays readable when a character moves behind it.
    function bounds(object: T.Object3D, w = 1, h = 1) {
      const { x, y } = project(object)
      const dx = (w * object.scale.x * scale) / 2,
        dy = (h * object.scale.y * scale) / 2
      return { left: x - dx, right: x + dx, top: y - dy, bottom: y + dy }
    }
    const obstacles = props.signs.filter((s) => s.visible).map((s) => bounds(s))
    if (props.phone.visible) obstacles.push(bounds(props.phone, 1.23, 2.29))
    if (props.envelope.visible)
      obstacles.push(bounds(props.envelope, 0.78, 0.52))
    if (world.back.visible && step >= 6)
      obstacles.push(bounds(world.tvTarget, 1, 0.88))
    const active = heads.find((c) => c.name === speaker)!
    return {
      x: active.x,
      y: active.y - 0.56 * scale * Math.cos(pitchRad),
      heads,
      obstacles,
      speaker,
      focus: tracking,
    }
  }
  function dispose() {
    observer.disconnect()
    release(scene)
    floor.geometry.dispose()
    floor.material.dispose()
    sun.shadow.dispose()
    renderer.dispose()
  }
  return {
    draw,
    reset,
    zoom,
    rotate,
    pan,
    person,
    focus,
    follow,
    setQuality,
    dispose,
  }
}
