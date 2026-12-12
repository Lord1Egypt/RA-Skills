import { classifyOutputScript, extractPubkeyFromP2PKScript, isSerializedPubkey, parseTargetInput } from './btc-address.mjs';
import { bytesToHex, hash160, hexToBytes, sha256 } from './crypto-primitives.mjs';
import { createEsploraClient } from './esplora.mjs';

const LABELS = {
  exposed: '公钥已暴露',
  caution: '脚本已揭露公钥',
  unexposed: '未观察到暴露',
  insufficient_evidence: '证据不足',
};
const HYGIENE_GUIDE = [
  '新收款可使用全新、尚未花费的 P2WPKH 地址，减少公钥在链上的长期暴露。',
  '避免重复使用收款地址。一次花费揭露的公钥也会影响使用同一公钥的其他输出。',
  '等待 BIP-360 等提案以及后量子签名方案落地，并留意钱包与主网的实际支持情况。',
];

function scriptPushes(script) {
  if (typeof script !== 'string' || script.length % 2 || /[^\da-f]/i.test(script)) return null;
  const bytes = hexToBytes(script);
  const view = new DataView(bytes.buffer);
  const operations = [];
  for (let offset = 0; offset < bytes.length;) {
    const opcode = bytes[offset++];
    let data = null;
    if (opcode <= 0x4e) {
      let size = opcode;
      if (opcode >= 0x4c) {
        const width = 1 << (opcode - 0x4c);
        if (offset + width > bytes.length) return null;
        size = width === 1 ? view.getUint8(offset)
          : width === 2 ? view.getUint16(offset, true) : view.getUint32(offset, true);
        offset += width;
      }
      if (size > bytes.length - offset) return null;
      data = bytesToHex(bytes.subarray(offset, offset + size));
      offset += size;
    }
    operations.push({ opcode, data });
  }
  return operations;
}

function matchesDigest(hex, digest, expected) {
  return typeof hex === 'string' && hex.length > 0 && hex.length % 2 === 0 && !/[^\da-f]/i.test(hex)
    && bytesToHex(digest(hexToBytes(hex))) === expected;
}

function matchingKey(pubkey, hashHex) {
  if (isSerializedPubkey(pubkey) && matchesDigest(pubkey, hash160, hashHex)) return pubkey.toLowerCase();
  return null;
}

function revealedKeys(script, input) {
  const witness = Array.isArray(input.witness) ? input.witness : [];
  const scriptSig = scriptPushes(input.scriptsig);
  switch (script.scriptType) {
    case 'p2pkh': {
      const pubkey = scriptSig?.map(op => matchingKey(op.data, script.hashHex)).find(Boolean);
      return pubkey ? { pubkeys: [pubkey], complex: false } : null;
    }
    case 'p2wpkh': {
      const pubkey = matchingKey(witness[1], script.hashHex);
      return pubkey ? { pubkeys: [pubkey], complex: false } : null;
    }
    case 'p2sh': {
      const redeemScript = scriptSig?.at(-1)?.data;
      if (!matchesDigest(redeemScript, hash160, script.hashHex)) return null;
      const nested = classifyOutputScript(redeemScript);
      if (nested.scriptType === 'p2wpkh' || nested.scriptType === 'p2wsh') return revealedKeys(nested, input);
      return scriptKeys(redeemScript);
    }
    case 'p2wsh': {
      const witnessScript = witness.at(-1);
      return matchesDigest(witnessScript, sha256, script.hashHex) ? scriptKeys(witnessScript) : null;
    }
    default: return null;
  }
}

function scriptKeys(script) {
  const single = extractPubkeyFromP2PKScript(script);
  if (single) return { pubkeys: [single], complex: false };
  const pubkeys = scriptPushes(script)?.map(op => op.data).filter(isSerializedPubkey).map(key => key.toLowerCase());
  return pubkeys?.length ? { pubkeys: [...new Set(pubkeys)], complex: true } : null;
}

function amountOrNull(value) {
  return Number.isSafeInteger(value) && value >= 0 ? value : null;
}

function difference(stats, fundedField, spentField) {
  const funded = amountOrNull(stats?.[fundedField]);
  const spent = amountOrNull(stats?.[spentField]);
  return funded === null || spent === null ? null : funded - spent;
}

function sumIfKnown(first, second) {
  return first === null || second === null ? null : first + second;
}

function balanceForAddress(details, utxos) {
  const chain = details?.chain_stats;
  const mempool = details?.mempool_stats;
  const confirmedSats = difference(chain, 'funded_txo_sum', 'spent_txo_sum');
  const mempoolDeltaSats = difference(mempool, 'funded_txo_sum', 'spent_txo_sum');
  const totalSats = sumIfKnown(confirmedSats, mempoolDeltaSats);
  const receiveCount = sumIfKnown(amountOrNull(chain?.funded_txo_count), amountOrNull(mempool?.funded_txo_count));
  const spentCount = amountOrNull(chain?.spent_txo_count);
  const mempoolSpent = amountOrNull(mempool?.spent_txo_count);
  return {
    confirmedSats, mempoolDeltaSats, totalSats,
    utxoCount: Array.isArray(utxos) ? utxos.length : null,
    isEmpty: totalSats === null ? null : totalSats === 0,
    receiveCount, spentCount, mempoolSpent,
    addressReusedReceive: receiveCount === null ? null : receiveCount > 1,
  };
}

