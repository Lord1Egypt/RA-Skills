import { names, staff, type Name } from '../learning/story'

type Rect = { left: number; top: number; right: number; bottom: number }
type Head = { name: Name; x: number; y: number; radius: number; rise: number }
export type RoleView = {
  heads: Head[]
  obstacles: Rect[]
  speaker: Name
  focus?: Name
}

const compactRoles: Record<Name, string> = {
  Fernanda: 'Ipê Bank',
  Ana: 'Backend',
  Pedro: 'Frontend',
  Lucas: 'Quality',
  Mariana: 'Manager',
  Rafael: 'DevOps',
  Juliana: 'Processes',
  Bruno: 'Founder',
}

export function roleLabels(layer: HTMLElement) {
  const labels = new Map(
    names.map((name) => {
      const label = document.createElement('div')
      label.className = 'role'
      label.dataset.person = name
      label.style.setProperty('--shirt', staff[name][2])
      label.innerHTML =
        '<strong>' +
        name +
        '</strong><span>' +
        staff[name][0] +
        '</span><span>' +
        compactRoles[name] +
        '</span>'
      layer.append(label)
      return [name, label] as const
    }),
  )
  const controls = layer
    .closest('main')!
    .querySelectorAll(
      '.heading, .rooms, .camera, .focus, #bubble, .hint, #pixFlow',
    )
  return (view: RoleView, highlight: boolean) => {
    const { heads, speaker, focus } = view
    const stage = layer.getBoundingClientRect()
    const blocked = view.obstacles.slice()
    for (const el of controls) {
      const r = el.getBoundingClientRect()
      if (r.width)
        blocked.push({
          left: r.left - stage.left,
          right: r.right - stage.left,
          top: r.top - stage.top,
          bottom: r.bottom - stage.top,
        })
    }
    for (const { x, y, radius, rise } of heads) {
      blocked.push({
        left: x - radius,
        right: x + radius,
        top: y - rise,
        bottom: y + radius,
      })
    }
    // Measure before moving any labels. Keep hidden labels measurable for zoom and resize.
    const sizes = new Map(
      [...labels].map(([name, el]) => [
        name,
        [el.offsetWidth, el.offsetHeight],
      ]),
    )
    const priority = (name: Name) =>
      name === focus ? 2 : name === speaker ? 1 : 0
    heads.sort((a, b) => priority(b.name) - priority(a.name))
    const placed = new Set<Name>()
    for (const { name, x, y, radius, rise } of heads) {
      if (x < 0 || x > stage.width || y < 0 || y > stage.height) continue
      const label = labels.get(name)!
      const [w, h] = sizes.get(name)!
      const above = y - rise - h - 10
      const center = x - w / 2
      const side = y - h / 2
      const below = y + radius + 11 + (radius < 24 ? 2 * radius : 0)
      const options: [string, number, number][] = [['above', center, above]]
      // Slide along the top edge before switching sides in a crowded group.
      for (const rect of blocked) {
        if (rect.top >= above + h + 4 || rect.bottom <= above - 4) continue
        for (const left of [rect.right + 5, rect.left - w - 5]) {
          if (left + 11 <= x && x <= left + w - 11)
            options.push(['above', left, above])
        }
      }
      options.push(
        ['above', x - w + 12, above],
        ['above', x - 12, above],
        ['left', x - radius - w - 11, side],
        ['right', x + radius + 11, side],
        ['left', x - radius - w - 11, side + h / 2 - 10],
        ['right', x + radius + 11, side + h / 2 - 10],
        ['below', center, below],
        ['below', x - w + 16, below],
        ['below', x - 16, below],
      )
      for (const [direction, px, py] of options) {
        const left = Math.round(px),
          top = Math.round(py)
        const right = left + w,
          bottom = top + h
        if (
          left < 5 ||
          top < 5 ||
          right > stage.width - 5 ||
          bottom > stage.height - 5
        )
          continue
        if (
          blocked.some(
            (r) =>
              left < r.right + 4 &&
              right > r.left - 4 &&
              top < r.bottom + 4 &&
              bottom > r.top - 4,
          )
        )
          continue
        blocked.push({ left, right, top, bottom })
        label.style.transform = 'translate(' + left + 'px,' + top + 'px)'
        const vertical = direction === 'above' || direction === 'below'
        label.style.setProperty(
          '--pointer',
          Math.round(vertical ? x - left : y - top) + 'px',
        )
        if (label.dataset.direction !== direction)
          label.dataset.direction = direction
        label.classList.toggle('speaking', highlight && speaker === name)
        placed.add(name)
        break
      }
    }
    for (const [name, label] of labels)
      label.style.visibility = placed.has(name) ? 'visible' : 'hidden'
    return placed.has(speaker)
  }
}
