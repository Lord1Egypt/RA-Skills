// Structural review of a JSON worksheet, never a permit or a runner.
const filled = value => typeof value === 'string' && value.trim().length > 0

export function reviewDraft(card) {
  const gaps = []
  const oversight = card?.oversight
  if (oversight?.role !== 'qualified human structural test supervisor' ||
      oversight.coverage !== 'continuous in-person oversight' ||
      oversight.canStop !== true) gaps.push('oversight')

  const stops = card?.stopConditions
  if (!Array.isArray(stops) || stops.length < 3 || !Array.from(stops).every(filled) ||
      new Set(stops.map(stop => stop.trim())).size < 3 ||
      !filled(card.response) || !filled(card.hazard)) gaps.push('stop conditions')

  const scope = card?.contract
  if (!['projectId', 'contractId', 'specimen', 'adhesive', 'cure', 'supports',
    'placement', 'failure'].every(key => filled(scope?.[key])) ||
    !['revision', 'spanMm', 'minimumGrams', 'minimumMs'].every(key =>
      Number.isSafeInteger(scope[key]) && scope[key] > 0)) gaps.push('contract')

  if (!['id', 'author', 'source', 'recordedAt', 'evidenceRequest'].every(key =>
    filled(card?.[key]))) gaps.push('documentation')

  if (card?.kind !== 'plan-only' || card.synthetic !== true ||
      card.authorization !== 'not-granted' || card.runReadiness !== 'blocked' ||
      card.execution !== 'not-run') gaps.push('plan boundary')

  return {
    draft: gaps.length ? 'blocked' : 'complete for review', gaps,
    authorization: 'not-granted', runReadiness: 'blocked', execution: 'not-run'
  }
}
