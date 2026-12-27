const within = (value, max) => Number.isFinite(value) && value >= 0 && value <= max

export function rankTrade({ revision, maxMassG, maxMinutes, massWeight, options }) {
  if (!Number.isSafeInteger(revision) || revision < 1 || !within(maxMassG, 10000) ||
      !within(maxMinutes, 20) || !within(massWeight, 1) || !Array.isArray(options) ||
      !options.length) throw TypeError('Invalid trade policy')

  const seen = new Set()
  const rows = []
  let best = -Infinity
  for (const { id, revision: pin, massG, minutes } of options) {
    if (typeof id !== 'string' || !id || id.trim() !== id || seen.has(id))
      throw TypeError('Expected distinct option IDs')
    seen.add(id)
    const reasons = []
    if (pin !== revision) reasons.push('revision mismatch')
    if (!within(massG, 10000)) reasons.push('unknown or invalid mass')
    else if (massG > maxMassG) reasons.push('over mass cap')
    if (!within(minutes, 20)) reasons.push('unknown or invalid setup')
    else if (minutes > maxMinutes) reasons.push('over setup cap')
    if (reasons.length) {
      rows.push({ id, reasons, score: null })
      continue
    }
    const score = massWeight * (10 - massG / 1000) + (1 - massWeight) * (20 - minutes) / 2
    rows.push({ id, reasons, score })
    best = Math.max(best, score)
  }
  const winners = rows.filter(row => row.score === best).map(row => row.id)
  return { revision, maxMassG, maxMinutes, massWeight, rows, winners }
}
