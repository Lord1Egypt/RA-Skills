'use strict';
const { Fail, readJson } = require('./client');

function flatten(items, prefix = '', out = []) {
  for (const it of items || []) {
    const name = prefix ? `${prefix}/${it.name}` : it.name;
    if (it.item) flatten(it.item, name, out);
    else if (it.request) out.push({ name, item: it });
  }
  return out;
}

function fromCollection(file, wanted, vars = {}) {
  const col = readJson(file);
  const all = flatten(col.item);
  const hits = all.filter((x) => x.name === wanted || x.item.name === wanted);
  const found = hits.length ? hits : all.filter((x) => wanted && x.name.includes(wanted));
  if (found.length !== 1) {
    throw new Fail(found.length ? '匹配到多个请求，请写完整名称' : '未找到对应请求', { candidates: (found.length ? found : all).map((x) => x.name) });
  }
  const scope = {};
  for (const v of col.variable || []) if (!v.disabled) scope[v.key] = v.value;
  Object.assign(scope, vars);
  const sub = (s) => String(s ?? '').replace(/\{\{([^}]+)\}\}/g, (m, k) => (scope[k] !== undefined ? scope[k] : m));
  const req = found[0].item.request;
  const url = typeof req.url === 'string' ? req.url : req.url.raw;
  const raw = sub(url);
  const m = raw.match(/^(?:https?:\/\/[^/]+|\{\{[^}]+\}\})?(\/[^?#]*)(?:\?([^#]*))?/);
  if (!m) throw new Fail(`无法解析集合中的地址：${raw}`);
  const r = { method: req.method || 'GET', path: m[1] + (m[2] ? `?${m[2]}` : ''), headers: {} };
  let contentType;
  for (const h of req.header || []) {
    if (h.disabled) continue;
    const value = sub(h.value);
    if (/^content-type$/i.test(h.key)) { contentType = value; continue; }
    if (/^(cookie|sign|x-open-platform-token)$/i.test(h.key) || !value || /\{\{/.test(value)) continue;
    r.headers[h.key] = value;
  }
  const b = req.body;
  if (b && b.mode === 'urlencoded') {
    r.raw = new URLSearchParams((b.urlencoded || []).filter((x) => !x.disabled).map((x) => [sub(x.key), sub(x.value)])).toString();
    r.contentType = 'application/x-www-form-urlencoded;charset=UTF-8';
  } else if (b && b.mode === 'raw' && b.raw) {
    r.raw = sub(b.raw);
    r.contentType = contentType || (b.options?.raw?.language === 'json' ? 'application/json;charset=UTF-8' : 'text/plain;charset=UTF-8');
  } else if (b && b.mode && b.mode !== 'raw') {
    throw new Fail(`暂不支持集合中的 ${b.mode} 请求体`);
  }
  const left = [r.path, r.raw || ''].join(' ').match(/\{\{[^}]+\}\}/g);
  if (left) throw new Fail(`集合变量未赋值：${[...new Set(left)].join(', ')}，请用 --var key=value 提供`);
  return r;
}

module.exports = { fromCollection };
