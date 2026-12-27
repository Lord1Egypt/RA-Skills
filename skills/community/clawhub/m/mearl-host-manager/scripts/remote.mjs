const MAX_REMOTE_BYTES = 2 * 1024 * 1024;
const DEFAULT_TIMEOUT_MS = 15000;

export function validateRemoteUrl(rawUrl) {
  const value = String(rawUrl ?? '').trim();
  if (!value) {
    const error = new Error('远程订阅分组需要提供有效的 http(s) URL。');
    error.code = 'HOSTS_INVALID_URL';
    throw error;
  }
  let parsed;
  try {
    parsed = new URL(value);
  } catch {
    const error = new Error(`无效的远程订阅 URL：${value}`);
    error.code = 'HOSTS_INVALID_URL';
    throw error;
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    const error = new Error(`远程订阅仅支持 http 或 https 协议，收到：${parsed.protocol}`);
    error.code = 'HOSTS_INVALID_URL';
    throw error;
  }
  return parsed.toString();
}

export async function fetchRemoteHosts(rawUrl, { timeoutMs = DEFAULT_TIMEOUT_MS, fetchImpl = globalThis.fetch } = {}) {
  const url = validateRemoteUrl(rawUrl);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetchImpl(url, {
      method: 'GET',
      signal: controller.signal,
      headers: { Accept: 'text/plain, */*;q=0.8' },
    });
    if (!response.ok) {
      const error = new Error(`拉取远程 hosts 失败（HTTP ${response.status}）：${url}`);
      error.code = 'HOSTS_REMOTE_FETCH_FAILED';
      throw error;
    }
    const text = await response.text();
    if (Buffer.byteLength(text, 'utf-8') > MAX_REMOTE_BYTES) {
      const error = new Error('远程 hosts 内容超过 2 MiB 限制，已拒绝写入。');
      error.code = 'HOSTS_REMOTE_TOO_LARGE';
      throw error;
    }
    return {
      url,
      content: text,
      syncedAt: new Date().toISOString(),
    };
  } catch (error) {
    if (error?.name === 'AbortError') {
      const timeoutError = new Error(`拉取远程 hosts 超时（>${timeoutMs}ms）：${url}`);
      timeoutError.code = 'HOSTS_REMOTE_TIMEOUT';
      throw timeoutError;
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
