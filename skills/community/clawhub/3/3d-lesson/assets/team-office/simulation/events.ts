import * as T from 'three'
import { group, box, plane, paint, type Parent } from '../core/shapes'
import { ease, clamp } from '../core/math'

import type { office } from '../world/office'
export function events(scene: Parent, world: ReturnType<typeof office>) {
  const { displays: d } = world
  const envelope = group(scene)
  box(envelope, '#ffba48', 0, 0, 0, 0.775, 0.51, 0.089, 0.043)
  for (const s of [-1, 1])
    box(
      envelope,
      '#fff6dd',
      s * 0.161,
      0.057,
      0.05,
      0.402,
      0.042,
      0.024,
      0.009,
    ).rotation.z = s * 0.576
  const cards = [
    'Schedule Pix',
    'Request sent',
    'Until sent',
    'Build Pix screen',
    'Can cancel',
    'No button',
    'Defect 14',
    'Meeting • Room 01',
    'Until sent',
    'Schedule only',
    'Revise screen',
    'Retest',
    'Friday',
    'Monday',
  ]
  const signs = cards.map((label, i) => {
    const color = [5, 6, 9, 12].includes(i)
      ? '#b74234'
      : [3, 10, 11, 13].includes(i)
        ? '#965013'
        : '#12655d'
    const face = paint(512, 136, (c) => {
      c.fillStyle = color
      c.beginPath()
      c.roundRect(0, 0, 512, 136, 26)
      c.fill()
      c.fillStyle = '#fffef5'
      c.font = 'bold 55px Arial'
      c.textAlign = 'center'
      c.fillText(label, 256, 87, 473)
    })
    const sign = plane(scene, face, 0, 0, 0, 1.997, 0.534)
    sign.renderOrder = 3
    return sign
  })
  // A magnified view of the tested interface. The last shot is explicitly a proposal.
  const phone = group(scene)
  box(phone, '#132739', 0, 0, 0, 1.21, 2.27, 0.139, 0.068).castShadow = false
  const form = (status: 'loading' | 'missing' | 'proposal') =>
    paint(384, 740, (c) => {
      c.fillStyle = '#fffefa'
      c.beginPath()
      c.roundRect(0, 0, 384, 740, 32)
      c.fill()
      c.fillStyle = '#0e6660'
      c.beginPath()
      c.roundRect(0, 0, 384, 126, [32, 32, 0, 0])
      c.fill()
      c.textAlign = 'center'
      c.fillStyle = 'white'
      c.font = 'bold 37px Arial'
      c.fillText(status === 'proposal' ? 'Proposal' : 'Scheduled Pix', 192, 78)
      c.fillStyle = '#1b3a48'
      c.font = 'bold 49px Arial'
      c.fillText('R$120.00', 192, 229)
      c.font = '32px Arial'
      c.fillText('Tomorrow, 9 a.m.', 192, 295)
      c.fillStyle = '#fff0c8'
      c.beginPath()
      c.roundRect(72, 339, 240, 74, 32)
      c.fill()
      c.fillStyle = '#7f4a11'
      c.font = 'bold 33px Arial'
      c.fillText('Pending', 192, 387)
      c.fillStyle = '#536875'
      c.font = '30px Arial'
      c.fillText('Waiting to send', 192, 505)
      c.fillStyle =
        status === 'missing'
          ? '#ffe2d9'
          : status === 'proposal'
            ? '#0c7466'
            : '#e7eeee'
      c.beginPath()
      c.roundRect(24, 559, 336, 102, 18)
      c.fill()
      c.fillStyle =
        status === 'missing'
          ? '#a73118'
          : status === 'proposal'
            ? 'white'
            : '#274051'
      c.font = 'bold 32px Arial'
      c.fillText(
        status === 'missing'
          ? 'Missing button'
          : status === 'proposal'
            ? 'Cancel Pix'
            : 'View details',
        192,
        621,
      )
      c.fillStyle = '#263945'
      c.fillRect(139, 710, 106, 8)
    })
  const pending = form('loading'),
    failed = form('missing'),
    corrected = form('proposal')
  const phoneDisplay = plane(phone, pending, 0, 0, 0.073, 1.104, 2.157)
  const board = group(scene, -6.39, 0.89, -3.089)
  box(board, '#faf6ec', 0, 0.02, 0, 1.364, 0.027, 0.65, 0.01)
  const rows = [0, 1, 2].map((i) =>
    box(
      board,
      ['#2b9995', '#e17746', '#eeb757'][i],
      0,
      0.044,
      -0.2 + i * 0.2,
      1.164,
      0.014,
      0.131,
    ),
  )
  function update(
    step: number,
    t: number,
    time: number,
    camera: T.Camera,
    answer: number,
  ) {
    const passed = (s: number, v: number) => step > s || (step === s && t > v)

    d.library('plan')
    d.client(step > 6 ? 'compare' : 'request')
    d.ana(passed(2, 1.74) ? 'server' : passed(1, 1.4) ? 'inbox' : 'code')
    d.pedro(passed(4, 1.54) ? 'screen' : passed(3, 1.28) ? 'brief' : 'code')
    d.lucas(passed(5, 2) ? 'fail' : 'tests')
    d.manager(passed(8, 2.41) ? 'late' : passed(6, 0.5) ? 'meet' : 'plan')
    d.tv(
      step === 9
        ? 'check'
        : passed(8, 2.4)
          ? 'late'
          : passed(7, 0.94)
            ? 'compare'
            : passed(6, 0.54)
              ? 'meet'
              : 'bank',
    )
    board.visible = step >= 7
    rows.forEach((r, i) => (r.scale.x = 0.05 + ease((t - i * 0.68) / 0.64)))
    signs.forEach((s) => (s.visible = false))
    function sign(
      i: number,
      x: number,
      y: number,
      z: number,
      start = 0,
      size = 1,
    ) {
      const s = signs[i]
      s.visible = t >= start
      s.position.set(x, y + Math.sin(time * 2.7 + i) * 0.025, z)
      s.quaternion.copy(camera.quaternion)
      s.translateZ(2.3)
      const q = size * ease((t - start) / 0.37)
      s.scale.set(1.997 * q, 0.534 * q, 1)
    }
    envelope.visible = false
    function fly(from: number[], to: number[], start: number, end: number) {
      const u = clamp((t - start) / (end - start)),
        k = ease(u)
      envelope.visible = u > 0 && u < 1
      envelope.quaternion.copy(camera.quaternion)
      envelope.position.set(
        ...(from.map((a, i) => a + (to[i] - a) * k) as [
          number,
          number,
          number,
        ]),
      )
      envelope.position.y += Math.sin(Math.PI * u) * 1.65
      envelope.scale.setScalar(0.18 + 0.88 * Math.sin(Math.PI * u))
    }
    if (step === 0) {
      fly([-6.47, 1.34, -3.4], [-2.38, 1.56, 2.62], 1.6, 5.34)
      if (t > 5.29) sign(1, -2.14, 2.09, 2.61, 5.29, 0.91)
    }
    if (step === 1) {
      fly([-2.762, 2.759, 2.45], [-2.465, 1.489, 2.57], 0, 1.53)
      sign(2, -2.565, 1.948, 2.533, 1.52, 0.92)
    }
    if (step === 2) {
      sign(4, -2.718, 2.058, 2.6, 1.66, 0.84)
      fly([-1.58, 1.32, 2.68], [0.979, 1.43, 2.59], 3.19, 6.46)
    }
    if (step === 3) {
      fly([0.205, 2.36, 2.688], [0.964, 1.401, 2.53], 0, 1.41)
      sign(3, 0.852, 2.033, 2.602, 1.34, 0.859)
    }
    if (step === 4) {
      sign(4, -2.24, 2.17, 2.57, 0.52)
      sign(5, 1.276, 2.17, 2.57, 1.54)
    }
    if (step === 5)
      sign(6, 5.845, 2.13, 2.571, 2, 0.79 + 0.026 * Math.sin(time * 6))
    const showPhone = step === 5 || (step === 9 && answer === 1)
    phone.visible = showPhone
    if (showPhone) {
      const reveal = step === 5 ? ease((t - 0.43) / 0.72) : 1
      phone.position.set(
        ...((step === 5 ? [7.913, 1.85, 3.283] : [-6.32, 1.98, -3.24]) as [
          number,
          number,
          number,
        ]),
      )
      phone.quaternion.copy(camera.quaternion)
      // Pull the magnifier along the orthographic viewing ray without changing its screen position.
      phone.translateZ(4.5)
      phone.rotateY((1 - reveal) * 1.4 - 0.14)
      phone.scale.setScalar(0.001 + reveal * (step === 5 ? 1 : 1.19))
      phoneDisplay.material = step === 9 ? corrected : t > 2 ? failed : pending
    }
    if (step === 6 && t < 5) sign(7, -1.312, 2.24, -3.355, 0.56, 1.13)
    if (step === 7) {
      sign(8, -7.46, 1.56, -3.1, 0.74, 0.836)
      sign(9, -5.36, 1.56, -3.129, 2.198, 0.81)
    }
    if (step === 8) {
      sign(10, -7.28, 1.62, -3.18, 1.25, 0.82)
      sign(11, -5.473, 1.62, -3.14, 1.88, 0.82)
    }
  }
  return { update, signs, phone, envelope }
}
