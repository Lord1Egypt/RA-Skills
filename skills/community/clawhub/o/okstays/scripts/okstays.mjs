#!/usr/bin/env node
// okstays: hotels ranked by comfort, from the command line. A thin client for the public OKstays MCP server
// (https://okstays.com/api/mcp): no account, no key, no dependencies. Output is Markdown an AI agent (or a person) can
// read; --json prints the server's answer as it came. Every place comes with its okstays.com link: pass it on as is.

const VERSION = '1.0.1'
const ENDPOINT = 'https://okstays.com/api/mcp'
const TIMEOUT_MS = 90_000 // the server wakes from idle on the first call; a new destination can take 20 s
const UA = `okstays-cli/${VERSION} (+https://github.com/okstays/okstays-skill)`
// links the CLI writes itself (only where the server gives an id without a page), tagged as the CLI's own (fromCli)
const LINK_TAG = 'utm_source=okstays-cli&utm_medium=referral&via=mcp'
// Links from the CLI say so (utm_source=okstays-cli), so its visits show apart from the MCP server's in analytics; via=mcp
// stays, so bookings still count in the AI agents' channel (okstays.com lib/tracking.ts reads via=mcp first)
const fromCli = (s) => String(s).replace(/utm_source=okstays-mcp/g, 'utm_source=okstays-cli')

class CliError extends Error {
  constructor(message, code = 1) {
    super(message)
    this.code = code
  }
}

const HELP = `okstays ${VERSION}: hotels ranked by comfort, from what guests report (okstays.com)

Usage: okstays <command> [arguments] [options]

Commands:
  search <destination>      Places ranked by Comfort Score (10 at most per page)
  hotel <id>                One place in depth: scores, why, complaints, link
  compare <id> <id> [...]   Two to four places side by side, with a verdict
  similar <id>              Places in the same destination that score most like it
  city <destination>        A destination at a glance: areas, best months, city tax
  cities [--country <c>]    The destinations covered
  filters                   Every comfort filter (for --need) and travel style (for --style)
  plan "<stops>"            Hotels for a multi-stop trip, e.g. "Lisbon 3, Porto 2"

Options for search:
  --need <filter>           A quality every place must score 8+ on; repeat it or use commas
                            (quiet, soundproofing, comfy-beds, good-ac, shower, clean, wifi...)
  --style <style>           A travel style: deep-sleep, digital-nomad, family, romantic, business,
                            solo-safe, luxury, budget-comfort, avoid-crowds, long-stays
  --kind <kind>             hotels (default), apartments, guest-houses, hostels or any
  --max-price <usd>         Maximum indicative price a night, in US dollars
  --min-score <0-10>        Minimum Comfort Score
  --area <name>             A neighbourhood or area
  --near <lat,lng>          Near a landmark the user names; --radius <km> (default 3)
  --sort <order>            best (default), cheapest, priciest, value or nearest
  --name <text>             Look a place up by name in this destination
  --limit <1-10>            Places per page (default 10); --page <1-5> for the next ones

Stay (search, hotel, compare, similar, city): --checkin YYYY-MM-DD --checkout YYYY-MM-DD --adults <1-8>
  Links then open each place's page on those dates.

Options for hotel: --full (every signal), --focus <filter,...> (the qualities the user asked about)
Options for similar: --cheaper, --max-price <usd>, --limit <1-10>
Options for plan: --start YYYY-MM-DD, --style, --kind, --need, --max-price, --min-score, --adults,
  --alternatives <0-3>. Stops: "City nights, City nights"; an area in brackets: "Lisbon (Alfama) 3".

Output: Markdown. --json prints the server's answer as JSON. --help, --version.

Examples:
  okstays search barcelona --need quiet --need comfy-beds --max-price 200
  okstays search tokyo --style deep-sleep --kind any --limit 5
  okstays hotel 9650857
  okstays compare 9650857 1242978
  okstays plan "Lisbon 3, Porto 2" --style deep-sleep --start 2027-05-10

Fair use: 60 calls a minute and 2,000 a day per user. Rankings are never paid for.
More: https://okstays.com/mcp`

