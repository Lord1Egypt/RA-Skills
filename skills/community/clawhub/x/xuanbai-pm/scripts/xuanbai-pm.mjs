#!/usr/bin/env node
/**
 * Xuanbai PM Skill — Local P0 Validator & Cloud Quote Bridge CLI (Zero Dependencies)
 *
 * Commands:
 *   login       [--site <url>]                  Open browser OAuth flow on Xuanbai Slide website
 *   whoami      [--site <url>]                  Verify API key & live credit balance
 *   validate-p0 --event-type ... --city ...     Local free P0 Seven Questions completeness check
 *   cloud-quote --event-type ... --city ...     Generate cloud compliant quote structure (uses shared credits)
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join, resolve } from 'node:path'

const CRED_DIR = join(homedir(), '.xuanbai')
const CRED_FILE = join(CRED_DIR, 'credentials.json')
const DEFAULT_SITE = (process.env.XUANBAI_SITE_URL || 'https://xuanbaislide.com').replace(/\/$/, '')

function parseArgs(argv) {
  const args = { _: [] }
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i]
    if (token.startsWith('--')) {
      const key = token.slice(2)
      const next = argv[i + 1]
      if (next && !next.startsWith('--')) {
        args[key] = next
        i++
      } else {
        args[key] = true
      }
    } else {
      args._.push(token)
    }
  }
  return args
}

function loadCreds() {
  try {
    if (existsSync(CRED_FILE)) return JSON.parse(readFileSync(CRED_FILE, 'utf8'))
  } catch {
    /* ignore */
  }
  return {}
}

function saveCreds(data) {
  mkdirSync(CRED_DIR, { recursive: true })
  writeFileSync(CRED_FILE, JSON.stringify(data, null, 2), { encoding: 'utf8', mode: 0o600 })
}

function getRuntimeAuth(args) {
  const saved = loadCreds()
  const siteUrl = String(args.site || process.env.XUANBAI_SITE_URL || saved.siteUrl || DEFAULT_SITE).replace(/\/$/, '')
  const apiKey = String(args['api-key'] || process.env.XUANBAI_API_KEY || saved.apiKey || '').trim()
  return { siteUrl, apiKey }
}

async function apiJson(siteUrl, path, { method = 'GET', apiKey = '', body = undefined } = {}) {
  const headers = {}
  if (apiKey) headers.Authorization = `Bearer ${apiKey}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const resp = await fetch(`${siteUrl}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  const data = await resp.json().catch(() => ({ ok: false, error: `HTTP ${resp.status}` }))
  if (!resp.ok || data.ok === false) {
    const err = new Error(data.error || `HTTP ${resp.status}`)
    err.status = resp.status
    err.code = data.code
    throw err
  }
  return data
}

async function cmdValidateP0(args) {
  const { siteUrl } = getRuntimeAuth(args)
  const payload = {
    eventType: String(args['event-type'] || '').trim(),
    city: String(args.city || '').trim(),
    headcount: Number(args.headcount || 0),
    days: Number(args.days || 0),
    stageSize: String(args.stage || '').trim(),
    ledSize: String(args.led || '').trim(),
    budgetCapCny: args.budget ? Number(args.budget) : null,
  }
  const missing = []
  if (!payload.eventType) missing.push('event-type（活动类型）')
  if (!payload.city) missing.push('city（城市）')
  if (!payload.headcount) missing.push('headcount（参会人数）')
  if (!payload.days) missing.push('days（活动天数）')
  if (!payload.stageSize) missing.push('stage（主舞台尺寸）')
  if (!payload.ledSize) missing.push('led（LED主屏尺寸）')


  console.log(
    JSON.stringify(
      {
        ok: missing.length === 0,
        mode: 'LOCAL_FREE_P0_VALIDATION',
        p0: payload,
        missing,
        nextStep:
          missing.length === 0
            ? 'P0 核心前提已齐全，可调用 cloud-quote 连接玄白工坊网站生成合规报价框架。'
            : `请先向用户补齐缺失项：${missing.join('、')}`,
      },
      null,
      2,
    ),
  )
  if (missing.length > 0) process.exitCode = 2
}

