export const ESPLORA_SOURCES = Object.freeze({
  mempool: 'https://mempool.space/api',
  blockstream: 'https://blockstream.info/api',
});

function upstreamError(code, message, status = null, cause) {
  return Object.assign(new Error(message, { cause }), { code, status });
}

export function createEsploraClient({
  source = 'mempool', fallback = true, timeoutMs = 12_000, fetchImpl = globalThis.fetch,
} = {}) {
  if (!Object.hasOwn(ESPLORA_SOURCES, source)) throw new RangeError('未知的 Esplora 数据源。');
  const alternate = source === 'mempool' ? 'blockstream' : 'mempool';
  let sourceUsed = null;
  let rateLimited = false;

  async function requestFrom(provider, path, decode) {
    const controller = new AbortController();
    const timeoutError = upstreamError('TIMEOUT', 'Esplora 请求超时。');
    let timer;
    try {
      const timeout = new Promise((_, reject) => {
        timer = setTimeout(() => {
          reject(timeoutError);
          controller.abort();
        }, timeoutMs);
      });
      const request = async () => {
        const response = await fetchImpl(ESPLORA_SOURCES[provider] + path, { signal: controller.signal });
        if (!response.ok) {
          if (response.status === 429) rateLimited = true;
          throw upstreamError(response.status === 429 ? 'RATE_LIMITED' : 'UPSTREAM_ERROR',
            `Esplora 返回 HTTP ${response.status}。`, response.status);
        }
        try {
          return await decode(response);
        } catch (cause) {
          throw upstreamError('UPSTREAM_ERROR', 'Esplora 响应格式异常。', response.status, cause);
        }
      };
      const result = await Promise.race([request(), timeout]);
      sourceUsed = provider;
      return result;
    } catch (error) {
      if (error?.name === 'TimeoutError' || ['ETIMEDOUT', 'UND_ERR_CONNECT_TIMEOUT'].includes(error?.cause?.code ?? error?.code)) {
        throw timeoutError;
      }
      if (error?.code && Object.hasOwn(error, 'status')) throw error;
      throw upstreamError('UPSTREAM_ERROR', '无法连接 Esplora 数据源。', null, error);
    } finally {
      clearTimeout(timer);
    }
  }

  async function request(path, decode = response => response.json()) {
    try {
      return await requestFrom(source, path, decode);
    } catch (error) {
      if (!fallback || !['RATE_LIMITED', 'TIMEOUT'].includes(error.code)) throw error;
      try {
        return await requestFrom(alternate, path, decode);
      } catch (alternateError) {
        if (error.code === 'RATE_LIMITED') alternateError.rateLimited = true;
        throw alternateError;
      }
    }
  }

  const encode = encodeURIComponent;
  return {
    get sourceUsed() { return sourceUsed; },
    get rateLimited() { return rateLimited; },
    getAddress: address => request(`/address/${encode(address)}`),
    getAddressUtxos: address => request(`/address/${encode(address)}/utxo`),
    getAddressTxs: (address, lastSeenTxid) => request(
      `/address/${encode(address)}/txs${lastSeenTxid ? `/chain/${encode(lastSeenTxid)}` : ''}`,
    ),
    getTx: txid => request(`/tx/${encode(txid)}`),
    getTxOutspends: txid => request(`/tx/${encode(txid)}/outspends`),
    getTipHeight: () => request('/blocks/tip/height', async response => {
      const text = (await response.text()).trim();
      const height = Number(text);
      if (!/^\d+$/.test(text) || !Number.isSafeInteger(height)) throw new TypeError('Invalid tip height');
      return height;
    }),
    getBlockHashByHeight: height => request(`/block-height/${encode(height)}`, async response => {
      const hash = (await response.text()).trim().toLowerCase();
      if (!/^[a-f0-9]{64}$/.test(hash)) throw new TypeError('Invalid block hash');
      return hash;
    }),
    getBlockRaw: hash => request(`/block/${encode(hash)}/raw`, async response => new Uint8Array(await response.arrayBuffer())),
  };
}
