const site = 'https://www.tourcir.com';
const origin = 'https://dvoampxtkbydifbopozm.supabase.co';
const uuid = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i;
async function read(url, headers = {}) {
  const response = await fetch(url, { headers, redirect: 'error', signal: AbortSignal.timeout(10000) });
  if (!response.ok) throw Error('TourCir HTTP ' + response.status);
  return response.json();
}

async function search(query = '', city = '', ...extra) {
  const valid = s => s.length <= 100 && /[\p{L}\p{N}]/u.test(s) && !/[%*_\\\p{Cc}]/u.test(s);
  if (extra.length || !valid(query) || (city && !valid(city))) {
    throw Error('Use search.mjs "place name or UUID" ["city"] without wildcards');
  }
  const config = await read(site + '/api/tourcir-config');
  const key = config.supabaseAnonKey;
  if (config.supabaseUrl !== origin || typeof key !== 'string' || !key) throw Error('Unexpected public configuration');
  const params = new URLSearchParams({
    select: 'id,title,city_name,address,latitude,longitude,category_key,practical_notes',
    order: 'title.asc,id.asc', limit: '11'
  });
  if (uuid.test(query)) params.set('id', 'eq.' + query);
  else params.set('title', 'ilike.*' + query + '*');
  if (city) params.set('city_name', 'ilike.*' + city + '*');
  const rows = await read(origin + '/rest/v1/tourcir_public_pois?' + params,
    { apikey: key, Authorization: 'Bearer ' + key });
  if (!Array.isArray(rows) || rows.some(p => !uuid.test(p.id))) throw Error('Unexpected place response');
  return { more: rows.length > 10, places: rows.slice(0, 10).map(p => ({
    ...p, url: site + '/place/' + p.id
  })) };
}
search(...process.argv.slice(2)).then(data => console.log(JSON.stringify(data, null, 2)))
  .catch(error => { console.error(error.message); process.exitCode = 1; });