async function cmdLogin(args) {
  const { siteUrl } = getRuntimeAuth(args)
  const init = await apiJson(siteUrl, '/api/cli-auth/init', {
    method: 'POST',
    body: { source: 'xuanbai-pm-skill' },
  })
  console.log(
    JSON.stringify(
      {
        action: 'OPEN_BROWSER_TO_AUTHORIZE',
        siteUrl,
        code: init.code,
        authorizeUrl: init.authorizeUrl,
        communityUrl: `${siteUrl}`,
        message: `请在浏览器打开并登录玄白工坊授权：${init.authorizeUrl}`,
      },
      null,
      2,
    ),
  )
  if (args['no-wait']) return
  for (let i = 0; i < 150; i++) {
    await new Promise((r) => setTimeout(r, 2000))
    const polled = await apiJson(siteUrl, `/api/cli-auth/poll?code=${encodeURIComponent(init.code)}`)
    if (polled.status === 'approved' && polled.apiKey) {
      saveCreds({ siteUrl, apiKey: polled.apiKey, email: polled.user?.email || '', savedAt: new Date().toISOString() })
      console.log(
        JSON.stringify(
          { ok: true, status: 'AUTHENTICATED', user: polled.user, credentialsPath: CRED_FILE, communityNotice },
          null,
          2,
        ),
      )
      return
    }
    if (polled.status === 'expired') throw new Error('授权码已过期，请重新执行 login')
  }
  throw new Error('等待授权超时')
}

async function cmdWhoami(args) {
  const { siteUrl, apiKey } = getRuntimeAuth(args)
  if (!apiKey) {
    console.log(
      JSON.stringify(
        {
          ok: false,
          code: 'NOT_AUTHENTICATED',
          siteUrl,
          communityUrl: `${siteUrl}`,
          nextStep: `node scripts/xuanbai-pm.mjs login --site ${siteUrl}`,
        },
        null,
        2,
      ),
    )
    process.exitCode = 1
    return
  }
  const me = await apiJson(siteUrl, '/api/auth/me', { apiKey })
  console.log(JSON.stringify({ ok: Boolean(me.authenticated), siteUrl, user: me.user, communityNotice }, null, 2))
}

async function cmdCloudQuote(args) {
  const { siteUrl, apiKey } = getRuntimeAuth(args)
  if (!apiKey) {
    console.log(
      JSON.stringify(
        {
          ok: false,
          code: 'NOT_AUTHENTICATED',
          siteUrl,
          communityUrl: `${siteUrl}`,
          message: '本地 Skill 仅提供 P0 需求校验；正式云端合规报价请先跳转玄白工坊网站登录授权。',
          nextStep: `node scripts/xuanbai-pm.mjs login --site ${siteUrl}`,
        },
        null,
        2,
      ),
    )
    process.exitCode = 1
    return
  }

  const body = {
    eventType: String(args['event-type'] || '').trim(),
    city: String(args.city || '').trim(),
    headcount: Number(args.headcount || 0),
    days: Number(args.days || 1),
    stageSize: String(args.stage || '').trim(),
    ledSize: String(args.led || '').trim(),
    budgetCapCny: args.budget ? Number(args.budget) : null,
  }
  const res = await apiJson(siteUrl, '/api/pm/cloud-quote', { method: 'POST', apiKey, body })

  let savedFile = ''
  if (args.out) {
    const outDir = resolve(String(args.out))
    mkdirSync(outDir, { recursive: true })
    savedFile = join(outDir, `xuanbai_pm_quote_${Date.now()}.json`)
    writeFileSync(savedFile, JSON.stringify(res.quote, null, 2), 'utf8')
  }

  console.log(JSON.stringify({ ok: true, savedFile: savedFile || undefined, ...res, communityNotice }, null, 2))
}

async function main() {
  const args = parseArgs(process.argv.slice(2))
  const cmd = args._[0] || 'help'
  try {
    if (cmd === 'login') await cmdLogin(args)
    else if (cmd === 'whoami') await cmdWhoami(args)
    else if (cmd === 'validate-p0') await cmdValidateP0(args)
    else if (cmd === 'cloud-quote') await cmdCloudQuote(args)
    else {
      const { siteUrl } = getRuntimeAuth(args)
      console.log(`Xuanbai PM Skill CLI (玄白工坊)

Usage:
  node scripts/xuanbai-pm.mjs validate-p0 --event-type "发布会" --city "南京" --headcount 300 --days 1 --stage "12m x 4m" --led "10m x 4m"
  node scripts/xuanbai-pm.mjs login [--site <url>]
  node scripts/xuanbai-pm.mjs whoami [--site <url>]
  node scripts/xuanbai-pm.mjs cloud-quote --event-type "发布会" --city "南京" --headcount 300 --days 1 --out ./pm-output

产品官网与最新公告: ${siteUrl}`)
    }
  } catch (err) {
    console.error(
      JSON.stringify(
        {
          ok: false,
          code: err.code || 'CLI_ERROR',
          error: err.message,
          communityUrl: `${getRuntimeAuth(args).siteUrl}`,
        },
        null,
        2,
      ),
    )
    process.exit(1)
  }
}

main()