// ── arguments ───────────────────────────────────────────────────────────────────────────────────────────────────
const BOOLEAN = new Set(['json', 'full', 'cheaper', 'help', 'version'])
const REPEATABLE = new Set(['need', 'focus'])
const KNOWN = new Set([...BOOLEAN, ...REPEATABLE, 'style', 'kind', 'max-price', 'min-score', 'area', 'near', 'radius', 'sort',
  'name', 'limit', 'page', 'checkin', 'checkout', 'adults', 'country', 'start', 'alternatives'])

function parseArgs(argv) {
  const positional = []
  const opts = {}
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    if (a === '-h') { opts.help = true; continue }
    if (a === '-v') { opts.version = true; continue }
    if (!a.startsWith('--')) { positional.push(a); continue }
    let [key, value] = a.slice(2).split(/=(.*)/s)
    if (!KNOWN.has(key)) throw new CliError(`Unknown option --${key}. See okstays --help.`)
    if (BOOLEAN.has(key)) { opts[key] = true; continue }
    if (value === undefined) {
      value = argv[++i]
      if (value === undefined || value.startsWith('--')) throw new CliError(`--${key} needs a value. See okstays --help.`)
    }
    if (REPEATABLE.has(key)) {
      const parts = value.split(',').map((s) => s.trim()).filter(Boolean)
      opts[key] = [...(opts[key] || []), ...parts]
    } else opts[key] = value
  }
  return { positional, opts }
}

function num(opts, key, { min, max, int = false } = {}) {
  if (opts[key] === undefined) return undefined
  const n = Number(opts[key])
  if (!Number.isFinite(n) || (int && !Number.isInteger(n)) || (min !== undefined && n < min) || (max !== undefined && n > max)) {
    const range = min !== undefined && max !== undefined ? ` from ${min} to ${max}` : min !== undefined ? ` of at least ${min}` : ''
    throw new CliError(`--${key} must be a ${int ? 'whole number' : 'number'}${range}.`)
  }
  return n
}

function date(opts, key) {
  const v = opts[key]
  if (v === undefined) return undefined
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v) || Number.isNaN(Date.parse(v))) throw new CliError(`--${key} must be a date as YYYY-MM-DD.`)
  return v
}

/** "comfy-beds" and "comfy beds" both work: the server matches filter ids, names and labels */
const needs = (list) => (list || []).map((s) => (s.includes('_') ? s : s.replace(/-/g, ' ')))

function stay(opts) {
  const out = {}
  const checkin = date(opts, 'checkin')
  const checkout = date(opts, 'checkout')
  if ((checkin && !checkout) || (!checkin && checkout)) throw new CliError('Give both --checkin and --checkout, or neither.')
  if (checkin) Object.assign(out, { checkin, checkout })
  const adults = num(opts, 'adults', { min: 1, max: 8, int: true })
  if (adults !== undefined) out.adults = adults
  return out
}

const defined = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && !(Array.isArray(v) && v.length === 0)))

function hotelId(v, what = 'a place id') {
  if (!v || !/^\d{1,12}$/.test(v)) throw new CliError(`Give ${what}: the number from a search, e.g. okstays hotel 9650857.`)
  return v
}

/** "Lisbon 3, Porto 2", "Lisbon:3; Porto:2", "Lisbon (Alfama) 3 nights" */
function parseStops(text) {
  const stops = String(text || '').split(/[,;\n]+/).map((s) => s.trim()).filter(Boolean).map((part) => {
    const m = part.match(/^(.+?)\s*(?:\(([^)]+)\))?\s*[:\s]\s*(\d{1,2})\s*(?:nights?)?$/i)
    if (!m) throw new CliError(`Can't read the stop "${part}". Write stops as "City nights", e.g. "Lisbon 3, Porto 2".`)
    const nights = Number(m[3])
    if (nights < 1 || nights > 30) throw new CliError(`"${part}": nights must be from 1 to 30.`)
    return defined({ location: m[1].trim(), nights, district: m[2]?.trim() })
  })
  if (stops.length === 0) throw new CliError('Give the stops, e.g. okstays plan "Lisbon 3, Porto 2".')
  if (stops.length > 8) throw new CliError('A trip can have 8 stops at most.')
  return stops
}

