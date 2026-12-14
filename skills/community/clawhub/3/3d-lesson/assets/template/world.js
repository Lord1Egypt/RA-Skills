import * as T from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
const colors = ['#047e74', '#de6926', '#7057c8'],
  ink = '#213650',
  ivory = '#fffaf1',
  wood = '#e7ae72',
  gold = '#ffb437'
const PI = Math.PI
export function createWorld(host, theme, inspect) {
  const office = theme.world === 'office'
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true })
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  const canvas = renderer.domElement
  canvas.setAttribute('aria-label', '3D scene. Drag to rotate.')
  host.prepend(canvas)
  const scene = new T.Scene(),
    cam = new T.OrthographicCamera(-8, 8, 6, -6, 0.1, 100)
  scene.add(new T.HemisphereLight(0xfffaf0, 0xd1ddff, 2.1))
  const sun = new T.DirectionalLight(0xffefd9, 2.3)
  sun.position.set(5, 12, 7)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  Object.assign(sun.shadow.camera, {
    left: -9,
    right: 9,
    top: 9,
    bottom: -9,
    near: 1,
    far: 32,
  })
  sun.shadow.normalBias = 0.018
  sun.shadow.bias = -0.00025
  scene.add(sun)
  const fill = new T.DirectionalLight(0xc3e6ff, 1.25)
  fill.position.set(-6, 6, -4)
  scene.add(fill)
  const materials = new Map(),
    geos = new Map()
  function group(parent, x = 0, y = 0, z = 0) {
    const g = new T.Group()
    g.position.set(x, y, z)
    parent.add(g)
    return g
  }
  function piece(p, c, x, y, z, key, make) {
    if (!geos.has(key)) geos.set(key, make())
    if (typeof c === 'string') {
      if (!materials.has(c))
        materials.set(
          c,
          new T.MeshStandardMaterial({ color: c, roughness: 0.78 }),
        )
      c = materials.get(c)
    }
    const m = new T.Mesh(geos.get(key), c)
    m.position.set(x, y, z)
    p.add(m)
    m.castShadow = m.receiveShadow = !c.isMeshBasicMaterial
    return m
  }
  function box(p, c, x, y, z, w, h, d, r = 0.03) {
    return piece(p, c, x, y, z, [w, h, d, r].join(), () =>
      r ? new RoundedBoxGeometry(w, h, d, 1, r) : new T.BoxGeometry(w, h, d),
    )
  }
  function orb(p, c, x, y, z, w, h = w, d = w) {
    const m = piece(
      p,
      c,
      x,
      y,
      z,
      'sphere',
      () => new T.SphereGeometry(0.5, 20, 14),
    )
    m.scale.set(w, h, d)
    return m
  }
  function tube(p, c, x, y, z, r, h, b = 1) {
    const m = piece(
      p,
      c,
      x,
      y,
      z,
      'tube' + b,
      () => new T.CylinderGeometry(1, b, 1, 24),
    )
    m.scale.set(r, h, r)
    return m
  }
  function pot(p, x, z, s, y = 0) {
    const g = group(p, x, y, z)
    g.scale.setScalar(s)
    tube(g, '#cf704b', 0, 0.29, 0, 0.38, 0.58, 0.72)
    tube(g, ivory, 0, 0.56, 0, 0.4, 0.12)
    tube(g, '#604433', 0, 0.63, 0, 0.35, 0.02)
    for (let j = 0; j < 10; j++) {
      const a = group(g)
      a.rotation.y = j * 2.4
      orb(
        a,
        ['#248459', '#60aa56', '#357650'][j % 3],
        0.23,
        1 + (j % 3) * 0.16,
        0,
        0.28,
        0.99,
        0.16,
      ).rotation.z = -0.84 + (j % 3) * 0.3
    }
  }
  function room() {
    const walls = group(scene)
    box(scene, ivory, 0, -0.24, 0, 12.26, 0.44, 7.8, 0.14)
    for (let j = 0; j < 15; j++)
      box(
        scene,
        ['#f8d49c', '#f2c78b', '#f5cd96'][j % 3],
        0,
        -0.04,
        -3.5 + 0.5 * j,
        12,
        0.08,
        0.493,
        0.01,
      )
    box(walls, '#eee4cf', 0, 1.64, -3.73, 12.1, 3.34, 0.16)
    box(walls, '#175456', 0, 1.65, -3.59, 4, 3.3, 0.14)
    for (const x of [-4, 4]) {
      box(walls, '#9cd8ed', x, 1.93, -3.59, 3.45, 2.22, 0.11)
      for (let k = -1; k <= 1; k++)
        box(walls, ivory, x + 1.68 * k, 1.93, -3.5, 0.09, 2.31, 0.14)
      for (let k = -1; k <= 1; k++)
        box(walls, ivory, x, 1.93 + k * 1.11, -3.49, 3.5, 0.08, 0.17)
      box(walls, wood, x, 0.79, -3.44, 3.65, 0.1, 0.43)
    }
    for (let j = 0; j < 7; j++)
      box(
        walls,
        wood,
        -1.11 + 0.37 * j,
        1.94,
        -3.47,
        0.19,
        0.38 + 0.16 * (j % 4),
        0.08,
      )
    for (const side of [-1, 1]) {
      pot(scene, side * 5.36, -2.68, 1.13)
      pot(scene, side * 5.39, 2.9, 0.86)
      box(scene, '#bb8552', side * 4.19, 0.33, 2.45, 1.21, 0.66, 1.53)
      for (let j = 0; j < 5; j++)
        box(
          scene,
          [ink, gold, ivory, colors[2], colors[0]][j],
          side * 4.19,
          0.73 + 0.13 * j,
          2.42,
          1 - j * 0.06,
          0.12,
          0.73,
        ).rotation.y = 0.15 * (j % 3)
      box(scene, ivory, side * 4.2, 0.34, 3.22, 0.33, 0.05, 0.04)
    }
    return walls
  }
  function circuit() {
    box(scene, ink, 0, -0.33, 0, 12.35, 0.54, 7.84, 0.2)
    box(scene, '#729cdb', 0, -0.08, 0, 12.1, 0.16, 7.67, 0.1)
    for (const side of [-1, 1]) {
      for (let j = 0; j < 6; j++) {
        box(
          scene,
          ivory,
          side * (2.9 + 0.15 * j),
          0.012,
          1.4 + j * 0.18,
          0.99,
          0.023,
          0.05,
          0,
        )
        box(
          scene,
          gold,
          side * (3.38 + 0.15 * j),
          0.014,
          0.76 + j * 0.09,
          0.05,
          0.024,
          1.32 + j * 0.18,
          0,
        )
        box(
          scene,
          ivory,
          side * (2.4 + 0.15 * j),
          0.013,
          2.35 + j * 0.09,
          0.05,
          0.024,
          1.95 - j * 0.18,
          0,
        )
      }
      for (const z of [-3.24, 3.24]) {
        tube(scene, ink, 5.59 * side, 0.07, z, 0.26, 0.16)
        tube(scene, '#cad8ec', 5.59 * side, 0.17, z, 0.2, 0.09)
        box(scene, ink, 5.59 * side, 0.22, z, 0.28, 0.025, 0.045)
      }
      for (let j = 0; j < 3; j++) {
        const x = side * (4.45 + 0.45 * j)
        tube(scene, ink, x, 0.31, 1.45, 0.18, 0.64)
        tube(scene, '#bfdaf4', x, 0.66, 1.45, 0.18, 0.1)
      }
      for (let j = 0; j < 12; j++)
        box(scene, gold, side * (2.1 + 0.21 * j), 0.03, -3.47, 0.13, 0.04, 0.61)
    }
    return group(scene)
  }
  function person(g, i) {
    const skin = ['#9c573c', '#efb47b', '#c68657'][i],
      hair = ['#392132', '#532e22', '#291f2a'][i]
    box(g, ink, 0, 0.98, -0.34, 1.03, 1.33, 0.25, 0.12)
    box(g, ink, 0, 0.54, 0, 1.04, 0.2, 1.04, 0.09)
    tube(g, ink, 0, 0.29, 0, 0.12, 0.53)
    for (const k of [-1, 1]) {
      box(g, ink, k * 0.22, 0.58, 0.37, 0.36, 0.33, 0.78, 0.1)
      box(g, ink, k * 0.22, 0.36, 0.68, 0.31, 0.56, 0.3, 0.1)
      box(g, '#fcfaf4', k * 0.22, 0.13, 0.76, 0.34, 0.2, 0.49, 0.08)
    }
    box(g, colors[i], 0, 1.11, 0, 0.93, 1.06, 0.64, 0.23)
    box(g, ivory, 0, 1.5, 0.315, 0.22, 0.18, 0.035).rotation.z = PI / 4
    const head = group(g, 0, 1.95, 0.04)
    orb(head, skin, 0, 0, 0, 1.03, 1.05, 0.98)
    orb(head, hair, 0, 0.23, -0.08, 1.13, 0.86, 1.08)
    orb(head, hair, -0.24, 0.34, 0.27, 0.64, 0.27, 0.46).rotation.z = 0.28
    if (i === 0) orb(head, hair, 0, 0.59, -0.24, 0.68)
    if (i === 2)
      for (let j = 0; j < 8; j++)
        orb(
          head,
          hair,
          0.43 * Math.cos(j * 0.785),
          0.12 + 0.41 * Math.sin(j * 0.785),
          -0.24,
          0.48,
        )
    for (const k of [-1, 1]) {
      orb(head, skin, k * 0.47, -0.04, 0.025, 0.2, 0.26, 0.19)
      orb(head, '#261d24', k * 0.19, -0.035, 0.456, 0.074, 0.112, 0.048)
      orb(head, hair, k * 0.19, 0.091, 0.46, 0.15, 0.036, 0.028)
      if (i === 1)
        piece(
          head,
          ink,
          k * 0.19,
          -0.023,
          0.49,
          'glasses',
          () => new T.TorusGeometry(0.149, 0.02, 8, 28),
        )
    }
    if (i === 1) box(head, ink, 0, -0.02, 0.49, 0.09, 0.03, 0.035)
    orb(head, skin, 0, -0.12, 0.48, 0.115, 0.115, 0.095)
    piece(
      head,
      '#7e382f',
      0,
      -0.176,
      0.458,
      'smile',
      () => new T.TorusGeometry(0.095, 0.014, 6, 18, PI * 0.68),
    ).rotation.z = PI * 1.16
    const arms = [-1, 1].map((k) => {
      const a = group(g, k * 0.46, 1.4, 0)
      orb(a, colors[i], 0, -0.18, 0.12, 0.32, 0.57, 0.33).rotation.x = -0.59
      orb(a, skin, 0, -0.31, 0.49, 0.22, 0.22, 0.55)
      orb(a, skin, 0, -0.31, 0.77, 0.26, 0.21, 0.27)
      return a
    })
    return (t, speak) => {
      head.rotation.y = 0.22 + 0.13 * Math.sin(t * 1.8)
      head.rotation.x = 0.055 + Math.sin(t * 5) * (speak ? 0.07 : 0.012)
      arms.forEach((a, k) => {
        a.rotation.x =
          -0.06 -
          (speak && k === 1
            ? 0.68 + 0.18 * Math.sin(t * 5)
            : 0.03 * Math.sin(t * 7 + k * 3))
      })
    }
  }
  function bot(g, i) {
    const b = group(g)
    box(b, colors[i], 0, 0.65, 0, 0.94, 0.92, 0.72, 0.19)
    box(b, colors[i], 0, 1.37, 0, 1.46, 1.08, 1.12, 0.27)
    box(b, '#122340', 0, 1.37, 0.52, 1.26, 0.75, 0.23, 0.11)
    tube(b, ink, 0, 2, 0, 0.048, 0.28)
    orb(b, gold, 0, 2.18, 0, 0.21)
    const hands = []
    for (const k of [-1, 1]) {
      orb(b, '#7efcff', k * 0.26, 1.39, 0.645, 0.116, 0.3, 0.057)
      box(b, ink, k * 0.3, 0.125, 0.06, 0.44, 0.25, 0.56, 0.095)
      hands.push(orb(b, ivory, k * 0.6, 0.69, 0.05, 0.34, 0.49, 0.41))
    }
    return (t, speak) => {
      b.rotation.y = 0.25 + 0.17 * Math.sin(2 * t)
      hands[1].position.y = 0.69 + (speak ? 0.33 + 0.22 * Math.sin(5 * t) : 0)
      b.rotation.z = 0.045 * Math.sin(t * 3)
    }
  }
  const walls = office ? room() : circuit()
  const shadow = document.createElement('canvas')
  shadow.width = shadow.height = 128
  const brush = shadow.getContext('2d'),
    gradient = brush.createRadialGradient(64, 64, 2, 64, 64, 64)
  gradient.addColorStop(0, '#0d202c65')
  gradient.addColorStop(1, '#0d202c00')
  brush.fillStyle = gradient
  brush.fillRect(0, 0, 128, 128)
  const shade = new T.MeshBasicMaterial({
    map: new T.CanvasTexture(shadow),
    transparent: true,
    depthWrite: false,
  })
  const baseShadow = piece(
    scene,
    shade,
    0,
    -0.66,
    0,
    'shade',
    () => new T.PlaneGeometry(1, 1),
  )
  baseShadow.rotation.x = -PI / 2
  baseShadow.scale.set(18, 12, 1)
  const actors = theme.stations.map((st, i) => {
    const x = (i - 1) * 3.65,
      g = group(scene, x, 0, -1.12)
    if (office) {
      box(
        g,
        ['#a5d5bf', '#ffdc96', '#c8bce6'][i],
        0,
        0.02,
        0,
        3.33,
        0.038,
        3.27,
      )
      for (const side of [-1, 1])
        box(g, '#ae7246', side * 1.23, 0.51, 1, 0.13, 0.98, 0.96)
      box(g, wood, 0, 0.94, 1, 2.91, 0.16, 1.12, 0.07)
      box(g, ink, 0, 1.06, 1, 0.94, 0.07, 0.61)
      const lid = group(g, 0, 1.08, 1.27)
      lid.rotation.x = 0.19
      box(lid, ink, 0, 0.32, 0, 1.01, 0.66, 0.075)
      orb(lid, ivory, 0, 0.33, 0.046, 0.15, 0.15, 0.02)
      pot(g, -1.03, 1, 0.39, 1.01)
      tube(g, colors[i], 1, 1.19, 1, 0.148, 0.36)
      tube(g, '#462a21', 1, 1.375, 1, 0.124, 0.013)
    } else {
      box(g, ink, 0, 0.17, 0, 2.9, 0.34, 2.6, 0.11)
      box(g, colors[i], 0, 0.37, 0, 2.6, 0.11, 2.3)
      for (const k of [-1, 1])
        for (let j = 0; j < 10; j++)
          box(g, gold, -1.17 + 0.26 * j, 0.15, k * 1.39, 0.11, 0.14, 0.24)
    }
    if (!office && st.device === 'ram') {
      for (const z of [-1.96, -1.53]) {
        box(g, '#047058', 0, 0.56, z, 2.84, 1.1, 0.12)
        for (let j = 0; j < 6; j++) {
          box(g, ink, -1.12 + 0.45 * j, 0.62, z + 0.08, 0.38, 0.6, 0.08)
          box(g, gold, -1.12 + 0.45 * j, 0.14, z + 0.08, 0.35, 0.15, 0.06)
        }
      }
    }
    if (!office && st.device === 'server') {
      for (let j = 0; j < 4; j++) {
        const y = 0.22 + 0.44 * j
        box(g, ink, 0, y, -1.79, 2.57, 0.425, 0.84, 0.05)
        for (let k = 0; k < 6; k++)
          box(g, '#6683a2', -0.99 + 0.24 * k, y, -1.35, 0.12, 0.23, 0.04)
        orb(g, '#6bffaf', 0.94, y, -1.34, 0.13)
      }
    }
    if (!office && st.device === 'screen') {
      box(g, ink, 0, 1.06, -1.76, 2.84, 1.85, 0.18, 0.08)
      box(g, '#eeffff', 0, 1.06, -1.66, 2.62, 1.63, 0.05)
      for (let j = 0; j < 4; j++)
        box(
          g,
          colors[i],
          -0.28 + 0.11 * j,
          1.55 - 0.32 * j,
          -1.62,
          1.64 + 0.22 * j,
          0.13,
          0.04,
        )
    }
    const play = office ? person(g, i) : bot(group(g, 0, 0.44, 0), i)
    const ring = piece(
      g,
      gold,
      0,
      office ? 0.06 : 0.46,
      0,
      'ring',
      () => new T.TorusGeometry(1.29, 0.055, 8, 64),
    )
    ring.rotation.x = -PI / 2
    const label = document.createElement('button')
    label.className = 'tag'
    label.style.setProperty('--who', colors[i])
    label.onclick = () => inspect(i)
    for (const str of [st.name, st.role]) {
      const span = document.createElement('span')
      span.textContent = str
      label.append(span)
    }
    host.append(label)
    return { label, ring, play, anchor: new T.Vector3(x, 3.02, -1.12) }
  })
  const deck = group(scene, 0, 0, 2.23)
  box(deck, office ? '#bd804c' : ink, 0, 0.29, 0, 5.72, 0.54, 1.68, 0.12)
  box(deck, office ? wood : '#d5e6ff', 0, 0.59, 0, 5.86, 0.16, 1.78, 0.06)
  box(deck, office ? '#18615c' : '#254a8a', 0, 0.685, 0, 5.57, 0.046, 1.54)
  const dye = (s) =>
    colors[[...s].reduce((n, v) => n + v.codePointAt(0), 1) % 3]
  function tile(parent) {
    const frame = group(parent),
      face = document.createElement('canvas')
    face.width = 512
    face.height = 220
    const tex = new T.CanvasTexture(face)
    tex.colorSpace = T.SRGBColorSpace
    tex.anisotropy = 4
    const mat = new T.MeshBasicMaterial({ map: tex })
    const block = box(frame, ivory, 0, 0, 0, 1.04, 0.45, 0.83, 0.06)
    piece(
      frame,
      mat,
      0,
      0,
      0.419,
      'front',
      () => new T.PlaneGeometry(0.94, 0.382),
    )
    piece(
      frame,
      mat,
      0,
      0.228,
      0,
      'top',
      () => new T.PlaneGeometry(0.92, 0.41),
    ).rotation.x = -PI / 2
    let last
    return (val, x, y, z) => {
      frame.visible = !!val
      if (!val) return
      frame.position.set(x, y, z)
      if (val === last) return
      last = val
      const ctx = face.getContext('2d')
      ctx.fillStyle = dye(val)
      ctx.fillRect(0, 0, 512, 220)
      block.material = materials.get(dye(val))
      ctx.fillStyle = 'white'
      ctx.font = 'bold 150px sans-serif'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(val, 256, 120, 480)
      tex.needsUpdate = true
    }
  }
  const tiles = Array.from({ length: 5 }, () => tile(deck)),
    packet = tile(scene)
  const barrier = group(scene)
  for (const k of [-1, 1])
    box(barrier, '#e22d42', 0, 0, 0, 0.14, 1.02, 0.14).rotation.z = (k * PI) / 4
  let yaw = 0.37,
    zoom = 1,
    focus = false,
    start = null,
    width = 0,
    height = 0
  canvas.onpointerdown = (e) => {
    start = [e.clientX, yaw]
    canvas.setPointerCapture(e.pointerId)
  }
  canvas.onpointermove = (e) => {
    if (start) {
      yaw = start[1] - (e.clientX - start[0]) * 0.009
      host.dispatchEvent(new Event('rotate'))
    }
  }
  canvas.onpointerup = canvas.onpointercancel = () => (start = null)
  function control(cmd) {
    if (cmd === 'reset') {
      yaw = 0.37
      zoom = 1
      focus = false
    }
    if (cmd === 'zoomIn' || cmd === 'zoomOut')
      zoom = T.MathUtils.clamp(
        zoom * (cmd === 'zoomIn' ? 1.18 : 1 / 1.18),
        0.68,
        2.8,
      )
    if (cmd === 'focus') {
      focus = !focus
      zoom = 1
    }
  }
  function draw(s, u) {
    const w = host.clientWidth,
      h = host.clientHeight
    if (!w || !h) return
    if (w !== width || h !== height) {
      renderer.setSize(w, h, false)
      width = w
      height = h
    }
    const stack = s.layout === 'stack',
      leaving = s.from === 3,
      arriving = s.to === 3
    const t = u * 10,
      active = u >= 0.16 && u < 0.73
    const transfer = s.via != null,
      second = transfer && u >= 0.45
    const items =
      u < (leaving && !s.blocked ? 0.16 : transfer && !arriving ? 0.42 : 0.73)
        ? s.before
        : s.after
    const locate = (arr) =>
      stack ? arr.lastIndexOf(s.token) : arr.indexOf(s.token)
    function slot(arr, j) {
      return [
        stack ? 0 : (j - (arr.length - 1) / 2) * 1.1,
        0.94 + (stack ? j * 0.46 : 0),
        2.23,
      ]
    }
    tiles.forEach((f, j) => {
      const val = items[j]
      if (!val || (s.blocked && leaving && active && j === locate(items)))
        return f(null)
      const [x, y] = slot(items, j)
      const old = s.before.indexOf(val),
        next = s.after.indexOf(val)
      if (!s.blocked && active && old >= 0 && next >= 0) {
        const initial = slot(s.before, old),
          final = slot(s.after, next)
        const shift = T.MathUtils.smoothstep(u, 0.29, 0.57)
        return f(
          val,
          T.MathUtils.lerp(initial[0], final[0], shift),
          T.MathUtils.lerp(initial[1], final[1], shift),
          0,
        )
      }
      f(val, x, y, 0)
    })
    function pos(id, arr) {
      if (id < 3)
        return new T.Vector3((id - 1) * 3.65, office ? 1.52 : 1.16, 0.58)
      const j = locate(arr)
      return new T.Vector3(...slot(arr, j < 0 ? arr.length : j))
    }
    const a = pos(second ? s.via : s.from, s.before),
      b = pos(transfer && !second ? s.via : s.to, s.after)
    let progress = T.MathUtils.smoothstep(
      u,
      second ? 0.48 : 0.16,
      transfer && !second ? 0.42 : 0.73,
    )
    if (s.blocked) progress = 0.53 * Math.sin(progress * PI)
    const pt = a.clone().lerp(b, progress)
    pt.y += Math.sin(progress * PI) * 1.22
    if (!transfer && s.from === s.to) pt.z += Math.sin(progress * PI) * 0.83
    packet(
      active ||
        (!leaving && u < 0.16) ||
        (u >= 0.73 && (s.blocked ? !leaving : !arriving))
        ? s.token
        : null,
      pt.x,
      pt.y,
      pt.z,
    )
    barrier.visible = !!s.blocked && active
    barrier.position.copy(a).lerp(b, 0.65)
    barrier.position.y += 1.1
    const pivot = focus ? pt : new T.Vector3(0, 1.26, 0)
    const half = Math.max(4.94, (7.61 * h) / w) / (zoom * (focus ? 1.77 : 1))
    cam.top = half
    cam.bottom = -half
    cam.right = (half * w) / h
    cam.left = -cam.right
    cam.position.set(16 * Math.sin(yaw), 10.3, 16 * Math.cos(yaw)).add(pivot)
    cam.lookAt(pivot)
    cam.updateProjectionMatrix()
    cam.updateMatrixWorld()
    walls.visible = Math.cos(yaw) > 0.12
    const used = []
    for (const i of [s.speaker, ...[0, 1, 2].filter((j) => j !== s.speaker)]) {
      const { play, ring, anchor, label } = actors[i]
      play(t, i === s.speaker)
      ring.visible = i === s.speaker
      const v = anchor.clone().project(cam)
      label.classList.toggle('active', ring.visible)
      const x = ((v.x + 1) * w) / 2,
        y = ((1 - v.y) * h) / 2
      label.style.left = x + 'px'
      label.style.top = y + 'px'
      const dx = label.offsetWidth / 2,
        dy = label.offsetHeight
      const show =
        x > dx &&
        x < w - dx &&
        y > dy &&
        y < h &&
        !used.some(
          (r) =>
            Math.abs(x - r.x) < dx + r.dx + 4 && Math.abs(y - r.y) < dy + 3,
        )
      label.style.visibility = show ? 'visible' : 'hidden'
      if (show) used.push({ x, y, dx })
    }
    renderer.render(scene, cam)
  }
  return { draw, control }
}
