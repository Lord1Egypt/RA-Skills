#!/usr/bin/env node
// ClipVox: Dutch voice note -> text. Paid per call with x402 v2 (USDC on Base) from the buyer's OWN wallet.
// Usage: node transcribe.mjs <file-or-https-url> [--minutes N] [--json]
// stdout = transcript only; errors go to stderr with a non-zero exit code (nothing is charged on errors).
//
// What this file does, in order:
// 1. POST an EMPTY request to https://api.clipvox.dev/transcribe to get the price (no audio is sent yet).
//    The host is fixed in this file (SERVICE_URL); it cannot be changed by env vars. Redirects are refused.
// 2. The server answers 402 with its price in the PAYMENT-REQUIRED header.
// 3. The local guard keeps only: ClipVox's address, Base mainnet, USDC, and a TOTAL of at most
//    CLIPVOX_MAX_USD (default 0.05) for all signatures in this run together.
// 4. Sign one EIP-3009 TransferWithAuthorization for that exact amount, locally, with CLIPVOX_PRIVATE_KEY.
//    The key never leaves this process; only the signature is sent (PAYMENT-SIGNATURE header).
// 5. POST the audio with the signature -> transcript. Errors are not charged.
// Dependencies: only @noble/curves and @noble/hashes (audited, zero-dependency crypto). No telemetry.
import { readFile, stat } from 'node:fs/promises'
import { extname } from 'node:path'
import { pathToFileURL } from 'node:url'
import { secp256k1 } from '@noble/curves/secp256k1.js'
import { keccak_256 } from '@noble/hashes/sha3.js'

export const SERVICE_URL = 'https://api.clipvox.dev' // fixed: the only host this script contacts
export const CLIPVOX_PAY_TO = '0xBc8fa0d1eD71E9B422B5ff8a0949B145688b52c2'
export const BASE_MAINNET = 'eip155:8453'
export const USDC_BASE = '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
const MAX_BYTES = 10 * 1024 * 1024
const MAX_MINUTES = 10
const MIME = { '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.oga': 'audio/ogg', '.opus': 'audio/ogg', '.webm': 'audio/webm', '.flac': 'audio/flac', '.m4a': 'audio/mp4' }

// ---------- local payment guard ----------

// Keep only offers that pay ClipVox's own address, on Base mainnet, in USDC, never more than maxUsd.
export function clipvoxPolicy(maxUsd, payTo = CLIPVOX_PAY_TO, network = BASE_MAINNET) {
  const capMicro = BigInt(Math.round(maxUsd * 1e6))
  return (offers) =>
    offers.filter(
      (r) =>
        r?.scheme === 'exact' &&
        r.network === network &&
        String(r.payTo).toLowerCase() === payTo.toLowerCase() &&
        (network !== BASE_MAINNET || String(r.asset).toLowerCase() === USDC_BASE.toLowerCase()) &&
        /^\d+$/.test(String(r.amount)) &&
        BigInt(r.amount) <= capMicro &&
        r.extra?.name && r.extra?.version,
    )
}

export function priceUsd(minutes) {
  const m = Math.max(minutes ?? 2.5, 2.5)
  return 0.01 + Math.ceil((m - 2.5) * 4000) / 1e6
}

// ---------- EIP-712 / EIP-3009 signing (local only) ----------

const enc = new TextEncoder()
const hex = (b) => Array.from(b, (x) => x.toString(16).padStart(2, '0')).join('')
const unhex = (h) => Uint8Array.from(h.replace(/^0x/, '').match(/../g) ?? [], (x) => parseInt(x, 16))
const kHex = (data) => hex(keccak_256(typeof data === 'string' ? enc.encode(data) : data))
const word = (n) => BigInt(n).toString(16).padStart(64, '0')
const addrWord = (a) => a.toLowerCase().replace(/^0x/, '').padStart(64, '0')

export function checksumAddress(a) {
  const lower = a.toLowerCase().replace(/^0x/, '')
  const h = kHex(lower)
  return '0x' + [...lower].map((c, i) => (parseInt(h[i], 16) >= 8 ? c.toUpperCase() : c)).join('')
}

export function addressFromKey(privateKey) {
  const pub = secp256k1.getPublicKey(unhex(privateKey), false) // 65 bytes, 0x04 prefix
  return checksumAddress('0x' + kHex(pub.slice(1)).slice(24))
}