// ── the server ──────────────────────────────────────────────────────────────────────────────────────────────────
async function callTool(name, args) {
  let res
  try {
    res = await fetch(ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', 'User-Agent': UA },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name, arguments: args } }),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch (e) {
    const why = e?.name === 'TimeoutError' ? `no answer within ${TIMEOUT_MS / 1000} s` : e?.cause?.code || e?.message || 'network error'
    throw new CliError(`Couldn't reach OKstays (${why}). Check the connection and try again.`, 4)
  }
  if (res.status === 429) {
    throw new CliError(`OKstays is limiting requests from this connection. Wait ${res.headers.get('retry-after') || 60} seconds and try again (fair use: 60 calls a minute, 2,000 a day).`, 3)
  }
  const type = res.headers.get('content-type') || ''
  const body = await res.text()
  let data
  try {
    // the server answers with JSON; a streamable-HTTP server may answer with an event stream instead
    data = type.includes('text/event-stream')
      ? JSON.parse(body.split('\n').filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trim()).filter(Boolean).pop())
      : JSON.parse(body)
  } catch {
    throw new CliError(`OKstays answered HTTP ${res.status} with something unexpected. Try again in a minute.`, 4)
  }
  if (data.error) throw new CliError(`OKstays: ${data.error.message || 'request failed'}`, res.status >= 500 ? 4 : 2)
  const result = data.result || {}
  const text = (result.content || []).filter((c) => c.type === 'text').map((c) => c.text).join('\n')
  if (result.isError) throw new CliError(cliWords(text) || 'OKstays could not answer this request.', /limit|busy|retry/i.test(text) ? 3 : 2)
  try {
    return JSON.parse(text)
  } catch {
    return { text }
  }
}

/** The server's errors name its tools; say the CLI's commands instead */
const cliWords = (text) => String(text || '').replace(/Use list_cities/g, 'Run okstays cities').replace(/\blist_cities\b/g, 'okstays cities')
  .replace(/\bget_filters\b/g, 'okstays filters').replace(/\bsearch_hotels\b/g, 'okstays search').replace(/\bget_hotel\b/g, 'okstays hotel')

// ── Markdown ────────────────────────────────────────────────────────────────────────────────────────────────────
const KIND = { hotels: 'hotel', apartments: 'apartment', 'guest-houses': 'guest house', hostels: 'hostel', other: 'place' }
const cs = (n) => (typeof n === 'number' ? n.toFixed(2) : 'n/a')
const sc = (n) => (typeof n === 'number' ? n.toFixed(1) : 'n/a')
const usd = (n) => (typeof n === 'number' ? `US$${Math.round(n).toLocaleString('en-US')}` : null)
const count = (n) => (typeof n === 'number' ? n.toLocaleString('en-US') : n)

function slugify(name) {
  // the site's own slug rule (a page with another slug redirects to the right one)
  const fold = { ł: 'l', ı: 'i', đ: 'd', ß: 'ss', ð: 'd', þ: 'th', æ: 'ae', ø: 'o', œ: 'oe', ħ: 'h' }
  return String(name || '').toLowerCase().replace(/[\u0142\u0131\u0111\u00df\u00f0\u00fe\u00e6\u00f8\u0153\u0127]/g, (c) => fold[c]).normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'place'
}
const pageOf = (h) => h.page || `https://okstays.com/hotel/${h.id}/${slugify(h.name)}?${LINK_TAG}`

