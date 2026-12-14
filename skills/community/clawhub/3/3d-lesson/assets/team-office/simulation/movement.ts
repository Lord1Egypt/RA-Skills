import { type Name, type Point } from '../learning/story'
import type { Motion } from '../characters/actor'
import { clamp, ease } from '../core/math'
export const home: Record<Name, [number, number, number, number]> = {
  Fernanda: [-6.466, -4.172, 0, 1],
  Mariana: [-1.099, -3.739, 0, 1],
  Ana: [-2, 3.677, Math.PI, 1],
  Pedro: [1.411, 3.677, Math.PI, 1],
  Lucas: [6.331, 3.677, Math.PI, 1],
  Bruno: [-7.35, 0.88, 1.57, 0],
  Juliana: [2.366, -3.538, 0.2, 0],
  Rafael: [6.98, -3.377, 2.83, 0],
}
type Route = { delay: number; path: Point[]; face: number }
const routes: Partial<Record<Name, Route>> = {
  Mariana: {
    delay: 1.48,
    path: [
      [-2.942, -3.959],
      [-2.942, -1.729],
      [-4.179, -1.729],
      [-4.179, -3.176],
    ],
    face: -1.55,
  },
  Ana: {
    delay: 1.84,
    path: [
      [-3.745, 3.829],
      [-3.745, 0.045],
      [-7.31, 0.045],
      [-7.31, -1.029],
    ],
    face: 2.79,
  },
  Pedro: {
    delay: 2.26,
    path: [
      [-0.29, 3.829],
      [-0.29, 0.045],
      [-5.53, 0.045],
      [-5.53, -1.029],
    ],
    face: -2.83,
  },
  Lucas: {
    delay: 2.63,
    path: [
      [4.469, 3.829],
      [4.469, 0.045],
      [-4.224, 0.045],
      [-4.224, -1.128],
    ],
    face: -2.29,
  },
}
export function movement(name: Name, step: number, sec: number, time: number) {
  let [x, z, angle, sit] = home[name],
    phase = 0,
    push = 0
  let motion: Motion = 'type'
  if (name === 'Bruno') {
    const cycle = time % 18,
      across = cycle < 9,
      t = cycle % 9
    const u = clamp((t - 1) / 2.75),
      walk = u > 0 && u < 1
    x += 2.127 * (across ? u : 1 - u)
    phase = u * 5 * Math.PI
    angle =
      (((across ? 1 : -1) * Math.PI) / 2) *
      (ease(t / 0.8) - ease((t - 3.75) / 0.87))
    z = 1.032
    motion = walk ? 'walk' : (t < 1 ? !across : across) ? 'coffee' : 'phone'
  }
  if (name === 'Rafael') {
    angle = 2.82 + 0.25 * Math.sin(time)
    motion = time % 11 < 6 ? 'point' : 'wait'
  }
  if (name === 'Juliana') {
    motion = time % 12 < 8 ? 'read' : 'phone'
    angle = 0.37 + 0.32 * Math.cos(time * 0.72)
  }
  if (name === 'Fernanda') {
    motion =
      step === 0
        ? sec < 2
          ? 'type'
          : 'talk'
        : step < 6
          ? 'read'
          : step === 7
            ? 'point'
            : 'talk'
  }
  if (name === 'Ana' && step === 1) motion = sec < 3 ? 'wait' : 'read'
  if (name === 'Lucas' && step === 5 && sec > 2) motion = 'worry'
  if (name === 'Mariana' && step === 6) motion = 'phone'
  const route = routes[name]
  if (step >= 6 && route) {
    const elapsed = step === 6 ? sec - route.delay : 30
    push = ease(elapsed / 0.75)
    sit = 1 - push
    if (elapsed <= 0.76) z += push * (name === 'Mariana' ? -0.22 : 0.152)
    else z = name === 'Mariana' ? -3.959 : 3.829
    if (elapsed > 0) {
      let remaining = Math.max(0, elapsed - 0.76) * 1.48,
        distance = 0,
        walking = false
      for (const [nextX, nextZ] of route.path) {
        const dx = nextX - x,
          dz = nextZ - z,
          len = Math.hypot(dx, dz),
          yaw = Math.atan2(dx, dz)
        if (remaining < len) {
          x += (dx * remaining) / len
          z += (dz * remaining) / len
          const turn = ease(remaining / 0.332)
          angle +=
            Math.atan2(Math.sin(yaw - angle), Math.cos(yaw - angle)) * turn
          distance += remaining
          walking = true
          break
        }
        x = nextX
        z = nextZ
        angle = yaw
        remaining -= len
        distance += len
      }
      phase = distance * 6.13
      if (walking) motion = elapsed > 0.76 ? 'walk' : 'wait'
      else {
        angle +=
          Math.atan2(
            Math.sin(route.face - angle),
            Math.cos(route.face - angle),
          ) * ease(remaining / 0.45)
        motion =
          name === 'Mariana'
            ? step === 8
              ? 'point'
              : 'talk'
            : name === 'Lucas'
              ? step === 9
                ? 'point'
                : 'read'
              : name === 'Pedro' && step === 7
                ? 'worry'
                : 'wait'
      }
    }
  }
  return { x, z, angle, sit, motion, phase, push }
}
