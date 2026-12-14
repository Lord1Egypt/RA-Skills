'use strict';
const { setTimeout: pause } = require('node:timers/promises');
const { check, notionId } = require('./config');
const { request } = require('./http');

function properties(p) {
  return {
    id: { number: p.id },
    nome: { title: [{ text: { content: p.name } }] },
    valor: { number: p.price },
    'valor da comissão': { number: p.commission },
    categoria: { select: { name: 'Shopee' } },
    'url da imagem': { url: p.image },
    'link do produto': { url: p.url }
  };
}

function notionClient({ token, databaseId }) {
  let nextRequest = 0;
  async function call(method, path, payload) {
    const delay = nextRequest - Date.now();
    if (delay > 0) await pause(delay);
    nextRequest = Date.now() + 350;
    return request('NOTION', 'https://api.notion.com/v1/' + path, method, {
      Authorization: 'Bearer ' + token,
      'Notion-Version': '2025-09-03',
      'Content-Type': 'application/json'
    }, payload === undefined ? undefined : JSON.stringify(payload));
  }

  async function source() {
    const db = await call('GET', 'databases/' + notionId(databaseId));
    check(Array.isArray(db?.data_sources) && db.data_sources.length === 1,
      'EXPECTED_ONE_DATA_SOURCE');
    return notionId(db.data_sources[0]?.id);
  }

  async function find(sourceId, id) {
    const result = await call('POST', 'data_sources/' + notionId(sourceId) + '/query', {
      filter: { property: 'id', number: { equals: id } }, page_size: 2
    });
    check(Array.isArray(result?.results) && typeof result.has_more === 'boolean',
      'NOTION_INVALID_RESULT');
    check(!result.has_more && result.results.length <= 1, 'DUPLICATE_NOTION_ID');
    if (!result.results.length) return null;
    const page = result.results[0];
    check(page?.object === 'page' && typeof page.last_edited_time === 'string' &&
      page.properties?.id?.number === id, 'NOTION_INVALID_PAGE');
    return { id: notionId(page.id), edited: page.last_edited_time };
  }

  async function write(sourceId, { product, existing }) {
    // Never silently switch an approved create to an update (or the reverse).
    const current = await find(sourceId, product.id);
    check(current?.id === existing?.id && current?.edited === existing?.edited,
      'PREVIEW_OUTDATED');
    const fields = properties(product);
    const saved = existing
      ? await call('PATCH', 'pages/' + notionId(existing.id), { properties: fields })
      : await call('POST', 'pages', {
          parent: { type: 'data_source_id', data_source_id: notionId(sourceId) },
          properties: fields
        });
    check(saved?.object === 'page' && saved.id && (!existing || saved.id === existing.id),
      'NOTION_UNCONFIRMED');
  }

  return { source, find, write };
}
module.exports = { notionClient };
