import * as T from 'three'
import {
  box as b,
  ball as orb,
  cylinder as cyl,
  hoop,
  group as g,
  shade,
  paint,
  plane,
  batch,
} from '../core/shapes'
import { espresso, pass, pos, chairs, queue } from '../simulation/movement'
import { code, start, clock } from '../simulation/engine'
import { ease, clamp } from '../core/math'
const green = '#204e3d',
  olive = '#657657',
  oak = '#bc7945',
  honey = '#de9e62',
  dark = '#633c29',
  ink = '#292e31',
  tile = '#f8e6c8',
  gold = '#ffb438',
  cream = '#fff6dc',
  red = '#be5036',
  black = '#172522',
  sage = '#94b593'
const steel = new T.MeshStandardMaterial({
  color: '#bfcbc9',
  metalness: 0.32,
  roughness: 0.24,
})
const glass = new T.MeshStandardMaterial({
  color: '#99e1e3',
  roughness: 0.14,
  transparent: true,
  opacity: 0.18,
  depthWrite: false,
})
const bulb = new T.MeshBasicMaterial({ color: '#fff3b6' })
const on = new T.MeshBasicMaterial({ color: '#6affb8' })
const tau = Math.PI * 2
function text(p, x, y, z, w, h, title, color = cream, bg = green, size = 0.66) {
  const H = 128,
    W = Math.round((w / h) * H)
  const mat = paint(W, H, (c) => {
    if (bg) {
      c.fillStyle = bg
      c.fillRect(0, 0, W, H)
    }
    c.fillStyle = color
    c.font = 'bold ' + size * H + 'px Arial'
    c.textAlign = 'center'
    c.textBaseline = 'middle'
    c.fillText(title, W / 2, H * 0.54, W * 0.94)
  })
  return plane(p, mat, x, y, z, w, h)
}
function logo(p, x, y, z, k) {
  const l = g(p, x, y, z)
  l.scale.setScalar(k)
  for (let j = 0; j < 11; j++) {
    const a = (j * Math.PI) / 10
    b(
      l,
      gold,
      0.48 * Math.cos(a),
      0.48 * Math.sin(a),
      0,
      0.048,
      0.14,
      0.045,
      0.02,
    ).rotation.z = a - Math.PI / 2
  }
  cyl(l, gold, 0, 0, 0, 0.35, 0.044, 1, 36).rotation.x = Math.PI / 2
  b(l, green, 0, -0.18, 0.034, 1, 0.37, 0.032)
  orb(l, cream, 0, -0.1, 0.093, 0.71, 0.42, 0.083)
  hoop(l, cream, 0.332, -0.098, 0.09, 0.115, 0.035)
  b(l, green, 0, 0.034, 0.135, 0.8, 0.12, 0.014)
  b(l, cream, 0, -0.37, 0.091, 0.85, 0.04, 0.051, 0.02)
}
function plant(p, x, z, k, y = 0) {
  const l = g(p, x, y, z)
  l.scale.setScalar(k)
  cyl(l, '#c16241', 0, 0.307, 0, 0.4, 0.61, 0.76)
  cyl(l, '#ed9969', 0, 0.568, 0, 0.433, 0.112)
  cyl(l, dark, 0, 0.632, 0, 0.375, 0.018)
  for (let i = 0; i < 15; i++) {
    const a = g(l, 0, 0.6, 0, 2.4 * i)
    const branch = g(a)
    branch.rotation.x = 0.15 + i * 0.068
    cyl(branch, '#416533', 0, 0.42, 0, 0.019, 0.82)
    orb(
      branch,
      ['#356847', '#679343', '#235339', '#93a948'][i % 4],
      0,
      0.99 + (i % 3) * 0.18,
      0,
      0.29,
      0.87,
      0.088,
    ).rotation.x = 0.21
  }
  if (!y) shade(p, x, z, k * 1.6, k * 1.6)
}
function cup(p, x, y, z, k = 1) {
  const m = g(p, x, y, z)
  m.scale.setScalar(k)
  cyl(m, cream, 0, 0.02, 0, 0.176, 0.028)
  cyl(m, cream, 0, 0.112, 0, 0.112, 0.164, 0.74)
  hoop(m, cream, 0.111, 0.129, 0, 0.048, 0.014)
  cyl(m, dark, 0, 0.195, 0, 0.096, 0.008)
  return m
}
function bag(p, x, y, z, j) {
  const col = [green, red, '#e3b465', cream][j % 4]
  b(p, col, x, y + 0.226, z, 0.285, 0.438, 0.213, 0.03)
  b(p, col, x, y + 0.456, z, 0.29, 0.085, 0.057, 0.012)
  orb(p, j % 4 === 2 ? dark : gold, x, y + 0.26, z + 0.111, 0.121, 0.121, 0.022)
  b(p, j % 4 === 3 ? red : cream, x, y + 0.136, z + 0.112, 0.162, 0.02, 0.008)
}
function monitor(p, x, y, z) {
  const m = g(p, x, y, z)
  b(m, ink, 0, 0.024, 0, 0.37, 0.044, 0.24, 0.02)
  cyl(m, steel, 0, 0.146, 0, 0.041, 0.25)
  b(m, ink, 0, 0.35, 0, 0.73, 0.448, 0.082, 0.029)
  b(m, '#b8e4d7', 0, 0.35, 0.043, 0.66, 0.384, 0.01)
  for (let i = 0; i < 6; i++)
    b(
      m,
      i % 2 ? green : olive,
      -0.233 + i * 0.09,
      0.21 + i * 0.019,
      0.056,
      0.055,
      0.04 + i * 0.04,
      0.006,
    )
  b(m, ink, 0, 0.015, 0.26, 0.565, 0.035, 0.159, 0.016)
  return m
}
function counter(p, x, z, w, d, k = 1) {
  b(p, dark, x, 0.094, z, w - 0.09, 0.18, d - 0.07, 0.038)
  b(p, oak, x, 0.536 * k, z, w - 0.08, 0.88 * k, d - 0.08, 0.03)
  for (let j = 0; j < Math.floor(w / 0.119); j++)
    b(
      p,
      j % 4 === 0 ? '#ca864b' : honey,
      x - w / 2 + 0.079 + j * 0.119,
      0.537 * k,
      z + d / 2 - 0.021,
      0.084,
      0.804 * k,
      0.049,
      0.008,
    )
  b(p, dark, x, 0.942 * k, z, w + 0.03, 0.074 * k, d + 0.026, 0.024)
  b(p, tile, x, 0.994 * k, z, w + 0.095, 0.094 * k, d + 0.09, 0.026)
  shade(p, x, z, w * 1.19, d * 1.98)
}
function pendant(p, x, z, k = 1) {
  const m = g(p, x, 3.46, z)
  cyl(m, black, 0, 0.42, 0, 0.016, 0.86)
  cyl(m, oak, 0, 0, 0, 0.091, 0.26)
  cyl(m, green, 0, -0.27, 0, 0.154 * k, 0.32, 0.44 / 0.154)
  cyl(m, gold, 0, -0.437, 0, 0.443 * k, 0.038)
  orb(m, bulb, 0, -0.454, 0, 0.3, 0.23, 0.3)
}
function painting(p, x, y, z, j, k = 1) {
  const q = g(p, x, y, z)
  q.scale.setScalar(k)
  b(q, dark, 0, 0, 0, 1.47, 1.85, 0.078, 0.03)
  b(q, cream, 0, 0, 0.046, 1.39, 1.77, 0.025)
  const art = paint(300, 390, (c) => {
    c.fillStyle = [red, olive, '#e9b358'][j]
    c.fillRect(0, 0, 300, 390)
    c.fillStyle = '#ffe7bc'
    c.beginPath()
    c.arc(150, 133, 94, 0, tau)
    c.fill()
    c.fillStyle = green
    c.beginPath()
    c.arc(94, 315, 167, Math.PI, tau)
    c.fill()
    c.fillStyle = dark
    c.beginPath()
    c.arc(246, 315, 146, Math.PI, tau)
    c.fill()
    c.fillStyle = cream
    c.font = 'bold 32px Georgia'
    c.textAlign = 'center'
    c.fillText(['TORRA', 'AROMA', 'ORIGEM'][j], 150, 365)
  })
  plane(q, art, 0, 0, 0.064, 1.23, 1.566)
}
export function cafe(scene) {
  const back = g(scene),
    left = g(scene),
    solid = g(scene),
    lamps = g(scene),
    targets = [],
    motions = []
  function hit(title, key, x, z, w, d, y = 1, h = 2) {
    const m = b(scene, ink, x, y, z, w, h, d)
    m.visible = false
    m.userData.target = { title, key, point: [x, z] }
    targets.push(m)
  }
  b(solid, dark, 0.2, -0.277, 0.1, 18.65, 0.51, 13.47, 0.135)
  b(solid, oak, 0.2, -0.143, 0.1, 18.67, 0.189, 13.48, 0.067)
  b(solid, '#b47950', 0.2, -0.043, 0.1, 18.6, 0.08, 13.39)
  const woods = [
    '#dfa96d',
    '#ecbc88',
    '#e7b27c',
    '#e6af77',
    '#eabd87',
    '#efbf8c',
  ]
  for (let i = 0; i < 32; i++) {
    const z = -6.39 + i * 0.418
    for (let j = -1; j < 6; j++) {
      let l = Math.max(-9.09, -9.09 + 3.46 * j + (i % 3) * 1.15),
        r = Math.min(9.49, -9.09 + 3.46 * (j + 1) + (i % 3) * 1.15)
      if (r > l)
        b(
          solid,
          woods[(i * 7 + j * 13 + 9) % 6],
          (l + r) / 2,
          0.005,
          z,
          r - l - 0.012,
          0.064,
          0.407,
        )
    }
  }
  // Passeio, porta deslizante e caixilhos.
  b(solid, '#938b79', -10.39, -0.25, 0.1, 2.58, 0.489, 13.4, 0.066)
  for (let i = 0; i < 12; i++)
    for (let j = 0; j < 2; j++)
      b(
        solid,
        j === i % 2 ? '#cec7af' : '#ddd6c2',
        -11.03 + j * 1.28,
        0.008,
        -6.03 + i * 1.115,
        1.264,
        0.059,
        1.098,
        0.025,
      )
  for (const z of [-5.98, -3.6, -1.25, 0.73, 4.05, 6.61])
    b(left, green, -8.94, 2.04, z, 0.21, 4.08, 0.139)
  for (const [z, w] of [
    [-2.65, 6.67],
    [5.33, 2.51],
  ]) {
    b(left, olive, -8.94, 0.325, z, 0.19, 0.61, w)
    b(left, glass, -8.94, 2.14, z, 0.06, 3.04, w)
    for (const y of [0.65, 2.88, 3.72])
      b(left, green, -8.94, y, z, 0.184, 0.095, w)
    for (let i = 0; i < w; i += 1.12)
      b(left, green, -8.94, 2.21, z - w / 2 + i, 0.081, 3.05, 0.054)
    b(left, honey, -8.94, 0.652, z, 0.42, 0.094, w)
  }
  b(left, green, -8.94, 3.926, 0.1, 0.29, 0.36, 13.47)
  const facade = g(left, -8.94, 3.39, 2.4, Math.PI / 2)
  b(facade, green, 0, 0, 0, 3.57, 0.838, 0.265, 0.055)
  for (let sign of [-1, 1])
    text(
      g(facade, 0, 0, sign * 0.142, sign < 0 ? Math.PI : 0),
      0,
      0,
      0,
      3.13,
      0.67,
      'CAFÉ SOL',
      cream,
      null,
    )
  const doors = [-1, 1].map((sign) => {
    const panel = g(left, -8.94, 0, 2.4)
    b(panel, glass, 0, 1.5, 0, 0.061, 2.91, 1.61)
    for (let side of [-1, 1]) {
      b(panel, dark, 0, 1.5, side * 0.795, 0.105, 2.96, 0.065)
      b(panel, oak, 0, 1.5 + side * 1.41, 0, 0.103, 0.103, 1.62)
    }
    b(panel, gold, 0.063, 1.3, -sign * 0.672, 0.077, 0.62, 0.068)
    return panel
  })
  hit('Entrada', 'door', -8.94, 2.4, 0.32, 3.3, 1.48, 2.96)
  for (const z of [-5.5, -1.2, 5.88]) plant(solid, -9.63, z, 0.87)
  plant(solid, -8.14, -5.34, 1.33)
  // Parede de fundo, azulejos, letreiro, cardápio e escritório.
  b(back, '#efd6ae', 0.18, 2.1, -6.47, 18.69, 4.26, 0.228, 0.04)
  b(back, olive, 0.56, 2.11, -6.313, 9.26, 4.22, 0.103)
  b(back, green, 0.57, 2.78, -6.237, 4.32, 2.63, 0.11, 0.043)
  logo(back, -0.82, 3.08, -6.15, 0.9)
  text(back, 1.07, 3.1, -6.166, 2.5, 0.715, 'Café Sol', cream, null, 0.81)
  text(
    back,
    0.57,
    2.54,
    -6.166,
    3.17,
    0.266,
    'C A F É S   E S P E C I A I S',
    gold,
    null,
  )
  b(back, oak, 0.18, 4.23, -6.46, 18.83, 0.139, 0.366, 0.061)
  for (let i = 0; i < 4; i++)
    for (let j = 0; j < 26; j++)
      b(
        back,
        i % 2 ? '#e4e5c4' : '#f7efd5',
        -4.13 + j * 0.36 + (i % 2) * 0.18,
        1.2 + i * 0.219,
        -6.206,
        0.351,
        0.209,
        0.059,
        0.009,
      )
  const menu = g(back, -5.98, 2.92, -6.18)
  b(menu, oak, 0, 0, 0, 3.9, 1.93, 0.131, 0.035)
  b(menu, '#213b31', 0, 0, 0.079, 3.74, 1.79, 0.033)
  text(menu, 0, 0.61, 0.103, 3.23, 0.31, 'C A R D Á P I O', gold, null)
  ;[
    'Expresso          R$ 6',
    'Café com leite     R$ 8',
    'Pão de queijo     R$ 5',
    'Bolo do dia        R$ 9',
  ].forEach((s, i) =>
    text(menu, 0, 0.252 - i * 0.31, 0.104, 2.64, 0.32, s, cream, null),
  )
  for (let j = 0; j < 2; j++)
    painting(back, 3.42 + j * 1.24, 3.07, -6.145, j, 0.76)
  painting(back, 6.38, 2.97, -6.21, 2, 1.13)
  const wallClock = g(back, -2.85, 3.13, -6.114)
  cyl(wallClock, dark, 0, 0, 0, 0.575, 0.123, 1, 40).rotation.x = Math.PI / 2
  cyl(wallClock, cream, 0, 0, 0.071, 0.51, 0.061, 1, 40).rotation.x =
    Math.PI / 2
  for (let j = 0; j < 12; j++) {
    const h = g(wallClock)
    h.rotation.z = (j * tau) / 12
    b(h, dark, 0, 0.436, 0.104, 0.038, 0.085, 0.021)
  }
  const hands = [0.242, 0.39].map((l) => {
    const h = g(wallClock)
    b(h, ink, 0, l / 2, 0.12, 0.031, l, 0.03)
    return h
  })
  counter(solid, -6.43, -5.61, 2.55, 0.89, 0.84)
  monitor(solid, -6.4, 0.88, -5.66)
  for (let i = 0; i < 4; i++)
    b(
      solid,
      cream,
      -5.62,
      0.896 + i * 0.018,
      -5.55,
      0.534,
      0.018,
      0.37,
    ).rotation.y = i * 0.08
  plant(solid, -7.36, -5.64, 0.39, 0.877)
  hit('Gestão', 'office', -6.42, -5.62, 2.61, 1)
  counter(solid, 0.25, -5.63, 9.48, 1.06)
  b(solid, steel, -3.7, 1.055, -5.57, 1.04, 0.03, 0.64, 0.027)
  b(solid, ink, -3.7, 1.074, -5.57, 0.91, 0.023, 0.545, 0.02)
  hoop(solid, steel, -3.71, 1.32, -5.849, 0.191, 0.036).rotation.y = Math.PI / 2
  cyl(solid, steel, -3.71, 1.198, -6.035, 0.042, 0.29)
  for (let i = 0; i < 4; i++) bag(solid, -2.89 + i * 0.32, 1.042, -5.81, i)
  for (let j = 0; j < 4; j++)
    for (let i = 0; i < 6; i++)
      cyl(
        solid,
        cream,
        4.14 + j * 0.19,
        1.157 + i * 0.041,
        -5.877,
        0.088,
        0.19,
        0.74,
      )
  for (let i = 0; i < 3; i++) {
    cyl(solid, steel, 1.27 + i * 0.223, 1.183, -5.59, 0.101, 0.279)
    hoop(solid, steel, 1.35 + i * 0.223, 1.19, -5.59, 0.071, 0.013)
  }
  // Estante aberta para o corredor de serviço.
  const shelf = g(solid, 8.91, 0, -3.73, -Math.PI / 2)
  for (const x of [-2.1, 0, 2.1])
    for (const z of [-0.39, 0.39])
      b(shelf, green, x, 1.59, z, 0.088, 3.19, 0.093)
  for (let j = 0; j < 5; j++) {
    const y = 0.21 + j * 0.722
    b(shelf, oak, 0, y, 0, 4.32, 0.086, 0.921, 0.019)
    for (let i = 0; i < 6; i++) {
      const x = -1.74 + i * 0.69
      if (j === 2) {
        bag(shelf, x - 0.145, y + 0.042, 0.14, i)
        bag(shelf, x + 0.145, y + 0.042, 0.14, i + 1)
      } else if (j === 3) {
        for (let l of [-1, 1]) {
          b(
            shelf,
            cream,
            x + l * 0.145,
            y + 0.282,
            0.14,
            0.252,
            0.48,
            0.259,
            0.024,
          )
          b(
            shelf,
            '#49858a',
            x + l * 0.145,
            y + 0.264,
            0.14,
            0.255,
            0.179,
            0.262,
          )
          cyl(shelf, red, x + l * 0.145, y + 0.546, 0.14, 0.064, 0.057)
        }
      } else if (j !== 4) {
        b(
          shelf,
          j ? honey : oak,
          x,
          y + 0.293,
          0.035,
          0.614,
          0.49,
          0.732,
          0.027,
        )
        b(shelf, tile, x, y + 0.298, 0.035, 0.121, 0.494, 0.737)
      }
    }
  }
  plant(solid, 8.93, -4.95, 0.55, 3.15)
  hit('Estoque', 'stock', 8.93, -3.73, 0.93, 4.29, 1.62, 3.24)
  counter(solid, -1.005, -1.094, 11.7, 0.862)
  for (const [x, s] of [
    [-4.54, 'CAIXA'],
    [2.68, 'RETIRADA'],
  ])
    text(solid, x, 0.594, -0.182 - 0.432, 1.93, 0.396, s)
  const hanging = g(lamps, -4.57, 2.56, -1.19)
  for (let i of [-1, 1]) cyl(hanging, dark, i * 0.98, 0.87, 0, 0.016, 1.23)
  b(hanging, green, 0, 0, 0, 2.61, 0.53, 0.085, 0.037)
  text(hanging, 0, 0, 0.05, 2.4, 0.453, 'EXPRESSO   •   R$ 6', cream, null)
  // Vitrine de confeitaria em dois níveis.
  const vit = g(solid, -1.21, 1.042, -1.097)
  b(vit, glass, 0, 0.408, 0, 2.64, 0.819, 0.821, 0.043)
  for (let sign of [-1, 1])
    for (let side of [-1, 1])
      b(vit, dark, 1.29 * sign, 0.409, 0.391 * side, 0.044, 0.806, 0.041)
  for (let j = 0; j < 3; j++) {
    b(
      vit,
      j === 2 ? glass : tile,
      0,
      0.034 + j * 0.393,
      0,
      2.64,
      0.039,
      0.84,
      0.016,
    )
    b(vit, oak, 0, 0.034 + j * 0.393, 0.409, 2.64, 0.05, 0.032)
    if (j < 2)
      for (let i = 0; i < 8; i++)
        for (let k of [-1, 1]) {
          const x = -1.095 + i * 0.312,
            z = k * 0.17
          if (j === 0)
            orb(
              vit,
              i % 2 ? '#cf762b' : '#edac46',
              x,
              0.167,
              z,
              0.298,
              0.209,
              0.268,
            )
          else {
            cyl(vit, i < 4 ? '#6c3621' : '#de8d40', x, 0.559, z, 0.144, 0.206)
            cyl(vit, cream, x, 0.644, z, 0.147, 0.043)
            orb(vit, red, x, 0.711, z, 0.091)
          }
        }
  }
  hit('Vitrine', 'sweets', -1.21, -1.1, 2.58, 0.87, 1.45, 0.85)
  // Salão
  for (let i = 0; i < 2; i++) {
    const z = i ? 0.35 : 3.84
    cyl(solid, green, 7.43, 0.098, z, 0.458, 0.089)
    cyl(solid, green, 7.43, 0.456, z, 0.076, 0.746)
    if (i) b(solid, honey, 7.43, 0.842, z, 1.39, 0.111, 1.33, 0.087)
    else cyl(solid, honey, 7.43, 0.842, z, 0.727, 0.111, 1, 40)
    shade(solid, 7.43, z, 2.41, 2.1)
    plant(solid, 7.43, z + 0.38, 0.218, 0.908)
    if (i) {
      b(solid, steel, 7.17, 0.938, z, 0.373, 0.044, 0.583)
      b(solid, ink, 7.36, 1.12, z, 0.042, 0.378, 0.583, 0.021).rotation.z =
        -0.16
      b(solid, '#aae6df', 7.33, 1.12, z, 0.027, 0.316, 0.512).rotation.z = -0.16
    }
  }
  function chair(p, x, z, angle) {
    const m = g(p, x, 0, z, angle)
    for (const u of [-1, 1])
      for (const v of [-1, 1])
        b(m, dark, u * 0.238, 0.213, v * 0.213, 0.058, 0.43, 0.056).rotation.z =
          u * 0.092
    b(m, oak, 0, 0.412, 0, 0.642, 0.09, 0.614, 0.036)
    b(m, olive, 0, 0.46, 0, 0.613, 0.084, 0.581, 0.037)
    b(m, oak, 0, 0.76, -0.284, 0.618, 0.64, 0.089, 0.044)
    b(m, olive, 0, 0.845, -0.237, 0.555, 0.408, 0.069, 0.032)
    return m
  }
  const seating = chairs.map(([x, z], i) =>
    chair(scene, x, z, i % 2 ? -Math.PI / 2 : Math.PI / 2),
  )
  b(solid, dark, -5.94, 0.26, 3.32, 3.248, 0.42, 0.878, 0.09)
  b(solid, green, -5.94, 0.774, 2.978, 3.25, 1.094, 0.318, 0.132)
  for (let i = 0; i < 3; i++) {
    b(solid, olive, -7 + i * 1.065, 0.534, 3.414, 1.061, 0.212, 0.732, 0.096)
    b(
      solid,
      i === 1 ? olive : '#e5a74d',
      -7 + i * 1.065,
      0.895,
      3.24,
      0.711,
      0.568,
      0.235,
      0.104,
    ).rotation.x = -0.22
  }
  for (let x of [-6.86, -5.01]) {
    cyl(solid, dark, x, 0.441, 4.34, 0.11, 0.853)
    cyl(solid, honey, x, 0.834, 4.34, 0.626, 0.106, 1, 32)
    chair(solid, x, 5.18, Math.PI)
    cup(solid, x, 0.89, 4.234)
    plant(solid, x + 0.33, 4.43, 0.202, 0.89)
  }
  plant(solid, -3.98, 4.66, 0.845)
  const frontPlant = g(scene)
  plant(frontPlant, 8.89, 6.14, 0.92)
  plant(solid, 5.67, -5.79, 0.86)
  for (let x of [-1.25, 2.72]) pendant(lamps, x, -1.09)
  for (let z of [3.84, 0.35]) pendant(lamps, 7.44, z, 0.84)
  pendant(lamps, -6.05, 4.17, 0.89)
  hit('Salão', 'lounge', 7.42, 2.2, 3.26, 6, 0.45, 0.9)
  for (let i = 0; i < 7; i++) {
    let [x, z] = queue(i)
    cyl(solid, '#bb884e', x, 0.045, z, 0.116, 0.01)
  }
  batch(solid)
  batch(back)
  batch(lamps)
  // A bancada intermediária recebe a xícara durante a passagem entre turnos.
  for (const [i, x] of pass.entries()) {
    const tray = g(scene, x, 0, -2.41)
    b(tray, steel, 0, 0.912, 0, 0.388, 0.045, 0.22, 0.021)
    cyl(tray, ink, 0, 0.475, 0, 0.041, 0.88)
    cyl(tray, ink, 0, 0.056, 0, 0.133, 0.033)
    const expresso = cup(tray, 0, 0.937, 0, 0.89)
    motions.push(({ s }) => {
      tray.visible = i === 0 || s.config.out === 2
      expresso.visible = s.all.some(
        (o) => o.desk === i && s.t >= o.e - 1.5 && s.t < o.f + 1,
      )
    })
  }
  const tickets = Array.from({ length: 28 }, (_, i) => {
    const t = g(
      scene,
      0.37 + (i % 7) * 0.201,
      1.05 + Math.floor(i / 7) * 0.084,
      -1.3 + Math.floor(i / 7) * 0.121,
    )
    b(t, cream, 0, 0.145, 0, 0.174, 0.288, 0.022)
    for (let j = 0; j < 4; j++)
      b(t, j ? ink : red, 0, 0.244 - j * 0.043, 0.013, 0.128, 0.016, 0.006)
    t.rotation.x = -0.38
    return t
  })
  hit('Comandas', 'tickets', 0.92, -1.12, 1.43, 0.86, 1.31, 0.66)
  const display = g(scene, 4.55, 1.04, -1.12)
  cyl(display, ink, 0, 0.457, 0, 0.038, 0.91)
  b(display, black, 0, 0.992, 0, 1.33, 0.765, 0.109, 0.055)
  text(display, 0, 1.216, 0.057, 1.18, 0.213, 'PEDIDO', cream, null)
  const sign = text(
    display,
    0,
    0.882,
    0.061,
    1.19,
    0.4,
    '—',
    '#90ffcb',
    black,
    0.95,
  )
  let prev = ''
  for (const [i, x] of pos.entries()) {
    const pc = monitor(scene, x - 0.32, 1.042, -1.274)
    pc.rotation.y = Math.PI
    const led = b(scene, on, x - 0.225, 1.45, -1.082, 0.08, 0.044, 0.024)
    b(
      solid,
      ink,
      x - 0.073,
      1.104,
      -0.881,
      0.213,
      0.143,
      0.297,
      0.032,
    ).rotation.x = 0.28
    b(
      solid,
      '#81d3cf',
      x - 0.073,
      1.18,
      -0.905,
      0.17,
      0.019,
      0.171,
    ).rotation.x = 0.28
    b(solid, black, x + 0.535, 1.152, -1.293, 0.303, 0.215, 0.348, 0.04)
    const paper = b(scene, cream, x + 0.535, 1.254, -1.266, 0.198, 0.265, 0.012)
    hit('Caixa ' + (i + 1), 'pos' + i, x, -1.074, 1.6, 0.941)
    motions.push(({ s }) => {
      const r = s.cashiers[i]
      led.visible = !!r
      pc.visible = true
      pc.rotation.y = Math.PI + (i && !r ? -0.41 : 0)
      paper.visible = !!r?.current && r.left <= 4 && r.left > 2
      paper.scale.y = 0.265 * clamp((4 - (r?.left || 0)) * 0.75)
    })
    hit('Retirada ' + (i + 1), 'out' + i, pass[i], -1.094, 1.48, 0.92)
    const done = cup(scene, pass[i], 1.042, -0.895)
    const mist = steam(scene, pass[i], 1.29, -0.895)
    motions.push(({ s }) => {
      const r = s.delivery[i]
      done.visible = !!r?.current && r.left < 4 && r.left > 1.9
      mist(s.t, done.visible)
    })
  }
  function steam(parent, x, y, z) {
    const m = g(parent, x, y, z)
    const vapor = new T.MeshBasicMaterial({
      color: cream,
      transparent: true,
      opacity: 0.43,
      depthWrite: false,
    })
    const drops = [0, 1, 2, 3, 4, 5].map(() => orb(m, vapor, 0, 0, 0, 0.086))
    return (t, active) => {
      m.visible = active
      if (active)
        drops.forEach((q, i) => {
          const u = (t * 0.72 + i / 6) % 1
          q.position.set(
            0.052 * Math.cos(i + u * 4),
            u * 0.67,
            0.033 * Math.sin(i + u * 7),
          )
          q.scale.setScalar(0.102 * Math.sin(u * Math.PI))
        })
    }
  }
  for (const [i, x] of espresso.entries()) {
    const unit = g(scene, x, 1.045, -5.565)
    b(solid, steel, x, 1.048, -5.565, 1.219, 0.02, 0.861, 0.008)
    const reserve = i
      ? text(solid, x, 0.616, -5.081, 1.4, 0.326, 'RESERVA')
      : null
    const body = i ? green : red
    b(unit, body, 0, 0.535, -0.268, 1.17, 0.961, 0.293, 0.063)
    b(unit, ink, 0, 0.087, 0.022, 1.24, 0.119, 0.793, 0.045)
    for (let j = 0; j < 13; j++)
      b(unit, steel, -0.53 + j * 0.087, 0.159, 0.11, 0.049, 0.04, 0.499)
    b(unit, body, 0, 0.847, 0, 1.273, 0.416, 0.785, 0.079)
    b(unit, steel, 0, 0.784, 0.386, 1.203, 0.226, 0.049, 0.019)
    for (let sign of [-1, 1]) {
      cyl(unit, ink, sign * 0.454, 0.78, 0.447, 0.078, 0.074).rotation.x =
        Math.PI / 2
      cyl(unit, steel, sign * 0.454, 0.78, 0.492, 0.054, 0.03).rotation.x =
        Math.PI / 2
      cyl(unit, steel, sign * 0.486, 0.47, 0.178, 0.029, 0.485)
      cyl(unit, black, sign * 0.486, 0.598, 0.178, 0.046, 0.111)
      cyl(unit, cream, sign * 0.407, 1.129, 0.045, 0.106, 0.151, 0.81)
    }
    const lamp = b(unit, on, 0, 0.792, 0.413, 0.24, 0.068, 0.019)
    cyl(unit, ink, 0, 0.593, 0.188, 0.141, 0.126)
    cyl(unit, steel, 0, 0.552, 0.188, 0.144, 0.052)
    const filter = b(
      unit,
      black,
      0.146,
      0.545,
      0.302,
      0.098,
      0.064,
      0.387,
      0.027,
    )
    filter.rotation.y = 0.88
    for (let j = 0; j < 2; j++)
      cyl(unit, steel, -0.039 + j * 0.078, 0.492, 0.184, 0.016, 0.078)
    const stream = cyl(unit, '#854020', 0, 0.378, 0.184, 0.021, 0.204)
    const drink = g(unit, 0, 0.179, 0.184)
    cyl(drink, cream, 0, 0.027, 0, 0.16, 0.044)
    hoop(drink, cream, 0.106, 0.116, 0, 0.046, 0.013)
    const wall = new T.Mesh(
      new T.CylinderGeometry(0.112, 0.084, 0.164, 22, 1, true),
      new T.MeshStandardMaterial({ color: cream, side: T.DoubleSide }),
    )
    wall.position.y = 0.122
    drink.add(wall)
    const liquid = cyl(drink, dark, 0, 0.05, 0, 0.105, 0.15, 0.8)
    const mist = steam(drink, 0, 0.209, 0)
    const mill = g(unit, -0.902, 0, 0.015)
    cyl(mill, ink, 0, 0.316, 0, 0.189, 0.581)
    cyl(mill, steel, 0, 0.548, 0, 0.201, 0.136)
    cyl(mill, dark, 0, 0.829, 0, 0.225, 0.4, 0.611)
    cyl(mill, glass, 0, 0.849, 0, 0.253, 0.46, 0.6)
    for (let j = 0; j < 23; j++)
      orb(
        mill,
        '#693425',
        0.173 * Math.cos(j * 2.4),
        1.025 + Math.sin(j) * 0.032,
        0.174 * Math.sin(j * 2.4),
        0.071,
        0.092,
        0.105,
      )
    cyl(mill, ink, 0, 1.114, 0, 0.256, 0.062)
    b(mill, steel, 0, 0.506, 0.165, 0.172, 0.139, 0.21, 0.022)
    hit('Máquina ' + (i + 1), 'mac' + i, x, -5.5, 1.34, 1, 1.56, 1.32)
    hit(
      'Moedor ' + (i + 1),
      'mill' + i,
      x - 0.919,
      -5.5,
      0.473,
      0.56,
      1.5,
      1.18,
    )
    motions.push(({ s, config }) => {
      unit.visible = i === 0 || (config.brew === 2 && s.t >= start - 8)
      const install = i ? ease((s.t - start + 8) / 6) : 1
      if (reserve) reserve.visible = !unit.visible
      unit.scale.y = Math.max(0.001, install)
      unit.position.x = x + (1 - install) * 0.48
      const r = s.machines[i],
        v = r?.current ? 30 - r.left : -1
      lamp.material = v >= 0 ? on : ink
      filter.visible = v < 2 || v >= 6
      drink.visible = v >= 2 && v < 24
      stream.visible = v >= 8 && v <= 21
      const amount = clamp((v - 8) / 13)
      liquid.visible = amount > 0
      liquid.scale.y = 0.15 * amount
      liquid.position.y = 0.048 + 0.075 * amount
      mist(s.t, v > 13)
    })
  }
  const boxes = g(scene, 4.67, 1.054, -5.329)
  b(boxes, oak, 0, 0.178, 0, 0.489, 0.356, 0.366, 0.022)
  b(boxes, tile, 0, 0.179, 0, 0.079, 0.364, 0.37)
  function update(frame, people, angle, span) {
    boxes.visible = (frame.s.t + 600) % 28 >= 14

    let { s } = frame
    const open = Math.max(
      0,
      ...people.map((p) =>
        p.z > 0.67 && p.z < 4.14
          ? ease((1.85 - Math.abs(p.x + 8.94)) / 1.31)
          : 0,
      ),
    )
    doors.forEach(
      (m, i) => (m.position.z = 2.4 + (i ? 1 : -1) * (0.803 + open * 1.57)),
    )
    left.visible = Math.sin(angle) > -0.04
    back.visible = Math.cos(angle) > -0.06
    lamps.visible = span > 13
    frontPlant.visible = span > 11
    hands[0].rotation.z = (-(28800 + s.t) * tau) / 43200
    hands[1].rotation.z = (-s.t * tau) / 3600
    const label =
      s.delivery
        .map((d) => (d.current ? code(d.current.id) : ''))
        .filter(Boolean)
        .join(' · ') || '—'
    if (label !== prev) {
      const map = sign.material.map,
        c = map.image.getContext('2d')
      c.fillStyle = black
      c.fillRect(0, 0, c.canvas.width, 128)
      c.fillStyle = '#95ffca'
      c.fillText(label, c.canvas.width / 2, 69, c.canvas.width * 0.94)
      map.needsUpdate = true
      prev = label
    }
    tickets.forEach((m, i) => (m.visible = i < s.waiting.length))
    seating.forEach(
      (m, i) =>
        (m.position.x =
          chairs[i][0] +
          (i % 2 ? 1 : -1) *
            (people.find((p) => p.order?.seat === i && p.push)?.push || 0) *
            0.245),
    )
    motions.forEach((fn) => fn(frame))
  }
  return { back, left, targets, update }
}
