'use strict';
/**
 * src/config.js — 本地适配层地址解析。
 *
 * 优先级: --base-url 参数 > TWLOCAL_BASE_URL 环境变量 > 默认 http://127.0.0.1:8084。
 * 与正式包不同: 不读 ~/.xhs-platform/config.json (那里面存的是正式平台地址,
 * 上面没有 /api/tw/* 适配层, 读它只会造成误连)。
 * 自签 https 可用 TWLOCAL_INSECURE=1 关闭证书校验。
 */
const DEFAULT_BASE_URL = 'http://127.0.0.1:8084';

/** 解析生效配置。 */
function resolveConfig(overrides = {}) {
  const insecure = process.env.TWLOCAL_INSECURE === '1';
  if (insecure) process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';
  return {
    baseUrl: overrides.baseUrl
      || process.env.TWLOCAL_BASE_URL
      || DEFAULT_BASE_URL,
    insecure,
  };
}

module.exports = { DEFAULT_BASE_URL, resolveConfig };