const DOMAIN_TYPE = 'EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)'
const TRANSFER_TYPE = 'TransferWithAuthorization(address from,address to,uint256 value,uint256 validAfter,uint256 validBefore,bytes32 nonce)'

// Digest of USDC's EIP-3009 TransferWithAuthorization (the same message any x402 "exact" EVM client signs).
export function transferDigest({ name, version, chainId, verifyingContract }, m) {
  const domain = kHex(unhex(kHex(DOMAIN_TYPE) + kHex(name) + kHex(version) + word(chainId) + addrWord(verifyingContract)))
  const struct = kHex(unhex(kHex(TRANSFER_TYPE) + addrWord(m.from) + addrWord(m.to) + word(m.value) + word(m.validAfter) + word(m.validBefore) + m.nonce.replace(/^0x/, '')))
  return keccak_256(unhex('1901' + domain + struct))
}

export function signDigest(digest, privateKey) {
  const sig = secp256k1.sign(digest, unhex(privateKey), { prehash: false, format: 'recovered' }) // [rec, r(32), s(32)]
  return '0x' + hex(sig.slice(1)) + (27 + sig[0]).toString(16)
}

// Build the x402 v2 payment payload for one accepted offer.
export function buildPayment(paymentRequired, offer, privateKey, { now = Math.floor(Date.now() / 1000), nonce } = {}) {
  const authorization = {
    from: addressFromKey(privateKey),
    to: checksumAddress(offer.payTo),
    value: String(offer.amount),
    validAfter: '0',
    validBefore: String(now + Number(offer.maxTimeoutSeconds ?? 300)),
    nonce: nonce ?? '0x' + hex(crypto.getRandomValues(new Uint8Array(32))),
  }
  const chainId = Number(offer.network.split(':')[1])
  const digest = transferDigest({ name: offer.extra.name, version: offer.extra.version, chainId, verifyingContract: checksumAddress(offer.asset) }, authorization)
  const payload = { x402Version: 2, payload: { authorization, signature: signDigest(digest, privateKey) } }
  if (paymentRequired.extensions) payload.extensions = paymentRequired.extensions
  if (paymentRequired.resource) payload.resource = paymentRequired.resource
  payload.accepted = offer
  return payload
}

// fetch() that pays a 402 once per request, within the guard. Never pays without a 402 from the server.
// Budget: all signatures made by one paid fetch together never exceed maxUsd (a retry cannot double the cap).
// The price is asked with an empty body first, so the audio is only sent together with the payment.
export function makePaidFetch(privateKey, maxUsd, baseFetch = fetch) {
  if (!/^(0x)?[0-9a-fA-F]{64}$/.test(privateKey ?? '')) throw new Error('CLIPVOX_PRIVATE_KEY must be a 32-byte hex private key. Nothing was charged.')
  const capMicro = BigInt(Math.round(maxUsd * 1e6))
  let signedMicro = 0n // total of all authorizations signed so far in this run
  return async (url, init) => {
    if (!String(url).startsWith(SERVICE_URL + '/')) throw new Error(`Refusing to contact ${url}: only ${SERVICE_URL}. Nothing was paid.`)
    const first = await baseFetch(url, { ...init, body: undefined, redirect: 'error' })
    if (first.status !== 402) return first
    const header = first.headers.get('PAYMENT-REQUIRED')
    if (!header) return first // e.g. a 402 'paid_too_little' answer after payment: no new offer
    let pr
    try { pr = JSON.parse(Buffer.from(header, 'base64').toString('utf8')) } catch { throw new Error('Invalid PAYMENT-REQUIRED header from server. Nothing was paid.') }
    if (pr?.x402Version !== 2) throw new Error('Unsupported x402 version from server. Nothing was paid.')
    const left = Number(capMicro - signedMicro) / 1e6
    const [offer] = clipvoxPolicy(left)(Array.isArray(pr.accepts) ? pr.accepts : [])
    if (!offer) throw new Error(`No payment requirements matched the policy (only ClipVox's address on Base, USDC, max $${maxUsd} in total per run; $${left} left)`)
    signedMicro += BigInt(offer.amount)
    const sig = Buffer.from(JSON.stringify(buildPayment(pr, offer, privateKey))).toString('base64')
    return baseFetch(url, { ...init, redirect: 'error', headers: { ...(init?.headers ?? {}), 'PAYMENT-SIGNATURE': sig } })
  }
}

// ---------- CLI ----------

