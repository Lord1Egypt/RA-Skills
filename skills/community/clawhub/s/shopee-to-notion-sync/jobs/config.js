'use strict';

class SyncError extends Error {
  constructor(code) {
    super(code);
    this.code = code;
  }
}

function check(condition, code) {
  if (!condition) throw new SyncError(code);
}

function notionId(value) {
  check(typeof value === 'string' &&
    /^(?:[a-f0-9]{32}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})$/i.test(value),
  'INVALID_NOTION_ID');
  return value;
}

function getConfig() {
  const { SHOPEE_APP_ID: appId, SHOPEE_SECRET: secret,
    NOTION_TOKEN: token, NOTION_DATABASE_ID: databaseId } = process.env;
  check([appId, secret, token, databaseId].every(Boolean), 'MISSING_CONFIGURATION');
  check(/^\d{1,32}$/.test(appId) && /^[!-~]+$/.test(token) && /^[!-~]+$/.test(secret),
    'INVALID_CONFIGURATION');
  return { appId, secret, token, databaseId: notionId(databaseId) };
}

function requestOptions(input) {
  check(input && typeof input === 'object' && !Array.isArray(input) &&
    Object.keys(input).every(k => ['keyword', 'limit', 'target'].includes(k)), 'INVALID_REQUEST');
  const { keyword, limit = 10, target = 'shopee_produtos' } = input;
  check(typeof keyword === 'string' && keyword.trim().length > 0 &&
    keyword.length <= 120 && !/[\p{Cc}\p{Cf}]/u.test(keyword), 'INVALID_KEYWORD');
  check(Number.isInteger(limit) && limit >= 1 && limit <= 50, 'INVALID_LIMIT');
  check(target === 'shopee_produtos', 'INVALID_TARGET');
  return { keyword: keyword.trim(), limit, target };
}

module.exports = { SyncError, check, getConfig, notionId, requestOptions };
