const missions = [
  [
    'First shift',
    'Find the largest stocked deposit near Town Zero. What might prevent a new robot from working there?',
  ],
  [
    'Short haul',
    'Pick the closest stocked tile by grid steps. Compare its stock with a farther alternative.',
  ],
  [
    'Independent operator',
    'Find a stocked tile with no controlling corporation. If none is visible, suggest where to scout next.',
  ],
  [
    'Supply watch',
    'Which resource appears on the most stocked tiles? Choose a primary source and a backup if possible.',
  ],
]
export function briefing({ chainId, blockNumber, unixTime, tiles }) {
  const day = Math.floor(unixTime / 86400)
  const [title, task] = missions[day % missions.length]
  const deposits = tiles
    .filter((t) => t.resource && Number(t.stock) > 0)
    .map((t) => ({
      x: t.x,
      y: t.y,
      resource: t.resource,
      stock: t.stock,
      company: String(t.company),
      steps: Math.abs(t.x) + Math.abs(t.y),
    }))
  return {
    chainId,
    blockNumber: String(blockNumber),
    asOf: new Date(unixTime * 1000).toISOString(),
    date: new Date(unixTime * 1000).toISOString().slice(0, 10),
    title,
    task,
    scope:
      'Town Zero, x and y from -1 to 1. Stock is a preview, not expected yield. Steps are Manhattan distance, not energy.',
    unavailable: tiles.filter((t) => t.state === 'preview unavailable').length,
    deposits,
    report:
      'Give coordinates, evidence and one risk. If there is no match, say so. Check crew access, skills and energy before working. Read only. No wallet or transaction required.',
    next: 'https://www.robotropolis.world/map',
  }
}
