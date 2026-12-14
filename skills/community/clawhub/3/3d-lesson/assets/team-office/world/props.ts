import {
  group,
  box,
  ball,
  cylinder,
  hoop,
  paint,
  plane,
  shade,
  type Parent,
} from '../core/shapes'

export const wood = '#e7b77c',
  milk = '#fff8e9',
  dark = '#253849',
  steel = '#475969',
  teal = '#1f7772',
  orange = '#d9764c'
const foliage = ['#246754', '#4b965d', '#70a84f', '#39785a', '#81aa63']
export function plant(
  p: Parent,
  x: number,
  z: number,
  size = 1,
  y = 0.035,
  color = milk,
) {
  const g = group(p, x, y, z)
  g.scale.setScalar(size)
  shade(g, 0, 0, 1.12, 0.92, 0.007)
  cylinder(g, color, 0, 0.252, 0, 0.321, 0.5, 0.78)
  cylinder(g, color, 0, 0.49, 0, 0.337, 0.077, 0.99)
  cylinder(g, '#60412f', 0, 0.532, 0, 0.291, 0.017)
  for (let i = 0; i < 16; i++) {
    const leaf = group(g, 0, 0.5, 0, i * 2.39 + x)
    leaf.rotateX(0.21 + (0.84 * (i % 6)) / 5)
    const h = 0.7 + 0.58 * Math.cos(i * 3.79) ** 2 - (i % 5) * 0.05
    cylinder(leaf, foliage[i % 5], 0, h * 0.34, 0, 0.017, h * 0.65)
    ball(
      leaf,
      foliage[i % 5],
      0,
      h * 0.74,
      0,
      0.26,
      h * 0.63,
      0.097,
    ).rotation.x = 0.32
  }
}
export function mug(p: Parent, x: number, z: number, y: number, c = orange) {
  cylinder(p, c, x, y + 0.106, z, 0.092, 0.211, 0.92)
  cylinder(p, '#513728', x, y + 0.214, z, 0.08, 0.006)
  hoop(p, c, x + 0.098, y + 0.118, z, 0.064, 0.018)
}
export function notes(p: Parent, x: number, z: number, y: number, c = teal) {
  const g = group(p, x, y, z, 0.33)
  box(g, c, 0, 0.021, 0, 0.397, 0.043, 0.505, 0.015)
  box(g, milk, 0, 0.049, 0, 0.355, 0.015, 0.473)
  for (let i = 0; i < 5; i++)
    box(
      g,
      i === 0 ? teal : '#a0a9ad',
      -0.022,
      0.059,
      -0.135 + i * 0.06,
      0.213,
      0.003,
      0.018,
    )
  box(g, '#e6a547', 0.184, 0.073, 0.06, 0.026, 0.026, 0.284).rotation.y = -0.27
}
export function chair(
  p: Parent,
  x: number,
  z: number,
  angle: number,
  cloth = teal,
) {
  const g = group(p, x, 0, z, angle)
  shade(g, 0, 0, 1.49, 1.34)
  cylinder(g, steel, 0, 0.29, 0, 0.063, 0.39)
  for (let i = 0; i < 5; i++) {
    const leg = group(g, 0, 0.14, 0, Math.PI * 0.4 * i)
    box(leg, steel, 0, 0, 0.172, 0.055, 0.06, 0.343)
    ball(leg, dark, 0, -0.047, 0.326, 0.089, 0.115, 0.111)
  }
  box(g, cloth, 0, 0.466, 0, 0.696, 0.144, 0.643, 0.071)
  box(g, steel, 0, 0.644, -0.31, 0.1, 0.38, 0.07)
  box(g, cloth, 0, 0.893, -0.377, 0.69, 0.679, 0.126, 0.062).rotation.x = -0.122
  for (const s of [-1, 1]) {
    box(g, steel, s * 0.36, 0.573, 0, 0.044, 0.239, 0.052)
    box(g, cloth, s * 0.36, 0.707, 0, 0.074, 0.057, 0.365, 0.027)
  }
  return g
}
export function table(
  p: Parent,
  x: number,
  z: number,
  w: number,
  d: number,
  round = false,
) {
  const g = group(p, x, 0, z)
  shade(g, 0, 0, w * 1.38, d * 1.83)
  box(g, wood, 0, 0.817, 0, w, 0.129, d, round ? 0.064 : 0.038)
  box(g, '#c18a5c', 0, 0.743, 0, w - 0.071, 0.048, d - 0.071, 0.018)
  for (const s of [-1, 1]) {
    for (const t of [-1, 1]) {
      const dx = s * (w / 2 - 0.199),
        dz = t * (d / 2 - 0.157)
      box(
        g,
        round ? '#a86c43' : milk,
        dx,
        0.401,
        dz,
        0.102,
        0.733,
        0.101,
        0.018,
      )
      shade(g, dx, dz, 0.38, 0.4)
    }
    box(
      g,
      round ? '#a86c43' : milk,
      s * (w / 2 - 0.199),
      0.132,
      0,
      0.103,
      0.072,
      d - 0.236,
    )
  }
  return g
}
export function board(
  p: Parent,
  x: number,
  y: number,
  z: number,
  w: number,
  h: number,
  angle = 0,
) {
  const g = group(p, x, y, z, angle)
  box(g, '#b8835c', 0, 0, 0, w, h, 0.081, 0.038)
  box(g, '#fdfbf1', 0, 0, 0.043, w - 0.094, h - 0.105, 0.018)
  for (let i = 0; i < 3; i++) {
    const col = (i - 1) * w * 0.29
    box(g, steel, col, h * 0.329, 0.06, w * 0.183, h * 0.039, 0.016)
    if (i < 2)
      box(g, '#c1c9be', col + w * 0.149, 0, 0.057, 0.015, h * 0.77, 0.01)
    for (let j = 0; j < 5 - i; j++) {
      const note = group(
        g,
        col + ((j % 2) - 0.5) * w * 0.117,
        h * (0.155 - Math.floor(j / 2) * 0.21),
        0.069,
      )
      note.rotation.z = 0.116 * Math.sin(i + j * 4)
      box(
        note,
        ['#f4c44a', '#fa9077', '#76c9ad', '#aba0d7'][(i + j) % 4],
        0,
        0,
        0,
        w * 0.099,
        h * 0.165,
        0.015,
      )
    }
  }
}
export function content(
  title: string,
  sub: string = '',
  accent = '#56e1b0',
  style = 'code',
) {
  return paint(512, 300, (c) => {
    c.fillStyle = '#16283e'
    c.fillRect(0, 0, 512, 300)
    c.fillStyle = '#304967'
    c.fillRect(0, 0, 512, 33)
    ;['#ff9482', '#f4cf63', '#78e0bb'].forEach((col, i) => {
      c.fillStyle = col
      c.beginPath()
      c.arc(21 + i * 19, 17, 6, 0, 7)
      c.fill()
    })
    c.fillStyle = '#f6fbff'
    c.font = 'bold 37px Arial'
    c.fillText(title, 24, 87, 469)
    if (style === 'code') {
      for (let i = 0; i < 9; i++) {
        c.fillStyle = ['#72d7d4', '#b98adb', accent, '#eac76b'][i % 4]
        c.fillRect(
          27 + (i % 3) * 21,
          111 + i * 19,
          52 + Math.abs(Math.sin(i * 12)) * 192,
          7,
        )
        c.fillStyle = '#6e92ac'
        c.fillRect(338, 111 + i * 19, 70 + (i % 3) * 26, 6)
      }
    } else if (style === 'graph') {
      for (let i = 0; i < 12; i++) {
        c.fillStyle = i % 2 ? accent : '#5b9dcc'
        c.fillRect(28 + i * 39, 268, 27, -65 - 57 * Math.sin(i * 4) - i * 4)
      }
    } else {
      c.fillStyle = accent
      c.fillRect(22, 130, 468, 97)
      c.fillStyle = '#14273a'
      c.font = 'bold 40px Arial'
      c.fillText(sub, 39, 192, 432)
      c.fillStyle = accent
      c.fillRect(24, 255, 294, 7)
    }
  })
}
export const screenTypes = {
  process: content('Pix standard', 'Acceptance rule', '#73ead0', 'tag'),
  fix: content('Pending Pix', 'Cancel Pix', '#73ead0', 'tag'),
  pass: content('Test · v2', 'Passed', '#73ead0', 'tag'),
  progress: content('Pix plan', 'Under review', '#ffcc64', 'tag'),
  analysis: content('Performance', 'Pix review', '#73ead0', 'tag'),
  code: content('Development'),
  tests: content('Pix tests'),
  bank: content('Ipê Bank', 'External client', '#ffcf77', 'tag'),
  stats: content('Operations', '', '#58e9bf', 'graph'),
  plan: content('Delivery', '', '#f8bc62', 'graph'),
  request: content('Scheduled Pix', 'Send request', '#62e6c4', 'tag'),
  inbox: content('Fernanda', 'New message', '#ffcc64', 'tag'),
  server: content('Pix service', 'Can cancel', '#63efbc', 'tag'),
  screen: content('Pix screen', 'No button', '#ff976f', 'tag'),
  brief: content('Brief', 'Build Pix screen', '#ffde78', 'tag'),
  fail: content('Test failed', 'Defect 14', '#ff8477', 'tag'),
  meet: content('Meeting', 'Room 01', '#c6b6ff', 'tag'),
  late: content('Rescheduled', 'Fri  →  Mon', '#ffa071', 'tag'),
  compare: content('Original request', 'Until sent', '#64f0c7', 'tag'),
  check: content('Pending Pix', 'Cancel?', '#ffcc64', 'tag'),
}
export type Display = keyof typeof screenTypes
export function display(
  p: Parent,
  x: number,
  y: number,
  z: number,
  w: number,
  type: Display,
) {
  const g = group(p, x, y, z),
    h = w * 0.597
  box(g, dark, 0, 0, 0, w, h, 0.068, 0.031)
  const face = plane(g, screenTypes[type], 0, 0, 0.036, w - 0.066, h - 0.065)
  face.userData.dynamic = true
  box(g, '#92fff6', w * 0.393, -h * 0.48, 0.036, 0.046, 0.009, 0.004)
  return (v: Display) => {
    face.material = screenTypes[v]
  }
}
export function laptop(
  p: Parent,
  x: number,
  z: number,
  angle: number,
  type: Display,
) {
  const g = group(p, x, 0.902, z, angle)
  box(g, '#adb9c2', 0, 0, 0, 0.857, 0.041, 0.548, 0.02)
  box(g, dark, 0, 0.023, -0.07, 0.761, 0.018, 0.287)
  box(g, '#8695a1', 0, 0.021, 0.159, 0.223, 0.009, 0.123)
  const screen = group(g, 0, 0.012, -0.25)
  screen.rotation.x = -0.19
  return display(screen, 0, 0.254, 0, 0.857, type)
}
export function workstation(
  p: Parent,
  x: number,
  z: number,
  angle: number,
  w: number,
  kind: Display,
) {
  table(p, x, z, w, 1.27)
  const g = group(p, x, 0.884, z, angle)
  box(g, '#476474', 0, 0.013, 0.304, 1.292, 0.019, 0.571, 0.009)
  box(g, '#becad0', -0.119, 0.047, 0.39, 0.788, 0.057, 0.263, 0.021)
  for (let i = 0; i < 4; i++)
    for (let j = 0; j < 12; j++)
      box(
        g,
        dark,
        -0.455 + 0.061 * j,
        0.079,
        0.313 + 0.051 * i,
        0.052,
        0.012,
        0.041,
      )
  ball(g, milk, 0.451, 0.061, 0.399, 0.136, 0.083, 0.209)
  const screens = [-1, 1].map((s) => {
    const monitor = group(g, s * 0.456, 0, -0.199, -s * 0.197)
    box(monitor, steel, 0, 0.029, 0, 0.333, 0.049, 0.24, 0.014)
    box(monitor, steel, 0, 0.242, 0, 0.069, 0.419, 0.064)
    return display(
      monitor,
      0,
      0.571,
      0,
      0.92,
      s === -1 ? kind : kind === 'tests' ? 'stats' : 'code',
    )
  })
  plant(g, -w / 2 + 0.155, -0.283, 0.268, 0.007, '#faf2d8')
  mug(g, w / 2 - 0.324, 0.328, 0, kind === 'tests' ? '#a8a1de' : orange)
  notes(g, -w / 2 + 0.323, 0.291, 0)
  return screens[0]
}
