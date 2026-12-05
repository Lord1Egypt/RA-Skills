#!/usr/bin/env node
// ClipVox: Dutch voice note -> text. Paid per call with x402 (USDC on Base) from the buyer's OWN wallet.
// Usage: node transcribe.mjs <file-or-https-url> [--minutes N] [--json]
// stdout = transcript only; errors go to stderr with a non-zero exit code (nothing is charged on errors).
// The key in CLIPVOX_PRIVATE_KEY stays local: it only signs a USDC payment authorization,
// pinned to ClipVox's address on Base mainnet and capped by CLIPVOX_MAX_USD (default 0.05) per call.
import { readFile, stat } from 'node:fs/promises'
import { extname } from 'node:path'
import { pathToFileURL } from 'node:url'

export const DEFAULT_URL = 'https://api.clipvox.dev'
export const CLIPVOX_PAY_TO = '0xBc8fa0d1eD71E9B422B5ff8a0949B145688b52c2'
export const BASE_MAINNET = 'eip155:8453'
export const USDC_BASE = '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
const MAX_BYTES = 10 * 1024 * 1024
const MAX_MINUTES = 10
const MIME = { '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.oga': 'audio/ogg', '.opus': 'audio/ogg', '.webm': 'audio/webm', '.flac': 'audio/flac', '.m4a': 'audio/mp4' }

// Only pay ClipVox's own address, on Base mainnet, in USDC, never more than maxUsd per call.
export function clipvoxPolicy(maxUsd, payTo = CLIPVOX_PAY_TO, network = BASE_MAINNET) {
  const capMicro = BigInt(Math.round(maxUsd * 1e6))
  return (_v, reqs) =>
    reqs.filter(
      (r) =>
        r.network === network &&
        String(r.payTo).toLowerCase() === payTo.toLowerCase() &&
        (network !== BASE_MAINNET || String(r.asset).toLowerCase() === USDC_BASE.toLowerCase()) &&
        BigInt(r.amount ?? r.maxAmountRequired ?? '0') <= capMicro,
    )
}

export function priceUsd(minutes) {
  const m = Math.max(minutes ?? 2.5, 2.5)
  return 0.01 + Math.ceil((m - 2.5) * 4000) / 1e6
}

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

async function makePaidFetch(env) {
  const [{ x402Client, wrapFetchWithPayment }, { registerExactEvmScheme }, { privateKeyToAccount }] = await Promise.all([
    import('@x402/fetch'),
    import('@x402/evm/exact/client'),
    import('viem/accounts'),
  ])
  const client = new x402Client()
  registerExactEvmScheme(client, {
    signer: privateKeyToAccount(env.CLIPVOX_PRIVATE_KEY),
    networks: [BASE_MAINNET],
    policies: [clipvoxPolicy(Number(env.CLIPVOX_MAX_USD ?? '0.05'))],
  })
  return wrapFetchWithPayment(fetch, client)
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
  const base = (env.CLIPVOX_URL ?? DEFAULT_URL).replace(/\/$/, '')
  if (!/^https:\/\//i.test(base)) throw new Error('CLIPVOX_URL must start with https://. Nothing was charged.')
  const pf = paidFetch ?? (await makePaidFetch(env))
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
    // Clip longer than paid for: retry once with the right minutes if it stays under the cap.
    let code, msg
    try { ({ code, message: msg } = JSON.parse(body).error ?? {}) } catch {}
    const need = code === 'paid_too_little' ? Number(/minutes=(\d+(?:\.\d+)?)/.exec(msg ?? '')?.[1]) : NaN
    if (need > 0 && need <= MAX_MINUTES && (!minutes || need > minutes)) {
      if (priceUsd(need) > maxUsd)
        throw new Error(`Clip needs ${need} min = $${priceUsd(need).toFixed(3)}, above CLIPVOX_MAX_USD ($${maxUsd}). Not charged.`)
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
