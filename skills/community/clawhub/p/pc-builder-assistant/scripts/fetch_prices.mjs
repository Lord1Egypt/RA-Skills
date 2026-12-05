import crypto from 'node:crypto';
import { pathToFileURL } from 'node:url';

export const SOURCE_URL = 'https://www.zhuangjimao.com/diy';
const ENDPOINT = 'https://www.zhuangjimao.com/api/goods/goodsList';
const SEED = 'liveiSYNHzN(3Z';
export const CATEGORIES = [
  ['cpu', 'cpus', 1], ['mb', 'motherboards', 2], ['memory', 'memory', 3],
  ['gpu', 'gpus', 4], ['storage', 'storage', 5], ['psu', 'psus', 6],
  ['cooler', 'coolers', 7], ['case', 'cases', 8], ['display', 'displays', 9],
  ['fan', 'fans', 10, 25],
];

export function decryptPayload(value) {
  try {
    if (typeof value !== 'string' || !value.length) throw new Error();
    const digest = crypto.createHash('md5').update(SEED).digest('hex');
    const decoder = crypto.createDecipheriv('aes-128-cbc', Buffer.from(digest.slice(16)), Buffer.from(digest.slice(0, 16)));
    return JSON.parse(Buffer.concat([decoder.update(Buffer.from(value, 'base64')), decoder.final()]).toString('utf8'));
  } catch { throw new Error('Invalid encrypted price response'); }
}

export function numericPrice(value) {
  if (!['number', 'string'].includes(typeof value) || String(value).trim() === '') return null;
  const price = Number(value);
  const rounded = Math.round((price + Number.EPSILON) * 100) / 100;
  return Number.isFinite(rounded) && rounded > 0 ? rounded : null;
}

export async function requestPage(payload, fetchImpl = globalThis.fetch) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetchImpl(ENDPOINT, {
        method: 'POST', signal: controller.signal,
        headers: { accept: 'application/json', 'content-type': 'application/json', origin: new URL(SOURCE_URL).origin, referer: SOURCE_URL, 'user-agent': 'Mozilla/5.0' },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error('Price request failed');
      const body = await response.json();
      if (!body || body.code !== 1) throw new Error('Invalid price response');
      return decryptPayload(body.data);
    } catch {
      if (attempt === 2) throw new Error('Price request failed after 3 attempts');
    } finally { clearTimeout(timeout); }
    await new Promise(resolve => setTimeout(resolve, 250 * (attempt + 1)));
  }
}

export async function fetchCategory(entry, getPage = requestPage) {
  const [, section, classify, classify1 = 0] = entry;
  const payload = { page: 1, limit: 100, title: '', classify, classify1, filters: {}, zhuban_jiekou: '', zhuban_gongdian: '', cpu_jiekou: '', cpu_gongdian: '', zhuban_ddr: '', neicun_daishu: '', gonghao: 0, zhuban_banxing: '', zhuban_pinlv: '' };
  let total = null;
  let captured = 0;
  let stopped = 0;
  let invalid = 0;
  const seen = new Set();
  const items = [];
  for (let page = 1; page <= (total === null ? 1 : Math.max(1, Math.ceil(total / 100))); page++) {
    const data = await getPage({ ...payload, page });
    if (!data || !Array.isArray(data.list) || !Number.isSafeInteger(Number(data.total)) || Number(data.total) <= 0 || Number(data.total) > 100000) throw new Error('Invalid category response');
    if (total === null) total = Number(data.total);
    if (Number(data.total) !== total) throw new Error('Category total changed during fetch');
    if (data.list.length !== Math.min(100, total - captured)) throw new Error('Incomplete category page');
    for (const raw of data.list) {
      if (!raw || !['string', 'number'].includes(typeof raw.id) || !String(raw.id).trim() || Number(raw.classify) !== classify || (classify1 && Number(raw.classify1) !== classify1)) throw new Error('Invalid item identity');
      const id = String(raw.id);
      if (seen.has(id)) throw new Error('Duplicate item identity');
      seen.add(id);
      captured++;
      if (raw.is_stop !== undefined && ![0, '0', false, null, 1, '1', true].includes(raw.is_stop)) throw new Error('Invalid item availability');
      if ([1, '1', true].includes(raw.is_stop)) { stopped++; continue; }
      const name = String(raw.title || '').trim();
      const price = numericPrice(raw.price ?? raw.classify_price ?? raw.jd_price ?? raw.mall_price);
      if (!name || price === null) { invalid++; continue; }
      if (raw.gid != null && !['string', 'number'].includes(typeof raw.gid)) throw new Error('Invalid item identity');
      items.push({ id, gid: raw.gid == null ? null : String(raw.gid), name, price_cny: price });
    }
  }
  if (captured !== total) throw new Error('Incomplete category capture');
  return { section, total, captured_count: captured, stopped_count: stopped, invalid_price_count: invalid, items };
}

export function parseArgs(args) {
  if (args.length === 1 && args[0] === '--help') return null;
  if (args.length && (args.length !== 2 || args[0] !== '--category')) throw new Error('Usage: node fetch_prices.mjs [--category cpu|mb|memory|gpu|storage|psu|cooler|case|display|fan|all]');
  const key = args[1] === 'mem' ? 'memory' : (args[1] || 'all');
  const selected = key === 'all' ? CATEGORIES : CATEGORIES.filter(entry => entry[0] === key);
  if (!selected.length) throw new Error('Unknown category');
  return selected;
}

export async function main(args = process.argv.slice(2)) {
  const selected = parseArgs(args);
  if (selected === null) { console.log('Usage: node fetch_prices.mjs [--category cpu|mb|memory|gpu|storage|psu|cooler|case|display|fan|all]'); return; }
  const categories = [];
  for (const entry of selected) categories.push(await fetchCategory(entry));
  console.log(JSON.stringify({ schema_version: 1, fetched_at: new Date().toISOString(), source_url: SOURCE_URL, categories }));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
