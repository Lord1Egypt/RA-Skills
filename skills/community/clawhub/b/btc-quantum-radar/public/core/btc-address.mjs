import { bytesToHex, hash256 } from './crypto-primitives.mjs';

const BASE58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
const BECH32 = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l';
const OUTPUT_TEMPLATES = [
  ['p2pkh', null, /^76a914([\da-f]{40})88ac$/],
  ['p2sh', null, /^a914([\da-f]{40})87$/],
  ['p2wpkh', 0, /^0014([\da-f]{40})$/],
  ['p2wsh', 0, /^0020([\da-f]{64})$/],
  ['p2tr', 1, /^5120([\da-f]{64})$/],
];
const BECH32_GENERATORS = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3];

function decodeBase58Check(input) {
  let number = 0n;
  for (const char of input) {
    const value = BASE58.indexOf(char);
    if (value < 0) return null;
    number = number * 58n + BigInt(value);
  }
  const bytes = [];
  while (number > 0n) {
    bytes.push(Number(number & 255n));
    number >>= 8n;
  }
  for (const char of input) {
    if (char !== '1') break;
    bytes.push(0);
  }
  if (bytes.length < 5) return null;
  const decoded = Uint8Array.from(bytes.reverse());
  const payload = decoded.subarray(0, -4);
  const checksum = decoded.subarray(-4);
  const hash256Prefix = hash256(payload);
  return checksum.every((byte, i) => byte === hash256Prefix[i]) ? payload : null;
}

function polymod(values) {
  let checksum = 1;
  for (const value of values) {
    const top = checksum >>> 25;
    checksum = ((checksum & 0x1ffffff) << 5) ^ value;
    for (let i = 0; i < BECH32_GENERATORS.length; i++) {
      if ((top >>> i) & 1) checksum ^= BECH32_GENERATORS[i];
    }
  }
  return checksum;
}

function decodeWitness(input) {
  const address = input.toLowerCase();
  if (input !== address && input !== input.toUpperCase()) return null;
  if (address.length < 14 || address.length > 90) return null;
  const hrp = [98, 99];
  const data = Array.from(address.slice(3), char => BECH32.indexOf(char));
  if (data.some(value => value < 0)) return null;
  const version = data[0];
  if (version > 16) return null;
  const checksum = polymod([...hrp.map(char => char >>> 5), 0, ...hrp.map(char => char & 31), ...data]);
  if (checksum !== (version === 0 ? 1 : 0x2bc830a3)) return null;
  const program = [];
  let bits = 0;
  let accumulator = 0;
  for (const word of data.slice(1, -6)) {
    accumulator = ((accumulator << 5) | word) & 0xfff;
    bits += 5;
    if (bits >= 8) {
      bits -= 8;
      program.push((accumulator >>> bits) & 255);
    }
  }
  if (bits >= 5 || (accumulator & ((1 << bits) - 1)) !== 0) return null;
  const length = program.length;
  if (length < 2 || length > 40 || (version === 0 && length !== 20 && length !== 32)) return null;
  return { address, version, program };
}

export function isSerializedPubkey(hex) {
  return typeof hex === 'string' && (hex.length === 66 || hex.length === 130) && /^(?:0[23][\da-f]{64}|04[\da-f]{128})$/i.test(hex);
}

export function extractPubkeyFromP2PKScript(scriptHex) {
  if (typeof scriptHex !== 'string' || (scriptHex.length !== 70 && scriptHex.length !== 134)) return null;
  const match = /^(?:21(0[23][\da-f]{64})|41(04[\da-f]{128}))ac$/i.exec(scriptHex);
  return match ? (match[1] ?? match[2]).toLowerCase() : null;
}

export function classifyOutputScript(scriptHex) {
  const script = scriptHex.toLowerCase();
  for (const [scriptType, witnessVersion, pattern] of OUTPUT_TEMPLATES) {
    const match = pattern.exec(script);
    if (match) return { scriptType, scriptPubKeyHex: script, witnessVersion, hashHex: match[1] };
  }
  const pubkey = extractPubkeyFromP2PKScript(script);
  const scriptType = pubkey ? 'p2pk' : script.startsWith('6a') ? 'op_return' : 'unknown';
  return { scriptType, scriptPubKeyHex: script, witnessVersion: null, hashHex: null };
}

function reject(errorCode, message) {
  return { ok: false, errorCode, message };
}

export function parseTargetInput(rawInput) {
  const input = typeof rawInput === 'string' ? rawInput.trim() : '';
  if (/^(?:[xyztuv]pub|[xyztuv]prv)/i.test(input)) {
    return reject('REJECTED_XPUB', '请勿输入扩展公钥或扩展私钥。请输入公开主网地址或交易输出。');
  }
  if (input && [12, 15, 18, 21, 24].includes(input.split(/\s+/u).length)) {
    return reject('REJECTED_SEED_PHRASE', '请勿输入助记词。请输入公开主网地址或交易输出。');
  }
  if (/^(?:0x)?[\da-f]{64}$/i.test(input)) {
    return reject('REJECTED_PRIVATE_KEY', '请勿输入私钥。查询交易输出时请使用 txid:vout。');
  }
  const outpoint = /^([\da-f]{64}):(\d+)$/i.exec(input);
  if (outpoint && Number(outpoint[2]) <= 0xffffffff) {
    return { ok: true, kind: 'outpoint', input, txid: outpoint[1].toLowerCase(), vout: Number(outpoint[2]) };
  }

  if (/^(?:tb1|bcrt1)/i.test(input) || /^[mn2][1-9A-HJ-NP-Za-km-z]{25,34}$/.test(input)) {
    return reject('UNSUPPORTED_NETWORK', '当前仅支持比特币主网。');
  }
  if (/^(?:bc1)/i.test(input)) {
    const decoded = decodeWitness(input);
    if (decoded) {
      const { address, version, program } = decoded;
      const opcode = version === 0 ? '00' : (0x50 + version).toString(16);
      const script = classifyOutputScript(opcode + program.length.toString(16).padStart(2, '0') + bytesToHex(program));
      if (script.scriptType !== 'unknown') return { ok: true, kind: 'address', input, address, ...script };
      return reject('UNSUPPORTED_SCRIPT_TYPE', '当前不支持该隔离见证版本或脚本长度。');
    }
  } else if (input.length >= 26 && input.length <= 52) {
    const payload = decodeBase58Check(input);
    if (payload) {
      const [version] = payload;
      if ((version === 0x80 || version === 0xef) &&
          (payload.length === 33 || (payload.length === 34 && payload[33] === 1))) {
        return reject('REJECTED_PRIVATE_KEY', '请勿输入 WIF 私钥。请输入公开主网地址或交易输出。');
      }
      if (payload.length === 21 && (version === 0 || version === 5)) {
        const hash = bytesToHex(payload.subarray(1));
        const script = classifyOutputScript(version === 0 ? `76a914${hash}88ac` : `a914${hash}87`);
        return { ok: true, kind: 'address', input, address: input, ...script };
      }
    }
  }
  return reject('INVALID_INPUT', '请输入有效的比特币主网地址或 txid:vout。');
}
