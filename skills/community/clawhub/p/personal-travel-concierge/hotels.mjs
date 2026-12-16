// MIT-0. One stateless, read-only request. No files, credentials or session storage.
const endpoint = 'https://travelconciergeapp.com/api/chatgpt-hotels';
const currencies = 'EUR USD GBP CHF CNY JPY KRW CAD AUD NZD HKD TWD SGD AED SAR INR BRL MXN SEK NOK DKK PLN CZK TRY ZAR'.split(' ');
const boards = ['Any', 'Room only', 'Breakfast included', 'Half board', 'Full board', 'All inclusive'];
const amenities = 'free_wifi free_parking swimming_pool family_rooms non_smoking_rooms restaurant room_service bar fitness_centre spa_wellness airport_shuttle accessible_facilities pets_allowed air_conditioning beachfront'.split(' ');
const stay = ['city', 'country', 'checkin', 'checkout', 'nationality', 'currency', 'rooms'];
const filters = ['hotelName', 'stars', 'amenities', 'board', 'refundableOnly', 'maxTotal'];
const validId = id => typeof id === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,119}$/.test(id);
const integer = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;
const allowed = (obj, keys) => obj && typeof obj === 'object' && !Array.isArray(obj) && Object.keys(obj).every(k => keys.includes(k));
const list = (a, max, check) => Array.isArray(a) && a.length <= max && a.every(check);
const isoDate = s => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s) &&
  Number.isFinite(Date.parse(s)) && new Date(s).toISOString().slice(0, 10) === s;

class UserError extends Error {}
function requireField(ok, field) {
  if (!ok) throw new UserError('Check ' + field + '.');
}

function validate(mode, args) {
  requireField(['search', 'rooms'].includes(mode), 'command (search or rooms)');
  requireField(allowed(args, [...stay, 'offset', ...(mode === 'search' ? filters : ['hotelId'])]), 'allowed fields');
  for (const field of stay) requireField(Object.hasOwn(args, field), field);
  requireField(typeof args.city === 'string' && args.city.length <= 80 && /^\p{L}[\p{L}\p{M} .’'()-]*$/u.test(args.city), 'city');
  for (const k of ['country', 'nationality']) requireField(typeof args[k] === 'string' && /^[A-Z]{2}$/.test(args[k]), k);
  requireField(currencies.includes(args.currency), 'currency');
  requireField(isoDate(args.checkin) && isoDate(args.checkout) && args.checkout > args.checkin, 'stay dates');
  requireField(list(args.rooms, 8, r => allowed(r, ['adults', 'children']) && integer(r.adults, 1, 8) &&
    (!('children' in r) || list(r.children, 4, age => integer(age, 0, 17)))) && args.rooms.length > 0, 'room occupancy');
  if ('offset' in args) requireField(integer(args.offset, 0, 2000), 'offset');
  if (mode === 'rooms') requireField(validId(args.hotelId), 'hotelId');
  if ('hotelName' in args) requireField(typeof args.hotelName === 'string' && args.hotelName.trim() &&
    args.hotelName.length <= 100 && !/[@<>\r\n]|:\/\//.test(args.hotelName), 'hotelName');
  if ('board' in args) requireField(boards.includes(args.board), 'board');
  if ('stars' in args) requireField(list(args.stars, 5, s => integer(s, 1, 5)) && new Set(args.stars).size === args.stars.length, 'stars');
  if ('amenities' in args) requireField(list(args.amenities, 5, s => amenities.includes(s)) && new Set(args.amenities).size === args.amenities.length, 'amenities');
  if ('refundableOnly' in args) requireField(typeof args.refundableOnly === 'boolean', 'refundableOnly');
  if ('maxTotal' in args) requireField(Number.isFinite(args.maxTotal) && args.maxTotal >= 1 && args.maxTotal <= 1e9, 'maxTotal');
}

function verifyHotel(h, args) {
  if (!validId(h?.id) || (args.hotelId && h.id !== args.hotelId) ||
      typeof h.hotelUrl !== 'string' || !/^https:\/\/travelconciergeapp\.com\/\?[a-zA-Z0-9_.,%&=-]+$/.test(h.hotelUrl)) throw new Error();
  const query = new URL(h.hotelUrl).searchParams;
  const expected = new URLSearchParams({hotel: h.id, checkin: args.checkin, checkout: args.checkout,
    nationality: args.nationality, currency: args.currency});
  for (const r of args.rooms) expected.append('room', [r.adults, ...(r.children ?? [])].join(','));
  expected.sort();
  query.sort();
  if (query.toString() !== expected.toString()) throw new Error();
}

async function lookup(mode, args) {
  const name = mode === 'search' ? 'search_hotels' : 'hotel_room_options';
  const reply = await fetch(endpoint, {
    method: 'POST', redirect: 'error', credentials: 'omit', signal: AbortSignal.timeout(30000),
    headers: {'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', 'MCP-Protocol-Version': '2025-11-25'},
    body: JSON.stringify({jsonrpc:'2.0', id:1, method:'tools/call', params:{name, arguments:args}})
  });
  if (reply.status === 429) throw new UserError('Rate limited. Wait at least a minute before retrying.');
  if (!reply.ok) throw new Error();
  const {jsonrpc, id, result, error} = await reply.json();
  if (jsonrpc !== '2.0' || id !== 1 || error || result?.isError) throw new Error();
  const data = result.structuredContent;
  if (data.checkin !== args.checkin || data.checkout !== args.checkout || data.currency !== args.currency ||
      data.roomCount !== args.rooms.length || data.adults !== args.rooms.reduce((n,r) => n+r.adults,0) ||
      data.children !== args.rooms.reduce((n,r) => n+(r.children?.length ?? 0),0)) throw new Error();
  if (mode === 'search') {
    if (!Array.isArray(data.hotels)) throw new Error();
    for (const h of data.hotels) verifyHotel(h, args);
  } else {
    verifyHotel(data.hotel, args);
    if (!Array.isArray(data.offers)) throw new Error();
  }
  return data;
}

try {
  const mode = process.argv[2];
  requireField(process.argv.length === 3, 'command and input via stdin');
  let input = '';
  process.stdin.setEncoding('utf8');
  for await (const chunk of process.stdin) {
    input += chunk;
    requireField(Buffer.byteLength(input) < 18000, 'request size');
  }
  let args;
  try { args = JSON.parse(input.replace(/^\uFEFF/, '')); }
  catch { throw new UserError('Provide a single JSON object via stdin.'); }
  validate(mode, args);
  console.log(JSON.stringify(await lookup(mode, args)));
} catch (error) {
  console.error(error instanceof UserError ? error.message : 'Could not verify live availability. Check trip details or try later.');
  process.exitCode = 1;
}
