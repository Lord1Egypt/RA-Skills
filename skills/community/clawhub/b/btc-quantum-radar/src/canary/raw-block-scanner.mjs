import { classifyOutputScript } from '../../public/core/btc-address.mjs';
import { bytesToHex, concatBytes, hash256 } from '../../public/core/crypto-primitives.mjs';

const MAX_MONEY = 21_000_000n * 100_000_000n;
const REORG_CHECKPOINTS = 144;

function reverseHex(bytes) {
  return bytesToHex(Uint8Array.from(bytes).reverse());
}

function reader(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let offset = 0;
  function take(size) {
    if (size > bytes.length - offset) throw new RangeError(`区块在字节 ${offset} 处截断。`);
    const start = offset;
    offset += size;
    return start;
  }
  function compactSize() {
    const first = view.getUint8(take(1));
    if (first < 0xfd) return first;
    const size = 2 ** (first - 0xfc);
    const position = take(size);
    const value = size === 2 ? BigInt(view.getUint16(position, true))
      : size === 4 ? BigInt(view.getUint32(position, true)) : view.getBigUint64(position, true);
    const minimum = size === 2 ? 0xfdn : size === 4 ? 0x10000n : 0x100000000n;
    if (value < minimum || value > BigInt(Number.MAX_SAFE_INTEGER)) throw new RangeError('无效的 CompactSize。');
    return Number(value);
  }
  return {
    get offset() { return offset; },
    get remaining() { return bytes.length - offset; },
    peek: () => view.getUint8(offset),
    byte: () => view.getUint8(take(1)),
    uint32: () => view.getUint32(take(4), true),
    uint64: () => view.getBigUint64(take(8), true),
    bytes: size => {
      const start = take(size);
      return bytes.subarray(start, offset);
    },
    compactSize,
    items(minimumSize) {
      const count = compactSize();
      if (count > Math.floor((bytes.length - offset) / minimumSize)) throw new RangeError('区块元素数量超过剩余数据。');
      return count;
    },
  };
}

function parseTransaction(bytes, input) {
  const start = input.offset;
  const version = input.uint32() | 0;
  const versionEnd = input.offset;
  const segwit = input.peek() === 0;
  if (segwit) {
    input.byte();
    if (input.byte() !== 1) throw new RangeError('无效的 SegWit 交易标记。');
  }
  const vectorsStart = input.offset;
  const vin = [];
  const inputCount = input.items(41);
  if (!inputCount) throw new RangeError('交易缺少输入。');
  for (let i = 0; i < inputCount; i++) {
    const txid = reverseHex(input.bytes(32));
    const vout = input.uint32();
    const scriptSigHex = bytesToHex(input.bytes(input.compactSize()));
    const sequence = input.uint32();
    vin.push({ txid, vout, scriptSigHex, sequence, witness: [] });
  }
  const vout = [];
  const outputCount = input.items(9);
  if (!outputCount) throw new RangeError('交易缺少输出。');
  for (let i = 0; i < outputCount; i++) {
    const amount = input.uint64();
    if (amount > MAX_MONEY) throw new RangeError('交易输出金额超出有效范围。');
    const scriptPubKeyHex = bytesToHex(input.bytes(input.compactSize()));
    vout.push({ valueSats: Number(amount), scriptPubKeyHex, scriptType: classifyOutputScript(scriptPubKeyHex).scriptType });
  }
  const vectorsEnd = input.offset;
  if (segwit) {
    for (const vinEntry of vin) {
      const count = input.items(1);
      for (let i = 0; i < count; i++) vinEntry.witness.push(bytesToHex(input.bytes(input.compactSize())));
    }
    if (vin.every(vinEntry => vinEntry.witness.length === 0)) throw new RangeError('SegWit 交易缺少见证栈。');
  }
  const locktimeStart = input.offset;
  const locktime = input.uint32();
  // The legacy serialization keeps the original counts and scripts, but omits marker, flag and witness.
  const txidBytes = segwit ? concatBytes(
    bytes.subarray(start, versionEnd), bytes.subarray(vectorsStart, vectorsEnd), bytes.subarray(locktimeStart, input.offset),
  ) : bytes.subarray(start, input.offset);
  return { txid: reverseHex(hash256(txidBytes)), version, segwit, vin, vout, locktime };
}