function evidenceFor(tx, vin, match) {
  return {
    txid: tx.txid, vin, confirmed: tx.status.confirmed, blockHeight: tx.status.block_height ?? null,
    pubkeys: match.pubkeys, complex: match.complex,
    note: match.complex ? '脚本承诺校验通过，脚本内含明文公钥' : '公钥或单签脚本与目标承诺匹配',
  };
}

function addEvidence(evidence, coverage, tx, matchVin, script) {
  if (typeof tx?.status?.confirmed !== 'boolean' || typeof tx.txid !== 'string' || !Array.isArray(tx.vin)) return;
  for (const [index, vin] of tx.vin.entries()) {
    if (!matchVin(vin, index)) continue;
    const match = revealedKeys(script, vin);
    if (match) evidence.push(evidenceFor(tx, index, match));
  }
  if (evidence.some(item => !item.confirmed)) {
    addCaveat(coverage, '未确认交易已广播公钥。即使交易被 RBF 替换，已广播的公钥也无法收回。');
  }
}

function addCaveat(coverage, message) {
  if (!coverage.caveats.includes(message)) coverage.caveats.push(message);
}

function verdictForEvidence(evidence) {
  const certain = evidence.filter(item => !item.complex);
  if (certain.some(item => item.confirmed)) return ['exposed', 'spend_revealed', '确认花费已揭露与目标脚本匹配的公钥'];
  if (certain.length) return ['exposed', 'mempool_spend_revealed', '未确认花费已广播与目标脚本匹配的公钥'];
  if (evidence.length) return ['caution', 'script_revealed', '花费已揭露脚本及其中的公钥，支出条件仍需结合完整脚本判断'];
  return ['insufficient_evidence', 'insufficient_evidence', '现有数据无法确认该脚本是否已揭露公钥'];
}

function structuralEvidence(script) {
  if (script.scriptType === 'p2tr') {
    return {
      outcome: ['exposed', 'structural_p2tr', 'Taproot 输出直接公开 32 字节的 x-only 公钥'],
      pubkeys: [script.hashHex],
    };
  }
  if (script.scriptType === 'p2pk') {
    return {
      outcome: ['exposed', 'structural_p2pk', 'P2PK 输出脚本直接公开完整公钥'],
      pubkeys: [extractPubkeyFromP2PKScript(script.scriptPubKeyHex)],
    };
  }
  return null;
}

async function inspectAddress(parsed, request, coverage, maxTxPages, evidence) {
  const [details, utxos] = await Promise.all([
    request('getAddress', parsed.address), request('getAddressUtxos', parsed.address),
  ]);
  const { mempoolSpent, ...balance } = balanceForAddress(details, utxos);
  const structural = structuralEvidence(parsed);
  if (structural) return { target: parsed, balance, ...structural };
  if (balance.spentCount === 0 && mempoolSpent === 0 && !coverage.truncated && Array.isArray(utxos)) {
    return { target: parsed, balance, outcome: [
      'unexposed', 'none_observed', '该脚本的已检查历史中未发现公钥暴露',
    ] };
  }

  if (balance.spentCount !== 0 || mempoolSpent !== 0) {
    const seen = new Set();
    let cursor;
    for (let page = 0; page < maxTxPages; page++) {
      const transactions = await request('getAddressTxs', parsed.address, cursor);
      if (!Array.isArray(transactions)) break;
      coverage.pagesScanned++;
      for (const tx of transactions) {
        if (typeof tx?.txid !== 'string' || seen.has(tx.txid)) continue;
        seen.add(tx.txid);
        coverage.txsScanned++;
        addEvidence(evidence, coverage, tx, vin => {
          const prevScript = vin?.prevout?.scriptpubkey;
          return typeof prevScript === 'string' && prevScript.toLowerCase() === parsed.scriptPubKeyHex;
        }, parsed);
      }
      if (evidence.some(item => item.confirmed && !item.complex)) break;
      if (evidence.length && balance.spentCount === 0) break;
      const confirmed = transactions.filter(tx => tx?.status?.confirmed === true);
      const next = confirmed.at(-1)?.txid;
      if (confirmed.length < 25 || !next || next === cursor) break;
      cursor = next;
      if (page + 1 === maxTxPages) coverage.truncated = true;
    }
  }
  if (!evidence.length) {
    coverage.truncated = true;
    addCaveat(coverage, '已检查的数据未提供可验证的花费证据，历史可能不完整。');
  }
  return { target: parsed, balance, outcome: verdictForEvidence(evidence) };
}

