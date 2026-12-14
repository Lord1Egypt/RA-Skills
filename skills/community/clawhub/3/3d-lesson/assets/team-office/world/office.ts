import * as T from 'three'
import {
  group,
  box,
  ball,
  cylinder,
  paint,
  plane,
  shade,
  batch,
  type Parent,
} from '../core/shapes'
import {
  board,
  chair,
  table,
  plant,
  notes,
  mug,
  workstation,
  display,
  laptop,
  wood,
  milk,
  teal,
  dark,
  steel,
  orange,
} from './props'
import type { Name, Point } from '../learning/story'

export const rooms: [string, Point, string][] = [
  [
    'Meeting room',
    [-6.28, -3],
    'Fernanda visits Nuvia Tech to explain the bank’s requirements for the app.',
  ],
  [
    'Development',
    [-0.31, 3],
    'Ana builds the service. Pedro builds the customer interface.',
  ],
  [
    'Project management',
    [-1.34, -3.6],
    'Mariana uses the task board to track deadlines and assignments.',
  ],
  [
    'Quality',
    [6.4, 3],
    'Lucas follows the steps a customer would take to schedule a transfer.',
  ],
  [
    'Infrastructure',
    [6.92, -3.69],
    'Rafael monitors the development, staging and production environments.',
  ],
  [
    'Organizational processes',
    [2.95, -4],
    'Juliana maintains templates and collects lessons learned.',
  ],
  [
    'Lounge',
    [-6.62, 3.13],
    'The team takes breaks here. Informal conversations can leave out important details.',
  ],
]
export type Target = {
  title: string
  detail: string
  point: Point
  owner?: Name
  person?: Name
  room?: number
}
export function office(scene: Parent) {
  const body = group(scene),
    back = group(scene),
    left = group(scene),
    panels = group(scene)
  const targets: T.Mesh[] = [],
    seats: Partial<Record<Name, T.Group>> = {}
  function hit(
    x: number,
    y: number,
    z: number,
    w: number,
    h: number,
    d: number,
    target: Target,
  ) {
    const volume = box(scene, dark, x, y, z, w, h, d)
    volume.visible = false
    volume.userData.target = target
    targets.push(volume)
    return volume
  }
  function roomTarget(
    n: number,
    x: number,
    y: number,
    z: number,
    w: number,
    h: number,
    d: number,
    title: string,
    owner?: Name,
  ) {
    return hit(x, y, z, w, h, d, {
      title,
      owner,
      detail: rooms[n][2],
      point: [x, z],
      room: n,
    })
  }
  // Laminated plinth, individual oak boards, carpet insets and a shadow under the model.
  box(body, '#a0b4ac', 0, -0.402, 0, 18.23, 0.241, 11.69, 0.11)
  box(body, '#faf5df', 0, -0.223, 0, 18.31, 0.365, 11.76, 0.123)
  box(body, '#ad805c', 0, -0.044, 0, 18.08, 0.112, 11.51, 0.04)
  for (let i = 0; i < 26; i++) {
    const offset = (i % 3) * 1.19
    for (let j = -1; j < 5; j++) {
      const a = Math.max(-9, -9 + j * 3.6 + offset),
        b = Math.min(9, -9 + (j + 1) * 3.6 + offset)
      if (b > a)
        box(
          body,
          ['#efcd9e', '#f6d5a8', '#f4d1a1', '#f8daad', '#f4d4a8'][
            (i * 9 + j + 8) % 5
          ],
          (a + b) / 2,
          0.019,
          -5.75 + ((i + 0.5) * 11.5) / 26,
          b - a - 0.012,
          0.03,
          11.5 / 26 - 0.009,
        )
    }
  }
  const carpet = (x: number, z: number, w: number, d: number, c: string) => {
    box(body, c, x, 0.038, z, w, 0.012, d)
    for (const s of [-1, 1]) {
      box(
        body,
        '#ffffff',
        x,
        0.045,
        z + s * (d / 2 - 0.1),
        w - 0.206,
        0.001,
        0.013,
      )
      box(
        body,
        '#ffffff',
        x + s * (w / 2 - 0.1),
        0.045,
        z,
        0.013,
        0.001,
        d - 0.2,
      )
    }
  }
  carpet(-6.21, -3.13, 5.52, 5.1, '#8cbab0')
  carpet(6.84, -3.51, 4.29, 4.31, '#9ab2c2')
  carpet(-6.91, 3.53, 3.99, 3.83, '#e7ac76')
  carpet(6.42, 3.09, 4.57, 4.57, '#bcbcd5')
  carpet(-0.28, 3.2, 6.94, 4.13, '#cadaaf')
  // The perimeter walls have their own batches so they can be cut away on rotation.
  const sky = paint(512, 300, (c) => {
    const grad = c.createLinearGradient(0, 0, 0, 300)
    grad.addColorStop(0, '#98d7ed')
    grad.addColorStop(1, '#fffae8')
    c.fillStyle = grad
    c.fillRect(0, 0, 512, 300)
    for (let i = 0; i < 16; i++) {
      c.fillStyle = i % 2 ? '#d3ebef' : '#bfdee8'
      c.fillRect(i * 37, 137 + 63 * Math.sin(i * 43), 62, 290)
    }
    for (let i = 0; i < 12; i++) {
      c.fillStyle = i % 2 ? '#a1cfb3' : '#c2dfb8'
      c.beginPath()
      c.arc(i * 52, 287 + 24 * Math.sin(i * 6.7), 52, 0, 7)
      c.fill()
    }
  })
  const wall = (g: Parent, len: number) => {
    box(g, '#ebebd9', 0, 1.619, 0, len, 3.32, 0.212, 0.046)
    box(g, milk, 0, 3.288, 0, len + 0.05, 0.113, 0.27, 0.035)
    box(g, '#a6754c', 0, 0.165, 0.117, len, 0.254, 0.097)
  }
  const rear = group(back, 0, 0, -5.75),
    side = group(left, -9.02, 0, 0, Math.PI / 2)
  wall(rear, 18.18)
  wall(side, 11.64)
  function windowBay(parent: Parent, x: number, w: number, n: number) {
    const g = group(parent, x, 1.94, 0.141)
    box(g, '#4d777a', 0, 0, 0, w + 0.118, 2.282, 0.09)
    plane(g, sky, 0, 0, 0.05, w, 2.166)
    for (let i = 0; i <= n; i++)
      box(g, milk, w * (i / n - 0.5), 0, 0.099, 0.077, 2.27, 0.102)
    box(g, milk, 0, 0.631, 0.103, w, 0.05, 0.087)
    box(g, milk, 0, -1.14, 0.134, w + 0.21, 0.096, 0.36)
  }
  windowBay(side, 2.48, 5.51, 4)
  windowBay(rear, -4.21, 2.03, 2)
  windowBay(rear, 3.2, 2.71, 2)
  box(rear, '#327a77', -6.927, 1.674, 0.139, 3.34, 3.17, 0.06)
  for (let i = 0; i < 7; i++)
    box(rear, wood, -8.76 + 0.107 * i, 1.642, 0.187, 0.068, 3.18, 0.092)
  const tv = display(rear, -6.685, 1.978, 0.286, 2.385, 'bank')
  const tvTarget = roomTarget(
    0,
    -6.68,
    1.98,
    -5.42,
    2.4,
    1.48,
    0.22,
    'Meeting display',
  )
  board(rear, -1.413, 1.966, 0.157, 2.91, 1.72)
  roomTarget(2, -1.4, 2, -5.54, 3, 1.7, 0.22, 'Task board')
  // Wood battens and an illuminated wordmark.
  for (let i = 0; i < 13; i++)
    box(rear, wood, 0.133 + i * 0.134, 1.68, 0.173, 0.097, 3.19, 0.151)
  box(rear, '#155c60', 0.947, 2.235, 0.289, 1.739, 1.044, 0.135, 0.054)
  plane(
    rear,
    paint(512, 256, (c) => {
      c.fillStyle = '#f3fff0'
      c.font = 'bold 152px Arial'
      c.textAlign = 'center'
      c.fillText('nuvia', 256, 164)
    }),
    0.947,
    2.23,
    0.362,
    1.622,
    0.85,
  )
  const clock = group(side, -0.848, 2.51, 0.133)
  cylinder(clock, dark, 0, 0, 0, 0.422, 0.12).rotation.x = Math.PI / 2
  cylinder(clock, milk, 0, 0, 0.071, 0.379, 0.04).rotation.x = Math.PI / 2
  box(clock, dark, 0, 0.12, 0.104, 0.035, 0.24, 0.01)
  box(clock, dark, 0.099, -0.026, 0.104, 0.209, 0.032, 0.013).rotation.z = -0.24
  board(side, -3.518, 1.855, 0.183, 3.372, 1.655)
  roomTarget(6, -8.83, 1.84, 3.5, 0.29, 1.74, 3.4, 'Team board')
  const glass = new T.MeshStandardMaterial({
    color: '#91d9de',
    transparent: true,
    opacity: 0.21,
    depthWrite: false,
  })
  function screenWall(x: number, z: number, d: number) {
    const g = group(panels, x, 0, z)
    const pane = box(g, glass, 0, 1.495, 0, 0.056, 2.98, d)
    pane.castShadow = false
    for (const k of [-1, 0, 1])
      box(g, steel, 0, 1.51, (k * d) / 2, 0.079, 2.984, 0.071)
    for (const y of [0.121, 2.97])
      box(g, steel, 0, y, 0, 0.094, 0.103, d + 0.07)
    for (const y of [1.11, 1.24]) box(g, '#e3f3ec', 0, y, 0, 0.067, 0.058, d)
  }
  screenWall(-3.441, -4.036, 3.07)
  screenWall(4.693, -4.01, 3.163)
  // Conference room.
  table(body, -6.38, -3.15, 3.39, 1.36, true)
  seats.Fernanda = chair(scene, -6.466, -4.172, 0, '#28575b')
  for (const x of [-7.31, -5.53]) chair(body, x, -1.96, Math.PI, '#427572')
  chair(body, -8.491, -3.12, Math.PI / 2, '#427572')
  const client = laptop(body, -6.466, -3.484, Math.PI, 'request')
  mug(body, -7.31, -3.459, 0.89, teal)
  plant(body, -4.999, -3.571, 0.317, 0.887)
  notes(body, -5.3, -3.17, 0.891)
  notes(body, -7.308, -2.816, 0.893, orange)
  roomTarget(0, -6.44, 1.19, -3.479, 1, 0.649, 0.628, 'Bank laptop', 'Fernanda')
  roomTarget(0, -6.38, 0.562, -3.15, 3.43, 0.891, 1.36, 'Meeting table')
  plant(body, -8.361, -5.008, 1.293)
  // Project management.
  table(body, -1.084, -2.836, 2.764, 1.105)
  seats.Mariana = chair(scene, -1.099, -3.739, 0, '#283e52')
  const manager = laptop(body, -1.099, -3.008, Math.PI, 'plan')
  notes(body, -0.201, -2.713, 0.89)
  mug(body, -1.75, -3.072, 0.885, teal)
  plant(body, -2.136, -2.568, 0.421, 0.891, orange)
  roomTarget(
    2,
    -1.084,
    0.845,
    -2.835,
    2.763,
    1.412,
    1.12,
    'Delivery schedule',
    'Mariana',
  )
  plant(body, 0.526, -4.807, 0.919)
  // Process library.
  function shelf(x: number, z: number, angle: number) {
    const g = group(body, x, 0, z, angle)
    box(g, '#a9764f', 0, 0.925, -0.229, 2.554, 1.842, 0.093)
    for (const k of [-1, 0, 1])
      box(g, wood, k * 1.275, 0.94, 0, 0.082, 1.837, 0.561)
    for (let i = 0; i < 4; i++) {
      box(g, wood, 0, 0.156 + i * 0.563, 0, 2.628, 0.074, 0.584)
      if (i === 3) continue
      for (let j = 0; j < 14; j++) {
        const dx = (j - 6.5) * 0.168,
          h = 0.318 + 0.113 * Math.cos(j + i) ** 2
        const c = [teal, '#d67d59', milk, '#eab556', steel, '#83a197'][
          Math.abs(Math.floor(12 * Math.sin(i + j * 65))) % 6
        ]
        if ((j + i * 3) % 8 !== 0) {
          box(
            g,
            c,
            dx,
            0.196 + 0.563 * i + h / 2,
            0.041,
            0.139,
            h,
            0.349,
            0.015,
          )
          box(g, milk, dx, 0.262 + 0.563 * i, 0.217, 0.085, 0.037, 0.011)
        }
      }
    }
    plant(g, 0.816, 0, 0.46, 1.883)
    plant(g, -0.944, 0.003, 0.31, 1.883, orange)
  }
  shelf(3.036, -5.204, 0)
  table(body, 2.745, -2.263, 2.76, 0.924)
  notes(body, 2.056, -2.215, 0.896)
  notes(body, 2.413, -2.147, 0.904, orange)
  const library = laptop(body, 3.382, -2.301, 2.767, 'plan')
  roomTarget(5, 3.031, 1.13, -5.21, 2.646, 2.3, 0.62, 'Process library')
  roomTarget(
    5,
    2.744,
    0.833,
    -2.26,
    2.8,
    1.45,
    0.945,
    'Document templates',
    'Juliana',
  )
  // Server room.
  box(rear, '#678b96', 6.804, 1.668, 0.128, 4.21, 3.201, 0.04)
  const lamps: Parent[] = []
  for (let i = 0; i < 3; i++) {
    const x = 5.495 + 1.058 * i
    box(body, '#243341', x, 1.29, -4.945, 0.966, 2.501, 0.974, 0.047)
    box(body, '#516479', x, 1.292, -4.451, 0.891, 2.387, 0.038)
    for (let j = 0; j < 10; j++) {
      const y = 0.263 + 0.225 * j
      box(body, dark, x, y, -4.397, 0.818, 0.178, 0.124, 0.018)
      for (let k = 0; k < 6; k++)
        box(
          body,
          '#111c32',
          x - 0.31 + k * 0.066,
          y,
          -4.329,
          0.028,
          0.092,
          0.01,
        )
      box(body, '#7effd2', x + 0.29, y, -4.322, 0.067, 0.039, 0.01)
      if (j % 2 === 1)
        lamps.push(
          box(scene, '#fff093', x + 0.168, y, -4.316, 0.053, 0.039, 0.025),
        )
    }
    roomTarget(
      4,
      x,
      1.28,
      -4.93,
      0.992,
      2.536,
      0.99,
      ['Development', 'Staging', 'Production'][i],
    )
  }
  table(body, 7.059, -2.07, 2.898, 0.948)
  const ops = group(body, 7.059, 0.889, -2.071)
  for (const s of [-1, 1]) {
    box(ops, steel, s * 0.558, 0.273, 0, 0.054, 0.491, 0.065)
    display(ops, s * 0.558, 0.576, 0, 1.079, s === -1 ? 'stats' : 'code')
  }
  roomTarget(4, 7.06, 0.949, -2.07, 2.924, 1.703, 0.99, 'Monitoring', 'Rafael')
  // Open studio and quality lab.
  const ana = workstation(body, -2, 2.653, 0, 2.52, 'code')
  const pedro = workstation(body, 1.411, 2.653, 0, 2.52, 'code')
  const lucas = workstation(body, 6.331, 2.653, 0, 2.87, 'tests')
  for (const [name, x, c] of [
    ['Ana', -2, teal],
    ['Pedro', 1.411, orange],
    ['Lucas', 6.331, '#66639c'],
  ] as const) {
    seats[name] = chair(scene, x, 3.677, Math.PI, c)
    roomTarget(
      name === 'Lucas' ? 3 : 1,
      x,
      0.938,
      2.653,
      name === 'Lucas' ? 2.87 : 2.52,
      1.76,
      1.29,
      'Workstation · ' + name,
      name,
    )
  }
  function divider(x: number, z: number, d: number) {
    box(body, wood, x, 0.404, z, 0.54, 0.744, d, 0.042)
    box(body, '#7f644d', x, 0.766, z, 0.446, 0.069, d - 0.065)
    for (let i = 0; i < d * 4; i++) {
      const t = z - d / 2 + 0.116 + i * 0.244
      for (let j = 0; j < 4; j++) {
        const leaf = ball(
          body,
          ['#4d854b', '#6caa57', '#3c7555', '#82a944'][j],
          x + 0.091 * Math.cos(j * 2.1),
          0.928,
          t,
          0.159,
          0.517 + 0.117 * Math.sin(i * 17),
          0.165,
        )
        leaf.rotation.z = Math.sin(j * 31 + i) * 0.566
      }
    }
  }
  divider(3.724, 3.387, 3.986)
  divider(-4.5, 3.29, 3.49)
  plant(body, 8.397, 4.74, 1.312, 0.039, orange)
  plant(body, -0.17, 5.072, 0.776)
  plant(body, 8.404, -0.818, 1.18)
  // Lounge with upholstery, coffee machine and fluted counter.
  const couch = group(body, -6.382, 0, 2.381)
  shade(couch, 0, 0, 3.91, 1.767)
  box(couch, '#246358', 0, 0.338, 0, 2.821, 0.431, 1.065, 0.1)
  box(couch, '#377e70', 0, 0.739, -0.438, 2.842, 0.986, 0.277, 0.13)
  for (const s of [-1, 1]) {
    box(couch, '#489781', s * 0.619, 0.57, 0.083, 1.193, 0.249, 0.873, 0.092)
    box(
      couch,
      '#458c79',
      s * 0.609,
      0.91,
      -0.273,
      1.188,
      0.688,
      0.299,
      0.123,
    ).rotation.x = -0.192
    box(couch, '#347669', s * 1.354, 0.677, 0, 0.271, 0.549, 1.078, 0.12)
    const pillow = box(
      couch,
      s === 1 ? '#fac358' : '#fff0df',
      s * 0.916,
      0.92,
      0.059,
      0.479,
      0.49,
      0.217,
      0.099,
    )
    pillow.rotation.set(-0.328, 0, -0.29 * s)
  }
  roomTarget(6, -6.385, 0.62, 2.373, 2.832, 1.21, 1.163, 'Team sofa')
  cylinder(body, wood, -6.36, 0.515, 4.201, 0.762, 0.127)
  cylinder(body, milk, -6.36, 0.267, 4.201, 0.341, 0.418, 1.27)
  shade(body, -6.36, 4.201, 2, 1.97)
  plant(body, -6.594, 4.016, 0.361, 0.58)
  notes(body, -6.133, 4.302, 0.58)
  const counter = group(body, -8.465, 0, 0.142, Math.PI / 2)
  box(counter, '#c38857', 0, 0.475, 0, 2.311, 0.89, 0.871, 0.051)
  for (let i = 0; i < 22; i++)
    box(counter, wood, -1.081 + 0.104 * i, 0.474, 0.449, 0.059, 0.807, 0.053)
  box(counter, milk, 0, 0.946, 0, 2.41, 0.105, 1.002, 0.047)
  box(counter, dark, 0.567, 1.393, 0, 0.799, 0.778, 0.655, 0.081)
  box(counter, steel, 0.567, 1.438, 0.331, 0.687, 0.569, 0.086)
  box(counter, '#161e26', 0.567, 1.326, 0.373, 0.449, 0.36, 0.057)
  mug(counter, 0.567, 0.422, 1.12, milk)
  mug(counter, -0.209, 0, 1.001, orange)
  plant(counter, -0.801, 0.05, 0.536, 1.002)
  roomTarget(6, -8.42, 1, 0.142, 0.988, 1.87, 2.391, 'Coffee station')
  plant(body, -8.429, 4.786, 1.281)
  for (const g of [body, back, left, panels]) batch(g)
  return {
    back,
    left,
    panels,
    targets,
    tvTarget,
    seats,
    lamps,
    displays: { client, ana, pedro, lucas, manager, tv, library },
  }
}