/** One place as a block: the facts line, its strengths (+) and complaints (-) with the reasons, then its link */
function placeBlock(h, i, extra = []) {
  const head = [`**${h.name}**${h.kind && KIND[h.kind] ? ` (${KIND[h.kind]})` : ''}`, `Comfort Score ${cs(h.comfort_score)}`]
  if (usd(h.price_usd)) head.push(`${usd(h.price_usd)} a night`)
  if (h.district) head.push(h.district)
  const lines = [`${i === undefined ? '-' : `${i}.`} ${head.join(' · ')}`]
  const facts = [...extra]
  if (typeof h.guest_rating === 'number') facts.push(`guest rating ${sc(h.guest_rating)}${h.reviews ? ` from ${count(h.reviews)} reviews` : ''}`)
  if (typeof h.persona_score === 'number') facts.push(`travel style score ${cs(h.persona_score)}`)
  if (typeof h.distance_km === 'number') facts.push(`${h.distance_km} km away`)
  if (h.area_type) facts.push(h.area_type)
  facts.push(`id ${h.id}`)
  lines.push(`   ${facts.join(' · ')}`)
  for (const s of h.strengths || []) lines.push(`   + ${s.label} ${sc(s.score)}${s.why ? `: ${s.why}` : ''}`)
  for (const c of h.caveats || []) lines.push(`   - ${c.label} ${sc(c.score)}${c.why ? `: ${c.why}` : ''}`)
  if (h.city_tax) lines.push(`   ${h.city_tax}`)
  lines.push(`   ${pageOf(h)}`)
  return lines.join('\n')
}

function footer(d, more) {
  const out = []
  if (more) out.push(more)
  if (d.see_also) out.push(`All of them on OKstays: ${d.see_also}`)
  if (d.stay_note) out.push(d.stay_note)
  if (d.note) out.push(d.note)
  return out.length ? `\n${out.join('\n')}` : ''
}

function evidenceLine(list) {
  const ev = [...new Set(list.map((h) => h.evidence).filter(Boolean))]
  return ev.length === 1 ? `\n\n${ev[0]}` : ''
}

/** {"check_in":"2027-04-02","check_out":"2027-04-05","nights":3,"adults":2} -> "2027-04-02 to 2027-04-05 (3 nights), 2 adults" */
function stayText(s) {
  if (typeof s === 'string') return s
  const parts = []
  if (s.check_in && s.check_out) parts.push(`${s.check_in} to ${s.check_out}${s.nights ? ` (${s.nights} night${s.nights === 1 ? '' : 's'})` : ''}`)
  if (s.adults) parts.push(`${s.adults} adult${s.adults === 1 ? '' : 's'}`)
  return parts.join(', ') || JSON.stringify(s)
}

function fmtSearch(d, rerun, perPage = 10) {
  const list = d.hotels || []
  const kind = d.property_type && d.property_type !== 'any' ? d.property_type.replace('-', ' ') : 'places to stay'
  const out = [`# ${kind.charAt(0).toUpperCase() + kind.slice(1)} in ${d.location}`]
  const sub = [`Ranked by ${d.ranked_by || 'OKstays Comfort Score'}`, `${count(d.total_matches ?? list.length)} matches`]
  if (d.pages) sub.push(`page ${d.pages.current} of ${d.pages.total}`)
  out.push(sub.join(' · '))
  if (d.location_note) out.push(d.location_note)
  if (d.stay) out.push(`Stay: ${stayText(d.stay)}`)
  out.push('')
  if (list.length === 0) out.push('No place matches all of this. Try fewer --need filters, a higher --max-price or another --area.')
  list.forEach((h, k) => {
    const extra = []
    if (d.hotel_name && h.in_rankings === false) extra.push(`not ranked: ${h.not_ranked_because || 'outside the rankings'}`)
    out.push(placeBlock(h, ((d.pages?.current || 1) - 1) * perPage + k + 1, extra), '')
  })
  const more = d.next_page ? `More: ${rerun} --page ${d.next_page}` : ''
  return out.join('\n').trimEnd() + evidenceLine(list) + footer(d, more)
}