function balanceForOutpoint(output, fundingConfirmed, outspend) {
  const value = amountOrNull(output.value);
  const spent = typeof outspend?.spent === 'boolean' ? outspend.spent : null;
  const spendConfirmed = typeof outspend?.status?.confirmed === 'boolean' ? outspend.status.confirmed : null;
  const totalSats = spent === null ? null : spent ? 0 : value;
  let confirmedSats = null;
  if (value !== null && typeof fundingConfirmed === 'boolean' && spent !== null && (!spent || spendConfirmed !== null)) {
    confirmedSats = fundingConfirmed && spendConfirmed !== true ? value : 0;
  }
  return {
    confirmedSats, mempoolDeltaSats: totalSats === null || confirmedSats === null ? null : totalSats - confirmedSats,
    totalSats, utxoCount: spent === null ? null : Number(!spent), isEmpty: totalSats === null ? null : totalSats === 0,
    receiveCount: 1, spentCount: spent === null ? null : spent && spendConfirmed === null ? null : Number(spent && spendConfirmed),
    addressReusedReceive: null,
  };
}

async function inspectOutpoint(parsed, request, coverage, evidence) {
  const [tx, outspends] = await Promise.all([
    request('getTx', parsed.txid), request('getTxOutspends', parsed.txid),
  ]);
  let output = tx?.vout?.[parsed.vout];
  if (tx?.txid && tx.txid.toLowerCase() !== parsed.txid) output = null;
  if (tx && !output) return { errorCode: 'OUTPOINT_NOT_FOUND', message: '交易中没有指定的输出。' };
  const outspend = outspends?.[parsed.vout];
  if (!output) {
    return { target: parsed, balance: balanceForOutpoint({}, null, null), outcome: verdictForEvidence(evidence) };
  }
  const script = classifyOutputScript(typeof output.scriptpubkey === 'string' ? output.scriptpubkey : '');
  const target = {
    ...parsed, ...script, address: output.scriptpubkey_address ?? null, valueSats: amountOrNull(output.value),
    spent: typeof outspend?.spent === 'boolean' ? outspend.spent : null, spendingTxid: outspend?.txid ?? null,
  };
  const balance = balanceForOutpoint(output, tx.status?.confirmed, outspend);
  const structural = structuralEvidence(script);
  if (structural) return { target, balance, ...structural };

  if (outspend?.spent && /^[\da-f]{64}$/i.test(outspend.txid ?? '')) {
    const spending = await request('getTx', outspend.txid);
    if (spending?.txid === outspend.txid) {
      coverage.txsScanned++;
      addEvidence(evidence, coverage, spending, (vin, index) => vin?.txid === parsed.txid
        && vin.vout === parsed.vout && (outspend.vin == null || outspend.vin === index), script);
    }
  }
  if (!evidence.length) {
    addCaveat(coverage, '此查询仅检查指定输出及其花费，无法确认同一脚本在其他输出中的历史。');
  }
  return { target, balance, outcome: verdictForEvidence(evidence) };
}

export async function inspectBitcoinTarget(rawInput, {
  source = 'mempool', fallback = true, maxTxPages = 6, client,
} = {}) {
  const parsed = parseTargetInput(rawInput);
  if (!parsed.ok) return parsed;
  const esplora = client ?? createEsploraClient({ source, fallback });
  const coverage = { sourceUsed: source, pagesScanned: 0, txsScanned: 0, truncated: false, rateLimited: false, caveats: [] };
  const evidence = [];
  async function request(method, ...args) {
    try {
      return await esplora[method](...args);
    } catch (error) {
      coverage.truncated = true;
      if (error?.code === 'RATE_LIMITED' || error?.status === 429 || error?.rateLimited) {
        coverage.rateLimited = true;
        addCaveat(coverage, '数据源限流，部分查询结果未知。');
      } else {
        addCaveat(coverage, '部分上游数据暂时无法获取。');
      }
      return null;
    }
  }
  const result = parsed.kind === 'outpoint'
    ? await inspectOutpoint(parsed, request, coverage, evidence)
    : await inspectAddress(parsed, request, coverage, maxTxPages, evidence);
  if (result.errorCode) return { ok: false, errorCode: result.errorCode, message: result.message };
  coverage.sourceUsed = esplora.sourceUsed ?? source;
  coverage.rateLimited ||= Boolean(esplora.rateLimited);

  const { target, balance, outcome: [verdict, exposureType, headline] } = result;
  const exposedPubkeys = [...new Set(result.pubkeys ?? evidence.flatMap(item => item.pubkeys))];
  const exposure = {
    pubkeyExposed: exposedPubkeys.length > 0 ? true : verdict === 'unexposed' ? false : null,
    exposureType,
    exposedPubkeys,
    evidenceTxs: evidence.map(({ complex, ...item }) => item),
    unconfirmedSpendLeak: evidence.some(item => !item.confirmed),
    bip360Impact: target.scriptType === 'p2tr'
      ? 'BIP-360 提议移除新输出的 Taproot 密钥路径，现有 P2TR 输出公钥仍然可见。'
      : 'BIP-360 是输出结构提案，已公开的公钥仍可见，后量子签名需要独立支持。',
  };
  return { ok: true, verdict, verdictLabel: LABELS[verdict], headline, target, balance, exposure, coverage, hygieneGuide: [...HYGIENE_GUIDE] };
}
