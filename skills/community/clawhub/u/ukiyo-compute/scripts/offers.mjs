// Public read only. No credentials, checkout or rental operations.
const endpoint = 'https://pay.u-kiyo.ai/api/v1/offers'
const [gpu = '', count = ''] = process.argv.slice(2)
if (gpu === '--onboarding') {
  const response = await fetch('https://pay.u-kiyo.ai/api/v1/terms', {
    redirect:'error', signal:AbortSignal.timeout(15000)
  })
  if (!response.ok) throw Error('Terms unavailable')
  const {data} = await response.json()
  if (!/^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/.test(data?.version ?? '') ||
      new URL(data.url).origin !== 'https://u-kiyo.ai' ||
      !/^[a-f0-9]{64}$/.test(data.sha256 ?? '')) throw Error('Review Terms manually')
  console.log(JSON.stringify({
    review:data.url, version:data.version, privacy:'https://u-kiyo.ai/privacy/',
    next:'Ask for explicit agreement to this version. Stop before signup until approved.',
    onlyAfterAcceptanceForNewAccount:'ukiyo signup --accept-terms '+data.version+' --json',
    then:'The scoped credential is saved automatically. No connect step. Check ukiyo balance --json.'
  }))
} else {
  await list()
}
async function list() {
  const normalize = name => name.toUpperCase().replace(/NVIDIA|[^A-Z0-9]/g, '')
  const response = await fetch(endpoint, {redirect:'error', signal:AbortSignal.timeout(15000)})
  if (!response.ok) throw Error('Live offers unavailable: HTTP ' + response.status)
  const {data} = await response.json()
  if (!Array.isArray(data)) throw Error('Unexpected inventory response')
  const offers = data.filter(row => row.available === true &&
    (!gpu || normalize(row.gpuModel) === normalize(gpu)) &&
    (!count || row.gpuCount === Number(count)))
  offers.sort((a,b) => a.hourlyPriceMinor - b.hourlyPriceMinor)
  for (const row of offers) {
    if (row.currency !== 'USD' || !Number.isSafeInteger(row.hourlyPriceMinor) ||
      row.hourlyPriceMinor < 0 || !Number.isInteger(row.gpuCount) ||
      !Number.isFinite(row.vramGb)) throw Error('Cannot verify inventory units')
    console.log(JSON.stringify({gpu:row.name || row.gpuModel, count:row.gpuCount,
      vramGb:row.vramGb, hourlyRate:'USD ' + (row.hourlyPriceMinor / 100).toFixed(2) + '/hour'}))
  }
  if (!offers.length) console.log('No matching GPUs currently available.')
}