function fmtHotel(d) {
  const out = [`# ${d.name}`]
  const where = [d.location, d.district, d.address].filter(Boolean).join(' · ')
  if (where) out.push(where)
  const top = [`Comfort Score ${cs(d.comfort_score)}/10`]
  if (d.rank_line) top.push(`${d.rank_line}${d.city_hotels ? ` (of ${count(d.city_hotels)})` : ''}`)
  if (usd(d.price_usd)) top.push(`${usd(d.price_usd)} a night (indicative)`)
  if (typeof d.guest_rating === 'number') top.push(`guest rating ${sc(d.guest_rating)}${d.reviews ? ` from ${count(d.reviews)} reviews` : ''}`)
  out.push(top.join(' · '))
  if (d.comfort_score_note) out.push(d.comfort_score_note)
  if (d.in_rankings === false) out.push(`Not in the rankings${d.not_ranked_because ? `: ${d.not_ranked_because}` : '.'}`)
  if (d.evidence) out.push(d.evidence)
  if (d.description) out.push('', d.description)
  if (d.score_breakdown) {
    const b = d.score_breakdown
    const parts = [['Must-haves', b.must_haves], ['Sleep & room', b.sleep_room], ['Service', b.service], ['Perks', b.extras], ['Location', b.location]]
    out.push('', `Parts: ${parts.filter(([, v]) => typeof v === 'number').map(([k, v]) => `${k} ${sc(v)}`).join(' · ')}`)
  }
  const section = (title, list) => {
    if (!list?.length) return
    out.push('', `## ${title}`)
    for (const s of list) {
      const v = s.not_offered ? 'not offered' : s.score === null || s.score === undefined ? 'no score' : sc(s.score)
      out.push(`- ${s.label} ${v}${s.why ? `: ${s.why}` : ''}`)
    }
  }
  section('Must-haves', d.must_haves)
  section('What the user asked about', d.asked_about || d.focus)
  section('Strengths', d.strengths)
  section('Complaints', d.caveats)
  if (Array.isArray(d.filters)) section('Every signal', d.filters)
  if (d.area && typeof d.area === 'object') {
    const a = d.area
    const bits = [a.type && `area: ${a.type}`, typeof a.sights_within_1km === 'number' && `${a.sights_within_1km} sights within 1 km`,
      typeof a.bars_within_300m === 'number' && `${a.bars_within_300m} bars within 300 m`,
      typeof a.nearest_metro_train_tram_stop_m === 'number' && `public transport ${a.nearest_metro_train_tram_stop_m} m away`].filter(Boolean)
    if (bits.length) out.push('', bits.join(' · '))
  }
  if (d.city_tax) out.push(d.city_tax)
  if (d.full_detail) out.push(`More: okstays hotel ${d.id} --full ${d.full_detail.replace(/^detail="full" /, '')}`)
  out.push('', `OKstays page: ${d.page}`)
  if (d.city_page) out.push(`Its destination: ${d.city_page}`)
  return out.join('\n') + footer({ note: d.note, stay_note: d.stay_note })
}

function fmtCompare(d) {
  const hs = d.hotels || []
  const out = ['# Side by side', '']
  const row = (label, f) => `| ${label} | ${hs.map(f).join(' | ')} |`
  out.push(`| | ${hs.map((h) => h.name.replace(/\|/g, '/')).join(' | ')} |`, `|---|${hs.map(() => '---').join('|')}|`)
  out.push(row('Comfort Score', (h) => cs(h.comfort_score)))
  out.push(row('Price a night', (h) => usd(h.price_usd) || 'n/a'))
  out.push(row('Area', (h) => h.district || ''))
  const parts = [['Must-haves', 'must_haves'], ['Sleep & room', 'sleep_room'], ['Service', 'service'], ['Perks', 'extras'], ['Location', 'location']]
  for (const [label, key] of parts) out.push(row(label, (h) => sc(h.score_breakdown?.[key])))
  out.push(row('Guest rating', (h) => (typeof h.guest_rating === 'number' ? sc(h.guest_rating) : 'n/a')))
  if (d.main_differences?.length) {
    out.push('', '## Where they differ most')
    for (const m of d.main_differences) {
      const vals = (m.scores || []).map((s) => `${s.name}: ${s.not_offered ? 'not offered' : s.score === null ? 'no score' : sc(s.score)}`)
      out.push(`- ${m.label}${m.leader ? ` (better: ${m.leader})` : ''}: ${vals.join('; ')}`)
    }
  }
  const v = d.verdict || {}
  const verdict = [v.best_comfort && `best comfort: ${v.best_comfort.name} (${cs(v.best_comfort.comfort_score)})`,
    v.cheapest && `cheapest: ${v.cheapest.name} (${usd(v.cheapest.price_usd)})`,
    v.best_value && `best value: ${v.best_value.name}${v.best_value.comfort_points_per_100_usd ? ` (${v.best_value.comfort_points_per_100_usd} comfort points per US$100)` : ''}`].filter(Boolean)
  if (verdict.length) out.push('', `Verdict: ${verdict.join('; ')}.`)
  out.push('', '## Each place')
  hs.forEach((h, k) => out.push(placeBlock(h, k + 1), ''))
  return out.join('\n').trimEnd() + footer({ note: d.note, stay_note: d.stay_note })
}

