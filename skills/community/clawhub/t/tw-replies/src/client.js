'use strict';
/**
 * src/client.js — 本地适配层客户端 (/api/tw/*)。
 *
 * 与正式包共享的 ApiClient 不同: 适配层端点不走 /api/v1 统一信封、不鉴权、
 * 不扣点数 (本地 8084 以管理账号免费提交), 返回顶层 {ok,...} 扁平 JSON。
 * 因此本文件是精简版 (fetch + 超时 + 错误归一), 不含 token/限流/信封逻辑。
 */
const DEFAULT_TIMEOUT_MS = 120000;

/** 本地适配层错误: kind ∈ network | timeout | bad_response */
class LocalError extends Error {
  constructor(kind, message, extra) {
    super(message);
    this.name = 'LocalError';
    this.kind = kind;
    Object.assign(this, extra || {});
  }
}

class LocalClient {
  /** @param {{baseUrl: string}} opts */
  constructor({ baseUrl }) {
    this.baseUrl = String(baseUrl || '').replace(/\/+$/, '');
  }

  /** POST {baseUrl}{path}, body 为 JSON, 返回原始 JSON 对象 (含 ok 字段)。 */
  async post(path, body, timeoutMs) {
    const t = timeoutMs || DEFAULT_TIMEOUT_MS;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), t);
    let res;
    let payload;
    try {
      res = await fetch(this.baseUrl + path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body || {}),
        signal: ctrl.signal,
      });
      payload = await res.json().catch(() => null);
    } catch (err) {
      if (err && err.name === 'AbortError') {
        throw new LocalError('timeout',
          `请求超时（${Math.round(t / 1000)}s）: ${this.baseUrl}${path}`);
      }
      throw new LocalError('network',
        `无法连接本地适配层 ${this.baseUrl}: ${err && err.message}`);
    } finally {
      clearTimeout(timer);
    }
    if (!payload || typeof payload !== 'object') {
      throw new LocalError('bad_response',
        `异常响应 HTTP ${res.status}（期望 JSON 对象）: ${this.baseUrl}${path}`);
    }
    return payload;
  }
}

module.exports = { LocalClient, LocalError, DEFAULT_TIMEOUT_MS };
