import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const base = 'https://krillionanswersguide.com';
const ids = Array.from({ length: 7 }, (_, i) => 'p' + (i + 1));
const points = { krillion: 100, deepcut: 85, rare: 60, schooler: 30, tooclever: 15, plankton: 10 };
const normalize = s => s.normalize('NFKC').trim().replace(/\s+/g, ' ').toLowerCase();

function check(ok, message = 'Incomplete or inconsistent guide data. Try again later.') {
  if (!ok) throw new Error(message);
}

function dateOf(date) {
  check(typeof date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(date) &&
    Number.isFinite(Date.parse(date)) && new Date(date).toISOString().startsWith(date), 'Expected a valid YYYY-MM-DD game date.');
  return date;
}

// Keep the public site's FNV-1a bucketing over normalized UTF-16 code units.
function bucketOf(key) {
  let hash = 2166136261;
  for (let i = 0; i < key.length; i++) hash = Math.imul(hash ^ key.charCodeAt(i), 16777619);
  return (hash >>> 0) % 1024;
}

async function get(path) {
  const url = new URL(path, base);
  let response;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      response = await fetch(url, { redirect: 'error', signal: AbortSignal.timeout(10000) });
      if (response.status < 500 || attempt) break;
      await response.body?.cancel();
    } catch (err) {
      if (attempt || !['TimeoutError', 'TypeError'].includes(err.name)) throw err;
    }
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  if (response.status === 404) throw new Error('No record available for that game date or question.');
  check(response.ok, 'Guide unavailable (HTTP ' + response.status + ').');
  check(response.headers.get('X-Krillion-Delivery') === 'static', 'Static data unavailable. Please try again later.');
  return response.json();
}

function recorded(a) {
  check(typeof a?.answer === 'string' && a.answer.trim());
  if (a.tier === 'unscored' && a.score === null) return { answer: a.answer, tier: a.tier, score: null };
  check(Object.hasOwn(points, a.tier) && points[a.tier] === a.score);
  return { answer: a.answer, tier: a.tier, score: a.score };
}

function sum(scores) {
  check(Array.isArray(scores) && scores.length === 7 && scores.every(s => Object.values(points).includes(s)),
    'Provide seven recorded scores, each 10, 15, 30, 60, 85 or 100.');
  const total = scores.reduce((a, b) => a + b, 0);
  return { total, depthMetres: total * 10 };
}

function hint(answer) {
  const words = answer.split(/\s+/);
  const length = Array.from(words.join('')).length;
  return { words: words.length, charactersWithoutSpaces: length,
    ...(length > 1 ? { firstLetter: Array.from(answer)[0] } : {}) };
}

export async function lookup(input, request = get, now = new Date()) {
  const { mode = 'answers', question, date: requested = 'today', answer, scores } = input;
  check(['answers', 'hint', 'score', 'explain', 'total'].includes(mode), 'Unknown mode.');
  const source = path => base + path + '?utm_source=krillion-skill&utm_medium=referral';
  if (mode === 'total') return { ...sum(scores), source: source('/score-calculator/') };
  check(question === undefined || (Number.isInteger(question) && question >= 1 && question <= 7), 'Question must be 1–7.');
  if (mode === 'score') {
    check(question && typeof answer === 'string' && normalize(answer) && answer.length <= 512 && normalize(answer).length <= 512,
      'Provide one question number and a candidate answer of up to 512 characters.');
  }
  const gameDate = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'
  }).format(now);
  const date = requested === 'today' ? gameDate : requested === 'yesterday'
    ? new Date(Date.parse(gameDate) - 86400000).toISOString().slice(0, 10) : dateOf(requested);
  check(date <= gameDate, 'Future game date.');
  const selected = question ? ['p' + question] : ids;
  const index = await request('/agent-data/today.json');
  check(index?.schema === 1 && index.versions && /^[a-f0-9]{64}$/.test(index.revision));
  if (date === gameDate) {
    check(index.date === date, 'No current answers verified for ' + date + ' (New York). Check back after the update.');
  }
  check(Object.hasOwn(index.versions, date), 'No record available for that game date.');
  const day = index.date === date ? index : await request('/agent-data/' + date + '.json');
  check(day.schema === 1 && day.date === date && day.version === index.versions[date] &&
    typeof day.version === 'string' && day.version.startsWith(date + ':') && /:[a-f0-9]{16}$/.test(day.version),
    'The guide changed during lookup. Please retry.');
  check(Array.isArray(day.prompts) && day.prompts.length === 7 && ids.every(id => day.prompts.some(p => p.id === id)));
  const rows = [];
  let questionPath;
  for (const id of selected) {
    const prompt = day.prompts.find(p => p.id === id);
    check(typeof prompt.text === 'string' && prompt.text.trim());
    check(typeof prompt.href === 'string' && prompt.href.startsWith('/answers/' + date + '/' + id) &&
      /^\/answers\/[0-9-]+\/p[1-7](?:-[a-z0-9]+)*\/$/.test(prompt.href));
    questionPath = prompt.href;
    const row = { question: Number(id[1]), prompt: prompt.text };
    if (mode === 'score') {
      const key = normalize(answer);
      const bucket = bucketOf(key);
      const shard = await request('/history-index/v1/' + bucket + '.json');
      check(shard.revision === index.revision && shard.through === index.date && shard.bucket === bucket &&
        Array.isArray(shard.answers) && Array.isArray(shard.questions), 'Score index is out of date. Please retry.');
      const match = shard.answers.find(([word, ref]) => {
        if (normalize(word) !== key) return false;
        const [when, text, href] = shard.questions[ref];
        return when === date && text === prompt.text && href === prompt.href;
      });
      if (!match) rows.push({ ...row, status: 'not_recorded', score: null });
      else {
        const [word, , score] = match;
        const tier = score === null ? 'unscored' : Object.keys(points).find(t => points[t] === score);
        rows.push({ ...row, ...recorded({ answer: word, tier, score }) });
      }
      continue;
    }
    const pick = recorded(prompt.pick);
    if (mode === 'hint') {
      check(pick.score === 100, 'No verified 100-point hint available.');
      rows.push({ ...row, hint: hint(pick.answer) });
    } else {
      if (mode === 'explain') pick.explanation = typeof prompt.explanation === 'string' ? prompt.explanation : null;
      rows.push({ ...row, ...pick });
    }
  }
  const path = mode === 'hint' ? (date === gameDate ? '/hints/' : '/archive/')
    : question ? questionPath : '/answers/' + date + '/';
  return { date, dive: day.dayNumber, rows,
    ...(rows.length === 7 && rows.every(r => Number.isInteger(r.score)) ? sum(rows.map(r => r.score)) : {}),
    source: source(path) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const arg = process.argv[2];
    const input = arg === '-' ? readFileSync(0, 'utf8') : arg;
    console.log(JSON.stringify(await lookup(input ? JSON.parse(input) : {}), null, 2));
  } catch (error) {
    console.error(error instanceof SyntaxError ? 'Expected a valid JSON request or guide response.' : error.message);
    process.exitCode = 1;
  }
}