function fmtSimilar(d) {
  const ref = d.similar_to || {}
  const out = [`# Like ${ref.name} (Comfort Score ${cs(ref.comfort_score)}${usd(ref.price_usd) ? `, ${usd(ref.price_usd)}` : ''})`, '']
  ;(d.hotels || []).forEach((h, k) => {
    const extra = []
    if (typeof h.similarity_percent === 'number') extra.push(`${h.similarity_percent}% similar`)
    if (typeof h.price_difference_usd === 'number') extra.push(`${h.price_difference_usd >= 0 ? '+' : '-'}${usd(Math.abs(h.price_difference_usd))} a night`)
    if (h.both_strong_on?.length) extra.push(`both strong on ${h.both_strong_on.map((s) => (typeof s === 'string' ? s : s.label)).join(', ')}`)
    out.push(placeBlock(h, k + 1, extra), '')
  })
  if (!d.hotels?.length) out.push('Nothing close enough in this destination.')
  return out.join('\n').trimEnd() + footer(d)
}

function fmtCity(d) {
  const out = [`# ${d.location}`]
  const top = [`${count(d.scored_hotels)} places scored`, `average Comfort Score ${cs(d.avg_comfort_score)}`]
  if (usd(d.median_price_usd)) top.push(`median ${usd(d.median_price_usd)} a night`)
  out.push(top.join(' · '))
  if (d.location_note) out.push(d.location_note)
  if (d.strongest_on?.length) out.push(`Better than the average place on: ${d.strongest_on.map((s) => s.label || s).join(', ')}`)
  if (d.weakest_on?.length) out.push(`Weaker on: ${d.weakest_on.map((s) => s.label || s).join(', ')}`)
  if (d.top_hotels?.length) {
    out.push('', '## Top places')
    d.top_hotels.forEach((h, k) => out.push(`${k + 1}. **${h.name}** · Comfort Score ${cs(h.comfort_score)}${usd(h.price_usd) ? ` · ${usd(h.price_usd)} a night` : ''} · id ${h.id} · ${pageOf(h)}`))
  }
  const w = d.where_to_stay
  if (w?.picks?.length) {
    out.push('', '## Where to stay')
    for (const p of w.picks) out.push(`- ${p.for}: ${p.area}${p.why ? `. ${p.why}` : ''}`)
    if (w.guide) out.push(`Guide: ${w.guide}`)
  } else if (d.best_districts?.length) {
    out.push('', '## Best areas')
    for (const a of d.best_districts.slice(0, 6)) out.push(`- ${a.district}: ${a.hotels} places, average Comfort Score ${cs(a.avg_comfort_score)}${usd(a.avg_price_usd) ? `, ${usd(a.avg_price_usd)} a night` : ''}`)
  }
  const g = d.when_to_go
  if (g) {
    out.push('', '## When to go')
    for (const k of ['best', 'sleep', 'quiet']) if (g[k] && !(k === 'best' && g.sleep?.includes(g.best))) out.push(`- ${g[k]}`)
  }
  if (d.best_for?.length) {
    out.push('', '## Travel styles')
    for (const b of d.best_for.slice(0, 10)) out.push(`- ${b.name}: ${b.hotels} ${b.hotels === 1 ? 'place' : 'places'} · ${b.page}`)
  }
  if (d.city_tax) out.push('', d.city_tax)
  if (d.page) out.push('', `OKstays page: ${d.page}`)
  return out.join('\n') + footer({ note: d.note, stay_note: d.stay_note })
}

