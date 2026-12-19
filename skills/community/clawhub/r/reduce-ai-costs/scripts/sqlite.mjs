import { lstat } from 'node:fs/promises';
import { resolve } from 'node:path';
import { normalizeUsage } from './imports.mjs';
import { validateUsage } from './compare.mjs';

const limit = 100_000;
const columns = {
  model: ['model', 'model_id'],
  input: ['input', 'input_tokens'],
  output: ['output', 'output_tokens'],
  cache_read: ['cache_read', 'cache_read_input_tokens', 'cache_read_tokens'],
  cache_write: ['cache_write', 'cache_creation_input_tokens', 'cache_write_tokens'],
  current_usd: ['current_usd', 'cost_usd'],
  endpoint: ['endpoint'],
  path: ['path', 'source_path'],
  line: ['line', 'source_line'],
};
// OmniRoute call_logs uses inclusive input. Send only these scalar fields
// through the same normalizer as a token-only OmniRoute export. Dashboard
// cost estimates and HTTP request paths are not bills or source filenames.
const omniColumns = {
  model: columns.model, input_tokens: ['tokens_in'], output_tokens: ['tokens_out'],
  cache_read: ['tokens_cache_read'], cache_write: ['tokens_cache_write'],
  total_tokens: ['tokens_total', 'total_tokens'], current_usd: ['current_usd', 'billed_usd'],
  provider: ['provider'], endpoint: ['endpoint'], duration_ms: ['duration_ms'], status_code: ['status_code'],
  path: ['source_path'], line: ['source_line'],
};
const endpoints = new Map([
  ['/v1/chat/completions', 'chat'], ['/v1/responses', 'responses'],
  ['/v1/messages', 'messages'], ['/v1/embeddings', 'embeddings'],
]);

function projection(info, omni) {
  const result = [];
  for (const [field, names] of Object.entries(omni ? omniColumns : columns)) {
    const matches = info.filter(c => names.includes(c.name.toLowerCase()));
    if (!matches.length && !['model', 'input', 'output', 'input_tokens', 'output_tokens'].includes(field)) continue;
    if (matches.length !== 1 || matches[0].hidden !== 0)
      throw new Error('Expected one ordinary SQLite column for ' + field + '. Check the column mapping.');
    // Use only known identifiers. Keep invalid text or blobs out of the result,
    // especially where a table uses "input" for the prompt instead of a count.
    const col = '"' + matches[0].name.toLowerCase() + '"';
    const chars = { model: 150, provider: 120, endpoint: 120, path: 1024 }[field];
    const allowed = chars ? "typeof(" + col + ")='text' AND length(" + col + ') <= ' + chars
      : "typeof(" + col + ") IN ('integer','real')";
    const invalid = chars ? 'NULL' : 'CASE WHEN ' + col + ' IS NULL THEN NULL ELSE -1 END';
    result.push('CASE WHEN ' + allowed + ' THEN ' + col + ' ELSE ' + invalid + ' END AS "' + field + '"');
  }
  return result.join(', ');
}

export async function readSqlite(file, table) {
  if (typeof table !== 'string' || !/^[a-z_][a-z_0-9]{0,127}$/i.test(table) || /^sqlite_/i.test(table))
    throw new Error('Use a simple SQLite table name, with letters, numbers or underscores.');
  const path = resolve(file);
  if (!(await lstat(path).catch(() => null))?.isFile())
    throw new Error('Choose an existing local SQLite file. Symlinks are skipped.');
  const [major, minor] = process.versions.node.split('.').map(Number);
  const api = major >= 24 || (major === 22 && minor >= 13) || (major === 23 && minor >= 4)
    ? await import('node:sqlite').catch(() => null) : null;
  if (!api) throw new Error('Use Node.js 24 or newer with node:sqlite, or supply --usage instead.');

  let db, omni;
  const requests = [];
  try {
    db = new api.DatabaseSync(path, { readOnly: true, allowExtension: false });
    db.exec('PRAGMA query_only=ON; PRAGMA trusted_schema=OFF; BEGIN');
    const spec = db.prepare("PRAGMA main.table_list('" + table + "')").get();
    if (spec?.type !== 'table') throw new Error('Select an ordinary physical SQLite table.');
    const info = db.prepare("PRAGMA main.table_xinfo('" + table + "')").all();
    omni = table.toLowerCase() === 'call_logs' && info.some(c => /^tokens_(in|out)$/i.test(c.name));
    const fields = projection(info, omni);
    const sql = 'SELECT ' + fields + ' FROM main."' + table + '" LIMIT ' + (limit + 1);
    for (const row of db.prepare(sql).iterate()) {
      if (requests.length >= limit) throw new Error('SQLite import exceeds 100,000 rows. Provide a smaller sample.');
      if (endpoints.has(row.endpoint)) row.endpoint = endpoints.get(row.endpoint);
      requests.push({ ...row });
    }
  } catch (error) {
    if (error.code) throw new Error('Unable to read SQLite data. Check the database, table and column types.');
    throw error;
  } finally {
    db?.close();
  }
  const data = omni ? normalizeUsage(JSON.stringify(requests), { format: 'omniroute' }) : { requests };
  return validateUsage(data);
}
