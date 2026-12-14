import * as T from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'

export type Parent = T.Object3D
export type Paint = string | T.Material
const materials = new Map<string, T.Material>(),
  geometries = new Map<string, T.BufferGeometry>()
export function material(c: Paint) {
  if (typeof c !== 'string') return c
  if (!materials.has(c))
    materials.set(c, new T.MeshStandardMaterial({ color: c, roughness: 0.86 }))
  return materials.get(c)!
}
function geo(key: string, factory: () => T.BufferGeometry) {
  if (!geometries.has(key)) geometries.set(key, factory())
  return geometries.get(key)!
}
export function group(parent: Parent, x = 0, y = 0, z = 0, angle = 0) {
  const g = new T.Group()
  parent.add(g)
  g.position.set(x, y, z)
  g.rotation.y = angle
  return g
}
function mesh(
  p: Parent,
  g: T.BufferGeometry,
  c: Paint,
  x: number,
  y: number,
  z: number,
  w = 1,
  h = 1,
  d = 1,
) {
  const m = new T.Mesh(g, material(c))
  p.add(m)
  m.position.set(x, y, z)
  m.scale.set(w, h, d)
  m.castShadow = m.receiveShadow = !(m.material instanceof T.MeshBasicMaterial)
  return m
}
export function box(
  p: Parent,
  c: Paint,
  x: number,
  y: number,
  z: number,
  w: number,
  h: number,
  d: number,
  r = 0,
) {
  return r
    ? mesh(
        p,
        geo([w, h, d, r].join(), () => new RoundedBoxGeometry(w, h, d, 1, r)),
        c,
        x,
        y,
        z,
      )
    : mesh(
        p,
        geo('cube', () => new T.BoxGeometry()),
        c,
        x,
        y,
        z,
        w,
        h,
        d,
      )
}
export function ball(
  p: Parent,
  c: Paint,
  x: number,
  y: number,
  z: number,
  w: number,
  h = w,
  d = w,
) {
  return mesh(
    p,
    geo('orb', () => new T.SphereGeometry(0.5, 16, 12)),
    c,
    x,
    y,
    z,
    w,
    h,
    d,
  )
}
export function cylinder(
  p: Parent,
  c: Paint,
  x: number,
  y: number,
  z: number,
  r: number,
  h: number,
  taper = 1,
  n = 20,
) {
  return mesh(
    p,
    geo('tube' + [taper, n], () => new T.CylinderGeometry(1, taper, 1, n)),
    c,
    x,
    y,
    z,
    r,
    h,
    r,
  )
}
export function hoop(
  p: Parent,
  c: Paint,
  x: number,
  y: number,
  z: number,
  r: number,
  t: number,
) {
  return mesh(
    p,
    geo('ring' + [r, t], () => new T.TorusGeometry(r, t, 8, 32)),
    c,
    x,
    y,
    z,
  )
}
export function paint(
  width: number,
  height: number,
  draw: (ctx: CanvasRenderingContext2D) => void,
) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  draw(canvas.getContext('2d')!)
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  map.anisotropy = 4
  const m = new T.MeshBasicMaterial({
    map,
    transparent: true,
    side: T.DoubleSide,
  })
  materials.set(m.uuid, m)
  return m
}
export function plane(
  p: Parent,
  c: Paint,
  x: number,
  y: number,
  z: number,
  w: number,
  h: number,
) {
  return mesh(
    p,
    geo('flat', () => new T.PlaneGeometry()),
    c,
    x,
    y,
    z,
    w,
    h,
  )
}
const blur = paint(128, 128, (ctx) => {
  const g = ctx.createRadialGradient(64, 64, 2, 64, 64, 64)
  g.addColorStop(0, 'rgba(45,29,23,.34)')
  g.addColorStop(0.55, 'rgba(60,42,28,.16)')
  g.addColorStop(1, 'rgba(52,42,20,0)')
  ctx.fillStyle = g
  ctx.fillRect(0, 0, 128, 128)
})
blur.depthWrite = false
export function shade(
  p: Parent,
  x: number,
  z: number,
  w: number,
  d: number,
  y = 0.047,
) {
  const m = plane(p, blur, x, y, z, w, d)
  m.rotation.x = -Math.PI / 2
  return m
}
// Bake static props per visibility group. Keep selection volumes and animated joints independent.
export function batch(root: Parent) {
  root.updateWorldMatrix(true, true)
  const inverse = root.matrixWorld.clone().invert(),
    buckets = new Map<string, T.Mesh[]>()
  root.traverse((o) => {
    if (!(o instanceof T.Mesh) || o.material.transparent || o.userData.dynamic)
      return
    const key = o.geometry.uuid + o.material.uuid
    if (!buckets.has(key)) buckets.set(key, [])
    buckets.get(key)!.push(o)
  })
  for (const list of buckets.values()) {
    if (list.length < 2) continue
    const first = list[0],
      instances = new T.InstancedMesh(
        first.geometry,
        first.material,
        list.length,
      )
    instances.castShadow = first.castShadow
    instances.receiveShadow = first.receiveShadow
    list.forEach((o, i) => {
      instances.setMatrixAt(i, inverse.clone().multiply(o.matrixWorld))
      o.removeFromParent()
    })
    root.add(instances)
  }
}
export function release(root: Parent) {
  root.traverse((o) => {
    if (o instanceof T.InstancedMesh) o.dispose()
  })
  for (const m of materials.values()) {
    if ('map' in m && m.map instanceof T.Texture) m.map.dispose()
    m.dispose()
  }
  for (const g of geometries.values()) g.dispose()
  geometries.clear()
  materials.clear()
}