function fmtCities(d) {
  const list = d.locations || d.cities || []
  const out = [`# ${count(d.count ?? list.length)} destinations`, '']
  let country = null
  for (const c of [...list].sort((a, b) => (a.country || '').localeCompare(b.country || '') || (b.hotels || 0) - (a.hotels || 0))) {
    if (c.country !== country) {
      country = c.country
      out.push(`## ${country || 'Other'}`)
    }
    out.push(`- ${c.city} (${c.slug}): ${count(c.hotels)} places`)
  }
  return out.join('\n')
}

function fmtFilters(d) {
  const out = ['# Comfort filters (use the id or the label with --need)', '']
  const must = new Set(d.must_haves || [])
  for (const c of d.categories || []) {
    out.push(`## ${c.name}`)
    for (const f of c.filters) out.push(`- ${f.id}: ${f.label}${must.has(f.id) ? ' (must-have)' : ''}. ${f.description || ''}`.trimEnd())
    out.push('')
  }
  if (d.comfort_score_parts?.length) out.push(`Comfort Score parts: ${d.comfort_score_parts.map((p) => `${p.name} ${Math.round(p.weight * 100)}%`).join(' · ')}`, '')
  const styles = d.personas || d.travel_styles || []
  if (styles.length) {
    out.push('# Travel styles (use the id with --style)')
    for (const p of styles) out.push(`- ${p.id}: ${p.name}${p.description ? `. ${p.description}` : ''}`)
  }
  return out.join('\n').trimEnd()
}

function fmtPlan(d) {
  const out = [`# ${d.trip || 'Trip'}${d.nights ? `: ${d.nights} nights` : ''}`]
  if (d.dates) out.push(typeof d.dates === 'string' ? d.dates : JSON.stringify(d.dates))
  for (const s of d.stops || []) {
    const when = [s.check_in && `${s.check_in} to ${s.check_out}`, `${s.nights} night${s.nights === 1 ? '' : 's'}`].filter(Boolean).join(', ')
    out.push('', `## ${s.stop}. ${s.location} (${when})`)
    if (s.note) out.push(s.note)
    if (s.pick) out.push(placeBlock(s.pick, undefined, ['the pick']))
    else out.push('No place matches this stop. Loosen the filters for it.')
    for (const a of s.alternatives || []) out.push(placeBlock(a, undefined, ['alternative']))
    if (s.typical_weather) {
      const t = s.typical_weather
      out.push(`Weather then: ${typeof t === 'string' ? t : [t.high_c !== undefined && `highs ${t.high_c}°C`, t.low_c !== undefined && `lows ${t.low_c}°C`, t.rainy_days !== undefined && `${t.rainy_days} rainy days`].filter(Boolean).join(', ')}`)
    }
    if (s.see_also) out.push(`More for this stop: ${s.see_also}`)
  }
  if (d.uncovered?.length) out.push('', `Not covered by OKstays: ${d.uncovered.join(', ')}.`)
  if (usd(d.estimated_total_usd)) out.push('', `Indicative total for the stays: ${usd(d.estimated_total_usd)}`)
  return out.join('\n') + footer({ note: d.note, stay_note: d.stay_note })
}

// ── commands ────────────────────────────────────────────────────────────────────────────────────────────────────
const quote = (s) => (/^[\w.,:/-]+$/.test(s) ? s : `"${String(s).replace(/"/g, '\\"')}"`)

