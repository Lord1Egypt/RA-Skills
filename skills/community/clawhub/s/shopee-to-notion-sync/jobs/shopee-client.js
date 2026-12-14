'use strict';
const { createHash } = require('node:crypto');
const { check } = require('./config');
const { request } = require('./http');

const endpoint = 'https://open-api.affiliate.shopee.com.br/graphql';
const query = `query ProductOffers($keyword: String!, $limit: Int!) {
  productOfferV2(keyword: $keyword, listType: 1, sortType: 2, page: 1, limit: $limit) {
    nodes { itemId productName productLink imageUrl priceMin commission }
  }
}`;

function decimal(value) {
  check((typeof value === 'string' && /^\d+(?:\.\d+)?$/.test(value)) ||
    typeof value === 'number', 'INVALID_AMOUNT');
  const number = Number(value);
  check(Number.isFinite(number) && number >= 0, 'INVALID_AMOUNT');
  return number;
}

function link(value) {
  if (value === null || value === '') return null;
  check(typeof value === 'string' && value.length <= 2000 && URL.canParse(value),
    'INVALID_PRODUCT_LINK');
  const url = new URL(value);
  check(url.protocol === 'https:' && !url.username && !url.password &&
    url.href.length <= 2000, 'INVALID_PRODUCT_LINK');
  return url.href;
}

function product(node) {
  check(node && (typeof node.itemId === 'number' ||
    (typeof node.itemId === 'string' && /^[1-9]\d*$/.test(node.itemId))),
    'INVALID_PRODUCT_ID');
  const id = Number(node.itemId);
  check(Number.isSafeInteger(id) && id > 0, 'INVALID_PRODUCT_ID');
  check(typeof node.productName === 'string' && node.productName.trim() &&
    node.productName.length <= 2000 && !/[\p{Cc}\u202a-\u202e\u2066-\u2069]/u.test(node.productName),
    'INVALID_PRODUCT_NAME');
  return {
    id, name: node.productName.trim(), price: decimal(node.priceMin),
    commission: decimal(node.commission), image: link(node.imageUrl), url: link(node.productLink)
  };
}

async function search({ appId, secret }, { keyword, limit }) {
  const body = JSON.stringify({ query, variables: { keyword, limit } });
  const timestamp = Math.floor(Date.now() / 1000).toString();
  const signature = createHash('sha256').update(appId + timestamp + body + secret).digest('hex');
  const result = await request('SHOPEE', endpoint, 'POST', {
    'Content-Type': 'application/json',
    Authorization: `SHA256 Credential=${appId},Timestamp=${timestamp},Signature=${signature}`
  }, body);
  const nodes = result?.data?.productOfferV2?.nodes;
  check((result?.errors === undefined || (Array.isArray(result.errors) && !result.errors.length))
    && Array.isArray(nodes), 'SHOPEE_INVALID_RESULT');
  const products = nodes.slice(0, limit).map(product);
  check(new Set(products.map(p => p.id)).size === products.length, 'DUPLICATE_SHOPEE_ID');
  return products;
}

module.exports = { search };