export function parseArgs(argv) {
  const out = { input: null, minutes: undefined, json: false }
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    if (a === '--json') out.json = true
    else if (a === '--minutes') out.minutes = Number(argv[++i])
    else if (a.startsWith('--minutes=')) out.minutes = Number(a.slice(10))
    else if (!out.input) out.input = a
    else throw new Error(`Unexpected argument: ${a}`)
  }
  if (!out.input) throw new Error('Usage: transcribe.mjs <file-or-https-url> [--minutes N] [--json]')
  if (out.minutes !== undefined && !(out.minutes > 0 && out.minutes <= MAX_MINUTES)) throw new Error(`--minutes must be between 0 and ${MAX_MINUTES}`)
  return out
}

async function buildBody(input) {
  if (/^https:\/\//i.test(input))
    return { headers: { 'content-type': 'application/json' }, body: JSON.stringify({ audio_url: input }) }
  if (/^[a-z]+:\/\//i.test(input)) throw new Error('Only https:// URLs or local files are accepted.')
  let s
  try { s = await stat(input) } catch { throw new Error(`File not found: ${input}`) }
  if (!s.isFile() || s.size === 0) throw new Error(`Not a non-empty file: ${input}`)
  if (s.size > MAX_BYTES) throw new Error(`File is larger than 10 MB: ${input}`)
  return { headers: { 'content-type': MIME[extname(input).toLowerCase()] ?? 'application/octet-stream' }, body: await readFile(input) }
}

// Returns { text, json } or throws Error with a user-readable message.
export async function transcribe(input, { minutes, env = process.env, paidFetch } = {}) {
  if (!env.CLIPVOX_PRIVATE_KEY && !paidFetch)
    throw new Error('CLIPVOX_PRIVATE_KEY is not set (your own Base wallet with a little USDC). Nothing was charged.')
  const maxUsd = Number(env.CLIPVOX_MAX_USD ?? '0.05')
  if (!(maxUsd > 0)) throw new Error('CLIPVOX_MAX_USD must be a positive number. Nothing was charged.')
  const base = SERVICE_URL
  const pf = paidFetch ?? makePaidFetch(env.CLIPVOX_PRIVATE_KEY, maxUsd)
  const req = await buildBody(input)

  const call = async (m) => {
    const q = new URLSearchParams({ lang: 'nl' })
    if (m) q.set('minutes', String(m))
    try {
      return await pf(`${base}/transcribe?${q}`, { method: 'POST', ...req })
    } catch (e) {
      const msg = String(e?.message ?? e)
      if (/no.*(payment|requirement)|policy|filter/i.test(msg))
        throw new Error(`Payment refused by the local guard (only ClipVox's address on Base, max $${maxUsd} per call). Nothing was paid. ${msg}`)
      throw new Error(`Request failed, nothing charged: ${msg}`)
    }
  }

  let r = await call(minutes)
  let body = await r.text()
  if (r.status === 402) {
    // Clip longer than paid for: the server did not settle the first payment (errors are never settled).
    // Retry once with the right minutes, but only if BOTH authorizations together stay under the cap.
    let code, msg
    try { ({ code, message: msg } = JSON.parse(body).error ?? {}) } catch {}
    const need = code === 'paid_too_little' ? Number(/minutes=(\d+(?:\.\d+)?)/.exec(msg ?? '')?.[1]) : NaN
    if (need > 0 && need <= MAX_MINUTES && (!minutes || need > minutes)) {
      if (priceUsd(minutes) + priceUsd(need) > maxUsd + 1e-9)
        throw new Error(`Clip needs ${need} min = $${priceUsd(need).toFixed(3)}; with the first authorization that is above CLIPVOX_MAX_USD ($${maxUsd}) in total. Not charged. Run again with --minutes ${need}.`)
      r = await call(need)
      body = await r.text()
    }
  }
  if (!r.ok) throw new Error(`ClipVox error HTTP ${r.status} (not charged): ${body.slice(0, 500)}`)
  let json
  try { json = JSON.parse(body) } catch { return { text: body.trim(), json: null } }
  return { text: (json.text ?? '').trim(), json }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const a = parseArgs(process.argv.slice(2))
    const { text, json } = await transcribe(a.input, { minutes: a.minutes })
    process.stdout.write((a.json && json ? JSON.stringify(json) : text) + '\n')
  } catch (e) {
    process.stderr.write(`clipvox: ${e?.message ?? e}\n`)
    process.exit(1)
  }
}