async function run(argv) {
  const { positional, opts } = parseArgs(argv)
  if (opts.version) return VERSION
  const [cmd, ...rest] = positional
  if (opts.help || !cmd || cmd === 'help') return HELP
  const show = (fmt) => (d) => (opts.json ? JSON.stringify(d, null, 2) : fmt(d))

  switch (cmd) {
    case 'search': {
      const location = rest.join(' ').trim()
      if (!location) throw new CliError('Give a destination, e.g. okstays search lisbon. See okstays cities.')
      let near_lat, near_lng
      if (opts.near !== undefined) {
        const m = String(opts.near).match(/^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$/)
        if (!m) throw new CliError('--near must be "lat,lng", e.g. --near 41.4036,2.1744.')
        ;[near_lat, near_lng] = [Number(m[1]), Number(m[2])]
      }
      const args = defined({
        location, persona: opts.style, property_type: opts.kind, tags: needs(opts.need), max_price: num(opts, 'max-price', { min: 0 }),
        min_score: num(opts, 'min-score', { min: 0, max: 10 }), district: opts.area, near_lat, near_lng,
        radius_km: num(opts, 'radius', { min: 0.1 }), sort_by: opts.sort, hotel_name: opts.name,
        limit: num(opts, 'limit', { min: 1, max: 10, int: true }), page: num(opts, 'page', { min: 1, max: 5, int: true }), ...stay(opts),
      })
      const rerun = ['okstays search', ...argv.filter((a, i) => a !== '--page' && argv[i - 1] !== '--page' && !a.startsWith('--page=') && a !== 'search').map(quote)].join(' ')
      return show((d) => fmtSearch(d, rerun, args.limit || 10))(await callTool('search_hotels', args))
    }
    case 'hotel': {
      const args = defined({ hotel_id: hotelId(rest[0]), detail: opts.full ? 'full' : undefined, focus: needs([...(opts.focus || []), ...(opts.need || [])]), ...stay(opts) })
      return show(fmtHotel)(await callTool('get_hotel', args))
    }
    case 'compare': {
      const ids = rest.flatMap((s) => s.split(',')).map((s) => s.trim()).filter(Boolean)
      if (ids.length < 2 || ids.length > 4) throw new CliError('Give two to four place ids, e.g. okstays compare 9650857 1242978.')
      ids.forEach((id) => hotelId(id, 'place ids'))
      return show(fmtCompare)(await callTool('compare_hotels', defined({ hotel_ids: ids, ...stay(opts) })))
    }
    case 'similar': {
      const args = defined({ hotel_id: hotelId(rest[0]), cheaper_only: opts.cheaper || undefined, max_price: num(opts, 'max-price', { min: 0 }),
        limit: num(opts, 'limit', { min: 1, max: 10, int: true }), ...stay(opts) })
      return show(fmtSimilar)(await callTool('find_similar_hotels', args))
    }
    case 'city':
    case 'overview': {
      const location = rest.join(' ').trim()
      if (!location) throw new CliError('Give a destination, e.g. okstays city lisbon.')
      return show(fmtCity)(await callTool('get_city_overview', defined({ location, ...stay(opts) })))
    }
    case 'cities':
      return show(fmtCities)(await callTool('list_cities', defined({ country: opts.country || (rest.length ? rest.join(' ') : undefined) })))
    case 'filters':
      return show(fmtFilters)(await callTool('get_filters', {}))
    case 'plan':
    case 'trip': {
      const args = defined({
        stops: parseStops(rest.join(' ')), start_date: date(opts, 'start'), persona: opts.style, property_type: opts.kind, tags: needs(opts.need),
        max_price: num(opts, 'max-price', { min: 0 }), min_score: num(opts, 'min-score', { min: 0, max: 10 }),
        adults: num(opts, 'adults', { min: 1, max: 8, int: true }), alternatives: num(opts, 'alternatives', { min: 0, max: 3, int: true }),
      })
      return show(fmtPlan)(await callTool('plan_trip', args))
    }
    default:
      throw new CliError(`Unknown command "${cmd}". See okstays --help.`)
  }
}

run(process.argv.slice(2)).then(
  (out) => process.stdout.write(`${fromCli(out)}\n`),
  (e) => {
    process.stderr.write(`okstays: ${e instanceof CliError ? e.message : e?.stack || e}\n`)
    process.exit(e instanceof CliError ? e.code : 1)
  },
)