export function parseRawBlock(rawBlockBytes, height) {
  if (!(rawBlockBytes instanceof Uint8Array)) throw new TypeError('区块必须以 Uint8Array 提供。');
  const input = reader(rawBlockBytes);
  const header = input.bytes(80);
  const blockHash = reverseHex(hash256(header));
  const prevBlockHash = reverseHex(header.subarray(4, 36));
  const transactionCount = input.items(60);
  if (transactionCount === 0) throw new RangeError('区块缺少交易。');
  const transactions = [];
  for (let i = 0; i < transactionCount; i++) transactions.push(parseTransaction(rawBlockBytes, input));
  if (input.remaining !== 0) throw new RangeError('区块包含多余数据。');
  return { height, blockHash, prevBlockHash, transactions };
}

function addMatch(index, key, entry) {
  let entries = index.get(key);
  if (!entries) index.set(key, entries = new Set());
  entries.add(entry);
}

function watchIndexes(watchlist, priorEvents) {
  const outpoints = new Set();
  const byOutpoint = new Map();
  const byScript = new Map();
  const byId = new Map();
  for (const entry of watchlist.entries) {
    byId.set(entry.id, entry);
    for (const raw of entry.outpoints ?? []) {
      const outpoint = raw.toLowerCase();
      outpoints.add(outpoint);
      addMatch(byOutpoint, outpoint, entry);
    }
    if (entry.scriptPubKeyHex) addMatch(byScript, entry.scriptPubKeyHex.toLowerCase(), entry);
  }
  for (const event of priorEvents) {
    const entry = byId.get(event.entryId);
    if (entry && event.eventType === 'funding' && event.outpoint) {
      outpoints.add(event.outpoint);
      addMatch(byOutpoint, event.outpoint, entry);
    }
  }
  return { outpoints, byOutpoint, byScript };
}

function outputTypes(outputs) {
  const counts = {};
  for (const { scriptType } of outputs) counts[scriptType] = (counts[scriptType] ?? 0) + 1;
  return counts;
}

function eventFor(block, tx, entry, outpoint, eventType, distribution, matchedInputs) {
  const isFunding = eventType === 'funding';
  const isPuzzle = entry.group === 'bitcoin_puzzle';
  const possibleExplanations = [];
  let anomalyLevel = 'info';
  if (isFunding) {
    possibleExplanations.push('监控脚本收到新输出，可能是追加赏金或第三方转入。');
  } else {
    if (matchedInputs > 1) {
      anomalyLevel = matchedInputs >= 5 && !isPuzzle ? 'high' : 'elevated';
      possibleExplanations.push('同一交易批量花费多个监控输出，待人工复核。');
    }
    if (isPuzzle) {
      possibleExplanations.push('谜题赏金输出已花费。密钥空间受限，这一事实无法证明完整 secp256k1 遭到量子攻破。');
    } else {
      anomalyLevel = anomalyLevel === 'info' ? 'elevated' : anomalyLevel;
      possibleExplanations.push('可能由原持有人或获得合法密钥的一方花费。交易本身无法确认密钥来源。');
    }
    const spendable = Object.entries(distribution).filter(([type]) => type !== 'op_return');
    if (spendable.length && spendable.every(([type]) => type === 'p2wpkh' || type === 'p2wsh')) {
      possibleExplanations.push('输出全部转入 P2WPKH/P2WSH，与钱包迁移的结构一致。');
    }
  }
  const entryLabel = entry.label ?? entry.id;
  const distributionText = Object.entries(distribution).map(([type, count]) => `${type.toUpperCase()} × ${count}`).join('、');
  return {
    id: `${eventType}:${entry.id}:${outpoint}:${tx.txid}`,
    eventType, blockHeight: block.height, blockHash: block.blockHash, txid: tx.txid,
    entryId: entry.id, entryLabel, outpoint,
    inputCount: tx.vin.length, outputCount: tx.vout.length, outputScriptTypes: distribution,
    onchainFact: `${entryLabel}${isFunding ? '收到输出' : '的输出被花费'} ${outpoint}。交易 ${tx.txid} 有 ${tx.vin.length} 个输入和 ${tx.vout.length} 个输出（${distributionText}）。`,
    anomalyLevel,
    possibleExplanations,
  };
}

