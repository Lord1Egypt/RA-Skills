import {
  group,
  box,
  ball,
  cylinder,
  hoop,
  shade,
  type Parent,
} from '../core/shapes'
import { look, names, type Name } from '../learning/story'

export type Motion =
  | 'type'
  | 'talk'
  | 'worry'
  | 'point'
  | 'phone'
  | 'read'
  | 'coffee'
  | 'wait'
  | 'walk'
  | 'carry'
import { ease } from '../core/math'
const white = '#fff7e6',
  ink = '#302937'
export function actor(scene: Parent, name: Name) {
  const [, , cloth, skin, hair] = look(name)
  const node = group(scene),
    root = group(node),
    torso = group(root),
    head = group(torso, 0, 0.88, 0.025)
  const uniform = names.includes(name),
    variant = name.charCodeAt(0) + name.length,
    female = uniform
      ? ['Fernanda', 'Ana', 'Mariana', 'Juliana'].includes(name)
      : name.endsWith('a') || name === 'Íris'
  const jeans =
    name === 'Pedro' ? '#485d78' : name === 'Mariana' ? '#283545' : '#343b51'
  shade(node, 0, 0, 1.16, 0.87)
  box(torso, cloth, 0, 0.296, 0, 0.5, 0.61, 0.36, 0.148)
  cylinder(torso, skin, 0, 0.61, 0, 0.098, 0.18)
  cylinder(torso, white, 0, 0.566, 0, 0.133, 0.047, 1.12)
  if (uniform) {
    const apron = name === 'Mariana' || name === 'Bruno' ? '#88422b' : '#194f42'
    box(torso, apron, 0, 0.18, 0.163, 0.48, 0.54, 0.085, 0.04)
    for (const sign of [-1, 1])
      box(
        torso,
        apron,
        0.145 * sign,
        0.5,
        0.143,
        0.052,
        0.2,
        0.06,
        0.018,
      ).rotation.x = -0.37
    ball(torso, '#ffbc4d', 0, 0.31, 0.213, 0.124, 0.124, 0.022)
    box(torso, cloth, 0, 0.273, 0.228, 0.147, 0.019, 0.014)
    box(torso, '#dda963', 0, 0.089, 0.204, 0.26, 0.023, 0.014)
    box(torso, apron, 0, 0.17, -0.176, 0.48, 0.112, 0.04)
  } else if (variant % 3 === 1) {
    for (let i = 0; i < 3; i++)
      box(torso, white, 0, 0.17 + i * 0.105, 0.177, 0.38, 0.036, 0.017)
  } else if (variant % 3 === 2)
    box(torso, '#432d29', 0, 0.33, 0.18, 0.06, 0.61, 0.036).rotation.z = -0.6
  box(root, jeans, 0, 0.008, 0, 0.47, 0.19, 0.335, 0.08)
  // A rounded jaw, eyes with catchlights and separately animated eyebrows.
  ball(head, skin, 0, 0.035, 0, 0.705, 0.734, 0.645)
  box(head, skin, 0, -0.055, 0.028, 0.638, 0.525, 0.562, 0.212)
  const eyes = group(head, 0, -0.044, 0.31),
    brows: Parent[] = []
  for (const s of [-1, 1]) {
    ball(head, skin, s * 0.316, -0.058, 0, 0.117, 0.156, 0.118)
    if (female) ball(head, '#ffcc62', s * 0.35, -0.125, 0.044, 0.055)
    ball(eyes, ink, s * 0.134, 0, -0.009, 0.049, 0.075, 0.035)
    ball(eyes, white, s * 0.13, 0.012, 0.009, 0.013)
    const brow = ball(head, hair, s * 0.135, 0.033, 0.3, 0.094, 0.023, 0.019)
    brows.push(brow)
    if (
      name === 'Lucas' ||
      name === 'Mariana' ||
      (!uniform && variant % 4 === 1)
    ) {
      hoop(head, '#31303b', s * 0.142, -0.042, 0.323, 0.104, 0.011)
      box(head, ink, s * 0.276, -0.035, 0.178, 0.017, 0.02, 0.292).rotation.y =
        -s * 0.26
      box(head, ink, 0, -0.03, 0.32, 0.08, 0.015, 0.019)
    }
  }
  ball(head, skin, 0, -0.096, 0.304, 0.065, 0.055, 0.069)
  const mouth = ball(head, '#773e37', 0, -0.166, 0.302, 0.087, 0.018, 0.018)
  ball(head, hair, 0, 0.192, -0.062, 0.763, 0.538, 0.679)
  ball(head, hair, 0, 0.065, -0.186, 0.73, 0.635, 0.407)
  if (female) {
    ball(head, hair, -0.199, 0.208, 0.187, 0.448, 0.24, 0.28).rotation.z = 0.62
    ball(head, hair, 0.177, 0.23, 0.163, 0.445, 0.214, 0.29).rotation.z = -0.51
    for (const s of [-1, 1])
      ball(head, hair, s * 0.317, 0.082, 0.06, 0.116, 0.343, 0.268)
    if (
      name === 'Ana' ||
      name === 'Juliana' ||
      (!uniform && variant % 3 === 1)
    ) {
      ball(
        head,
        hair,
        0,
        name === 'Ana' || name === 'Camila' ? 0.18 : 0.43,
        name === 'Ana' || name === 'Camila' ? -0.32 : -0.185,
        0.423,
        0.381,
        0.41,
      )
      cylinder(head, '#e1a650', 0, 0.338, -0.141, 0.153, 0.053)
      if (name === 'Juliana')
        for (let i = 0; i < 11; i++)
          ball(
            head,
            hair,
            Math.sin(i * 2.4) * 0.3,
            0.23 + Math.cos(i * 1.3) * 0.082,
            Math.cos(i * 2.4) * 0.27,
            0.264,
          )
    } else if (name === 'Fernanda' || (!uniform && variant % 3 === 2)) {
      ball(head, hair, 0, -0.055, -0.234, 0.782, 0.845, 0.365)
      for (const s of [-1, 1])
        ball(head, hair, s * 0.313, -0.108, -0.102, 0.184, 0.612, 0.401)
    } else
      ball(head, hair, 0, -0.103, -0.349, 0.299, 0.59, 0.275).rotation.x = 0.24
  } else {
    for (const s of [-1, 1])
      ball(head, hair, s * 0.316, 0.125, 0, 0.096, 0.273, 0.235)
    if (name === 'Lucas' || (!uniform && variant % 3 === 0)) {
      for (let i = 0; i < 17; i++)
        ball(
          head,
          hair,
          Math.sin(i * 2.4) * 0.268,
          0.26 + 0.069 * Math.sin(i),
          Math.cos(i * 2.4) * 0.224,
          0.232,
        )
    } else
      for (let i = -1; i <= 1; i++)
        ball(
          head,
          hair,
          i * 0.169,
          0.281,
          0.164,
          0.362,
          0.218,
          0.316,
        ).rotation.z = 0.35
    if (
      name === 'Rafael' ||
      name === 'Bruno' ||
      (!uniform && variant % 4 === 2)
    ) {
      ball(head, hair, 0, -0.237, 0.18, 0.454, 0.207, 0.24)
      for (const s of [-1, 1])
        ball(
          head,
          hair,
          s * 0.23,
          -0.173,
          0.163,
          0.141,
          0.247,
          0.168,
        ).rotation.z = s * -0.54
    }
    if (name === 'Pedro') {
      hoop(head, ink, 0, 0.062, -0.01, 0.389, 0.028)
      for (const s of [-1, 1]) {
        ball(head, ink, s * 0.376, -0.027, 0, 0.131, 0.233, 0.182)
        ball(head, '#e5a94c', s * 0.432, -0.027, 0, 0.036, 0.138, 0.1)
      }
    }
  }
  if (
    name === 'Camila' ||
    name === 'Ana' ||
    name === 'Rafael' ||
    (!uniform && variant % 5 === 0)
  ) {
    const cap = uniform ? '#215343' : cloth
    ball(head, cap, 0, 0.35, -0.03, 0.835, 0.506, 0.793)
    ball(head, cap, 0, 0.213, 0.288, 0.74, 0.065, 0.465)
    ball(head, '#ffbd4d', 0, 0.349, 0.367, 0.112, 0.112, 0.022)
  }
  const limbs = [-1, 1].map((s) => {
    const arm = group(torso, s * 0.286, 0.482, 0),
      elbow = group(arm, 0, -0.309, 0),
      hand = group(elbow, 0, -0.292, 0.013)
    ball(arm, cloth, 0, 0, 0, 0.176)
    cylinder(arm, cloth, 0, -0.145, 0, 0.088, 0.29, 0.91)
    ball(elbow, cloth, 0, 0, 0, 0.161)
    cylinder(elbow, cloth, 0, -0.079, 0, 0.08, 0.173, 0.94)
    cylinder(elbow, skin, 0, -0.207, 0, 0.069, 0.088)
    ball(hand, skin, 0, 0, 0, 0.145, 0.174, 0.155)
    const hip = group(root, 0.126 * s, -0.025, 0),
      knee = group(hip, 0, -0.386, 0)
    cylinder(hip, jeans, 0, -0.18, 0, 0.105, 0.38, 0.854)
    ball(knee, jeans, 0, 0, 0, 0.183)
    cylinder(knee, jeans, 0, -0.17, 0, 0.091, 0.342, 0.85)
    box(knee, white, 0, -0.359, 0.042, 0.193, 0.154, 0.323, 0.069)
    box(knee, '#ddd1bf', 0, -0.414, 0.042, 0.201, 0.052, 0.333, 0.024)
    return { arm, elbow, hand, hip, knee, s }
  })
  const held = group(limbs[1].hand),
    items = {}
  function add(id) {
    return (items[id] = group(held, -0.098, 0.03, 0.075))
  }
  for (const id of ['cup', 'empty', 'milk']) {
    const cup = add(id)
    cylinder(cup, id === 'milk' ? '#96a8aa' : white, 0, 0, 0, 0.124, 0.19, 0.78)
    cylinder(
      cup,
      id === 'cup' ? '#693d1f' : '#e4ceb5',
      0,
      0.098,
      0,
      0.108,
      0.01,
    )
    hoop(cup, white, 0.116, 0, 0, 0.057, 0.014)
    if (id === 'milk') cup.scale.setScalar(1.3)
  }
  const phone = add('phone'),
    tablet = add('tablet'),
    paper = add('slip'),
    card = add('card'),
    crate = add('box'),
    filter = add('filter')
  for (const m of [phone, tablet]) {
    const w = m === phone ? 0.156 : 0.39
    box(m, ink, 0, 0.045, 0, w, 0.26, 0.032, 0.015)
    box(m, '#84dcd5', 0, 0.046, -0.018, w - 0.025, 0.21, 0.006)
    for (let j = 0; j < 3; j++)
      box(m, white, 0, j * 0.052, -0.023, w * 0.68, 0.018, 0.004)
    m.rotation.x = -0.6
  }
  box(paper, white, 0, 0, 0, 0.167, 0.26, 0.017)
  for (let j = 0; j < 4; j++)
    box(paper, ink, 0, j * 0.04 - 0.066, 0.01, 0.12, 0.008, 0.004)
  box(card, '#13a4c0', 0, 0, 0, 0.199, 0.018, 0.134, 0.008)
  box(card, '#ffe298', 0.043, 0.012, 0, 0.042, 0.008, 0.055)
  cylinder(filter, '#7a8382', 0, 0, 0.083, 0.092, 0.073)
  box(filter, ink, 0, 0, 0, 0.038, 0.043, 0.25)
  crate.position.set(-0.16, 0.052, 0.05)
  box(crate, '#bb743e', 0, 0, 0, 0.59, 0.44, 0.42, 0.022)
  box(crate, '#f4c583', 0, 0.006, 0, 0.087, 0.445, 0.426)
  function pose(
    time: number,
    motion: string,
    sit: number,
    phase: number,
    offset: number,
    item: string,
  ) {
    const t = time + offset,
      walk = motion === 'walk',
      talk = motion === 'talk' || motion === 'point'
    const beat = Math.sin(phase),
      nod = Math.sin(t * 3.5),
      breath = Math.sin(t * 2)
    const bend = motion === 'type' ? 0.13 : motion === 'worry' ? 0.24 : 0
    root.position.y =
      0.897 - 0.294 * sit + (walk ? 0.048 * Math.abs(beat) : 0.008 * breath)
    torso.rotation.set(
      bend + 0.021 * breath,
      walk ? beat * 0.135 : talk ? 0.155 * breath : 0,
      walk ? 0.028 * beat : 0.014 * nod,
    )
    head.rotation.set(
      (walk
        ? 0
        : motion === 'read'
          ? 0.32
          : motion === 'readMenu'
            ? -0.3
            : bend + 0.055) +
        0.045 * nod,
      Math.sin(t * 1.57) * 0.146,
      Math.sin(t) * 0.051,
    )
    eyes.scale.y = t % 3.85 < 0.13 ? 0.065 : 1
    mouth.scale.y = 0.018 * (talk ? 1.9 + 1.5 * Math.sin(t * 17) : 1)
    brows.forEach(
      (b, i) =>
        (b.rotation.z = (i ? 1 : -1) * (motion === 'worry' ? -0.38 : 0.06)),
    )
    for (const key in items) items[key].visible = item === key
    for (const { arm, elbow, hip, knee, s } of limbs) {
      const swing = s * beat
      hip.rotation.x = -sit * 1.48 + (walk ? 0.535 * swing : 0)
      knee.rotation.x =
        sit * 1.48 +
        (walk ? 0.535 * Math.max(0, -s * Math.cos(phase)) : 0.045 * (1 - sit))
      let a = walk ? -0.479 * swing : -0.096 + 0.058 * breath,
        b = -0.21,
        z = 0.082
      if (motion === 'type') {
        a = -0.98 + 0.072 * s * nod
        b = -0.93 + 0.084 * Math.sin(t * 14 + s * 1.6)
        z = -0.148
      }
      if (motion === 'read') {
        a = -0.75
        b = -1.53
        z = -0.24
      }
      if (motion === 'carry' && s === 1) {
        a = -0.22
        b = -0.5
      }
      if (talk && s === -1) {
        a = motion === 'point' ? -1.32 : -0.66 + 0.24 * breath
        b = motion === 'point' ? -0.32 : -1.14 + 0.214 * nod
        z = 0.28
      }
      if (s === 1) {
        if (motion === 'worry' || motion === 'phone') {
          a = -1.24
          b = -2.09 + 0.072 * nod
          z = 0.103
        }
        if (motion === 'coffee') {
          const v = ease((Math.sin(t * 1.36) + 0.25) * 1.4)
          a = -0.79 - 0.54 * v
          b = -1.08 - 0.91 * v
          z = -0.245
          held.rotation.x = -a - b - 0.57 * v
        }
      }
      if (
        motion === 'pay' ||
        item === 'box' ||
        (s === 1 && item && motion === 'walk')
      ) {
        a = motion === 'pay' ? -1.34 : -0.64
        b = motion === 'pay' ? -0.36 : -1.04
        z = -0.17
      }
      if (s === 1 && item === 'cup' && motion === 'talk') {
        a = -0.83
        b = -1.08
        z = -0.17
      }
      if (s === 1 && item === 'card') {
        a = -1.48
        b = -0.33
        z = -0.18
      }
      if (s === 1 && motion !== 'coffee')
        held.rotation.x =
          -a - b - bend + (item === 'milk' ? 0.36 + 0.35 * nod : 0)
      arm.rotation.set(a, 0, s * z, 'ZXY')
      elbow.rotation.x = b
    }
  }
  node.scale.setScalar(uniform ? 0.86 : 0.83)
  return { node, pose, head, held }
}