export function scanBlockAgainstWatchlist(rawBlockBytes, height, watchlist, priorEvents = []) {
  const parsedBlock = parseRawBlock(rawBlockBytes, height);
  const { outpoints, byOutpoint, byScript } = watchIndexes(watchlist, priorEvents);
  const matchedEvents = [];
  for (const tx of parsedBlock.transactions) {
    const spends = tx.vin.map(vin => `${vin.txid}:${vin.vout}`).filter(outpoint => outpoints.has(outpoint));
    const funding = [];
    for (const [vout, output] of tx.vout.entries()) {
      const entries = byScript.get(output.scriptPubKeyHex);
      if (!entries) continue;
      const outpoint = `${tx.txid}:${vout}`;
      for (const entry of entries) {
        if (!byOutpoint.get(outpoint)?.has(entry)) funding.push({ outpoint, entry });
        addMatch(byOutpoint, outpoint, entry);
      }
      outpoints.add(outpoint);
    }
    if (spends.length === 0 && funding.length === 0) continue;
    const distribution = outputTypes(tx.vout);
    for (const outpoint of spends) {
      for (const entry of byOutpoint.get(outpoint)) {
        matchedEvents.push(eventFor(parsedBlock, tx, entry, outpoint, 'spend', distribution, spends.length));
      }
    }
    for (const { outpoint, entry } of funding) {
      matchedEvents.push(eventFor(parsedBlock, tx, entry, outpoint, 'funding', distribution, spends.length));
    }
  }
  return { parsedBlock, matchedEvents };
}

export function applyBlockWithReorgCheck(state, parsedBlock, matchedEvents) {
  const { height, blockHash, prevBlockHash } = parsedBlock;
  const cursor = state.cursor;
  if (!Number.isInteger(height) || height < 0) throw new RangeError('无效的区块高度。');
  if (cursor?.height === height && cursor.blockHash === blockHash) return state;
  if (cursor?.height != null && height > cursor.height + 1) throw new RangeError('区块高度不连续。');
  let checkpoints = state.checkpoints ?? [];
  if (cursor?.height != null && checkpoints.at(-1)?.blockHash !== cursor.blockHash) checkpoints = [...checkpoints, cursor];
  if (cursor?.height != null && height > cursor.height && prevBlockHash !== cursor.blockHash) {
    throw new RangeError('检测到链重组，须从共同祖先后的首块重新扫描。');
  }
  if (cursor?.height != null && height <= cursor.height) {
    const parent = checkpoints.find(block => block.height === height - 1)
      ?? (cursor.height === height ? { blockHash: cursor.prevBlockHash } : null);
    if (!parent || parent.blockHash !== prevBlockHash) {
      throw new RangeError('检测到链重组，须先确认共同祖先。');
    }
  }
  const nextCursor = { height, blockHash, prevBlockHash };
  return {
    ...state,
    cursor: nextCursor,
    checkpoints: [...checkpoints.filter(block => block.height < height), nextCursor].slice(-REORG_CHECKPOINTS),
    blocksScannedTotal: (state.blocksScannedTotal ?? 0) + 1,
    events: [...(state.events ?? []).filter(event => event.blockHeight < height), ...matchedEvents],
  };
}
